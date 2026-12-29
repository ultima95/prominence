from __future__ import annotations

from typing import Callable

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtWidgets import (
    QCheckBox, QDoubleSpinBox, QHBoxLayout, QSlider, QToolButton, QVBoxLayout, QWidget,
)

ACCENT = '#4f46e5'
OK, WAIT, BAD = '#16a34a', '#d97706', '#e11d48'     # readable on light and dark; always next to a word

STYLE = f'''
QLabel#title {{ font-size: 15px; font-weight: 600; }}
QPushButton {{ padding: 6px 14px; }}
QToolButton#fold {{ border: none; padding: 4px 0; }}
QSlider::groove:horizontal {{ height: 4px; border-radius: 2px; background: rgba(128, 128, 128, 110); }}
QSlider::sub-page:horizontal {{ height: 4px; border-radius: 2px; background: {ACCENT}; }}
QSlider::handle:horizontal {{ width: 16px; height: 16px; margin: -6px 0; border-radius: 8px; background: {ACCENT}; }}
QSlider[held="false"]::sub-page:horizontal, QSlider[held="false"]::handle:horizontal {{ background: #8a8a8a; }}
QSlider:focus {{ border: 1px solid {ACCENT}; border-radius: 4px; }}
'''


class SliderRow(QWidget):
    """Tick box, slider and number for one value. The number is the truth; the slider covers its useful part."""

    changed = Signal()

    def __init__(self, label: str, low: float, high: float, value: float, steps: int,
                 to_slider: Callable[[float], int], from_slider: Callable[[int], float], suffix: str = '') -> None:
        super().__init__()
        self._to_slider = to_slider
        self.check = QCheckBox(label)
        self.check.setMinimumWidth(110)
        self.slider = QSlider(Qt.Orientation.Horizontal)
        self.slider.setRange(0, steps)
        self.slider.setPageStep(max(1, steps // 20))
        self.slider.setMinimumWidth(170)
        self.slider.setMinimumHeight(24)
        self.slider.setAccessibleName(label)
        self.spin = QDoubleSpinBox()
        self.spin.setRange(low, high)
        self.spin.setDecimals(0)
        self.spin.setSuffix(suffix)
        self.spin.setGroupSeparatorShown(True)
        self.spin.setStepType(QDoubleSpinBox.StepType.AdaptiveDecimalStepType)
        self.spin.setKeyboardTracking(False)        # apply the typed number, not every digit
        self.spin.setAlignment(Qt.AlignmentFlag.AlignRight)
        self.spin.setMinimumWidth(110)
        self.spin.setAccessibleName(label)
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(12)
        row.addWidget(self.check)
        row.addWidget(self.slider, 1)
        row.addWidget(self.spin)
        self.set_value(value)
        self._paint()
        self.check.toggled.connect(self._toggled)
        self.slider.valueChanged.connect(lambda step: self.spin.setValue(from_slider(step)))
        self.spin.valueChanged.connect(self._edited)

    def value(self) -> float:
        return self.spin.value()

    def is_on(self) -> bool:
        return self.check.isChecked()

    def set_value(self, value: float) -> None:
        """Set the number without switching the row on."""
        self.spin.blockSignals(True)
        self.spin.setValue(value)
        self.spin.blockSignals(False)
        self._sync_slider()

    def _sync_slider(self) -> None:
        self.slider.blockSignals(True)
        self.slider.setValue(self._to_slider(self.spin.value()))
        self.slider.blockSignals(False)

    def _edited(self) -> None:
        self._sync_slider()
        if self.is_on():
            self.changed.emit()
        else:
            self.check.setChecked(True)     # moving a value means wanting it; emits changed

    def _toggled(self) -> None:
        self._paint()
        self.changed.emit()

    def _paint(self) -> None:
        self.slider.setProperty('held', 'true' if self.is_on() else 'false')
        self.slider.style().unpolish(self.slider)
        self.slider.style().polish(self.slider)


class Fold(QWidget):
    """A header that shows or hides its content; closed at first."""

    def __init__(self, title: str, content: QWidget) -> None:
        super().__init__()
        self._content = content
        self.button = QToolButton()
        self.button.setObjectName('fold')
        self.button.setText(title)
        self.button.setCheckable(True)
        self.button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.button.setArrowType(Qt.ArrowType.RightArrow)
        self.button.toggled.connect(self._toggle)
        box = QVBoxLayout(self)
        box.setContentsMargins(0, 0, 0, 0)
        box.addWidget(self.button)
        box.addWidget(content)
        content.hide()

    def _toggle(self, is_open: bool) -> None:
        self.button.setArrowType(Qt.ArrowType.DownArrow if is_open else Qt.ArrowType.RightArrow)
        self._content.setVisible(is_open)
        QTimer.singleShot(0, self.window().adjustSize)      # after the layout has seen the change
