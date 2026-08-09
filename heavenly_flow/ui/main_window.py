"""Main window for Heavenly Flow."""

from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
    QTabWidget, QPushButton, QLabel, QFrame, QSplitter,
    QTextEdit, QProgressBar, QGroupBox, QScrollArea, QListWidget, QListWidgetItem
)
from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QFont

from ui.styles import COLORS, FONTS, SPACING, RADIUS
from ui.widgets import TitleLabel, ActionButton, EventLog, InfoCard, CultivationBar


class MainWindow(QMainWindow):
    """Main application window."""
    
    time_speed_changed = Signal(str)  # 'pause', 'x1', 'x2', 'x4', 'x8'
    
    def __init__(self, engine=None):
        super().__init__()
        self.engine = engine
        self.setWindowTitle("Heavenly Flow - 天道流转")
        self.setMinimumSize(1200, 800)
        self.setStyleSheet(f"""
            QMainWindow {{
                background-color: {COLORS['background_dark']};
            }}
        """)
        
        self._init_ui()
        self._setup_timer()
        
    def _init_ui(self):
        """Initialize the user interface."""
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        main_layout = QVBoxLayout(central_widget)
        main_layout.setSpacing(SPACING['md'])
        main_layout.setContentsMargins(SPACING['lg'], SPACING['lg'], SPACING['lg'], SPACING['lg'])
        
        # Header
        header = self._create_header()
        main_layout.addWidget(header)
        
        # Time control panel
        time_panel = self._create_time_panel()
        main_layout.addWidget(time_panel)
        
        # Main content with tabs
        self.tabs = QTabWidget()
        self.tabs.setStyleSheet(f"""
            QTabWidget::pane {{
                border: 1px solid {COLORS['border']};
                border-radius: {RADIUS['md']}px;
                background-color: {COLORS['background_medium']};
            }}
            QTabBar::tab {{
                background-color: {COLORS['background_light']};
                color: {COLORS['text_secondary']};
                padding: {SPACING['sm']}px {SPACING['md']}px;
                margin-right: 2px;
                border-top-left-radius: {RADIUS['sm']}px;
                border-top-right-radius: {RADIUS['sm']}px;
            }}
            QTabBar::tab:selected {{
                background-color: {COLORS['accent_gold']};
                color: {COLORS['text_primary']};
                font-weight: bold;
            }}
            QTabBar::tab:hover:!selected {{
                background-color: {COLORS['border']};
            }}
        """)
        
        # Add tabs
        self.tabs.addTab(self._create_world_tab(), "🌍 World")
        self.tabs.addTab(self._create_sects_tab(), "⚔️ Sects")
        self.tabs.addTab(self._create_characters_tab(), "👥 Characters")
        self.tabs.addTab(self._create_events_tab(), "📜 Events")
        
        main_layout.addWidget(self.tabs, 1)
        
    def _create_header(self) -> QLabel:
        """Create the header with game title."""
        header = TitleLabel("☯️ Heavenly Flow - 天道流转 ☯️")
        header.setAlignment(Qt.AlignCenter)
        return header
    
    def _create_time_panel(self) -> QFrame:
        """Create time control panel."""
        panel = InfoCard()
        layout = QHBoxLayout(panel)
        
        # Time display
        self.time_label = QLabel("Day 1, Hour 0")
        self.time_label.setStyleSheet(f"""
            color: {COLORS['accent_jade']};
            font-size: 18px;
            font-weight: bold;
            font-family: {FONTS['mono']};
        """)
        layout.addWidget(self.time_label)
        
        layout.addStretch()
        
        # Speed buttons
        speed_buttons = [
            ('⏸️ Pause', 'pause', COLORS['danger']),
            ('▶️ x1', 'x1', COLORS['success']),
            ('⏩ x2', 'x2', COLORS['warning']),
            ('⏩⏩ x4', 'x4', COLORS['accent_gold']),
            ('⚡ x8', 'x8', COLORS['accent_jade']),
        ]
        
        self.speed_btns = {}
        for text, speed, color in speed_buttons:
            btn = ActionButton(text, color_type='default')
            btn.setStyleSheet(btn.styleSheet().replace(
                COLORS['background_light'], color
            ))
            btn.clicked.connect(lambda checked, s=speed: self._on_speed_clicked(s))
            layout.addWidget(btn)
            self.speed_btns[speed] = btn
        
        self._update_speed_buttons('pause')
        
        return panel
    
    def _on_speed_clicked(self, speed: str):
        """Handle speed button click."""
        self._update_speed_buttons(speed)
        self.time_speed_changed.emit(speed)
    
    def _update_speed_buttons(self, active_speed: str):
        """Update speed button states."""
        for speed, btn in self.speed_btns.items():
            if speed == active_speed:
                btn.setEnabled(False)
            else:
                btn.setEnabled(True)
    
    def _create_world_tab(self) -> QWidget:
        """Create the world view tab."""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet(f"""
            QScrollArea {{
                border: none;
                background-color: {COLORS['background_medium']};
            }}
        """)
        
        content = QWidget()
        self.world_layout = QVBoxLayout(content)
        
        # World info label with HTML support enabled
        self.world_info = QLabel("World information will appear here...")
        self.world_info.setStyleSheet(f"color: {COLORS['text_secondary']}; font-size: 14px;")
        self.world_info.setTextFormat(Qt.RichText)  # Enable HTML formatting
        self.world_info.setWordWrap(True)
        self.world_layout.addWidget(self.world_info)
        
        # Add regions list
        self.regions_list = QListWidget()
        self.regions_list.setStyleSheet(f"""
            QListWidget {{
                background-color: {COLORS['background_medium']};
                color: {COLORS['text_primary']};
                border: 1px solid {COLORS['border']};
                border-radius: {SPACING['sm']}px;
                padding: {SPACING['sm']}px;
            }}
            QListWidget::item {{
                padding: {SPACING['sm']}px;
                border-bottom: 1px solid {COLORS['border']};
            }}
            QListWidget::item:selected {{
                background-color: {COLORS['accent_gold']};
            }}
        """)
        self.world_layout.addWidget(QLabel("<b>Regions:</b>"))
        self.world_layout.addWidget(self.regions_list)
        
        scroll.setWidget(content)
        layout.addWidget(scroll)
        
        return widget
    
    def _create_sects_tab(self) -> QWidget:
        """Create the sects view tab."""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        self.sects_list = QListWidget()
        self.sects_list.setStyleSheet(f"""
            QListWidget {{
                background-color: {COLORS['background_medium']};
                color: {COLORS['text_primary']};
                border: 1px solid {COLORS['border']};
                border-radius: {RADIUS['md']}px;
                padding: {SPACING['sm']}px;
            }}
            QListWidget::item {{
                padding: {SPACING['sm']}px;
                border-bottom: 1px solid {COLORS['border']};
            }}
            QListWidget::item:selected {{
                background-color: {COLORS['accent_gold']};
            }}
        """)
        layout.addWidget(self.sects_list)
        
        return widget
    
    def _create_characters_tab(self) -> QWidget:
        """Create the characters view tab."""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        self.characters_list = QListWidget()
        self.characters_list.setStyleSheet(f"""
            QListWidget {{
                background-color: {COLORS['background_medium']};
                color: {COLORS['text_primary']};
                border: 1px solid {COLORS['border']};
                border-radius: {RADIUS['md']}px;
                padding: {SPACING['sm']}px;
            }}
            QListWidget::item {{
                padding: {SPACING['sm']}px;
                border-bottom: 1px solid {COLORS['border']};
            }}
            QListWidget::item:selected {{
                background-color: {COLORS['accent_gold']};
            }}
        """)
        layout.addWidget(self.characters_list)
        
        return widget
    
    def _create_events_tab(self) -> QWidget:
        """Create the events log tab."""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        self.event_log = EventLog()
        self.event_log.append("=== Event Log Initialized ===")
        layout.addWidget(self.event_log)
        
        return widget
    
    def _setup_timer(self):
        """Setup update timer."""
        self.timer = QTimer()
        self.timer.timeout.connect(self._update_ui)
        self.timer.start(100)  # Update every 100ms
    
    def _update_ui(self):
        """Update UI with current game state."""
        if not self.engine:
            return
        
        # Update time display
        game_time = self.engine.game_time
        self.time_label.setText(f"Day {game_time['day']}, Hour {game_time['hour']} | Tick {self.engine.current_tick}")
        
        # Update world info
        if self.engine.world:
            world_text = f"<b>{self.engine.world.name}</b> ({self.engine.world.era})<br>"
            world_text += f"Regions: {len(self.engine.world.regions)} | Sects: {len(self.engine.world.sects)}<br>"
            world_text += f"Qi Density: {self.engine.world.qi_density} | Aggressiveness: {self.engine.world.aggressiveness}"
            self.world_info.setText(world_text)
            
            # Update regions list (only once)
            if hasattr(self, 'regions_list') and self.regions_list.count() == 0:
                for region in self.engine.world.regions:
                    item = QListWidgetItem(f"📍 {region.name} - {region.type} (Qi: {region.qi_density}, Danger: {region.danger_level})")
                    self.regions_list.addItem(item)
        
        # Update sects list (only once)
        if self.engine.world and self.engine.world.sects:
            if self.sects_list.count() == 0:  # Only populate if empty
                for sect in self.engine.world.sects[:10]:  # Show first 10
                    item = QListWidgetItem(f"⚔️ {sect['name']} - {sect['philosophy']} ({sect['character']})")
                    self.sects_list.addItem(item)
        
        # Update characters tab - show player and tracked NPCs
        if self.engine.player:
            # Clear and rebuild the list to show updated info
            self.characters_list.clear()
            
            # Add player first
            player = self.engine.player
            player_info = (
                f"👤 <b>{player.name}</b> - {player.cultivation.get_stage_name()} Lvl {player.cultivation.sublevel}<br>"
                f"   Talent: {player.talent} | HP: {player.hp:.0f}/{player.max_hp:.0f}<br>"
                f"   Region: {player.region_id} | Sect: {'None' if not player.sect_id else player.sect_id}<br>"
                f"   Techniques: {len(player.techniques)} | Items: {len(player.inventory)}<br>"
                f"   Progress: {player.cultivation.progress:.1f}%"
            )
            item = QListWidgetItem(player_info)
            self.characters_list.addItem(item)
            
            # Add tracked NPCs from world
            if self.engine.world and hasattr(self.engine.world, 'npcs'):
                for npc in self.engine.world.npcs[:5]:  # Show first 5 NPCs
                    if npc.is_alive:
                        npc_info = (
                            f"👤 {npc.name} - {npc.cultivation.get_stage_name()} Lvl {npc.cultivation.sublevel}<br>"
                            f"   Talent: {npc.talent} | Region: {npc.region_id}"
                        )
                        item = QListWidgetItem(npc_info)
                        self.characters_list.addItem(item)
        
        # Get and display recent events
        events = self.engine.get_events(20)  # Get more events
        if events:
            for event in events:
                # Use tick as unique identifier since events don't have 'id' field
                event_id = event.get('tick', 0)
                if not hasattr(self, '_displayed_events'):
                    self._displayed_events = set()
                
                if event_id not in self._displayed_events:
                    self.event_log.append(f"[Tick {event.get('tick', '?')}] {event['message']}")
                    self._displayed_events.add(event_id)
