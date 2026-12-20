"""Unit tests for Windows desktop packaging helpers."""

from pathlib import Path

from myai.config import (
    APP_ICON_PATH,
    APP_NAME,
    DATA_DIR,
    DB_PATH,
    KNOWLEDGE_DIR,
    LOGS_DIR,
    MEMORY_DIR,
    SETTINGS_JSON_PATH,
)
from myai.core.ollama_manager import find_ollama_executable


def test_persistent_user_data_paths() -> None:
    assert DATA_DIR.name == APP_NAME
    assert DB_PATH.name == "conversations.db"
    assert SETTINGS_JSON_PATH.name == "settings.json"
    assert MEMORY_DIR.parent == DATA_DIR
    assert KNOWLEDGE_DIR.parent == DATA_DIR
    assert LOGS_DIR.parent == DATA_DIR
    assert APP_ICON_PATH.is_file()


def test_find_ollama_executable_returns_valid_path_if_present() -> None:
    exe = find_ollama_executable()
    if exe is not None:
        assert Path(exe).is_file()
