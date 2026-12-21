"""Modern SaaS Web-App Theme Engine (Light Mode & Dark Mode) and Web Form Controls for PySide6."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict

from PySide6.QtCore import QEvent, QObject, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import (
    QAbstractSpinBox,
    QComboBox,
    QFrame,
    QGraphicsDropShadowEffect,
    QHBoxLayout,
    QLabel,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)


@dataclass(frozen=True)
class ThemePalette:
    """Color tokens for Light and Dark web-app themes (Tailwind Slate / Indigo / Sky)."""

    mode: str
    bg_app: str
    bg_navbar: str
    bg_card: str
    bg_card_alt: str
    bg_input: str
    bg_input_readonly: str
    bg_badge: str
    border_card: str
    border_input: str
    border_focus: str
    text_primary: str
    text_secondary: str
    text_muted: str
    accent_primary: str
    accent_hover: str
    accent_soft_bg: str
    accent_soft_border: str
    accent_soft_text: str
    canvas_bg: str
    canvas_grid: str


LIGHT_PALETTE = ThemePalette(
    mode="LIGHT",
    bg_app="#f1f5f9",
    bg_navbar="#ffffff",
    bg_card="#ffffff",
    bg_card_alt="#f8fafc",
    bg_input="#f8fafc",
    bg_input_readonly="#f1f5f9",
    bg_badge="#e2e8f0",
    border_card="#e2e8f0",
    border_input="#cbd5e1",
    border_focus="#4f46e5",
    text_primary="#0f172a",
    text_secondary="#334155",
    text_muted="#64748b",
    accent_primary="#4f46e5",
    accent_hover="#4338ca",
    accent_soft_bg="#eef2ff",
    accent_soft_border="#c7d2fe",
    accent_soft_text="#4338ca",
    canvas_bg="#f8fafc",
    canvas_grid="#e2e8f0",
)

DARK_PALETTE = ThemePalette(
    mode="DARK",
    bg_app="#0b0f19",
    bg_navbar="#111827",
    bg_card="#111827",
    bg_card_alt="#1e293b",
    bg_input="#0f172a",
    bg_input_readonly="#161f30",
    bg_badge="#1e293b",
    border_card="#1e293b",
    border_input="#334155",
    border_focus="#6366f1",
    text_primary="#f8fafc",
    text_secondary="#cbd5e1",
    text_muted="#94a3b8",
    accent_primary="#6366f1",
    accent_hover="#818cf8",
    accent_soft_bg="#1e1b4b",
    accent_soft_border="#3730a3",
    accent_soft_text="#a5b4fc",
    canvas_bg="#0f172a",
    canvas_grid="#1e293b",
)

PALETTES: Dict[str, ThemePalette] = {
    "LIGHT": LIGHT_PALETTE,
    "DARK": DARK_PALETTE,
}


def get_palette(mode: str = "LIGHT") -> ThemePalette:
    return PALETTES.get(mode.upper(), LIGHT_PALETTE)


def get_app_stylesheet(mode: str = "LIGHT") -> str:
    """Return a modern Tailwind/SaaS web-app QSS stylesheet for either LIGHT or DARK mode."""
    p = get_palette(mode)
    return f"""
    QMainWindow, QDialog {{
        background-color: {p.bg_app};
        color: {p.text_primary};
        font-family: "Segoe UI", -apple-system, BlinkMacSystemFont, Roboto, sans-serif;
        font-size: 9.5pt;
    }}
    QWidget {{
        color: {p.text_primary};
        font-family: "Segoe UI", -apple-system, BlinkMacSystemFont, Roboto, sans-serif;
        font-size: 9.5pt;
    }}
    QFrame#webCard {{
        background-color: {p.bg_card};
        border: 1px solid {p.border_card};
        border-radius: 14px;
    }}
    QFrame#subCard {{
        background-color: {p.bg_card_alt};
        border: 1px solid {p.border_card};
        border-radius: 10px;
    }}
    QFrame#navbar {{
        background-color: {p.bg_navbar};
        border: 1px solid {p.border_card};
        border-radius: 14px;
    }}
    QFrame#navbar QPushButton {{
        padding: 5px 9px;
        font-size: 8.5pt;
    }}
    QFrame#inputGroup {{
        background-color: {p.bg_input};
        border: 1px solid {p.border_input};
        border-radius: 8px;
    }}
    QFrame#inputGroup[readOnly="true"] {{
        background-color: {p.bg_input_readonly};
        border: 1px dashed {p.border_input};
    }}
    QFrame#inputGroup:focus-within {{
        border: 1.5px solid {p.border_focus};
    }}
    QLabel#cardTitle {{
        color: {p.text_primary};
        font-size: 11pt;
        font-weight: 800;
        background: transparent;
        border: none;
    }}
    QLabel#cardSubtitle {{
        color: {p.text_muted};
        font-size: 8.5pt;
        font-weight: 500;
        background: transparent;
        border: none;
    }}
    QLabel#fieldLabel {{
        color: {p.text_muted};
        font-size: 8.2pt;
        font-weight: 700;
        letter-spacing: 0.3px;
        background: transparent;
        border: none;
    }}
    QLabel#unitBadge {{
        background-color: {p.bg_badge};
        color: {p.text_secondary};
        border-radius: 5px;
        padding: 2px 7px;
        font-size: 8.1pt;
        font-weight: 700;
    }}
    QPushButton {{
        background-color: {p.accent_primary};
        color: #ffffff;
        border: none;
        border-radius: 8px;
        padding: 7px 14px;
        font-weight: 700;
        font-size: 9pt;
    }}
    QPushButton:hover {{
        background-color: {p.accent_hover};
    }}
    QPushButton#secondaryBtn {{
        background-color: {p.bg_card_alt};
        color: {p.text_primary};
        border: 1px solid {p.border_input};
        border-radius: 8px;
        padding: 6px 12px;
        font-weight: 600;
    }}
    QPushButton#secondaryBtn:hover {{
        background-color: {p.bg_badge};
    }}
    QPushButton#pillBtn {{
        background-color: {p.bg_card_alt};
        color: {p.text_secondary};
        border: 1px solid {p.border_card};
        border-radius: 14px;
        padding: 4px 10px;
        font-size: 8.2pt;
        font-weight: 700;
    }}
    QPushButton#pillBtn:hover {{
        background-color: {p.accent_soft_bg};
        color: {p.accent_soft_text};
        border-color: {p.accent_soft_border};
    }}
    QPushButton#detailsBtn {{
        background-color: {p.accent_soft_bg};
        color: {p.accent_soft_text};
        border: 1px solid {p.accent_soft_border};
        border-radius: 8px;
        padding: 7px 14px;
        font-weight: 700;
    }}
    QPushButton#detailsBtn:hover {{
        background-color: {p.accent_primary};
        color: #ffffff;
    }}
    QPushButton#segTabBtn {{
        background-color: transparent;
        color: {p.text_muted};
        border: none;
        border-radius: 8px;
        padding: 7px 14px;
        font-size: 9.2pt;
        font-weight: 700;
    }}
    QPushButton#segTabBtn[active="true"] {{
        background-color: {p.accent_primary};
        color: #ffffff;
    }}
    QPushButton#segTabBtn[active="false"]:hover {{
        background-color: {p.bg_badge};
        color: {p.text_primary};
    }}
    QDoubleSpinBox, QSpinBox, QLineEdit, QComboBox {{
        background-color: {p.bg_input};
        color: {p.text_primary};
        border: 1px solid {p.border_input};
        border-radius: 8px;
        padding: 4px 8px;
        min-height: 22px;
        font-weight: 600;
        selection-background-color: {p.accent_primary};
        selection-color: #ffffff;
    }}
    QAbstractSpinBox QLineEdit {{
        background: transparent;
        color: {p.text_primary};
        border: none;
        padding: 0px;
        margin: 0px;
    }}
    QDoubleSpinBox[embedded="true"], QSpinBox[embedded="true"] {{
        border: none;
        background: transparent;
        padding: 2px 4px;
        color: {p.text_primary};
    }}
    QDoubleSpinBox::up-button, QDoubleSpinBox::down-button,
    QSpinBox::up-button, QSpinBox::down-button {{
        width: 0px;
        height: 0px;
        border: none;
        background: transparent;
    }}
    QDoubleSpinBox:focus, QSpinBox:focus, QLineEdit:focus, QComboBox:focus {{
        border: 1.5px solid {p.border_focus};
    }}
    QDoubleSpinBox[embedded="true"]:focus, QSpinBox[embedded="true"]:focus {{
        border: none;
    }}
    QDoubleSpinBox:read-only, QSpinBox:read-only, QLineEdit:read-only {{
        background-color: {p.bg_input_readonly};
        color: {p.text_muted};
        border: 1px dashed {p.border_input};
    }}
    QDoubleSpinBox[embedded="true"]:read-only, QSpinBox[embedded="true"]:read-only {{
        background: transparent;
        color: {p.text_muted};
        border: none;
    }}
    QComboBox:disabled {{
        background-color: {p.bg_input_readonly};
        color: {p.text_muted};
        border: 1px dashed {p.border_input};
    }}
    QComboBox::drop-down {{
        border: none;
        width: 22px;
    }}
    QComboBox QAbstractItemView {{
        background-color: {p.bg_card};
        color: {p.text_primary};
        border: 1px solid {p.border_input};
        selection-background-color: {p.accent_primary};
        selection-color: #ffffff;
        outline: 0;
    }}
    QCheckBox {{
        color: {p.text_primary};
        font-weight: 600;
        font-size: 9pt;
        spacing: 8px;
        background: transparent;
    }}
    QCheckBox::indicator {{
        width: 16px;
        height: 16px;
        border-radius: 4px;
        border: 1.5px solid {p.border_input};
        background-color: {p.bg_input};
    }}
    QCheckBox::indicator:hover {{
        border-color: {p.border_focus};
    }}
    QCheckBox::indicator:checked {{
        background-color: {p.accent_primary};
        border-color: {p.accent_primary};
    }}
    QTableWidget {{
        background-color: {p.bg_card};
        color: {p.text_primary};
        border: 1px solid {p.border_card};
        border-radius: 10px;
        gridline-color: {p.border_card};
        alternate-background-color: {p.bg_card_alt};
        selection-background-color: {p.accent_soft_bg};
        selection-color: {p.text_primary};
    }}
    QHeaderView::section {{
        background-color: {p.bg_card_alt};
        color: {p.text_muted};
        font-weight: 700;
        font-size: 8.5pt;
        border: none;
        border-bottom: 1px solid {p.border_card};
        padding: 7px 10px;
    }}
    QTabWidget::pane {{
        border: 1px solid {p.border_card};
        background-color: {p.bg_card};
        border-radius: 10px;
    }}
    QTabBar::tab {{
        background-color: {p.bg_card_alt};
        color: {p.text_muted};
        padding: 8px 16px;
        border: 1px solid {p.border_card};
        border-bottom: none;
        border-top-left-radius: 8px;
        border-top-right-radius: 8px;
        margin-right: 4px;
        font-weight: 700;
    }}
    QTabBar::tab:selected {{
        background-color: {p.accent_primary};
        color: #ffffff;
    }}
    QProgressBar {{
        border: none;
        border-radius: 5px;
        text-align: center;
        background-color: {p.bg_badge};
        color: {p.text_primary};
        font-weight: 700;
        font-size: 8pt;
        min-height: 16px;
        max-height: 16px;
    }}
    QProgressBar::chunk {{
        background-color: #10b981;
        border-radius: 5px;
    }}
    QScrollArea {{
        background: transparent;
        border: none;
    }}
    QScrollBar:vertical {{
        background: transparent;
        width: 8px;
        margin: 2px;
    }}
    QScrollBar::handle:vertical {{
        background: {p.border_input};
        border-radius: 4px;
        min-height: 24px;
    }}
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
        height: 0px;
    }}
    QToolTip {{
        background-color: #0f172a;
        color: #f8fafc;
        border: 1px solid #334155;
        border-radius: 6px;
        padding: 6px 8px;
        font-size: 8.5pt;
    }}
    """


APP_STYLESHEET = get_app_stylesheet("LIGHT")


class _WheelGuardFilter(QObject):
    """Prevents unfocused spinboxes/comboboxes from stealing mouse-wheel scroll events."""

    def eventFilter(self, obj: QObject, event: QEvent) -> bool:  # noqa: N802
        if event.type() == QEvent.Type.Wheel and isinstance(obj, QWidget):
            if not obj.hasFocus():
                event.ignore()
                return True
        return super().eventFilter(obj, event)


_WHEEL_GUARD = _WheelGuardFilter()


def guard_wheel_scroll(widget: QWidget) -> None:
    """Install wheel guard so mouse-wheel scrolling only changes values when widget is clicked/focused."""
    widget.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
    widget.installEventFilter(_WHEEL_GUARD)


def apply_card_shadow(widget: QWidget, mode: str = "LIGHT") -> None:
    """Apply a subtle web-card drop shadow to a QFrame."""
    shadow = QGraphicsDropShadowEffect(widget)
    if mode.upper() == "LIGHT":
        shadow.setBlurRadius(20)
        shadow.setOffset(0, 4)
        shadow.setColor(QColor(15, 23, 42, 16))
    else:
        shadow.setBlurRadius(22)
        shadow.setOffset(0, 4)
        shadow.setColor(QColor(0, 0, 0, 90))
    widget.setGraphicsEffect(shadow)


def strip_spinbox_buttons(spin: QAbstractSpinBox) -> None:
    """Hide legacy desktop up/down spinbox arrows via QSS subcontrols (avoiding Qt 6.12 NoButtons
    1px lineEdit bug), guard wheel scroll, and allow compact web-grid sizing.
    """
    spin.setButtonSymbols(QAbstractSpinBox.ButtonSymbols.UpDownArrows)
    spin.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
    spin.setMinimumWidth(50)
    guard_wheel_scroll(spin)


def guard_combobox(combo: QComboBox, min_width: int = 85) -> None:
    """Configure a QComboBox so long items don't blow out layout width and guard wheel scroll."""
    combo.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
    combo.setMinimumContentsLength(6)
    combo.setMinimumWidth(min_width)
    guard_wheel_scroll(combo)


