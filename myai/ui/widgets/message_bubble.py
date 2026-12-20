"""Styled user and assistant message bubbles with Markdown, code blocks, Copy, and Regenerate."""

from __future__ import annotations

from PySide6.QtCore import QEasingCurve, QPropertyAnimation, Qt, Signal
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import (
    QFrame,
    QGraphicsOpacityEffect,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from myai.ui.theme import COLORS
from myai.ui.widgets.markdown_view import MarkdownMessageBody


class MessageBubble(QWidget):
    """Single chat message row aligned left (NovaMind) or right (user)."""

    regenerate_requested = Signal()

    def __init__(
        self,
        role: str,
        content: str,
        *,
        thinking: str | None = None,
        model: str | None = None,
        show_regenerate: bool = False,
        streaming: bool = False,
        animate: bool = False,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self.role = role
        self._content = content
        self._thinking = thinking or ""
        self._model = model or ""
        self._thinking_visible = False

        outer = QHBoxLayout(self)
        outer.setContentsMargins(0, 5, 0, 5)
        outer.setSpacing(0)

        self.card = QFrame()
        self.card.setObjectName("UserBubble" if role == "user" else "AiBubble")
        self.card.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Minimum)
        self.card.setMaximumWidth(620 if role == "user" else 820)
        self.card.setMinimumWidth(260 if role == "user" else 420)

        card_layout = QVBoxLayout(self.card)
        card_layout.setContentsMargins(18, 13, 18, 13)
        card_layout.setSpacing(7)

        # Header row
        header = QHBoxLayout()
        header.setSpacing(6)
        role_text = "YOU" if role == "user" else f"NOVAMIND  •  {self._model or 'Local'}"
        self.role_label = QLabel(role_text)
        self.role_label.setObjectName("BubbleRoleUser" if role == "user" else "BubbleRole")
        header.addWidget(self.role_label)
        header.addStretch()

        self.thinking_btn = QPushButton("Show Reasoning")
        self.thinking_btn.setObjectName("BubbleAction")
        self.thinking_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.thinking_btn.clicked.connect(self._toggle_thinking)
        self.thinking_btn.setVisible(bool(self._thinking))
        header.addWidget(self.thinking_btn)

        self.regen_btn = QPushButton("Regenerate")
        self.regen_btn.setObjectName("BubbleAction")
        self.regen_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.regen_btn.clicked.connect(self.regenerate_requested.emit)
        self.regen_btn.setVisible(role != "user" and show_regenerate)
        header.addWidget(self.regen_btn)

        self.copy_btn = QPushButton("Copy")
        self.copy_btn.setObjectName("BubbleAction")
        self.copy_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.copy_btn.clicked.connect(self._copy_content)
        header.addWidget(self.copy_btn)
        card_layout.addLayout(header)

        # Optional collapsible reasoning block
        self.thinking_label = QLabel(self._thinking)
        self.thinking_label.setObjectName("ThinkingText")
        self.thinking_label.setWordWrap(True)
        self.thinking_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.thinking_label.setVisible(False)
        card_layout.addWidget(self.thinking_label)

        # Body
        if role == "user":
            self.user_label = QLabel(content)
            self.user_label.setObjectName("BubbleContent")
            self.user_label.setWordWrap(True)
            self.user_label.setTextFormat(Qt.TextFormat.PlainText)
            self.user_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            card_layout.addWidget(self.user_label)
            self.markdown_body = None
        else:
            self.user_label = None
            self.markdown_body = MarkdownMessageBody()
            if streaming:
                self.markdown_body.set_plain_stream_text(content)
            else:
                self.markdown_body.set_markdown(content)
            card_layout.addWidget(self.markdown_body)

        if role == "user":
            outer.addStretch(1)
            outer.addWidget(self.card, 0)
        else:
            outer.addWidget(self.card, 0)
            outer.addStretch(1)

        if animate:
            self._fade_in()

    def set_content(self, content: str, *, render_markdown: bool = True) -> None:
        self._content = content
        if self.markdown_body is not None:
            if render_markdown:
                self.markdown_body.set_markdown(content)
            else:
                self.markdown_body.set_plain_stream_text(content)
        elif self.user_label is not None:
            self.user_label.setText(content)

    def append_content(self, delta: str) -> None:
        self._content += delta
        if self.markdown_body is not None:
            self.markdown_body.set_plain_stream_text(self._content)

    def append_thinking(self, delta: str) -> None:
        self._thinking += delta
        self.thinking_label.setText(self._thinking.strip())
        if not self.thinking_btn.isVisible():
            self.thinking_btn.setVisible(True)

    def set_thinking(self, thinking: str | None) -> None:
        self._thinking = thinking or ""
        self.thinking_label.setText(self._thinking)
        self.thinking_btn.setVisible(bool(self._thinking))

    def set_model(self, model: str | None) -> None:
        self._model = model or ""
        if self.role != "user":
            self.role_label.setText(f"NOVAMIND  •  {self._model or 'Local'}")

    def set_show_regenerate(self, show: bool) -> None:
        self.regen_btn.setVisible(self.role != "user" and show)

    def _toggle_thinking(self) -> None:
        self._thinking_visible = not self._thinking_visible
        self.thinking_label.setVisible(self._thinking_visible)
        self.thinking_btn.setText("Hide Reasoning" if self._thinking_visible else "Show Reasoning")

    def _copy_content(self) -> None:
        clipboard = QGuiApplication.clipboard()
        if clipboard is not None:
            clipboard.setText(self._content)
        self.copy_btn.setText("Copied")

    def _fade_in(self) -> None:
        effect = QGraphicsOpacityEffect(self.card)
        effect.setOpacity(0.0)
        self.card.setGraphicsEffect(effect)
        anim = QPropertyAnimation(effect, b"opacity", self)
        anim.setDuration(200)
        anim.setStartValue(0.0)
        anim.setEndValue(1.0)
        anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        anim.finished.connect(lambda: self.card.setGraphicsEffect(None))
        self._anim = anim
        anim.start()


class TypingIndicator(QWidget):
    """Animated crimson waiting indicator shown before the first token arrives."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._step = 0
        outer = QHBoxLayout(self)
        outer.setContentsMargins(0, 5, 0, 5)

        card = QFrame()
        card.setObjectName("AiBubble")
        card_layout = QHBoxLayout(card)
        card_layout.setContentsMargins(18, 11, 18, 11)
        self.label = QLabel("NovaMind is thinking  ●")
        self.label.setStyleSheet(f"color: {COLORS['text_secondary']}; font-size: 13px;")
        card_layout.addWidget(self.label)

        outer.addWidget(card, 0)
        outer.addStretch(1)

    def advance(self) -> None:
        self._step = (self._step + 1) % 3
        dots = " ".join(["●"] * (self._step + 1))
        self.label.setText(f"NovaMind is thinking  {dots}")
