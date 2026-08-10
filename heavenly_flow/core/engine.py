"""
Main game engine for Heavenly Flow.
Coordinates time, cultivation, procedural events, gacha and world simulation.
"""

from __future__ import annotations

import logging
from typing import Optional

from core.config import LOG_MAX_ENTRIES
from core.time_system import TimeSpeed, TimeSystem
from systems.cultivation import CultivationSystem
from systems.event_chains import EventChainSystem
from systems.items import GachaSystem, Item, get_item_by_name
from systems.random_events import GameEvent, generate_random_event

logger = logging.getLogger(__name__)


class GameEngine:
    """Central coordinator and the only gameplay API used by the GUI."""

    def __init__(self):
        self.time_system = TimeSystem()
        self.cultivation_system = CultivationSystem()
        self.gacha_system = GachaSystem()
        self.event_chain_system = EventChainSystem()

        self.database = None
        self.world = None
        self.player = None

        self._event_log: list[dict] = []
        self._event_sequence = 0
        self._is_initialized = False
        self._last_save_tick = 0
        self._last_breakthrough_ready_state: Optional[tuple[int, int]] = None

        self.time_system.register_tick_callback(self._on_tick)

    def initialize(self, seed: Optional[str] = None, selected_bonuses: Optional[list] = None) -> bool:
        logger.info("Initializing Heavenly Flow engine...")
        try:
            from data.database import Database
            from world.generator import WorldGenerator

            self.database = Database()
            self.database.connect()
            self.database.initialize_schema()

            generator = WorldGenerator(self.database, seed)
            self.world = generator.generate_world(engine=self)
            self.player = self._create_player(selected_bonuses or [])

            logger.info("World generated: %s", self.world.name)
            logger.info("Regions: %s, Sects: %s", len(self.world.regions), len(self.world.sects))
            logger.info("Player created: %s, Stage: %s", self.player.name, self.player.cultivation.get_stage_name())

            self._is_initialized = True
            return True
        except Exception as exc:
            logger.error("Initialization failed: %s", exc, exc_info=True)
            return False

    def _create_player(self, selected_bonuses: list) -> "Player":
        import random
        from characters.player import Player

        player_names = ["Wei Wuxian", "Lan Wangji", "Xie Lian", "Hua Cheng", "Shen Qingqiu"]
        starting_region_id = self.world.regions[0].id if self.world and self.world.regions else 1
        player = Player(
            name=random.choice(player_names),
            region_id=starting_region_id,
            talent=50,
            luck=50,
        )

        self._apply_player_bonuses(player, selected_bonuses)

        if "ancient_memory" in selected_bonuses:
            player.add_technique({
                "name": "Ancient Breathing Technique",
                "multiplier": 1.2,
                "tier": 1,
            })

        starter = get_item_by_name("basic_spirit_stone")
        if starter:
            player.add_item(starter)

        return player

    def _apply_player_bonuses(self, player: "Player", bonuses: list) -> None:
        bonus_effects = {
            "heavenly_root": {"cultivation_speed": 0.2, "breakthrough_chance": -0.1},
            "divine_body": {"hp_bonus": 0.3, "defense_bonus": 0.15},
            "sword_heart": {"sword_damage": 0.25, "sword_path_discount": True},
            "fortune_blessing": {"luck": 0.15, "event_quality": 0.1},
            "ancient_memory": {"start_technique": True, "exp_bonus": 0.1},
            "spirit_sight": {"qi_vision": True, "treasure_find": 0.2},
        }

        for bonus_id in bonuses:
            effects = bonus_effects.get(bonus_id)
            if not effects:
                continue

            if "hp_bonus" in effects:
                player.max_hp *= 1 + effects["hp_bonus"]
                player.hp = player.max_hp
            if "cultivation_speed" in effects:
                player.cultivation_speed_bonus += effects["cultivation_speed"]
            if "breakthrough_chance" in effects:
                player.breakthrough_chance_bonus += effects["breakthrough_chance"]
            if effects.get("sword_path_discount"):
                player.preferred_path = "Sword"
                player.cultivation.path = "Sword"
            if "luck" in effects:
                player.luck = min(100, player.luck + int(effects["luck"] * 100))
            if effects.get("qi_vision"):
                player.has_qi_vision = True

    def _on_tick(self, tick: int) -> None:
        self._process_simulation(tick)
        if tick % 100 == 0 and tick != self._last_save_tick:
            self._save_game()
            self._last_save_tick = tick

    def _get_player_region_context(self) -> tuple[int, dict]:
        qi_density = 5
        context = {
            "region": getattr(self.player, "region_id", None),
            "region_name": "the surrounding region",
            "qi_density": 5,
            "danger": 5,
        }

        if self.world and self.world.regions and self.player:
            for region in self.world.regions:
                if region.id == self.player.region_id:
                    qi_density = region.qi_density
                    context.update({
                        "region_name": region.name,
                        "qi_density": region.qi_density,
                        "danger": region.danger_level,
                    })
                    break

        if self.player and self.player.sect_id and self.world:
            for sect in self.world.sects:
                if sect.get("id") == self.player.sect_id:
                    context["sect"] = sect.get("name")
                    break

        return qi_density, context

    def _process_simulation(self, tick: int) -> None:
        from core.config import LAYER_INTERVALS

        if self.player and self.player.is_alive and tick % LAYER_INTERVALS["personal"] == 0:
            qi_density, event_context = self._get_player_region_context()

            # Ordinary cultivation is state progression, not a journal event.
            self.player.cultivate_tick(qi_density=qi_density)

            # Existing causal chains resolve before a new unrelated event is considered.
            chain_events = self.event_chain_system.update(
                current_tick=tick,
                character_name=self.player.name,
                character_stage=self.player.cultivation.stage,
                character_talent=self.player.talent / 100.0,
                character_luck=self.player.luck / 100.0,
                context=event_context,
            )
            for event in chain_events:
                self._publish_procedural_event(event, allow_chain_start=False)

            event = generate_random_event(
                character_name=self.player.name,
                character_stage=self.player.cultivation.stage,
                character_talent=self.player.talent / 100.0,
                character_luck=self.player.luck / 100.0,
                current_tick=tick,
                context=event_context,
            )
            if event:
                self._publish_procedural_event(event, allow_chain_start=True)

            self._announce_breakthrough_if_ready()

        if self.world and tick % LAYER_INTERVALS["personal"] == 0:
            npc_results = self.world.simulate_personal_layer(tick=tick, engine=self)
            for event_data in npc_results.get("events", [])[:4]:
                self.add_event(**event_data)

        if self.world and tick % LAYER_INTERVALS["faction"] == 0:
            faction_results = self.world.simulate_faction_layer()
            for event_data in faction_results.get("events", [])[:2]:
                self.add_event(**event_data)

        if self.world and tick % LAYER_INTERVALS["regional"] == 0:
            regional_results = self.world.simulate_regional_layer()
            for event_data in regional_results.get("events", [])[:2]:
                self.add_event(**event_data)

        if self.world and tick % LAYER_INTERVALS["cosmological"] == 0:
            cosmological_results = self.world.simulate_cosmological_layer()
            for event_data in cosmological_results.get("events", []):
                self.add_event(**event_data)

    def _publish_procedural_event(self, event: GameEvent, allow_chain_start: bool) -> None:
        self._apply_procedural_event_effects(event)
        if allow_chain_start:
            self.event_chain_system.maybe_start_chain(event, self.current_tick)

        prefix = event.to_log_string().replace(f"[Tick {event.timestamp}] ", "")
        self.add_event(
            event_type=event.event_type.value,
            message=prefix,
            data=event.to_dict(),
        )

    def _apply_procedural_event_effects(self, event: GameEvent) -> None:
        if not self.player:
            return

        data = event.data
        progress_delta = float(data.get("progress_delta", 0.0) or 0.0)
        if progress_delta:
            self.player.cultivation.add_progress(progress_delta)

        hp_delta = float(data.get("hp_delta", 0.0) or 0.0)
        if hp_delta < 0:
            self.player.take_damage(abs(hp_delta))
        elif hp_delta > 0:
            self.player.heal(hp_delta)

        reward_data = data.get("reward_item")
        if reward_data:
            reward = Item.from_dict(reward_data)
            data["reward_added"] = self.player.add_item(reward)

    def _announce_breakthrough_if_ready(self) -> None:
        if not self.player:
            return

        cult = self.player.cultivation
        if not cult.can_breakthrough():
            self._last_breakthrough_ready_state = None
            return

        state = (cult.stage, cult.sublevel)
        if self._last_breakthrough_ready_state == state:
            return

        self._last_breakthrough_ready_state = state
        chance = self.cultivation_system.get_breakthrough_chance(self.player)
        self.add_event(
            event_type="breakthrough_ready",
            message=(
                f"✨ {self.player.name} is ready to break through to {cult.get_next_stage_name()} "
                f"(base prepared chance {chance * 100:.0f}%)."
            ),
            data={
                "character_id": self.player.id,
                "stage": cult.stage,
                "sublevel": cult.sublevel,
                "next": cult.get_next_stage_name(),
            },
        )

    def attempt_player_breakthrough(self, use_item: bool = True) -> tuple[bool, str]:
        if not self.player:
            return False, "Player is not initialized"

        success, message = self.player.attempt_breakthrough(
            cultivation_system=self.cultivation_system,
            use_items=use_item,
        )
        self._last_breakthrough_ready_state = None
        self.add_event(
            event_type="breakthrough" if success else "breakthrough_fail",
            message=("✅ " if success else "❌ ") + message,
            data={
                "character_id": self.player.id,
                "stage": self.player.cultivation.stage,
                "sublevel": self.player.cultivation.sublevel,
                "success": success,
            },
        )
        return success, message

    def perform_gacha(self, count: int = 3) -> list[Item]:
        if not self.player:
            return []

        rolled = self.gacha_system.pull(
            count=count,
            luck=self.player.luck,
            stage=self.player.cultivation.stage,
        )
        obtained: list[Item] = []
        rejected: list[str] = []
        for item in rolled:
            if self.player.add_item(item):
                obtained.append(item)
            else:
                rejected.append(item.name)

        names = ", ".join(f"{item.name} [{item.rarity.value}]" for item in obtained) or "nothing (inventory full)"
        message = f"🎰 Heavenly Eye revealed: {names}. Heavenly Debt: {self.gacha_system.pity_counter}."
        if rejected:
            message += f" Inventory full: {', '.join(rejected)}."
        self.add_event(
            event_type="gacha",
            message=message,
            data={
                "items": [item.to_dict() for item in obtained],
                "pity": self.gacha_system.pity_counter,
            },
        )
        return obtained

    def start(self, speed: TimeSpeed = TimeSpeed.X1) -> None:
        if not self._is_initialized:
            logger.error("Engine not initialized")
            return
        self.time_system.resume(speed)
        if self.player:
            self.player.set_time_speed(speed.value)

    def pause(self) -> None:
        self.set_speed(TimeSpeed.PAUSED)

    def set_speed(self, speed: TimeSpeed) -> None:
        self.time_system.set_speed(speed)
        if self.player:
            self.player.set_time_speed(speed.value)

    def update(self) -> int:
        if not self._is_initialized:
            return 0
        ticks_to_process = self.time_system.update() or 0
        for _ in range(ticks_to_process):
            self.time_system.advance_tick()
        return ticks_to_process

    def add_event(self, event_type: str, message: str, data: Optional[dict] = None) -> None:
        self._event_sequence += 1
        event = {
            "id": self._event_sequence,
            "tick": self.time_system.current_tick,
            "game_hours": self.time_system.game_hours,
            "type": event_type,
            "message": message,
            "data": data or {},
        }
        self._event_log.append(event)
        if len(self._event_log) > LOG_MAX_ENTRIES:
            self._event_log = self._event_log[-LOG_MAX_ENTRIES:]

    def get_events(self, limit: int = 50) -> list[dict]:
        return self._event_log[-limit:]

    def clear_events(self) -> None:
        self._event_log.clear()

    def _save_game(self) -> None:
        if self.database:
            # Persistence of the full new state is intentionally kept for the next iteration.
            logger.debug("Autosave checkpoint reached")

    def shutdown(self) -> None:
        self.pause()
        if self.database:
            self.database.close()
        self._is_initialized = False

    @property
    def is_running(self) -> bool:
        return self._is_initialized and not self.time_system.is_paused

    @property
    def current_tick(self) -> int:
        return self.time_system.current_tick

    @property
    def game_time(self) -> dict:
        return self.time_system.get_day_info()