def make_field_box(label_text: str, control_widget: QWidget, parent: QWidget | None = None) -> QWidget:
    """Wrap an input control in a Tailwind-style vertical stack with a top uppercase label."""
    box = QWidget(parent)
    layout = QVBoxLayout(box)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.setSpacing(2)
    lbl = QLabel(label_text.upper())
    lbl.setObjectName("fieldLabel")
    lbl.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
    layout.addWidget(lbl)
    layout.addWidget(control_widget)
    return box


def make_merged_input_unit(input_widget: QWidget, unit_widget: QWidget) -> QFrame:
    """Create a Tailwind-style input field with an embedded right-side unit badge or selector."""
    container = QFrame()
    container.setObjectName("inputGroup")
    container.setMinimumWidth(115)
    is_ro = isinstance(input_widget, QAbstractSpinBox) and input_widget.isReadOnly()
    container.setProperty("readOnly", "true" if is_ro else "false")
    row = QHBoxLayout(container)
    row.setContentsMargins(6, 1, 6, 1)
    row.setSpacing(4)
    input_widget.setProperty("embedded", "true")
    input_widget.setProperty("_parentGroup", container)
    row.addWidget(input_widget, 1)
    row.addWidget(unit_widget)
    return container


def set_spin_readonly(spin: QAbstractSpinBox, readonly: bool) -> None:
    """Set read-only state on a spinbox and update its parent inputGroup visual cue."""
    spin.setReadOnly(readonly)
    parent_group = spin.property("_parentGroup")
    if isinstance(parent_group, QFrame):
        parent_group.setProperty("readOnly", "true" if readonly else "false")
        parent_group.style().unpolish(parent_group)
        parent_group.style().polish(parent_group)


