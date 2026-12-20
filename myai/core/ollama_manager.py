"""Safe local Ollama installation detection and background service startup."""

from __future__ import annotations

import os
import shutil
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path

import httpx

from myai.config import DEFAULT_MODEL, DEFAULT_OLLAMA_URL, validate_localhost_url

_CREATE_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


@dataclass(frozen=True)
class OllamaStartupReport:
    installed: bool
    executable_path: str | None
    running: bool
    started_by_app: bool
    target_model: str
    target_model_installed: bool
    message: str


def find_ollama_executable() -> str | None:
    """Locate ollama.exe without launching a terminal window."""
    on_path = shutil.which("ollama")
    if on_path:
        return on_path

    candidates: list[Path] = []
    local_app_data = os.environ.get("LOCALAPPDATA")
    if local_app_data:
        candidates.append(Path(local_app_data) / "Programs" / "Ollama" / "ollama.exe")
    program_files = os.environ.get("ProgramFiles")
    if program_files:
        candidates.append(Path(program_files) / "Ollama" / "ollama.exe")

    for candidate in candidates:
        if candidate.is_file():
            return str(candidate)
    return None


def _probe_ollama(ollama_url: str, target_model: str) -> tuple[bool, bool]:
    """Return (running, target_model_installed) via localhost HTTP probe."""
    try:
        with httpx.Client(trust_env=False, timeout=2.5) as client:
            res = client.get(f"{ollama_url}/api/tags")
            if res.status_code != 200:
                return False, False
            payload = res.json()
    except Exception:
        return False, False

    tgt = target_model.strip().lower()
    for item in payload.get("models", []):
        name = str(item.get("name") or item.get("model") or "").strip().lower()
        if name == tgt or (":" not in tgt and name == f"{tgt}:latest"):
            return True, True
    return True, False


def start_ollama_service(executable_path: str) -> bool:
    """Safely launch `ollama serve` in the background with no console window."""
    try:
        subprocess.Popen(
            [executable_path, "serve"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            stdin=subprocess.DEVNULL,
            creationflags=_CREATE_NO_WINDOW,
            close_fds=True,
        )
        return True
    except OSError:
        return False


def ensure_ollama_ready(
    ollama_url: str = DEFAULT_OLLAMA_URL,
    target_model: str = DEFAULT_MODEL,
    *,
    auto_start: bool = True,
    wait_seconds: float = 8.0,
) -> OllamaStartupReport:
    """Check Ollama installation, service state, and target model availability."""
    safe_url = validate_localhost_url(ollama_url)
    exe = find_ollama_executable()

    running, model_ok = _probe_ollama(safe_url, target_model)
    started_by_app = False

    if not running and exe and auto_start:
        if start_ollama_service(exe):
            started_by_app = True
            deadline = time.monotonic() + wait_seconds
            while time.monotonic() < deadline:
                time.sleep(0.4)
                running, model_ok = _probe_ollama(safe_url, target_model)
                if running:
                    break

    if not running and not exe:
        return OllamaStartupReport(
            installed=False,
            executable_path=None,
            running=False,
            started_by_app=False,
            target_model=target_model,
            target_model_installed=False,
            message=(
                "Ollama is not installed on this computer.\n\n"
                "To run NovaMind locally, install Ollama from https://ollama.com, "
                f"then run: ollama pull {target_model}"
            ),
        )

    if not running:
        return OllamaStartupReport(
            installed=bool(exe),
            executable_path=exe,
            running=False,
            started_by_app=started_by_app,
            target_model=target_model,
            target_model_installed=False,
            message=(
                f"Ollama was detected at {exe}, but the local service did not respond at {safe_url}.\n\n"
                "Please open Ollama from the Start Menu and click Refresh Status in NovaMind."
            ),
        )

    if not model_ok:
        return OllamaStartupReport(
            installed=True,
            executable_path=exe,
            running=True,
            started_by_app=started_by_app,
            target_model=target_model,
            target_model_installed=False,
            message=(
                f"Ollama is running, but model '{target_model}' is not installed locally.\n\n"
                f"NovaMind does not download models automatically.\n"
                f"To install it, open a terminal and run:\n\n    ollama pull {target_model}"
            ),
        )

    return OllamaStartupReport(
        installed=True,
        executable_path=exe,
        running=True,
        started_by_app=started_by_app,
        target_model=target_model,
        target_model_installed=True,
        message=f"Ollama is running and '{target_model}' is ready.",
    )
