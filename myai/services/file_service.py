"""Safe local file attachment reader for NovaMind (zero cloud upload)."""

from __future__ import annotations

from pathlib import Path

MAX_ATTACHMENT_BYTES = 100_000  # 100 KB safe cap for local 4B context efficiency

SUPPORTED_EXTENSIONS = frozenset(
    {
        ".txt",
        ".md",
        ".py",
        ".js",
        ".ts",
        ".json",
        ".csv",
        ".yaml",
        ".yml",
        ".toml",
        ".ini",
        ".log",
        ".html",
        ".css",
        ".sql",
        ".xml",
    }
)


def read_local_attachment(file_path: str | Path) -> tuple[str, str]:
    """Read a local UTF-8 text/code file safely and return (filename, content).

    Raises:
        ValueError: If file type is unsupported or file is empty.
        FileNotFoundError: If file does not exist.
    """
    path = Path(file_path)
    if not path.is_file():
        raise FileNotFoundError(f"File not found: {path}")
    if path.suffix.lower() not in SUPPORTED_EXTENSIONS:
        raise ValueError(
            f"Unsupported file type '{path.suffix}'. Supported local text/code formats: "
            + ", ".join(sorted(SUPPORTED_EXTENSIONS))
        )
    raw = path.read_bytes()
    truncated = len(raw) > MAX_ATTACHMENT_BYTES
    text = raw[:MAX_ATTACHMENT_BYTES].decode("utf-8", errors="replace").strip()
    if not text:
        raise ValueError(f"File '{path.name}' is empty.")
    if truncated:
        text += "\n\n[Note: File content was truncated at 100 KB for local performance.]"
    return path.name, text
