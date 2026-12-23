"""Packaged application diagnostic: run the real UI worker and decoder."""
import json
import time
from pathlib import Path

from PIL import Image


def run(root, app, folder):
    folder = Path(folder).resolve()
    folder.mkdir(parents=True, exist_ok=True)
    report = {"passed": False}
    try:
        source = folder / "测试图片.avif"
        png = folder / "测试图片.PNG"
        jxl = folder / "测试图片.JXL"
        broken = folder / "损坏图片.avif"
        Image.new("RGB", (320, 180), (24, 95, 180)).save(source, "AVIF")
        Image.new("RGBA", (100, 180), (0, 0, 0, 0)).save(png, "PNG")
        Image.new("RGBA", (100, 180), (0, 0, 0, 0)).save(jxl, "JXL", lossless=True, use_container=True)
        broken.write_bytes(b"invalid avif")
        app.clear()
        app.add_paths([source, broken, png, jxl, source, png, jxl])
        assert len(app.files) == 4, "Mixed formats or duplicate filtering failed"
        app.output.set(str(folder / "output"))
        for mode in ("crop", "pad"):
            app.mode.set(mode)
            app.start()
            deadline = time.monotonic() + 30
            while app.running and time.monotonic() < deadline:
                root.update()
                time.sleep(0.02)
            assert not app.running, "Worker timed out"
            states = [app.tree.set(item, "status") for item in app.tree.get_children()]
            assert states[0].startswith("完成"), states
            assert states[1].startswith("失败"), states
            assert states[2].startswith("完成"), states
            assert states[3].startswith("完成"), states
            for index in (2, 3):
                with Image.open(folder / "output" / states[index].removeprefix("完成：")) as result:
                    assert all(value > 245 for value in result.getpixel((600, 750))), "PNG/JXL transparency failed"
        outputs = sorted((folder / "output").glob("*.jpg"))
        assert len(outputs) == 6, "Output collision handling failed"
        for path in outputs:
            with Image.open(path) as result:
                assert result.size == (1200, 1500)
                assert result.format == "JPEG"
                result.load()
        # Pre-cancelled worker should leave all inputs untouched.
        app.stop.set()
        app.worker(list(zip(app.tree.get_children(), app.files)), folder / "cancelled", "crop", 95)
        assert not (folder / "cancelled").exists()
        app.tree.selection_set(app.tree.get_children()[1])
        app.remove_selected()
        assert len(app.files) == 3
        app.clear()
        assert not app.files
        report = {"passed": True, "formats": ["AVIF", "PNG", "JXL"], "size": [1200, 1500], "modes": ["crop", "pad"], "batch_failure_isolation": True, "duplicate_filtering": True, "cancellation": True, "png_transparency": True, "jxl_transparency": True}
    except Exception:
        import traceback
        report["error"] = traceback.format_exc()
    finally:
        (folder / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        root.destroy()
    if not report["passed"]:
        raise SystemExit(1)
