from pathlib import Path

import pytest
from pytestqt.qtbot import QtBot

from font_naming_assistant import __main__ as entry
from font_naming_assistant.app.main_window import APP_TITLE, NO_FOLDER, PAGES, MainWindow


def test_starts_with_the_drop_zone(qtbot: QtBot) -> None:
    window = MainWindow()
    qtbot.addWidget(window)
    assert window.folder is None
    assert window.stack.currentWidget() is window.drop_zone
    assert window.folder_label.text() == NO_FOLDER
    assert window.windowTitle() == APP_TITLE
    assert [window.tabs.tabText(i) for i in range(window.tabs.count())] == [
        title for _, title in PAGES
    ]


def test_open_folder_shows_the_tabs(qtbot: QtBot, tmp_path: Path) -> None:
    window = MainWindow()
    qtbot.addWidget(window)
    with (
        qtbot.waitSignal(window.folder_opened) as blocker,
        qtbot.waitSignal(window.loader.loaded, timeout=20000),
    ):
        window.open_folder(tmp_path, recursive=True)
    assert blocker.args == [tmp_path.resolve(), True]
    assert window.folder == tmp_path.resolve()
    assert window.recursive
    assert window.stack.currentWidget() is window.tabs
    assert window.status_label.text().startswith("0 fonts · New project")
    assert window.folder_label.text().endswith("(and subfolders)")
    assert window.windowTitle() == f"{tmp_path.name} · {APP_TITLE}"


def test_a_font_file_opens_its_folder(qtbot: QtBot, tmp_path: Path) -> None:
    font = tmp_path / "A.otf"
    font.write_bytes(b"")
    window = MainWindow()
    qtbot.addWidget(window)
    with qtbot.waitSignal(window.loader.loaded, timeout=20000):
        window.drop_zone.paths_dropped.emit([str(font)])
    assert window.folder == tmp_path.resolve()
    assert not window.recursive


def test_drop_zone_text(qtbot: QtBot) -> None:
    window = MainWindow()
    qtbot.addWidget(window)
    assert window.drop_zone.title.text() == "Drop a fonts folder here"


def test_main_rejects_a_missing_folder(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert entry.main([str(tmp_path / "nope")]) == 2
    assert "not a folder" in capsys.readouterr().err


def test_version(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit):
        entry.main(["--version"])
    assert "font-naming-assistant" in capsys.readouterr().out
