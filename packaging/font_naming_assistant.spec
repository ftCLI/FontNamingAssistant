# PyInstaller spec of Font Naming Assistant: one folder (Windows) or an .app (macOS).
#
#     npm ci && npm run build      (in frontend/: the interface goes into the package)
#     pyinstaller packaging/font_naming_assistant.spec
#
# FNA_BUNDLE_SMOKE=1 builds packaging/smoke.py instead, with the same exclusions and data, as a
# console program that reads and writes fonts (used by CI before the real build).

import os
import sys
from pathlib import Path

from PyInstaller.utils.hooks import collect_data_files

from font_naming_assistant import __version__

APP_NAME = "Font Naming Assistant"
HERE = Path(SPECPATH)
# macOS wants plain numbers (0.1.0, not 0.1.0.dev0).
BUNDLE_VERSION = __version__.split(".dev")[0]
SMOKE = os.environ.get("FNA_BUNDLE_SMOKE") == "1"
# Built by packaging/icon/build_icons.py from the SVGs next to it.
ICON_DIR = HERE / "icon"

if not (HERE.parent / "src" / "font_naming_assistant" / "web" / "index.html").is_file():
    sys.exit("The interface is not built: run `npm ci && npm run build` in frontend/.")

# Modules that foundrytools-cli and fontTools can import but the app never needs. fontTools falls
# back to the standard library for lxml (XML) and unicodedata2 (Unicode data); brotli and zopfli
# are only for WOFF/WOFF2, pyclipper only for booleanOperations (UFO overlap removal).
EXCLUDES = ["lxml", "brotli", "_brotli", "zopfli", "pyclipper", "unicodedata2", "tkinter"]

datas = [
    # names_to_unicodes.json and the other glyph-name data: read when the lib is imported.
    *collect_data_files("foundrytools_cli"),
    # The built interface (web/).
    *collect_data_files("font_naming_assistant"),
]

a = Analysis(
    [str(HERE / ("smoke.py" if SMOKE else "launch.py"))],
    datas=datas,
    excludes=EXCLUDES,
    noarchive=False,
)
pyz = PYZ(a.pure)
name = "smoke" if SMOKE else APP_NAME
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name=name,
    console=SMOKE,
    upx=False,
    # The .exe icon, which Windows also shows in the title bar and taskbar.
    icon=None if SMOKE else str(ICON_DIR / "app.ico"),
)
coll = COLLECT(exe, a.binaries, a.datas, name=name, upx=False)

if sys.platform == "darwin" and not SMOKE:
    app = BUNDLE(
        coll,
        name=f"{APP_NAME}.app",
        icon=str(ICON_DIR / "app.icns"),
        bundle_identifier="io.github.ftcli.font-naming-assistant",
        version=BUNDLE_VERSION,
        info_plist={
            "CFBundleShortVersionString": BUNDLE_VERSION,
            "NSHighResolutionCapable": True,
        },
    )
