"""Rebirth screen for character creation."""

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QGroupBox, QCheckBox, QScrollArea, QWidget
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont

from ui.styles import COLORS, FONTS, SPACING, RADIUS
from ui.widgets import TitleLabel, ActionButton, InfoCard


# Rebirth bonuses from GDD
REBIRTH_BONUSES = [
    {
        'id': 'heavenly_root',
        'name': 'Heavenly Root',
        'description': '+20% cultivation speed, -10% breakthrough chance',
        'effect': {'cultivation_speed': 0.2, 'breakthrough_chance': -0.1}
    },
    {
        'id': 'divine_body',
        'name': 'Divine Body',
        'description': '+30% HP, +15% defense',
        'effect': {'hp_bonus': 0.3, 'defense_bonus': 0.15}
    },
    {
        'id': 'sword_heart',
        'name': 'Sword Heart',
        'description': '+25% sword damage, unlocks Sword Path earlier',
        'effect': {'sword_damage': 0.25, 'sword_path_discount': True}
    },
    {
        'id': 'fortune_blessing',
        'name': 'Fortune Blessing',
        'description': '+15% luck, better event outcomes',
        'effect': {'luck': 0.15, 'event_quality': 0.1}
    },
    {
        'id': 'ancient_memory',
        'name': 'Ancient Memory',
        'description': 'Start with basic cultivation technique',
        'effect': {'start_technique': True, 'exp_bonus': 0.1}
    },
    {
        'id': 'spirit_sight',
        'name': 'Spirit Sight',
        'description': 'Can see Qi density, find treasures easier',
        'effect': {'qi_vision': True, 'treasure_find': 0.2}
    },
]


class RebirthDialog(QDialog):
    """Dialog for selecting rebirth bonuses."""
    
    def __init__(self, parent=None, is_first_time=False):
        super().__init__(parent)
        self.is_first_time = is_first_time
        self.selected_bonuses = []
        self.max_selections = 1 if is_first_time else 2
        
        self.setWindowTitle("☯️ Rebirth - Choose Your Destiny ☯️")
        self.setMinimumSize(800, 600)
        self.setModal(True)
        self.setStyleSheet(f"""
            QDialog {{
                background-color: {COLORS['background_dark']};
            }}
        """)
        
        self._init_ui()
    
    def _init_ui(self):
        """Initialize the UI."""
        layout = QVBoxLayout(self)
        layout.setSpacing(SPACING['md'])
        layout.setContentsMargins(SPACING['lg'], SPACING['lg'], SPACING['lg'], SPACING['lg'])
        
        # Title
        if self.is_first_time:
            title = TitleLabel("🌟 Begin Your Cultivation Journey 🌟")
            subtitle = QLabel("Choose your starting blessing...")
        else:
            title = TitleLabel("🔄 Rebirth - Gain New Powers 🔄")
            subtitle = QLabel(f"Select {self.max_selections} bonus(es) for your new life...")
        
        subtitle.setStyleSheet(f"""
            color: {COLORS['text_secondary']};
            font-size: 16px;
            font-family: {FONTS['body']};
        """)
        
        layout.addWidget(title)
        layout.addWidget(subtitle)
        
        # Bonuses list
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet(f"""
            QScrollArea {{
                border: 1px solid {COLORS['border']};
                border-radius: {RADIUS['md']}px;
                background-color: {COLORS['background_medium']};
            }}
        """)
        
        content = QWidget()
        bonuses_layout = QVBoxLayout(content)
        bonuses_layout.setSpacing(SPACING['sm'])
        
        self.bonus_checkboxes = {}
        for bonus in REBIRTH_BONUSES:
            card = InfoCard()
            card_layout = QHBoxLayout(card)
            
            checkbox = QCheckBox()
            checkbox.setStyleSheet(f"""
                QCheckBox {{
                    color: {COLORS['text_primary']};
                    font-size: 14px;
                    font-family: {FONTS['body']};
                }}
                QCheckBox::indicator {{
                    width: 20px;
                    height: 20px;
                }}
            """)
            checkbox.stateChanged.connect(self._on_checkbox_changed)
            
            info_layout = QVBoxLayout()
            name_label = QLabel(f"<b>{bonus['name']}</b>")
            name_label.setStyleSheet(f"""
                color: {COLORS['accent_gold']};
                font-size: 16px;
                font-weight: bold;
            """)
            
            desc_label = QLabel(bonus['description'])
            desc_label.setStyleSheet(f"""
                color: {COLORS['text_secondary']};
                font-size: 13px;
            """)
            desc_label.setWordWrap(True)
            
            info_layout.addWidget(name_label)
            info_layout.addWidget(desc_label)
            
            card_layout.addWidget(checkbox)
            card_layout.addLayout(info_layout, 1)
            
            bonuses_layout.addWidget(card)
            self.bonus_checkboxes[bonus['id']] = {
                'checkbox': checkbox,
                'data': bonus
            }
        
        scroll.setWidget(content)
        layout.addWidget(scroll, 1)
        
        # Selection counter
        self.selection_label = QLabel(f"Selected: 0 / {self.max_selections}")
        self.selection_label.setAlignment(Qt.AlignCenter)
        self.selection_label.setStyleSheet(f"""
            color: {COLORS['accent_jade']};
            font-size: 14px;
            font-weight: bold;
        """)
        layout.addWidget(self.selection_label)
        
        # Buttons
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        
        cancel_btn = ActionButton("Cancel", color_type='default')
        cancel_btn.clicked.connect(self.reject)
        btn_layout.addWidget(cancel_btn)
        
        self.confirm_btn = ActionButton("Begin Journey", color_type='success')
        self.confirm_btn.setEnabled(False)
        self.confirm_btn.clicked.connect(self.accept)
        btn_layout.addWidget(self.confirm_btn)
        
        layout.addLayout(btn_layout)
    
    def _on_checkbox_changed(self):
        """Handle checkbox state change."""
        selected_count = sum(
            1 for data in self.bonus_checkboxes.values()
            if data['checkbox'].isChecked()
        )
        
        self.selection_label.setText(f"Selected: {selected_count} / {self.max_selections}")
        
        # Enable/disable checkboxes based on max
        for data in self.bonus_checkboxes.values():
            if not data['checkbox'].isChecked() and selected_count >= self.max_selections:
                data['checkbox'].setEnabled(False)
            else:
                data['checkbox'].setEnabled(True)
        
        # Enable confirm button if at least one selected
        self.confirm_btn.setEnabled(selected_count > 0)
    
    def get_selected_bonuses(self):
        """Get list of selected bonus IDs."""
        return [
            bonus_id for bonus_id, data in self.bonus_checkboxes.items()
            if data['checkbox'].isChecked()
        ]
