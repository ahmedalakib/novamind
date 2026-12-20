"""Lightweight Markdown & syntax-highlighted code renderer for PySide6.

Zero external dependencies: converts common Markdown prose into clean Qt rich HTML
and renders fenced code blocks with language badges, crimson/slate syntax colors,
and one-click copy buttons.
"""

from __future__ import annotations

import html
import re

from PySide6.QtCore import Qt
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

_FENCE_RE = re.compile(r"```([A-Za-z0-9_+#.-]*)\n?(.*?)```", re.DOTALL)
_INLINE_CODE_RE = re.compile(r"`([^`\n]+)`")
_BOLD_RE = re.compile(r"\*\*(.+?)\*\*")
_ITALIC_RE = re.compile(r"(?<!\*)\*([^*\n]+)\*(?!\*)")

# Lightweight syntax token patterns for common languages.
_TOKEN_RE = re.compile(
    r"(?P<comment>#[^\n]*|//[^\n]*)"
    r"|(?P<string>\"\"\"[\s\S]*?\"\"\"|'''[\s\S]*?'''|\"(?:\\.|[^\"\\])*\"|'(?:\\.|[^'\\])*')"
    r"|(?P<keyword>\b(?:def|class|return|import|from|as|if|elif|else|for|while|try|except|finally|with|async|await|lambda|yield|pass|break|continue|True|False|None|and|or|not|in|is|function|const|let|var|export|new|SELECT|FROM|WHERE|INSERT|UPDATE|DELETE|CREATE|TABLE)\b)"
    r"|(?P<number>\b\d+(?:\.\d+)?\b)"
)


def split_markdown_blocks(text: str) -> list[tuple[str, str, str]]:
    """Split text into ('text', '', content) and ('code', lang, code) segments."""
    segments: list[tuple[str, str, str]] = []
    pos = 0
    for match in _FENCE_RE.finditer(text):
        if match.start() > pos:
            prose = text[pos : match.start()].strip("\n")
            if prose.strip():
                segments.append(("text", "", prose))
        lang = (match.group(1) or "code").strip().lower()
        code = match.group(2).rstrip("\n")
        segments.append(("code", lang, code))
        pos = match.end()

    if pos < len(text):
        tail = text[pos:].strip("\n")
        if tail.strip():
            segments.append(("text", "", tail))

    if not segments and text:
        segments.append(("text", "", text))
    return segments


def markdown_prose_to_html(text: str) -> str:
    """Convert basic Markdown prose (headings, lists, bold, italic, inline code) to HTML."""
    out_lines: list[str] = []
    in_list = False
    for raw_line in text.splitlines():
        line = raw_line.rstrip()
        stripped = line.strip()

        if not stripped:
            if in_list:
                out_lines.append("</ul>")
                in_list = False
            out_lines.append("<div style='height:6px;'></div>")
            continue

        if stripped.startswith("### "):
            if in_list:
                out_lines.append("</ul>")
                in_list = False
            out_lines.append(
                f"<div style='font-size:14.5px;font-weight:700;color:#F5F5F7;margin-top:6px;margin-bottom:3px;'>"
                f"{_format_inline(stripped[4:])}</div>"
            )
            continue
        if stripped.startswith("## "):
            if in_list:
                out_lines.append("</ul>")
                in_list = False
            out_lines.append(
                f"<div style='font-size:16px;font-weight:700;color:#F5F5F7;margin-top:8px;margin-bottom:4px;'>"
                f"{_format_inline(stripped[3:])}</div>"
            )
            continue
        if stripped.startswith("# "):
            if in_list:
                out_lines.append("</ul>")
                in_list = False
            out_lines.append(
                f"<div style='font-size:18px;font-weight:700;color:#FFFFFF;margin-top:8px;margin-bottom:4px;'>"
                f"{_format_inline(stripped[2:])}</div>"
            )
            continue

        if stripped.startswith("- ") or stripped.startswith("* "):
            if not in_list:
                out_lines.append("<ul style='margin-top:2px;margin-bottom:4px;margin-left:18px;'>")
                in_list = True
            out_lines.append(
                f"<li style='margin-bottom:2px;'>{_format_inline(stripped[2:])}</li>"
            )
            continue

        if stripped.startswith("> "):
            if in_list:
                out_lines.append("</ul>")
                in_list = False
            out_lines.append(
                f"<div style='border-left:3px solid #E31B32;padding-left:10px;color:#C6C6D0;margin:4px 0;'>"
                f"{_format_inline(stripped[2:])}</div>"
            )
            continue

        if in_list:
            out_lines.append("</ul>")
            in_list = False
        out_lines.append(f"<div style='margin-bottom:3px;'>{_format_inline(line)}</div>")

    if in_list:
        out_lines.append("</ul>")
    return "".join(out_lines)


