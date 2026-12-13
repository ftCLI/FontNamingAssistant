"""The main window: a bar with the fonts folder, then the drop zone or the project tabs."""

from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QStackedWidget,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from font_naming_assistant.widgets.controls import DropZone, ElidedLabel, FolderSplitButton

APP_TITLE = "Font Naming Assistant"
NO_FOLDER = "No fonts folder open"
#: The pages of a project, in order: (id, tab title).
PAGES = (("fonts", "Fonts"), ("styles", "Styles"), ("options", "Options"))


class FolderDropZone(DropZone):
    """The empty state: drop a fonts folder, or a font file to open its folder."""

    TITLE = "Drop a fonts folder here"
    FORMATS = ("TTF", "OTF", "WOFF", "WOFF2")


def placeholder(text: str) -> QWidget:
    """A page that is not built yet."""
    page = QWidget()
    layout = QVBoxLayout(page)
    label = QLabel(text)
    label.setObjectName("placeholder")
    layout.addStretch()
    layout.addWidget(label)
    layout.addStretch()
    return page


class MainWindow(QMainWindow):
    """The app window. With no folder open it shows the drop zone; then the project tabs."""

    #: The fonts folder and whether its subfolders are included.
    folder_opened = Signal(Path, bool)

    def __init__(self) -> None:
        super().__init__()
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

        self.drop_zone = FolderDropZone()
        self.drop_zone.paths_dropped.connect(self._on_dropped)
        self.tabs = QTabWidget()
        self.tabs.setDocumentMode(True)
        for _, title in PAGES:
            self.tabs.addTab(placeholder(f"{title}: coming soon"), title)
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

    def open_folder(self, folder: Path, recursive: bool = False) -> None:
        """Open a fonts folder (a font file opens its folder)."""
        folder = folder.parent if folder.is_file() else folder
        self._folder = folder.resolve()
        self._recursive = recursive
        suffix = " (and subfolders)" if recursive else ""
        self.folder_label.setText(f"{self._folder}{suffix}")
        self.folder_label.setToolTip(str(self._folder))
        self.setWindowTitle(f"{self._folder.name} · {APP_TITLE}")
        self.stack.setCurrentWidget(self.tabs)
        self.folder_opened.emit(self._folder, recursive)

    def _choose_folder(self, recursive: bool) -> None:
        start = str(self._folder) if self._folder else ""
        chosen = QFileDialog.getExistingDirectory(self, "Open a fonts folder", start)
        if chosen:
            self.open_folder(Path(chosen), recursive)

    def _on_dropped(self, paths: list[str]) -> None:
        if paths:
            self.open_folder(Path(paths[0]))
