"""Unit tests for the local SQLite database repository."""

from pathlib import Path

from myai.core.database import Database, generate_title_from_text
from myai.core.models import AppSettings


def test_conversation_crud_and_cascade_delete(tmp_path: Path) -> None:
    db = Database(tmp_path / "test.db")

    conv = db.create_conversation()
    assert conv.title == "New Chat"
    assert conv.message_count == 0

    user_msg = db.add_message(
        conv.id,
        "user",
        "Design a modular desktop assistant architecture",
        auto_title=True,
    )
    assert user_msg.role == "user"

    db.add_message(
        conv.id,
        "assistant",
        "Here is a clean modular architecture overview.",
        model="qwen3:4b",
    )

    listed = db.list_conversations()
    assert len(listed) == 1
    assert listed[0].message_count == 2
    assert "Design a modular" in listed[0].title

    detail = db.get_conversation(conv.id)
    assert detail is not None
    assert len(detail.messages) == 2
    assert detail.messages[1].model == "qwen3:4b"

    assert db.delete_last_assistant_message(conv.id) is True
    after_del = db.get_conversation(conv.id)
    assert after_del is not None
    assert len(after_del.messages) == 1

    renamed = db.rename_conversation(conv.id, "Architecture Notes")
    assert renamed is not None
    assert renamed.title == "Architecture Notes"

    assert db.delete_conversation(conv.id) is True
    assert db.get_conversation(conv.id) is None
    assert db.list_conversations() == []


def test_settings_persistence_and_defaults(tmp_path: Path) -> None:
    db = Database(tmp_path / "settings.db")
    defaults = db.get_settings()
    assert defaults.ollama_url == "http://localhost:11434"
    assert defaults.model == "qwen3:4b"
    assert defaults.use_memory is True

    custom = AppSettings(
        ollama_url="http://127.0.0.1:11434",
        model="qwen3:4b",
        system_prompt="Be concise and analytical.",
        temperature=0.4,
        think_mode=True,
        use_memory=False,
    )
    db.save_settings(custom)
    loaded = db.get_settings()
    assert loaded.ollama_url == "http://127.0.0.1:11434"
    assert loaded.system_prompt == "Be concise and analytical."
    assert loaded.temperature == 0.4
    assert loaded.think_mode is True
    assert loaded.use_memory is False


def test_memory_and_knowledge_storage(tmp_path: Path) -> None:
    db = Database(tmp_path / "intel.db")
    mem = db.add_memory("preference", "Prefer Python 3.11 type hints.")
    assert len(db.list_memories()) == 1
    assert db.delete_memory(mem.id) is True
    assert db.list_memories() == []

    doc = db.add_knowledge_doc("notes.md", "Local RAG runs completely offline.", chunk_count=1)
    assert len(db.list_knowledge_docs()) == 1
    assert db.delete_knowledge_doc(doc.id) is True
    assert db.list_knowledge_docs() == []


def test_generate_title_truncation() -> None:
    assert generate_title_from_text("  Hello   world  ") == "Hello world"
    title = generate_title_from_text("a" * 100, max_len=20)
    assert len(title) <= 22
    assert title.endswith("...")
