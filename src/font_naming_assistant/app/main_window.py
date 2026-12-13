"""The main window: a top bar with the pages and the folder, the page, a bar with the actions."""

from collections.abc import Callable
from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QCloseEvent, QFont, QFontMetrics, QKeySequence, QShowEvent
from PySide6.QtWidgets import (
    QButtonGroup,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from font_naming_assistant.project.apply import ApplyReport, apply_rows
from font_naming_assistant.project.apply_dialog import ApplyDialog, ReportDialog
from font_naming_assistant.project.fonts_page import FontsPage
from font_naming_assistant.project.loader import ProjectLoader
from font_naming_assistant.project.options_page import OptionsPage
from font_naming_assistant.project.session import ProjectSession
from font_naming_assistant.project.state import ProjectState, Source
from font_naming_assistant.project.styles_page import StylesPage
from font_naming_assistant.project.tasks import run_in_thread
from font_naming_assistant.widgets.controls import DropZone, ElidedLabel, FolderSplitButton

APP_TITLE = "Font Naming Assistant"
NO_FOLDER = "No fonts folder open"
#: The pages of a project, in order: (id, tab title).
PAGES = (("fonts", "Fonts"), ("styles", "Styles mapping"), ("options", "Naming options"))
SOURCE_TEXT = {
    Source.SCANNED: "New project: read from the fonts, nothing saved yet",
    Source.SAVED: "Project in ftCLI_files",
    Source.LEGACY: "Old fonts_data.csv: it will be saved as fonts_data.json",
}


def write_text(count: int) -> str:
    """The text of the write button."""
    if count == 0:
        return "Write to fonts…"
    return f"Write {count} font{'s' if count != 1 else ''}…"


def nav_button(text: str, count: QLabel | None = None) -> QPushButton:
    """A segment of the page switcher: the page's name and, for Fonts, the count."""
    button = QPushButton()
    button.setObjectName("navButton")
    button.setCheckable(True)
    button.setAccessibleName(text)
    label = QLabel(text)
    label.setObjectName("navText")
    row = QHBoxLayout(button)
    row.setContentsMargins(14, 4, 14, 4)
    row.setSpacing(8)
    row.addWidget(label, stretch=1)
    if count is not None:
        row.addWidget(count)
    labels = [w for w in (label, count) if w is not None]
    for child in labels:
        child.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)

    def restyle(checked: bool) -> None:
        # Style sheet rules on a parent's state don't reach its children: use a property.
        for child in labels:
            child.setProperty("active", checked)
            child.style().unpolish(child)
            child.style().polish(child)

    button.toggled.connect(restyle)
    restyle(False)
    button.setMinimumHeight(30)
    fit_nav_button(button)
    return button


def fit_nav_button(button: QPushButton) -> None:
    """Make a segment wide enough for its labels in the bold font of the current page."""
    layout = button.layout()
    if layout is None:
        return
    margins = layout.contentsMargins()
    labels = [child for child in button.findChildren(QLabel) if child.text()]
    width = margins.left() + margins.right() + layout.spacing() * max(len(labels) - 1, 0)
    for label in labels:
        label.ensurePolished()
        font = QFont(label.font())
        font.setWeight(QFont.Weight.Bold)
        width += QFontMetrics(font).horizontalAdvance(label.text()) + 2
    button.setMinimumWidth(width)


def status_text(state: ProjectState) -> str:
    """The project line of the action bar."""
    parts = [SOURCE_TEXT[state.source]]
    if state.errors:
        parts.append(f"{len(state.errors)} problem" + ("" if len(state.errors) == 1 else "s"))
    return " · ".join(parts)


class FolderDropZone(DropZone):
    """The empty state: drop a fonts folder, or a font file to open its folder."""

    TITLE = "Drop a fonts folder here"
    FORMATS = ("TTF", "OTF", "WOFF", "WOFF2")


#: The answers to "save the changes?": save, discard, or cancel what was being done.
SAVE, DISCARD, CANCEL = "save", "discard", "cancel"


