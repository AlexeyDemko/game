"""
Main game engine for Heavenly Flow.
Coordinates time, cultivation, procedural events, Heavenly Eye and world simulation.
"""

from __future__ import annotations

import logging
import random
from typing import Optional

from core.config import (
    LOG_MAX_ENTRIES,
    PLAYER_NPC_ENCOUNTER_CHANCE_PER_TICK,
    PLAYER_NPC_ENCOUNTER_COOLDOWN_TICKS,
)
from core.time_system import TimeSpeed, TimeSystem
from systems.cultivation import CultivationSystem
from systems.event_chains import EventChainSystem
from systems.items import GachaSystem, Item, get_item_by_name
from systems.random_events import EventType, GameEvent, generate_random_event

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

        # The main chronicle contains the player and world. NPC lives are kept
        # separately so a busy world does not bury the player's story.
        self._event_log: list[dict] = []
        self._npc_event_logs: dict[int, list[dict]] = {}
        self._known_npc_ids: set[int] = set()
        self._event_sequence = 0

        self._is_initialized = False
        self._last_save_tick = 0
        self._last_breakthrough_ready_state: Optional[tuple[int, int]] = None
        self._last_npc_encounter_tick = -10_000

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
            self.gacha_system.initialize_clock(self.current_tick)
            self._initialize_npc_timelines()

            logger.info("World generated: %s", self.world.name)
            logger.info("Regions: %s, Sects: %s", len(self.world.regions), len(self.world.sects))
            logger.info("Player created: %s, Stage: %s", self.player.name, self.player.cultivation.get_stage_name())

            self._is_initialized = True
            return True
        except Exception as exc:
            logger.error("Initialization failed: %s", exc, exc_info=True)
            return False

    def _create_player(self, selected_bonuses: list) -> "Player":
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

    def _initialize_npc_timelines(self) -> None:
        if not self.world:
            return
        for npc in self.world.npcs:
            self.add_npc_event(
                npc.id,
                "life_beginning",
                (
                    f"{npc.name} entered the chronicle in {self.get_region_name(npc.region_id)} — "
                    f"{npc.cultivation.get_stage_name()} Level {npc.cultivation.sublevel}, "
                    f"talent {npc.talent}."
                ),
                {
                    "character_id": npc.id,
                    "region_id": npc.region_id,
                    "stage": npc.cultivation.stage,
                    "sublevel": npc.cultivation.sublevel,
                },
            )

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
            "nearby_npcs": [],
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

            context["nearby_npcs"] = [
                {
                    "id": npc.id,
                    "name": npc.name,
                    "stage": npc.cultivation.stage,
                    "sublevel": npc.cultivation.sublevel,
                }
                for npc in self.world.npcs
                if npc.is_alive and npc.region_id == self.player.region_id
            ]

        if self.player and self.player.sect_id and self.world:
            for sect in self.world.sects:
                if sect.get("id") == self.player.sect_id:
                    context["sect"] = sect.get("name")
                    break

        return qi_density, context

    def _process_simulation(self, tick: int) -> None:
        from core.config import LAYER_INTERVALS

        if self.gacha_system.update(tick):
            self.add_event(
                "heavenly_eye_omen",
                "👁 The Heavenly Eye has opened. For a brief moment, fate can be observed.",
                {"available": True},
            )

        if self.player and self.player.is_alive and tick % LAYER_INTERVALS["personal"] == 0:
            qi_density, event_context = self._get_player_region_context()

            # Ordinary cultivation changes state silently. Its rhythm is shown by
            # the cultivation UI rather than being spammed into the chronicle.
            self.player.cultivate_tick(qi_density=qi_density)

            self._maybe_player_npc_encounter(tick)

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
            for event_data in npc_results.get("events", []):
                data = dict(event_data.get("data", {}) or {})
                npc_id = data.get("character_id")
                if npc_id is None:
                    continue
                self.add_npc_event(
                    int(npc_id),
                    event_data.get("event_type", "npc_action"),
                    event_data.get("message", ""),
                    data,
                )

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

    def _maybe_player_npc_encounter(self, tick: int) -> None:
        if not self.player or not self.world:
            return
        if tick - self._last_npc_encounter_tick < PLAYER_NPC_ENCOUNTER_COOLDOWN_TICKS:
            return

        nearby = [
            npc for npc in self.world.npcs
            if npc.is_alive and npc.region_id == self.player.region_id
        ]
        if not nearby:
            return

        unknown = [npc for npc in nearby if npc.id not in self._known_npc_ids]
        # New faces are preferred so the character roster unfolds naturally.
        chance = PLAYER_NPC_ENCOUNTER_CHANCE_PER_TICK * (1.7 if unknown else 1.0)
        if random.random() >= chance:
            return

        npc = random.choice(unknown or nearby)
        self._last_npc_encounter_tick = tick
        is_new = npc.id not in self._known_npc_ids
        self._known_npc_ids.add(npc.id)

        if is_new:
            traits = ", ".join(trait.value for trait in npc.personality_traits[:2]) or "reserved"
            self.add_event(
                "npc_encounter",
                (
                    f"🤝 In {self.get_region_name(npc.region_id)}, {self.player.name} crossed paths with "
                    f"{npc.name}, a {npc.cultivation.get_stage_name()} cultivator. "
                    f"Something about them seemed {traits}. Their fate is now visible in Characters."
                ),
                {"other_character_id": npc.id, "region_id": npc.region_id, "new_acquaintance": True},
            )
            npc_message = f"{npc.name} first encountered {self.player.name} in {self.get_region_name(npc.region_id)}."
        else:
            npc_message = f"{npc.name} crossed paths with {self.player.name} again in {self.get_region_name(npc.region_id)}."

        self.add_npc_event(
            npc.id,
            "met_player",
            npc_message,
            {"character_id": npc.id, "region_id": npc.region_id},
        )

    def _publish_procedural_event(self, event: GameEvent, allow_chain_start: bool) -> None:
        self._apply_procedural_event_effects(event)
        if allow_chain_start:
            self.event_chain_system.maybe_start_chain(event, self.current_tick)

        other_id = event.data.get("other_character_id")
        if other_id is not None:
            npc = self.get_npc_by_id(int(other_id))
            if npc:
                was_unknown = npc.id not in self._known_npc_ids
                self._known_npc_ids.add(npc.id)
                self.add_npc_event(
                    npc.id,
                    "met_player",
                    f"{npc.name} became involved in {self.player.name}'s event: {event.title}.",
                    {"character_id": npc.id, "player_event": event.to_dict()},
                )
                if was_unknown:
                    event.data["new_acquaintance"] = True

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

    def is_heavenly_eye_available(self) -> bool:
        return self.gacha_system.is_available(self.current_tick)

    def heavenly_eye_status(self) -> str:
        if self.is_heavenly_eye_available():
            return "The omen is present. Fate can be observed now."
        return "The heavens are silent. The next omen cannot be forced."

    def perform_gacha(self, count: int = 1) -> list[Item]:
        if not self.player:
            return []
        if not self.gacha_system.is_available(self.current_tick):
            return []

        # One omen = one vision. The rarity and pity system carry the excitement,
        # rather than allowing repeated multi-pulls.
        rolled = self.gacha_system.pull(
            count=1,
            luck=self.player.luck,
            stage=self.player.cultivation.stage,
        )
        self.gacha_system.consume_opportunity(self.current_tick)

        obtained: list[Item] = []
        rejected: list[str] = []
        for item in rolled:
            if self.player.add_item(item):
                obtained.append(item)
            else:
                rejected.append(item.name)

        names = ", ".join(f"{item.name} [{item.rarity.value}]" for item in obtained) or "nothing tangible"
        message = f"👁 Heavenly Eye revealed: {names}. Heavenly Debt: {self.gacha_system.pity_counter}."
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

    def get_region_name(self, region_id: int) -> str:
        if self.world:
            for region in self.world.regions:
                if region.id == region_id:
                    return region.name
        return f"Region {region_id}"

    def get_npc_by_id(self, npc_id: int):
        if not self.world:
            return None
        for npc in self.world.npcs:
            if npc.id == npc_id:
                return npc
        return None

    def get_known_npcs(self) -> list:
        if not self.world:
            return []
        return [npc for npc in self.world.npcs if npc.id in self._known_npc_ids]

    def is_npc_known(self, npc_id: int) -> bool:
        return npc_id in self._known_npc_ids

    def toggle_track_npc(self, npc_id: int) -> bool:
        if not self.player or npc_id not in self._known_npc_ids:
            return False
        npc = self.get_npc_by_id(npc_id)
        if not npc:
            return False

        if npc_id in self.player.tracked_npcs:
            self.player.remove_tracked_npc(npc_id)
            npc.tracked_by_player = False
            return False

        if self.player.add_tracked_npc(npc_id):
            npc.tracked_by_player = True
            return True
        return False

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

    def _build_event(self, event_type: str, message: str, data: Optional[dict] = None) -> dict:
        self._event_sequence += 1
        return {
            "id": self._event_sequence,
            "tick": self.time_system.current_tick,
            "game_hours": self.time_system.game_hours,
            "type": event_type,
            "message": message,
            "data": data or {},
        }

    def add_event(self, event_type: str, message: str, data: Optional[dict] = None) -> None:
        """Add a player/world event to the main chronicle."""
        event = self._build_event(event_type, message, data)
        self._event_log.append(event)
        if len(self._event_log) > LOG_MAX_ENTRIES:
            self._event_log = self._event_log[-LOG_MAX_ENTRIES:]

    def add_npc_event(self, npc_id: int, event_type: str, message: str, data: Optional[dict] = None) -> None:
        """Append an event to one NPC's private life timeline."""
        event = self._build_event(event_type, message, data)
        timeline = self._npc_event_logs.setdefault(int(npc_id), [])
        timeline.append(event)
        if len(timeline) > LOG_MAX_ENTRIES:
            self._npc_event_logs[int(npc_id)] = timeline[-LOG_MAX_ENTRIES:]

    def get_events(self, limit: int = 50) -> list[dict]:
        return self._event_log[-limit:]

    def get_npc_events(self, npc_id: int, limit: int = 100) -> list[dict]:
        return self._npc_event_logs.get(int(npc_id), [])[-limit:]

    def clear_events(self) -> None:
        self._event_log.clear()

    def _save_game(self) -> None:
        if self.database:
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
