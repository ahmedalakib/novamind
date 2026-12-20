"""NovaMind dark crimson design system and QSS theme."""

from __future__ import annotations

FONT_STACK = '"Segoe UI", "Inter", system-ui, sans-serif'
MONO_FONT_STACK = '"Cascadia Code", "Consolas", "Courier New", monospace'

COLORS = {
    "bg_canvas": "#0B0B0E",
    "bg_sidebar": "#101015",
    "bg_surface": "#15151B",
    "bg_surface_elevated": "#1C1C24",
    "bg_hover": "#22222C",
    "bg_input": "#14141A",
    "bg_user_bubble": "#241317",
    "bg_ai_bubble": "#121218",
    "border_subtle": "#24242F",
    "border_strong": "#323242",
    "border_crimson": "#6B1220",
    "text_primary": "#F5F5F7",
    "text_secondary": "#C6C6D0",
    "text_muted": "#92929C",
    "crimson": "#E31B32",
    "crimson_bright": "#FF334F",
    "crimson_dark": "#A80F24",
    "crimson_soft": "#2A1016",
    "success": "#10B981",
    "success_bg": "#0C261F",
    "warning": "#F59E0B",
    "warning_bg": "#2A1F0C",
    "error": "#FF4D63",
    "error_bg": "#2C1016",
}

