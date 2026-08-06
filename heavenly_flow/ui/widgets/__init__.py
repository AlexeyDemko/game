"""Widget components for Heavenly Flow UI."""

from PySide6.QtWidgets import (
    QWidget, QLabel, QPushButton, QProgressBar, 
    QTextEdit, QFrame, QVBoxLayout, QHBoxLayout
)
from PySide6.QtCore import Qt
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
    """Progress bar for cultivation progress."""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setRange(0, 100)
        self.setValue(0)
        self.setTextVisible(True)
        self.setStyleSheet(f"""
            QProgressBar {{
                background-color: {COLORS['background_light']};
                border: 1px solid {COLORS['border']};
                border-radius: {RADIUS['sm']}px;
                height: 20px;
                text-align: center;
            }}
            QProgressBar::chunk {{
                background-color: {COLORS['accent_jade']};
                border-radius: {RADIUS['sm']}px;
            }}
        """)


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
