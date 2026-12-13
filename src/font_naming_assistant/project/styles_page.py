"""The Styles mapping page: the styles mapping (weights, widths, slopes, optical sizes)."""

from collections.abc import Callable
from functools import partial

from foundrytools_cli.lib.assistant.styles_mapping import (
    DEFAULT_ITALIC,
    DEFAULT_OBLIQUE,
    StylesMapping,
    StyleWords,
)
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QAbstractItemView,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from font_naming_assistant.project.session import ProjectSession
from font_naming_assistant.widgets.card import Card

#: The kinds of entries, with the class range of each (None: a list without classes).
WEIGHTS, WIDTHS, SLOPES, OPTICAL = "weights", "widths", "slopes", "optical"
CLASS_RANGES = {WEIGHTS: (1, 1000), WIDTHS: (1, 9)}
TITLES = {
    WEIGHTS: "Weights",
    WIDTHS: "Widths",
    SLOPES: "Slopes",
    OPTICAL: "Optical sizes",
}
HINTS = {
    WEIGHTS: "The words of each usWeightClass",
    WIDTHS: "The words of each usWidthClass",
    SLOPES: "The words of italic and oblique fonts",
    OPTICAL: "From the smallest to the largest",
}
NOTE = (
    "The words used for each class. Changing them does not change the rows: use "
    "Recalculate or edit the rows to apply them."
)


def words_from(short: str, long: str) -> StyleWords | None:
    """A (short, long) pair, ordered by length as the styles mapping keeps it; None if empty."""
    short, long = short.strip(), long.strip()
    if not short or not long:
        return None
    first, second = sorted((short, long), key=len)
    return first, second


class MappingTable(QTableWidget):
    """One kind of entries of the styles mapping, edited in place."""

    def __init__(self, kind: str, on_edited: Callable[[], None]) -> None:
        headers = (
            ["Class", "Short word", "Long word"]
            if kind in CLASS_RANGES
            else ["", "Short word", "Long word"]
        )
        super().__init__(0, len(headers))
        self.kind = kind
        self._on_edited = on_edited
        self._filling = False
        self.setHorizontalHeaderLabels(headers)
        self.verticalHeader().setVisible(False)
        self.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.setEditTriggers(
            QAbstractItemView.EditTrigger.DoubleClicked
            | QAbstractItemView.EditTrigger.EditKeyPressed
            | QAbstractItemView.EditTrigger.AnyKeyPressed
        )
        header = self.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        self.itemChanged.connect(self._item_changed)

    def fill(self, entries: list[tuple[str, StyleWords]]) -> None:
        self._filling = True
        self.setRowCount(len(entries))
        for row, (key, (short, long)) in enumerate(entries):
            first = QTableWidgetItem(key)
            if self.kind not in CLASS_RANGES:
                first.setFlags(first.flags() & ~Qt.ItemFlag.ItemIsEditable)
            self.setItem(row, 0, first)
            self.setItem(row, 1, QTableWidgetItem(short))
            self.setItem(row, 2, QTableWidgetItem(long))
        self._filling = False

    def entries(self) -> list[tuple[str, str, str]]:
        def text(row: int, column: int) -> str:
            item = self.item(row, column)
            return item.text() if item is not None else ""

        return [(text(r, 0), text(r, 1), text(r, 2)) for r in range(self.rowCount())]

    def _item_changed(self, _: QTableWidgetItem) -> None:
        if not self._filling:
            self._on_edited()


