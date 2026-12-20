"""Application configuration, frozen asset paths, and persistent Windows user data layout."""

from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path
from urllib.parse import urlparse

APP_NAME = "NovaMind"
APP_TAGLINE = "Your Personal AI. Your Private Intelligence."
APP_VERSION = "1.0.0"


def get_resource_root() -> Path:
    """Resolve bundled read-only resource root in dev mode and PyInstaller builds."""
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS)  # type: ignore[attr-defined]
    return Path(__file__).resolve().parent.parent


def get_user_data_dir() -> Path:
    """Return persistent user data directory outside the installation folder."""
    local_app_data = os.environ.get("LOCALAPPDATA")
    if local_app_data:
        return Path(local_app_data) / APP_NAME
    return Path.home() / f".{APP_NAME.lower()}"


PROJECT_ROOT = get_resource_root()
ASSETS_DIR = PROJECT_ROOT / "assets"
BRANDING_DIR = ASSETS_DIR / "branding"
LOGO_SVG_PATH = BRANDING_DIR / "novamind_logo.svg"
LOGO_PNG_PATH = BRANDING_DIR / "novamind_logo_128.png"
APP_ICON_PATH = BRANDING_DIR / "novamind.ico"

# Persistent user storage (%LOCALAPPDATA%\NovaMind\)
DATA_DIR = get_user_data_dir()
DB_PATH = DATA_DIR / "conversations.db"
SETTINGS_JSON_PATH = DATA_DIR / "settings.json"
MEMORY_DIR = DATA_DIR / "memory"
KNOWLEDGE_DIR = DATA_DIR / "knowledge"
LOGS_DIR = DATA_DIR / "logs"
LOG_FILE_PATH = LOGS_DIR / "novamind.log"

# Legacy dev paths checked for safe non-destructive migration
_DEV_DATA_DIR = Path(__file__).resolve().parent.parent / "data"
LEGACY_DB_PATHS = (
    _DEV_DATA_DIR / "novamind.db",
    _DEV_DATA_DIR / "myai.db",
    DATA_DIR / "novamind.db",
)

API_HOST = "127.0.0.1"
API_PORT = 8765
API_BASE_URL = f"http://{API_HOST}:{API_PORT}"

DEFAULT_OLLAMA_URL = "http://localhost:11434"
DEFAULT_MODEL = "qwen3:4b"
DEFAULT_TEMPERATURE = 0.7
DEFAULT_THINK_MODE = False
DEFAULT_USE_MEMORY = True

KNOWN_COMPATIBLE_MODELS = (
    "qwen3:4b",
    "qwen3:8b",
    "qwen2.5-coder:7b",
    "llama3.2:3b",
)

DEFAULT_SYSTEM_PROMPT = (
    "You are NovaMind, a private, offline-first personal AI assistant running locally "
    "on the user's Windows 11 computer. Your motto is: 'Your Personal AI. Your Private Intelligence.' "
    "Communicate clearly, analytically, and concisely in English. "
    "When formatting technical answers, use clean Markdown and fenced code blocks with language tags. "
    "Never claim to modify your own model weights or automatically learn permanently from chat; "
    "explicit personal memory and knowledge documents are managed separately by the user."
)

ALLOWED_LOCAL_HOSTS = frozenset({"localhost", "127.0.0.1", "::1"})


def ensure_data_dir() -> Path:
    """Create persistent user data subdirectories and migrate legacy DB safely."""
    for folder in (DATA_DIR, MEMORY_DIR, KNOWLEDGE_DIR, LOGS_DIR):
        folder.mkdir(parents=True, exist_ok=True)
    if not DB_PATH.exists():
        for legacy in LEGACY_DB_PATHS:
            if legacy.is_file():
                try:
                    shutil.copy2(legacy, DB_PATH)
                    break
                except OSError:
                    pass
    return DATA_DIR


def validate_localhost_url(url: str) -> str:
    """Validate that a URL points strictly to localhost/loopback."""
    cleaned = url.strip().rstrip("/")
    parsed = urlparse(cleaned)
    if parsed.scheme not in {"http", "https"}:
        raise ValueError(f"Unsupported URL scheme '{parsed.scheme}'. Use http:// or https://.")
    hostname = (parsed.hostname or "").lower()
    if hostname not in ALLOWED_LOCAL_HOSTS:
        raise ValueError(
            f"Privacy policy violation: '{hostname}' is not a localhost address. "
            f"NovaMind only connects to local endpoints ({', '.join(sorted(ALLOWED_LOCAL_HOSTS))})."
        )
    return cleaned
