import json
from pathlib import Path

import pytest
from foundrytools_cli.lib.assistant.fonts_data import SOURCE_FILE_NAME
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QWidget
from pytestqt.qtbot import QtBot

from font_naming_assistant.project.fonts_page import FontsPage
from font_naming_assistant.project.loader import ProjectLoader
from font_naming_assistant.project.rows_model import (
    FAMILY,
    NAME,
    NAMES_ROLE,
    SELECTED,
    SLOPE,
    WEIGHT,
)
from font_naming_assistant.project.session import ProjectSession
from font_naming_assistant.project.state import ProjectState, Source, open_project


def make_page(qtbot: QtBot, folder: Path, answer: bool = True) -> FontsPage:
    session = ProjectSession()
    page = FontsPage(session, ask=lambda *_: answer)
    qtbot.addWidget(page)
    session.set_state(open_project(folder))
    return page


def test_page_groups_the_fonts_by_family(qtbot: QtBot, fonts_folder: Path) -> None:
    page = make_page(qtbot, fonts_folder)
    model = page.model
    assert [family for family, _ in model.families] == ["IBM Plex Sans", "Source Sans 3"]
    assert model.rowCount() == 2
    source = model.group_index(1)
    assert model.rowCount(source) == 2
    assert [model.font_index(model.index(i, 0, source)) for i in range(2)] == [1, 2]
    assert model.font_index(source) is None
    assert page.table.isFirstColumnSpanned(1, source.parent())
    # Nothing is selected at first: the selection bar is hidden.
    assert page.selected_rows() == []
    assert page.bar.isHidden()


def test_name_column_shows_now_and_after(qtbot: QtBot, fonts_folder: Path) -> None:
    page = make_page(qtbot, fonts_folder)
    assert not page.session.dirty
    index = page.model.index_of(0, NAME)
    names = index.data(NAMES_ROLE)
    assert names.current == "IBM Plex Sans Bold" and not names.changed
    page.model.apply([0], FAMILY, "Renamed Sans")
    assert page.session.dirty
    names = page.model.index_of(0, NAME).data(NAMES_ROLE)
    assert names.new == "Renamed Sans Bold" and names.changed
    assert any(line.startswith("Full name (ID 4)") for line in names.changes)
    # The font moved to its new family.
    assert [family for family, _ in page.model.families] == ["Renamed Sans", "Source Sans 3"]


def test_collisions_are_marked_on_the_rows(qtbot: QtBot, fonts_folder: Path) -> None:
    page = make_page(qtbot, fonts_folder)
    assert not any(page.model.collides(i) for i in range(3))
    page.model.apply([0, 1, 2], FAMILY, "Same")
    page.model.apply([0, 1, 2], WEIGHT, 400)
    page.model.apply([0, 1, 2], SLOPE, "upright")
    assert all(page.model.collides(i) for i in range(3))
    tooltip = page.model.index_of(0, NAME).data(Qt.ItemDataRole.ToolTipRole)
    assert tooltip.startswith("Collides with another checked font.")
    # Unchecked fonts are not written: they don't collide.
    page.model.apply([1, 2], SELECTED, False)
    assert not any(page.model.collides(i) for i in range(3))


def test_only_changed_filter(qtbot: QtBot, fonts_folder: Path) -> None:
    page = make_page(qtbot, fonts_folder)
    changed = [i for i in range(3) if page.model.names(i).changed]
    page.only_changed.setChecked(True)
    assert page.visible_rows() == changed
    page.only_changed.setChecked(False)
    assert page.visible_rows() == [0, 1, 2]


def _pick(menu: object, label: str) -> None:
    from PySide6.QtWidgets import QMenu

    assert isinstance(menu, QMenu)
    action = next(a for a in menu.actions() if a.text() == label)
    action.trigger()


def test_choices_menu_applies_to_all_selected_rows(qtbot: QtBot, fonts_folder: Path) -> None:
    page = make_page(qtbot, fonts_folder)
    menu = page.choices_menu([0, 1, 2], WEIGHT)
    labels = [a.text() for a in menu.actions()]
    assert "300 · Light (Lt)" in labels
    # 700 and 400: no value is marked as the current one.
    assert not any(a.font().bold() for a in menu.actions())
    _pick(menu, "300 · Light (Lt)")
    assert {(r.us_weight_class, r.weight) for r in page.model.rows} == {(300, "Light")}
    assert page.session.dirty
    menu = page.choices_menu([0], WEIGHT)
    current = [a.text() for a in menu.actions() if a.font().bold()]
    assert current == ["300 · Light (Lt)"]
    _pick(page.choices_menu([2], SLOPE), "Oblique")
    rows = page.model.rows
    assert rows[2].is_oblique and rows[2].slope == "Oblique"
    assert not rows[0].is_oblique


