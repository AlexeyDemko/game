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
    QSplitter,
    QTabWidget,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from systems.items import ItemType
from ui.styles import COLORS, FONTS, RADIUS, SPACING
from ui.widgets import ActionButton, CultivationBar, EventLog, InfoCard, TitleLabel
from ui.world_map import WorldMapWidget


class MainWindow(QMainWindow):
    """Main application window. Gameplay mutations go through GameEngine."""

    time_speed_changed = Signal(str)

    def __init__(self, engine=None):
        super().__init__()
        self.engine = engine
        self._displayed_events: set[int] = set()
        self._inventory_signature = None
        self._characters_signature = None
        self._selected_npc_id = None
        self._selected_npc_log_signature = None
        self._selected_region_id = None

        self.setWindowTitle("Heavenly Flow - 天道流转")
        self.setMinimumSize(1250, 820)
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
        self.tabs.addTab(self._create_events_tab(), "📜 Chronicle")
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

        self.world_info = QLabel("World information will appear here...")
        self.world_info.setTextFormat(Qt.RichText)
        self.world_info.setWordWrap(True)
        self.world_info.setStyleSheet(f"color: {COLORS['text_secondary']}; font-size: 14px;")
        layout.addWidget(self.world_info)

        splitter = QSplitter(Qt.Horizontal)
        self.world_map = WorldMapWidget()
        self.world_map.regionSelected.connect(self._on_region_selected)
        splitter.addWidget(self.world_map)

        region_group = QGroupBox("Region Insight")
        region_layout = QVBoxLayout(region_group)
        self.region_detail = QTextEdit()
        self.region_detail.setReadOnly(True)
        self.region_detail.setStyleSheet(f"""
            QTextEdit {{
                background-color: {COLORS['background_medium']};
                color: {COLORS['text_secondary']};
                border: 1px solid {COLORS['border']};
                padding: {SPACING['sm']}px;
            }}
        """)
        region_layout.addWidget(self.region_detail)

        self.regions_list = QListWidget()
        self._style_list(self.regions_list)
        self.regions_list.itemClicked.connect(self._on_region_list_clicked)
        region_layout.addWidget(QLabel("<b>Known Geography</b>"))
        region_layout.addWidget(self.regions_list)
        splitter.addWidget(region_group)

        splitter.setStretchFactor(0, 4)
        splitter.setStretchFactor(1, 2)
        layout.addWidget(splitter, 1)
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

        player_panel = QGroupBox("👤 Player Character")
        player_layout = QVBoxLayout(player_panel)
        self.player_info_label = QLabel("Player information will appear here...")
        self.player_info_label.setTextFormat(Qt.RichText)
        self.player_info_label.setWordWrap(True)
        self.player_info_label.setStyleSheet(f"color: {COLORS['text_primary']}; padding: {SPACING['sm']}px;")
        player_layout.addWidget(self.player_info_label)

        player_layout.addWidget(QLabel("<b>Cultivation — Inner Sea</b>"))
        self.player_progress_bar = CultivationBar()
        player_layout.addWidget(self.player_progress_bar)

        self.cultivation_flow_label = QLabel("Qi Flow: Steady")
        self.cultivation_flow_label.setStyleSheet(
            f"color:{COLORS['accent_jade']}; font-family:{FONTS['mono']}; font-size:12px;"
        )
        player_layout.addWidget(self.cultivation_flow_label)

        milestones = QLabel("0% · Opening meridians     25% · Gathering Qi     50% · Refining     75% · Stabilizing     100% · Breakthrough")
        milestones.setWordWrap(True)
        milestones.setStyleSheet(f"color:{COLORS['text_muted']}; font-size:11px;")
        player_layout.addWidget(milestones)

        actions_layout = QHBoxLayout()
        self.breakthrough_btn = ActionButton("✨ Breakthrough", color_type="success")
        self.breakthrough_btn.clicked.connect(self._on_breakthrough_clicked)
        self.breakthrough_btn.setEnabled(False)
        actions_layout.addWidget(self.breakthrough_btn)

        self.gacha_btn = ActionButton("👁 Heavenly Eye — Dormant", color_type="warning")
        self.gacha_btn.clicked.connect(self._on_gacha_clicked)
        self.gacha_btn.setEnabled(False)
        actions_layout.addWidget(self.gacha_btn)
        player_layout.addLayout(actions_layout)
        layout.addWidget(player_panel)

        npc_splitter = QSplitter(Qt.Horizontal)

        npcs_group = QGroupBox("🌟 People You Have Met")
        npcs_layout = QVBoxLayout(npcs_group)
        self.known_npc_hint = QLabel("The world is full of people, but their stories become visible only after your paths cross.")
        self.known_npc_hint.setWordWrap(True)
        self.known_npc_hint.setStyleSheet(f"color:{COLORS['text_muted']};")
        npcs_layout.addWidget(self.known_npc_hint)
        self.characters_list = QListWidget()
        self._style_list(self.characters_list)
        self.characters_list.itemClicked.connect(self._on_character_clicked)
        npcs_layout.addWidget(self.characters_list)
        npc_splitter.addWidget(npcs_group)

        fate_group = QGroupBox("📖 NPC Fate")
        fate_layout = QVBoxLayout(fate_group)
        self.npc_profile = QTextEdit()
        self.npc_profile.setReadOnly(True)
        self.npc_profile.setMaximumHeight(190)
        self.npc_profile.setStyleSheet(f"""
            QTextEdit {{
                background-color: {COLORS['background_medium']};
                color: {COLORS['text_secondary']};
                border: 1px solid {COLORS['border']};
            }}
        """)
        fate_layout.addWidget(self.npc_profile)

        self.track_npc_btn = ActionButton("⭐ Track This Fate", color_type="accent")
        self.track_npc_btn.clicked.connect(self._on_track_npc_clicked)
        self.track_npc_btn.setEnabled(False)
        fate_layout.addWidget(self.track_npc_btn)

        self.npc_event_log = EventLog()
        self.npc_event_log.setPlaceholderText("Select an acquaintance to read their life chronicle.")
        fate_layout.addWidget(self.npc_event_log)
        npc_splitter.addWidget(fate_group)

        npc_splitter.setStretchFactor(0, 2)
        npc_splitter.setStretchFactor(1, 4)
        layout.addWidget(npc_splitter, 1)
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
        title = QLabel("<b>Player & World Chronicle</b> — NPC routine lives are intentionally kept in their personal Fate logs.")
        title.setStyleSheet(f"color:{COLORS['text_secondary']};")
        layout.addWidget(title)
        self.event_log = EventLog()
        self.event_log.append("=== Main Chronicle Initialized ===")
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
        self.engine.perform_gacha(count=1)
        self._inventory_signature = None
        self._update_ui()

    def _on_character_clicked(self, item: QListWidgetItem) -> None:
        npc_id = item.data(Qt.UserRole)
        if npc_id is None:
            return
        self._selected_npc_id = int(npc_id)
        self._selected_npc_log_signature = None
        self._update_selected_npc()

    def _on_track_npc_clicked(self) -> None:
        if not self.engine or self._selected_npc_id is None:
            return
        self.engine.toggle_track_npc(self._selected_npc_id)
        self._characters_signature = None
        self._update_selected_npc()

    def _on_region_selected(self, region_id: int) -> None:
        self._selected_region_id = int(region_id)
        self._update_region_detail()

    def _on_region_list_clicked(self, item: QListWidgetItem) -> None:
        region_id = item.data(Qt.UserRole)
        if region_id is not None:
            self._on_region_selected(int(region_id))
            self.world_map.selected_region_id = int(region_id)
            self.world_map.update()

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
        self._refresh_known_npcs()
        self._refresh_inventory()
        self._display_new_events()

    def _update_world_ui(self) -> None:
        if not self.engine.world:
            return

        world = self.engine.world
        self.world_info.setText(
            f"<b>{world.name}</b> ({world.era}) &nbsp; • &nbsp; "
            f"Regions: {len(world.regions)} &nbsp; • &nbsp; Sects: {len(world.sects)} &nbsp; • &nbsp; "
            f"Qi Density: {world.qi_density} &nbsp; • &nbsp; Aggressiveness: {world.aggressiveness}"
        )

        self.world_map.set_world(world, self.engine.player)
        self.world_map.set_known_npcs({npc.id for npc in self.engine.get_known_npcs()})
        tracked = set(self.engine.player.tracked_npcs) if self.engine.player else set()
        self.world_map.set_tracked_npcs(tracked)

        if self.regions_list.count() == 0:
            for region in world.regions:
                row = QListWidgetItem(
                    f"📍 {region.name}\n{region.type} • {region.element} • Qi {region.qi_density} • Danger {region.danger_level}"
                )
                row.setData(Qt.UserRole, region.id)
                self.regions_list.addItem(row)

        if self.sects_list.count() == 0:
            for sect in world.sects[:10]:
                self.sects_list.addItem(
                    f"⚔️ {sect['name']} - {sect['philosophy']} ({sect['character']})"
                )

        if self._selected_region_id is None and self.engine.player:
            self._selected_region_id = self.engine.player.region_id
            self.world_map.selected_region_id = self._selected_region_id
        self._update_region_detail()

    def _update_region_detail(self) -> None:
        if not self.engine or not self.engine.world or self._selected_region_id is None:
            return
        region = next((r for r in self.engine.world.regions if r.id == self._selected_region_id), None)
        if not region:
            return

        npc_count = sum(1 for npc in self.engine.world.npcs if npc.is_alive and npc.region_id == region.id)
        known_count = sum(1 for npc in self.engine.get_known_npcs() if npc.is_alive and npc.region_id == region.id)
        connected_names = [
            self.engine.get_region_name(region_id) for region_id in region.connections
        ]
        resources = ", ".join(region.resources) or "Unknown"
        connections = ", ".join(connected_names) or "None"
        player_here = self.engine.player and self.engine.player.region_id == region.id

        self.region_detail.setHtml(f"""
            <h2 style='color:{COLORS['accent_jade']}'>{region.name}</h2>
            <b>Landscape:</b> {region.type}<br>
            <b>Element:</b> {region.element}<br>
            <b>Qi density:</b> {region.qi_density}/10<br>
            <b>Danger:</b> {region.danger_level}/10<br>
            <b>Resources:</b> {resources}<br>
            <b>Hidden locations:</b> {region.hidden_locations}<br>
            <b>Connected to:</b> {connections}<br><br>
            <b>Living cultivators here:</b> {npc_count}<br>
            <b>You have met:</b> {known_count}<br>
            <b>Your presence:</b> {'You are here.' if player_here else 'You are elsewhere.'}
        """)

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
        self.player_progress_bar.set_target_progress(player.cultivation.progress)
        gain = player.last_cultivation_gain
        self.cultivation_flow_label.setText(
            f"Qi Flow: {player.cultivation_flow_state}  ×{player.cultivation_flow:.2f}   "
            f"Natural gain: +{gain:.3f}% / game hour"
        )
        self.breakthrough_btn.setEnabled(player.cultivation.can_breakthrough())

        eye_ready = self.engine.is_heavenly_eye_available()
        self.gacha_btn.setEnabled(eye_ready)
        self.gacha_btn.setText("👁 Observe Fate — Omen Present" if eye_ready else "👁 Heavenly Eye — Dormant")
        self.gacha_btn.setToolTip(self.engine.heavenly_eye_status())

    def _refresh_known_npcs(self) -> None:
        if not self.engine or not self.engine.player:
            return

        known = self.engine.get_known_npcs()
        signature = tuple(
            (
                npc.id,
                npc.region_id,
                npc.cultivation.stage,
                npc.cultivation.sublevel,
                npc.is_alive,
                npc.id in self.engine.player.tracked_npcs,
            )
            for npc in known
        )
        self.known_npc_hint.setVisible(not bool(known))

        if signature != self._characters_signature:
            selected_id = self._selected_npc_id
            self.characters_list.clear()
            for npc in known:
                tracked = "⭐ " if npc.id in self.engine.player.tracked_npcs else ""
                fated_hint = " • unusual presence" if npc.is_fated else ""
                row = QListWidgetItem(
                    f"{tracked}👤 {npc.name} — {npc.cultivation.get_stage_name()} Lvl {npc.cultivation.sublevel}\n"
                    f"{self.engine.get_region_name(npc.region_id)} • Talent {npc.talent} • Luck {npc.luck}{fated_hint}"
                )
                row.setData(Qt.UserRole, npc.id)
                self.characters_list.addItem(row)
                if npc.id == selected_id:
                    self.characters_list.setCurrentItem(row)
            self._characters_signature = signature

        if self._selected_npc_id is not None:
            self._update_selected_npc()

    def _update_selected_npc(self) -> None:
        if not self.engine or self._selected_npc_id is None:
            return
        npc = self.engine.get_npc_by_id(self._selected_npc_id)
        if not npc:
            return

        sect_name = "Unaffiliated"
        if npc.sect_id and self.engine.world:
            sect = next((s for s in self.engine.world.sects if s.get("id") == npc.sect_id), None)
            if sect:
                sect_name = sect.get("name", sect_name)

        traits = ", ".join(trait.value for trait in npc.personality_traits) or "unknown"
        goals = ", ".join(npc.goals) or "unknown"
        action = npc.current_action.value if npc.current_action else "idle"
        tracked = npc.id in self.engine.player.tracked_npcs

        self.npc_profile.setHtml(f"""
            <h3 style='color:{COLORS['accent_jade']}'>{'⭐ ' if tracked else ''}{npc.name}</h3>
            <b>Status:</b> {'Alive' if npc.is_alive else 'Dead'}<br>
            <b>Cultivation:</b> {npc.cultivation.get_stage_name()} Lvl {npc.cultivation.sublevel} ({npc.cultivation.progress:.1f}%)<br>
            <b>Region:</b> {self.engine.get_region_name(npc.region_id)}<br>
            <b>Sect:</b> {sect_name}<br>
            <b>Talent / Luck:</b> {npc.talent} / {npc.luck}<br>
            <b>Personality:</b> {traits}<br>
            <b>Goals:</b> {goals}<br>
            <b>Current action:</b> {action}
        """)

        self.track_npc_btn.setEnabled(True)
        self.track_npc_btn.setText("★ Stop Tracking" if tracked else "⭐ Track This Fate")

        events = self.engine.get_npc_events(npc.id, 120)
        log_signature = tuple(event["id"] for event in events)
        if log_signature != self._selected_npc_log_signature:
            self.npc_event_log.clear()
            for event in events:
                self.npc_event_log.append(f"[Tick {event['tick']}] {event['message']}")
            self._selected_npc_log_signature = log_signature

    def _refresh_inventory(self) -> None:
        if not self.engine.player:
            return

        inventory = self.engine.player.inventory
        signature = tuple(
            (item.name, item.quantity, item.rarity.value, item.effect_value)
            for item in inventory
        )
        pity = self.engine.gacha_system.pity_counter
        eye_state = "OMEN READY" if self.engine.is_heavenly_eye_available() else "dormant"
        self.inventory_summary_label.setText(
            f"Slots: {inventory.used_slots}/{inventory.max_slots} | Items: {len(inventory)} | "
            f"Heavenly Debt: {pity} | Heavenly Eye: {eye_state}"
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
        for event in self.engine.get_events(80):
            event_id = int(event.get("id", 0))
            if event_id in self._displayed_events:
                continue
            self.event_log.append(f"[Tick {event.get('tick', '?')}] {event['message']}")
            self._displayed_events.add(event_id)
