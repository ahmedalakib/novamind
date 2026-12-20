"""Unit tests for the localhost-only Ollama HTTPX client."""

import asyncio
import json

import httpx
import pytest

from myai.core.ollama_client import (
    OllamaClient,
    OllamaConnectionError,
    OllamaModelNotFoundError,
    split_thinking_content,
)


def test_rejects_non_localhost_url() -> None:
    with pytest.raises(ValueError, match="Privacy policy violation"):
        OllamaClient(base_url="https://api.openai.com")


def test_split_thinking_content() -> None:
    raw = "<think>Plan reply briefly.</think>\nHello from NovaMind!"
    cleaned, thinking = split_thinking_content(raw)
    assert cleaned == "Hello from NovaMind!"
    assert thinking == "Plan reply briefly."

    raw_unopened = "Brief internal thought.\n</think>\n\nNovaMind ready"
    cleaned2, thinking2 = split_thinking_content(raw_unopened)
    assert cleaned2 == "NovaMind ready"
    assert thinking2 == "Brief internal thought."


def test_get_status_detects_installed_model() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/api/tags"
        return httpx.Response(
            200,
            json={
                "models": [
                    {
                        "name": "qwen3:4b",
                        "size": 2497293931,
                        "details": {"parameter_size": "4.0B", "quantization_level": "Q4_K_M"},
                        "capabilities": ["completion", "thinking"],
                    }
                ]
            },
        )

    client = OllamaClient(transport=httpx.MockTransport(handler))
    status = asyncio.run(client.get_status("qwen3:4b"))
    assert status.connected is True
    assert status.target_model_installed is True
    assert status.models[0].name == "qwen3:4b"
    assert status.error is None


def test_get_status_handles_missing_model_and_connect_error() -> None:
    def missing_handler(_req: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"models": [{"name": "other:1b"}]})

    client = OllamaClient(transport=httpx.MockTransport(missing_handler))
    status = asyncio.run(client.get_status("qwen3:4b"))
    assert status.connected is True
    assert status.target_model_installed is False
    assert "not found" in (status.error or "").lower()

    def offline_handler(_req: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("connection refused")

    offline_client = OllamaClient(transport=httpx.MockTransport(offline_handler))
    offline_status = asyncio.run(offline_client.get_status("qwen3:4b"))
    assert offline_status.connected is False
    assert offline_status.target_model_installed is False


def test_chat_and_stream_chat() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/api/chat"
        body = json.loads(request.content.decode("utf-8"))
        assert body["model"] == "qwen3:4b"
        assert body["think"] is False
        if body["stream"]:
            lines = [
                json.dumps({"message": {"content": "NovaMind "}, "done": False}),
                json.dumps({"message": {"content": "online."}, "done": True}),
            ]
            return httpx.Response(200, text="\n".join(lines) + "\n")
        return httpx.Response(
            200,
            json={"message": {"content": "Hello!", "thinking": "brief thought"}},
        )

    client = OllamaClient(transport=httpx.MockTransport(handler))
    content, thinking = asyncio.run(
        client.chat(model="qwen3:4b", messages=[{"role": "user", "content": "Hi"}])
    )
    assert content == "Hello!"
    assert thinking == "brief thought"

    async def collect() -> str:
        out = []
        async for chunk in client.stream_chat(
            model="qwen3:4b",
            messages=[{"role": "user", "content": "Hi"}],
        ):
            out.append(chunk["content"])
        return "".join(out)

    assert asyncio.run(collect()) == "NovaMind online."


def test_chat_error_mapping() -> None:
    def not_found(_req: httpx.Request) -> httpx.Response:
        return httpx.Response(404, json={"error": "model not found"})

    client_404 = OllamaClient(transport=httpx.MockTransport(not_found))
    with pytest.raises(OllamaModelNotFoundError):
        asyncio.run(client_404.chat(model="missing:1b", messages=[]))

    def refused(_req: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("refused")

    client_down = OllamaClient(transport=httpx.MockTransport(refused))
    with pytest.raises(OllamaConnectionError):
        asyncio.run(client_down.chat(model="qwen3:4b", messages=[]))
