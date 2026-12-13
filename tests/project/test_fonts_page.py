import json
from pathlib import Path

import pytest
from foundrytools_cli.lib.assistant.fonts_data import SOURCE_FILE_NAME
from PySide6.QtWidgets import QComboBox, QLineEdit, QStyleOptionViewItem, QWidget
from pytestqt.qtbot import QtBot

from font_naming_assistant.project.delegate import RowsDelegate
from font_naming_assistant.project.fonts_page import NO_ROW, FontsPage
from font_naming_assistant.project.loader import ProjectLoader
from font_naming_assistant.project.rows_model import FAMILY, SELECTED, SLOPE, WEIGHT
from font_naming_assistant.project.session import ProjectSession
from font_naming_assistant.project.state import ProjectState, Source, open_project


def make_page(qtbot: QtBot, folder: Path, answer: bool = True) -> FontsPage:
    session = ProjectSession()
    page = FontsPage(session, ask=lambda *_: answer)
    qtbot.addWidget(page)
    session.set_state(open_project(folder))
    return page


def test_page_shows_rows_and_preview(qtbot: QtBot, fonts_folder: Path) -> None:
    page = make_page(qtbot, fonts_folder)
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
    page = make_page(qtbot, fonts_folder)
    assert page.collisions.isHidden()
    page.table.selectAll()
    page.model.apply(page.selected_rows(), FAMILY, "Same")
    page.model.apply(page.selected_rows(), WEIGHT, 400)
    page.model.apply(page.selected_rows(), SLOPE, "upright")
    assert not page.collisions.isHidden()
    assert "collide" in page.collisions.text()
    assert page.collisions.summary.text().endswith("nothing is written while names collide.")
    # The list is closed: one line only, whatever the number of collisions.
    assert page.collisions.details.isHidden()
    page.collisions.toggle.click()
    assert not page.collisions.details.isHidden()
    assert page.collisions.details.count() >= 1
    assert page.collisions.toggle.text() == "Hide"
    assert page.session.dirty


def test_edit_updates_preview_and_marks_dirty(qtbot: QtBot, fonts_folder: Path) -> None:
    page = make_page(qtbot, fonts_folder)
    assert not page.session.dirty
    page.model.apply([0], FAMILY, "Renamed Sans")
    assert page.session.dirty
    new_values = [
        page.preview.table.item(i, 2).text() for i in range(page.preview.table.rowCount())
    ]
    assert any(v.startswith("Renamed Sans") for v in new_values)


def test_delegate_applies_to_all_selected_rows(qtbot: QtBot, fonts_folder: Path) -> None:
    page = make_page(qtbot, fonts_folder)
    page.table.selectAll()
    delegate = page.table.itemDelegate()
    assert isinstance(delegate, RowsDelegate)
    parent = QWidget()
    qtbot.addWidget(parent)

    index = page.model.index(1, FAMILY)
    editor = delegate.createEditor(parent, QStyleOptionViewItem(), index)
    assert isinstance(editor, QLineEdit)
    delegate.setEditorData(editor, index)
    assert editor.text() == "Source Sans 3"
    editor.setText("Shared")
    delegate.setModelData(editor, page.model, index)
    assert {r.family_name for r in page.model.rows} == {"Shared"}

    index = page.model.index(0, WEIGHT)
    combo = delegate.createEditor(parent, QStyleOptionViewItem(), index)
    assert isinstance(combo, QComboBox)
    delegate.setEditorData(combo, index)
    assert combo.currentData() == 700
    combo.setCurrentIndex(combo.findData(300))
    delegate.setModelData(combo, page.model, index)
    assert {(r.us_weight_class, r.weight) for r in page.model.rows} == {(300, "Light")}

    # A row outside the selection changes alone.
    page.table.clearSelection()
    page.table.selectRow(0)
    index = page.model.index(2, SLOPE)
    combo = delegate.createEditor(parent, QStyleOptionViewItem(), index)
    assert isinstance(combo, QComboBox)
    combo.setCurrentIndex(combo.findData("oblique"))
    delegate.setModelData(combo, page.model, index)
    rows = page.model.rows
    assert rows[2].is_oblique and rows[2].slope == "Oblique"
    assert not rows[0].is_oblique


def test_select_all_is_tri_state_and_follows_the_filter(qtbot: QtBot, fonts_folder: Path) -> None:
    from PySide6.QtCore import Qt

    page = make_page(qtbot, fonts_folder)
    assert all(r.selected for r in page.model.rows)
    assert page.select_all.checkState() == Qt.CheckState.Checked
    page.select_all.click()
    assert not any(r.selected for r in page.model.rows)
    assert page.select_all.checkState() == Qt.CheckState.Unchecked
    page.model.setData(page.model.index(0, SELECTED), 2, 10)  # CheckStateRole, checked
    assert page.select_all.checkState() == Qt.CheckState.PartiallyChecked
    assert page.summary.text().startswith("1 of 3 to write")
    # A click on the partly checked box checks all the rows.
    page.select_all.click()
    assert all(r.selected for r in page.model.rows)
    # With a filter, only the rows shown change.
    page.filter_edit.setText("source sans")
    assert page.visible_rows() == [1, 2]
    page.select_all.click()
    assert [r.selected for r in page.model.rows] == [True, False, False]
    assert page.select_all.checkState() == Qt.CheckState.Unchecked
    page.filter_edit.clear()
    assert page.visible_rows() == [0, 1, 2]
    assert page.select_all.checkState() == Qt.CheckState.PartiallyChecked