def test_click_on_a_value_opens_its_menu_for_the_selection(
    qtbot: QtBot, fonts_folder: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from PySide6.QtWidgets import QMenu

    page = make_page(qtbot, fonts_folder)
    page.resize(1100, 500)
    page.show()
    qtbot.waitExposed(page)
    opened: list[list[str]] = []

    def fake_exec(menu: QMenu, _position: object) -> None:
        opened.append([a.text() for a in menu.actions()])

    monkeypatch.setattr(page, "exec_menu", fake_exec)
    page.select_fonts([1, 2])
    cell = page.table.visualRect(page.model.index_of(2, WEIGHT))
    qtbot.mouseClick(page.table.viewport(), Qt.MouseButton.LeftButton, pos=cell.center())
    assert opened and "400 · Regular (Rg)" in opened[0]
    # The click did not change the selected rows.
    assert page.selected_rows() == [1, 2]


def test_select_all_is_tri_state_and_follows_the_filter(qtbot: QtBot, fonts_folder: Path) -> None:
    from PySide6.QtCore import Qt

    page = make_page(qtbot, fonts_folder)
    assert all(r.selected for r in page.model.rows)
    assert page.select_all.checkState() == Qt.CheckState.Checked
    page.select_all.click()
    assert not any(r.selected for r in page.model.rows)
    assert page.select_all.checkState() == Qt.CheckState.Unchecked
    page.model.setData(page.model.index_of(0, SELECTED), 2, 10)  # CheckStateRole, checked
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
        page.select_fonts([1])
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
    cell = page.table.visualRect(page.model.index_of(1, SELECTED))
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


def test_family_check_box_is_tri_state(qtbot: QtBot, fonts_folder: Path) -> None:
    page = make_page(qtbot, fonts_folder)
    model = page.model
    source = model.group_index(1)
    state = Qt.ItemDataRole.CheckStateRole
    assert source.data(state) == Qt.CheckState.Checked
    model.apply([1], SELECTED, False)
    assert source.data(state) == Qt.CheckState.PartiallyChecked
    # A click on a partly checked family checks all its fonts.
    model.setData(source, Qt.CheckState.Checked.value, state)
    assert [r.selected for r in model.rows] == [True, True, True]
    model.setData(source, Qt.CheckState.Unchecked.value, state)
    assert [r.selected for r in model.rows] == [True, False, False]
    assert source.data(state) == Qt.CheckState.Unchecked


def test_selection_bar_edits_all_the_selected_rows(qtbot: QtBot, fonts_folder: Path) -> None:
    page = make_page(qtbot, fonts_folder)
    page.resize(1100, 500)
    page.show()
    qtbot.waitExposed(page)
    bar = page.bar
    page.select_fonts([1])
    assert bar.isVisible() and bar.count.text() == "1 selected for editing"
    weight = bar.choice_buttons[WEIGHT]
    assert weight.text() == "400 · Regular (Rg)"
    page.select_fonts([0, 1, 2])
    assert bar.count.text() == "3 selected for editing"
    assert weight.text() == "Weight"  # 700 and 400: the placeholder shows
    _pick(page.choices_menu(page.selected_rows(), WEIGHT), "600 · SemiBold (SBd)")
    assert {r.us_weight_class for r in page.model.rows} == {600}
    assert page.session.dirty
    assert weight.text() == "600 · SemiBold (SBd)"
    bar.close_button.click()
    assert page.selected_rows() == [] and bar.isHidden()


def test_set_family_keeps_the_selection(qtbot: QtBot, fonts_folder: Path) -> None:
    answers = ["New Family", None, "  "]
    asked: list[tuple[str, str]] = []

    def ask_text(_parent: QWidget, question: str, text: str) -> str | None:
        asked.append((question, text))
        return answers.pop(0)

    session = ProjectSession()
    page = FontsPage(session, ask=lambda *_: True, ask_text=ask_text)
    qtbot.addWidget(page)
    session.set_state(open_project(fonts_folder))
    page.select_fonts([0, 2])
    page.bar.family_button.click()
    assert asked[0][0] == "Family name of the 2 selected fonts:"
    families = [r.family_name for r in page.model.rows]
    assert families == ["New Family", "Source Sans 3", "New Family"]
    # The fonts moved to the new group and are still selected.
    assert page.selected_rows() == [0, 2]
    assert [f for f, _ in page.model.families] == ["New Family", "Source Sans 3"]
    # Cancel and an empty name change nothing.
    page.bar.family_button.click()
    page.bar.family_button.click()
    assert [r.family_name for r in page.model.rows] == families
