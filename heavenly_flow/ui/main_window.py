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
        """Create the characters view tab with player details and NPC list."""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # Split into player panel and NPCs list
        from PySide6.QtWidgets import QSplitter
        splitter = QSplitter(Qt.Vertical)
        
        # Player detail panel
        player_panel = QGroupBox("👤 Player Character")
        player_layout = QVBoxLayout(player_panel)
        
        self.player_info_label = QLabel("Player information will appear here...")
        self.player_info_label.setStyleSheet(f"""
            color: {COLORS['text_primary']};
            font-size: 13px;
            padding: {SPACING['sm']}px;
        """)
        self.player_info_label.setTextFormat(Qt.RichText)
        self.player_info_label.setWordWrap(True)
        player_layout.addWidget(self.player_info_label)
        
        # Cultivation progress bar
        self.player_progress_bar = QProgressBar()
        self.player_progress_bar.setStyleSheet(f"""
            QProgressBar {{
                background-color: {COLORS['background_dark']};
                border: 1px solid {COLORS['border']};
                border-radius: {RADIUS['sm']}px;
                text-align: center;
                color: {COLORS['text_primary']};
            }}
            QProgressBar::chunk {{
                background-color: {COLORS['accent_jade']};
                border-radius: {RADIUS['sm']}px;
            }}
        """)
        self.player_progress_bar.setMaximum(100)
        self.player_progress_bar.setValue(0)
        player_layout.addWidget(QLabel("<b>Cultivation Progress:</b>"))
        player_layout.addWidget(self.player_progress_bar)
        
        # Action buttons (Breakthrough, etc.)
        actions_layout = QHBoxLayout()
        
        self.breakthrough_btn = ActionButton("✨ Breakthrough", color_type='success')
        self.breakthrough_btn.clicked.connect(self._on_breakthrough_clicked)
        self.breakthrough_btn.setEnabled(False)
        actions_layout.addWidget(self.breakthrough_btn)
        
        self.gacha_btn = ActionButton("🎰 Heavenly Eye (Gacha)", color_type='warning')
        self.gacha_btn.clicked.connect(self._on_gacha_clicked)
        actions_layout.addWidget(self.gacha_btn)
        
        player_layout.addLayout(actions_layout)
        
        # NPCs list
        npcs_group = QGroupBox("🌟 Tracked NPCs & World Characters")
        npcs_layout = QVBoxLayout(npcs_group)
        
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
        self.characters_list.itemClicked.connect(self._on_character_clicked)
        npcs_layout.addWidget(self.characters_list)
        
        splitter.addWidget(player_panel)
        splitter.addWidget(npcs_group)
        splitter.setStretchFactor(0, 1)
        splitter.setStretchFactor(1, 2)
        
        layout.addWidget(splitter)
        
        return widget
    
    def _on_breakthrough_clicked(self):
        """Handle breakthrough button click."""
        if not self.engine or not self.engine.player:
            return
        
        player = self.engine.player
        if player.cultivation.progress >= 100 and player.cultivation.sublevel >= 9:
            # Attempt breakthrough using cultivation system
            from systems.cultivation import CultivationSystem
            cult_system = CultivationSystem()
            
            # Check for breakthrough items
            breakthrough_bonus = 0.0
            use_items = False
            for item in player.inventory:
                if item.get('type') == 'breakthrough':
                    breakthrough_bonus = item.get('success_bonus', 0.1)
                    use_items = True
                    break
            
            success, message = cult_system.attempt_breakthrough(
                player, 
                use_items=use_items,
                items_bonus=breakthrough_bonus
            )
            
            icon = "✅" if success else "❌"
            self.event_log.append(f"{icon} {message}")
            
            # Update UI
            self._update_ui()
        else:
            self.event_log.append("⚠️ Not ready for breakthrough! Need 100% progress and max sublevel (9).")
    
    def _on_gacha_clicked(self):
        """Handle gacha pull button click."""
        if not self.engine or not self.engine.player:
            return
        
        from systems.items import GachaSystem, Inventory
        gacha = GachaSystem()
        items = gacha.pull(3)
        
        self.event_log.append("🎰 <b>Heavenly Eye Pull:</b>")
        for item in items:
            self.event_log.append(f"   Obtained: <span style='color:{item.rarity.color}'>{item}</span> - {item.effect_description}")
            # Add to player inventory using new Item class format
            self.engine.player.inventory.append({
                'name': item.name,
                'type': item.item_type.value.lower().replace(' ', '_'),
                'rarity': item.rarity.value,
                'effect_value': item.effect_value,
                'success_bonus': item.effect_value if item.item_type == item.item_type.BREAKTHROUGH_PILL else 0,
            })
        
        self._update_ui()
    
    def _on_character_clicked(self, item):
        """Handle character item click - show details or track NPC."""
        # For MVP, just log that character was clicked
        self.event_log.append(f"📖 Selected: {item.text()[:50]}...")
    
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
        
        # Update characters tab - show player details and NPCs
        if self.engine.player:
            player = self.engine.player
            
            # Update player info panel
            player_text = f"""
            <table style='width:100%; font-size:12px;'>
                <tr><td><b>Name:</b></td><td>{player.name}</td></tr>
                <tr><td><b>Cultivation:</b></td><td>{player.cultivation.get_stage_name()} Lvl {player.cultivation.sublevel}</td></tr>
                <tr><td><b>Talent:</b></td><td>{player.talent}</td></tr>
                <tr><td><b>HP:</b></td><td>{player.hp:.0f}/{player.max_hp:.0f}</td></tr>
                <tr><td><b>Region:</b></td><td>{player.region_id}</td></tr>
                <tr><td><b>Sect:</b></td><td>{'None' if not player.sect_id else player.sect_id}</td></tr>
                <tr><td><b>Techniques:</b></td><td>{len(player.techniques)}</td></tr>
                <tr><td><b>Items:</b></td><td>{len(player.inventory)}</td></tr>
            </table>
            """
            self.player_info_label.setText(player_text)
            
            # Update progress bar
            self.player_progress_bar.setValue(int(player.cultivation.progress))
            
            # Enable/disable breakthrough button
            can_breakthrough = player.cultivation.progress >= 100 and player.cultivation.sublevel >= 9
            if hasattr(self, 'breakthrough_btn'):
                self.breakthrough_btn.setEnabled(can_breakthrough)
            
            # Update NPCs list
            if hasattr(self, 'characters_list'):
                self.characters_list.clear()
                
                # Add tracked NPCs from world
                if self.engine.world and hasattr(self.engine.world, 'npcs'):
                    for npc in self.engine.world.npcs[:10]:  # Show first 10 NPCs
                        if npc.is_alive:
                            npc_text = (
                                f"👤 {npc.name} - {npc.cultivation.get_stage_name()} Lvl {npc.cultivation.sublevel}<br>"
                                f"   Talent: {npc.talent} | Region: {npc.region_id} | Action: {npc.current_action.value if npc.current_action else 'idle'}"
                            )
                            item = QListWidgetItem(npc_text)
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
