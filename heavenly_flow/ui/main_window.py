"""Main window for Heavenly Flow."""

from __future__ import annotations

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QFrame,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QProgressBar,
    QScrollArea,
    QSplitter,
    QTabWidget,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from systems.items import ItemType
from ui.styles import COLORS, FONTS, RADIUS, SPACING
from ui.widgets import ActionButton, EventLog, InfoCard, TitleLabel


class MainWindow(QMainWindow):
    """Main application window. Gameplay mutations go through GameEngine."""

    time_speed_changed = Signal(str)

    def __init__(self, engine=None):
        super().__init__()
        self.engine = engine
        self._displayed_events: set[int] = set()
        self._inventory_signature = None

        self.setWindowTitle("Heavenly Flow - 天道流转")
        self.setMinimumSize(1200, 800)
        self.setStyleSheet(f"QMainWindow {{ background-color: {COLORS['background_dark']}; }}")

        self._init_ui()
        self._setup_timer()

    def _init_ui(self) -> None:
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        main_layout.setSpacing(SPACING["md"])
        main_layout.setContentsMargins(SPACING["lg"], SPACING["lg"], SPACING["lg"], SPACING["lg"])

        header = TitleLabel("☯️ Heavenly Flow - 天道流转 ☯️")
        header.setAlignment(Qt.AlignCenter)
        main_layout.addWidget(header)
        main_layout.addWidget(self._create_time_panel())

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
            }}
            QTabBar::tab:selected {{
                background-color: {COLORS['accent_gold']};
                color: {COLORS['text_primary']};
                font-weight: bold;
            }}
        """)

        self.tabs.addTab(self._create_world_tab(), "🌍 World")
        self.tabs.addTab(self._create_sects_tab(), "⚔️ Sects")
        self.tabs.addTab(self._create_characters_tab(), "👥 Characters")
        self.tabs.addTab(self._create_inventory_tab(), "🎒 Inventory")
        self.tabs.addTab(self._create_events_tab(), "📜 Events")
        main_layout.addWidget(self.tabs, 1)

    def _create_time_panel(self) -> QFrame:
        panel = InfoCard()
        layout = QHBoxLayout(panel)

        self.time_label = QLabel("Day 0, Hour 0 | Tick 0")
        self.time_label.setStyleSheet(f"""
            color: {COLORS['accent_jade']};
            font-size: 18px;
            font-weight: bold;
            font-family: {FONTS['mono']};
        """)
        layout.addWidget(self.time_label)
        layout.addStretch()

        speed_buttons = [
            ("⏸️ Pause", "paused", COLORS["danger"]),
            ("▶️ x1", "x1", COLORS["success"]),
            ("⏩ x2", "x2", COLORS["warning"]),
            ("⏩⏩ x4", "x4", COLORS["accent_gold"]),
            ("⚡ x8", "x8", COLORS["accent_jade"]),
        ]
        self.speed_btns = {}
        for text, speed, color in speed_buttons:
            button = ActionButton(text, color_type="default")
            button.setStyleSheet(button.styleSheet().replace(COLORS["background_light"], color))
            button.clicked.connect(lambda checked=False, selected=speed: self._on_speed_clicked(selected))
            layout.addWidget(button)
            self.speed_btns[speed] = button

        self._update_speed_buttons("paused")
        return panel

    def _on_speed_clicked(self, speed: str) -> None:
        self._update_speed_buttons(speed)
        self.time_speed_changed.emit(speed)

    def _update_speed_buttons(self, active_speed: str) -> None:
        for speed, button in self.speed_btns.items():
            button.setEnabled(speed != active_speed)

    def _create_world_tab(self) -> QWidget:
        widget = QWidget()
        layout = QVBoxLayout(widget)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("QScrollArea { border: none; }")

        content = QWidget()
        world_layout = QVBoxLayout(content)
        self.world_info = QLabel("World information will appear here...")
        self.world_info.setTextFormat(Qt.RichText)
        self.world_info.setWordWrap(True)
        self.world_info.setStyleSheet(f"color: {COLORS['text_secondary']}; font-size: 14px;")
        world_layout.addWidget(self.world_info)

        self.regions_list = QListWidget()
        self._style_list(self.regions_list)
        world_layout.addWidget(QLabel("<b>Regions:</b>"))
        world_layout.addWidget(self.regions_list)

        scroll.setWidget(content)
        layout.addWidget(scroll)
        return widget

    def _create_sects_tab(self) -> QWidget:
        widget = QWidget()
        layout = QVBoxLayout(widget)
        self.sects_list = QListWidget()
        self._style_list(self.sects_list)
        layout.addWidget(self.sects_list)
        return widget

    def _create_characters_tab(self) -> QWidget:
        widget = QWidget()
        layout = QVBoxLayout(widget)
        splitter = QSplitter(Qt.Vertical)

        player_panel = QGroupBox("👤 Player Character")
        player_layout = QVBoxLayout(player_panel)
        self.player_info_label = QLabel("Player information will appear here...")
        self.player_info_label.setTextFormat(Qt.RichText)
        self.player_info_label.setWordWrap(True)
        self.player_info_label.setStyleSheet(f"color: {COLORS['text_primary']}; padding: {SPACING['sm']}px;")
        player_layout.addWidget(self.player_info_label)

        self.player_progress_bar = QProgressBar()
        self.player_progress_bar.setMaximum(100)
        self.player_progress_bar.setValue(0)
        self.player_progress_bar.setStyleSheet(f"""
            QProgressBar {{
                background-color: {COLORS['background_dark']};
                border: 1px solid {COLORS['border']};
                border-radius: {RADIUS['sm']}px;
                text-align: center;
                color: {COLORS['text_primary']};
            }}
            QProgressBar::chunk {{ background-color: {COLORS['accent_jade']}; }}
        """)
        player_layout.addWidget(QLabel("<b>Cultivation Progress:</b>"))
        player_layout.addWidget(self.player_progress_bar)

        actions_layout = QHBoxLayout()
        self.breakthrough_btn = ActionButton("✨ Breakthrough", color_type="success")
        self.breakthrough_btn.clicked.connect(self._on_breakthrough_clicked)
        self.breakthrough_btn.setEnabled(False)
        actions_layout.addWidget(self.breakthrough_btn)

        self.gacha_btn = ActionButton("🎰 Heavenly Eye x3", color_type="warning")
        self.gacha_btn.clicked.connect(self._on_gacha_clicked)
        actions_layout.addWidget(self.gacha_btn)
        player_layout.addLayout(actions_layout)

        npcs_group = QGroupBox("🌟 World Characters")
        npcs_layout = QVBoxLayout(npcs_group)
        self.characters_list = QListWidget()
        self._style_list(self.characters_list)
        self.characters_list.itemClicked.connect(self._on_character_clicked)
        npcs_layout.addWidget(self.characters_list)

        splitter.addWidget(player_panel)
        splitter.addWidget(npcs_group)
        splitter.setStretchFactor(0, 1)
        splitter.setStretchFactor(1, 2)
        layout.addWidget(splitter)
        return widget

    def _create_inventory_tab(self) -> QWidget:
        widget = QWidget()
        layout = QVBoxLayout(widget)

        self.inventory_summary_label = QLabel("Inventory is empty")
        self.inventory_summary_label.setStyleSheet(f"color: {COLORS['accent_jade']}; font-weight: bold;")
        layout.addWidget(self.inventory_summary_label)

        splitter = QSplitter(Qt.Horizontal)
        self.inventory_list = QListWidget()
        self._style_list(self.inventory_list)
        self.inventory_list.itemSelectionChanged.connect(self._on_inventory_selected)
        splitter.addWidget(self.inventory_list)

        details_panel = QGroupBox("Item Details")
        details_layout = QVBoxLayout(details_panel)
        self.inventory_detail = QTextEdit()
        self.inventory_detail.setReadOnly(True)
        self.inventory_detail.setStyleSheet(f"""
            QTextEdit {{
                background-color: {COLORS['background_medium']};
                color: {COLORS['text_secondary']};
                border: 1px solid {COLORS['border']};
            }}
        """)
        details_layout.addWidget(self.inventory_detail)
        self.use_item_btn = ActionButton("Use Selected", color_type="success")
        self.use_item_btn.clicked.connect(self._on_use_item_clicked)
        self.use_item_btn.setEnabled(False)
        details_layout.addWidget(self.use_item_btn)
        splitter.addWidget(details_panel)
        splitter.setStretchFactor(0, 1)
        splitter.setStretchFactor(1, 2)
        layout.addWidget(splitter)
        return widget

    def _create_events_tab(self) -> QWidget:
        widget = QWidget()
        layout = QVBoxLayout(widget)
        self.event_log = EventLog()
        self.event_log.append("=== Event Log Initialized ===")
        layout.addWidget(self.event_log)
        return widget

    def _style_list(self, widget: QListWidget) -> None:
        widget.setStyleSheet(f"""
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
            QListWidget::item:selected {{ background-color: {COLORS['background_light']}; }}
        """)

    def _on_breakthrough_clicked(self) -> None:
        if not self.engine or not self.engine.player:
            return
        self.engine.attempt_player_breakthrough(use_item=True)
        self._update_ui()

    def _on_gacha_clicked(self) -> None:
        if not self.engine or not self.engine.player:
            return
        self.engine.perform_gacha(count=3)
        self._inventory_signature = None
        self._update_ui()

    def _on_character_clicked(self, item: QListWidgetItem) -> None:
        if self.engine:
            self.engine.add_event("ui", f"📖 Selected character: {item.text().splitlines()[0]}")

    def _on_inventory_selected(self) -> None:
        if not self.engine or not self.engine.player:
            return
        selected = self.inventory_list.currentItem()
        if not selected:
            self.inventory_detail.clear()
            self.use_item_btn.setEnabled(False)
            return

        item_name = selected.data(Qt.UserRole)
        item = self.engine.player.inventory.get_item(item_name)
        if not item:
            return

        secondary = "<br>".join(f"• {effect}" for effect in item.secondary_effects) or "None"
        self.inventory_detail.setHtml(f"""
            <h3 style='color:{item.rarity.color}'>{item.name}</h3>
            <b>Type:</b> {item.item_type.value}<br>
            <b>Rarity:</b> {item.rarity.value}<br>
            <b>Quantity:</b> {item.quantity}<br>
            <b>Stage requirement:</b> {item.stage_requirement}<br>
            <b>Main effect:</b> {item.effect_description or 'None'}<br>
            <b>Secondary effects:</b><br>{secondary}<br><br>
            <b>Origin:</b> {item.origin or 'Unknown'}<br><br>
            {item.description}
        """)
        usable = item.item_type in {ItemType.CULTIVATION_PILL, ItemType.TECHNIQUE}
        usable = usable and item.can_use_at_stage(self.engine.player.cultivation.stage)
        self.use_item_btn.setEnabled(usable)

    def _on_use_item_clicked(self) -> None:
        if not self.engine or not self.engine.player:
            return
        selected = self.inventory_list.currentItem()
        if not selected:
            return

        item_name = selected.data(Qt.UserRole)
        used = self.engine.player.use_item(item_name)
        if used:
            self.engine.add_event(
                "item",
                f"🧪 {self.engine.player.name} used {used.name}. {used.effect_description}",
                {"item": used.to_dict()},
            )
            self._inventory_signature = None
            self._update_ui()

    def _setup_timer(self) -> None:
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._update_ui)
        self.timer.start(200)

    def _update_ui(self) -> None:
        if not self.engine:
            return

        game_time = self.engine.game_time
        self.time_label.setText(
            f"Day {game_time['day']}, Hour {game_time['hour']} | Tick {self.engine.current_tick}"
        )
        self._update_speed_buttons(self.engine.time_system.speed.value)

        self._update_world_ui()
        self._update_player_ui()
        self._refresh_inventory()
        self._display_new_events()

    def _update_world_ui(self) -> None:
        if not self.engine.world:
            return

        world = self.engine.world
        self.world_info.setText(
            f"<b>{world.name}</b> ({world.era})<br>"
            f"Regions: {len(world.regions)} | Sects: {len(world.sects)}<br>"
            f"Qi Density: {world.qi_density} | Aggressiveness: {world.aggressiveness}"
        )

        if self.regions_list.count() == 0:
            for region in world.regions:
                self.regions_list.addItem(
                    f"📍 {region.name} - {region.type} (Qi: {region.qi_density}, Danger: {region.danger_level})"
                )

        if self.sects_list.count() == 0:
            for sect in world.sects[:10]:
                self.sects_list.addItem(
                    f"⚔️ {sect['name']} - {sect['philosophy']} ({sect['character']})"
                )

    def _update_player_ui(self) -> None:
        if not self.engine.player:
            return

        player = self.engine.player
        chance = self.engine.cultivation_system.get_breakthrough_chance(
            player,
            player.inventory.get_breakthrough_bonus(player.cultivation.stage),
        ) if player.cultivation.can_breakthrough() else 0.0

        self.player_info_label.setText(f"""
            <table style='width:100%; font-size:12px;'>
                <tr><td><b>Name:</b></td><td>{player.name}</td></tr>
                <tr><td><b>Cultivation:</b></td><td>{player.cultivation.get_stage_name()} Lvl {player.cultivation.sublevel}</td></tr>
                <tr><td><b>Next:</b></td><td>{player.cultivation.get_next_stage_name()}</td></tr>
                <tr><td><b>Talent / Luck:</b></td><td>{player.talent} / {player.luck}</td></tr>
                <tr><td><b>HP / Qi:</b></td><td>{player.hp:.0f}/{player.max_hp:.0f} | {player.qi:.0f}/{player.max_qi:.0f}</td></tr>
                <tr><td><b>Path:</b></td><td>{player.cultivation.path}</td></tr>
                <tr><td><b>Techniques:</b></td><td>{len(player.techniques)}</td></tr>
                <tr><td><b>Inventory:</b></td><td>{player.inventory.used_slots}/{player.inventory.max_slots} slots ({len(player.inventory)} items)</td></tr>
                <tr><td><b>Breakthrough chance:</b></td><td>{chance * 100:.0f}%</td></tr>
            </table>
        """)
        self.player_progress_bar.setValue(int(player.cultivation.progress))
        self.breakthrough_btn.setEnabled(player.cultivation.can_breakthrough())

        self.characters_list.clear()
        if self.engine.world and hasattr(self.engine.world, "npcs"):
            for npc in self.engine.world.npcs[:10]:
                if npc.is_alive:
                    self.characters_list.addItem(
                        f"👤 {npc.name} - {npc.cultivation.get_stage_name()} Lvl {npc.cultivation.sublevel}\n"
                        f"Talent: {npc.talent} | Luck: {npc.luck} | Region: {npc.region_id} | "
                        f"Action: {npc.current_action.value if npc.current_action else 'idle'}"
                    )

    def _refresh_inventory(self) -> None:
        if not self.engine.player:
            return

        inventory = self.engine.player.inventory
        signature = tuple(
            (item.name, item.quantity, item.rarity.value, item.effect_value)
            for item in inventory
        )
        pity = self.engine.gacha_system.pity_counter
        self.inventory_summary_label.setText(
            f"Slots: {inventory.used_slots}/{inventory.max_slots} | Items: {len(inventory)} | Heavenly Debt: {pity}"
        )
        if signature == self._inventory_signature:
            return

        selected_name = None
        current = self.inventory_list.currentItem()
        if current:
            selected_name = current.data(Qt.UserRole)

        self.inventory_list.clear()
        for item in inventory:
            row = QListWidgetItem(
                f"{item.name} x{item.quantity} — {item.item_type.value} [{item.rarity.value}]"
            )
            row.setForeground(QColor(item.rarity.color))
            row.setData(Qt.UserRole, item.name)
            self.inventory_list.addItem(row)
            if item.name == selected_name:
                self.inventory_list.setCurrentItem(row)

        self._inventory_signature = signature
        self._on_inventory_selected()

    def _display_new_events(self) -> None:
        for event in self.engine.get_events(50):
            event_id = int(event.get("id", 0))
            if event_id in self._displayed_events:
                continue
            self.event_log.append(f"[Tick {event.get('tick', '?')}] {event['message']}")
            self._displayed_events.add(event_id)
