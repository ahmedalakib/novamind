"""Shared Pydantic data models for NovaMind API, storage, and services."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, field_validator

from myai.config import validate_localhost_url


class ConversationCreate(BaseModel):
    title: str = Field(default="New Chat", min_length=1, max_length=120)


class ConversationUpdate(BaseModel):
    title: str = Field(min_length=1, max_length=120)


class ConversationSummary(BaseModel):
    id: str
    title: str
    created_at: str
    updated_at: str
    message_count: int = 0


class MessageItem(BaseModel):
    id: str
    conversation_id: str
    role: Literal["user", "assistant", "system"]
    content: str
    thinking: str | None = None
    model: str | None = None
    created_at: str


class ConversationDetail(BaseModel):
    id: str
    title: str
    created_at: str
    updated_at: str
    messages: list[MessageItem] = Field(default_factory=list)


class ChatMessageRequest(BaseModel):
    content: str = Field(min_length=1, max_length=64000)
    attachment_name: str | None = Field(default=None, max_length=255)
    attachment_content: str | None = Field(default=None, max_length=120000)


class ChatMessageResponse(BaseModel):
    conversation: ConversationSummary
    user_message: MessageItem
    assistant_message: MessageItem


class AppSettings(BaseModel):
    ollama_url: str = "http://localhost:11434"
    model: str = "qwen3:4b"
    system_prompt: str = ""
    temperature: float = Field(default=0.7, ge=0.0, le=2.0)
    think_mode: bool = False
    use_memory: bool = True

    @field_validator("ollama_url")
    @classmethod
    def check_localhost(cls, value: str) -> str:
        return validate_localhost_url(value)


class ModelInfo(BaseModel):
    name: str
    size_bytes: int = 0
    parameter_size: str | None = None
    quantization: str | None = None
    family: str | None = None
    capabilities: list[str] = Field(default_factory=list)


class OllamaStatus(BaseModel):
    connected: bool
    ollama_url: str
    target_model: str
    target_model_installed: bool
    models: list[ModelInfo] = Field(default_factory=list)
    error: str | None = None


class MemoryCreate(BaseModel):
    category: str = Field(default="preference", min_length=1, max_length=40)
    content: str = Field(min_length=1, max_length=2000)


class MemoryItem(BaseModel):
    id: str
    category: str
    content: str
    created_at: str


class KnowledgeDocCreate(BaseModel):
    title: str = Field(min_length=1, max_length=160)
    source_path: str | None = Field(default=None, max_length=500)
    content: str = Field(min_length=1, max_length=250000)


class KnowledgeDocSummary(BaseModel):
    id: str
    title: str
    source_path: str | None = None
    char_count: int
    chunk_count: int
    created_at: str


class KnowledgeSearchResult(BaseModel):
    doc_id: str
    title: str
    snippet: str
    score: int


class ToolInfo(BaseModel):
    id: str
    name: str
    description: str
    category: str
    enabled: bool
    available: bool = True


class ToolToggle(BaseModel):
    enabled: bool
