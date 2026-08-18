"""Widget components for Heavenly Flow UI."""

from PySide6.QtWidgets import (
    QWidget, QLabel, QPushButton, QProgressBar, 
    QTextEdit, QFrame, QVBoxLayout, QHBoxLayout
)
from PySide6.QtCore import QAbstractAnimation, QEasingCurve, QPropertyAnimation, Qt
from PySide6.QtGui import QFont

from ui.styles import COLORS, FONTS, SPACING, RADIUS


class StyledLabel(QLabel):
    """A styled label with theme colors."""
    
    def __init__(self, text: str = "", parent=None, style_type: str = 'primary'):
        super().__init__(text, parent)
        self.setStyleSheet(f"""
            color: {COLORS.get(f'text_{style_type}', COLORS['text_primary'])};
            font-family: {FONTS['body']};
            font-size: 14px;
        """)


class TitleLabel(QLabel):
    """Large title label."""
    
    def __init__(self, text: str = "", parent=None):
        super().__init__(text, parent)
        self.setStyleSheet(f"""
            color: {COLORS['accent_gold']};
            font-family: {FONTS['title']};
            font-size: 24px;
            font-weight: bold;
            padding: {SPACING['md']}px;
        """)


class CultivationBar(QProgressBar):
    """Animated cultivation progress bar with enough precision for slow idle growth."""

    def __init__(self, parent=None):
        super().__init__(parent)
        # Hundredths of a percent: ordinary 0.08% hourly gains are visible and
        # can be animated smoothly instead of jumping one integer at a time.
        self.setRange(0, 10000)
        self.setValue(0)
        self.setTextVisible(True)
        self.setFormat("0.00%")
        self.setMinimumHeight(30)
        self._target_value = 0

        self._animation = QPropertyAnimation(self, b"value", self)
        self._animation.setEasingCurve(QEasingCurve.OutCubic)
        self.valueChanged.connect(lambda value: self.setFormat(f"{value / 100.0:.2f}%"))

        self.setStyleSheet(f"""
            QProgressBar {{
                background-color: {COLORS['background_dark']};
                border: 1px solid {COLORS['border']};
                border-radius: {RADIUS['md']}px;
                padding: 2px;
                text-align: center;
                color: {COLORS['text_primary']};
                font-family: {FONTS['mono']};
                font-size: 13px;
                font-weight: bold;
            }}
            QProgressBar::chunk {{
                border-radius: {RADIUS['md'] - 2}px;
                background: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 #0b7f69,
                    stop:0.48 #00c98b,
                    stop:0.82 #38e6b4,
                    stop:1 #d9fff2
                );
            }}
        """)

    def set_target_progress(self, progress: float) -> None:
        target = max(0, min(10000, int(round(float(progress) * 100))))
        if target == self._target_value and self._animation.state() == QAbstractAnimation.State.Stopped:
            return

        backwards = target < self.value()
        distance = abs(target - self.value())
        self._target_value = target
        self._animation.stop()
        self._animation.setStartValue(self.value())
        self._animation.setEndValue(target)
        # Larger event jumps are allowed to breathe on screen; ordinary hourly
        # growth still glides rather than snapping.
        duration = 520 if backwards else 760
        if distance > 700:
            duration = 1150
        self._animation.setDuration(duration)
        self._animation.start()


class EventLog(QTextEdit):
    """Read-only text edit for event logging."""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setReadOnly(True)
        self.setStyleSheet(f"""
            background-color: {COLORS['background_medium']};
            color: {COLORS['text_secondary']};
            border: 1px solid {COLORS['border']};
            border-radius: {RADIUS['md']}px;
            padding: {SPACING['sm']}px;
            font-family: {FONTS['mono']};
            font-size: 12px;
        """)


class ActionButton(QPushButton):
    """Styled action button."""
    
    def __init__(self, text: str = "", parent=None, color_type: str = 'default'):
        super().__init__(text, parent)
        
        color_map = {
            'default': COLORS['background_light'],
            'success': COLORS['success'],
            'warning': COLORS['warning'],
            'danger': COLORS['danger'],
            'accent': COLORS['accent_gold'],
        }
        
        btn_color = color_map.get(color_type, COLORS['background_light'])
        
        self.setStyleSheet(f"""
            QPushButton {{
                background-color: {btn_color};
                color: {COLORS['text_primary']};
                border: none;
                border-radius: {RADIUS['sm']}px;
                padding: {SPACING['sm']}px {SPACING['md']}px;
                font-family: {FONTS['body']};
                font-size: 14px;
                font-weight: bold;
            }}
            QPushButton:hover {{
                background-color: {COLORS['accent_gold']};
            }}
            QPushButton:pressed {{
                background-color: {COLORS['accent_jade']};
            }}
            QPushButton:disabled {{
                background-color: {COLORS['text_muted']};
            }}
        """)


class InfoCard(QFrame):
    """Card container for displaying information."""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFrameShape(QFrame.StyledPanel)
        self.setStyleSheet(f"""
            background-color: {COLORS['background_medium']};
            border: 1px solid {COLORS['border']};
            border-radius: {RADIUS['lg']}px;
            padding: {SPACING['md']}px;
        """)
