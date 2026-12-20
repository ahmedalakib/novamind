"""Async HTTPX client for communicating strictly with local Ollama."""

from __future__ import annotations

import json
import re
from collections.abc import AsyncIterator
from typing import Any

import httpx

from myai.config import DEFAULT_MODEL, DEFAULT_OLLAMA_URL, validate_localhost_url
from myai.core.models import ModelInfo, OllamaStatus

_THINK_TAG_RE = re.compile(r"<think>(.*?)</think>", re.DOTALL | re.IGNORECASE)


class OllamaError(RuntimeError):
    """Base error for local Ollama communication failures."""


class OllamaConnectionError(OllamaError):
    """Raised when Ollama cannot be reached on localhost."""


class OllamaModelNotFoundError(OllamaError):
    """Raised when the requested model is not installed locally."""


def _model_matches(installed_name: str, target_model: str) -> bool:
    inst = installed_name.strip().lower()
    tgt = target_model.strip().lower()
    if inst == tgt:
        return True
    if ":" not in tgt and inst == f"{tgt}:latest":
        return True
    return False


def split_thinking_content(raw_text: str) -> tuple[str, str | None]:
    """Separate optional <think>...</think> reasoning tags from visible reply text."""
    thoughts = _THINK_TAG_RE.findall(raw_text)
    if thoughts:
        cleaned = _THINK_TAG_RE.sub("", raw_text).strip()
        thinking_text = "\n\n".join(t.strip() for t in thoughts if t.strip()) or None
        return cleaned, thinking_text

    # Some Qwen3 Ollama builds emit a closing </think> without an opening <think>.
    lower = raw_text.lower()
    close_idx = lower.find("</think>")
    if close_idx != -1:
        thinking_text = raw_text[:close_idx].strip() or None
        cleaned = raw_text[close_idx + len("</think>") :].strip()
        return cleaned, thinking_text

    return raw_text, None