def ask_unsaved(parent: QWidget) -> str:
    """Ask what to do with unsaved changes (replaced in tests)."""
    buttons = QMessageBox.StandardButton
    answer = QMessageBox.question(
        parent,
        APP_TITLE,
        "The project has unsaved changes. Save them?",
        buttons.Save | buttons.Discard | buttons.Cancel,
        buttons.Save,
    )
    return {buttons.Save: SAVE, buttons.Discard: DISCARD}.get(answer, CANCEL)


class MainWindow(QMainWindow):
    """The app window. With no folder open it shows the drop zone; then the project pages."""

    #: The fonts folder and whether its subfolders are included.
    folder_opened = Signal(Path, bool)

    def __init__(self, ask_unsaved: Callable[[QWidget], str] = ask_unsaved) -> None:
        super().__init__()
        self._ask_unsaved = ask_unsaved
        self.writing = False
        self.last_report: ApplyReport | None = None
        self.setWindowTitle(APP_TITLE)
        self.resize(1200, 760)
        self._folder: Path | None = None
        self._recursive = False

        self.session = ProjectSession(self)
        self.session.dirty_changed.connect(self._on_dirty_changed)
        self.session.changed.connect(self._update_status)

        title = QLabel(APP_TITLE)
        title.setObjectName("appTitle")
        self.folder_button = FolderSplitButton()
        self.folder_button.main_button.setText("Open folder…")
        self.folder_button.add_folder_action.setText("Open folder…")
        self.folder_button.add_folder_recursive_action.setText("Open folder and subfolders…")
        self.folder_button.folder_requested.connect(self._choose_folder)
        self.folder_label = ElidedLabel(NO_FOLDER)
        self.folder_label.setObjectName("folderLabel")
        self.nav_group = QButtonGroup(self)
        self.nav_group.setExclusive(True)
        self.nav_buttons: list[QPushButton] = []
        self.fonts_count = QLabel()
        self.fonts_count.setObjectName("navCount")
        for number, (_, text) in enumerate(PAGES, start=1):
            button = nav_button(text, self.fonts_count if number == 1 else None)
            self.nav_group.addButton(button, number - 1)
            self.nav_buttons.append(button)
        self.nav_buttons[0].setChecked(True)
        self.nav_group.idClicked.connect(self.show_page)
        self.status_label = QLabel()
        self.status_label.setObjectName("projectStatus")
        self.collision_status = QLabel()
        self.collision_status.setObjectName("collisionStatus")
        self.collision_status.hide()
        self.save_button = QPushButton("Save project")
        self.save_button.setProperty("runAction", True)
        self.save_button.setShortcut(QKeySequence.StandardKey.Save)
        shortcut = QKeySequence(QKeySequence.StandardKey.Save).toString()
        self.save_button.setToolTip(
            f"Save the rows, the styles mapping and the options in ftCLI_files ({shortcut}). "
            "The fonts are not changed."
        )
        self.save_button.setEnabled(False)
        self.save_button.clicked.connect(self.save)
        self.write_button = QPushButton(write_text(0))
        self.write_button.setProperty("runAction", True)
        self.write_button.setProperty("runPrimary", True)
        self.write_button.setToolTip("Write the names of the checked fonts to the font files")
        self.write_button.setEnabled(False)
        self.write_button.clicked.connect(self.write_fonts)

        # Top bar: the app, the pages, the folder.
        top = QWidget()
        top.setObjectName("topBar")
        top.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        top_layout = QHBoxLayout(top)
        top_layout.setContentsMargins(16, 12, 16, 0)
        top_layout.setSpacing(12)
        top_layout.addWidget(title)
        segments = QWidget()
        segments.setObjectName("segments")
        # A plain QWidget paints a style sheet background only with this attribute.
        segments.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        seg_layout = QHBoxLayout(segments)
        seg_layout.setContentsMargins(3, 3, 3, 3)
        seg_layout.setSpacing(2)
        for button in self.nav_buttons:
            seg_layout.addWidget(button)
        top_layout.addWidget(segments)
        top_layout.addStretch(1)
        self.folder_label.setMaximumWidth(420)
        top_layout.addWidget(self.folder_label)
        top_layout.addWidget(self.folder_button)

        # Bottom bar: the state of the project and the actions.
        self.action_bar = QWidget()
        self.action_bar.setObjectName("actionBar")
        self.action_bar.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        bottom = QHBoxLayout(self.action_bar)
        bottom.setContentsMargins(12, 8, 12, 8)
        bottom.setSpacing(12)
        bottom.addWidget(self.collision_status, alignment=Qt.AlignmentFlag.AlignVCenter)
        bottom.addWidget(self.status_label, stretch=1)
        bottom.addWidget(self.save_button)
        bottom.addWidget(self.write_button)

        self.drop_zone = FolderDropZone()
        self.drop_zone.paths_dropped.connect(self._on_dropped)
        self.fonts_page = FontsPage(self.session)
        self.styles_page = StylesPage(self.session)
        self.options_page = OptionsPage(self.session)
        self.pages = QStackedWidget()
        for page in (self.fonts_page, self.styles_page, self.options_page):
            self.pages.addWidget(page)
        for page in (self.styles_page, self.options_page):
            page_layout = page.layout()
            if page_layout is not None:
                page_layout.setContentsMargins(16, 12, 16, 12)
        self.loader = ProjectLoader(self)
        self.loader.progress.connect(self.status_label.setText)
        self.loader.loaded.connect(self._on_loaded)
        self.loader.failed.connect(self._on_failed)
        drop_holder = QWidget()
        drop_layout = QVBoxLayout(drop_holder)
        drop_layout.setContentsMargins(16, 16, 16, 16)
        drop_layout.addWidget(self.drop_zone)
        self.stack = QStackedWidget()
        self.stack.addWidget(drop_holder)
        self.stack.addWidget(self.pages)
        self._set_nav_enabled(False)

        central = QWidget()
        layout = QVBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(top)
        layout.addWidget(self.stack, stretch=1)
        bottom_holder = QHBoxLayout()
        bottom_holder.setContentsMargins(16, 0, 16, 16)
        bottom_holder.addWidget(self.action_bar)
        layout.addLayout(bottom_holder)
        self.setCentralWidget(central)

    def showEvent(self, event: QShowEvent) -> None:  # noqa: N802
        super().showEvent(event)
        for button in self.nav_buttons:
            fit_nav_button(button)

    def show_page(self, number: int) -> None:
        """Show a page of the project: 0 fonts, 1 styles mapping, 2 naming options."""
        self.pages.setCurrentIndex(number)
        self.nav_buttons[number].setChecked(True)

    def _set_nav_enabled(self, enabled: bool) -> None:
        for button in self.nav_buttons:
            button.setEnabled(enabled)

    @property
    def folder(self) -> Path | None:
        """The open fonts folder."""
        return self._folder

    @property
    def recursive(self) -> bool:
        return self._recursive

    @property
    def state(self) -> ProjectState | None:
        return self.session.state

    def save(self) -> bool:
        """Save the project files; False if they could not be written."""
        if self.state is None:
            return False
        try:
            written = self.session.save()
        except OSError as e:
            QMessageBox.warning(self, APP_TITLE, f"Cannot save the project: {e}")
            return False
        self.status_label.setToolTip("\n".join(f"Saved {f}" for f in written))
        return True

    def write_fonts(self) -> None:
        """Ask where to write, save the project, then write the checked rows in a worker."""
        state = self.state
        if state is None:
            return
        collisions = state.project.find_collisions(state.rows, state.options)
        if collisions:
            QMessageBox.warning(
                self,
                APP_TITLE,
                "Nothing can be written while names collide:\n\n" + "\n".join(collisions),
            )
            return
        checked = sum(1 for row in state.rows if row.selected)
        if not checked:
            QMessageBox.information(self, APP_TITLE, "No font is checked.")
            return
        dialog = self._apply_dialog(checked, state.project.root)
        if not dialog.exec():
            return
        save_options = dialog.save_options()
        if not self.save():
            return
        self._set_writing(True)

        self.status_label.setText(f"Writing {checked} font(s)…")
        run_in_thread(
            lambda: apply_rows(state, save_options),
            self._on_written,
            self._on_write_failed,
            self,
        )

    def _apply_dialog(self, count: int, folder: Path) -> ApplyDialog:
        return ApplyDialog(count, folder, self)

    def _show_report(self, report: ApplyReport) -> None:
        ReportDialog(report, self).exec()

    def _on_written(self, report: ApplyReport) -> None:
        self._set_writing(False)
        self.last_report = report
        self.fonts_page.names_cache.clear()  # the fonts have new names: read them again
        self.session.changed.emit()
        self._update_status()
        self._show_report(report)

    def _on_write_failed(self, message: str) -> None:
        self._set_writing(False)
        self._update_status()
        if message:
            QMessageBox.warning(self, APP_TITLE, f"Cannot write the fonts: {message}")

    def _set_writing(self, writing: bool) -> None:
        self.writing = writing
        for widget in (self.save_button, self.write_button, self.folder_button, self.pages):
            widget.setEnabled(not writing)
        self._set_nav_enabled(not writing)

    def confirm_leave(self) -> bool:
        """Whether the open project can be closed: no unsaved changes, or saved or discarded."""
        if not self.session.dirty:
            return True
        answer = self._ask_unsaved(self)
        if answer == SAVE:
            return self.save()
        return answer == DISCARD

    def closeEvent(self, event: QCloseEvent) -> None:  # noqa: N802
        if self.confirm_leave():
            event.accept()
        else:
            event.ignore()

    def open_folder(self, folder: Path, recursive: bool = False) -> None:
        """Open a fonts folder (a font file opens its folder)."""
        if not self.confirm_leave():
            return
        folder = folder.parent if folder.is_file() else folder
        self._folder = folder.resolve()
        self._recursive = recursive
        suffix = " (and subfolders)" if recursive else ""
        self.folder_label.setText(f"{self._folder}{suffix}")
        self.folder_label.setToolTip(str(self._folder))
        self.setWindowTitle(f"{self._folder.name} · {APP_TITLE}")
        self.session.set_state(None)
        self.save_button.setEnabled(False)
        self.write_button.setEnabled(False)
        self._set_nav_enabled(False)
        self.collision_status.hide()
        self.fonts_count.setText("")
        self.status_label.setText("Opening…")
        self.status_label.setToolTip("")
        self.drop_zone.set_scanning(True)
        self.stack.setCurrentIndex(0)
        self.folder_opened.emit(self._folder, recursive)
        self.loader.load(self._folder, recursive)

    def _on_loaded(self, state: ProjectState) -> None:
        self.drop_zone.set_scanning(False)
        self.session.set_state(state)
        self.save_button.setEnabled(True)
        self._set_nav_enabled(True)
        self._update_status()
        self.status_label.setToolTip("\n".join(state.errors))
        self.stack.setCurrentWidget(self.pages)
        self.show_page(0)

    def _update_status(self) -> None:
        state = self.state
        if state is None:
            return
        self.status_label.setText(status_text(state))
        self.fonts_count.setText(str(len(state.rows)))
        fit_nav_button(self.nav_buttons[0])
        checked = sum(1 for row in state.rows if row.selected)
        self.write_button.setText(write_text(checked))
        self.write_button.setEnabled(not self.writing and checked > 0)
        collisions = state.project.find_collisions(state.rows, state.options)
        if collisions:
            count = len(collisions)
            self.collision_status.setText(
                f"{count} name collision{'s' if count != 1 else ''}: nothing can be written"
            )
            self.collision_status.setToolTip("\n".join(collisions))
        else:
            self.collision_status.setText("No name collisions")
            self.collision_status.setToolTip("")
        self.collision_status.setProperty("state", "bad" if collisions else "ok")
        self.collision_status.style().unpolish(self.collision_status)
        self.collision_status.style().polish(self.collision_status)
        self.collision_status.show()

    def _on_dirty_changed(self, dirty: bool) -> None:
        if self._folder is not None:
            mark = "• " if dirty else ""
            self.setWindowTitle(f"{mark}{self._folder.name} · {APP_TITLE}")

    def _on_failed(self, message: str) -> None:
        self.drop_zone.set_scanning(False)
        self.status_label.setText(message)
        self.status_label.setToolTip(message)

    def _choose_folder(self, recursive: bool) -> None:
        start = str(self._folder) if self._folder else ""
        chosen = QFileDialog.getExistingDirectory(self, "Open a fonts folder", start)
        if chosen:
            self.open_folder(Path(chosen), recursive)

    def _on_dropped(self, paths: list[str]) -> None:
        if paths:
            self.open_folder(Path(paths[0]))