class StylesPage(QWidget):
    """Edits ``state.mapping``; invalid lines (an empty word, a class out of range or repeated)
    are shown in red and left out until fixed."""

    def __init__(self, session: ProjectSession) -> None:
        super().__init__()
        self.session = session
        self.tables: dict[str, MappingTable] = {}
        self.errors = QLabel()
        self.errors.setObjectName("collisionsBanner")
        self.errors.setWordWrap(True)
        self.errors.hide()
        note = QLabel(NOTE)
        note.setObjectName("projectStatus")
        note.setWordWrap(True)
        grid = QGridLayout()
        grid.setSpacing(12)
        for position, kind in enumerate((WEIGHTS, WIDTHS, SLOPES, OPTICAL)):
            table = MappingTable(kind, partial(self._edited, kind))
            self.tables[kind] = table
            card = Card(TITLES[kind], HINTS[kind])
            reset = QPushButton("Reset defaults")
            reset.setToolTip(f"Put back the default {TITLES[kind].lower()}")
            reset.clicked.connect(lambda _=False, k=kind: self.reset(k))
            card.header_actions.addWidget(reset)
            card.body.addWidget(table, stretch=1)
            if kind != SLOPES:
                buttons = QHBoxLayout()
                add = QPushButton("Add")
                add.clicked.connect(lambda _=False, k=kind: self.add_entry(k))
                remove = QPushButton("Remove")
                remove.setToolTip("Remove the selected lines")
                remove.clicked.connect(lambda _=False, k=kind: self.remove_selected(k))
                buttons.addWidget(add)
                buttons.addWidget(remove)
                buttons.addStretch()
                card.body.addLayout(buttons)
            grid.addWidget(card, position // 2, position % 2)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 8, 0, 0)
        layout.setSpacing(10)
        layout.addWidget(note)
        layout.addWidget(self.errors)
        layout.addLayout(grid, stretch=1)
        session.state_replaced.connect(self.load)
        self.load()

    @property
    def mapping(self) -> StylesMapping | None:
        state = self.session.state
        return state.mapping if state is not None else None

    def load(self) -> None:
        """Show the mapping of the open project."""
        mapping = self.mapping or StylesMapping()
        self.tables[WEIGHTS].fill([(str(k), v) for k, v in sorted(mapping.weights.items())])
        self.tables[WIDTHS].fill([(str(k), v) for k, v in sorted(mapping.widths.items())])
        self.tables[SLOPES].fill([("Italic", mapping.italic), ("Oblique", mapping.oblique)])
        self.tables[OPTICAL].fill(
            [(str(i), v) for i, v in enumerate(mapping.optical_sizes, start=1)]
        )
        self.errors.hide()
        self.setEnabled(self.mapping is not None)

    def add_entry(self, kind: str) -> None:
        table = self.tables[kind]
        table.blockSignals(True)
        row = table.rowCount()
        table.insertRow(row)
        key = "" if kind in CLASS_RANGES else str(row + 1)
        for column, text in enumerate((key, "", "")):
            item = QTableWidgetItem(text)
            if column == 0 and kind not in CLASS_RANGES:
                item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
            table.setItem(row, column, item)
        table.blockSignals(False)
        table.setCurrentCell(row, 0 if kind in CLASS_RANGES else 1)
        table.editItem(table.currentItem())

    def remove_selected(self, kind: str) -> None:
        table = self.tables[kind]
        rows = sorted({i.row() for i in table.selectedIndexes()}, reverse=True)
        if not rows:
            return
        for row in rows:
            table.removeRow(row)
        if kind == OPTICAL:
            for row in range(table.rowCount()):
                item = table.item(row, 0)
                if item is not None:
                    item.setText(str(row + 1))
        self._edited(kind)

    def reset(self, kind: str) -> None:
        mapping = self.mapping
        if mapping is None:
            return
        if kind == WEIGHTS:
            mapping.reset_weights()
        elif kind == WIDTHS:
            mapping.reset_widths()
        elif kind == OPTICAL:
            mapping.reset_optical_sizes()
        else:
            mapping.italic, mapping.oblique = DEFAULT_ITALIC, DEFAULT_OBLIQUE
        self.load()
        self.session.mark_changed()

    def _edited(self, kind: str) -> None:
        """Read a table back into the mapping, skipping (and listing) the invalid lines."""
        mapping = self.mapping
        if mapping is None:
            return
        problems: list[str] = []
        entries = self.tables[kind].entries()
        if kind in CLASS_RANGES:
            low, high = CLASS_RANGES[kind]
            values: dict[int, StyleWords] = {}
            for key, short, long in entries:
                try:
                    value = int(key)
                except ValueError:
                    problems.append(f"{TITLES[kind]}: '{key}' is not a number")
                    continue
                words = words_from(short, long)
                if not low <= value <= high:
                    problems.append(f"{TITLES[kind]}: {value} is not between {low} and {high}")
                elif value in values:
                    problems.append(f"{TITLES[kind]}: {value} is listed twice")
                elif words is None:
                    problems.append(f"{TITLES[kind]}: {value} needs a short and a long word")
                else:
                    values[value] = words
            if kind == WEIGHTS:
                mapping.weights = values
            else:
                mapping.widths = values
        else:
            pairs = []
            for key, short, long in entries:
                words = words_from(short, long)
                if words is None:
                    problems.append(f"{TITLES[kind]}: line {key} needs a short and a long word")
                else:
                    pairs.append(words)
            if kind == SLOPES:
                if len(pairs) == 2:
                    mapping.italic, mapping.oblique = pairs
            else:
                mapping.optical_sizes = pairs
        self.errors.setText("\n".join(problems))
        self.errors.setVisible(bool(problems))
        self.session.mark_changed()
