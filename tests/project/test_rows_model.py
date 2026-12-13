from foundrytools_cli.lib.assistant.fonts_data import FontRow
from PySide6.QtCore import Qt

from font_naming_assistant.project.rows_model import (
    COLUMNS,
    FLAGS,
    SELECTED,
    SLOPE,
    WEIGHT,
    RowsModel,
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
    assert model.rowCount() == 2 and model.columnCount() == len(COLUMNS)
    assert model.data(model.index(0, WEIGHT)) == "700 · Bold (Bd)"
    assert model.data(model.index(0, SLOPE)) == "Italic (It)"
    assert model.data(model.index(0, FLAGS)) == "B I"
    assert model.data(model.index(1, FLAGS)) == "I"
    checked = model.data(model.index(0, SELECTED), Qt.ItemDataRole.CheckStateRole)
    unchecked = model.data(model.index(1, SELECTED), Qt.ItemDataRole.CheckStateRole)
    assert checked == Qt.CheckState.Checked and unchecked == Qt.CheckState.Unchecked
    assert model.headerData(WEIGHT, Qt.Orientation.Horizontal) == "Weight"
    assert model.flags(model.index(0, WEIGHT)) & Qt.ItemFlag.ItemIsEditable
    assert not model.flags(model.index(0, FLAGS)) & Qt.ItemFlag.ItemIsEditable
    assert model.flags(model.index(0, SELECTED)) & Qt.ItemFlag.ItemIsUserCheckable