class OllamaClient:
    """Async client restricted to localhost Ollama endpoints."""

    def __init__(
        self,
        base_url: str = DEFAULT_OLLAMA_URL,
        *,
        timeout: float = 120.0,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self.base_url = validate_localhost_url(base_url)
        self.timeout = timeout
        self._transport = transport

    def _build_client(self, timeout: float | None = None) -> httpx.AsyncClient:
        effective_timeout = httpx.Timeout(
            timeout if timeout is not None else self.timeout,
            connect=5.0,
        )
        return httpx.AsyncClient(
            base_url=self.base_url,
            timeout=effective_timeout,
            transport=self._transport,
            trust_env=False,  # Never route localhost traffic through system HTTP proxies.
        )

    async def get_status(self, target_model: str = DEFAULT_MODEL) -> OllamaStatus:
        """Check whether Ollama is reachable and whether target_model is installed."""
        try:
            async with self._build_client(timeout=6.0) as client:
                response = await client.get("/api/tags")
                response.raise_for_status()
                payload = response.json()
        except httpx.ConnectError:
            return OllamaStatus(
                connected=False,
                ollama_url=self.base_url,
                target_model=target_model,
                target_model_installed=False,
                error="Ollama is not running or unreachable at " + self.base_url,
            )
        except httpx.TimeoutException:
            return OllamaStatus(
                connected=False,
                ollama_url=self.base_url,
                target_model=target_model,
                target_model_installed=False,
                error="Timed out while connecting to local Ollama.",
            )
        except httpx.HTTPError as exc:
            return OllamaStatus(
                connected=False,
                ollama_url=self.base_url,
                target_model=target_model,
                target_model_installed=False,
                error=f"Ollama HTTP error: {exc}",
            )

        models: list[ModelInfo] = []
        installed = False
        for item in payload.get("models", []):
            name = item.get("name") or item.get("model") or ""
            details = item.get("details") or {}
            info = ModelInfo(
                name=name,
                size_bytes=int(item.get("size") or 0),
                parameter_size=details.get("parameter_size"),
                quantization=details.get("quantization_level"),
                family=details.get("family"),
                capabilities=list(item.get("capabilities") or []),
            )
            models.append(info)
            if _model_matches(name, target_model):
                installed = True

        error_msg = None
        if not installed:
            error_msg = (
                f"Model '{target_model}' was not found in local Ollama. "
                "NovaMind does not download models automatically. Please install it locally via Ollama."
            )

        return OllamaStatus(
            connected=True,
            ollama_url=self.base_url,
            target_model=target_model,
            target_model_installed=installed,
            models=models,
            error=error_msg,
        )

    def _build_chat_payload(
        self,
        *,
        model: str,
        messages: list[dict[str, str]],
        stream: bool,
        temperature: float,
        think_mode: bool,
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "model": model,
            "messages": messages,
            "stream": stream,
            "options": {
                "temperature": temperature,
            },
        }
        # Qwen3 models support Ollama's native `think` switch for fast vs. reasoning replies.
        if model.lower().startswith("qwen3"):
            payload["think"] = think_mode
        return payload

    async def chat(
        self,
        *,
        model: str,
        messages: list[dict[str, str]],
        temperature: float = 0.7,
        think_mode: bool = False,
    ) -> tuple[str, str | None]:
        """Send a non-streaming chat completion request to local Ollama."""
        payload = self._build_chat_payload(
            model=model,
            messages=messages,
            stream=False,
            temperature=temperature,
            think_mode=think_mode,
        )
        try:
            async with self._build_client() as client:
                response = await client.post("/api/chat", json=payload)
                if response.status_code == 404:
                    raise OllamaModelNotFoundError(
                        f"Model '{model}' is not installed in Ollama."
                    )
                response.raise_for_status()
                data = response.json()
        except httpx.ConnectError as exc:
            raise OllamaConnectionError(
                f"Could not connect to Ollama at {self.base_url}. Make sure Ollama is running."
            ) from exc
        except httpx.TimeoutException as exc:
            raise OllamaError(
                "Local model timed out while generating a response."
            ) from exc
        except OllamaError:
            raise
        except httpx.HTTPError as exc:
            raise OllamaError(f"Ollama request failed: {exc}") from exc

        msg = data.get("message") or {}
        raw_content = str(msg.get("content") or "")
        native_thinking = str(msg.get("thinking") or "").strip() or None
        content, tag_thinking = split_thinking_content(raw_content)
        thinking = native_thinking or tag_thinking
        return content, thinking

    async def stream_chat(
        self,
        *,
        model: str,
        messages: list[dict[str, str]],
        temperature: float = 0.7,
        think_mode: bool = False,
    ) -> AsyncIterator[dict[str, Any]]:
        """Stream chat tokens from local Ollama as normalized event dicts."""
        payload = self._build_chat_payload(
            model=model,
            messages=messages,
            stream=True,
            temperature=temperature,
            think_mode=think_mode,
        )
        try:
            async with self._build_client() as client:
                async with client.stream("POST", "/api/chat", json=payload) as response:
                    if response.status_code == 404:
                        raise OllamaModelNotFoundError(
                            f"Model '{model}' is not installed in Ollama."
                        )
                    response.raise_for_status()
                    async for line in response.aiter_lines():
                        if not line.strip():
                            continue
                        chunk = json.loads(line)
                        if chunk.get("error"):
                            raise OllamaError(str(chunk["error"]))
                        msg = chunk.get("message") or {}
                        yield {
                            "content": str(msg.get("content") or ""),
                            "thinking": str(msg.get("thinking") or ""),
                            "done": bool(chunk.get("done", False)),
                        }
        except httpx.ConnectError as exc:
            raise OllamaConnectionError(
                f"Could not connect to Ollama at {self.base_url}. Make sure Ollama is running."
            ) from exc
        except httpx.TimeoutException as exc:
            raise OllamaError(
                "Local model timed out while streaming a response."
            ) from exc
        except OllamaError:
            raise
        except httpx.HTTPError as exc:
            raise OllamaError(f"Ollama streaming failed: {exc}") from exc
