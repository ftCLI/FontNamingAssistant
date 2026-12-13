"""A card: a white panel with a heading, an optional hint and actions, a line, then a body."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QVBoxLayout, QWidget

CARD_INSET = 16


class Card(QWidget):
    """
    :param title: The heading.
    :param hint: A muted line under the heading, if any.

    Add widgets to :attr:`header_actions` (right of the heading) and :attr:`body`.
    """

    def __init__(self, title: str, hint: str = "") -> None:
        super().__init__()
        self.setObjectName("panelCard")
        # A plain QWidget paints a style sheet background only with this attribute.
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.heading = QLabel(title)
        self.heading.setObjectName("cardHeading")
        self.hint = QLabel(hint)
        self.hint.setObjectName("projectStatus")
        self.hint.setWordWrap(True)
        self.hint.setVisible(bool(hint))
        titles = QVBoxLayout()
        titles.setSpacing(2)
        titles.addWidget(self.heading)
        titles.addWidget(self.hint)
        self.header_actions = QHBoxLayout()
        self.header_actions.setSpacing(8)
        header = QHBoxLayout()
        header.setContentsMargins(CARD_INSET, 12, CARD_INSET, 10)
        header.addLayout(titles, stretch=1)
        header.addLayout(self.header_actions)
        line = QFrame()
        line.setObjectName("cardHeaderLine")
        line.setFixedHeight(1)
        self.body = QVBoxLayout()
        self.body.setContentsMargins(CARD_INSET, 12, CARD_INSET, CARD_INSET)
        self.body.setSpacing(8)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addLayout(header)
        layout.addWidget(line)
        layout.addLayout(self.body, stretch=1)
