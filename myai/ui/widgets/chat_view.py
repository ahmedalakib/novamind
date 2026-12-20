"""NovaMind welcome dashboard and streaming chat view."""

from __future__ import annotations

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from myai.config import APP_NAME, APP_TAGLINE
from myai.ui.theme import COLORS
from myai.ui.widgets.logo_widget import NovaMindLogo
from myai.ui.widgets.message_bubble import MessageBubble, TypingIndicator

_SUGGESTIONS = [
    ("Analyze architecture", "Compare modular monolith vs microservices for a local app."),
    ("Write clean code", "Write a Python helper to summarize files in a folder."),
    ("Research brief", "Explain how offline RAG works without cloud APIs."),
    ("Plan my day", "Design a focused 3-hour deep-work schedule."),
]


class ChatView(QWidget):
    suggestion_clicked = Signal(str)
    regenerate_requested = Signal()

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._streaming_bubble: MessageBubble | None = None
        self._typing_indicator: TypingIndicator | None = None
        self._bubbles: list[MessageBubble] = []
        self._typing_timer = QTimer(self)
        self._typing_timer.setInterval(420)
        self._typing_timer.timeout.connect(self._advance_typing)
        self._build_ui()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # Inline error banner
        self.error_banner = QFrame()
        self.error_banner.setObjectName("ErrorBanner")
        err_layout = QHBoxLayout(self.error_banner)
        err_layout.setContentsMargins(14, 10, 10, 10)
        self.error_label = QLabel("")
        self.error_label.setObjectName("ErrorText")
        self.error_label.setWordWrap(True)
        err_layout.addWidget(self.error_label, 1)

        dismiss_btn = QPushButton("x")
        dismiss_btn.setObjectName("ErrorDismiss")
        dismiss_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        dismiss_btn.clicked.connect(self.hide_error)
        err_layout.addWidget(dismiss_btn)

        banner_wrap = QHBoxLayout()
        banner_wrap.setContentsMargins(28, 10, 28, 0)
        banner_wrap.addWidget(self.error_banner)
        root.addLayout(banner_wrap)
        self.error_banner.setVisible(False)

        # Scroll area
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        self.inner = QWidget()
        self.inner_layout = QVBoxLayout(self.inner)
        self.inner_layout.setContentsMargins(32, 20, 32, 16)
        self.inner_layout.setSpacing(6)

        self.welcome_widget = self._build_welcome()
        self.inner_layout.addWidget(self.welcome_widget, 1)
        self.inner_layout.addStretch(1)

        self.scroll.setWidget(self.inner)
        root.addWidget(self.scroll, 1)

    def _build_welcome(self) -> QWidget:
        wrap = QWidget()
        layout = QVBoxLayout(wrap)
        layout.setContentsMargins(0, 38, 0, 24)
        layout.setSpacing(10)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        logo_row = QHBoxLayout()
        logo_row.setAlignment(Qt.AlignmentFlag.AlignCenter)
        logo_row.addWidget(NovaMindLogo(84))
        layout.addLayout(logo_row)

        title = QLabel(APP_NAME)
        title.setObjectName("WelcomeTitle")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)

        tagline = QLabel(APP_TAGLINE)
        tagline.setObjectName("WelcomeTagline")
        tagline.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(tagline)

        self.dashboard_status = QLabel("●  Connecting to local Ollama...")
        self.dashboard_status.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.dashboard_status.setStyleSheet(
            f"color: {COLORS['text_muted']}; font-size: 12px; padding-top: 4px; padding-bottom: 10px;"
        )
        layout.addWidget(self.dashboard_status)

        grid = QGridLayout()
        grid.setSpacing(10)
        grid.setContentsMargins(0, 10, 0, 0)
        for idx, (heading, prompt) in enumerate(_SUGGESTIONS):
            btn = QPushButton(f"{heading}\n{prompt}")
            btn.setObjectName("SuggestionChip")
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setMinimumWidth(360)
            btn.setMaximumWidth(400)
            btn.clicked.connect(
                lambda checked=False, p=prompt: self.suggestion_clicked.emit(p)
            )
            grid.addWidget(btn, idx // 2, idx % 2)
        layout.addLayout(grid)
        return wrap

    def set_dashboard_status(self, state: str, text: str) -> None:
        color = {
            "ok": COLORS["success"],
            "warn": COLORS["warning"],
            "error": COLORS["error"],
        }.get(state, COLORS["text_muted"])
        self.dashboard_status.setStyleSheet(
            f"color: {color}; font-size: 12px; font-weight: 600; padding-top: 4px; padding-bottom: 10px;"
        )
        self.dashboard_status.setText(f"●  {text}")

    def clear_messages(self) -> None:
        self.stop_loading()
        self._streaming_bubble = None
        self._bubbles.clear()
        for i in reversed(range(self.inner_layout.count())):
            item = self.inner_layout.itemAt(i)
            widget = item.widget()
            if widget is not None and widget is not self.welcome_widget:
                self.inner_layout.takeAt(i)
                widget.deleteLater()
        self.welcome_widget.setVisible(True)

    def load_messages(self, messages: list[dict]) -> None:
        self.clear_messages()
        if not messages:
            return
        self.welcome_widget.setVisible(False)
        for msg in messages:
            self.add_message(
                msg["role"],
                msg["content"],
                thinking=msg.get("thinking"),
                model=msg.get("model"),
                animate=False,
            )
        self._refresh_regenerate_buttons()
        self._scroll_to_bottom()

    def add_message(
        self,
        role: str,
        content: str,
        *,
        thinking: str | None = None,
        model: str | None = None,
        streaming: bool = False,
        animate: bool = True,
    ) -> MessageBubble:
        self.welcome_widget.setVisible(False)
        bubble = MessageBubble(
            role,
            content,
            thinking=thinking,
            model=model,
            streaming=streaming,
            animate=animate,
        )
        bubble.regenerate_requested.connect(self.regenerate_requested.emit)
        self._bubbles.append(bubble)
        insert_pos = max(0, self.inner_layout.count() - 1)
        self.inner_layout.insertWidget(insert_pos, bubble)
        self._scroll_to_bottom()
        return bubble

    def remove_last_assistant_bubble(self) -> None:
        if self._bubbles and self._bubbles[-1].role == "assistant":
            bubble = self._bubbles.pop()
            self.inner_layout.removeWidget(bubble)
            bubble.deleteLater()
        self._refresh_regenerate_buttons()

    def _refresh_regenerate_buttons(self) -> None:
        for i, bubble in enumerate(self._bubbles):
            is_last_assistant = (i == len(self._bubbles) - 1) and bubble.role == "assistant"
            bubble.set_show_regenerate(is_last_assistant)

    def start_loading(self) -> None:
        self.welcome_widget.setVisible(False)
        for bubble in self._bubbles:
            bubble.set_show_regenerate(False)
        if self._typing_indicator is not None:
            return
        self._typing_indicator = TypingIndicator()
        insert_pos = max(0, self.inner_layout.count() - 1)
        self.inner_layout.insertWidget(insert_pos, self._typing_indicator)
        self._typing_timer.start()
        self._scroll_to_bottom()

    def stop_loading(self) -> None:
        self._typing_timer.stop()
        if self._typing_indicator is not None:
            self._typing_indicator.deleteLater()
            self._typing_indicator = None

    def _advance_typing(self) -> None:
        if self._typing_indicator is not None:
            self._typing_indicator.advance()

    def append_stream_token(self, delta: str, model: str | None = None) -> None:
        if self._typing_indicator is not None:
            self.stop_loading()
        if self._streaming_bubble is None:
            self._streaming_bubble = self.add_message(
                "assistant",
                delta,
                model=model,
                streaming=True,
                animate=True,
            )
        else:
            self._streaming_bubble.append_content(delta)
        self._scroll_to_bottom()

    def append_stream_thinking(self, delta: str, model: str | None = None) -> None:
        if self._typing_indicator is not None:
            self.stop_loading()
        if self._streaming_bubble is None:
            self._streaming_bubble = self.add_message(
                "assistant",
                "",
                thinking=delta,
                model=model,
                streaming=True,
                animate=True,
            )
        else:
            self._streaming_bubble.append_thinking(delta)
        self._scroll_to_bottom()

    def finalize_stream(self, message: dict) -> None:
        self.stop_loading()
        if self._streaming_bubble is None:
            self.add_message(
                "assistant",
                message.get("content", ""),
                thinking=message.get("thinking"),
                model=message.get("model"),
                streaming=False,
                animate=True,
            )
        else:
            self._streaming_bubble.set_content(message.get("content", ""), render_markdown=True)
            self._streaming_bubble.set_thinking(message.get("thinking"))
            self._streaming_bubble.set_model(message.get("model"))
        self._streaming_bubble = None
        self._refresh_regenerate_buttons()
        self._scroll_to_bottom()

    def show_error(self, message: str) -> None:
        self.error_label.setText(message)
        self.error_banner.setVisible(True)

    def hide_error(self) -> None:
        self.error_banner.setVisible(False)
        self.error_label.setText("")

    def _scroll_to_bottom(self) -> None:
        QTimer.singleShot(
            15,
            lambda: self.scroll.verticalScrollBar().setValue(
                self.scroll.verticalScrollBar().maximum()
            ),
        )