class ToggleSwitch(QWidget):
    """Modern iOS / Tailwind Web Pill Toggle Switch replacing legacy desktop QCheckBox."""

    toggled = Signal(bool)

    def __init__(self, text: str = "", checked: bool = True, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._checked = checked
        self._text = text
        self._theme_mode = "LIGHT"
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setMinimumHeight(22)

    def isChecked(self) -> bool:  # noqa: N802
        return self._checked

    def setChecked(self, checked: bool) -> None:  # noqa: N802
        if self._checked != bool(checked):
            self._checked = bool(checked)
            self.toggled.emit(self._checked)
            self.update()
        else:
            self.update()

    def setText(self, text: str) -> None:  # noqa: N802
        self._text = text
        self.update()

    def text(self) -> str:
        return self._text

    def set_theme(self, mode: str) -> None:
        self._theme_mode = mode.upper()
        self.update()

    def mousePressEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            self.setChecked(not self._checked)
            event.accept()
        else:
            super().mousePressEvent(event)

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        p = get_palette(self._theme_mode)

        sw_w = 36.0
        sw_h = 19.0
        sw_y = (self.height() - sw_h) * 0.5
        track_rect = QRectF(0, sw_y, sw_w, sw_h)

        track_color = QColor(p.accent_primary) if self._checked else QColor(p.border_input)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(track_color)
        painter.drawRoundedRect(track_rect, sw_h * 0.5, sw_h * 0.5)

        knob_d = 13.0
        knob_x = (sw_w - knob_d - 3.0) if self._checked else 3.0
        knob_y = sw_y + 3.0
        painter.setBrush(QColor("#ffffff"))
        painter.drawEllipse(QRectF(knob_x, knob_y, knob_d, knob_d))

        if self._text:
            painter.setPen(QPen(QColor(p.text_primary)))
            font = painter.font()
            font.setWeight(font.Weight.DemiBold)
            painter.setFont(font)
            text_rect = QRectF(sw_w + 8.0, 0, self.width() - sw_w - 8.0, self.height())
            painter.drawText(text_rect, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, self._text)
