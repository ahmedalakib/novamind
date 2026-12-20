"""Background QThread workers communicating with the local NovaMind backend."""

from __future__ import annotations

import json
import threading
from typing import Any

import httpx
from PySide6.QtCore import QThread, Signal

from myai.config import API_BASE_URL


def _make_client(timeout: float = 15.0) -> httpx.Client:
    return httpx.Client(
        base_url=API_BASE_URL,
        timeout=httpx.Timeout(timeout, connect=4.0),
        trust_env=False,
    )


def _extract_error(response: httpx.Response) -> str:
    try:
        data = response.json()
        if isinstance(data, dict) and data.get("detail"):
            return str(data["detail"])
    except Exception:
        pass
    return f"HTTP {response.status_code}: {response.text[:200]}"


class StatusWorker(QThread):
    status_ready = Signal(dict)
    failed = Signal(str)

    def run(self) -> None:
        try:
            with _make_client(timeout=8.0) as client:
                res = client.get("/api/status")
                if res.status_code >= 400:
                    self.failed.emit(_extract_error(res))
                    return
                self.status_ready.emit(res.json())
        except httpx.HTTPError as exc:
            self.failed.emit(f"Local backend unreachable: {exc}")


class ApiCallWorker(QThread):
    succeeded = Signal(object)
    failed = Signal(str)

    def __init__(
        self,
        method: str,
        path: str,
        json_body: dict[str, Any] | None = None,
        timeout: float = 15.0,
    ) -> None:
        super().__init__()
        self.method = method
        self.path = path
        self.json_body = json_body
        self.timeout = timeout

    def run(self) -> None:
        try:
            with _make_client(timeout=self.timeout) as client:
                res = client.request(self.method, self.path, json=self.json_body)
                if res.status_code >= 400:
                    self.failed.emit(_extract_error(res))
                    return
                self.succeeded.emit(res.json())
        except httpx.HTTPError as exc:
            self.failed.emit(f"Request failed: {exc}")


class StreamChatWorker(QThread):
    user_saved = Signal(dict)
    token_received = Signal(str)
    thinking_received = Signal(str)
    completed = Signal(dict)
    failed = Signal(str)

    def __init__(
        self,
        path: str,
        json_body: dict[str, Any] | None = None,
    ) -> None:
        super().__init__()
        self.path = path
        self.json_body = json_body
        self._cancel_event = threading.Event()

    def cancel(self) -> None:
        self._cancel_event.set()

    def run(self) -> None:
        try:
            with _make_client(timeout=180.0) as client:
                with client.stream("POST", self.path, json=self.json_body) as response:
                    if response.status_code >= 400:
                        body = response.read().decode("utf-8", errors="replace")
                        try:
                            detail = json.loads(body).get("detail", body)
                        except Exception:
                            detail = body
                        self.failed.emit(str(detail))
                        return

                    event_name: str | None = None
                    data_lines: list[str] = []
                    for line in response.iter_lines():
                        if self._cancel_event.is_set():
                            return
                        if line.startswith("event:"):
                            event_name = line[len("event:") :].strip()
                        elif line.startswith("data:"):
                            data_lines.append(line[len("data:") :].strip())
                        elif line == "":
                            if event_name and data_lines:
                                raw_data = "\n".join(data_lines)
                                self._dispatch_event(event_name, raw_data)
                            event_name = None
                            data_lines = []
        except httpx.ConnectError:
            self.failed.emit("Could not reach local NovaMind backend at 127.0.0.1.")
        except httpx.TimeoutException:
            self.failed.emit("Local model timed out while generating a response.")
        except httpx.HTTPError as exc:
            self.failed.emit(f"Streaming error: {exc}")

    def _dispatch_event(self, event_name: str, raw_data: str) -> None:
        try:
            payload = json.loads(raw_data)
        except json.JSONDecodeError:
            return
        if event_name == "user_message":
            self.user_saved.emit(payload)
        elif event_name == "token":
            delta = payload.get("delta") or ""
            if delta:
                self.token_received.emit(delta)
        elif event_name == "thinking":
            delta = payload.get("delta") or ""
            if delta:
                self.thinking_received.emit(delta)
        elif event_name == "done":
            self.completed.emit(payload)
        elif event_name == "error":
            self.failed.emit(str(payload.get("detail") or "Unknown Ollama error."))
