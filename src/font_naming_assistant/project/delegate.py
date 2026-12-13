"""Editors of the rows table. An edit on a selected row applies to all the selected rows."""

from collections.abc import Callable

from foundrytools_cli.lib.assistant.styles_mapping import StylesMapping
from PySide6.QtCore import QAbstractItemModel, QModelIndex, QPersistentModelIndex, Qt
from PySide6.QtWidgets import (
    QComboBox,
    QLineEdit,
    QStyledItemDelegate,
    QStyleOptionViewItem,
    QWidget,
)

from font_naming_assistant.project.edits import SLOPES
from font_naming_assistant.project.rows_model import (
    FAMILY,
    OPTICAL,
    SLOPE,
    WEIGHT,
    WIDTH,
    RowsModel,
    words,
)

Index = QModelIndex | QPersistentModelIndex


class RowsDelegate(QStyledItemDelegate):
    """
    :param selected_rows: Returns the rows selected in the view; an edit of one of them is
        applied to all of them.
    """

    def __init__(self, selected_rows: Callable[[], list[int]], parent: QWidget | None = None):
        super().__init__(parent)
        self._selected_rows = selected_rows

    def createEditor(  # noqa: N802
        self, parent: QWidget, option: QStyleOptionViewItem, index: Index
    ) -> QWidget:
        model = index.model()
        mapping = model.mapping if isinstance(model, RowsModel) else StylesMapping()
        column = index.column()
        if column == FAMILY:
            return QLineEdit(parent)
        combo = QComboBox(parent)
        if column == WIDTH:
            for value, (short, long) in sorted(mapping.widths.items()):
                combo.addItem(f"{value} · {words(long, short)}", value)
        elif column == WEIGHT:
            for value, (short, long) in sorted(mapping.weights.items()):
                combo.addItem(f"{value} · {words(long, short)}", value)
        elif column == SLOPE:
            for key, label in SLOPES.items():
                combo.addItem(label, key)
        elif column == OPTICAL:
            combo.setEditable(True)
            combo.addItem("", "")
            for _short, long in mapping.optical_sizes:
                combo.addItem(long, long)
        return combo

    def setEditorData(self, editor: QWidget, index: Index) -> None:  # noqa: N802
        value = index.data(Qt.ItemDataRole.EditRole)
        if isinstance(editor, QLineEdit):
            editor.setText(str(value))
            return
        if isinstance(editor, QComboBox):
            position = editor.findData(value)
            if position < 0 and index.column() in (WIDTH, WEIGHT):
                # A class missing from the styles mapping: keep it as a choice.
                editor.addItem(str(value), value)
                position = editor.count() - 1
            if position >= 0:
                editor.setCurrentIndex(position)
            elif editor.isEditable():
                editor.setEditText(str(value))

    def setModelData(  # noqa: N802
        self, editor: QWidget, model: QAbstractItemModel, index: Index
    ) -> None:
        if isinstance(editor, QLineEdit):
            value: object = editor.text()
            if not str(value).strip():
                return
        elif isinstance(editor, QComboBox):
            value = editor.currentText().strip() if editor.isEditable() else editor.currentData()
        else:
            return
        selected = self._selected_rows()
        rows = selected if index.row() in selected else [index.row()]
        if isinstance(model, RowsModel):
            model.apply(rows, index.column(), value)
