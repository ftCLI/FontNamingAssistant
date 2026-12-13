"""The Fonts tab: the fonts grouped by family, with their full name now and after writing.

The check boxes choose the fonts to write. The selected (highlighted) rows are the ones the
floating selection bar edits together.
"""

import copy
from collections.abc import Callable
from functools import partial

from foundrytools_cli.lib.assistant.fonts_data import SOURCES, FontRow
from PySide6.QtCore import QEvent, QModelIndex, QObject, QPoint, QSize, Qt
from PySide6.QtGui import QAction, QIcon, QKeyEvent, QMouseEvent
from PySide6.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QInputDialog,
    QLabel,
    QLineEdit,
    QMenu,
    QMessageBox,
    QPushButton,
    QStackedWidget,
    QToolButton,
    QTreeView,
    QVBoxLayout,
    QWidget,
)

from font_naming_assistant.project.delegate import CHECK_COLUMN_WIDTH, RowsDelegate, choices
from font_naming_assistant.project.edits import slope_of
from font_naming_assistant.project.rows_model import (
    FAMILY,
    FILE,
    NAME,
    OPTICAL,
    SELECTED,
    SLOPE,
    WEIGHT,
    WIDTH,
    RowsModel,
    cell_text,
)
from font_naming_assistant.project.session import ProjectSession
from font_naming_assistant.project.state import NamesCache, ProjectState, colliding_rows
from font_naming_assistant.project.tasks import run_in_thread
from font_naming_assistant.widgets.controls import ScrollbarHeaderFiller
from font_naming_assistant.widgets.icons import render_icon
from font_naming_assistant.widgets.styles import colors

REBUILD_QUESTION = "Rebuild all the rows from the fonts? The changes made to the rows are lost."
#: The columns the selection bar edits, with the text shown when the selected rows differ.
BAR_COLUMNS = {WIDTH: "Width", WEIGHT: "Weight", SLOPE: "Slope"}
#: The columns whose value is picked from a menu.
MENU_COLUMNS = (WIDTH, WEIGHT, SLOPE, OPTICAL)
OTHER_OPTICAL = "Other…"
NO_OPTICAL = "None"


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


def value_of(row: FontRow, column: int) -> object:
    return {
        WIDTH: row.us_width_class,
        WEIGHT: row.us_weight_class,
        SLOPE: slope_of(row),
        OPTICAL: row.optical,
    }[column]


def exec_menu(menu: QMenu, position: QPoint) -> None:
    """Show a menu of values and wait for the pick (replaced in tests)."""
    menu.exec(position)


def common(model: RowsModel, fonts: list[int], column: int) -> object | None:
    """The value of a column shared by all the fonts, else None."""
    values = {value_of(model.rows[i], column) for i in fonts}
    return values.pop() if len(values) == 1 else None