def _format_inline(text: str) -> str:
    escaped = html.escape(text)
    escaped = _INLINE_CODE_RE.sub(
        r"<code style='background-color:#1E1E28;color:#FF7A8C;padding:1px 4px;font-family:Cascadia Code,Consolas,monospace;font-size:12.5px;'>\1</code>",
        escaped,
    )
    escaped = _BOLD_RE.sub(r"<b style='color:#FFFFFF;'>\1</b>", escaped)
    escaped = _ITALIC_RE.sub(r"<i>\1</i>", escaped)
    return escaped


def highlight_code_html(code: str) -> str:
    """Apply lightweight syntax highlighting colors to a code string."""
    parts: list[str] = []
    last = 0
    for match in _TOKEN_RE.finditer(code):
        if match.start() > last:
            parts.append(html.escape(code[last : match.start()]))
        token = html.escape(match.group(0))
        if match.group("comment"):
            parts.append(f"<span style='color:#6E7382;font-style:italic;'>{token}</span>")
        elif match.group("string"):
            parts.append(f"<span style='color:#86EFAC;'>{token}</span>")
        elif match.group("keyword"):
            parts.append(f"<span style='color:#FF5C72;font-weight:600;'>{token}</span>")
        elif match.group("number"):
            parts.append(f"<span style='color:#93C5FD;'>{token}</span>")
        last = match.end()
    if last < len(code):
        parts.append(html.escape(code[last:]))
    return "".join(parts).replace("\n", "<br>").replace("  ", "&nbsp;&nbsp;")


class CodeBlockWidget(QFrame):
    """Fenced code block card with language tag and Copy button."""

    def __init__(self, language: str, code: str, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("CodeBlockFrame")
        self._code = code

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        header = QFrame()
        header.setObjectName("CodeBlockHeader")
        h_layout = QHBoxLayout(header)
        h_layout.setContentsMargins(12, 6, 8, 6)

        lang_lbl = QLabel(language or "code")
        lang_lbl.setObjectName("CodeLangLabel")
        h_layout.addWidget(lang_lbl)
        h_layout.addStretch()

        self.copy_btn = QPushButton("Copy code")
        self.copy_btn.setObjectName("BubbleAction")
        self.copy_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.copy_btn.clicked.connect(self._copy)
        h_layout.addWidget(self.copy_btn)
        layout.addWidget(header)

        body = QLabel()
        body.setObjectName("CodeBodyLabel")
        body.setTextFormat(Qt.TextFormat.RichText)
        body.setText(highlight_code_html(code))
        body.setWordWrap(False)
        body.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        layout.addWidget(body)

    def _copy(self) -> None:
        clipboard = QGuiApplication.clipboard()
        if clipboard is not None:
            clipboard.setText(self._code)
        self.copy_btn.setText("Copied")


class MarkdownMessageBody(QWidget):
    """Renders Markdown prose and syntax-highlighted code blocks inside a bubble."""

    def __init__(self, text: str = "", parent=None) -> None:
        super().__init__(parent)
        self._layout = QVBoxLayout(self)
        self._layout.setContentsMargins(0, 0, 0, 0)
        self._layout.setSpacing(8)
        self._plain_label: QLabel | None = None
        if text:
            self.set_markdown(text)

    def set_plain_stream_text(self, text: str) -> None:
        """Fast lightweight update while streaming tokens."""
        if self._plain_label is None:
            self._clear()
            lbl = QLabel()
            lbl.setObjectName("BubbleContent")
            lbl.setWordWrap(True)
            lbl.setTextFormat(Qt.TextFormat.PlainText)
            lbl.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            self._plain_label = lbl
            self._layout.addWidget(lbl)
        self._plain_label.setText(text)

    def set_markdown(self, text: str) -> None:
        self._clear()
        self._plain_label = None
        for kind, lang, content in split_markdown_blocks(text):
            if kind == "code":
                self._layout.addWidget(CodeBlockWidget(lang, content))
            else:
                lbl = QLabel()
                lbl.setObjectName("BubbleContent")
                lbl.setWordWrap(True)
                lbl.setTextFormat(Qt.TextFormat.RichText)
                lbl.setText(markdown_prose_to_html(content))
                lbl.setTextInteractionFlags(
                    Qt.TextInteractionFlag.TextSelectableByMouse
                    | Qt.TextInteractionFlag.LinksAccessibleByMouse
                )
                self._layout.addWidget(lbl)

    def _clear(self) -> None:
        while self._layout.count():
            item = self._layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()