def test_recalc_from_file_names(qtbot: QtBot, fonts_folder: Path) -> None:
    page = make_page(qtbot, fonts_folder)
    state = page.state
    assert state is not None
    page.model.apply([1], SLOPE, "upright")
    with qtbot.waitSignal(page.session.changed, timeout=20000):
        page.recalc(SOURCE_FILE_NAME)
    italic = next(r for r in state.rows if r.file_name == "SourceSans3-It.otf")
    assert italic.is_italic


@pytest.mark.parametrize("answer", [True, False])
def test_rebuild_asks_first(qtbot: QtBot, fonts_folder: Path, answer: bool) -> None:
    page = make_page(qtbot, fonts_folder, answer=answer)
    page.model.apply([0], FAMILY, "Edited")
    if answer:
        with qtbot.waitSignal(page.session.changed, timeout=20000):
            page.rebuild()
        assert page.model.rows[0].family_name == "IBM Plex Sans"
    else:
        page.rebuild()
        assert page.model.rows[0].family_name == "Edited"


def test_session_save(qtbot: QtBot, fonts_folder: Path) -> None:
    page = make_page(qtbot, fonts_folder)
    session = page.session
    page.model.apply([0], FAMILY, "Saved Sans")
    written = session.save()
    assert not session.dirty
    project_dir = fonts_folder / "ftCLI_files"
    assert sorted(p.name for p in written) == ["fonts_data.json", "styles_mapping.json"]
    data = json.loads((project_dir / "fonts_data.json").read_text(encoding="utf-8"))
    assert "Saved Sans" in json.dumps(data)
    state = open_project(fonts_folder)
    assert state.source is Source.SAVED
    assert state.rows[0].family_name == "Saved Sans"
    # Options are written only when they are not the defaults.
    assert session.state is not None
    session.state.options.super_family = True
    assert project_dir / "assistant_options.json" in session.save()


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


def test_click_on_the_centered_check_box(qtbot: QtBot, fonts_folder: Path) -> None:
    from PySide6.QtCore import Qt

    from font_naming_assistant.project.delegate import check_rect

    page = make_page(qtbot, fonts_folder)
    page.resize(900, 400)
    page.show()
    qtbot.waitExposed(page)
    page.table.clearSelection()
    cell = page.table.visualRect(page.model.index(1, SELECTED))
    box = check_rect(cell)
    assert box.center() == cell.center()
    before = page.model.rows[1].selected
    qtbot.mouseClick(page.table.viewport(), Qt.MouseButton.LeftButton, pos=box.center())
    assert page.model.rows[1].selected is (not before)
    # A click on the box doesn't select the row.
    assert page.selected_rows() == []
    # Next to the box (in the cell's padding) nothing changes.
    qtbot.mouseClick(page.table.viewport(), Qt.MouseButton.LeftButton, pos=cell.topLeft())
    assert page.model.rows[1].selected is (not before)


def test_inspector_edits_all_the_selected_rows(qtbot: QtBot, fonts_folder: Path) -> None:
    from font_naming_assistant.project.inspector import MIXED

    page = make_page(qtbot, fonts_folder)
    inspector = page.inspector
    assert inspector.title.text() == "1 font selected"
    assert inspector.family.text() == "IBM Plex Sans"
    page.table.selectAll()
    assert inspector.title.text() == "3 fonts selected"
    # Different families: the field is empty and says so.
    assert inspector.family.text() == ""
    assert inspector.family.placeholderText() == MIXED
    weight = inspector.combos[WEIGHT]
    assert weight.currentIndex() == -1  # 700 and 400
    inspector.family.setText("New Family")
    inspector.family.editingFinished.emit()
    assert {r.family_name for r in page.model.rows} == {"New Family"}
    assert inspector.family.text() == "New Family"
    assert page.session.dirty
    weight.setCurrentIndex(weight.findData(600))
    weight.activated.emit(weight.currentIndex())
    assert {r.us_weight_class for r in page.model.rows} == {600}
    # Nothing selected: the fields are off.
    page.table.clearSelection()
    assert inspector.title.text() == "No font selected"
    assert not inspector.form.isEnabled()


def test_set_family_of_checked_and_selected(qtbot: QtBot, fonts_folder: Path) -> None:
    asked: list[tuple[str, str]] = []
    answers = ["New Family", None, "  ", "Other"]

    def ask_text(_parent: QWidget, question: str, text: str) -> str | None:
        asked.append((question, text))
        return answers.pop(0)

    session = ProjectSession()
    page = FontsPage(session, ask=lambda *_: True, ask_text=ask_text)
    qtbot.addWidget(page)
    session.set_state(open_project(fonts_folder))
    page.set_checked(True)
    page.model.apply([0], SELECTED, False)
    page.family_button.click()
    assert asked[0][0] == "Family name of the 2 checked fonts:"
    families = [r.family_name for r in page.model.rows]
    assert families[1:] == ["New Family", "New Family"]
    assert families[0] != "New Family"
    assert page.session.dirty
    # Cancel and an empty name change nothing.
    page.family_button.click()
    page.family_button.click()
    assert asked[1][1] == "New Family"  # the common name is offered
    assert [r.family_name for r in page.model.rows] == families
    # The selected rows (the highlighted lines), whatever their check box.
    page.table.selectRow(0)
    page.set_family_of_selected()
    assert asked[3][0] == "Family name of the 1 selected font:"
    assert page.model.rows[0].family_name == "Other"
    assert page.model.rows[1].family_name == "New Family"