class SelectionBar(QFrame):
    """Takes the place of the filter bar while rows are selected: edits them all at once."""

    def __init__(self, page: "FontsPage") -> None:
        super().__init__()
        self.setObjectName("selectionBar")
        self.page = page
        self.count = QLabel()
        self.count.setObjectName("selectionCount")
        self.family_button = QPushButton("Family…")
        self.family_button.setToolTip("Give the same family name to the selected fonts")
        self.family_button.clicked.connect(page.set_family_of_selected)
        self.choice_buttons: dict[int, QPushButton] = {}
        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 2, 4, 2)
        layout.setSpacing(4)
        layout.addWidget(self.count)
        layout.addSpacing(6)
        layout.addWidget(self.family_button)
        for column, placeholder in BAR_COLUMNS.items():
            button = QPushButton(placeholder)
            button.setObjectName("barChoice")
            button.setToolTip(f"{placeholder} of the selected fonts")
            button.clicked.connect(lambda _=False, c=column: self._pick(c))
            # The arrow after the text.
            button.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
            self.choice_buttons[column] = button
            layout.addWidget(button)
        self.recalc_button = QPushButton("Recalculate")
        self.recalc_button.setToolTip("Rebuild the style words of the selected fonts from a name")
        menu = QMenu(self.recalc_button)
        for source, label in SOURCES.items():
            action = menu.addAction(f"From {label[0].lower()}{label[1:]}")
            action.triggered.connect(lambda _=False, s=source: page.recalc(s))
        self.recalc_button.setMenu(menu)
        layout.addWidget(self.recalc_button)
        layout.addStretch(1)
        self.close_button = QToolButton()
        self.close_button.setObjectName("selectionClose")
        self.close_button.setText("✕  Clear selection")
        self.close_button.setToolTip("Clear the selection (Esc)")
        self.close_button.clicked.connect(page.table.clearSelection)
        layout.addWidget(self.close_button)

    def refresh(self) -> None:
        fonts = self.page.selected_rows()
        if not fonts or self.page.state is None:
            self.page.top.setCurrentIndex(0)
            return
        self.count.setText(f"{len(fonts)} selected for editing")
        for column, button in self.choice_buttons.items():
            value = common(self.page.model, fonts, column)
            labels = {v: label for label, v in choices(column, self.page.model.mapping)}
            text = labels.get(value, str(value)) if value is not None else BAR_COLUMNS[column]
            button.setText(text)
            ratio = self.devicePixelRatioF()
            icon = render_icon("expand_more", colors().text_muted, QSize(16, 16), ratio)
            button.setIcon(QIcon(icon))
            button.setProperty("mixed", value is None)
            button.style().unpolish(button)
            button.style().polish(button)
        self.page.top.setCurrentWidget(self)

    def _pick(self, column: int) -> None:
        button = self.choice_buttons[column]
        menu = self.page.choices_menu(self.page.selected_rows(), column)
        menu.setMinimumWidth(button.width())
        self.page.exec_menu(menu, button.mapToGlobal(QPoint(0, button.height() + 2)))


