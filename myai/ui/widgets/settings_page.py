"""NovaMind Settings page (English-only, localhost-only, model & memory controls)."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QPushButton,
    QScrollArea,
    QSlider,
    QVBoxLayout,
    QWidget,
)

from myai.config import (
    DEFAULT_MODEL,
    DEFAULT_OLLAMA_URL,
    DEFAULT_SYSTEM_PROMPT,
    KNOWN_COMPATIBLE_MODELS,
)
from myai.ui.theme import COLORS


class SettingsPage(QWidget):
    save_requested = Signal(dict)
    test_connection_requested = Signal()

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._build_ui()

    def _build_ui(self) -> None:
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        body = QWidget()
        layout = QVBoxLayout(body)
        layout.setContentsMargins(36, 26, 36, 32)
        layout.setSpacing(18)

        title = QLabel("Settings")
        title.setObjectName("PageTitle")
        layout.addWidget(title)

        subtitle = QLabel(
            "Configure your local Ollama runtime, model preferences, and privacy safeguards."
        )
        subtitle.setObjectName("HintLabel")
        layout.addWidget(subtitle)

        # Card 1: Local Ollama Runtime
        conn_card = self._make_card("Local Model Runtime")
        conn_layout = conn_card.layout()

        conn_layout.addWidget(self._field_label("Ollama API URL (localhost only)"))
        url_row = QHBoxLayout()
        url_row.setSpacing(8)
        self.url_input = QLineEdit(DEFAULT_OLLAMA_URL)
        self.url_input.setPlaceholderText("http://localhost:11434")
        url_row.addWidget(self.url_input, 1)

        self.test_btn = QPushButton("Check Status")
        self.test_btn.setObjectName("SecondaryButton")
        self.test_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.test_btn.clicked.connect(self.test_connection_requested.emit)
        url_row.addWidget(self.test_btn)
        conn_layout.addLayout(url_row)

        conn_layout.addWidget(self._field_label("Active Model"))
        self.model_combo = QComboBox()
        self.model_combo.setEditable(True)
        for name in KNOWN_COMPATIBLE_MODELS:
            self.model_combo.addItem(name)
        conn_layout.addWidget(self.model_combo)

        hint = QLabel(
            "NovaMind never downloads models automatically. Future local models such as "
            "qwen3:8b can be selected here after you install them locally via Ollama."
        )
        hint.setObjectName("HintLabel")
        hint.setWordWrap(True)
        conn_layout.addWidget(hint)
        layout.addWidget(conn_card)

        # Card 2: Assistant Behavior
        behavior_card = self._make_card("Assistant Behavior & Memory")
        behavior_layout = behavior_card.layout()

        prompt_header = QHBoxLayout()
        prompt_header.addWidget(self._field_label("System Instructions (English)"))
        prompt_header.addStretch()
        reset_btn = QPushButton("Reset Default")
        reset_btn.setObjectName("SecondaryButton")
        reset_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        reset_btn.clicked.connect(
            lambda: self.prompt_input.setPlainText(DEFAULT_SYSTEM_PROMPT)
        )
        prompt_header.addWidget(reset_btn)
        behavior_layout.addLayout(prompt_header)

        self.prompt_input = QPlainTextEdit()
        self.prompt_input.setObjectName("SettingsPrompt")
        self.prompt_input.setFixedHeight(104)
        behavior_layout.addWidget(self.prompt_input)

        temp_row = QHBoxLayout()
        temp_row.addWidget(self._field_label("Temperature"))
        temp_row.addStretch()
        self.temp_value_label = QLabel("0.7")
        self.temp_value_label.setStyleSheet(
            f"color: {COLORS['text_primary']}; font-size: 12px; font-weight: 600;"
        )
        temp_row.addWidget(self.temp_value_label)
        behavior_layout.addLayout(temp_row)

        self.temp_slider = QSlider(Qt.Orientation.Horizontal)
        self.temp_slider.setRange(0, 15)
        self.temp_slider.setValue(7)
        self.temp_slider.valueChanged.connect(
            lambda v: self.temp_value_label.setText(f"{v / 10:.1f}")
        )
        behavior_layout.addWidget(self.temp_slider)

        self.memory_checkbox = QCheckBox(
            "Include curated Personal Memory items in assistant context (separate from model weights)"
        )
        self.memory_checkbox.setChecked(True)
        behavior_layout.addWidget(self.memory_checkbox)

        self.think_checkbox = QCheckBox(
            "Enable Qwen3 Reasoning Mode (slower, shows collapsible reasoning steps)"
        )
        self.think_checkbox.setChecked(False)
        behavior_layout.addWidget(self.think_checkbox)
        layout.addWidget(behavior_card)

        # Card 3: Privacy Guarantee
        privacy_card = self._make_card("Privacy & Local Isolation")
        privacy_layout = privacy_card.layout()
        privacy_info = QLabel(
            "•  Zero cloud inference — all model computation runs locally through Ollama.\n"
            "•  Zero telemetry, zero analytics, and zero external uploads.\n"
            "•  Backend API binds strictly to 127.0.0.1 and rejects non-local hosts.\n"
            "•  Conversations, memory, and knowledge records remain in data/novamind.db."
        )
        privacy_info.setStyleSheet(
            f"color: {COLORS['text_secondary']}; font-size: 13px; line-height: 1.5;"
        )
        privacy_info.setWordWrap(True)
        privacy_layout.addWidget(privacy_info)
        layout.addWidget(privacy_card)

        save_row = QHBoxLayout()
        self.feedback_label = QLabel("")
        self.feedback_label.setStyleSheet(f"color: {COLORS['success']}; font-size: 13px;")
        save_row.addWidget(self.feedback_label, 1)

        self.save_btn = QPushButton("Save Settings")
        self.save_btn.setObjectName("PrimaryButton")
        self.save_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.save_btn.setFixedWidth(156)
        self.save_btn.clicked.connect(self._emit_save)
        save_row.addWidget(self.save_btn)
        layout.addLayout(save_row)

        layout.addStretch(1)
        scroll.setWidget(body)
        outer.addWidget(scroll)

    def _make_card(self, title: str) -> QFrame:
        card = QFrame()
        card.setObjectName("PageCard")
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(20, 18, 20, 18)
        card_layout.setSpacing(10)
        heading = QLabel(title)
        heading.setObjectName("CardTitle")
        card_layout.addWidget(heading)
        return card

    def _field_label(self, text: str) -> QLabel:
        lbl = QLabel(text)
        lbl.setObjectName("FieldLabel")
        return lbl

    def load_settings(self, settings: dict) -> None:
        self.url_input.setText(settings.get("ollama_url", DEFAULT_OLLAMA_URL))
        model = settings.get("model", DEFAULT_MODEL)
        idx = self.model_combo.findText(model)
        if idx >= 0:
            self.model_combo.setCurrentIndex(idx)
        else:
            self.model_combo.setCurrentText(model)
        self.prompt_input.setPlainText(settings.get("system_prompt", DEFAULT_SYSTEM_PROMPT))
        temp = float(settings.get("temperature", 0.7))
        self.temp_slider.setValue(max(0, min(15, round(temp * 10))))
        self.think_checkbox.setChecked(bool(settings.get("think_mode", False)))
        self.memory_checkbox.setChecked(bool(settings.get("use_memory", True)))

    def update_available_models(self, model_names: list[str]) -> None:
        current = self.model_combo.currentText().strip() or DEFAULT_MODEL
        self.model_combo.clear()
        seen: set[str] = set()
        for name in [*model_names, *KNOWN_COMPATIBLE_MODELS, current]:
            if name and name not in seen:
                self.model_combo.addItem(name)
                seen.add(name)
        self.model_combo.setCurrentText(current)

    def show_feedback(self, message: str, *, is_error: bool = False) -> None:
        color = COLORS["error"] if is_error else COLORS["success"]
        self.feedback_label.setStyleSheet(f"color: {color}; font-size: 13px;")
        self.feedback_label.setText(message)

    def _emit_save(self) -> None:
        payload = {
            "ollama_url": self.url_input.text().strip(),
            "model": self.model_combo.currentText().strip() or DEFAULT_MODEL,
            "system_prompt": self.prompt_input.toPlainText().strip(),
            "temperature": round(self.temp_slider.value() / 10.0, 1),
            "think_mode": self.think_checkbox.isChecked(),
            "use_memory": self.memory_checkbox.isChecked(),
        }
        self.save_requested.emit(payload)
