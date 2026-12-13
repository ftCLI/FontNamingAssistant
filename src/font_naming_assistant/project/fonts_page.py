"""The Fonts tab: the table of the rows and, for the current row, the preview of the names."""

import copy
from collections.abc import Callable

from foundrytools_cli.lib.assistant.fonts_data import SOURCES, FontRow
from PySide6.QtCore import QPoint, Qt
from PySide6.QtGui import QBrush, QColor, QFont
from PySide6.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
    QHBoxLayout,
    QHeaderView,
    QInputDialog,
    QLabel,
    QLineEdit,
    QListWidget,
    QMenu,
    QMessageBox,
    QPushButton,
    QSplitter,
    QTableView,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from font_naming_assistant.project.delegate import RowsDelegate
from font_naming_assistant.project.inspector import Inspector
from font_naming_assistant.project.rows_model import (
    FAMILY,
    FILE,
    OPTICAL,
    SELECTED,
    SLOPE,
    WEIGHT,
    WIDTH,
    RowsModel,
    cell_text,
)
from font_naming_assistant.project.session import ProjectSession
from font_naming_assistant.project.state import ProjectState, preview_lines
from font_naming_assistant.project.tasks import run_in_thread
from font_naming_assistant.widgets.styles import colors

PREVIEW_HEADERS = ("", "Now", "After writing")
NO_ROW = "Select a font to preview its names."
REBUILD_QUESTION = "Rebuild all the rows from the fonts? The changes made to the rows are lost."


def ask(parent: QWidget, question: str) -> bool:
    """Ask a yes/no question (replaced in tests)."""
    answer = QMessageBox.question(parent, "Font Naming Assistant", question)
    return answer == QMessageBox.StandardButton.Yes


def ask_text(parent: QWidget, question: str, text: str) -> str | None:
    """Ask for a line of text; None when cancelled (replaced in tests)."""
    value, ok = QInputDialog.getText(
        parent, "Font Naming Assistant", question, QLineEdit.EchoMode.Normal, text
    )
    return value if ok else None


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


class CollisionsBanner(QWidget):
    """One line with the number of name collisions; the list opens below it, scrolling."""

    def __init__(self) -> None:
        super().__init__()
        self.setObjectName("collisionsBanner")
        # A plain QWidget paints a style sheet background only with this attribute.
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.summary = QLabel()
        self.summary.setObjectName("collisionsText")
        self.toggle = QPushButton("Show")
        self.toggle.setObjectName("collisionsToggle")
        self.toggle.setCheckable(True)
        self.toggle.toggled.connect(self._toggled)
        self.details = QListWidget()
        self.details.setObjectName("collisionsList")
        self.details.setMaximumHeight(160)
        self.details.setWordWrap(True)
        self.details.hide()
        top = QHBoxLayout()
        top.setContentsMargins(0, 0, 0, 0)
        top.addWidget(self.summary, stretch=1)
        top.addWidget(self.toggle)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 6, 8, 6)
        layout.setSpacing(6)
        layout.addLayout(top)
        layout.addWidget(self.details)

    def set_collisions(self, collisions: list[str]) -> None:
        count = len(collisions)
        self.summary.setText(
            f"{count} name collision{'s' if count != 1 else ''}: "
            "nothing is written while names collide."
        )
        self.details.clear()
        self.details.addItems(collisions)
        self.setVisible(bool(collisions))

    def text(self) -> str:
        """The summary and the collisions, one per line."""
        items = [self.details.item(i).text() for i in range(self.details.count())]
        return "\n".join([self.summary.text(), *items])

    def _toggled(self, shown: bool) -> None:
        self.details.setVisible(shown)
        self.toggle.setText("Hide" if shown else "Show")


