"""Modern message composer with auto-grow, local file attachment, and Send/Stop controls."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QKeyEvent
from PySide6.QtWidgets import (
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from myai.services.file_service import SUPPORTED_EXTENSIONS, read_local_attachment


class _ComposerTextEdit(QPlainTextEdit):
    submit_requested = Signal()
    focus_changed = Signal(bool)

    def keyPressEvent(self, event: QKeyEvent) -> None:
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            if event.modifiers() & Qt.KeyboardModifier.ShiftModifier:
                super().keyPressEvent(event)
                return
            event.accept()
            self.submit_requested.emit()
            return
        super().keyPressEvent(event)

    def focusInEvent(self, event) -> None:
        self.focus_changed.emit(True)
        super().focusInEvent(event)

    def focusOutEvent(self, event) -> None:
        self.focus_changed.emit(False)
        super().focusOutEvent(event)


class InputBar(QWidget):
    send_requested = Signal(str, object)  # (prompt_text, (filename, content) | None)
    stop_requested = Signal()
    attachment_error = Signal(str)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._busy = False
        self._attachment: tuple[str, str] | None = None
        self._build_ui()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(28, 6, 28, 18)
        root.setSpacing(6)

        self.card = QFrame()
        self.card.setObjectName("ComposerCard")
        self.card.setProperty("focused", "false")

        card_outer = QVBoxLayout(self.card)
        card_outer.setContentsMargins(12, 8, 10, 10)
        card_outer.setSpacing(6)

        # Removable attachment chip row
        self.chip_row = QFrame()
        self.chip_row.setObjectName("AttachmentChip")
        chip_layout = QHBoxLayout(self.chip_row)
        chip_layout.setContentsMargins(10, 4, 6, 4)
        chip_layout.setSpacing(8)
        self.chip_label = QLabel("")
        self.chip_label.setObjectName("AttachmentLabel")
        chip_layout.addWidget(self.chip_label)
        remove_btn = QPushButton("x")
        remove_btn.setObjectName("ConvDeleteBtn")
        remove_btn.setFixedSize(20, 20)
        remove_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        remove_btn.clicked.connect(self.clear_attachment)
        chip_layout.addWidget(remove_btn)
        chip_wrap = QHBoxLayout()
        chip_wrap.addWidget(self.chip_row, 0)
        chip_wrap.addStretch(1)
        card_outer.addLayout(chip_wrap)
        self.chip_row.setVisible(False)

        # Main input row
        input_row = QHBoxLayout()
        input_row.setSpacing(8)

        self.attach_btn = QPushButton("Attach")
        self.attach_btn.setObjectName("AttachButton")
        self.attach_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.attach_btn.setFixedHeight(36)
        self.attach_btn.setToolTip("Attach a local text or code file (stays on your PC)")
        self.attach_btn.clicked.connect(self._choose_attachment)
        input_row.addWidget(self.attach_btn, 0, Qt.AlignmentFlag.AlignBottom)

        self.input = _ComposerTextEdit()
        self.input.setObjectName("ComposerInput")
        self.input.setPlaceholderText("Message NovaMind...  (Shift+Enter for new line)")
        self.input.setFixedHeight(42)
        self.input.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.input.submit_requested.connect(self._on_submit)
        self.input.focus_changed.connect(self._on_focus_changed)
        self.input.textChanged.connect(self._adjust_height)
        input_row.addWidget(self.input, 1)

        self.action_btn = QPushButton("Send")
        self.action_btn.setObjectName("SendButton")
        self.action_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.action_btn.setFixedHeight(36)
        self.action_btn.setMinimumWidth(82)
        self.action_btn.clicked.connect(self._on_action_clicked)
        input_row.addWidget(self.action_btn, 0, Qt.AlignmentFlag.AlignBottom)

        card_outer.addLayout(input_row)
        root.addWidget(self.card)

    def _choose_attachment(self) -> None:
        exts = " ".join(f"*{e}" for e in sorted(SUPPORTED_EXTENSIONS))
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Attach Local File",
            "",
            f"Supported Files ({exts});;All Files (*.*)",
        )
        if not path:
            return
        try:
            name, content = read_local_attachment(path)
        except Exception as exc:
            self.attachment_error.emit(str(exc))
            return
        self._attachment = (name, content)
        kb = max(1, len(content) // 1024)
        self.chip_label.setText(f"Attached: {name} ({kb} KB, local)")
        self.chip_row.setVisible(True)

    def clear_attachment(self) -> None:
        self._attachment = None
        self.chip_row.setVisible(False)
        self.chip_label.setText("")

    def _on_focus_changed(self, focused: bool) -> None:
        self.card.setProperty("focused", "true" if focused else "false")
        self.card.style().unpolish(self.card)
        self.card.style().polish(self.card)

    def _adjust_height(self) -> None:
        doc_lines = max(1, self.input.document().blockCount())
        target = min(140, max(42, 22 + doc_lines * 21))
        self.input.setFixedHeight(target)

    def _on_action_clicked(self) -> None:
        if self._busy:
            self.stop_requested.emit()
        else:
            self._on_submit()

    def _on_submit(self) -> None:
        if self._busy:
            return
        text = self.input.toPlainText().strip()
        if not text:
            return
        attachment = self._attachment
        self.input.clear()
        self.clear_attachment()
        self.send_requested.emit(text, attachment)

    def set_busy(self, busy: bool) -> None:
        self._busy = busy
        self.attach_btn.setEnabled(not busy)
        if busy:
            self.action_btn.setObjectName("StopButton")
            self.action_btn.setText("Stop")
        else:
            self.action_btn.setObjectName("SendButton")
            self.action_btn.setText("Send")
        self.action_btn.style().unpolish(self.action_btn)
        self.action_btn.style().polish(self.action_btn)

    def focus_input(self) -> None:
        self.input.setFocus()
