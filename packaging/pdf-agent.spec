"""
PyInstaller configuration (KT1: one folder, no console). Run packaging/build.ps1 to use it.
"""

import re
import sys
from pathlib import Path

from PyInstaller.utils.win32.versioninfo import (
    FixedFileInfo, StringFileInfo, StringStruct, StringTable, VarFileInfo, VarStruct, VSVersionInfo,
)

ROOT = Path(SPECPATH).parent
sys.path.insert(0, str(ROOT))
from backend.app.core.config import settings

NAME = "ZEROo PDF Agent"
numbers = tuple(int(n) for n in re.findall(r"\d+", settings.VERSION)[:3]) + (0,)
version = VSVersionInfo(
    ffi=FixedFileInfo(filevers=numbers, prodvers=numbers),
    kids=[
        StringFileInfo([StringTable("042104B0", [  # Indonesian, Unicode
            StringStruct("CompanyName", "ZEROo"),
            StringStruct("FileDescription", NAME),
            StringStruct("FileVersion", settings.VERSION),
            StringStruct("ProductName", NAME),
            StringStruct("ProductVersion", settings.VERSION),
        ])]),
        VarFileInfo([VarStruct("Translation", [0x0421, 1200])]),
    ],
)

a = Analysis(
    [str(ROOT / "desktop" / "main.py")],
    pathex=[str(ROOT)],
    datas=[(str(ROOT / "backend" / "app" / "static"), "backend/app/static")],
    excludes=["pytest", "tkinter", "IPython", "matplotlib"],
)
# OpenCV loads this library only to read video. The application only handles still images.
a.binaries = [item for item in a.binaries if "opencv_videoio_ffmpeg" not in item[0]]

exe = EXE(
    PYZ(a.pure),
    a.scripts,
    exclude_binaries=True,
    name=NAME,
    icon=str(ROOT / "packaging" / "icon.ico"),
    version=version,
    console=False,
    upx=False,
)
COLLECT(exe, a.binaries, a.datas, name=NAME, upx=False)