class FontsPage(QWidget):
    """The rows of the project grouped by family, and the bar that edits the selected rows."""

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
        #: Shows a menu of values (a plain attribute, so tests can replace it).
        self.exec_menu: Callable[[QMenu, QPoint], None] = exec_menu
        self.names_cache = NamesCache()
        self._keep_selection: list[int] = []
        #: The cell under the pointer, as (font, column): the delegate draws a field there.
        self.hovered: tuple[int, int] | None = None
        self.model = RowsModel()
        self.model.is_shown = self.is_shown
        self.table = QTreeView()
        self.table.setObjectName("rowsTable")
        self.table.setModel(self.model)
        self.table.setItemDelegate(
            RowsDelegate(self.selected_rows, self.table, hovered=lambda: self.hovered)
        )
        self.table.setRootIsDecorated(False)
        self.table.setIndentation(0)
        self.table.setItemsExpandable(False)
        self.table.setUniformRowHeights(True)
        self.table.setAllColumnsShowFocus(True)
        # Values are picked from menus (see choices_menu), not edited in the cells.
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setMouseTracking(True)
        self.table.viewport().installEventFilter(self)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.table.setWordWrap(False)
        header = self.table.header()
        header.setStretchLastSection(True)
        header.setSectionsMovable(False)
        header.setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        header.setSectionResizeMode(SELECTED, QHeaderView.ResizeMode.Fixed)
        for column, width in (
            (SELECTED, CHECK_COLUMN_WIDTH),
            (FILE, 200),
            (WIDTH, 135),
            (WEIGHT, 155),
            (SLOPE, 100),
            (OPTICAL, 110),
        ):
            header.resizeSection(column, width)
        self.table.selectionModel().selectionChanged.connect(self._on_selection)
        self.model.edited.connect(self.session.mark_changed)
        self.model.modelAboutToBeReset.connect(self._remember_selection)
        self.model.modelReset.connect(self._after_reset)
        self.table.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.table.customContextMenuRequested.connect(self._show_context_menu)
        self.table.installEventFilter(self)
        # The last header section rounds the top-right corner of the card, except when the
        # scrollbar shows: then the section ends before the corner, and a cap keeps the
        # scrollbar below the header, away from the rounded corner (see the style sheet).
        self.header_cap = ScrollbarHeaderFiller(self.table, header)
        header.installEventFilter(self)
        self.table.setProperty("scrolling", False)
        self.table.verticalScrollBar().rangeChanged.connect(self._on_scroll_range)

        self.select_all = QCheckBox("All")
        self.select_all.setTristate(True)
        self.select_all.setToolTip("Check or uncheck all the fonts the filter shows")
        self.select_all.clicked.connect(self._toggle_visible_checks)
        self.filter_edit = QLineEdit()
        self.filter_edit.setObjectName("filterEdit")
        self.filter_edit.setPlaceholderText("Filter by file, family or name")
        self.filter_edit.setClearButtonEnabled(True)
        self.filter_edit.textChanged.connect(self._apply_filter)
        self.filter_edit.setMaximumWidth(420)
        self.only_changed = QPushButton("Only changed")
        self.only_changed.setObjectName("chip")
        self.only_changed.setCheckable(True)
        self.only_changed.setToolTip("Show only the fonts whose full name changes")
        self.only_changed.toggled.connect(self._apply_filter)
        self.rebuild_button = QPushButton("Rebuild from fonts")
        self.rebuild_button.setToolTip("Read all the rows again from the fonts")
        self.rebuild_button.clicked.connect(self.rebuild)
        self.summary = QLabel()
        self.summary.setObjectName("projectStatus")
        self.busy_label = QLabel()
        self.busy_label.setObjectName("projectStatus")
        filters = QWidget()
        toolbar = QHBoxLayout(filters)
        toolbar.setContentsMargins(0, 0, 0, 0)
        toolbar.setSpacing(10)
        toolbar.addWidget(self.select_all)
        toolbar.addWidget(self.filter_edit, stretch=1)
        toolbar.addWidget(self.only_changed)
        toolbar.addStretch(1)
        toolbar.addWidget(self.busy_label)
        toolbar.addWidget(self.summary)
        toolbar.addWidget(self.rebuild_button)

        # The filter bar, or the selection bar while rows are selected.
        self.top = QStackedWidget()
        self.top.addWidget(filters)
        self.bar = SelectionBar(self)
        self.top.addWidget(self.bar)
        self.top.setFixedHeight(40)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 12, 16, 12)
        layout.setSpacing(10)
        layout.addWidget(self.top)
        layout.addWidget(self.table, stretch=1)

        self.model.dataChanged.connect(self._update_checks)
        self.model.modelReset.connect(self._update_checks)
        self.session.state_replaced.connect(self._on_state_replaced)
        self.session.changed.connect(self.refresh)
        self._set_busy("")

    @property
    def state(self) -> ProjectState | None:
        return self.session.state

    # Rows --------------------------------------------------------------------------------------

    def selected_rows(self) -> list[int]:
        """The fonts highlighted in the table."""
        fonts = (self.model.font_index(i) for i in self.table.selectionModel().selectedRows())
        return sorted(f for f in fonts if f is not None)

    def select_fonts(self, fonts: list[int]) -> None:
        """Highlight the rows of these fonts (and only them)."""
        from PySide6.QtCore import QItemSelection, QItemSelectionModel

        selection = QItemSelection()
        for font in fonts:
            index = self.model.index_of(font, 0)
            if index.isValid():
                selection.select(index, self.model.index_of(font, NAME))
        flags = QItemSelectionModel.SelectionFlag.ClearAndSelect
        self.table.selectionModel().select(
            selection, flags | QItemSelectionModel.SelectionFlag.Rows
        )

    def is_shown(self, font: int) -> bool:
        index = self.model.index_of(font)
        return index.isValid() and not self.table.isRowHidden(index.row(), index.parent())

    def visible_rows(self) -> list[int]:
        """The fonts the filter shows."""
        return [i for i in range(len(self.model.rows)) if self.is_shown(i)]

    def checked_rows(self) -> list[int]:
        """The fonts whose check box is on: the fonts to write."""
        return [i for i, row in enumerate(self.model.rows) if row.selected]

    def set_checked(self, checked: bool) -> None:
        """Check or uncheck the fonts the filter shows."""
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
        self.summary.setText(" · ".join(parts))

    def _apply_filter(self, *_: object) -> None:
        needle = self.filter_edit.text().strip().casefold()
        only_changed = self.only_changed.isChecked()
        root = QModelIndex()
        for g, (family, fonts) in enumerate(self.model.families):
            group = self.model.group_index(g)
            shown = 0
            for position, font in enumerate(fonts):
                row = self.model.rows[font]
                names = self.model.names(font)
                haystack = " ".join(
                    [family, *(cell_text(row, c) for c in (FILE, WIDTH, WEIGHT, SLOPE, OPTICAL))]
                    + ([names.current, names.new] if names is not None else [])
                ).casefold()
                hidden = (bool(needle) and needle not in haystack) or (
                    only_changed and (names is None or not names.changed)
                )
                self.table.setRowHidden(position, group, hidden)
                shown += not hidden
            self.table.setRowHidden(g, root, shown == 0)
        self._update_checks()

    # Edits -------------------------------------------------------------------------------------

    def set_family_of_checked(self) -> None:
        self.set_family(self.checked_rows(), "checked")

    def set_family_of_selected(self) -> None:
        self.set_family(self.selected_rows(), "selected")

    def set_family(self, rows: list[int], which: str) -> None:
        """Ask for a family name and give it to the fonts."""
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
        fonts = self.selected_rows()
        for column, title in BAR_COLUMNS.items():
            submenu = self.choices_menu(fonts, column)
            submenu.setTitle(title)
            menu.addMenu(submenu)
        recalc = menu.addMenu("Recalculate")
        for source, label in SOURCES.items():
            action = recalc.addAction(f"From {label[0].lower()}{label[1:]}")
            action.triggered.connect(partial(self.recalc, source))
        menu.addSeparator()
        menu.addAction("Check the selected rows", lambda: self._check_selected(True))
        menu.addAction("Uncheck the selected rows", lambda: self._check_selected(False))
        menu.exec(self.table.viewport().mapToGlobal(position))

    def _check_selected(self, checked: bool) -> None:
        self.model.apply(self.selected_rows(), SELECTED, checked)

    def choices_menu(self, fonts: list[int], column: int) -> QMenu:
        """The values of a column, the current one checked: picking one sets it on the fonts."""
        menu = QMenu(self.table)
        menu.setObjectName("choicesMenu")
        # Rounded corners need a transparent window behind them, and no native shadow:
        # on Windows the shadow fills the corners in black (as PopupComboBox does).
        menu.setWindowFlags(
            menu.windowFlags()
            | Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.NoDropShadowWindowHint
        )
        menu.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        current = common(self.model, fonts, column)
        items = choices(column, self.model.mapping)
        if column == OPTICAL:
            items = [(NO_OPTICAL, ""), *items, (OTHER_OPTICAL, None)]
        ratio = self.devicePixelRatioF()
        check = QIcon(render_icon("check", colors().accent, QSize(16, 16), ratio))
        for label, value in items:
            action = QAction(label, menu)
            if value is not None and value == current:
                action.setIcon(check)
                font = action.font()
                font.setBold(True)
                action.setFont(font)
            action.triggered.connect(lambda _=False, v=value: self._set_value(fonts, column, v))
            menu.addAction(action)
        return menu

    def _set_value(self, fonts: list[int], column: int, value: object) -> None:
        if value is None:  # "Other…" optical size
            text = self._ask_text(
                self, "Optical size:", str(common(self.model, fonts, column) or "")
            )
            if text is None:
                return
            value = text.strip()
        self.model.apply(fonts, column, value)

    def _set_hovered(self, index: QModelIndex) -> None:
        font = self.model.font_index(index)
        hovered = (font, index.column()) if font is not None else None
        if hovered == self.hovered:
            return
        self.hovered = hovered
        self.table.viewport().update()

    def open_choices(self, index: QModelIndex) -> None:
        """The menu of a cell, under it: for all the selected rows when the cell is in one."""
        font = self.model.font_index(index)
        if font is None or index.column() not in MENU_COLUMNS:
            return
        selected = self.selected_rows()
        fonts = selected if font in selected else [font]
        rect = self.table.visualRect(index)
        menu = self.choices_menu(fonts, index.column())
        menu.setMinimumWidth(rect.width())
        self.exec_menu(menu, self.table.viewport().mapToGlobal(rect.bottomLeft() + QPoint(0, 2)))

    def recalc(self, source: int) -> None:
        """Rebuild the style words of the selected fonts from a string of their font."""
        state = self.state
        if state is None:
            return
        fonts = set(self.selected_rows())
        rows = copy.deepcopy(state.rows)
        keep = [row.selected for row in rows]
        errors: list[str] = []

        def work() -> list[FontRow]:
            # recalc_rows works on the checked rows: check only the selected ones meanwhile.
            for i, row in enumerate(rows):
                row.selected = i in fonts
            try:
                state.project.recalc_rows(
                    rows, source, state.mapping, on_error=lambda f, e: errors.append(f"{f}: {e}")
                )
            finally:
                for row, checked in zip(rows, keep, strict=True):
                    row.selected = checked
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
        for button in (self.rebuild_button, self.bar.family_button, self.bar.recalc_button):
            button.setEnabled(enabled)

    # Model and view ----------------------------------------------------------------------------

    def _remember_selection(self) -> None:
        self._keep_selection = self.selected_rows()

    def _after_reset(self) -> None:
        self.table.expandAll()
        for g in range(self.model.rowCount()):
            self.table.setFirstColumnSpanned(g, QModelIndex(), True)
        self._apply_filter()
        if self._keep_selection:
            self.select_fonts(self._keep_selection)
            self._keep_selection = []

    def _on_state_replaced(self) -> None:
        state = self.state
        self.names_cache.clear()
        self.model.mapping = state.mapping if state else self.model.mapping
        self.model.set_rows(state.rows if state else [])
        self._set_busy("")
        self.refresh()

    def refresh(self) -> None:
        """Show the rows, their names and the collisions again after a change."""
        state = self.state
        if state is None:
            self.top.setCurrentIndex(0)
            self._update_checks()
            return
        self.model.mapping = state.mapping
        if self.model.rows is not state.rows or len(self.model.rows) != len(state.rows):
            self.model.set_rows(state.rows)
        # Optical sizes are rare: the column shows only when a font has one.
        self.table.setColumnHidden(OPTICAL, not any(r.optical or r.opt for r in state.rows))
        for column in (WIDTH, WEIGHT, SLOPE, OPTICAL):
            fit = self.table.sizeHintForColumn(column) + 12
            self.table.header().resizeSection(column, max(90, min(fit, 260)))
        names = [self.names_cache.names(state, row) for row in state.rows]
        self.model.set_names(names, colliding_rows(state.rows, names))
        self._apply_filter()
        self.bar.refresh()

    def _on_selection(self, *_: object) -> None:
        self.bar.refresh()

    def _on_scroll_range(self, minimum: int, maximum: int) -> None:
        scrolling = maximum > minimum
        if self.table.property("scrolling") == scrolling:
            return
        self.table.setProperty("scrolling", scrolling)
        header = self.table.header()
        header.style().unpolish(header)
        header.style().polish(header)
        header.viewport().update()

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:  # noqa: N802
        self.header_cap.handle_event(watched, event)
        if watched is self.table.viewport() and event.type() == QEvent.Type.Leave:
            self._set_hovered(QModelIndex())
        if watched is self.table.viewport() and isinstance(event, QMouseEvent):
            kind = event.type()
            if kind == QEvent.Type.MouseMove:
                self._set_hovered(self.table.indexAt(event.position().toPoint()))
            # A click on a value opens its menu without changing the selected rows.
            if (
                kind in (QEvent.Type.MouseButtonPress, QEvent.Type.MouseButtonDblClick)
                and event.button() == Qt.MouseButton.LeftButton
                and not event.modifiers()
            ):
                index = self.table.indexAt(event.position().toPoint())
                if index.column() in MENU_COLUMNS and self.model.font_index(index) is not None:
                    if kind == QEvent.Type.MouseButtonPress:
                        self.open_choices(index)
                    return True
        if watched is self.table and isinstance(event, QKeyEvent):
            keys = (Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_F2)
            if event.type() == QEvent.Type.KeyPress and event.key() in keys:
                self.open_choices(self.table.currentIndex())
                return True
        if (
            watched is self.table
            and isinstance(event, QKeyEvent)
            and event.type() == QEvent.Type.KeyPress
            and event.key() == Qt.Key.Key_Escape
        ):
            self.table.clearSelection()
            return True
        return super().eventFilter(watched, event)
