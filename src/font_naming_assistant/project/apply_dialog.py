"""The dialogs of "Write to fonts": where to save, and what happened."""

from pathlib import Path

from foundrytools_cli.lib.batch import FontStatus, SaveOptions
from PySide6.QtWidgets import (
    QButtonGroup,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QPushButton,
    QRadioButton,
    QVBoxLayout,
    QWidget,
)

from font_naming_assistant.project.apply import ApplyReport

STATUS_TEXT = {
    FontStatus.SAVED: "written",
    FontStatus.UNCHANGED: "unchanged",
    FontStatus.FAILED: "failed",
}


class ApplyDialog(QDialog):
    """Asks where to write the fonts: over the originals (as ``ftcli``) or in another folder."""

    def __init__(self, count: int, fonts_folder: Path, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Write to fonts")
        self._fonts_folder = fonts_folder
        fonts = f"{count} checked font" + ("" if count == 1 else "s")
        intro = QLabel(
            f"Write the names, style flags and classes to the {fonts}. The project files are "
            "saved first. Fonts that would not change are left as they are."
        )
        intro.setWordWrap(True)
        self.in_place = QRadioButton("Overwrite the fonts")
        self.to_folder = QRadioButton("Save copies in a folder:")
        group = QButtonGroup(self)
        group.addButton(self.in_place)
        group.addButton(self.to_folder)
        self.in_place.setChecked(True)
        self.folder_edit = QLineEdit(str(fonts_folder / "named"))
        self.browse = QPushButton("Browse…")
        self.browse.clicked.connect(self._browse)
        folder_row = QHBoxLayout()
        folder_row.addWidget(self.to_folder)
        folder_row.addWidget(self.folder_edit, stretch=1)
        folder_row.addWidget(self.browse)
        self.buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        self.buttons.button(QDialogButtonBox.StandardButton.Ok).setText("Write")
        self.buttons.accepted.connect(self.accept)
        self.buttons.rejected.connect(self.reject)
        self.to_folder.toggled.connect(self._sync)
        layout = QVBoxLayout(self)
        layout.addWidget(intro)
        layout.addWidget(self.in_place)
        layout.addLayout(folder_row)
        layout.addWidget(self.buttons)
        self.resize(560, self.sizeHint().height())
        self._sync()

    def save_options(self) -> SaveOptions:
        """Overwrite existing files, as the ``ftcli`` commands do by default."""
        output_dir = (
            Path(self.folder_edit.text()).expanduser() if self.to_folder.isChecked() else None
        )
        return SaveOptions(output_dir=output_dir, overwrite=True)

    def _sync(self) -> None:
        for widget in (self.folder_edit, self.browse):
            widget.setEnabled(self.to_folder.isChecked())

    def _browse(self) -> None:
        chosen = QFileDialog.getExistingDirectory(self, "Save copies in", str(self._fonts_folder))
        if chosen:
            self.folder_edit.setText(chosen)


def report_text(report: ApplyReport) -> str:
    """The result of a write, one font per line with its warnings and errors."""
    counts = ", ".join(f"{report.count(status)} {text}" for status, text in STATUS_TEXT.items())
    lines = [counts]
    for missing in report.missing:
        lines.append(f"• {missing}: file not found")
    for font in report.fonts:
        target = f" → {font.out_file}" if font.out_file and font.out_file != font.file else ""
        lines.append(f"• {font.file.name}: {STATUS_TEXT[font.status]}{target}")
        lines.extend(f"    ⚠ {w}" for w in font.warnings)
        if font.error:
            lines.append(f"    ✖ {font.error}")
    return "\n".join(lines)


class ReportDialog(QDialog):
    def __init__(self, report: ApplyReport, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Write to fonts")
        self.text = QPlainTextEdit(report_text(report))
        self.text.setReadOnly(True)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.rejected.connect(self.reject)
        buttons.accepted.connect(self.accept)
        layout = QVBoxLayout(self)
        layout.addWidget(self.text)
        layout.addWidget(buttons)
        self.resize(640, 360)