APP_STYLESHEET = f"""
* {{
    font-family: {FONT_STACK};
    color: {COLORS["text_primary"]};
    outline: none;
}}

QMainWindow, QWidget#RootWindow {{
    background-color: {COLORS["bg_canvas"]};
}}

/* Sidebar */
QWidget#Sidebar {{
    background-color: {COLORS["bg_sidebar"]};
    border-right: 1px solid {COLORS["border_subtle"]};
}}

QLabel#BrandTitle {{
    font-size: 18px;
    font-weight: 700;
    letter-spacing: 0.4px;
    color: {COLORS["text_primary"]};
}}

QLabel#BrandSubtitle {{
    font-size: 11px;
    color: {COLORS["text_muted"]};
}}

QLabel#SectionLabel {{
    font-size: 10px;
    font-weight: 700;
    color: {COLORS["text_muted"]};
    letter-spacing: 1px;
    padding: 4px 6px 2px 6px;
}}

QPushButton#PrimaryButton {{
    background-color: {COLORS["crimson"]};
    color: #FFFFFF;
    border: 1px solid #FF334F;
    border-radius: 10px;
    padding: 10px 14px;
    font-size: 13px;
    font-weight: 600;
    text-align: center;
}}

QPushButton#PrimaryButton:hover {{
    background-color: {COLORS["crimson_bright"]};
}}

QPushButton#PrimaryButton:pressed {{
    background-color: {COLORS["crimson_dark"]};
}}

QPushButton#PrimaryButton:disabled {{
    background-color: #2A161A;
    border-color: #3D1F25;
    color: #8A6E74;
}}

QPushButton#NavButton {{
    background-color: transparent;
    color: {COLORS["text_secondary"]};
    border: 1px solid transparent;
    border-radius: 9px;
    padding: 8px 11px;
    font-size: 13px;
    font-weight: 500;
    text-align: left;
}}

QPushButton#NavButton:hover {{
    background-color: {COLORS["bg_surface_elevated"]};
    color: {COLORS["text_primary"]};
}}

QPushButton#NavButton[active="true"] {{
    background-color: {COLORS["crimson_soft"]};
    border: 1px solid {COLORS["border_crimson"]};
    color: {COLORS["text_primary"]};
    font-weight: 600;
}}

/* Conversation items */
QFrame#ConvItem {{
    background-color: transparent;
    border: 1px solid transparent;
    border-radius: 8px;
}}

QFrame#ConvItem:hover {{
    background-color: {COLORS["bg_surface"]};
}}

QFrame#ConvItem[selected="true"] {{
    background-color: {COLORS["bg_surface_elevated"]};
    border: 1px solid {COLORS["border_strong"]};
}}

QPushButton#ConvTitleBtn {{
    background-color: transparent;
    border: none;
    text-align: left;
    padding: 7px 4px 7px 10px;
    font-size: 12.5px;
    color: {COLORS["text_muted"]};
}}

QFrame#ConvItem[selected="true"] QPushButton#ConvTitleBtn {{
    color: {COLORS["text_primary"]};
    font-weight: 600;
}}

QPushButton#ConvDeleteBtn {{
    background-color: transparent;
    border: none;
    border-radius: 6px;
    color: {COLORS["text_muted"]};
    font-size: 13px;
}}

QPushButton#ConvDeleteBtn:hover {{
    background-color: {COLORS["error_bg"]};
    color: {COLORS["error"]};
}}

/* Top Navigation Header */
QWidget#HeaderBar {{
    background-color: {COLORS["bg_canvas"]};
    border-bottom: 1px solid {COLORS["border_subtle"]};
}}

QLabel#HeaderTitle {{
    font-size: 14px;
    font-weight: 600;
    color: {COLORS["text_primary"]};
}}

QComboBox#TopModelCombo {{
    background-color: {COLORS["bg_surface"]};
    border: 1px solid {COLORS["border_subtle"]};
    border-radius: 8px;
    padding: 5px 10px;
    font-size: 12px;
    font-weight: 600;
    color: {COLORS["text_primary"]};
    min-width: 125px;
}}

QComboBox#TopModelCombo:hover {{
    border-color: {COLORS["border_crimson"]};
}}

QPushButton#IconButton {{
    background-color: {COLORS["bg_surface"]};
    border: 1px solid {COLORS["border_subtle"]};
    border-radius: 8px;
    color: {COLORS["text_secondary"]};
    font-size: 14px;
    padding: 5px 10px;
}}

QPushButton#IconButton:hover {{
    background-color: {COLORS["bg_hover"]};
    border-color: {COLORS["border_strong"]};
    color: {COLORS["text_primary"]};
}}

QPushButton#StatusBadge {{
    border-radius: 13px;
    padding: 5px 12px;
    font-size: 12px;
    font-weight: 600;
    border: 1px solid {COLORS["border_subtle"]};
    background-color: {COLORS["bg_surface"]};
    color: {COLORS["text_muted"]};
}}

QPushButton#StatusBadge[state="ok"] {{
    background-color: {COLORS["success_bg"]};
    border: 1px solid #184E3C;
    color: {COLORS["success"]};
}}

QPushButton#StatusBadge[state="warn"] {{
    background-color: {COLORS["warning_bg"]};
    border: 1px solid #593E12;
    color: {COLORS["warning"]};
}}

QPushButton#StatusBadge[state="error"] {{
    background-color: {COLORS["error_bg"]};
    border: 1px solid {COLORS["border_crimson"]};
    color: {COLORS["error"]};
}}

/* Scroll areas */
QScrollArea {{
    background-color: transparent;
    border: none;
}}

QScrollArea > QWidget > QWidget {{
    background-color: transparent;
}}

QScrollBar:vertical {{
    background: transparent;
    width: 7px;
    margin: 2px 1px;
}}

QScrollBar::handle:vertical {{
    background: #2C2C3A;
    border-radius: 3px;
    min-height: 28px;
}}

QScrollBar::handle:vertical:hover {{
    background: {COLORS["crimson"]};
}}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical,
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{
    background: transparent;
    height: 0px;
}}

/* Welcome Dashboard */
QLabel#WelcomeTitle {{
    font-size: 32px;
    font-weight: 700;
    letter-spacing: -0.4px;
    color: {COLORS["text_primary"]};
}}

QLabel#WelcomeTagline {{
    font-size: 15px;
    color: {COLORS["text_muted"]};
}}

QPushButton#SuggestionChip {{
    background-color: {COLORS["bg_surface"]};
    border: 1px solid {COLORS["border_subtle"]};
    border-radius: 12px;
    padding: 13px 15px;
    font-size: 13px;
    color: {COLORS["text_secondary"]};
    text-align: left;
}}

QPushButton#SuggestionChip:hover {{
    background-color: {COLORS["bg_surface_elevated"]};
    border: 1px solid {COLORS["border_crimson"]};
    color: {COLORS["text_primary"]};
}}

/* Message Bubbles */
QFrame#UserBubble {{
    background-color: {COLORS["bg_user_bubble"]};
    border: 1px solid {COLORS["border_crimson"]};
    border-radius: 15px;
}}

QFrame#AiBubble {{
    background-color: {COLORS["bg_ai_bubble"]};
    border: 1px solid {COLORS["border_subtle"]};
    border-radius: 15px;
}}

QLabel#BubbleRole {{
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 0.3px;
    color: {COLORS["text_muted"]};
}}

QLabel#BubbleRoleUser {{
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 0.3px;
    color: #FF7A8C;
}}

QLabel#BubbleContent {{
    font-size: 14px;
    color: {COLORS["text_primary"]};
}}

QPushButton#BubbleAction {{
    background-color: transparent;
    border: 1px solid transparent;
    border-radius: 6px;
    color: {COLORS["text_muted"]};
    font-size: 11px;
    font-weight: 500;
    padding: 3px 8px;
}}

QPushButton#BubbleAction:hover {{
    background-color: {COLORS["bg_hover"]};
    border-color: {COLORS["border_subtle"]};
    color: {COLORS["text_primary"]};
}}

QLabel#ThinkingText {{
    font-size: 12px;
    color: {COLORS["text_muted"]};
    background-color: #0E0E13;
    border: 1px solid {COLORS["border_subtle"]};
    border-left: 2px solid {COLORS["crimson"]};
    border-radius: 6px;
    padding: 8px 10px;
}}

/* Code Block */
QFrame#CodeBlockFrame {{
    background-color: #09090C;
    border: 1px solid {COLORS["border_subtle"]};
    border-radius: 10px;
}}

QFrame#CodeBlockHeader {{
    background-color: #14141A;
    border-bottom: 1px solid {COLORS["border_subtle"]};
    border-top-left-radius: 10px;
    border-top-right-radius: 10px;
}}

QLabel#CodeLangLabel {{
    font-family: {MONO_FONT_STACK};
    font-size: 11px;
    font-weight: 600;
    color: #FF5C72;
}}

QLabel#CodeBodyLabel {{
    font-family: {MONO_FONT_STACK};
    font-size: 12.5px;
    color: #ECECF2;
    padding: 10px 12px;
}}

/* Error Banner */
QFrame#ErrorBanner {{
    background-color: {COLORS["error_bg"]};
    border: 1px solid {COLORS["border_crimson"]};
    border-radius: 10px;
}}

QLabel#ErrorText {{
    color: #FF8A99;
    font-size: 13px;
}}

QPushButton#ErrorDismiss {{
    background-color: transparent;
    border: none;
    color: #FF8A99;
    font-size: 13px;
    font-weight: 600;
    padding: 2px 6px;
}}

/* Composer */
QFrame#ComposerCard {{
    background-color: {COLORS["bg_input"]};
    border: 1px solid {COLORS["border_subtle"]};
    border-radius: 16px;
}}

QFrame#ComposerCard[focused="true"] {{
    border: 1px solid {COLORS["crimson"]};
}}

QPlainTextEdit#ComposerInput {{
    background-color: transparent;
    border: none;
    font-size: 14px;
    color: {COLORS["text_primary"]};
    selection-background-color: {COLORS["crimson"]};
    padding: 2px 4px;
}}

QFrame#AttachmentChip {{
    background-color: {COLORS["crimson_soft"]};
    border: 1px solid {COLORS["border_crimson"]};
    border-radius: 8px;
}}

QLabel#AttachmentLabel {{
    font-size: 12px;
    color: #FF9AA8;
    font-weight: 500;
}}

QPushButton#AttachButton {{
    background-color: transparent;
    border: 1px solid {COLORS["border_subtle"]};
    border-radius: 9px;
    color: {COLORS["text_muted"]};
    font-size: 14px;
    padding: 0px 10px;
}}

QPushButton#AttachButton:hover {{
    background-color: {COLORS["bg_hover"]};
    border-color: {COLORS["border_crimson"]};
    color: {COLORS["text_primary"]};
}}

QPushButton#SendButton {{
    background-color: {COLORS["crimson"]};
    color: #FFFFFF;
    border: none;
    border-radius: 10px;
    padding: 8px 16px;
    font-size: 13px;
    font-weight: 600;
}}

QPushButton#SendButton:hover {{
    background-color: {COLORS["crimson_bright"]};
}}

QPushButton#StopButton {{
    background-color: {COLORS["error_bg"]};
    border: 1px solid {COLORS["crimson"]};
    color: #FF8A99;
    border-radius: 10px;
    padding: 8px 16px;
    font-size: 13px;
    font-weight: 600;
}}

QPushButton#StopButton:hover {{
    background-color: #3D161E;
}}

/* Cards & Subpages */
QFrame#PageCard {{
    background-color: {COLORS["bg_surface"]};
    border: 1px solid {COLORS["border_subtle"]};
    border-radius: 14px;
}}

QLabel#PageTitle {{
    font-size: 24px;
    font-weight: 700;
    color: {COLORS["text_primary"]};
}}

QLabel#CardTitle {{
    font-size: 14px;
    font-weight: 600;
    color: {COLORS["text_primary"]};
}}

QLabel#FieldLabel {{
    font-size: 12px;
    font-weight: 600;
    color: {COLORS["text_secondary"]};
}}

QLabel#HintLabel {{
    font-size: 12.5px;
    color: {COLORS["text_muted"]};
}}

QLineEdit, QComboBox, QPlainTextEdit#SettingsPrompt {{
    background-color: {COLORS["bg_canvas"]};
    border: 1px solid {COLORS["border_subtle"]};
    border-radius: 9px;
    padding: 8px 11px;
    font-size: 13px;
    color: {COLORS["text_primary"]};
}}

QLineEdit:focus, QComboBox:focus, QPlainTextEdit#SettingsPrompt:focus {{
    border: 1px solid {COLORS["crimson"]};
}}

QComboBox::drop-down {{
    border: none;
    padding-right: 8px;
}}

QComboBox QAbstractItemView {{
    background-color: {COLORS["bg_surface"]};
    border: 1px solid {COLORS["border_strong"]};
    selection-background-color: {COLORS["crimson_soft"]};
    color: {COLORS["text_primary"]};
}}

QCheckBox {{
    font-size: 13px;
    color: {COLORS["text_primary"]};
    spacing: 8px;
}}

QPushButton#SecondaryButton {{
    background-color: {COLORS["bg_surface_elevated"]};
    border: 1px solid {COLORS["border_subtle"]};
    border-radius: 9px;
    padding: 7px 14px;
    font-size: 12.5px;
    font-weight: 500;
    color: {COLORS["text_primary"]};
}}

QPushButton#SecondaryButton:hover {{
    background-color: {COLORS["bg_hover"]};
    border-color: {COLORS["border_crimson"]};
}}

QPushButton#DangerGhostButton {{
    background-color: transparent;
    border: 1px solid transparent;
    border-radius: 7px;
    padding: 4px 8px;
    font-size: 12px;
    color: {COLORS["text_muted"]};
}}

QPushButton#DangerGhostButton:hover {{
    background-color: {COLORS["error_bg"]};
    border-color: {COLORS["border_crimson"]};
    color: {COLORS["error"]};
}}

QSlider::groove:horizontal {{
    height: 4px;
    background: #2C2C3A;
    border-radius: 2px;
}}

QSlider::sub-page:horizontal {{
    background: {COLORS["crimson"]};
    border-radius: 2px;
}}

QSlider::handle:horizontal {{
    background: #F5F5F7;
    width: 14px;
    height: 14px;
    margin: -5px 0;
    border-radius: 7px;
}}
"""
