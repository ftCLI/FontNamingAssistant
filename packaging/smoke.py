"""
Smoke test of a bundle: ``smoke FONTS_FOLDER``.

Built only by CI (``FNA_BUNDLE_SMOKE=1``), with the same exclusions and data as the app, to
check that the bundle can still read and write fonts: an excluded module that is needed, or a
data file left out, fails here instead of in the hands of a user.
"""

import shutil
import sys
import tempfile
from pathlib import Path

from foundrytools_cli.lib.batch import FontStatus, SaveOptions
from foundrytools_cli.lib.core.font import Font

from font_naming_assistant.api import Api
from font_naming_assistant.project.apply import apply_rows
from font_naming_assistant.project.details import font_details
from font_naming_assistant.project.state import open_project
from font_naming_assistant.server import WEB


def run(source: Path) -> None:
    assert (WEB / "index.html").is_file(), "the interface is missing"
    folder = Path(tempfile.mkdtemp()) / "fonts"
    shutil.copytree(source, folder)
    Api(str(folder), False)
    state = open_project(folder)
    for row in state.rows:
        row.family_name = "Smoke Family"
    font_details(state, state.rows[0])
    report = apply_rows(state, SaveOptions(overwrite=True))
    assert report.count(FontStatus.SAVED) == len(state.rows), report
    for row in state.rows:
        with Font(folder / row.file_name) as font:
            assert font.t_name.get_debug_name(1) == "Smoke Family", row.file_name
    print(f"Smoke test passed: {len(state.rows)} fonts read and written.")


if __name__ == "__main__":
    run(Path(sys.argv[1]))
