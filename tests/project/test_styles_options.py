from pathlib import Path

from PySide6.QtWidgets import QTableWidgetItem
from pytestqt.qtbot import QtBot

from font_naming_assistant.project.options_page import OptionsPage
from font_naming_assistant.project.session import ProjectSession
from font_naming_assistant.project.state import default_options, open_project
from font_naming_assistant.project.styles_page import (
    OPTICAL,
    SLOPES,
    WEIGHTS,
    WIDTHS,
    StylesPage,
    words_from,
)


def _session(folder: Path) -> ProjectSession:
    session = ProjectSession()
    session.set_state(open_project(folder))
    return session


def test_words_from() -> None:
    assert words_from("Bold", "Bd") == ("Bd", "Bold")
    assert words_from(" ", "Bold") is None


def test_styles_page_edits_the_mapping(qtbot: QtBot, fonts_folder: Path) -> None:
    session = _session(fonts_folder)
    page = StylesPage(session)
    qtbot.addWidget(page)
    state = session.state
    assert state is not None
    weights = page.tables[WEIGHTS]
    assert weights.rowCount() == len(state.mapping.weights)

    # Edit a word.
    row = next(r for r in range(weights.rowCount()) if weights.item(r, 0).text() == "400")
    weights.item(row, 2).setText("Normal")
    assert state.mapping.weights[400] == ("Rg", "Normal")
    assert session.dirty

    # Add a class, then a broken line is reported and left out.
    page.add_entry(WEIGHTS)
    new = weights.rowCount() - 1
    weights.blockSignals(True)
    weights.setItem(new, 1, QTableWidgetItem("SBk"))
    weights.setItem(new, 2, QTableWidgetItem("SemiBook"))
    weights.blockSignals(False)
    weights.setItem(new, 0, QTableWidgetItem("375"))
    assert state.mapping.weights[375] == ("SBk", "SemiBook")
    weights.item(new, 0).setText("2000")
    assert 2000 not in state.mapping.weights
    assert not page.errors.isHidden() and "between 1 and 1000" in page.errors.text()

    # Remove it and reset.
    weights.selectRow(new)
    page.remove_selected(WEIGHTS)
    assert page.errors.isHidden()
    page.reset(WEIGHTS)
    assert state.mapping.weights[400] == ("Rg", "Regular")


def test_styles_page_slopes_widths_optical(qtbot: QtBot, fonts_folder: Path) -> None:
    session = _session(fonts_folder)
    page = StylesPage(session)
    qtbot.addWidget(page)
    state = session.state
    assert state is not None
    page.tables[SLOPES].item(0, 2).setText("Kursiv")
    assert state.mapping.italic == ("It", "Kursiv")
    page.tables[WIDTHS].item(0, 0).setText("5")  # 1 -> 5 duplicates Normal
    assert "listed twice" in page.errors.text()
    optical = page.tables[OPTICAL]
    count = optical.rowCount()
    optical.selectRow(0)
    page.remove_selected(OPTICAL)
    assert len(state.mapping.optical_sizes) == count - 1
    assert optical.item(0, 0).text() == "1"
    page.reset(OPTICAL)
    page.reset(SLOPES)
    assert state.mapping.italic == ("It", "Italic")


def test_options_page(qtbot: QtBot, fonts_folder: Path) -> None:
    session = _session(fonts_folder)
    page = OptionsPage(session)
    qtbot.addWidget(page)
    state = session.state
    assert state is not None
    assert page.linked.isChecked()
    assert (page.linked_regular.value(), page.linked_bold.value()) == (400, 700)

    page.linked_regular.setValue(300)
    page.linked_bold.setValue(600)
    assert state.options.linked_styles == (300, 600)
    page.linked_bold.setValue(300)
    assert not page.linked_error.isHidden()
    assert state.options.linked_styles == (300, 600)  # unchanged while invalid
    page.linked.setChecked(False)
    assert state.options.linked_styles is None

    page.elidable["weight"][0].setText("Book")
    page.exclude.boxes[3].setChecked(True)
    page.shorten["shorten_weight"].boxes[6].setChecked(True)
    page.flags["super_family"].setChecked(True)
    assert state.options.weight_elidable == "Book"
    assert state.options.exclude_name_ids == {3}
    assert state.options.shorten_weight == {6}
    assert state.options.super_family
    assert session.dirty

    page.reset()
    assert state.options == default_options()
    assert page.linked.isChecked() and not page.flags["super_family"].isChecked()
