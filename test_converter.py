import tempfile
import unittest
from pathlib import Path

from PIL import Image

from converter import SIZE, convert_image


class ConversionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="conversion_test_", dir=Path(__file__).resolve().parent)
        self.folder = Path(self.temp.name)
        self.source = self.folder / "中文 测试.avif"
        self.output = self.folder / "输出"

    def tearDown(self):
        self.temp.cleanup()

    def save(self, image):
        image.save(self.source, "AVIF", quality=100)

    def test_crop_and_pad_landscape(self):
        image = Image.new("RGB", (800, 400), "red")
        image.paste("blue", (300, 0, 500, 400))
        self.save(image)
        original = self.source.read_bytes()
        for mode in ("crop", "pad"):
            path = convert_image(self.source, self.output, mode)
            with Image.open(path) as result:
                self.assertEqual(result.format, "JPEG")
                self.assertEqual(result.size, SIZE)
                self.assertEqual(result.mode, "RGB")
                center = result.getpixel((600, 750))
                self.assertGreater(center[2], 230)
                corner = result.getpixel((10, 10))
                if mode == "pad":
                    self.assertTrue(all(v > 245 for v in corner))
                else:
                    self.assertGreater(corner[0], 230)
                    self.assertLess(corner[1], 25)
        self.assertEqual(original, self.source.read_bytes())

    def test_transparency_becomes_white(self):
        self.save(Image.new("RGBA", (100, 100), (0, 0, 0, 0)))
        with Image.open(convert_image(self.source, self.output)) as result:
            self.assertTrue(all(v > 245 for v in result.getpixel((600, 750))))

    def test_preserves_existing_output(self):
        self.save(Image.new("RGB", (100, 200), "green"))
        first = convert_image(self.source, self.output)
        data = first.read_bytes()
        second = convert_image(self.source, self.output)
        self.assertNotEqual(first, second)
        self.assertEqual(data, first.read_bytes())
        self.assertTrue(second.exists())

    def test_corrupt_and_disguised_files(self):
        self.source.write_bytes(b"broken AVIF")
        with self.assertRaises(Exception):
            convert_image(self.source, self.output)
        Image.new("RGB", (20, 20)).save(self.source, "BMP")
        with self.assertRaisesRegex(ValueError, "不是 AVIF"):
            convert_image(self.source, self.output)
        self.assertFalse(self.output.exists())

    def test_portrait_and_small_images(self):
        for size in [(30, 80), (120, 150), (50, 50)]:
            self.save(Image.new("RGB", size, "yellow"))
            for mode in ("crop", "pad"):
                with Image.open(convert_image(self.source, self.output, mode)) as result:
                    self.assertEqual(result.size, SIZE)

    def test_animation_uses_first_frame(self):
        first = Image.new("RGB", (40, 50), "red")
        second = Image.new("RGB", (40, 50), "blue")
        first.save(self.source, "AVIF", save_all=True, append_images=[second], duration=100)
        with Image.open(convert_image(self.source, self.output)) as result:
            red, green, blue = result.getpixel((600, 750))
            self.assertGreater(red, 230)
            self.assertLess(blue, 25)


class PngConversionTests(ConversionTests):
    def setUp(self):
        super().setUp()
        self.source = self.folder / "中文 测试.PNG"

    def save(self, image):
        image.save(self.source, "PNG")

    def test_animation_uses_first_frame(self):
        first = Image.new("RGB", (40, 50), "red")
        second = Image.new("RGB", (40, 50), "blue")
        first.save(self.source, "PNG", save_all=True, append_images=[second], duration=100)
        with Image.open(convert_image(self.source, self.output)) as result:
            red, green, blue = result.getpixel((600, 750))
            self.assertGreater(red, 230)
            self.assertLess(blue, 25)

    def test_palette_and_grayscale(self):
        palette = Image.new("P", (40, 50), 0)
        palette.putpalette([0, 0, 0] + [255, 0, 0] * 255)
        palette.info["transparency"] = 0
        for image, expected in [(palette, (255, 255, 255)), (Image.new("L", (40, 50), 128), (128, 128, 128)), (Image.new("RGBA", (40, 50), (255, 0, 0, 128)), (255, 127, 127))]:
            self.save(image)
            with Image.open(convert_image(self.source, self.output)) as result:
                for actual, target in zip(result.getpixel((600, 750)), expected):
                    self.assertLessEqual(abs(actual - target), 3)


class JxlConversionTests(ConversionTests):
    def setUp(self):
        super().setUp()
        self.source = self.folder / "中文 测试.JXL"

    def save(self, image):
        image.save(self.source, "JXL", lossless=True)

    @unittest.skip("JXL animation is outside the supported static-JXL scope")
    def test_animation_uses_first_frame(self):
        pass

    def test_grayscale_and_alpha(self):
        for image, expected in [(Image.new("L", (40, 50), 128), (128, 128, 128)), (Image.new("LA", (40, 50), (128, 0)), (255, 255, 255)), (Image.new("RGBA", (40, 50), (255, 0, 0, 128)), (255, 127, 127))]:
            self.save(image)
            with Image.open(convert_image(self.source, self.output)) as result:
                for actual, target in zip(result.getpixel((600, 750)), expected):
                    self.assertLessEqual(abs(actual - target), 3)

    def test_container_and_codestream(self):
        for container in (False, True):
            Image.new("RGB", (80, 100), "blue").save(self.source, "JXL", lossless=True, use_container=container)
            header = self.source.read_bytes()
            self.assertTrue(header.startswith(b"\x00\x00\x00\x0cJXL ") if container else header.startswith(b"\xff\x0a"))
            with Image.open(convert_image(self.source, self.output)) as result:
                self.assertEqual(result.size, SIZE)
                self.assertGreater(result.getpixel((600, 750))[2], 230)

    def test_jpeg_reconstruction(self):
        jpeg = self.folder / "original.jpg"
        Image.new("RGB", (80, 100), "red").save(jpeg, "JPEG")
        with Image.open(jpeg) as image:
            image.save(self.source, "JXL", lossless_jpeg=True)
        with Image.open(convert_image(self.source, self.output)) as result:
            self.assertEqual(result.size, SIZE)
            self.assertGreater(result.getpixel((600, 750))[0], 230)


if __name__ == "__main__":
    unittest.main()
