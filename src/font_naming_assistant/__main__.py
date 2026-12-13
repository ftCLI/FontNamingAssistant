"""Start Font Naming Assistant: ``font-naming-assistant [FOLDER]``."""

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from PySide6.QtWidgets import QApplication

from font_naming_assistant import __version__
from font_naming_assistant.app.appearance import (
    set_windows_app_id,
    setup_application,
    style_window,
)
from font_naming_assistant.app.main_window import MainWindow

APP_NAME = "Font Naming Assistant"


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="font-naming-assistant",
        description="Names, style flags and classes for a family of fonts (ftcli assistant).",
    )
    parser.add_argument("folder", nargs="?", type=Path, help="Open this fonts folder at start.")
    parser.add_argument(
        "-r", "--recursive", action="store_true", help="Include the fonts in the subfolders."
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(argv)
    if args.folder is not None and not args.folder.is_dir():
        print(f"font-naming-assistant: not a folder: {args.folder}", file=sys.stderr)
        return 2
    set_windows_app_id()
    existing = QApplication.instance()
    app = existing if isinstance(existing, QApplication) else QApplication(sys.argv[:1])
    app.setApplicationName(APP_NAME)
    app.setOrganizationName("ftCLI")
    setup_application(app)
    window = MainWindow()
    style_window(app, window)
    if args.folder is not None:
        window.open_folder(args.folder, args.recursive)
    window.show()
    return int(app.exec())


if __name__ == "__main__":
    sys.exit(main())
