"""AVIF, PNG and JXL to fixed-size JPEG conversion."""
from pathlib import Path
from io import BytesIO

from PIL import Image, ImageCms, ImageOps
import pillow_jxl  # Register JPEG XL decoding with Pillow.

SIZE = (1200, 1500)


def convert_image(source, output_dir, mode="crop", quality=95):
    """Convert the first frame; never overwrite an existing file."""
    source, output_dir = Path(source), Path(output_dir)
    if mode not in ("crop", "pad"):
        raise ValueError("未知的尺寸处理方式")
    if not 1 <= quality <= 100:
        raise ValueError("JPG 质量必须为 1 至 100")
    with Image.open(source) as opened:
        if opened.format not in ("AVIF", "PNG", "JXL"):
            raise ValueError("文件内容不是 AVIF、PNG 或 JXL 图片")
        opened.seek(0)
        picture = ImageOps.exif_transpose(opened)
        icc = picture.info.get("icc_profile")
        rgba = picture.convert("RGBA")
        rgb = rgba.convert("RGB")
        # Convert embedded profiles to sRGB so standard JPG viewers agree.
        if icc:
            profile = ImageCms.ImageCmsProfile(BytesIO(icc))
            # Grayscale JXL files can carry a GRAY ICC profile, which requires L input.
            color_input = picture.convert("L") if profile.profile.xcolor_space.strip() == "GRAY" else rgb
            rgb = ImageCms.profileToProfile(
                color_input, profile,
                ImageCms.createProfile("sRGB"), outputMode="RGB"
            )
        white = Image.new("RGB", rgba.size, "white")
        white.paste(rgb, mask=rgba.getchannel("A"))
        if mode == "crop":
            result = ImageOps.fit(white, SIZE, Image.Resampling.LANCZOS, centering=(0.5, 0.5))
        else:
            fitted = ImageOps.contain(white, SIZE, Image.Resampling.LANCZOS)
            result = Image.new("RGB", SIZE, "white")
            result.paste(fitted, ((SIZE[0] - fitted.width) // 2, (SIZE[1] - fitted.height) // 2))

    output_dir.mkdir(parents=True, exist_ok=True)
    index = 0
    while True:
        suffix = "" if index == 0 else f"_{index}"
        destination = output_dir / f"{source.stem}_1200x1500{suffix}.jpg"
        try:
            stream = destination.open("xb")
            break
        except FileExistsError:
            index += 1
    try:
        with stream:
            result.save(stream, "JPEG", quality=quality, subsampling=0, optimize=True)
    except BaseException:
        destination.unlink(missing_ok=True)
        raise
    return destination
