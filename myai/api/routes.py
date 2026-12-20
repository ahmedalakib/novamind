"""FastAPI route definitions for NovaMind."""

from __future__ import annotations

import json
from collections.abc import AsyncIterator

from fastapi import APIRouter, HTTPException, Query, Request
from fastapi.responses import StreamingResponse

from myai.config import (
    APP_NAME,
    APP_TAGLINE,
    APP_VERSION,
    DEFAULT_SYSTEM_PROMPT,
    KNOWN_COMPATIBLE_MODELS,
)
from myai.core.database import Database
from myai.core.models import (
    AppSettings,
    ChatMessageRequest,
    ChatMessageResponse,
    ConversationCreate,
    ConversationDetail,
    ConversationSummary,
    ConversationUpdate,
    KnowledgeDocCreate,
    KnowledgeDocSummary,
    KnowledgeSearchResult,
    MemoryCreate,
    MemoryItem,
    OllamaStatus,
    ToolInfo,
    ToolToggle,
)
from myai.core.ollama_client import (
    OllamaClient,
    OllamaConnectionError,
    OllamaError,
    OllamaModelNotFoundError,
    split_thinking_content,
)
from myai.services.knowledge_service import KnowledgeService
from myai.services.memory_service import MemoryService
from myai.services.tools_registry import ToolsRegistry

router = APIRouter(prefix="/api")


def _get_db(request: Request) -> Database:
    return request.app.state.db


def _build_ollama_client(request: Request, ollama_url: str) -> OllamaClient:
    factory = getattr(request.app.state, "ollama_client_factory", None)
    if factory is not None:
        return factory(ollama_url)
    return OllamaClient(base_url=ollama_url)


def _compose_model_messages(
    db: Database,
    conversation_id: str,
    settings: AppSettings,
) -> list[dict[str, str]]:
    detail = db.get_conversation(conversation_id)
    if detail is None:
        raise HTTPException(status_code=404, detail="Conversation not found.")

    system_prompt = settings.system_prompt.strip() or DEFAULT_SYSTEM_PROMPT
    if settings.use_memory:
        memory_block = MemoryService(db).build_prompt_block()
        if memory_block:
            system_prompt = f"{system_prompt}\n\n{memory_block}"

    messages: list[dict[str, str]] = [{"role": "system", "content": system_prompt}]
    for msg in detail.messages:
        messages.append({"role": msg.role, "content": msg.content})
    return messages


def _format_user_content(payload: ChatMessageRequest) -> str:
    base = payload.content.strip()
    if payload.attachment_name and payload.attachment_content:
        return (
            f"{base}\n\n"
            f"[Attached local file: {payload.attachment_name}]\n"
            f"```\n{payload.attachment_content.strip()}\n```"
        )
    return base


def _sse_event(event: str, data: dict) -> str:
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


@router.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok", "service": "novamind-backend"}


@router.get("/meta")
async def get_meta() -> dict:
    return {
        "name": APP_NAME,
        "tagline": APP_TAGLINE,
        "version": APP_VERSION,
        "known_models": list(KNOWN_COMPATIBLE_MODELS),
        "privacy": [
            "Zero cloud inference — all AI processing runs locally through Ollama.",
            "Zero external AI APIs, zero telemetry, and zero external uploads.",
            "Local backend API is strictly restricted to 127.0.0.1 (localhost).",
            "Conversations, memory, and knowledge metadata remain in local SQLite.",
        ],
    }


@router.get("/status", response_model=OllamaStatus)
async def get_status(request: Request) -> OllamaStatus:
    db = _get_db(request)
    settings = db.get_settings()
    client = _build_ollama_client(request, settings.ollama_url)
    return await client.get_status(target_model=settings.model)


@router.get("/settings", response_model=AppSettings)
async def get_settings(request: Request) -> AppSettings:
    return _get_db(request).get_settings()


@router.put("/settings", response_model=AppSettings)
async def update_settings(payload: AppSettings, request: Request) -> AppSettings:
    return _get_db(request).save_settings(payload)


# ------------------------------------------------------------------
# Conversations & Streaming Chat
# ------------------------------------------------------------------

