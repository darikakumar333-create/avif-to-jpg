"""Bundle JPEG XL's native Windows libraries for offline portable use."""
from PyInstaller.utils.hooks import collect_delvewheel_libs_directory

datas, binaries = collect_delvewheel_libs_directory("pillow_jxl", "pillow_jxl_plugin.libs")
