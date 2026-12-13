"""The rows of the fonts data as a Qt table model."""

from collections.abc import Iterable
from typing import Any

from foundrytools_cli.lib.assistant.fonts_data import FontRow
from foundrytools_cli.lib.assistant.styles_mapping import StylesMapping
from PySide6.QtCore import QAbstractTableModel, QModelIndex, QPersistentModelIndex, Qt, Signal

from font_naming_assistant.project import edits

Index = QModelIndex | QPersistentModelIndex

#: (header, tooltip) of each column.
COLUMNS: tuple[tuple[str, str], ...] = (
    ("", "Selected: only the selected fonts are written"),
    ("File", "The font file, relative to the fonts folder"),
    ("Family", "Family name"),
    ("Width", "usWidthClass and its words"),
    ("Weight", "usWeightClass and its words"),
    ("Slope", "Italic or oblique words"),
    ("Optical size", "Optical size words"),
    ("Flags", "Style flags: Bold, Italic, Oblique"),
)
SELECTED, FILE, FAMILY, WIDTH, WEIGHT, SLOPE, OPTICAL, FLAGS = range(len(COLUMNS))
EDITABLE = (FAMILY, WIDTH, WEIGHT, SLOPE, OPTICAL)


def words(long: str, short: str) -> str:
    """``Long (Short)``, or one of them when the other is empty or the same."""
    if long and short and long != short:
        return f"{long} ({short})"
    return long or short


def flags(row: FontRow) -> str:
    letters = (("B", row.is_bold), ("I", row.is_italic), ("O", row.is_oblique))
    return " ".join(letter for letter, on in letters if on)


def cell_text(row: FontRow, column: int) -> str:
    if column == FILE:
        return row.file_name
    if column == FAMILY:
        return row.family_name
    if column == WIDTH:
        return f"{row.us_width_class} · {words(row.width, row.wdt)}"
    if column == WEIGHT:
        return f"{row.us_weight_class} · {words(row.weight, row.wgt)}"
    if column == SLOPE:
        return words(row.slope, row.slp)
    if column == OPTICAL:
        return words(row.optical, row.opt)
    if column == FLAGS:
        return flags(row)
    return ""


def edit_value(row: FontRow, column: int) -> Any:
    """The value an editor starts from."""
    return {
        FAMILY: row.family_name,
        WIDTH: row.us_width_class,
        WEIGHT: row.us_weight_class,
        SLOPE: edits.slope_of(row),
        OPTICAL: row.optical,
    }.get(column)


def apply_value(row: FontRow, column: int, value: Any, mapping: StylesMapping) -> None:
    """Change a row as the editor of a column asks."""
    if column == SELECTED:
        row.selected = bool(value)
    elif column == FAMILY:
        edits.set_family(row, str(value))
    elif column == WIDTH:
        edits.set_width(row, int(value), mapping)
    elif column == WEIGHT:
        edits.set_weight(row, int(value), mapping)
    elif column == SLOPE:
        edits.set_slope(row, str(value), mapping)
    elif column == OPTICAL:
        edits.set_optical(row, str(value), mapping)
    else:
        raise ValueError(f"Column {column} cannot be edited")


class RowsModel(QAbstractTableModel):
    """One line per font. Edits go through :meth:`apply`, which can change several rows."""

    #: Rows were changed by an edit.
    edited = Signal()

    def __init__(self, rows: list[FontRow] | None = None) -> None:
        super().__init__()
        self._rows: list[FontRow] = rows or []
        self.mapping = StylesMapping()

    @property
    def rows(self) -> list[FontRow]:
        return self._rows

    def set_rows(self, rows: list[FontRow]) -> None:
        self.beginResetModel()
        self._rows = rows
        self.endResetModel()

    def row(self, index: int) -> FontRow:
        return self._rows[index]

    def rowCount(self, parent: Index = QModelIndex()) -> int:  # noqa: B008, N802
        return 0 if parent.isValid() else len(self._rows)

    def columnCount(self, parent: Index = QModelIndex()) -> int:  # noqa: B008, N802
        return 0 if parent.isValid() else len(COLUMNS)

    def data(self, index: Index, role: int = Qt.ItemDataRole.DisplayRole) -> Any:
        if not index.isValid():
            return None
        row = self._rows[index.row()]
        column = index.column()
        if role == Qt.ItemDataRole.DisplayRole:
            return cell_text(row, column)
        if role == Qt.ItemDataRole.CheckStateRole and column == SELECTED:
            return Qt.CheckState.Checked if row.selected else Qt.CheckState.Unchecked
        if role == Qt.ItemDataRole.EditRole:
            return edit_value(row, column)
        if role == Qt.ItemDataRole.ToolTipRole and column == FILE:
            return row.file_name
        return None

    def setData(self, index: Index, value: Any, role: int = Qt.ItemDataRole.EditRole) -> bool:  # noqa: N802
        if not index.isValid():
            return False
        if index.column() == SELECTED and role == Qt.ItemDataRole.CheckStateRole:
            checked = Qt.CheckState(value) == Qt.CheckState.Checked
            return self.apply([index.row()], SELECTED, checked)
        if role == Qt.ItemDataRole.EditRole and index.column() in EDITABLE:
            return self.apply([index.row()], index.column(), value)
        return False

    def apply(self, rows: Iterable[int], column: int, value: Any) -> bool:
        """Apply an edit to several rows at once."""
        indices = sorted(set(rows))
        if not indices:
            return False
        for i in indices:
            apply_value(self._rows[i], column, value, self.mapping)
        last = len(COLUMNS) - 1
        self.dataChanged.emit(self.index(indices[0], 0), self.index(indices[-1], last))
        self.edited.emit()
        return True

    def headerData(  # noqa: N802
        self, section: int, orientation: Qt.Orientation, role: int = Qt.ItemDataRole.DisplayRole
    ) -> Any:
        if orientation != Qt.Orientation.Horizontal or not 0 <= section < len(COLUMNS):
            return None
        if role == Qt.ItemDataRole.DisplayRole:
            return COLUMNS[section][0]
        if role == Qt.ItemDataRole.ToolTipRole:
            return COLUMNS[section][1]
        return None

    def flags(self, index: Index) -> Qt.ItemFlag:
        if not index.isValid():
            return Qt.ItemFlag.NoItemFlags
        flags = Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable
        if index.column() == SELECTED:
            flags |= Qt.ItemFlag.ItemIsUserCheckable
        elif index.column() in EDITABLE:
            flags |= Qt.ItemFlag.ItemIsEditable
        return flags