@router.get("/conversations", response_model=list[ConversationSummary])
async def list_conversations(request: Request) -> list[ConversationSummary]:
    return _get_db(request).list_conversations()


@router.post("/conversations", response_model=ConversationSummary, status_code=201)
async def create_conversation(
    payload: ConversationCreate,
    request: Request,
) -> ConversationSummary:
    return _get_db(request).create_conversation(title=payload.title)


@router.get("/conversations/{conversation_id}", response_model=ConversationDetail)
async def get_conversation(conversation_id: str, request: Request) -> ConversationDetail:
    conv = _get_db(request).get_conversation(conversation_id)
    if conv is None:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    return conv


@router.patch("/conversations/{conversation_id}", response_model=ConversationSummary)
async def rename_conversation(
    conversation_id: str,
    payload: ConversationUpdate,
    request: Request,
) -> ConversationSummary:
    updated = _get_db(request).rename_conversation(conversation_id, payload.title)
    if updated is None:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    return updated


@router.delete("/conversations/{conversation_id}")
async def delete_conversation(conversation_id: str, request: Request) -> dict[str, bool]:
    deleted = _get_db(request).delete_conversation(conversation_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    return {"deleted": True}


@router.post(
    "/conversations/{conversation_id}/messages",
    response_model=ChatMessageResponse,
)
async def send_message(
    conversation_id: str,
    payload: ChatMessageRequest,
    request: Request,
) -> ChatMessageResponse:
    db = _get_db(request)
    if db.get_conversation_summary(conversation_id) is None:
        raise HTTPException(status_code=404, detail="Conversation not found.")

    settings = db.get_settings()
    user_msg = db.add_message(
        conversation_id,
        "user",
        _format_user_content(payload),
        auto_title=True,
    )
    model_messages = _compose_model_messages(db, conversation_id, settings)
    client = _build_ollama_client(request, settings.ollama_url)

    try:
        content, thinking = await client.chat(
            model=settings.model,
            messages=model_messages,
            temperature=settings.temperature,
            think_mode=settings.think_mode,
        )
    except OllamaConnectionError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except OllamaModelNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except OllamaError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    assistant_msg = db.add_message(
        conversation_id,
        "assistant",
        content,
        thinking=thinking,
        model=settings.model,
    )
    summary = db.get_conversation_summary(conversation_id)
    assert summary is not None
    return ChatMessageResponse(
        conversation=summary,
        user_message=user_msg,
        assistant_message=assistant_msg,
    )


async def _stream_assistant_reply(
    request: Request,
    db: Database,
    conversation_id: str,
    settings: AppSettings,
    user_event_payload: dict | None = None,
) -> AsyncIterator[str]:
    if user_event_payload is not None:
        yield _sse_event("user_message", user_event_payload)

    model_messages = _compose_model_messages(db, conversation_id, settings)
    client = _build_ollama_client(request, settings.ollama_url)
    content_parts: list[str] = []
    thinking_parts: list[str] = []
    try:
        async for chunk in client.stream_chat(
            model=settings.model,
            messages=model_messages,
            temperature=settings.temperature,
            think_mode=settings.think_mode,
        ):
            if await request.is_disconnected():
                break
            token = chunk.get("content") or ""
            thought = chunk.get("thinking") or ""
            if thought:
                thinking_parts.append(thought)
                yield _sse_event("thinking", {"delta": thought})
            if token:
                content_parts.append(token)
                yield _sse_event("token", {"delta": token})
            if chunk.get("done"):
                break
    except OllamaError as exc:
        yield _sse_event("error", {"detail": str(exc)})
        return

    raw_full = "".join(content_parts)
    cleaned, tag_thinking = split_thinking_content(raw_full)
    final_thinking = ("".join(thinking_parts).strip() or None) or tag_thinking

    assistant_msg = db.add_message(
        conversation_id,
        "assistant",
        cleaned,
        thinking=final_thinking,
        model=settings.model,
    )
    latest_summary = db.get_conversation_summary(conversation_id)
    yield _sse_event(
        "done",
        {
            "message": assistant_msg.model_dump(),
            "conversation": latest_summary.model_dump() if latest_summary else None,
        },
    )


@router.post("/conversations/{conversation_id}/messages/stream")
async def stream_message(
    conversation_id: str,
    payload: ChatMessageRequest,
    request: Request,
) -> StreamingResponse:
    db = _get_db(request)
    if db.get_conversation_summary(conversation_id) is None:
        raise HTTPException(status_code=404, detail="Conversation not found.")

    settings = db.get_settings()
    user_msg = db.add_message(
        conversation_id,
        "user",
        _format_user_content(payload),
        auto_title=True,
    )
    summary = db.get_conversation_summary(conversation_id)
    return StreamingResponse(
        _stream_assistant_reply(
            request,
            db,
            conversation_id,
            settings,
            user_event_payload={
                "message": user_msg.model_dump(),
                "conversation": summary.model_dump() if summary else None,
            },
        ),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.post("/conversations/{conversation_id}/regenerate/stream")
async def regenerate_stream(
    conversation_id: str,
    request: Request,
) -> StreamingResponse:
    db = _get_db(request)
    detail = db.get_conversation(conversation_id)
    if detail is None:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    if not detail.messages:
        raise HTTPException(status_code=400, detail="No messages to regenerate.")

    db.delete_last_assistant_message(conversation_id)
    settings = db.get_settings()
    return StreamingResponse(
        _stream_assistant_reply(request, db, conversation_id, settings),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


# ------------------------------------------------------------------
# Personal Memory
# ------------------------------------------------------------------

@router.get("/memories", response_model=list[MemoryItem])
async def list_memories(request: Request) -> list[MemoryItem]:
    return MemoryService(_get_db(request)).list_memories()


@router.post("/memories", response_model=MemoryItem, status_code=201)
async def create_memory(payload: MemoryCreate, request: Request) -> MemoryItem:
    return MemoryService(_get_db(request)).add_memory(payload.category, payload.content)


@router.delete("/memories/{memory_id}")
async def delete_memory(memory_id: str, request: Request) -> dict[str, bool]:
    if not MemoryService(_get_db(request)).delete_memory(memory_id):
        raise HTTPException(status_code=404, detail="Memory item not found.")
    return {"deleted": True}


# ------------------------------------------------------------------
# Knowledge Base (offline RAG foundation)
# ------------------------------------------------------------------

@router.get("/knowledge", response_model=list[KnowledgeDocSummary])
async def list_knowledge(request: Request) -> list[KnowledgeDocSummary]:
    return KnowledgeService(_get_db(request)).list_documents()


@router.post("/knowledge", response_model=KnowledgeDocSummary, status_code=201)
async def add_knowledge(payload: KnowledgeDocCreate, request: Request) -> KnowledgeDocSummary:
    return KnowledgeService(_get_db(request)).add_document(
        title=payload.title,
        content=payload.content,
        source_path=payload.source_path,
    )


@router.get("/knowledge/search", response_model=list[KnowledgeSearchResult])
async def search_knowledge(
    request: Request,
    q: str = Query(min_length=1, max_length=200),
) -> list[KnowledgeSearchResult]:
    return KnowledgeService(_get_db(request)).search(q)


@router.delete("/knowledge/{doc_id}")
async def delete_knowledge(doc_id: str, request: Request) -> dict[str, bool]:
    if not KnowledgeService(_get_db(request)).delete_document(doc_id):
        raise HTTPException(status_code=404, detail="Document not found.")
    return {"deleted": True}


# ------------------------------------------------------------------
# Tools Registry
# ------------------------------------------------------------------

@router.get("/tools", response_model=list[ToolInfo])
async def list_tools(request: Request) -> list[ToolInfo]:
    return ToolsRegistry(_get_db(request)).list_tools()


@router.patch("/tools/{tool_id}", response_model=ToolInfo)
async def toggle_tool(tool_id: str, payload: ToolToggle, request: Request) -> ToolInfo:
    updated = ToolsRegistry(_get_db(request)).set_enabled(tool_id, payload.enabled)
    if updated is None:
        raise HTTPException(status_code=404, detail="Tool not found.")
    return updated
