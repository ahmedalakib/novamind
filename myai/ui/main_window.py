"""Main NovaMind PySide6 desktop window."""

from __future__ import annotations

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (
    QComboBox,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from myai.config import (
    APP_ICON_PATH,
    APP_NAME,
    APP_TAGLINE,
    DEFAULT_MODEL,
    KNOWN_COMPATIBLE_MODELS,
)
from myai.ui.theme import APP_STYLESHEET
from myai.ui.widgets.chat_view import ChatView
from myai.ui.widgets.input_bar import InputBar
from myai.ui.widgets.settings_page import SettingsPage
from myai.ui.widgets.sidebar import Sidebar
from myai.ui.widgets.status_badge import StatusBadge
from myai.ui.widgets.workspace_pages import (
    AboutPage,
    KnowledgeBasePage,
    PersonalMemoryPage,
    ToolsPage,
)
from myai.ui.workers import ApiCallWorker, StatusWorker, StreamChatWorker

_PAGE_INDEX = {
    "chat": 0,
    "tools": 1,
    "knowledge": 2,
    "memory": 3,
    "settings": 4,
    "about": 5,
}


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle(f"{APP_NAME} — {APP_TAGLINE}")
        if APP_ICON_PATH.exists():
            self.setWindowIcon(QIcon(str(APP_ICON_PATH)))
        self.resize(1240, 800)
        self.setMinimumSize(920, 620)
        self.setStyleSheet(APP_STYLESHEET)

        self._current_conversation_id: str | None = None
        self._conversations: list[dict] = []
        self._settings: dict = {"model": DEFAULT_MODEL}
        self._pending_send: tuple[str, tuple[str, str] | None] | None = None
        self._workers: list = []
        self._stream_worker: StreamChatWorker | None = None
        self._suppress_model_signal = False

        self._build_ui()

        self._status_timer = QTimer(self)
        self._status_timer.setInterval(20_000)
        self._status_timer.timeout.connect(self.refresh_status)
        self._status_timer.start()

        self.refresh_status()
        self.load_settings()
        self.load_conversations()
        self.load_tools()
        self.load_memories()
        self.load_knowledge()

    def _build_ui(self) -> None:
        root = QWidget()
        root.setObjectName("RootWindow")
        self.setCentralWidget(root)

        main_layout = QHBoxLayout(root)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # Sidebar
        self.sidebar = Sidebar()
        self.sidebar.new_chat_requested.connect(self.start_new_chat)
        self.sidebar.conversation_selected.connect(self.open_conversation)
        self.sidebar.conversation_deleted.connect(self.confirm_delete_conversation)
        self.sidebar.page_requested.connect(self.show_page)
        main_layout.addWidget(self.sidebar)

        # Right content shell
        right = QWidget()
        right_layout = QVBoxLayout(right)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(0)

        # Top navigation bar
        header = QWidget()
        header.setObjectName("HeaderBar")
        header.setFixedHeight(60)
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(24, 0, 24, 0)
        header_layout.setSpacing(10)

        self.header_title = QLabel("New Chat")
        self.header_title.setObjectName("HeaderTitle")
        header_layout.addWidget(self.header_title)
        header_layout.addStretch()

        self.top_model_combo = QComboBox()
        self.top_model_combo.setObjectName("TopModelCombo")
        self.top_model_combo.setToolTip("Active local model")
        for m in KNOWN_COMPATIBLE_MODELS:
            self.top_model_combo.addItem(m)
        self.top_model_combo.currentTextChanged.connect(self._on_top_model_changed)
        header_layout.addWidget(self.top_model_combo)

        self.status_badge = StatusBadge()
        self.status_badge.clicked.connect(self.refresh_status)
        header_layout.addWidget(self.status_badge)

        settings_icon_btn = QPushButton("Settings")
        settings_icon_btn.setObjectName("IconButton")
        settings_icon_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        settings_icon_btn.clicked.connect(lambda: self.show_page("settings"))
        header_layout.addWidget(settings_icon_btn)
        right_layout.addWidget(header)

        # Stacked views
        self.stack = QStackedWidget()

        chat_page = QWidget()
        chat_layout = QVBoxLayout(chat_page)
        chat_layout.setContentsMargins(0, 0, 0, 0)
        chat_layout.setSpacing(0)

        self.chat_view = ChatView()
        self.chat_view.suggestion_clicked.connect(
            lambda prompt: self.handle_send_message(prompt, None)
        )
        self.chat_view.regenerate_requested.connect(self.regenerate_last_response)
        chat_layout.addWidget(self.chat_view, 1)

        self.input_bar = InputBar()
        self.input_bar.send_requested.connect(self.handle_send_message)
        self.input_bar.stop_requested.connect(self.stop_streaming)
        self.input_bar.attachment_error.connect(self.chat_view.show_error)
        chat_layout.addWidget(self.input_bar)

        self.tools_page = ToolsPage()
        self.tools_page.tool_toggled.connect(self.toggle_tool)

        self.knowledge_page = KnowledgeBasePage()
        self.knowledge_page.add_doc_requested.connect(self.add_knowledge_doc)
        self.knowledge_page.delete_doc_requested.connect(self.delete_knowledge_doc)
        self.knowledge_page.search_requested.connect(self.search_knowledge)
        self.knowledge_page.error_occurred.connect(self.chat_view.show_error)

        self.memory_page = PersonalMemoryPage()
        self.memory_page.add_requested.connect(self.add_memory)
        self.memory_page.delete_requested.connect(self.delete_memory)

        self.settings_page = SettingsPage()
        self.settings_page.save_requested.connect(self.save_settings)
        self.settings_page.test_connection_requested.connect(self.refresh_status)

        self.about_page = AboutPage()

        self.stack.addWidget(chat_page)            # 0
        self.stack.addWidget(self.tools_page)      # 1
        self.stack.addWidget(self.knowledge_page)  # 2
        self.stack.addWidget(self.memory_page)     # 3
        self.stack.addWidget(self.settings_page)   # 4
        self.stack.addWidget(self.about_page)      # 5
        right_layout.addWidget(self.stack, 1)

        main_layout.addWidget(right, 1)

    def _track_worker(self, worker) -> None:
        self._workers.append(worker)
        worker.finished.connect(
            lambda w=worker: self._workers.remove(w) if w in self._workers else None
        )
        worker.start()

    def show_page(self, page: str) -> None:
        idx = _PAGE_INDEX.get(page, 0)
        self.stack.setCurrentIndex(idx)
        self.sidebar.set_active_page(page)
        if page == "chat":
            self.input_bar.focus_input()
        elif page == "settings":
            self.settings_page.show_feedback("")
        elif page == "tools":
            self.load_tools()
        elif page == "memory":
            self.load_memories()
        elif page == "knowledge":
            self.load_knowledge()

    # ------------------------------------------------------------------
    # Status & Model selector
    # ------------------------------------------------------------------

    def refresh_status(self) -> None:
        worker = StatusWorker()
        worker.status_ready.connect(self._on_status_ready)
        worker.failed.connect(self._on_status_failed)
        self._track_worker(worker)

    def _on_status_ready(self, status: dict) -> None:
        connected = status.get("connected", False)
        target = status.get("target_model", DEFAULT_MODEL)
        installed = status.get("target_model_installed", False)
        error = status.get("error") or ""
        models = [m.get("name", "") for m in status.get("models", []) if m.get("name")]

        self.settings_page.update_available_models(models)
        self._update_top_model_combo(models, target)

        if not connected:
            self.status_badge.set_state("error", "Ollama Offline", error)
            self.chat_view.set_dashboard_status("error", "Ollama offline — start Ollama locally")
        elif not installed:
            self.status_badge.set_state("warn", f"{target} Missing", error)
            self.chat_view.set_dashboard_status("warn", f"{target} not installed locally")
        else:
            self.status_badge.set_state(
                "ok",
                f"{target} • Ready",
                f"Connected to {status.get('ollama_url')} — {target} is installed locally.",
            )
            self.chat_view.set_dashboard_status("ok", f"{target} ready on localhost")

    def _on_status_failed(self, error: str) -> None:
        self.status_badge.set_state("error", "Backend Offline", error)
        self.chat_view.set_dashboard_status("error", "Local backend offline")

    def _update_top_model_combo(self, installed_models: list[str], current: str) -> None:
        self._suppress_model_signal = True
        self.top_model_combo.clear()
        seen: set[str] = set()
        for name in [*installed_models, current, *KNOWN_COMPATIBLE_MODELS]:
            if name and name not in seen:
                self.top_model_combo.addItem(name)
                seen.add(name)
        idx = self.top_model_combo.findText(current)
        if idx >= 0:
            self.top_model_combo.setCurrentIndex(idx)
        self._suppress_model_signal = False

    def _on_top_model_changed(self, model_name: str) -> None:
        if self._suppress_model_signal or not model_name.strip():
            return
        if model_name.strip() == self._settings.get("model"):
            return
        updated = dict(self._settings)
        updated["model"] = model_name.strip()
        self.save_settings(updated)

    # ------------------------------------------------------------------
    # Settings
    # ------------------------------------------------------------------

    def load_settings(self) -> None:
        worker = ApiCallWorker("GET", "/api/settings")
        worker.succeeded.connect(self._on_settings_loaded)
        self._track_worker(worker)

    def _on_settings_loaded(self, settings: dict) -> None:
        self._settings = settings
        self.settings_page.load_settings(settings)
        self._update_top_model_combo([], settings.get("model", DEFAULT_MODEL))

    def save_settings(self, payload: dict) -> None:
        worker = ApiCallWorker("PUT", "/api/settings", json_body=payload)
        worker.succeeded.connect(self._on_settings_saved)
        worker.failed.connect(
            lambda err: self.settings_page.show_feedback(err, is_error=True)
        )
        self._track_worker(worker)

    def _on_settings_saved(self, settings: dict) -> None:
        self._settings = settings
        self.settings_page.load_settings(settings)
        self.settings_page.show_feedback("Settings saved locally.")
        self.refresh_status()

    # ------------------------------------------------------------------
    # Conversations & Chat
    # ------------------------------------------------------------------

    def load_conversations(self) -> None:
        worker = ApiCallWorker("GET", "/api/conversations")
        worker.succeeded.connect(self._on_conversations_loaded)
        worker.failed.connect(self.chat_view.show_error)
        self._track_worker(worker)

    def _on_conversations_loaded(self, conversations: list[dict]) -> None:
        self._conversations = conversations
        self.sidebar.set_conversations(conversations, self._current_conversation_id)

    def start_new_chat(self) -> None:
        if self._stream_worker is not None:
            self.stop_streaming()
        self._current_conversation_id = None
        self.header_title.setText("New Chat")
        self.chat_view.hide_error()
        self.chat_view.clear_messages()
        self.sidebar.set_conversations(self._conversations, None)
        self.show_page("chat")

    def open_conversation(self, conversation_id: str) -> None:
        if self._stream_worker is not None:
            self.stop_streaming()
        self._current_conversation_id = conversation_id
        self.chat_view.hide_error()
        self.sidebar.set_conversations(self._conversations, conversation_id)
        self.show_page("chat")

        worker = ApiCallWorker("GET", f"/api/conversations/{conversation_id}")
        worker.succeeded.connect(self._on_conversation_loaded)
        worker.failed.connect(self.chat_view.show_error)
        self._track_worker(worker)

    def _on_conversation_loaded(self, detail: dict) -> None:
        if detail.get("id") != self._current_conversation_id:
            return
        self.header_title.setText(detail.get("title") or "Chat")
        self.chat_view.load_messages(detail.get("messages") or [])

    def confirm_delete_conversation(self, conversation_id: str) -> None:
        reply = QMessageBox.question(
            self,
            "Delete Conversation",
            "Delete this conversation from your local history?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return
        worker = ApiCallWorker("DELETE", f"/api/conversations/{conversation_id}")
        worker.succeeded.connect(
            lambda _res, cid=conversation_id: self._on_conversation_deleted(cid)
        )
        worker.failed.connect(self.chat_view.show_error)
        self._track_worker(worker)

    def _on_conversation_deleted(self, conversation_id: str) -> None:
        self._conversations = [c for c in self._conversations if c["id"] != conversation_id]
        if self._current_conversation_id == conversation_id:
            self.start_new_chat()
        else:
            self.sidebar.set_conversations(
                self._conversations, self._current_conversation_id
            )

    def handle_send_message(self, text: str, attachment: tuple[str, str] | None = None) -> None:
        cleaned = text.strip()
        if not cleaned or self._stream_worker is not None:
            return
        self.show_page("chat")
        self.chat_view.hide_error()

        if self._current_conversation_id is None:
            self._pending_send = (cleaned, attachment)
            self.input_bar.set_busy(True)
            worker = ApiCallWorker(
                "POST", "/api/conversations", json_body={"title": "New Chat"}
            )
            worker.succeeded.connect(self._on_new_conversation_created)
            worker.failed.connect(self._on_stream_error)
            self._track_worker(worker)
            return

        self._send_to_conversation(self._current_conversation_id, cleaned, attachment)

    def _on_new_conversation_created(self, conv: dict) -> None:
        self._current_conversation_id = conv["id"]
        self._conversations.insert(0, conv)
        self.sidebar.set_conversations(self._conversations, conv["id"])
        pending = self._pending_send
        self._pending_send = None
        if pending:
            self._send_to_conversation(conv["id"], pending[0], pending[1])
        else:
            self.input_bar.set_busy(False)

    def _send_to_conversation(
        self,
        conversation_id: str,
        text: str,
        attachment: tuple[str, str] | None,
    ) -> None:
        display_text = text if not attachment else f"{text}\n\n[Attached: {attachment[0]}]"
        self.chat_view.add_message("user", display_text, animate=True)
        body: dict = {"content": text}
        if attachment:
            body["attachment_name"] = attachment[0]
            body["attachment_content"] = attachment[1]
        self._start_stream(f"/api/conversations/{conversation_id}/messages/stream", body)

    def regenerate_last_response(self) -> None:
        if self._current_conversation_id is None or self._stream_worker is not None:
            return
        self.chat_view.remove_last_assistant_bubble()
        self._start_stream(
            f"/api/conversations/{self._current_conversation_id}/regenerate/stream",
            None,
        )

    def _start_stream(self, path: str, body: dict | None) -> None:
        model = self._settings.get("model", DEFAULT_MODEL)
        self.chat_view.start_loading()
        self.input_bar.set_busy(True)

        worker = StreamChatWorker(path, body)
        worker.user_saved.connect(self._on_user_saved)
        worker.token_received.connect(
            lambda delta, m=model: self.chat_view.append_stream_token(delta, model=m)
        )
        worker.thinking_received.connect(
            lambda delta, m=model: self.chat_view.append_stream_thinking(delta, model=m)
        )
        worker.completed.connect(self._on_stream_completed)
        worker.failed.connect(self._on_stream_error)
        worker.finished.connect(self._on_stream_finished)
        self._stream_worker = worker
        worker.start()

    def _on_user_saved(self, payload: dict) -> None:
        conv = payload.get("conversation")
        if conv:
            self._upsert_conversation(conv)
            if conv["id"] == self._current_conversation_id:
                self.header_title.setText(conv.get("title") or "Chat")

    def _on_stream_completed(self, payload: dict) -> None:
        msg = payload.get("message") or {}
        conv = payload.get("conversation")
        self.chat_view.finalize_stream(msg)
        if conv:
            self._upsert_conversation(conv)
            if conv["id"] == self._current_conversation_id:
                self.header_title.setText(conv.get("title") or "Chat")

    def _on_stream_error(self, error: str) -> None:
        self.chat_view.stop_loading()
        self.chat_view.show_error(error)
        self.input_bar.set_busy(False)

    def _on_stream_finished(self) -> None:
        self._stream_worker = None
        self.chat_view.stop_loading()
        self.input_bar.set_busy(False)

    def stop_streaming(self) -> None:
        if self._stream_worker is not None:
            self._stream_worker.cancel()
            self._stream_worker = None
        self.chat_view.stop_loading()
        self.input_bar.set_busy(False)

    def _upsert_conversation(self, conv: dict) -> None:
        others = [c for c in self._conversations if c["id"] != conv["id"]]
        self._conversations = [conv, *others]
        self.sidebar.set_conversations(self._conversations, self._current_conversation_id)

    # ------------------------------------------------------------------
    # Workspace Modules (Tools, Personal Memory, Knowledge Base)
    # ------------------------------------------------------------------

    def load_tools(self) -> None:
        worker = ApiCallWorker("GET", "/api/tools")
        worker.succeeded.connect(self.tools_page.set_tools)
        self._track_worker(worker)

    def toggle_tool(self, tool_id: str, enabled: bool) -> None:
        worker = ApiCallWorker(
            "PATCH", f"/api/tools/{tool_id}", json_body={"enabled": enabled}
        )
        self._track_worker(worker)

    def load_memories(self) -> None:
        worker = ApiCallWorker("GET", "/api/memories")
        worker.succeeded.connect(self.memory_page.set_memories)
        self._track_worker(worker)

    def add_memory(self, category: str, content: str) -> None:
        worker = ApiCallWorker(
            "POST", "/api/memories", json_body={"category": category, "content": content}
        )
        worker.succeeded.connect(lambda _res: self.load_memories())
        self._track_worker(worker)

    def delete_memory(self, memory_id: str) -> None:
        worker = ApiCallWorker("DELETE", f"/api/memories/{memory_id}")
        worker.succeeded.connect(lambda _res: self.load_memories())
        self._track_worker(worker)

    def load_knowledge(self) -> None:
        worker = ApiCallWorker("GET", "/api/knowledge")
        worker.succeeded.connect(self.knowledge_page.set_documents)
        self._track_worker(worker)

    def add_knowledge_doc(self, title: str, content: str, source_path: str) -> None:
        worker = ApiCallWorker(
            "POST",
            "/api/knowledge",
            json_body={"title": title, "content": content, "source_path": source_path},
        )
        worker.succeeded.connect(lambda _res: self.load_knowledge())
        self._track_worker(worker)

    def delete_knowledge_doc(self, doc_id: str) -> None:
        worker = ApiCallWorker("DELETE", f"/api/knowledge/{doc_id}")
        worker.succeeded.connect(lambda _res: self.load_knowledge())
        self._track_worker(worker)

    def search_knowledge(self, query: str) -> None:
        if not query:
            return
        worker = ApiCallWorker("GET", f"/api/knowledge/search?q={query}")
        worker.succeeded.connect(self.knowledge_page.show_search_results)
        self._track_worker(worker)

    def closeEvent(self, event) -> None:
        self._status_timer.stop()
        if self._stream_worker is not None:
            self._stream_worker.cancel()
            self._stream_worker.wait(1500)
        for worker in list(self._workers):
            if worker.isRunning():
                worker.wait(1500)
        super().closeEvent(event)
