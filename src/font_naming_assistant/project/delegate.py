"""Editors of the rows table. An edit on a selected row applies to all the selected rows."""

from collections.abc import Callable

from foundrytools_cli.lib.assistant.styles_mapping import StylesMapping
from PySide6.QtCore import (
    QAbstractItemModel,
    QEvent,
    QModelIndex,
    QPersistentModelIndex,
    QRect,
    Qt,
    QTimer,
)
from PySide6.QtGui import QKeyEvent, QMouseEvent, QPainter
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QLineEdit,
    QStyle,
    QStyledItemDelegate,
    QStyleOptionViewItem,
    QWidget,
)

from font_naming_assistant.project.edits import SLOPES
from font_naming_assistant.project.rows_model import (
    FAMILY,
    OPTICAL,
    SELECTED,
    SLOPE,
    WEIGHT,
    WIDTH,
    RowsModel,
    words,
)

Index = QModelIndex | QPersistentModelIndex

#: Side of the check box drawn in the check column, border included (as INDICATOR_SIZE).
CHECK_SIZE = 16


def check_rect(cell: QRect) -> QRect:
    """The check box of a cell of the check column: centered in the cell."""
    rect = QRect(0, 0, CHECK_SIZE, CHECK_SIZE)
    rect.moveCenter(cell.center())
    return rect


def fill_choices(combo: QComboBox, column: int, mapping: StylesMapping) -> None:
    """The choices of the editor of a width, weight, slope or optical size column."""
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


class RowsDelegate(QStyledItemDelegate):
    """
    :param selected_rows: Returns the rows selected in the view; an edit of one of them is
        applied to all of them.
    """

    def __init__(self, selected_rows: Callable[[], list[int]], parent: QWidget | None = None):
        super().__init__(parent)
        self._selected_rows = selected_rows

    def paint(self, painter: QPainter, option: QStyleOptionViewItem, index: Index) -> None:
        if index.column() != SELECTED:
            super().paint(painter, option, index)
            return
        # The default drawing puts the check box after the item padding of the style sheet,
        # off the center of the narrow column: draw the background, then a centered box.
        opt = QStyleOptionViewItem(option)
        self.initStyleOption(opt, index)
        widget = opt.widget  # type: ignore[attr-defined]
        style = widget.style() if widget is not None else QApplication.style()
        opt.features &= ~QStyleOptionViewItem.ViewItemFeature.HasCheckIndicator
        opt.text = ""
        style.drawControl(QStyle.ControlElement.CE_ItemViewItem, opt, painter, widget)
        box = QStyleOptionViewItem(option)
        box.rect = check_rect(option.rect)  # type: ignore[attr-defined]
        checked = index.data(Qt.ItemDataRole.CheckStateRole) == Qt.CheckState.Checked
        box.state = (box.state & ~(QStyle.StateFlag.State_On | QStyle.StateFlag.State_Off)) | (  # type: ignore[attr-defined]
            QStyle.StateFlag.State_On if checked else QStyle.StateFlag.State_Off
        )
        style.drawPrimitive(
            QStyle.PrimitiveElement.PE_IndicatorItemViewItemCheck, box, painter, widget
        )

    def editorEvent(  # noqa: N802
        self,
        event: QEvent,
        model: QAbstractItemModel,
        option: QStyleOptionViewItem,
        index: Index,
    ) -> bool:
        if index.column() != SELECTED:
            return super().editorEvent(event, model, option, index)
        if not index.flags() & Qt.ItemFlag.ItemIsUserCheckable:
            return False
        kind = event.type()
        if kind in (QEvent.Type.MouseButtonPress, QEvent.Type.MouseButtonDblClick):
            # Swallow them, so a click on the box doesn't change the selected rows.
            return isinstance(event, QMouseEvent) and check_rect(
                option.rect  # type: ignore[attr-defined]
            ).contains(event.position().toPoint())
        if kind == QEvent.Type.MouseButtonRelease:
            if not (
                isinstance(event, QMouseEvent)
                and event.button() == Qt.MouseButton.LeftButton
                and check_rect(option.rect).contains(event.position().toPoint())  # type: ignore[attr-defined]
            ):
                return False
        elif kind == QEvent.Type.KeyPress:
            if not (
                isinstance(event, QKeyEvent)
                and event.key() in (Qt.Key.Key_Space, Qt.Key.Key_Select)
            ):
                return False
        else:
            return False
        checked = index.data(Qt.ItemDataRole.CheckStateRole) == Qt.CheckState.Checked
        new = Qt.CheckState.Unchecked if checked else Qt.CheckState.Checked
        return model.setData(index, new.value, Qt.ItemDataRole.CheckStateRole)

    def createEditor(  # noqa: N802
        self, parent: QWidget, option: QStyleOptionViewItem, index: Index
    ) -> QWidget:
        model = index.model()
        mapping = model.mapping if isinstance(model, RowsModel) else StylesMapping()
        column = index.column()
        if column == FAMILY:
            return QLineEdit(parent)
        combo = QComboBox(parent)
        combo.setObjectName("cellCombo")
        fill_choices(combo, column, mapping)
        # The cell is often narrower than the choices: size the editor and its list to them.
        combo.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToContents)
        view = combo.view()
        view.setMinimumWidth(view.sizeHintForColumn(0) + 32)
        if not combo.isEditable():
            # Open the list at once: the double click that started the edit picks a value.
            QTimer.singleShot(0, combo, combo.showPopup)
        return combo

    def updateEditorGeometry(  # noqa: N802
        self, editor: QWidget, option: QStyleOptionViewItem, index: Index
    ) -> None:
        rect = QRect(option.rect)  # type: ignore[attr-defined]
        if isinstance(editor, QComboBox):
            rect.setWidth(max(rect.width(), editor.sizeHint().width()))
        editor.setGeometry(rect)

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
