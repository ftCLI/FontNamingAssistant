from pathlib import Path

from pytestqt.qtbot import QtBot

from font_naming_assistant.project.fonts_page import NO_ROW, FontsPage
from font_naming_assistant.project.loader import ProjectLoader
from font_naming_assistant.project.state import ProjectState, open_project


def test_page_shows_rows_and_preview(qtbot: QtBot, fonts_folder: Path) -> None:
    page = FontsPage()
    qtbot.addWidget(page)
    page.set_state(open_project(fonts_folder))
    assert page.model.rowCount() == 3
    # The first row is selected and previewed.
    assert page.preview.title.text() == "IBMPlexSans-Bold.ttf"
    labels = [page.preview.table.item(i, 0).text() for i in range(page.preview.table.rowCount())]
    assert "Family (ID 1)" in labels and "usWeightClass" in labels
    page.table.selectRow(2)
    assert page.preview.title.text() == "SourceSans3-Regular.otf"
    page.table.clearSelection()
    page.table.setCurrentIndex(page.model.index(-1, -1))
    assert page.preview.title.text() == NO_ROW


def test_collisions_banner(qtbot: QtBot, fonts_folder: Path) -> None:
    state = open_project(fonts_folder)
    for row in state.rows:
        row.family_name = "Same"
        row.is_italic = False
        row.slope = row.slp = ""
        row.us_weight_class, row.weight, row.wgt = 400, "Regular", "Rg"
    page = FontsPage()
    qtbot.addWidget(page)
    page.set_state(state)
    assert not page.collisions.isHidden()
    assert "collide" in page.collisions.text()


def test_loader(qtbot: QtBot, fonts_folder: Path) -> None:
    loader = ProjectLoader()
    with qtbot.waitSignal(loader.loaded, timeout=20000) as blocker:
        loader.load(fonts_folder)
    state = blocker.args[0]
    assert isinstance(state, ProjectState) and len(state.rows) == 3
    assert not loader.busy


def test_loader_reports_failures(qtbot: QtBot, tmp_path: Path) -> None:
    loader = ProjectLoader()
    with qtbot.waitSignal(loader.failed, timeout=20000) as blocker:
        loader.load(tmp_path / "missing")
    assert "Cannot open" in blocker.args[0]
