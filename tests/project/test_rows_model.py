from foundrytools_cli.lib.assistant.fonts_data import FontRow
from PySide6.QtCore import Qt

from font_naming_assistant.project.rows_model import (
    COLUMNS,
    FAMILY,
    FILE,
    FLAGS,
    SELECTED,
    SLOPE,
    WEIGHT,
    RowsModel,
    cell_text,
    words,
)


def _row(**changes: object) -> FontRow:
    values: dict[str, object] = {
        "file_name": "A-BoldItalic.otf",
        "family_name": "A",
        "is_bold": True,
        "is_italic": True,
        "is_oblique": False,
        "us_width_class": 5,
        "wdt": "Nor",
        "width": "Normal",
        "us_weight_class": 700,
        "wgt": "Bd",
        "weight": "Bold",
        "slp": "It",
        "slope": "Italic",
    }
    values.update(changes)
    return FontRow(**values)  # type: ignore[arg-type]


def test_words() -> None:
    assert words("Bold", "Bd") == "Bold (Bd)"
    assert words("Bold", "Bold") == "Bold"
    assert words("", "Bd") == "Bd"


def test_model(qapp: object) -> None:
    model = RowsModel([_row(), _row(file_name="B.otf", selected=False, is_bold=False)])
    # One family, two fonts under it.
    assert model.rowCount() == 1 and model.columnCount() == len(COLUMNS)
    family = model.group_index(0)
    assert family.data() == "A" and model.rowCount(family) == 2
    assert family.data(Qt.ItemDataRole.CheckStateRole) == Qt.CheckState.PartiallyChecked
    assert not model.flags(family) & Qt.ItemFlag.ItemIsSelectable
    first, second = model.index_of(0, WEIGHT), model.index_of(1, WEIGHT)
    assert first.parent() == family and model.font_index(second) == 1
    assert model.data(first) == "700 · Bold (Bd)"
    assert model.data(model.index_of(0, SLOPE)) == "Italic (It)"
    assert cell_text(model.rows[0], FLAGS) == "B I"
    assert cell_text(model.rows[1], FLAGS) == "I"
    checked = model.data(model.index_of(0, SELECTED), Qt.ItemDataRole.CheckStateRole)
    unchecked = model.data(model.index_of(1, SELECTED), Qt.ItemDataRole.CheckStateRole)
    assert checked == Qt.CheckState.Checked and unchecked == Qt.CheckState.Unchecked
    assert model.headerData(WEIGHT, Qt.Orientation.Horizontal) == "Weight"
    assert model.flags(first) & Qt.ItemFlag.ItemIsEditable
    assert not model.flags(model.index_of(0, FILE)) & Qt.ItemFlag.ItemIsEditable
    assert model.flags(model.index_of(0, SELECTED)) & Qt.ItemFlag.ItemIsUserCheckable


def test_family_edit_regroups(qapp: object) -> None:
    model = RowsModel([_row(), _row(file_name="B.otf", family_name="B")])
    assert [f for f, _ in model.families] == ["A", "B"]
    model.apply([1], FAMILY, "A")
    assert model.families == [("A", [0, 1])]


def test_display_file_name_hides_absolute_folders() -> None:
    from font_naming_assistant.project.rows_model import display_file_name

    assert display_file_name("sub/Font-Bold.otf") == "sub/Font-Bold.otf"
    assert display_file_name(r"C:\Users\me\fonts\Font-Bold.ttf") == "Font-Bold.ttf"
    assert display_file_name("C:/Users/me/fonts/Font-Bold.ttf") == "Font-Bold.ttf"
    assert display_file_name("/home/me/fonts/Font-Bold.ttf") == "Font-Bold.ttf"
