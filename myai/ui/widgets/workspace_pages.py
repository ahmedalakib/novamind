"""Workspace pages for NovaMind: Tools, Knowledge Base, Personal Memory, and About."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from myai.config import APP_NAME, APP_TAGLINE, APP_VERSION
from myai.services.file_service import SUPPORTED_EXTENSIONS, read_local_attachment
from myai.ui.theme import COLORS
from myai.ui.widgets.logo_widget import NovaMindLogo


def _make_page_shell(title_text: str, subtitle_text: str) -> tuple[QScrollArea, QVBoxLayout]:
    scroll = QScrollArea()
    scroll.setWidgetResizable(True)
    scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
    body = QWidget()
    layout = QVBoxLayout(body)
    layout.setContentsMargins(36, 26, 36, 32)
    layout.setSpacing(16)

    title = QLabel(title_text)
    title.setObjectName("PageTitle")
    layout.addWidget(title)

    subtitle = QLabel(subtitle_text)
    subtitle.setObjectName("HintLabel")
    subtitle.setWordWrap(True)
    layout.addWidget(subtitle)

    scroll.setWidget(body)
    return scroll, layout


class ToolsPage(QWidget):
    tool_toggled = Signal(str, bool)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        scroll, self._layout = _make_page_shell(
            "Tools",
            "Controlled local tool framework. Enable or disable capabilities available to NovaMind.",
        )
        self._items_layout = QVBoxLayout()
        self._items_layout.setSpacing(10)
        self._layout.addLayout(self._items_layout)
        self._layout.addStretch(1)
        outer.addWidget(scroll)

    def set_tools(self, tools: list[dict]) -> None:
        while self._items_layout.count():
            item = self._items_layout.takeAt(0)
            w = item.widget()
            if w is not None:
                w.deleteLater()

        for tool in tools:
            card = QFrame()
            card.setObjectName("PageCard")
            row = QHBoxLayout(card)
            row.setContentsMargins(18, 14, 18, 14)
            row.setSpacing(12)

            info_col = QVBoxLayout()
            info_col.setSpacing(3)
            name = QLabel(f"{tool['name']}  •  {tool['category']}")
            name.setObjectName("CardTitle")
            desc = QLabel(tool["description"])
            desc.setObjectName("HintLabel")
            desc.setWordWrap(True)
            info_col.addWidget(name)
            info_col.addWidget(desc)
            row.addLayout(info_col, 1)

            toggle = QCheckBox("Enabled")
            toggle.setChecked(bool(tool.get("enabled", False)))
            tool_id = tool["id"]
            toggle.toggled.connect(
                lambda checked, tid=tool_id: self.tool_toggled.emit(tid, checked)
            )
            row.addWidget(toggle)
            self._items_layout.addWidget(card)


class PersonalMemoryPage(QWidget):
    add_requested = Signal(str, str)
    delete_requested = Signal(str)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        scroll, layout = _make_page_shell(
            "Personal Memory",
            "User-curated facts and preferences stored locally in SQLite. "
            "Memory is injected into chat context when enabled and is strictly separate from model weights.",
        )

        # Add memory card
        add_card = QFrame()
        add_card.setObjectName("PageCard")
        add_layout = QHBoxLayout(add_card)
        add_layout.setContentsMargins(16, 14, 16, 14)
        add_layout.setSpacing(10)

        self.cat_combo = QComboBox()
        self.cat_combo.addItems(["preference", "project", "workflow", "context"])
        self.cat_combo.setFixedWidth(130)
        add_layout.addWidget(self.cat_combo)

        self.content_input = QLineEdit()
        self.content_input.setPlaceholderText("e.g., Prefer concise Python examples with type hints")
        self.content_input.returnPressed.connect(self._emit_add)
        add_layout.addWidget(self.content_input, 1)

        add_btn = QPushButton("Add Memory")
        add_btn.setObjectName("PrimaryButton")
        add_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        add_btn.clicked.connect(self._emit_add)
        add_layout.addWidget(add_btn)
        layout.addWidget(add_card)

        self._items_layout = QVBoxLayout()
        self._items_layout.setSpacing(8)
        layout.addLayout(self._items_layout)
        layout.addStretch(1)
        outer.addWidget(scroll)

    def _emit_add(self) -> None:
        text = self.content_input.text().strip()
        if not text:
            return
        cat = self.cat_combo.currentText()
        self.content_input.clear()
        self.add_requested.emit(cat, text)

    def set_memories(self, memories: list[dict]) -> None:
        while self._items_layout.count():
            item = self._items_layout.takeAt(0)
            w = item.widget()
            if w is not None:
                w.deleteLater()

        if not memories:
            empty = QLabel("No memory items stored yet. Add your first note above.")
            empty.setObjectName("HintLabel")
            self._items_layout.addWidget(empty)
            return

        for mem in memories:
            card = QFrame()
            card.setObjectName("PageCard")
            row = QHBoxLayout(card)
            row.setContentsMargins(16, 12, 14, 12)
            row.setSpacing(10)

            badge = QLabel(mem["category"].upper())
            badge.setStyleSheet(
                f"background-color: {COLORS['crimson_soft']}; color: #FF7A8C; "
                f"border: 1px solid {COLORS['border_crimson']}; border-radius: 6px; "
                "font-size: 10px; font-weight: 700; padding: 3px 8px;"
            )
            row.addWidget(badge)

            text = QLabel(mem["content"])
            text.setWordWrap(True)
            text.setStyleSheet(f"color: {COLORS['text_primary']}; font-size: 13px;")
            row.addWidget(text, 1)

            del_btn = QPushButton("Remove")
            del_btn.setObjectName("DangerGhostButton")
            del_btn.setCursor(Qt.CursorShape.PointingHandCursor)
            mid = mem["id"]
            del_btn.clicked.connect(
                lambda checked=False, i=mid: self.delete_requested.emit(i)
            )
            row.addWidget(del_btn)
            self._items_layout.addWidget(card)


class KnowledgeBasePage(QWidget):
    add_doc_requested = Signal(str, str, str)  # title, content, source_path
    delete_doc_requested = Signal(str)
    search_requested = Signal(str)
    error_occurred = Signal(str)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        scroll, layout = _make_page_shell(
            "Knowledge Base",
            "Offline document registry and retrieval foundation (RAG). "
            "All indexed files stay locally in SQLite and are never uploaded.",
        )

        # Toolbar card
        bar = QFrame()
        bar.setObjectName("PageCard")
        bar_layout = QHBoxLayout(bar)
        bar_layout.setContentsMargins(16, 14, 16, 14)
        bar_layout.setSpacing(10)

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Search indexed local documents...")
        self.search_input.returnPressed.connect(
            lambda: self.search_requested.emit(self.search_input.text().strip())
        )
        bar_layout.addWidget(self.search_input, 1)

        search_btn = QPushButton("Search")
        search_btn.setObjectName("SecondaryButton")
        search_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        search_btn.clicked.connect(
            lambda: self.search_requested.emit(self.search_input.text().strip())
        )
        bar_layout.addWidget(search_btn)

        import_btn = QPushButton("Add Local File")
        import_btn.setObjectName("PrimaryButton")
        import_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        import_btn.clicked.connect(self._import_file)
        bar_layout.addWidget(import_btn)
        layout.addWidget(bar)

        self.search_results_label = QLabel("")
        self.search_results_label.setObjectName("HintLabel")
        self.search_results_label.setWordWrap(True)
        self.search_results_label.setVisible(False)
        layout.addWidget(self.search_results_label)

        self._items_layout = QVBoxLayout()
        self._items_layout.setSpacing(8)
        layout.addLayout(self._items_layout)
        layout.addStretch(1)
        outer.addWidget(scroll)

    def _import_file(self) -> None:
        exts = " ".join(f"*{e}" for e in sorted(SUPPORTED_EXTENSIONS))
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Index Local Document",
            "",
            f"Text & Code Files ({exts});;All Files (*.*)",
        )
        if not path:
            return
        try:
            name, content = read_local_attachment(path)
        except Exception as exc:
            self.error_occurred.emit(str(exc))
            return
        self.add_doc_requested.emit(name, content, path)

    def show_search_results(self, results: list[dict]) -> None:
        if not results:
            self.search_results_label.setText("No matching snippets found in local knowledge base.")
        else:
            lines = [f"Found {len(results)} matching document(s):"]
            for r in results:
                lines.append(f"• {r['title']} (score {r['score']}): {r['snippet']}")
            self.search_results_label.setText("\n".join(lines))
        self.search_results_label.setVisible(True)

    def set_documents(self, docs: list[dict]) -> None:
        while self._items_layout.count():
            item = self._items_layout.takeAt(0)
            w = item.widget()
            if w is not None:
                w.deleteLater()

        if not docs:
            empty = QLabel("No documents indexed yet. Click 'Add Local File' to register a local file.")
            empty.setObjectName("HintLabel")
            self._items_layout.addWidget(empty)
            return

        for doc in docs:
            card = QFrame()
            card.setObjectName("PageCard")
            row = QHBoxLayout(card)
            row.setContentsMargins(16, 12, 14, 12)
            row.setSpacing(10)

            col = QVBoxLayout()
            col.setSpacing(2)
            title = QLabel(doc["title"])
            title.setObjectName("CardTitle")
            meta = QLabel(
                f"{doc.get('char_count', 0):,} chars  •  {doc.get('chunk_count', 1)} chunk(s)"
            )
            meta.setObjectName("HintLabel")
            col.addWidget(title)
            col.addWidget(meta)
            row.addLayout(col, 1)

            del_btn = QPushButton("Remove")
            del_btn.setObjectName("DangerGhostButton")
            del_btn.setCursor(Qt.CursorShape.PointingHandCursor)
            did = doc["id"]
            del_btn.clicked.connect(
                lambda checked=False, i=did: self.delete_doc_requested.emit(i)
            )
            row.addWidget(del_btn)
            self._items_layout.addWidget(card)


class AboutPage(QWidget):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        scroll, layout = _make_page_shell("About", f"{APP_NAME} v{APP_VERSION}")

        hero = QFrame()
        hero.setObjectName("PageCard")
        hero_layout = QHBoxLayout(hero)
        hero_layout.setContentsMargins(24, 22, 24, 22)
        hero_layout.setSpacing(20)
        hero_layout.addWidget(NovaMindLogo(88))

        text_col = QVBoxLayout()
        text_col.setSpacing(4)
        name = QLabel(APP_NAME)
        name.setStyleSheet(f"font-size: 26px; font-weight: 700; color: {COLORS['text_primary']};")
        tagline = QLabel(APP_TAGLINE)
        tagline.setStyleSheet(f"font-size: 14px; color: {COLORS['crimson_bright']}; font-weight: 600;")
        desc = QLabel(
            "An offline-first personal AI desktop assistant engineered for privacy, speed, "
            "and clarity on Windows 11."
        )
        desc.setObjectName("HintLabel")
        desc.setWordWrap(True)
        text_col.addWidget(name)
        text_col.addWidget(tagline)
        text_col.addWidget(desc)
        hero_layout.addLayout(text_col, 1)
        layout.addWidget(hero)

        arch = QFrame()
        arch.setObjectName("PageCard")
        arch_layout = QVBoxLayout(arch)
        arch_layout.setContentsMargins(22, 18, 22, 18)
        arch_layout.setSpacing(8)
        h = QLabel("Architecture & Intelligence Separation")
        h.setObjectName("CardTitle")
        arch_layout.addWidget(h)
        body = QLabel(
            "•  Local LLM Inference: Powered by Ollama (currently qwen3:4b; ready for qwen3:8b and others).\n"
            "•  Persistent Personal Memory: Stored explicitly in local SQLite — never modifies model weights.\n"
            "•  Knowledge Base (RAG): Local document indexing and offline snippet retrieval.\n"
            "•  Tools Framework: Controlled local capability registry for file reading, coding, and reasoning.\n"
            "•  Strict Privacy: Localhost-only API (127.0.0.1), zero cloud inference, zero telemetry."
        )
        body.setStyleSheet(f"color: {COLORS['text_secondary']}; font-size: 13px; line-height: 1.55;")
        body.setWordWrap(True)
        arch_layout.addWidget(body)
        layout.addWidget(arch)

        hw = QFrame()
        hw.setObjectName("PageCard")
        hw_layout = QVBoxLayout(hw)
        hw_layout.setContentsMargins(22, 18, 22, 18)
        hw_layout.setSpacing(6)
        hw_h = QLabel("Target Platform")
        hw_h.setObjectName("CardTitle")
        hw_layout.addWidget(hw_h)
        hw_body = QLabel(
            "Optimized for Windows 11 desktops with 16 GB RAM using lightweight PySide6, "
            "FastAPI, HTTPX, and SQLite components."
        )
        hw_body.setObjectName("HintLabel")
        hw_body.setWordWrap(True)
        hw_layout.addWidget(hw_body)
        layout.addWidget(hw)

        layout.addStretch(1)
        outer.addWidget(scroll)
