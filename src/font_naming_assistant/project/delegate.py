"""Editors of the rows table. An edit on a selected row applies to all the selected rows."""

from collections.abc import Callable

from foundrytools_cli.lib.assistant.styles_mapping import StylesMapping
from PySide6.QtCore import (
    QAbstractItemModel,
    QEvent,
    QModelIndex,
    QPersistentModelIndex,
    QPointF,
    QRect,
    QSize,
    Qt,
    QTimer,
)
from PySide6.QtGui import QColor, QFont, QFontMetrics, QKeyEvent, QMouseEvent, QPainter, QPen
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
    GROUP_ROLE,
    NAME,
    NAMES_ROLE,
    OPTICAL,
    SELECTED,
    SLOPE,
    WEIGHT,
    WIDTH,
    RowsModel,
    words,
)
from font_naming_assistant.widgets.styles import colors

Index = QModelIndex | QPersistentModelIndex

#: Side of the check box drawn in the check column, border included (as INDICATOR_SIZE).
CHECK_SIZE = 16


#: Width of the check column; a family row spans the whole row, its box is in this width.
CHECK_COLUMN_WIDTH = 40
COLLISION_TEXT = "collision"


def check_rect(cell: QRect, spanned: bool = False) -> QRect:
    """The check box of a cell of the check column (or of a family row): centered in it."""
    rect = QRect(0, 0, CHECK_SIZE, CHECK_SIZE)
    if spanned:
        rect.moveCenter(QRect(cell.left(), cell.top(), CHECK_COLUMN_WIDTH, cell.height()).center())
    else:
        rect.moveCenter(cell.center())
    return rect


def _is_group(index: Index) -> bool:
    return bool(index.data(GROUP_ROLE))


def choices(column: int, mapping: StylesMapping) -> list[tuple[str, object]]:
    """(label, value) of the values of a width, weight, slope or optical size column."""
    if column == WIDTH:
        return [
            (f"{v} · {words(long, short)}", v)
            for v, (short, long) in sorted(mapping.widths.items())
        ]
    if column == WEIGHT:
        return [
            (f"{v} · {words(long, short)}", v)
            for v, (short, long) in sorted(mapping.weights.items())
        ]
    if column == SLOPE:
        return [(label, key) for key, label in SLOPES.items()]
    if column == OPTICAL:
        return [(long, long) for _short, long in mapping.optical_sizes]
    return []


