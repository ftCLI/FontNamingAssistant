"""The main window: a bar with the fonts folder, then the drop zone or the project tabs."""

from collections.abc import Callable
from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QCloseEvent, QKeySequence
from PySide6.QtWidgets import (
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QStackedWidget,
    QTabWidget,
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
PAGES = (("fonts", "Fonts"), ("styles", "Styles"), ("options", "Options"))
SOURCE_TEXT = {
    Source.SCANNED: "New project: read from the fonts, nothing saved yet",
    Source.SAVED: "Project in ftCLI_files",
    Source.LEGACY: "Old fonts_data.csv: it will be saved as fonts_data.json",
}


def status_text(state: ProjectState) -> str:
    """The project line of the folder bar."""
    count = len(state.rows)
    fonts = f"{count} font" + ("" if count == 1 else "s")
    parts = [fonts, SOURCE_TEXT[state.source]]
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
    """The app window. With no folder open it shows the drop zone; then the project tabs."""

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

        self.folder_button = FolderSplitButton()
        self.folder_button.main_button.setText("Open folder…")
        self.folder_button.add_folder_action.setText("Open folder…")
        self.folder_button.add_folder_recursive_action.setText("Open folder and subfolders…")
        self.folder_button.folder_requested.connect(self._choose_folder)
        self.folder_label = ElidedLabel(NO_FOLDER)
        self.folder_label.setObjectName("folderLabel")
        bar = QWidget()
        bar.setObjectName("folderBar")
        # A plain QWidget paints a style sheet background only with this attribute.
        bar.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        bar_layout = QHBoxLayout(bar)
        bar_layout.setContentsMargins(12, 8, 12, 8)
        bar_layout.addWidget(self.folder_button)
        bar_layout.addWidget(self.folder_label, stretch=1)
        self.status_label = QLabel()
        self.status_label.setObjectName("projectStatus")
        bar_layout.addWidget(self.status_label)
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
        bar_layout.addWidget(self.save_button)
        self.write_button = QPushButton("Write to fonts…")
        self.write_button.setProperty("runAction", True)
        self.write_button.setProperty("runPrimary", True)
        self.write_button.setToolTip("Write the names of the checked rows to the fonts")
        self.write_button.setEnabled(False)
        self.write_button.clicked.connect(self.write_fonts)
        bar_layout.addWidget(self.write_button)

        self.drop_zone = FolderDropZone()
        self.drop_zone.paths_dropped.connect(self._on_dropped)
        self.tabs = QTabWidget()
        self.tabs.setDocumentMode(True)
        self.session = ProjectSession(self)
        self.session.dirty_changed.connect(self._on_dirty_changed)
        self.session.changed.connect(self._update_status)
        self.fonts_page = FontsPage(self.session)
        self.styles_page = StylesPage(self.session)
        self.options_page = OptionsPage(self.session)
        for page, (_, title) in zip(
            (self.fonts_page, self.styles_page, self.options_page), PAGES, strict=True
        ):
            self.tabs.addTab(page, title)
        self.loader = ProjectLoader(self)
        self.loader.progress.connect(self.status_label.setText)
        self.loader.loaded.connect(self._on_loaded)
        self.loader.failed.connect(self._on_failed)
        self.stack = QStackedWidget()
        self.stack.addWidget(self.drop_zone)
        self.stack.addWidget(self.tabs)

        central = QWidget()
        layout = QVBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(bar)
        body = QVBoxLayout()
        body.setContentsMargins(12, 12, 12, 12)
        body.addWidget(self.stack)
        layout.addLayout(body, stretch=1)
        self.setCentralWidget(central)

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
        self.session.changed.emit()  # the preview reads the fonts again
        self._update_status()
        self._show_report(report)

    def _on_write_failed(self, message: str) -> None:
        self._set_writing(False)
        self._update_status()
        if message:
            QMessageBox.warning(self, APP_TITLE, f"Cannot write the fonts: {message}")

    def _set_writing(self, writing: bool) -> None:
        self.writing = writing
        for widget in (self.save_button, self.write_button, self.folder_button, self.tabs):
            widget.setEnabled(not writing)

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
        self.status_label.setText("Opening…")
        self.status_label.setToolTip("")
        self.drop_zone.set_scanning(True)
        self.stack.setCurrentWidget(self.drop_zone)
        self.folder_opened.emit(self._folder, recursive)
        self.loader.load(self._folder, recursive)

    def _on_loaded(self, state: ProjectState) -> None:
        self.drop_zone.set_scanning(False)
        self.session.set_state(state)
        self.save_button.setEnabled(True)
        self.write_button.setEnabled(True)
        self._update_status()
        self.status_label.setToolTip("\n".join(state.errors))
        self.stack.setCurrentWidget(self.tabs)

    def _update_status(self) -> None:
        if self.state is not None:
            self.status_label.setText(status_text(self.state))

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
