"""Reusable NovaMind logo rendering widget."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QLabel

from myai.config import BRANDING_DIR


class NovaMindLogo(QLabel):
    """Crisp rasterized NovaMind emblem at any square size."""

    def __init__(self, size: int = 40, parent=None) -> None:
        super().__init__(parent)
        self.setFixedSize(size, size)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)

        source_name = "novamind_logo_512.png" if size >= 96 else "novamind_logo_128.png"
        path = BRANDING_DIR / source_name
        if path.exists():
            pixmap = QPixmap(str(path)).scaled(
                size,
                size,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
            self.setPixmap(pixmap)
        else:
            self.setText("N")
            self.setStyleSheet(
                "background-color: #E31B32; color: #FFFFFF; font-weight: 700; border-radius: 10px;"
            )
