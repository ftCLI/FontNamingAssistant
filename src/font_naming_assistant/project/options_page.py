"""The Naming options page: the naming options of ``ftcli assistant commit``."""

from collections.abc import Iterable

from foundrytools_cli.lib.assistant.naming import (
    NAME_IDS,
    SHORTEN_OPTICAL_IDS,
    SHORTEN_SLOPE_IDS,
    SHORTEN_WEIGHT_IDS,
    SHORTEN_WIDTH_IDS,
    NamingOptions,
)
from PySide6.QtWidgets import (
    QCheckBox,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from font_naming_assistant.project.session import ProjectSession
from font_naming_assistant.project.state import LINKED_STYLES, default_options
from font_naming_assistant.widgets.card import Card

FLAGS = {
    "super_family": (
        "Super family",
        "Width and optical size words go in the subfamily names instead of the family names.",
    ),
    "alt_uid": ("Alternative unique ID", "nameID 3 as 'Manufacturer: Family-Subfamily: Year'."),
    "oblique_not_italic": (
        "Oblique is not italic",
        "Don't set the italic flags on oblique fonts (for families with italic and oblique).",
    ),
    "auto_shorten": (
        "Shorten long names",
        "Use the short words, one kind at a time, when a name is too long.",
    ),
    "cff": ("Write CFF names", "Also write the names in the CFF table of PostScript fonts."),
}
SHORTEN = {
    "shorten_width": ("Width", SHORTEN_WIDTH_IDS),
    "shorten_weight": ("Weight", SHORTEN_WEIGHT_IDS),
    "shorten_slope": ("Slope", SHORTEN_SLOPE_IDS),
    "shorten_optical": ("Optical size", SHORTEN_OPTICAL_IDS),
}
ELIDABLE = {
    "width": ("Width", "width_elidable", "keep_width_elidable"),
    "weight": ("Weight", "weight_elidable", "keep_weight_elidable"),
    "optical": ("Optical size", "optical_elidable", "keep_optical_elidable"),
}


class IdChecks(QWidget):
    """A check box per name ID."""

    def __init__(self, ids: Iterable[int]) -> None:
        super().__init__()
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self.boxes: dict[int, QCheckBox] = {}
        for name_id in ids:
            box = QCheckBox(str(name_id))
            self.boxes[name_id] = box
            layout.addWidget(box)
        layout.addStretch()

    def values(self) -> set[int]:
        return {i for i, box in self.boxes.items() if box.isChecked()}

    def set_values(self, values: set[int]) -> None:
        for name_id, box in self.boxes.items():
            box.setChecked(name_id in values)


class OptionsPage(QWidget):
    """Edits ``state.options``; every change updates the preview."""

    def __init__(self, session: ProjectSession) -> None:
        super().__init__()
        self.session = session
        self._loading = False

        self.linked = QCheckBox("Link a regular and a bold weight")
        self.linked.setToolTip(
            "Both get the family name alone in nameID 1; the bold one gets the bold flag and "
            "'Bold' in nameID 2."
        )
        self.linked_regular = QSpinBox()
        self.linked_bold = QSpinBox()
        for spin in (self.linked_regular, self.linked_bold):
            spin.setRange(1, 1000)
            spin.setSingleStep(50)
        linked_row = QHBoxLayout()
        linked_row.setSpacing(8)
        linked_row.addWidget(QLabel("Regular"))
        linked_row.addWidget(self.linked_regular)
        linked_row.addSpacing(12)
        linked_row.addWidget(QLabel("Bold"))
        linked_row.addWidget(self.linked_bold)
        linked_row.addStretch()
        self.linked_error = QLabel("The two weights must differ.")
        self.linked_error.setObjectName("previewWarnings")
        self.linked_error.hide()
        linked_card = Card(
            "Linked styles",
            "The regular and bold weights form one family, as in Word's Bold button.",
        )
        linked_card.body.addWidget(self.linked)
        linked_card.body.addLayout(linked_row)
        linked_card.body.addWidget(self.linked_error)

        elidable_card = Card(
            "Elidable words", "Words left out of the names, as in 'Regular' or 'Normal'."
        )
        elidable_form = QFormLayout()
        elidable_form.setHorizontalSpacing(12)
        self.elidable: dict[str, tuple[QLineEdit, QCheckBox]] = {}
        for key, (label, _, _) in ELIDABLE.items():
            edit = QLineEdit()
            keep = QCheckBox("Keep it")
            keep.setToolTip("Keep the word in the names even though it can be left out")
            row = QHBoxLayout()
            row.addWidget(edit, stretch=1)
            row.addWidget(keep)
            elidable_form.addRow(label, row)
            self.elidable[key] = (edit, keep)
        elidable_card.body.addLayout(elidable_form)

        names_card = Card("Name IDs", "Which names are written, and where the short words go.")
        names_form = QFormLayout()
        names_form.setHorizontalSpacing(12)
        names_form.setVerticalSpacing(10)
        self.exclude = IdChecks(NAME_IDS)
        names_form.addRow("Don't write", self.exclude)
        self.shorten: dict[str, IdChecks] = {}
        for field_name, (label, ids) in SHORTEN.items():
            checks = IdChecks(ids)
            self.shorten[field_name] = checks
            names_form.addRow(f"Short {label.lower()} word in", checks)
        names_card.body.addLayout(names_form)

        flags_card = Card("Other options")
        self.flags: dict[str, QCheckBox] = {}
        for field_name, (label, description) in FLAGS.items():
            box = QCheckBox(label)
            box.setToolTip(description)
            self.flags[field_name] = box
            text = QLabel(description)
            text.setObjectName("optionDescription")
            text.setWordWrap(True)
            flags_card.body.addWidget(box)
            flags_card.body.addWidget(text)

        self.reset_button = QPushButton("Reset defaults")
        self.reset_button.setToolTip("Put back the default options")
        self.reset_button.clicked.connect(self.reset)
        note = QLabel(
            "The options of 'ftcli assistant commit'. They are saved in "
            "ftCLI_files/assistant_options.json when they differ from the defaults."
        )
        note.setObjectName("projectStatus")
        note.setWordWrap(True)
        top = QHBoxLayout()
        top.addWidget(note, stretch=1)
        top.addWidget(self.reset_button)

        left = QVBoxLayout()
        left.setSpacing(12)
        left.addWidget(elidable_card)
        left.addWidget(names_card)
        left.addStretch()
        right = QVBoxLayout()
        right.setSpacing(12)
        right.addWidget(linked_card)
        right.addWidget(flags_card)
        right.addStretch()
        columns = QHBoxLayout()
        columns.setSpacing(12)
        columns.addLayout(left, stretch=1)
        columns.addLayout(right, stretch=1)
        content = QWidget()
        content.setObjectName("page")
        layout = QVBoxLayout(content)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)
        layout.addLayout(top)
        layout.addLayout(columns)
        layout.addStretch()
        scroll = QScrollArea()
        scroll.setObjectName("pageScroll")
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setWidgetResizable(True)
        scroll.setWidget(content)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 8, 0, 0)
        outer.addWidget(scroll)

        self.linked.toggled.connect(self._changed)
        for spin in (self.linked_regular, self.linked_bold):
            spin.valueChanged.connect(self._changed)
        for edit, keep in self.elidable.values():
            edit.textChanged.connect(self._changed)
            keep.toggled.connect(self._changed)
        for checks in (self.exclude, *self.shorten.values()):
            for box in checks.boxes.values():
                box.toggled.connect(self._changed)
        for box in self.flags.values():
            box.toggled.connect(self._changed)
        session.state_replaced.connect(self.load)
        self.load()

    @property
    def options(self) -> NamingOptions | None:
        state = self.session.state
        return state.options if state is not None else None

    def load(self) -> None:
        """Show the options of the open project."""
        options = self.options or default_options()
        self._loading = True
        linked = options.linked_styles
        self.linked.setChecked(linked is not None)
        regular, bold = linked or LINKED_STYLES
        self.linked_regular.setValue(regular)
        self.linked_bold.setValue(bold)
        for key, (_, word_field, keep_field) in ELIDABLE.items():
            edit, keep = self.elidable[key]
            edit.setText(getattr(options, word_field))
            keep.setChecked(getattr(options, keep_field))
        self.exclude.set_values(options.exclude_name_ids)
        for field_name, checks in self.shorten.items():
            checks.set_values(getattr(options, field_name))
        for field_name, box in self.flags.items():
            box.setChecked(getattr(options, field_name))
        self._loading = False
        self._sync_enabled()
        self.setEnabled(self.options is not None)

    def reset(self) -> None:
        state = self.session.state
        if state is None:
            return
        state.options = default_options()
        self.load()
        self.session.mark_changed()

    def _sync_enabled(self) -> None:
        for spin in (self.linked_regular, self.linked_bold):
            spin.setEnabled(self.linked.isChecked())
        same = self.linked.isChecked() and self.linked_regular.value() == self.linked_bold.value()
        self.linked_error.setVisible(same)

    def _changed(self) -> None:
        self._sync_enabled()
        options = self.options
        if self._loading or options is None:
            return
        if self.linked.isChecked():
            regular, bold = self.linked_regular.value(), self.linked_bold.value()
            if regular == bold:
                return
            options.linked_styles = (min(regular, bold), max(regular, bold))
        else:
            options.linked_styles = None
        for key, (_, word_field, keep_field) in ELIDABLE.items():
            edit, keep = self.elidable[key]
            setattr(options, word_field, edit.text().strip())
            setattr(options, keep_field, keep.isChecked())
        options.exclude_name_ids = self.exclude.values()
        for field_name, checks in self.shorten.items():
            setattr(options, field_name, checks.values())
        for field_name, box in self.flags.items():
            setattr(options, field_name, box.isChecked())
        self.session.mark_changed()
