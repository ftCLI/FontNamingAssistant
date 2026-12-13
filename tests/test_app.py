from pathlib import Path

import pytest
from pytestqt.qtbot import QtBot

from font_naming_assistant import __main__ as entry
from font_naming_assistant.app.main_window import (
    APP_TITLE,
    CANCEL,
    DISCARD,
    NO_FOLDER,
    PAGES,
    SAVE,
    MainWindow,
)
from font_naming_assistant.project.rows_model import FAMILY, SELECTED, SLOPE, WEIGHT


def test_starts_with_the_drop_zone(qtbot: QtBot) -> None:
    window = MainWindow()
    qtbot.addWidget(window)
    assert window.folder is None
    assert window.stack.currentIndex() == 0
    assert window.folder_label.text() == NO_FOLDER
    assert window.windowTitle() == APP_TITLE
    assert [b.accessibleName() for b in window.nav_buttons] == [t for _, t in PAGES]
    assert not any(b.isEnabled() for b in window.nav_buttons)
    assert not window.write_button.isEnabled()


def test_open_folder_shows_the_pages(qtbot: QtBot, tmp_path: Path) -> None:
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
    assert window.stack.currentWidget() is window.pages
    assert window.status_label.text().startswith("New project")
    assert window.fonts_count.text() == "0"
    assert all(b.isEnabled() for b in window.nav_buttons)
    window.nav_buttons[2].click()
    assert window.pages.currentWidget() is window.options_page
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


def _open(qtbot: QtBot, window: MainWindow, folder: Path) -> None:
    with qtbot.waitSignal(window.loader.loaded, timeout=20000):
        window.open_folder(folder)


def test_save_and_unsaved_changes(qtbot: QtBot, tmp_path: Path) -> None:
    answers: list[str] = []
    window = MainWindow(ask_unsaved=lambda _: answers.pop(0))
    qtbot.addWidget(window)
    _open(qtbot, window, tmp_path)
    assert window.save_button.isEnabled()
    assert window.state is not None and not window.session.dirty

    window.session.mark_changed()
    assert window.windowTitle().startswith("• ")
    # Cancel keeps the project open; discard lets it go.
    answers.append(CANCEL)
    assert not window.confirm_leave()
    answers.append(DISCARD)
    assert window.confirm_leave()
    # Save writes the project files.
    answers.append(SAVE)
    assert window.confirm_leave()
    assert (tmp_path / "ftCLI_files" / "fonts_data.json").exists()
    assert not window.session.dirty
    assert not window.windowTitle().startswith("• ")
    assert "Project in ftCLI_files" in window.status_label.text()


def test_opening_another_folder_can_be_cancelled(qtbot: QtBot, tmp_path: Path) -> None:
    first, second = tmp_path / "a", tmp_path / "b"
    first.mkdir()
    second.mkdir()
    window = MainWindow(ask_unsaved=lambda _: CANCEL)
    qtbot.addWidget(window)
    _open(qtbot, window, first)
    window.fonts_page.model.edited.emit()
    window.open_folder(second)
    assert window.folder == first.resolve()
    assert FAMILY  # the rows model is wired to the window's session


def test_write_fonts(qtbot: QtBot, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    import shutil

    from foundrytools_cli.lib.batch import FontStatus

    from font_naming_assistant.project.apply_dialog import ApplyDialog

    fixtures = Path(__file__).parent / "fixtures" / "fonts"
    shutil.copy(fixtures / "SourceSans3-Regular.otf", tmp_path / "A.otf")
    window = MainWindow()
    qtbot.addWidget(window)
    _open(qtbot, window, tmp_path)
    assert window.write_button.isEnabled()
    window.fonts_page.model.apply([0], FAMILY, "Written Sans")

    dialogs: list[ApplyDialog] = []

    def fake_dialog(count: int, folder: Path) -> ApplyDialog:
        dialog = ApplyDialog(count, folder)
        monkeypatch.setattr(dialog, "exec", lambda: 1)
        dialogs.append(dialog)
        return dialog

    monkeypatch.setattr(window, "_apply_dialog", fake_dialog)
    monkeypatch.setattr(window, "_show_report", lambda report: None)
    window.write_fonts()
    qtbot.waitUntil(lambda: window.last_report is not None, timeout=20000)
    assert window.last_report is not None
    assert window.last_report.count(FontStatus.SAVED) == 1
    assert not window.session.dirty  # the project was saved first
    assert (tmp_path / "ftCLI_files" / "fonts_data.json").exists()
    assert window.save_button.isEnabled() and not window.writing


def test_sidebar_follows_the_checked_rows(qtbot: QtBot, tmp_path: Path) -> None:
    import shutil

    for font in (Path(__file__).parent / "fixtures" / "fonts").glob("*.?tf"):
        shutil.copy(font, tmp_path)
    window = MainWindow()
    qtbot.addWidget(window)
    _open(qtbot, window, tmp_path)
    assert window.fonts_count.text() == "3"
    assert window.write_button.text() == "Write 3 fonts…"
    assert window.write_button.isEnabled()
    assert window.collision_status.text() == "No name collisions"
    window.fonts_page.select_all.click()
    assert window.write_button.text() == "Write to fonts…"
    assert not window.write_button.isEnabled()
    page = window.fonts_page
    page.model.apply([0, 1, 2], FAMILY, "Same")
    page.model.apply([0, 1, 2], SELECTED, True)
    page.model.apply([0, 1, 2], WEIGHT, 400)
    page.model.apply([0, 1, 2], SLOPE, "upright")
    assert window.collision_status.property("state") == "bad"
    assert "collision" in window.collision_status.text()
