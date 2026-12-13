"""The rows of the fonts data as a Qt table model."""

from collections.abc import Callable, Iterable
from pathlib import PurePosixPath, PureWindowsPath
from typing import Any

from foundrytools_cli.lib.assistant.fonts_data import FontRow
from foundrytools_cli.lib.assistant.styles_mapping import StylesMapping
from PySide6.QtCore import QAbstractItemModel, QModelIndex, QPersistentModelIndex, Qt, Signal

from font_naming_assistant.project import edits

Index = QModelIndex | QPersistentModelIndex

#: (header, tooltip) of each column.
COLUMNS: tuple[tuple[str, str], ...] = (
    ("", "Fonts to write: only the checked fonts are written"),
    ("File", "The font file, relative to the fonts folder"),
    ("Width", "usWidthClass and its words"),
    ("Weight", "usWeightClass and its words"),
    ("Slope", "Italic or oblique words"),
    ("Optical size", "Optical size words"),
    ("Full name · now → after writing", "The full name (ID 4) now and after writing"),
)
SELECTED, FILE, WIDTH, WEIGHT, SLOPE, OPTICAL, NAME = range(len(COLUMNS))
#: The family is not a column (the rows are grouped by family), but it is edited like one.
FAMILY = 100
FLAGS = 101
EDITABLE = (WIDTH, WEIGHT, SLOPE, OPTICAL)
#: The :class:`~font_naming_assistant.project.state.RowNames` of a row, in the name column.
NAMES_ROLE = Qt.ItemDataRole.UserRole + 1
#: True on the rows of the families.
GROUP_ROLE = Qt.ItemDataRole.UserRole + 2


def words(long: str, short: str) -> str:
    """``Long (Short)``, or one of them when the other is empty or the same."""
    if long and short and long != short:
        return f"{long} ({short})"
    return long or short


def flags(row: FontRow) -> str:
    letters = (("B", row.is_bold), ("I", row.is_italic), ("O", row.is_oblique))
    return " ".join(letter for letter, on in letters if on)


def display_file_name(file_name: str) -> str:
    """
    The file as shown in the table: relative to the fonts folder, as the fonts data stores it.
    A path the fonts data keeps absolute (a font outside the folder, or a project written by
    another version) shows only the file name; the tooltip has the whole path.
    """
    if PureWindowsPath(file_name).is_absolute() or PurePosixPath(file_name).is_absolute():
        return PureWindowsPath(file_name).name
    return file_name


def cell_text(row: FontRow, column: int) -> str:
    if column == FILE:
        return display_file_name(row.file_name)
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


