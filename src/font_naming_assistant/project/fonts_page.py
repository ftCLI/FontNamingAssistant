"""The Fonts tab: the table of the rows and, for the current row, the preview of the names."""

from PySide6.QtCore import Qt
from PySide6.QtGui import QBrush, QColor, QFont
from PySide6.QtWidgets import (
    QAbstractItemView,
    QHeaderView,
    QLabel,
    QSplitter,
    QTableView,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from font_naming_assistant.project.rows_model import SELECTED, RowsModel
from font_naming_assistant.project.state import ProjectState, preview_lines
from font_naming_assistant.widgets.styles import colors

PREVIEW_HEADERS = ("", "Now", "After writing")
NO_ROW = "Select a font to preview its names."


class PreviewPanel(QWidget):
    """The names and flags of a font, now and after writing; the changed values in bold."""

    def __init__(self) -> None:
        super().__init__()
        self.title = QLabel(NO_ROW)
        self.title.setObjectName("previewTitle")
        self.title.setWordWrap(True)
        self.table = QTableWidget(0, len(PREVIEW_HEADERS))
        self.table.setObjectName("previewTable")
        self.table.setHorizontalHeaderLabels(PREVIEW_HEADERS)
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        self.table.setWordWrap(False)
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        self.warnings = QLabel()
        self.warnings.setObjectName("previewWarnings")
        self.warnings.setWordWrap(True)
        self.warnings.hide()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.title)
        layout.addWidget(self.table, stretch=1)
        layout.addWidget(self.warnings)

    def clear(self) -> None:
        self.title.setText(NO_ROW)
        self.table.setRowCount(0)
        self.warnings.hide()

    def show_row(self, state: ProjectState, index: int) -> None:
        row = state.rows[index]
        self.title.setText(row.file_name)
        try:
            lines, warnings = preview_lines(state, row)
        except Exception as e:  # noqa: BLE001 - shown in the panel
            self.table.setRowCount(0)
            self._set_warnings([f"Cannot build the names: {e}"])
            return
        self.table.setRowCount(len(lines))
        changed_color = QBrush(QColor(colors().accent_text))
        for i, line in enumerate(lines):
            items = (
                QTableWidgetItem(line.label),
                QTableWidgetItem(line.current or "—"),
                QTableWidgetItem(line.new or "— (removed)" if line.current else line.new or "—"),
            )
            items[0].setForeground(QBrush(QColor(colors().text_muted)))
            if line.changed:
                font = QFont(items[2].font())
                font.setBold(True)
                items[2].setFont(font)
                items[2].setForeground(changed_color)
            for column, item in enumerate(items):
                item.setToolTip(item.text())
                self.table.setItem(i, column, item)
        self._set_warnings(warnings)

    def _set_warnings(self, warnings: list[str]) -> None:
        self.warnings.setText("\n".join(f"⚠ {w}" for w in warnings))
        self.warnings.setVisible(bool(warnings))


class FontsPage(QWidget):
    """The rows of the project; the preview follows the current row."""

    def __init__(self) -> None:
        super().__init__()
        self._state: ProjectState | None = None
        self._shown: int | None = None
        self.model = RowsModel()
        self.table = QTableView()
        self.table.setObjectName("rowsTable")
        self.table.setModel(self.model)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.table.verticalHeader().setVisible(False)
        self.table.setWordWrap(False)
        self.table.setAlternatingRowColors(True)
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        header.setStretchLastSection(True)
        header.setSectionResizeMode(SELECTED, QHeaderView.ResizeMode.Fixed)
        header.resizeSection(SELECTED, 28)
        self.table.selectionModel().selectionChanged.connect(self._on_selection)
        self.table.selectionModel().currentChanged.connect(self._on_selection)
        self.collisions = QLabel()
        self.collisions.setObjectName("collisionsBanner")
        self.collisions.setWordWrap(True)
        self.collisions.hide()
        self.preview = PreviewPanel()
        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.addWidget(self.table)
        splitter.addWidget(self.preview)
        splitter.setStretchFactor(0, 3)
        splitter.setStretchFactor(1, 2)
        splitter.setChildrenCollapsible(False)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 8, 0, 0)
        layout.addWidget(self.collisions)
        layout.addWidget(splitter, stretch=1)

    @property
    def state(self) -> ProjectState | None:
        return self._state

    def set_state(self, state: ProjectState) -> None:
        self._state = state
        self.model.set_rows(state.rows)
        self._shown = None
        self.preview.clear()
        collisions = state.project.find_collisions(state.rows, state.options)
        self.collisions.setText(
            "Names that would collide (nothing is written while there are any):\n"
            + "\n".join(f"• {c}" for c in collisions)
        )
        self.collisions.setVisible(bool(collisions))
        if state.rows:
            self.table.selectRow(0)

    def _on_selection(self, *_: object) -> None:
        current = self.table.selectionModel().currentIndex()
        row = current.row() if self._state is not None and current.isValid() else None
        if row == self._shown:
            return
        self._shown = row
        if self._state is None or row is None:
            self.preview.clear()
        else:
            self.preview.show_row(self._state, row)
