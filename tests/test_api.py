"""Integration tests for the localhost-only NovaMind FastAPI backend and services."""

import json
from pathlib import Path

import httpx
from fastapi.testclient import TestClient

from myai.api.server import create_app
from myai.config import BRANDING_DIR
from myai.core.ollama_client import OllamaClient
from myai.services.file_service import read_local_attachment
from myai.ui.widgets.markdown_view import highlight_code_html, split_markdown_blocks


def _make_mock_factory(reply_text: str = "Hello from local NovaMind!"):
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/api/tags":
            return httpx.Response(
                200,
                json={"models": [{"name": "qwen3:4b", "size": 1234}]},
            )
        if request.url.path == "/api/chat":
            body = json.loads(request.content.decode("utf-8"))
            if body.get("stream"):
                lines = [
                    json.dumps({"message": {"content": "NovaMind "}, "done": False}),
                    json.dumps({"message": {"content": "ready."}, "done": True}),
                ]
                return httpx.Response(200, text="\n".join(lines) + "\n")
            return httpx.Response(200, json={"message": {"content": reply_text}})
        return httpx.Response(404)

    transport = httpx.MockTransport(handler)
    return lambda url: OllamaClient(base_url=url, transport=transport)


def test_branding_assets_exist() -> None:
    for name in (
        "novamind_logo.svg",
        "novamind_mark.svg",
        "novamind_logo_512.png",
        "novamind_logo_128.png",
        "novamind.ico",
    ):
        assert (BRANDING_DIR / name).is_file()


def test_markdown_and_syntax_highlighter() -> None:
    sample = "Intro line\n\n```python\ndef greet():\n    return 'hi'\n```\n\nDone."
    blocks = split_markdown_blocks(sample)
    assert [b[0] for b in blocks] == ["text", "code", "text"]
    assert blocks[1][1] == "python"
    highlighted = highlight_code_html(blocks[1][2])
    assert "def" in highlighted
    assert "#FF5C72" in highlighted  # crimson keyword highlight


def test_local_file_attachment_reader(tmp_path: Path) -> None:
    sample_file = tmp_path / "notes.md"
    sample_file.write_text("# Notes\nLocal offline document.", encoding="utf-8")
    name, content = read_local_attachment(sample_file)
    assert name == "notes.md"
    assert "Local offline document" in content


def test_health_meta_and_status(tmp_path: Path) -> None:
    app = create_app(db_path=tmp_path / "api.db", ollama_client_factory=_make_mock_factory())
    with TestClient(app) as client:
        assert client.get("/api/health").json() == {"status": "ok", "service": "novamind-backend"}
        meta = client.get("/api/meta").json()
        assert meta["name"] == "NovaMind"
        assert "qwen3:4b" in meta["known_models"]
        status = client.get("/api/status").json()
        assert status["connected"] is True
        assert status["target_model_installed"] is True


def test_settings_rejects_external_ollama_url(tmp_path: Path) -> None:
    app = create_app(db_path=tmp_path / "api.db", ollama_client_factory=_make_mock_factory())
    with TestClient(app) as client:
        res = client.put(
            "/api/settings",
            json={
                "ollama_url": "https://evil.example.com",
                "model": "qwen3:4b",
                "system_prompt": "",
                "temperature": 0.7,
                "think_mode": False,
                "use_memory": True,
            },
        )
        assert res.status_code == 422


def test_conversation_stream_regenerate_and_modules(tmp_path: Path) -> None:
    app = create_app(db_path=tmp_path / "api.db", ollama_client_factory=_make_mock_factory())
    with TestClient(app) as client:
        # Memory CRUD
        mem = client.post(
            "/api/memories",
            json={"category": "preference", "content": "Keep code examples concise."},
        ).json()
        assert len(client.get("/api/memories").json()) == 1

        # Knowledge CRUD & Search
        doc = client.post(
            "/api/knowledge",
            json={"title": "rag.md", "content": "Offline retrieval uses local SQLite chunks."},
        ).json()
        hits = client.get("/api/knowledge/search?q=SQLite").json()
        assert len(hits) == 1
        assert hits[0]["doc_id"] == doc["id"]

        # Tools registry
        tools = client.get("/api/tools").json()
        assert len(tools) >= 4
        toggled = client.patch("/api/tools/research_workflow", json={"enabled": True}).json()
        assert toggled["enabled"] is True

        # Conversation + stream + attachment + regenerate
        conv_id = client.post("/api/conversations", json={"title": "New Chat"}).json()["id"]
        with client.stream(
            "POST",
            f"/api/conversations/{conv_id}/messages/stream",
            json={
                "content": "Review this file",
                "attachment_name": "app.py",
                "attachment_content": "print('hello')",
            },
        ) as stream_res:
            assert stream_res.status_code == 200
            raw = stream_res.read().decode("utf-8")
            assert "event: user_message" in raw
            assert "event: done" in raw

        with client.stream("POST", f"/api/conversations/{conv_id}/regenerate/stream") as regen_res:
            assert regen_res.status_code == 200
            assert "event: done" in regen_res.read().decode("utf-8")

        detail = client.get(f"/api/conversations/{conv_id}").json()
        assert len(detail["messages"]) == 2
        assert "[Attached local file: app.py]" in detail["messages"][0]["content"]

        # Cleanup
        assert client.delete(f"/api/memories/{mem['id']}").status_code == 200
        assert client.delete(f"/api/knowledge/{doc['id']}").status_code == 200
        assert client.delete(f"/api/conversations/{conv_id}").status_code == 200