#: Room on the right of a cell with a menu of values, for its arrow.
ARROW_ROOM = 22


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

    def __init__(
        self,
        selected_rows: Callable[[], list[int]],
        parent: QWidget | None = None,
        hovered: Callable[[], tuple[int, int] | None] | None = None,
    ):
        super().__init__(parent)
        self._selected_rows = selected_rows
        self._hovered = hovered

    def paint(self, painter: QPainter, option: QStyleOptionViewItem, index: Index) -> None:
        if _is_group(index):
            self._paint_group(painter, option, index)
        elif index.column() == SELECTED:
            self._paint_check(painter, option, index)
        elif index.column() == NAME:
            self._paint_names(painter, option, index)
        elif index.column() in (WIDTH, WEIGHT, SLOPE, OPTICAL):
            self._paint_choice(painter, option, index)
        else:
            super().paint(painter, option, index)

    def sizeHint(self, option: QStyleOptionViewItem, index: Index) -> QSize:  # noqa: N802
        size = super().sizeHint(option, index)
        if index.column() in (WIDTH, WEIGHT, SLOPE, OPTICAL) and not _is_group(index):
            size.setWidth(size.width() + ARROW_ROOM)
        return size

    def _paint_choice(self, painter: QPainter, option: QStyleOptionViewItem, index: Index) -> None:
        """A value picked from a menu: a field shows under the pointer, with its arrow."""
        self._background(painter, option, index)
        palette = colors()
        rect = QRect(option.rect)  # type: ignore[attr-defined]
        state = option.state  # type: ignore[attr-defined]
        if self._hovered is not None:
            model = index.model()
            font = model.font_index(index) if isinstance(model, RowsModel) else None
            hovered = self._hovered() == (font, index.column())
        else:
            hovered = bool(state & QStyle.StateFlag.State_MouseOver)
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        field = rect.adjusted(2, 5, -4, -5)
        if hovered:
            painter.setPen(QPen(QColor(palette.border_strong), 1))
            painter.setBrush(QColor(palette.surface))
            painter.drawRoundedRect(field, 6, 6)
        text = str(index.data(Qt.ItemDataRole.DisplayRole) or "")
        metrics = QFontMetrics(option.font)  # type: ignore[attr-defined]
        text_rect = field.adjusted(8, 0, -ARROW_ROOM, 0)
        painter.setFont(option.font)  # type: ignore[attr-defined]
        painter.setPen(QColor(palette.text))
        painter.drawText(
            text_rect,
            Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft,
            metrics.elidedText(text, Qt.TextElideMode.ElideRight, text_rect.width()),
        )
        if hovered or state & QStyle.StateFlag.State_Selected:
            # A small chevron, drawn: the same on every platform.
            painter.setPen(QPen(QColor(palette.text_muted), 1.4))
            cx, cy = field.right() - 11, field.center().y()
            painter.drawPolyline(
                [QPointF(cx - 4, cy - 2), QPointF(cx, cy + 2), QPointF(cx + 4, cy - 2)]
            )
        painter.restore()

    def _background(self, painter: QPainter, option: QStyleOptionViewItem, index: Index) -> QStyle:
        opt = QStyleOptionViewItem(option)
        self.initStyleOption(opt, index)
        widget = opt.widget  # type: ignore[attr-defined]
        style = widget.style() if widget is not None else QApplication.style()
        opt.features &= ~QStyleOptionViewItem.ViewItemFeature.HasCheckIndicator
        opt.text = ""
        style.drawControl(QStyle.ControlElement.CE_ItemViewItem, opt, painter, widget)
        return style

    def _draw_box(
        self, painter: QPainter, option: QStyleOptionViewItem, rect: QRect, state: Qt.CheckState
    ) -> None:
        widget = option.widget  # type: ignore[attr-defined]
        style = widget.style() if widget is not None else QApplication.style()
        box = QStyleOptionViewItem(option)
        box.rect = rect  # type: ignore[attr-defined]
        flags = (
            QStyle.StateFlag.State_On | QStyle.StateFlag.State_Off | QStyle.StateFlag.State_NoChange
        )
        box.state &= ~flags  # type: ignore[attr-defined]
        box.state |= {  # type: ignore[attr-defined]
            Qt.CheckState.Checked: QStyle.StateFlag.State_On,
            Qt.CheckState.PartiallyChecked: QStyle.StateFlag.State_NoChange,
        }.get(state, QStyle.StateFlag.State_Off)
        style.drawPrimitive(
            QStyle.PrimitiveElement.PE_IndicatorItemViewItemCheck, box, painter, widget
        )

    def _paint_check(self, painter: QPainter, option: QStyleOptionViewItem, index: Index) -> None:
        # The default drawing puts the check box after the item padding of the style sheet,
        # off the center of the narrow column: draw the background, then a centered box.
        self._background(painter, option, index)
        if option.state & QStyle.StateFlag.State_Selected:  # type: ignore[attr-defined]
            # A stripe on the left ties the selected rows to the selection bar.
            rect = option.rect  # type: ignore[attr-defined]
            painter.fillRect(
                QRect(rect.left(), rect.top(), 3, rect.height()), QColor(colors().accent)
            )
        state = Qt.CheckState(index.data(Qt.ItemDataRole.CheckStateRole))
        self._draw_box(painter, option, check_rect(option.rect), state)  # type: ignore[attr-defined]

    def _paint_group(self, painter: QPainter, option: QStyleOptionViewItem, index: Index) -> None:
        rect = QRect(option.rect)  # type: ignore[attr-defined]
        palette = colors()
        painter.save()
        painter.fillRect(rect, QColor(palette.list_alt))
        painter.setPen(QPen(QColor(palette.border)))
        painter.drawLine(rect.bottomLeft(), rect.bottomRight())
        painter.restore()
        if index.column() != 0:
            return
        state = Qt.CheckState(index.data(Qt.ItemDataRole.CheckStateRole))
        self._draw_box(painter, option, check_rect(rect, spanned=True), state)
        model = index.model()
        count = model.rowCount(model.index(index.row(), 0)) if model is not None else 0
        font = QFont(option.font)  # type: ignore[attr-defined]
        font.setBold(True)
        painter.save()
        painter.setFont(font)
        painter.setPen(QColor(palette.text_title))
        text_rect = rect.adjusted(CHECK_COLUMN_WIDTH, 0, -8, 0)
        family = str(index.data(Qt.ItemDataRole.DisplayRole) or "")
        align = Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft
        painter.drawText(text_rect, align, family)
        width = QFontMetrics(font).horizontalAdvance(family)
        painter.setFont(option.font)  # type: ignore[attr-defined]
        painter.setPen(QColor(palette.text_muted))
        painter.drawText(
            text_rect.adjusted(width + 10, 0, 0, 0),
            align,
            f"{count} font{'s' if count != 1 else ''}",
        )
        painter.restore()

    def _paint_names(self, painter: QPainter, option: QStyleOptionViewItem, index: Index) -> None:
        """Now → after writing: the old name struck out when it changes, collisions marked."""
        self._background(painter, option, index)
        names = index.data(NAMES_ROLE)
        if names is None:
            return
        palette = colors()
        rect = QRect(option.rect).adjusted(8, 0, -8, 0)  # type: ignore[attr-defined]
        base = QFont(option.font)  # type: ignore[attr-defined]
        align = Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft
        model = index.model()
        font = model.font_index(index) if isinstance(model, RowsModel) else None
        collides = font is not None and isinstance(model, RowsModel) and model.collides(font)
        badge_font = QFont(base)
        badge_font.setPointSizeF(max(base.pointSizeF() - 1.5, 7))
        badge_metrics = QFontMetrics(badge_font)
        badge_width = badge_metrics.horizontalAdvance(COLLISION_TEXT) + 14 if collides else 0
        available = rect.width() - (badge_width + 8 if collides else 0)
        painter.save()
        painter.setClipRect(option.rect)  # type: ignore[attr-defined]
        x = rect.left()
        if names.changed and names.current:
            old_font = QFont(base)
            old_font.setStrikeOut(True)
            metrics = QFontMetrics(old_font)
            old = metrics.elidedText(
                names.current, Qt.TextElideMode.ElideRight, max(available // 2, 40)
            )
            painter.setFont(old_font)
            painter.setPen(QColor(palette.text_muted))
            painter.drawText(QRect(x, rect.top(), available, rect.height()), align, old)
            x += metrics.horizontalAdvance(old) + 6
            painter.setFont(base)
            arrow = "→"
            painter.drawText(QRect(x, rect.top(), 20, rect.height()), align, arrow)
            x += QFontMetrics(base).horizontalAdvance(arrow) + 6
        new_font = QFont(base)
        new_font.setWeight(QFont.Weight.DemiBold if names.changed else QFont.Weight.Normal)
        metrics = QFontMetrics(new_font)
        room = max(rect.left() + available - x, 20)
        new = metrics.elidedText(names.new or "—", Qt.TextElideMode.ElideRight, room)
        painter.setFont(new_font)
        painter.setPen(QColor(palette.text if names.changed else palette.text_muted))
        painter.drawText(QRect(x, rect.top(), room, rect.height()), align, new)
        x += metrics.horizontalAdvance(new) + 8
        if collides:
            badge = QRect(x, 0, badge_width, badge_metrics.height() + 4)
            badge.moveCenter(QRect(x, rect.top(), badge_width, rect.height()).center())
            danger = QColor(palette.danger)
            fill = QColor(danger)
            fill.setAlpha(28)
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.setPen(QPen(danger, 1))
            painter.setBrush(fill)
            painter.drawRoundedRect(badge, badge.height() / 2, badge.height() / 2)
            painter.setFont(badge_font)
            painter.drawText(badge, Qt.AlignmentFlag.AlignCenter, COLLISION_TEXT)
        painter.restore()

    def editorEvent(  # noqa: N802
        self,
        event: QEvent,
        model: QAbstractItemModel,
        option: QStyleOptionViewItem,
        index: Index,
    ) -> bool:
        group = _is_group(index)
        if index.column() != SELECTED and not group:
            return super().editorEvent(event, model, option, index)
        if not index.flags() & Qt.ItemFlag.ItemIsUserCheckable:
            return False
        kind = event.type()
        if kind in (QEvent.Type.MouseButtonPress, QEvent.Type.MouseButtonDblClick):
            # Swallow them, so a click on the box doesn't change the selected rows.
            return isinstance(event, QMouseEvent) and check_rect(
                option.rect,
                group,  # type: ignore[attr-defined]
            ).contains(event.position().toPoint())
        if kind == QEvent.Type.MouseButtonRelease:
            if not (
                isinstance(event, QMouseEvent)
                and event.button() == Qt.MouseButton.LeftButton
                and check_rect(option.rect, group).contains(event.position().toPoint())  # type: ignore[attr-defined]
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
        # A click on a partly or not checked box checks; on a checked one, unchecks.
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
        if not isinstance(model, RowsModel):
            return
        font = model.font_index(index)
        if font is None:
            return
        selected = self._selected_rows()
        model.apply(selected if font in selected else [font], index.column(), value)
