"""Local SQLite persistence repository for NovaMind."""

from __future__ import annotations

import json
import sqlite3
import threading
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator

from myai.config import (
    DB_PATH,
    DEFAULT_MODEL,
    DEFAULT_OLLAMA_URL,
    DEFAULT_SYSTEM_PROMPT,
    DEFAULT_TEMPERATURE,
    DEFAULT_THINK_MODE,
    DEFAULT_USE_MEMORY,
    SETTINGS_JSON_PATH,
    ensure_data_dir,
    validate_localhost_url,
)
from myai.core.models import (
    AppSettings,
    ConversationDetail,
    ConversationSummary,
    KnowledgeDocSummary,
    MemoryItem,
    MessageItem,
)


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def generate_title_from_text(text: str, max_len: int = 44) -> str:
    """Create a compact single-line conversation title from the first prompt."""
    normalized = " ".join(text.strip().split())
    if not normalized:
        return "New Chat"
    if len(normalized) <= max_len:
        return normalized
    return normalized[: max_len - 1].rstrip() + "..."


class Database:
    """Thread-safe SQLite repository storing all NovaMind data locally."""

    def __init__(self, db_path: Path | str = DB_PATH) -> None:
        if Path(db_path) == DB_PATH:
            ensure_data_dir()
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._init_schema()

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        with self._lock:
            conn = sqlite3.connect(str(self.db_path), timeout=15.0)
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA foreign_keys = ON;")
            conn.execute("PRAGMA journal_mode = WAL;")
            try:
                yield conn
                conn.commit()
            except Exception:
                conn.rollback()
                raise
            finally:
                conn.close()

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS conversations (
                    id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS messages (
                    id TEXT PRIMARY KEY,
                    conversation_id TEXT NOT NULL,
                    role TEXT NOT NULL CHECK(role IN ('user', 'assistant', 'system')),
                    content TEXT NOT NULL,
                    thinking TEXT,
                    model TEXT,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (conversation_id) REFERENCES conversations(id) ON DELETE CASCADE
                );

                CREATE INDEX IF NOT EXISTS idx_messages_conversation_time
                    ON messages(conversation_id, created_at);

                CREATE TABLE IF NOT EXISTS settings (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS memories (
                    id TEXT PRIMARY KEY,
                    category TEXT NOT NULL,
                    content TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS knowledge_docs (
                    id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    source_path TEXT,
                    content TEXT NOT NULL,
                    char_count INTEGER NOT NULL,
                    chunk_count INTEGER NOT NULL,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS tool_states (
                    tool_id TEXT PRIMARY KEY,
                    enabled INTEGER NOT NULL DEFAULT 1
                );
                """
            )

    # ------------------------------------------------------------------
    # Conversations & Messages
    # ------------------------------------------------------------------

    def create_conversation(self, title: str = "New Chat") -> ConversationSummary:
        conv_id = str(uuid.uuid4())
        now = _utc_now_iso()
        clean_title = title.strip() or "New Chat"
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO conversations (id, title, created_at, updated_at)
                VALUES (?, ?, ?, ?)
                """,
                (conv_id, clean_title, now, now),
            )
        return ConversationSummary(
            id=conv_id,
            title=clean_title,
            created_at=now,
            updated_at=now,
            message_count=0,
        )

    def list_conversations(self) -> list[ConversationSummary]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT
                    c.id,
                    c.title,
                    c.created_at,
                    c.updated_at,
                    COUNT(m.id) AS message_count
                FROM conversations c
                LEFT JOIN messages m ON m.conversation_id = c.id
                GROUP BY c.id
                ORDER BY c.updated_at DESC
                """
            ).fetchall()
        return [ConversationSummary(**dict(row)) for row in rows]

    def get_conversation_summary(self, conversation_id: str) -> ConversationSummary | None:
        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT
                    c.id,
                    c.title,
                    c.created_at,
                    c.updated_at,
                    COUNT(m.id) AS message_count
                FROM conversations c
                LEFT JOIN messages m ON m.conversation_id = c.id
                WHERE c.id = ?
                GROUP BY c.id
                """,
                (conversation_id,),
            ).fetchone()
        return ConversationSummary(**dict(row)) if row else None

    def get_conversation(self, conversation_id: str) -> ConversationDetail | None:
        with self._connect() as conn:
            conv_row = conn.execute(
                "SELECT id, title, created_at, updated_at FROM conversations WHERE id = ?",
                (conversation_id,),
            ).fetchone()
            if not conv_row:
                return None
            msg_rows = conn.execute(
                """
                SELECT id, conversation_id, role, content, thinking, model, created_at
                FROM messages
                WHERE conversation_id = ?
                ORDER BY created_at ASC, rowid ASC
                """,
                (conversation_id,),
            ).fetchall()
        return ConversationDetail(
            id=conv_row["id"],
            title=conv_row["title"],
            created_at=conv_row["created_at"],
            updated_at=conv_row["updated_at"],
            messages=[MessageItem(**dict(row)) for row in msg_rows],
        )

    def rename_conversation(self, conversation_id: str, title: str) -> ConversationSummary | None:
        clean_title = title.strip()
        if not clean_title:
            raise ValueError("Conversation title cannot be empty.")
        now = _utc_now_iso()
        with self._connect() as conn:
            cur = conn.execute(
                "UPDATE conversations SET title = ?, updated_at = ? WHERE id = ?",
                (clean_title, now, conversation_id),
            )
            if cur.rowcount == 0:
                return None
        return self.get_conversation_summary(conversation_id)

    def delete_conversation(self, conversation_id: str) -> bool:
        with self._connect() as conn:
            cur = conn.execute("DELETE FROM conversations WHERE id = ?", (conversation_id,))
            return cur.rowcount > 0

    def add_message(
        self,
        conversation_id: str,
        role: str,
        content: str,
        *,
        thinking: str | None = None,
        model: str | None = None,
        auto_title: bool = False,
    ) -> MessageItem:
        if role not in {"user", "assistant", "system"}:
            raise ValueError(f"Invalid message role: {role}")
        msg_id = str(uuid.uuid4())
        now = _utc_now_iso()
        with self._connect() as conn:
            conv_row = conn.execute(
                "SELECT id, title FROM conversations WHERE id = ?",
                (conversation_id,),
            ).fetchone()
            if not conv_row:
                raise KeyError(f"Conversation not found: {conversation_id}")

            existing_count = conn.execute(
                "SELECT COUNT(*) FROM messages WHERE conversation_id = ?",
                (conversation_id,),
            ).fetchone()[0]

            conn.execute(
                """
                INSERT INTO messages (id, conversation_id, role, content, thinking, model, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (msg_id, conversation_id, role, content, thinking, model, now),
            )

            if auto_title and role == "user" and existing_count == 0 and conv_row["title"] == "New Chat":
                new_title = generate_title_from_text(content)
                conn.execute(
                    "UPDATE conversations SET title = ?, updated_at = ? WHERE id = ?",
                    (new_title, now, conversation_id),
                )
            else:
                conn.execute(
                    "UPDATE conversations SET updated_at = ? WHERE id = ?",
                    (now, conversation_id),
                )

        return MessageItem(
            id=msg_id,
            conversation_id=conversation_id,
            role=role,
            content=content,
            thinking=thinking,
            model=model,
            created_at=now,
        )

    def delete_last_assistant_message(self, conversation_id: str) -> bool:
        """Remove the trailing assistant message in a conversation (for regeneration)."""
        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT id, role FROM messages
                WHERE conversation_id = ?
                ORDER BY created_at DESC, rowid DESC
                LIMIT 1
                """,
                (conversation_id,),
            ).fetchone()
            if not row or row["role"] != "assistant":
                return False
            conn.execute("DELETE FROM messages WHERE id = ?", (row["id"],))
            return True

    # ------------------------------------------------------------------
    # Settings
    # ------------------------------------------------------------------

    def get_settings(self) -> AppSettings:
        defaults = AppSettings(
            ollama_url=DEFAULT_OLLAMA_URL,
            model=DEFAULT_MODEL,
            system_prompt=DEFAULT_SYSTEM_PROMPT,
            temperature=DEFAULT_TEMPERATURE,
            think_mode=DEFAULT_THINK_MODE,
            use_memory=DEFAULT_USE_MEMORY,
        )
        with self._connect() as conn:
            rows = conn.execute("SELECT key, value FROM settings").fetchall()
        stored = {row["key"]: row["value"] for row in rows}
        if not stored:
            return defaults

        data = defaults.model_dump()
        for key, raw in stored.items():
            if key not in data:
                continue
            try:
                data[key] = json.loads(raw)
            except json.JSONDecodeError:
                data[key] = raw
        try:
            data["ollama_url"] = validate_localhost_url(str(data["ollama_url"]))
        except ValueError:
            data["ollama_url"] = DEFAULT_OLLAMA_URL
        return AppSettings(**data)

    def save_settings(self, settings: AppSettings) -> AppSettings:
        validated = AppSettings(**settings.model_dump())
        with self._connect() as conn:
            for key, value in validated.model_dump().items():
                conn.execute(
                    """
                    INSERT INTO settings (key, value) VALUES (?, ?)
                    ON CONFLICT(key) DO UPDATE SET value = excluded.value
                    """,
                    (key, json.dumps(value, ensure_ascii=False)),
                )
        # Mirror settings to persistent settings.json when using the default user DB.
        if self.db_path == DB_PATH:
            try:
                SETTINGS_JSON_PATH.write_text(
                    json.dumps(validated.model_dump(), indent=2, ensure_ascii=False),
                    encoding="utf-8",
                )
            except OSError:
                pass
        return validated

    # ------------------------------------------------------------------
    # Personal Memory (curated, strictly separate from model weights)
    # ------------------------------------------------------------------

    def list_memories(self) -> list[MemoryItem]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT id, category, content, created_at FROM memories ORDER BY created_at DESC"
            ).fetchall()
        return [MemoryItem(**dict(row)) for row in rows]

    def add_memory(self, category: str, content: str) -> MemoryItem:
        mem_id = str(uuid.uuid4())
        now = _utc_now_iso()
        clean_cat = category.strip().lower() or "preference"
        clean_content = content.strip()
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO memories (id, category, content, created_at) VALUES (?, ?, ?, ?)",
                (mem_id, clean_cat, clean_content, now),
            )
        return MemoryItem(id=mem_id, category=clean_cat, content=clean_content, created_at=now)

    def delete_memory(self, memory_id: str) -> bool:
        with self._connect() as conn:
            cur = conn.execute("DELETE FROM memories WHERE id = ?", (memory_id,))
            return cur.rowcount > 0

    # ------------------------------------------------------------------
    # Local Knowledge Base (RAG foundation)
    # ------------------------------------------------------------------

    def add_knowledge_doc(
        self,
        title: str,
        content: str,
        source_path: str | None = None,
        chunk_count: int = 1,
    ) -> KnowledgeDocSummary:
        doc_id = str(uuid.uuid4())
        now = _utc_now_iso()
        clean_title = title.strip()
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO knowledge_docs (id, title, source_path, content, char_count, chunk_count, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (doc_id, clean_title, source_path, content, len(content), chunk_count, now),
            )
        return KnowledgeDocSummary(
            id=doc_id,
            title=clean_title,
            source_path=source_path,
            char_count=len(content),
            chunk_count=chunk_count,
            created_at=now,
        )

    def list_knowledge_docs(self) -> list[KnowledgeDocSummary]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT id, title, source_path, char_count, chunk_count, created_at
                FROM knowledge_docs
                ORDER BY created_at DESC
                """
            ).fetchall()
        return [KnowledgeDocSummary(**dict(row)) for row in rows]

    def list_knowledge_contents(self) -> list[tuple[str, str, str]]:
        """Return (id, title, content) tuples for local retrieval."""
        with self._connect() as conn:
            rows = conn.execute("SELECT id, title, content FROM knowledge_docs").fetchall()
        return [(row["id"], row["title"], row["content"]) for row in rows]

    def delete_knowledge_doc(self, doc_id: str) -> bool:
        with self._connect() as conn:
            cur = conn.execute("DELETE FROM knowledge_docs WHERE id = ?", (doc_id,))
            return cur.rowcount > 0

    # ------------------------------------------------------------------
    # Tool Registry States
    # ------------------------------------------------------------------

    def get_tool_states(self) -> dict[str, bool]:
        with self._connect() as conn:
            rows = conn.execute("SELECT tool_id, enabled FROM tool_states").fetchall()
        return {row["tool_id"]: bool(row["enabled"]) for row in rows}

    def set_tool_state(self, tool_id: str, enabled: bool) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO tool_states (tool_id, enabled) VALUES (?, ?)
                ON CONFLICT(tool_id) DO UPDATE SET enabled = excluded.enabled
                """,
                (tool_id, 1 if enabled else 0),
            )
