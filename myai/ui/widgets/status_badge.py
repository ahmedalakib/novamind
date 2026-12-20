"""Live Ollama and model status badge widget."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QPushButton


class StatusBadge(QPushButton):
    """Clickable status pill showing local Ollama connectivity and model state."""

    def __init__(self, parent=None) -> None:
        super().__init__("●  Checking Ollama...", parent)
        self.setObjectName("StatusBadge")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip("Click to refresh local Ollama connection status")
        self.set_state("checking", "Checking Ollama...")

    def set_state(self, state: str, label: str, tooltip: str = "") -> None:
        self.setProperty("state", state)
        self.setText(f"●  {label}")
        if tooltip:
            self.setToolTip(tooltip)
        self.style().unpolish(self)
        self.style().polish(self)
