"""The inspector of the Fonts page: edits all the selected rows at once, then the preview."""

from collections.abc import Callable
from typing import Any

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox,
    QFormLayout,
    QFrame,
    QLabel,
    QLineEdit,
    QVBoxLayout,
    QWidget,
)

from font_naming_assistant.project.delegate import fill_choices
from font_naming_assistant.project.rows_model import (
    FAMILY,
    OPTICAL,
    SLOPE,
    WEIGHT,
    WIDTH,
    RowsModel,
    edit_value,
)

#: Shown in a field when the selected rows have different values.
MIXED = "Different values"
NO_SELECTION = "No font selected"
#: (column, label) of the fields, in order.
FIELDS = (
    (FAMILY, "Family"),
    (WIDTH, "Width"),
    (WEIGHT, "Weight"),
    (SLOPE, "Slope"),
    (OPTICAL, "Optical size"),
)


def common_value(model: RowsModel, rows: list[int], column: int) -> tuple[bool, Any]:
    """(True, value) when all the rows have the same value in a column, else (False, None)."""
    values = {edit_value(model.rows[i], column) for i in rows}
    if len(values) == 1:
        return True, values.pop()
    return False, None


def selection_title(count: int) -> str:
    if count == 0:
        return NO_SELECTION
    return f"{count} font{'s' if count != 1 else ''} selected"


class Inspector(QWidget):
    """
    The fields of the rows selected in the table. A field shows the value the rows share, or
    "Different values"; changing it changes all the selected rows.

    :param selected_rows: The rows selected in the table.
    """

    def __init__(
        self,
        model: RowsModel,
        selected_rows: Callable[[], list[int]],
        preview: QWidget,
    ) -> None:
        super().__init__()
        self.setObjectName("inspector")
        # A plain QWidget paints a style sheet background only with this attribute.
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.model = model
        self._selected_rows = selected_rows
        self.title = QLabel(NO_SELECTION)
        self.title.setObjectName("inspectorTitle")
        self.hint = QLabel("Changes apply to all the selected fonts")
        self.hint.setObjectName("projectStatus")
        self.family = QLineEdit()
        self.family.editingFinished.connect(self._family_edited)
        self.combos: dict[int, QComboBox] = {}
        form = QFormLayout()
        form.setContentsMargins(0, 4, 0, 4)
        form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.DontWrapRows)
        form.setVerticalSpacing(6)
        form.setHorizontalSpacing(12)
        for column, label in FIELDS:
            if column == FAMILY:
                form.addRow(label, self.family)
                continue
            combo = QComboBox()
            combo.setPlaceholderText(MIXED)
            combo.activated.connect(lambda _i, c=column: self._combo_chosen(c))
            if column == OPTICAL:
                combo.setEditable(True)
                edit = combo.lineEdit()
                if edit is not None:
                    edit.editingFinished.connect(lambda c=column: self._combo_chosen(c))
            self.combos[column] = combo
            form.addRow(label, combo)
        self.form = QWidget()
        self.form.setLayout(form)
        rule = QFrame()
        rule.setObjectName("cardHeaderLine")
        rule.setFixedHeight(1)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 12, 16, 12)
        layout.setSpacing(6)
        layout.addWidget(self.title)
        layout.addWidget(self.hint)
        layout.addWidget(self.form)
        layout.addSpacing(6)
        layout.addWidget(rule)
        layout.addSpacing(6)
        layout.addWidget(preview, stretch=1)
        self._rows: list[int] = []
        self.refresh()

    def refresh(self) -> None:
        """Show the values of the selected rows."""
        rows = [i for i in self._selected_rows() if i < len(self.model.rows)]
        self._rows = rows
        self.title.setText(selection_title(len(rows)))
        self.hint.setVisible(len(rows) > 1)
        self.form.setEnabled(bool(rows))
        same, value = common_value(self.model, rows, FAMILY) if rows else (True, "")
        self.family.blockSignals(True)
        self.family.setText(str(value) if same else "")
        self.family.setPlaceholderText("" if same else MIXED)
        self.family.blockSignals(False)
        for column, combo in self.combos.items():
            combo.blockSignals(True)
            combo.clear()
            fill_choices(combo, column, self.model.mapping)
            same, value = common_value(self.model, rows, column) if rows else (False, None)
            position = combo.findData(value) if same else -1
            if same and position < 0 and value is not None:
                if combo.isEditable():
                    combo.setEditText(str(value))
                else:
                    # A class missing from the styles mapping: keep it as a choice.
                    combo.addItem(str(value), value)
                    position = combo.count() - 1
            if position >= 0 or not combo.isEditable():
                combo.setCurrentIndex(position)
            elif not same:
                combo.setEditText("")
            edit = combo.lineEdit()
            if edit is not None:
                edit.setPlaceholderText("" if same or not rows else MIXED)
            combo.blockSignals(False)

    def _family_edited(self) -> None:
        text = self.family.text().strip()
        if not self._rows or not text:
            return
        same, value = common_value(self.model, self._rows, FAMILY)
        if same and value == text:
            return
        self.model.apply(self._rows, FAMILY, text)

    def _combo_chosen(self, column: int) -> None:
        combo = self.combos[column]
        if not self._rows:
            return
        if combo.isEditable():
            value: Any = combo.currentText().strip()
            same, current = common_value(self.model, self._rows, column)
            if not value and not same:
                return
        else:
            if combo.currentIndex() < 0:
                return
            value = combo.currentData()
            same, current = common_value(self.model, self._rows, column)
        if same and current == value:
            return
        self.model.apply(self._rows, column, value)