class FontsPage(QWidget):
    """The rows of the project, and the inspector of the selected rows with their preview.

    The check boxes choose the fonts to write; the selected (highlighted) rows are the ones the
    inspector edits. "Select all" checks or unchecks the rows the filter shows.
    """

    def __init__(
        self,
        session: ProjectSession,
        ask: Callable[[QWidget, str], bool] = ask,
        ask_text: Callable[[QWidget, str, str], str | None] = ask_text,
    ) -> None:
        super().__init__()
        self.session = session
        self._ask = ask
        self._ask_text = ask_text
        self._shown: int | None = None
        self.model = RowsModel()
        self.table = QTableView()
        self.table.setObjectName("rowsTable")
        self.table.setModel(self.model)
        self.table.setItemDelegate(RowsDelegate(self.selected_rows, self.table))
        self.table.setEditTriggers(
            QAbstractItemView.EditTrigger.DoubleClicked
            | QAbstractItemView.EditTrigger.EditKeyPressed
            | QAbstractItemView.EditTrigger.AnyKeyPressed
        )
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.table.verticalHeader().setVisible(False)
        self.table.setWordWrap(False)
        self.table.setAlternatingRowColors(True)
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        header.setStretchLastSection(True)
        header.setSectionResizeMode(SELECTED, QHeaderView.ResizeMode.Fixed)
        header.resizeSection(SELECTED, 36)
        self.table.selectionModel().selectionChanged.connect(self._on_selection)
        self.table.selectionModel().currentChanged.connect(self._on_selection)
        self.model.edited.connect(self.session.mark_changed)
        self.table.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.table.customContextMenuRequested.connect(self._show_context_menu)

        self.heading = QLabel("Fonts")
        self.heading.setObjectName("pageTitle")
        self.summary = QLabel()
        self.summary.setObjectName("projectStatus")
        self.select_all = QCheckBox("Select all")
        self.select_all.setTristate(True)
        self.select_all.setToolTip("Check or uncheck all the fonts the filter shows")
        self.select_all.clicked.connect(self._toggle_visible_checks)
        self.filter_edit = QLineEdit()
        self.filter_edit.setPlaceholderText("Filter by file, family or style")
        self.filter_edit.setClearButtonEnabled(True)
        self.filter_edit.textChanged.connect(self._apply_filter)
        self.family_button = QPushButton("Set family…")
        self.family_button.setToolTip("Give the same family name to all the checked fonts")
        self.family_button.clicked.connect(self.set_family_of_checked)
        self.recalc_button = QPushButton("Recalculate from…")
        self.recalc_button.setToolTip(
            "Rebuild the style words of the checked fonts from a name of the font"
        )
        self.recalc_menu = QMenu(self.recalc_button)
        for source, label in SOURCES.items():
            action = self.recalc_menu.addAction(label)
            action.triggered.connect(lambda _=False, s=source: self.recalc(s))
        self.recalc_button.setMenu(self.recalc_menu)
        self.rebuild_button = QPushButton("Rebuild from fonts")
        self.rebuild_button.setToolTip("Read all the rows again from the fonts")
        self.rebuild_button.clicked.connect(self.rebuild)
        self.busy_label = QLabel()
        self.busy_label.setObjectName("projectStatus")
        title_row = QHBoxLayout()
        title_row.setSpacing(10)
        title_row.addWidget(self.heading)
        title_row.addWidget(self.summary, stretch=1)
        title_row.addWidget(self.busy_label)
        toolbar = QHBoxLayout()
        toolbar.setSpacing(10)
        toolbar.addWidget(self.select_all)
        toolbar.addWidget(self.filter_edit, stretch=1)
        toolbar.addWidget(self.family_button)
        toolbar.addWidget(self.recalc_button)
        toolbar.addWidget(self.rebuild_button)

        self.collisions = CollisionsBanner()
        self.collisions.hide()
        self.preview = PreviewPanel()
        self.inspector = Inspector(self.model, self.selected_rows, self.preview)
        self.inspector.setMinimumWidth(360)
        left = QWidget()
        left.setObjectName("panelCard")
        # A plain QWidget paints a style sheet background only with this attribute.
        left.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        left_layout = QVBoxLayout(left)
        left_layout.setContentsMargins(16, 12, 16, 16)
        left_layout.setSpacing(10)
        left_layout.addLayout(title_row)
        left_layout.addLayout(toolbar)
        left_layout.addWidget(self.collisions)
        left_layout.addWidget(self.table, stretch=1)
        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.addWidget(left)
        splitter.addWidget(self.inspector)
        splitter.setStretchFactor(0, 3)
        splitter.setStretchFactor(1, 2)
        splitter.setChildrenCollapsible(False)
        splitter.setSizes([700, 400])
        splitter.setHandleWidth(12)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 12, 16, 12)
        layout.addWidget(splitter, stretch=1)

        self.model.dataChanged.connect(self._update_checks)
        self.model.modelReset.connect(self._update_checks)
        self.session.state_replaced.connect(self._on_state_replaced)
        self.session.changed.connect(self.refresh)
        self._set_busy("")

    @property
    def state(self) -> ProjectState | None:
        return self.session.state

    def selected_rows(self) -> list[int]:
        """The rows highlighted in the table."""
        return sorted(i.row() for i in self.table.selectionModel().selectedRows())

    def visible_rows(self) -> list[int]:
        """The rows the filter shows."""
        return [i for i in range(self.model.rowCount()) if not self.table.isRowHidden(i)]

    def checked_rows(self) -> list[int]:
        """The rows whose check box is on: the fonts to write."""
        return [i for i, row in enumerate(self.model.rows) if row.selected]

    def set_checked(self, checked: bool) -> None:
        """Check or uncheck the rows the filter shows."""
        self.model.apply(self.visible_rows(), SELECTED, checked)

    def visible_check_state(self) -> Qt.CheckState:
        rows = self.visible_rows()
        checked = sum(1 for i in rows if self.model.rows[i].selected)
        if checked == 0:
            return Qt.CheckState.Unchecked
        if checked == len(rows):
            return Qt.CheckState.Checked
        return Qt.CheckState.PartiallyChecked

    def _toggle_visible_checks(self) -> None:
        # A click on a partly or not checked box checks all; on a checked one, unchecks all.
        self.set_checked(self.visible_check_state() != Qt.CheckState.Checked)

    def _update_checks(self, *_: object) -> None:
        rows = self.model.rows
        visible = self.visible_rows()
        self.select_all.blockSignals(True)
        self.select_all.setCheckState(self.visible_check_state())
        self.select_all.blockSignals(False)
        self.select_all.setEnabled(bool(visible))
        checked = sum(1 for row in rows if row.selected)
        parts = [f"{checked} of {len(rows)} to write"] if rows else []
        if len(visible) != len(rows):
            parts.append(f"{len(visible)} shown")
        selected = len(self.selected_rows())
        if selected:
            parts.append(f"{selected} selected")
        self.summary.setText(" · ".join(parts))

    def _apply_filter(self, text: str = "") -> None:
        needle = (text or self.filter_edit.text()).strip().casefold()
        for i, row in enumerate(self.model.rows):
            haystack = " ".join(
                cell_text(row, column) for column in (FILE, FAMILY, WIDTH, WEIGHT, SLOPE, OPTICAL)
            ).casefold()
            self.table.setRowHidden(i, bool(needle) and needle not in haystack)
        self._update_checks()

    def set_family_of_checked(self) -> None:
        self.set_family(self.checked_rows(), "checked")

    def set_family_of_selected(self) -> None:
        self.set_family(self.selected_rows(), "selected")

    def set_family(self, rows: list[int], which: str) -> None:
        """Ask for a family name and give it to the rows."""
        if not rows:
            QMessageBox.information(self, "Font Naming Assistant", f"No {which} fonts.")
            return
        names = {self.model.rows[i].family_name for i in rows}
        current = names.pop() if len(names) == 1 else self.model.rows[rows[0]].family_name
        count = len(rows)
        question = f"Family name of the {count} {which} font{'s' if count != 1 else ''}:"
        value = self._ask_text(self, question, current)
        if value is None or not value.strip():
            return
        self.model.apply(rows, FAMILY, value)

    def _show_context_menu(self, position: QPoint) -> None:
        if self.state is None or not self.selected_rows():
            return
        menu = QMenu(self.table)
        count = len(self.selected_rows())
        menu.addAction(
            f"Set family of the {count} selected row{'s' if count != 1 else ''}…",
            self.set_family_of_selected,
        )
        menu.addSeparator()
        menu.addAction("Check the selected rows", lambda: self._check_selected(True))
        menu.addAction("Uncheck the selected rows", lambda: self._check_selected(False))
        menu.exec(self.table.viewport().mapToGlobal(position))

    def _check_selected(self, checked: bool) -> None:
        self.model.apply(self.selected_rows(), SELECTED, checked)

    def recalc(self, source: int) -> None:
        """Rebuild the style words of the checked rows from a string of their font."""
        state = self.state
        if state is None:
            return
        rows = copy.deepcopy(state.rows)
        errors: list[str] = []

        def work() -> list[FontRow]:
            state.project.recalc_rows(
                rows, source, state.mapping, on_error=lambda f, e: errors.append(f"{f}: {e}")
            )
            return rows

        self._run(work, errors)

    def rebuild(self) -> None:
        """Read all the rows again from the fonts, after asking."""
        state = self.state
        if state is None or not self._ask(self, REBUILD_QUESTION):
            return
        errors: list[str] = []

        def work() -> list[FontRow]:
            return state.project.scan_rows(
                state.mapping, on_error=lambda f, e: errors.append(f"{f}: {e}")
            )

        self._run(work, errors)

    def _run(self, work: Callable[[], list[FontRow]], errors: list[str]) -> None:
        self._set_busy("Reading the fonts…")

        def done(rows: list[FontRow]) -> None:
            self._set_busy("")
            self.session.replace_rows(rows)
            if errors:
                self.busy_label.setText(f"{len(errors)} font(s) could not be read")
                self.busy_label.setToolTip("\n".join(errors))

        def failed(message: str) -> None:
            self._set_busy("")
            self.busy_label.setText(message)

        run_in_thread(work, done, failed, self)

    def _set_busy(self, text: str) -> None:
        self.busy_label.setText(text)
        self.busy_label.setToolTip("")
        enabled = not text and self.state is not None
        for button in (self.family_button, self.recalc_button, self.rebuild_button):
            button.setEnabled(enabled)

    def _on_state_replaced(self) -> None:
        state = self.state
        self.model.set_rows(state.rows if state else [])
        if state is not None:
            self.model.mapping = state.mapping
        self._shown = None
        self.preview.clear()
        self._set_busy("")
        self.refresh()
        if state is not None and state.rows:
            self.table.selectRow(0)

    def refresh(self) -> None:
        """Show the rows, the collisions and the preview again after a change."""
        state = self.state
        if state is None:
            self.collisions.hide()
            self.inspector.refresh()
            self._update_checks()
            return
        if self.model.rows is not state.rows or self.model.rowCount() != len(state.rows):
            self.model.set_rows(state.rows)
        else:
            last = self.model.columnCount() - 1
            self.model.dataChanged.emit(
                self.model.index(0, 0), self.model.index(self.model.rowCount() - 1, last)
            )
        self.model.mapping = state.mapping
        collisions = state.project.find_collisions(state.rows, state.options)
        self.collisions.set_collisions(collisions)

        self._apply_filter()
        self._shown = None
        self._on_selection()
        self.inspector.refresh()

    def _on_selection(self, *_: object) -> None:
        self.inspector.refresh()
        self._update_checks()
        current = self.table.selectionModel().currentIndex()
        row = current.row() if self.state is not None and current.isValid() else None
        if row == self._shown:
            return
        self._shown = row
        if self.state is None or row is None:
            self.preview.clear()
        else:
            self.preview.show_row(self.state, row)