class RowsModel(QAbstractItemModel):
    """
    The fonts grouped by family: one top-level row per family (with a check box for all its
    fonts), the fonts under it. Fonts are named by their position in :attr:`rows` ("font
    indices"); :meth:`font_index` and :meth:`index_of` convert to and from model indices.
    Edits go through :meth:`apply`, which can change several fonts.
    """

    #: Rows were changed by an edit.
    edited = Signal()

    def __init__(self, rows: list[FontRow] | None = None) -> None:
        super().__init__()
        self._rows: list[FontRow] = rows or []
        self._groups: list[tuple[str, list[int]]] = []
        self._names: list[Any] = []
        self._collisions: set[int] = set()
        self.mapping = StylesMapping()
        #: Whether a font is shown: the check box of a family checks only its shown fonts.
        self.is_shown: Callable[[int], bool] = lambda _i: True
        self._group()

    # Structure ---------------------------------------------------------------------------------

    def _group(self) -> None:
        families: dict[str, list[int]] = {}
        for i, row in enumerate(self._rows):
            families.setdefault(row.family_name, []).append(i)
        self._groups = [
            (family, sorted(fonts, key=lambda i: self._rows[i].file_name.casefold()))
            for family, fonts in sorted(families.items(), key=lambda f: f[0].casefold())
        ]

    @property
    def rows(self) -> list[FontRow]:
        return self._rows

    @property
    def families(self) -> list[tuple[str, list[int]]]:
        """The families and their fonts, in display order."""
        return self._groups

    def set_rows(self, rows: list[FontRow]) -> None:
        self.beginResetModel()
        self._rows = rows
        self._names = []
        self._collisions = set()
        self._group()
        self.endResetModel()

    def set_names(self, names: list[Any], collisions: set[int]) -> None:
        """The names of each font after writing, and the fonts whose names collide."""
        self._names = names
        self._collisions = collisions
        self._emit_changed(range(len(self._rows)), NAME, NAME)

    def names(self, font: int) -> Any:
        return self._names[font] if font < len(self._names) else None

    def collides(self, font: int) -> bool:
        return font in self._collisions

    def row(self, index: int) -> FontRow:
        return self._rows[index]

    def font_index(self, index: Index) -> int | None:
        """The font of a model index; None for a family row."""
        if not index.isValid() or index.internalId() == 0:
            return None
        return self._groups[index.internalId() - 1][1][index.row()]

    def group_of(self, index: Index) -> int | None:
        """The family number of a family row; None for a font row."""
        if not index.isValid() or index.internalId() != 0:
            return None
        return index.row()

    def index_of(self, font: int, column: int = 0) -> QModelIndex:
        for g, (_family, fonts) in enumerate(self._groups):
            if font in fonts:
                return self.createIndex(fonts.index(font), column, g + 1)
        return QModelIndex()

    def group_index(self, group: int, column: int = 0) -> QModelIndex:
        return self.createIndex(group, column, 0)

    def index(self, row: int, column: int, parent: Index = QModelIndex()) -> QModelIndex:  # noqa: B008
        if column < 0 or column >= len(COLUMNS) or row < 0:
            return QModelIndex()
        if not parent.isValid():
            return self.createIndex(row, column, 0) if row < len(self._groups) else QModelIndex()
        if parent.internalId() != 0 or row >= len(self._groups[parent.row()][1]):
            return QModelIndex()
        return self.createIndex(row, column, parent.row() + 1)

    def parent(self, index: Index = QModelIndex()) -> QModelIndex:  # type: ignore[override]  # noqa: B008
        if not index.isValid() or index.internalId() == 0:
            return QModelIndex()
        return self.createIndex(index.internalId() - 1, 0, 0)

    def rowCount(self, parent: Index = QModelIndex()) -> int:  # noqa: B008, N802
        if not parent.isValid():
            return len(self._groups)
        if parent.internalId() == 0 and parent.column() == 0:
            return len(self._groups[parent.row()][1])
        return 0

    def columnCount(self, parent: Index = QModelIndex()) -> int:  # noqa: B008, N802
        return len(COLUMNS)

    # Data --------------------------------------------------------------------------------------

    def group_check_state(self, group: int) -> Qt.CheckState:
        fonts = [i for i in self._groups[group][1] if self.is_shown(i)] or self._groups[group][1]
        checked = sum(1 for i in fonts if self._rows[i].selected)
        if checked == 0:
            return Qt.CheckState.Unchecked
        if checked == len(fonts):
            return Qt.CheckState.Checked
        return Qt.CheckState.PartiallyChecked

    def data(self, index: Index, role: int = Qt.ItemDataRole.DisplayRole) -> Any:
        if not index.isValid():
            return None
        group = self.group_of(index)
        if group is not None:
            family, fonts = self._groups[group]
            if role == GROUP_ROLE:
                return True
            if index.column() != 0:
                return None
            if role == Qt.ItemDataRole.DisplayRole:
                return family
            if role == Qt.ItemDataRole.CheckStateRole:
                return self.group_check_state(group)
            if role == Qt.ItemDataRole.ToolTipRole:
                return f"{family}: {len(fonts)} font{'s' if len(fonts) != 1 else ''}"
            return None
        font = self.font_index(index)
        if font is None:
            return None
        row = self._rows[font]
        column = index.column()
        if role == GROUP_ROLE:
            return False
        if column == NAME:
            names = self.names(font)
            if role == NAMES_ROLE:
                return names
            if role == Qt.ItemDataRole.DisplayRole:
                return names.new if names is not None else ""
            if role == Qt.ItemDataRole.ToolTipRole and names is not None:
                lines = names.changes or ["Writing changes no name."]
                if font in self._collisions:
                    lines = ["Collides with another checked font.", *lines]
                return "\n".join([*lines, *(f"⚠ {w}" for w in names.warnings)])
            return None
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
        group = self.group_of(index)
        if group is not None:
            if index.column() != 0 or role != Qt.ItemDataRole.CheckStateRole:
                return False
            fonts = [i for i in self._groups[group][1] if self.is_shown(i)]
            return self.apply(fonts, SELECTED, Qt.CheckState(value) == Qt.CheckState.Checked)
        font = self.font_index(index)
        if font is None:
            return False
        if index.column() == SELECTED and role == Qt.ItemDataRole.CheckStateRole:
            return self.apply([font], SELECTED, Qt.CheckState(value) == Qt.CheckState.Checked)
        if role == Qt.ItemDataRole.EditRole and index.column() in EDITABLE:
            return self.apply([font], index.column(), value)
        return False

    def apply(self, rows: Iterable[int], column: int, value: Any) -> bool:
        """Apply an edit to several fonts at once. A new family moves the fonts to its group."""
        fonts = sorted(set(rows))
        if not fonts:
            return False
        if column == FAMILY:
            # The groups change: reset (the view keeps its selection by font, see FontsPage).
            self.beginResetModel()
            for i in fonts:
                apply_value(self._rows[i], column, value, self.mapping)
            self._group()
            self.endResetModel()
        else:
            for i in fonts:
                apply_value(self._rows[i], column, value, self.mapping)
            self._emit_changed(fonts, 0, len(COLUMNS) - 1)
        self.edited.emit()
        return True

    def _emit_changed(self, fonts: Iterable[int], first: int, last: int) -> None:
        groups: set[int] = set()
        for font in fonts:
            start = self.index_of(font, first)
            if start.isValid():
                self.dataChanged.emit(start, self.index_of(font, last))
                groups.add(start.internalId() - 1)
        for g in groups:
            self.dataChanged.emit(self.group_index(g, 0), self.group_index(g, 0))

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
        if self.group_of(index) is not None:
            if index.column() == 0:
                return Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsUserCheckable
            return Qt.ItemFlag.ItemIsEnabled
        flags = Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable
        if index.column() == SELECTED:
            flags |= Qt.ItemFlag.ItemIsUserCheckable
        elif index.column() in EDITABLE:
            flags |= Qt.ItemFlag.ItemIsEditable
        return flags
