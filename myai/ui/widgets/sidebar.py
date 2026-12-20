"""NovaMind sidebar with branding, New Chat, Chat History, and workspace navigation."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from myai.ui.theme import COLORS
from myai.ui.widgets.logo_widget import NovaMindLogo


class Sidebar(QWidget):
    new_chat_requested = Signal()
    conversation_selected = Signal(str)
    conversation_deleted = Signal(str)
    page_requested = Signal(str)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("Sidebar")
        self.setFixedWidth(264)
        self._conversations: list[dict] = []
        self._selected_id: str | None = None
        self._nav_buttons: dict[str, QPushButton] = {}
        self._build_ui()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(14, 16, 14, 14)
        root.setSpacing(10)

        # Brand header
        brand_row = QHBoxLayout()
        brand_row.setSpacing(10)
        brand_row.addWidget(NovaMindLogo(38))

        title_col = QVBoxLayout()
        title_col.setSpacing(0)
        title = QLabel("NovaMind")
        title.setObjectName("BrandTitle")
        subtitle = QLabel("Private Intelligence")
        subtitle.setObjectName("BrandSubtitle")
        title_col.addWidget(title)
        title_col.addWidget(subtitle)
        brand_row.addLayout(title_col)
        brand_row.addStretch()
        root.addLayout(brand_row)

        # New Chat CTA
        self.new_chat_btn = QPushButton("+  New Chat")
        self.new_chat_btn.setObjectName("PrimaryButton")
        self.new_chat_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.new_chat_btn.clicked.connect(self.new_chat_requested.emit)
        root.addWidget(self.new_chat_btn)

        # Chat history section
        hist_label = QLabel("CHAT HISTORY")
        hist_label.setObjectName("SectionLabel")
        root.addWidget(hist_label)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        self.list_container = QWidget()
        self.list_layout = QVBoxLayout(self.list_container)
        self.list_layout.setContentsMargins(0, 0, 2, 0)
        self.list_layout.setSpacing(3)
        self.list_layout.addStretch()
        self.scroll.setWidget(self.list_container)
        root.addWidget(self.scroll, 1)

        # Workspace modules
        divider_top = QFrame()
        divider_top.setFixedHeight(1)
        divider_top.setStyleSheet(f"background-color: {COLORS['border_subtle']};")
        root.addWidget(divider_top)

        ws_label = QLabel("WORKSPACE")
        ws_label.setObjectName("SectionLabel")
        root.addWidget(ws_label)

        for key, label in (
            ("tools", "Tools"),
            ("knowledge", "Knowledge Base"),
            ("memory", "Personal Memory"),
        ):
            btn = self._make_nav_button(key, label)
            root.addWidget(btn)

        divider_bot = QFrame()
        divider_bot.setFixedHeight(1)
        divider_bot.setStyleSheet(f"background-color: {COLORS['border_subtle']};")
        root.addWidget(divider_bot)

        for key, label in (
            ("settings", "Settings"),
            ("about", "About"),
        ):
            btn = self._make_nav_button(key, label)
            root.addWidget(btn)

        privacy_lbl = QLabel("Local-Only  •  Offline First")
        privacy_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        privacy_lbl.setStyleSheet(
            f"color: {COLORS['text_muted']}; font-size: 11px; padding-top: 4px;"
        )
        root.addWidget(privacy_lbl)

        self.set_active_page("chat")

    def _make_nav_button(self, key: str, label: str) -> QPushButton:
        btn = QPushButton(label)
        btn.setObjectName("NavButton")
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        btn.clicked.connect(lambda checked=False, k=key: self.page_requested.emit(k))
        self._nav_buttons[key] = btn
        return btn

    def set_active_page(self, page: str) -> None:
        for key, btn in self._nav_buttons.items():
            btn.setProperty("active", "true" if key == page else "false")
            btn.style().unpolish(btn)
            btn.style().polish(btn)

    def set_conversations(
        self,
        conversations: list[dict],
        selected_id: str | None = None,
    ) -> None:
        self._conversations = conversations
        self._selected_id = selected_id
        self._rebuild_list()

    def _rebuild_list(self) -> None:
        while self.list_layout.count() > 1:
            item = self.list_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()

        if not self._conversations:
            empty = QLabel("No conversations yet.\nClick New Chat to begin.")
            empty.setWordWrap(True)
            empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
            empty.setStyleSheet(
                f"color: {COLORS['text_muted']}; font-size: 12px; padding: 18px 8px;"
            )
            self.list_layout.insertWidget(0, empty)
            return

        for idx, conv in enumerate(self._conversations):
            conv_id = conv["id"]
            title = conv.get("title") or "New Chat"
            selected = conv_id == self._selected_id

            row_frame = QFrame()
            row_frame.setObjectName("ConvItem")
            row_frame.setProperty("selected", "true" if selected else "false")

            row_layout = QHBoxLayout(row_frame)
            row_layout.setContentsMargins(0, 0, 6, 0)
            row_layout.setSpacing(2)

            title_btn = QPushButton(title)
            title_btn.setObjectName("ConvTitleBtn")
            title_btn.setCursor(Qt.CursorShape.PointingHandCursor)
            title_btn.setToolTip(title)
            title_btn.clicked.connect(
                lambda checked=False, cid=conv_id: self.conversation_selected.emit(cid)
            )
            row_layout.addWidget(title_btn, 1)

            del_btn = QPushButton("x")
            del_btn.setObjectName("ConvDeleteBtn")
            del_btn.setFixedSize(22, 22)
            del_btn.setCursor(Qt.CursorShape.PointingHandCursor)
            del_btn.setToolTip("Delete conversation")
            del_btn.clicked.connect(
                lambda checked=False, cid=conv_id: self.conversation_deleted.emit(cid)
            )
            row_layout.addWidget(del_btn)

            self.list_layout.insertWidget(idx, row_frame)
