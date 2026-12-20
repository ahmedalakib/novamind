"""Controlled local tool execution framework registry for NovaMind."""

from __future__ import annotations

from myai.core.database import Database
from myai.core.models import ToolInfo

_BUILTIN_TOOLS = (
    ToolInfo(
        id="file_reader",
        name="Local File Reader",
        description="Safely read attached local text, Markdown, code, CSV, and JSON files into chat context.",
        category="Files",
        enabled=True,
        available=True,
    ),
    ToolInfo(
        id="memory_context",
        name="Personal Memory Context",
        description="Inject user-curated facts from Personal Memory into the local assistant prompt.",
        category="Memory",
        enabled=True,
        available=True,
    ),
    ToolInfo(
        id="knowledge_retrieval",
        name="Knowledge Base Retrieval",
        description="Search locally indexed documents for relevant snippets (offline RAG foundation).",
        category="Knowledge",
        enabled=True,
        available=True,
    ),
    ToolInfo(
        id="code_assistant",
        name="Code Analysis & Highlighting",
        description="Render syntax-highlighted code blocks with one-click copy for software development workflows.",
        category="Coding",
        enabled=True,
        available=True,
    ),
    ToolInfo(
        id="research_workflow",
        name="Structured Reasoning Mode",
        description="Optional Qwen3 thinking-mode reasoning drawer for multi-step analytical tasks.",
        category="Reasoning",
        enabled=False,
        available=True,
    ),
)


class ToolsRegistry:
    def __init__(self, db: Database) -> None:
        self.db = db

    def list_tools(self) -> list[ToolInfo]:
        saved = self.db.get_tool_states()
        return [
            tool.model_copy(update={"enabled": saved.get(tool.id, tool.enabled)})
            for tool in _BUILTIN_TOOLS
        ]

    def set_enabled(self, tool_id: str, enabled: bool) -> ToolInfo | None:
        valid_ids = {t.id for t in _BUILTIN_TOOLS}
        if tool_id not in valid_ids:
            return None
        self.db.set_tool_state(tool_id, enabled)
        for tool in self.list_tools():
            if tool.id == tool_id:
                return tool
        return None
