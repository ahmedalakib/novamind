"""Persistent Personal Memory service.

Memory is stored explicitly in local SQLite and injected into the system prompt
when enabled. It is completely separate from LLM weights or training.
"""

from __future__ import annotations

from myai.core.database import Database
from myai.core.models import MemoryItem


class MemoryService:
    def __init__(self, db: Database) -> None:
        self.db = db

    def list_memories(self) -> list[MemoryItem]:
        return self.db.list_memories()

    def add_memory(self, category: str, content: str) -> MemoryItem:
        return self.db.add_memory(category=category, content=content)

    def delete_memory(self, memory_id: str) -> bool:
        return self.db.delete_memory(memory_id)

    def build_prompt_block(self, max_items: int = 20) -> str:
        items = self.db.list_memories()[:max_items]
        if not items:
            return ""
        lines = [
            "User-curated personal memory (reference only; separate from model training):"
        ]
        for item in items:
            lines.append(f"- [{item.category}] {item.content}")
        return "\n".join(lines)
