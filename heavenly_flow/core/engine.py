"""Main simulation engine for Heavenly Flow.

The engine is the gameplay boundary used by QML. Iteration 2 integrates typed
techniques, relationships, real combat resolution, causal events and item history.
"""

from __future__ import annotations

import logging
import random
from contextlib import contextmanager
from typing import Optional

from core.config import (
    BEAST_LOOT_CHANCE,
    CULTIVATOR_LETHALITY_CHANCE,
    LOG_MAX_ENTRIES,
    NPC_BEAST_LETHALITY_CHANCE,
    NPC_EVENT_COOLDOWN_MULTIPLIER,
    NPC_EVENT_FREQUENCY_MULTIPLIER,
    PLAYER_EVENT_COOLDOWN_MULTIPLIER,
    PLAYER_EVENT_FREQUENCY_MULTIPLIER,
    PLAYER_NPC_ENCOUNTER_CHANCE_PER_TICK,
    PLAYER_NPC_ENCOUNTER_COOLDOWN_TICKS,
    PLAYER_EXPLORE_TRAVEL_CHANCE,
    PLAYER_EXPLORE_EVENT_BONUS,
    PLAYER_REST_HEAL_FRACTION,
    PLAYER_COMBAT_LETHALITY_CHANCE,
    PLAYER_BEAST_LETHALITY_CHANCE,
    NPC_TARGET_LIVING_POPULATION,
    NPC_MIN_LIVING_POPULATION,
    NPC_REPLENISH_INTERVAL_TICKS,
    NPC_REPLENISH_BATCH,
    BATTLE_HISTORY_LIMIT,
    PLAYER_BATTLE_HISTORY_LIMIT,
    COMBAT_CHARACTER_HP_MULTIPLIER,
    COMBAT_BODY_HP_SCALING,
    COMBAT_BEAST_HP_MULTIPLIER,
    GAME_HOURS_PER_YEAR,
    REBIRTH_WORLD_SKIP_MIN_YEARS,
    REBIRTH_WORLD_SKIP_MAX_YEARS,
    WORLD_INCIDENT_TTL_TICKS,
)
from core.content_validation import validate_core_definitions
from core.time_system import TimeSpeed, TimeSystem
from core.ids import InstanceIdFactory, new_instance_id, stable_numeric_id, use_instance_id_factory
from core.rng_streams import RngStreamRegistry, new_root_seed
from core.situations import validate_beast_incident_context
from systems.combat import CombatSkill, CombatSystem
from systems.aftermath import apply_combat_wound, outcome_cause_breakdown, resolve_law_response
from systems.combat_incidents import CombatChoice, CombatIncident, CombatIncidentStatus
from systems.cultivation import CultivationSystem
from systems.enemies import ENEMY_MOVES, get_enemy_archetype
from systems.event_chains import EventChainSystem
from systems.items import (
    GachaSystem,
    Item,
    ItemRarity,
    ItemType,
    ProceduralItemFactory,
    get_item_by_name,
)
from systems.random_events import EventType, GameEvent, RandomEventsGenerator
from systems.relationships import RelationshipManager
from systems.situation_director import SituationDirector
from systems.power_budget import (
    character_condition_factor,
    character_power_profile,
    cultivation_stat_budget,
    prepared_power_profile,
    threat_forecast,
)
from systems.techniques import ProceduralTechniqueFactory, Technique, create_starter_techniques
from systems.cultivation_methods import random_starter_method
from systems.economy import EconomySystem, RESOURCE_DEFINITIONS
from systems.tasks import TaskSystem
from systems.npc_intent import NpcIntentSystem
from systems.factions import SectSystem, SectRank
from systems.story_runtime import StorySystem
from systems.reedfall_campaign import ReedfallCampaignSystem

logger = logging.getLogger(__name__)


REBIRTH_PERKS = [
    {"id": "heavenly_root", "name": "Heavenly Root", "cost": 16, "description": "+20% cultivation speed; breakthroughs are slightly less stable."},
    {"id": "divine_body", "name": "Divine Body", "cost": 20, "description": "+30% HP, +15% defense and a sturdier mortal body."},
    {"id": "sword_heart", "name": "Sword Heart", "cost": 18, "description": "+25% sword damage and natural affinity for the Sword Path."},
    {"id": "fortune_blessing", "name": "Fortune Blessing", "cost": 15, "description": "+15 Luck and better fate resonance."},
    {"id": "spirit_sight", "name": "Spirit Sight", "cost": 14, "description": "Better treasure sense and clearer Qi perception."},
    {"id": "longevity_constitution", "name": "Longevity Constitution", "cost": 24, "description": "+28 years of natural lifespan in every future incarnation."},
    {"id": "soul_anchor", "name": "Soul Anchor", "cost": 30, "description": "Once per incarnation, avert a violent death and survive at 12% HP."},
]


class GameEngine:
    """Central coordinator and the only gameplay API used by presentation code."""

    PLAYER_ID = 0

    def __init__(self):
        self.rng_streams = RngStreamRegistry("uninitialized")
        self.id_factory = InstanceIdFactory("uninitialized")
        self.time_system = TimeSystem()
        self.cultivation_system = CultivationSystem()
        self.gacha_system = GachaSystem()
        self.economy_system = EconomySystem()
        self.task_system = TaskSystem(self.economy_system)
        self.random_events = RandomEventsGenerator()
        self.event_chain_system = EventChainSystem(self.random_events)
        self.situation_director = SituationDirector(self.rng_streams.stream("director.schedule"))
        self.relationship_manager = RelationshipManager()
        self.npc_intent_system = NpcIntentSystem()
        self.sect_system = SectSystem()
        self.story_system = StorySystem()
        self.reedfall_campaign = ReedfallCampaignSystem()
        self.combat_system = CombatSystem(self.rng_streams.stream("combat.resolution"))

        self.database = None
        self.save_repository = None
        self.saved_locale = "ru"
        self.last_save_status: dict = {"ok": False, "message": "No save operation yet."}
        self.world = None
        self.player = None

        self._event_log: list[dict] = []
        self._npc_event_logs: dict[int, list[dict]] = {}
        self._known_npc_ids: set[int] = set()
        self._event_sequence = 0
        self._npc_combat_cooldowns: dict[int, int] = {}
        self._battle_records: list[dict] = []
        self._player_battle_records: list[dict] = []
        self._battle_sequence = 0
        self._world_incidents: list[dict] = []
        self._rebirth_pending: Optional[dict] = None
        self._past_incarnations: list[dict] = []
        self._persistent_bonuses: list[str] = []
        self._initial_bonuses: list[str] = []

        self._is_initialized = False
        self._last_save_tick = 0
        self._last_breakthrough_ready_state: Optional[tuple[int, int]] = None
        self._last_npc_encounter_tick = -10_000
        self._player_travel: Optional[dict] = None
        self._place_quests: list[dict] = []
        self._completed_quest_ids: set[str] = set()
        self._place_state_versions: dict[str, int] = {}
        self._pending_combat: Optional[CombatIncident] = None
        self._combat_incident_history: list[CombatIncident] = []
        self._pending_cultivation_session: Optional[dict] = None
        self._cultivation_session_history: list[dict] = []
        self._breakthrough_history: list[dict] = []
        self._session_time_skip = False
        self._pause_tokens: dict[str, str] = {}
        self._law_records: list[dict] = []

        # Developer-only simulation controls. They intentionally live in the
        # engine so every death/progression path observes the same state.
        self.debug_cultivation_x10 = False
        self.debug_immortal = False
        self.debug_auto_breakthrough = False

        self.time_system.register_tick_callback(self._on_tick)

    @contextmanager
    def domain_scope(self, stream_name: str):
        """Track legacy randomness and instance creation under one deterministic command scope."""
        with self.rng_streams.legacy_scope(stream_name):
            with use_instance_id_factory(self.id_factory):
                yield

    # ------------------------------------------------------------------
    # Initialization
    # ------------------------------------------------------------------
    def initialize(
        self,
        seed: Optional[str] = None,
        selected_bonuses: Optional[list] = None,
        db_path: Optional[str] = None,
    ) -> bool:
        logger.info("Initializing Heavenly Flow engine...")
        try:
            from data.database import Database
            from world.generator import WorldGenerator

            root_seed = str(seed) if seed is not None else new_root_seed()
            validate_core_definitions()
            self.rng_streams = RngStreamRegistry(root_seed)
            self.id_factory = InstanceIdFactory(root_seed)
            self.random_events = RandomEventsGenerator()
            self.event_chain_system = EventChainSystem(self.random_events)
            self.situation_director = SituationDirector(self.rng_streams.stream("director.schedule"))
            self.combat_system = CombatSystem(self.rng_streams.stream("combat.resolution"))
            self.sect_system = SectSystem()
            self.story_system = StorySystem()
            self.reedfall_campaign = ReedfallCampaignSystem()
            self._pending_combat = None
            self._combat_incident_history = []
            self._pending_cultivation_session = None
            self._cultivation_session_history = []
            self._breakthrough_history = []
            self._session_time_skip = False
            self._pause_tokens = {}
            self._law_records = []

            # Tests and tooling can use ":memory:" without touching a player's
            # local world. The desktop application keeps the normal default.
            self.database = Database(db_path)
            self.database.connect()
            self.database.initialize_schema()
            from core.save_game import SaveRepository
            self.save_repository = SaveRepository(self.database.connection)

            with self.domain_scope("world.bootstrap"):
                generator = WorldGenerator(
                    self.database,
                    root_seed,
                    rng=self.rng_streams.stream("world.geometry"),
                )
                self.world = generator.generate_world(engine=self)
                self._initial_bonuses = list(selected_bonuses or [])
                self._persistent_bonuses = list(self._initial_bonuses)
                self.player = self._create_player(self._persistent_bonuses)
                self._initialize_places_and_quests(reset_economy=True)
                self.gacha_system.initialize_clock(self.current_tick)
                self.npc_intent_system.initialize_world(self.world, self, tick=self.current_tick)
                self.sect_system.initialize(self.world, tick=self.current_tick)
                self.story_system.initialize(self.world, tick=self.current_tick, player=self.player)
                self.reedfall_campaign.initialize(self.world, self.player, self)
                # People physically sharing the starting place are known by
                # sight. Other significant lives remain discoverable.
                self._known_npc_ids.update(
                    npc.id for npc in self.world.npcs
                    if npc.is_alive and npc.current_place_id == self.player.current_place_id
                )
                self._initialize_npc_timelines()

            logger.info("World generated: %s", self.world.name)
            logger.info("Regions: %s, Sects: %s", len(self.world.regions), len(self.world.sects))
            logger.info("Player created: %s, Stage: %s", self.player.name, self.player.cultivation.get_stage_name())
            self._is_initialized = True
            return True
        except Exception as exc:
            logger.error("Initialization failed: %s", exc, exc_info=True)
            return False

    def initialize_from_save(self, slot_id: str = "autosave", db_path: Optional[str] = None) -> bool:
        """Validate a complete aggregate before constructing and replacing runtime state."""
        from core.config import DATABASE_PATH
        from core.save_game import GameStateCodec, SaveError, open_repository

        path = db_path or DATABASE_PATH
        connection = None
        try:
            connection, repository = open_repository(path)
            payload, metadata = repository.load(slot_id)
        except (SaveError, OSError) as exc:
            self.last_save_status = {"ok": False, "message": str(exc), "slotId": slot_id}
            logger.error("Load failed safely: %s", exc)
            return False
        finally:
            if connection is not None:
                connection.close()

        root_seed = str(payload["campaign"]["rootSeed"])
        if not self.initialize(seed=root_seed, selected_bonuses=[], db_path=path):
            return False
        try:
            GameStateCodec.restore(self, payload)
            self.last_save_status = {
                "ok": True,
                "message": "Recovered previous generation." if metadata.get("recoveredFromBackup") else "Game loaded.",
                **metadata,
            }
            return True
        except Exception as exc:
            logger.error("Validated save could not be restored: %s", exc, exc_info=True)
            self.last_save_status = {"ok": False, "message": f"Restore failed: {exc}", "slotId": slot_id}
            self.shutdown()
            return False

    @staticmethod
    def list_save_slots(db_path: Optional[str] = None) -> list[dict]:
        from core.config import DATABASE_PATH
        from core.save_game import open_repository

        connection = None
        try:
            connection, repository = open_repository(db_path or DATABASE_PATH)
            return repository.list_slots()
        except Exception as exc:
            logger.warning("Could not inspect save slots: %s", exc)
            return []
        finally:
            if connection is not None:
                connection.close()

    def save_game(self, slot_id: str = "manual_1", locale: str = "ru") -> tuple[bool, str]:
        from core.save_game import GameStateCodec, SaveError

        if not self._is_initialized or not self.save_repository:
            return False, "The campaign is not initialized."
        try:
            self.saved_locale = locale if locale in {"ru", "en"} else "ru"
            payload = GameStateCodec.snapshot(self, locale=self.saved_locale)
            metadata = self.save_repository.save(slot_id, payload, {
                "playerName": self.player.name,
                "realm": self.player.cultivation.get_stage_name(),
                "tick": self.current_tick,
                "day": int(self.game_time.get("day", 0)),
                "rootSeed": self.rng_streams.root_seed,
                "gameStateVersion": payload["gameStateVersion"],
            })
            self.last_save_status = {"ok": True, "message": "Game saved.", **metadata}
            return True, "Game saved."
        except (SaveError, TypeError, ValueError, OSError) as exc:
            logger.error("Save failed safely: %s", exc, exc_info=True)
            self.last_save_status = {"ok": False, "message": str(exc), "slotId": slot_id}
            return False, f"Save failed: {exc}"

    def load_game(self, slot_id: str) -> tuple[bool, str]:
        """Hot-load a slot from this campaign; rollback on any restore error."""
        from core.save_game import GameStateCodec, SaveError

        if not self._is_initialized or not self.save_repository:
            return False, "The campaign is not initialized."
        try:
            payload, metadata = self.save_repository.load(slot_id)
            if str(payload["campaign"]["rootSeed"]) != self.rng_streams.root_seed:
                raise SaveError("This slot belongs to another campaign; load it from the start menu.")
            rollback = GameStateCodec.snapshot(self)
            try:
                GameStateCodec.restore(self, payload)
            except Exception:
                GameStateCodec.restore(self, rollback)
                raise
            message = "Recovered previous generation." if metadata.get("recoveredFromBackup") else "Game loaded."
            self.last_save_status = {"ok": True, "message": message, **metadata}
            return True, message
        except (SaveError, TypeError, ValueError, KeyError, OSError) as exc:
            logger.error("Hot load failed safely: %s", exc, exc_info=True)
            self.last_save_status = {"ok": False, "message": str(exc), "slotId": slot_id}
            return False, f"Load failed: {exc}"

    def _create_player(self, selected_bonuses: list) -> "Player":
        from characters.player import Player

        player_names = ["Wei Wuxian", "Lan Wangji", "Xie Lian", "Hua Cheng", "Shen Qingqiu"]
        starting_region_id = self.world.regions[0].id if self.world and self.world.regions else 1
        player = Player(
            id=self.PLAYER_ID,
            name=random.choice(player_names),
            region_id=starting_region_id,
            talent=50,
            luck=50,
        )
        player.debug_immortal = self.debug_immortal
        self._apply_player_bonuses(player, selected_bonuses)

        player.cultivation_method = random_starter_method()
        method_path = {
            "method.five_elements.fragmented": "Sword",
            "method.yin_yang.faded_turning": "Soul",
            "method.precious_body.tarnished": "Body",
        }[player.cultivation_method.definition_id]
        player.cultivation.path = method_path
        starter_pool = create_starter_techniques()
        preferred_path = getattr(player, "preferred_path", "")
        if preferred_path:
            starter = next((row for row in starter_pool if preferred_path in row.paths), random.choice(starter_pool))
        else:
            starter = next(row for row in starter_pool if method_path in row.paths)
        player.add_technique(starter, auto_activate=True)

        # A first-life wanderer starts with one embarrassing fragment, not a
        # complete combat kit.  The fifteen M3 forms are progression content:
        # teachers, manuals, danger sites and exceptionally rare fate events.
        self._configure_default_stance(player)

        if self.world and getattr(self.world, "places", None):
            starting_place = next(
                (place for place in self.world.places if place.region_id == starting_region_id and place.kind in {"city", "settlement"}),
                self.world.places[0],
            )
            player.current_place_id = starting_place.id

        if "ancient_memory" in selected_bonuses:
            remembered = Technique.from_legacy_dict({
                "name": "Ancient Breathing Technique",
                "multiplier": 1.12,
                "tier": 1,
                "path": player.cultivation.path,
                "origin": "A fragment preserved through rebirth.",
            })
            player.add_technique(remembered, auto_activate=True)

        starter = get_item_by_name("basic_spirit_stone")
        if starter:
            starter.record_history(self.current_tick, "acquired", owner=player.name, detail="starting possession")
            player.add_item(starter)
        return player

    @staticmethod
    def _configure_default_stance(character) -> None:
        active = character.get_active_techniques()
        def first_with(role: str):
            return next((row.technique_id for row in active if row.move and role in row.move.roles), "")
        reserved = {first_with("opener"), first_with("reaction"), first_with("movement")}
        character.combat_policy = {
            "policy": "method_flow",
            "opener": first_with("opener") or (active[0].technique_id if active else ""),
            "reaction": first_with("reaction"),
            "movement": first_with("movement"),
            "core": [row.technique_id for row in active if row.technique_id not in reserved][:3],
        }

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
            if "defense_bonus" in effects:
                player.defense_bonus += effects["defense_bonus"]
            if "cultivation_speed" in effects:
                player.cultivation_speed_bonus += effects["cultivation_speed"]
            if "breakthrough_chance" in effects:
                player.breakthrough_chance_bonus += effects["breakthrough_chance"]
            if "sword_damage" in effects:
                player.sword_damage_bonus += effects["sword_damage"]
            if effects.get("sword_path_discount"):
                player.preferred_path = "Sword"
                player.cultivation.path = "Sword"
            if "luck" in effects:
                player.luck = min(100, player.luck + int(effects["luck"] * 100))
            if "treasure_find" in effects:
                player.treasure_find_bonus += effects["treasure_find"]
            if effects.get("qi_vision"):
                player.has_qi_vision = True

        # Purchased meta-perks that do not exist in the original blessing table.
        if "longevity_constitution" in bonuses:
            player.lifespan_bonus_years += 28.0
        if "soul_anchor" in bonuses:
            player.death_escape_charges = max(player.death_escape_charges, 1)

    def _initialize_npc_timelines(self) -> None:
        if not self.world:
            return
        for npc in self.world.npcs:
            # Give a minority of NPCs an actual starting technique. Fated/high
            # talent NPCs are more likely to have learned one before game start.
            technique_chance = 0.22 + (0.18 if npc.is_fated else 0.0) + max(0, npc.talent - 50) / 250.0
            if not npc.techniques and random.random() < technique_chance:
                rarity = ItemRarity.UNCOMMON if (npc.is_fated and random.random() < 0.45) else ItemRarity.COMMON
                technique = ProceduralTechniqueFactory.generate(
                    stage=npc.cultivation.stage,
                    luck=npc.luck,
                    rarity=rarity,
                    preferred_path=npc.cultivation.path,
                )
                npc.add_technique(technique, auto_activate=True)

            self.add_npc_event(
                npc.id,
                "life_beginning",
                (
                    f"{npc.name} entered the chronicle in {self.get_region_name(npc.region_id)} — "
                    f"{npc.cultivation.get_stage_name()} Level {npc.cultivation.sublevel}, talent {npc.talent}."
                ),
                {"character_id": npc.id, "region_id": npc.region_id},
            )
            if npc.techniques:
                self.add_npc_event(
                    npc.id,
                    "technique",
                    f"{npc.name} already knew {npc.techniques[0].name} when this chronicle began.",
                    {"character_id": npc.id, "technique": npc.techniques[0].to_dict()},
                )

    # ------------------------------------------------------------------
    # Tick simulation / context
    # ------------------------------------------------------------------
    def _initialize_places_and_quests(self, reset_economy: bool = True) -> None:
        """M4 compatibility boundary for older tooling and the presentation.

        The old Survey dictionaries are gone.  `_place_quests` remains an alias
        while callers migrate to TaskSystem.
        """
        if not self.world:
            self._place_quests = []
            return
        if reset_economy:
            self.economy_system = EconomySystem()
            self.economy_system.initialize(self.world, self.current_tick)
        self.task_system = TaskSystem(self.economy_system)
        self.task_system.initialize(self.world, self.current_tick)
        self._place_quests = self.task_system.tasks
        self._completed_quest_ids = self.task_system.completed_ids

    def get_place(self, place_id: Optional[int]):
        if not self.world or place_id is None:
            return None
        return self.world.get_place(int(place_id))

    @property
    def current_place(self):
        return self.get_place(getattr(self.player, "current_place_id", None))

    def _unlock_feature(self, feature_id: str, reason: str) -> bool:
        if not self.player or self.player.feature_unlocks.get(feature_id, False):
            return False
        self.player.feature_unlocks[feature_id] = True
        self.add_event(
            "knowledge_unlock",
            f"New understanding: {reason}",
            {"featureId": feature_id, "reason": reason},
        )
        return True

    def can_enter_place(self, place) -> bool:
        if not place or not self.player:
            return False
        if place.kind != "sect":
            return True
        # A sect gate is a playable public place. Permissions lock facilities,
        # not the mountain marker itself; otherwise an outsider could never
        # petition or witness institutional life.
        if self.sect_system and place.sect_id == self.sect_system.verdant_id:
            return True
        return self.player.sect_id == place.sect_id or self.player.cultivation.stage >= place.access_realm

    def travel_status(self) -> dict:
        if not self._player_travel:
            return {"active": False, "progress": 0.0, "hoursRemaining": 0}
        duration = max(1, self._player_travel["arrive_tick"] - self._player_travel["depart_tick"])
        elapsed = max(0, self.current_tick - self._player_travel["depart_tick"])
        target = self.get_place(self._player_travel["target_place_id"])
        return {
            "active": True,
            "progress": min(100.0, elapsed / duration * 100.0),
            "hoursRemaining": max(0, self._player_travel["arrive_tick"] - self.current_tick),
            "target": target.name if target else "Unknown",
            "fromX": self._player_travel["from_x"], "fromY": self._player_travel["from_y"],
            "toX": self._player_travel["to_x"], "toY": self._player_travel["to_y"],
            "routeNames": list(self._player_travel.get("route_names", [])),
            "routeIds": list(self._player_travel.get("route_ids", [])),
            "dangerTier": int(self._player_travel.get("danger_tier", 0)),
        }

    def _advance_player_travel(self, tick: int) -> None:
        if not self._player_travel or not self.player or tick < self._player_travel["arrive_tick"]:
            return
        target = self.get_place(self._player_travel["target_place_id"])
        origin = self.get_place(self._player_travel["from_place_id"])
        self._player_travel = None
        if not target:
            self.player.activity = "rest"
            return
        self.player.current_place_id = target.id
        self.player.region_id = target.region_id
        self.player.activity = "explore" if target.kind in {"danger", "landmark"} else "rest"
        self.player.auto_cultivate = False
        self.task_system.arrive(target.id, self.player.active_quests)
        if target.kind in {"danger", "landmark"}:
            self.player.feature_unlocks["nav_battles"] = True
        message = f"{self.player.name} arrived at {target.name} after travelling from {origin.name if origin else 'the road'}."
        self.add_event("player_travel", "➜ " + message, {"place_id": target.id, "region_id": target.region_id})
        self._record_world_incident("travel", target.region_id, message, {"player": True, "place_id": target.id})

    def _on_tick(self, tick: int) -> None:
        with self.domain_scope("simulation.legacy"):
            self._process_simulation(tick)
        if tick % 100 == 0 and tick != self._last_save_tick:
            self._save_game()
            self._last_save_tick = tick

    def _relationship_snapshot(self, a_id: int, b_id: int) -> tuple[int, str]:
        relationship = self.relationship_manager.get_relationship(a_id, b_id)
        if not relationship:
            return 0, "neutral"
        return relationship.value, relationship.type.value

    def _get_player_region_context(self) -> tuple[int, dict]:
        qi_density = 5
        current_region = None
        context = {
            "actor_id": self.PLAYER_ID,
            "actor_stable_id": getattr(self.player, "stable_id", ""),
            "path": getattr(getattr(self.player, "cultivation", None), "path", "Sword"),
            "region": getattr(self.player, "region_id", None),
            "region_name": "the surrounding region",
            "qi_density": 5,
            "danger": 5,
            "nearby_npcs": [],
            # Provenance observations below are stamped with this tick. Without
            # the matching candidate time, every source becomes "from the
            # future" after tick zero and natural beast incidents disappear.
            "current_tick": self.current_tick,
        }
        if self.world and self.world.regions and self.player:
            for region in self.world.regions:
                if region.id == self.player.region_id:
                    current_region = region
                    qi_density = region.qi_density
                    context.update({
                    "region_name": region.name,
                    "region_stable_id": region.stable_id,
                    "qi_density": region.qi_density,
                    "danger": region.danger_level,
                    "region_element": region.element,
                    })
                    break

            place = self.current_place
            nearby = []
            for npc in self.world.npcs:
                if (
                    not npc.is_alive
                    or npc.region_id != self.player.region_id
                    or not place
                    or npc.current_place_id != place.id
                ):
                    continue
                value, rel_type = self._relationship_snapshot(self.PLAYER_ID, npc.id)
                rel_obj = self.relationship_manager.get_relationship(self.PLAYER_ID, npc.id)
                memory = rel_obj.strongest_memory if rel_obj else None
                nearby.append({
                    "id": npc.id,
                    "stable_id": npc.stable_id,
                    "name": npc.name,
                    "current_place_id": npc.current_place_id,
                    "stage": npc.cultivation.stage,
                    "sublevel": npc.cultivation.sublevel,
                    "path": npc.cultivation.path,
                    "sect_id": npc.sect_id,
                    "relationship": rel_type,
                    "relationship_value": value,
                    "relationship_memory": memory.get("type") if memory else "",
                    "traits": [trait.value for trait in npc.personality_traits],
                })
            context["nearby_npcs"] = nearby

            if place:
                controller = next((
                    sect for sect in self.world.sects
                    if sect.get("id") == (place.sect_id or getattr(current_region, "controller_id", None))
                ), None)
                witness_ids = [row["stable_id"] for row in nearby]
                if place.witness_policy in {"public", "public_if_populated"}:
                    witness_ids.append(f"public:{place.stable_id}")
                sources = [{
                    "actor_id": place.stable_id,
                    "current_place_id": place.stable_id,
                    "source_type": "place_state",
                    "source_id": f"source:{place.stable_id}:state",
                    "owner_actor_id": place.stable_id,
                    "assigned_actor_ids": [self.player.stable_id],
                    "observed_tick": self.current_tick,
                    "source_state_version": self._place_state_versions.get(place.stable_id, 0),
                    "label": place.name,
                }]
                if "beast_habitat" in place.tags:
                    populations = list(getattr(place, "enemy_populations", []) or [])
                    for population in populations:
                        sources.append({
                            "actor_id": population["population_id"],
                            "current_place_id": place.stable_id,
                            "source_type": "local_population",
                            "source_id": population["population_id"],
                            "observed_tick": self.current_tick,
                            "source_state_version": population.get("state_version", 0),
                            "label": f"{population['name']} population in {place.name}",
                            "enemy_definition_id": population["definition_id"],
                            "enemy_population_id": population["population_id"],
                            "population_count": population.get("count", 1),
                        })
                for row in nearby:
                    sources.append({
                        "actor_id": row["stable_id"],
                        "current_place_id": place.stable_id,
                        "source_type": "present_actor",
                        "source_id": row["stable_id"],
                        "owner_actor_id": row["stable_id"],
                        "observed_tick": self.current_tick,
                        "label": row["name"],
                    })
                if controller:
                    sources.append({
                        "actor_id": controller["stable_id"],
                        "current_place_id": place.stable_id,
                        "source_type": "organization",
                        "source_id": controller["stable_id"],
                        "owner_actor_id": controller["stable_id"],
                        "observed_tick": self.current_tick,
                        "label": controller["name"],
                    })
                context.update({
                    "place_id": place.id,
                    "place_stable_id": place.stable_id,
                    "place_name": place.name,
                    "place_kind": place.kind,
                    "place_tags": list(place.tags),
                    "services": list(place.services),
                    "law_level": place.law_level,
                    "security": place.security,
                    "witness_ids": witness_ids,
                    "witness_policy": place.witness_policy,
                    "controller_stable_id": controller.get("stable_id") if controller else "",
                    "situation_sources": sources,
                    "hour": self.game_time.get("hour", 0),
                    "witness_count": len(witness_ids),
                    "place_known": bool(place.discovered),
                })
                if controller:
                    context["sect"] = controller["name"]
                    context["sect_stable_id"] = controller["stable_id"]

        if self.player and self.player.sect_id and self.world:
            for sect in self.world.sects:
                if sect.get("id") == self.player.sect_id:
                    context["sect"] = sect.get("name")
                    context["sect_stable_id"] = sect.get("stable_id")
                    break
        return qi_density, context

    # ------------------------------------------------------------------
    # Iteration 3 — life cycle / world continuity
    # ------------------------------------------------------------------
    def _record_world_incident(self, incident_type: str, region_id: int, title: str, data: Optional[dict] = None) -> None:
        self._world_incidents.append({
            "id": len(self._world_incidents) + 1,
            "stable_id": new_instance_id("situation"),
            "type": incident_type,
            "region_id": int(region_id or 0),
            "title": title,
            "tick": self.current_tick,
            "expires": self.current_tick + WORLD_INCIDENT_TTL_TICKS,
            "data": data or {},
        })
        self._world_incidents = [row for row in self._world_incidents if row["expires"] >= self.current_tick][-80:]

    def get_world_incidents(self) -> list[dict]:
        self._world_incidents = [row for row in self._world_incidents if row["expires"] >= self.current_tick]
        return list(self._world_incidents)

    def _initialize_new_npc(self, npc) -> None:
        if self.world:
            self.npc_intent_system.initialize_npc(npc, self.world, tick=self.current_tick)
        self.add_npc_event(
            npc.id,
            "life_beginning",
            f"{npc.name} entered a new generation in {self.get_region_name(npc.region_id)} — {npc.fate_grade} fate, talent {npc.talent}.",
            {"character_id": npc.id, "region_id": npc.region_id, "fate_grade": npc.fate_grade},
        )
        if npc.fate_rank >= 3:
            self.add_event(
                "fated_birth",
                f"✦ A remarkable destiny appeared somewhere in {self.get_region_name(npc.region_id)}. The heavens gave no name.",
                {"npc_id": npc.id, "region_id": npc.region_id, "fate_grade": npc.fate_grade},
            )
            self._record_world_incident("fated_birth", npc.region_id, "Exceptional destiny born", {"npc_id": npc.id})

    def _maintain_npc_population(self, tick: int) -> None:
        """Keep the world generational instead of letting the cast go extinct.

        Below the safety floor the world produces a small recovery batch. Between
        the floor and target population, new cultivators still appear occasionally,
        so a quiet era gradually repopulates without spawning a crowd at once.
        """
        if not self.world or tick % NPC_REPLENISH_INTERVAL_TICKS != 0:
            return
        living = [npc for npc in self.world.npcs if npc.is_alive]
        living_count = len(living)
        if living_count >= NPC_TARGET_LIVING_POPULATION:
            return

        if living_count < NPC_MIN_LIVING_POPULATION:
            spawn_count = min(NPC_REPLENISH_BATCH, NPC_TARGET_LIVING_POPULATION - living_count)
        else:
            # Slow demographic recovery: roughly one new cultivator every several
            # replenishment windows while the world is below its healthy target.
            spawn_count = 1 if random.random() < 0.34 else 0

        for _ in range(max(0, spawn_count)):
            npc = self.world.spawn_new_npc()
            self._initialize_new_npc(npc)

    def _relationship_legacy(self, character_id: int, limit: int = 6) -> list[dict]:
        rows = []
        for rel in self.relationship_manager.get_all_relationships_for(character_id):
            other_id = rel.char_b_id if rel.char_a_id == character_id else rel.char_a_id
            if other_id == self.PLAYER_ID and self.player:
                other_name = self.player.name
            else:
                other = self.get_npc_by_id(other_id)
                other_name = other.name if other else f"Cultivator {other_id}"
            memory = rel.strongest_memory
            rows.append({
                "id": other_id,
                "name": other_name,
                "type": rel.type.value,
                "value": rel.value,
                "memory": memory.get("type") if memory else "",
            })
        rows.sort(key=lambda row: abs(int(row.get("value", 0))), reverse=True)
        return rows[:limit]

    def _try_npc_death(self, npc, cause: str, killer=None, natural: bool = False) -> bool:
        """Return True when death sticks; exceptional fate may avert one ending."""
        if not npc or not npc.is_alive:
            return False
        # Natural lifespan cannot be dodged forever, but exceptional destinies get
        # a short grace period through their longevity bonus rather than a save.
        if not natural and npc.try_destiny_escape(cause):
            self.add_npc_event(
                npc.id,
                "destiny_escape",
                f"{npc.name} should have died, yet their {npc.fate_grade} destiny tore open a narrow path to survival.",
                {"cause": cause, "remaining_saves": npc.destiny_saves},
            )
            self._record_world_incident("destiny_escape", npc.region_id, f"{npc.name} escaped death", {"npc_id": npc.id})
            return False
        npc.die(cause=cause, tick=self.current_tick, killer_id=getattr(killer, "id", None))
        observers: list[int] = []
        if killer is not None and self.world:
            observers = self.npc_intent_system.publish_observed_fact(
                self.world, "killed_by", npc.id, int(killer.id), npc.current_place_id,
                self.current_tick, f"death:{npc.id}:{self.current_tick}",
            )
        npc.death_record["relationships"] = self._relationship_legacy(npc.id)
        npc.death_record["items"] = [item.name for item in list(npc.inventory)[:6]]
        self.add_npc_event(
            npc.id,
            "death",
            f"{npc.name} died at age {npc.exact_age:.1f}: {cause}.",
            {**npc.death_record, "killer_name": getattr(killer, "name", None)},
        )
        self._announce_npc_death_if_relevant(npc, killer, f"{npc.name} died: {cause}.")
        self._record_world_incident("death", npc.region_id, f"{npc.name} died", {"npc_id": npc.id, "cause": cause})
        if killer is not None:
            self._seed_revenge(npc, killer)
            for rel in self.relationship_manager.get_all_relationships_for(npc.id):
                other_id = rel.char_a_id if rel.char_b_id == npc.id else rel.char_b_id
                witness = self.get_npc_by_id(other_id)
                knows_killer = bool(
                    witness and self.npc_intent_system.knows(witness, "killed_by", npc.id)
                    and self.npc_intent_system.belief(witness, "killed_by", npc.id).get("value") == int(killer.id)
                )
                if other_id != getattr(killer, "id", None) and (other_id in observers or knows_killer):
                    try:
                        self.relationship_manager.modify_relationship(other_id, int(killer.id), "murder", -18)
                    except Exception:
                        pass
        self.story_system.on_actor_death(npc.id, self)
        return True

    def _tick_lifecycle(self, tick: int) -> None:
        if self.player and self.player.is_alive and self.player.age_tick(1):
            self._handle_player_death("old age", killer=None)
        if self.world:
            for npc in self.world.npcs:
                if npc.is_alive and npc.age_tick(1):
                    self._try_npc_death(npc, "natural lifespan exhausted", natural=True)
        self._maintain_npc_population(tick)

    def _process_player_activity(self, tick: int, qi_density: int, event_context: dict) -> None:
        if not self.player or not self.player.is_alive:
            return
        activity = getattr(self.player, "activity", "cultivate")
        if activity == "cultivate":
            cycles = 10 if self.debug_cultivation_x10 else 1
            for _ in range(cycles):
                self.player.cultivate_tick(qi_density=qi_density, current_tick=tick)
            return
        if activity == "rest":
            self.player.heal(self.player.max_hp * PLAYER_REST_HEAL_FRACTION)
            self.player.qi = min(self.player.max_qi, self.player.qi + self.player.max_qi * 0.055)
            return
        # Exploring now means investigating the current place. Long-distance
        # movement is an explicit journey and can no longer teleport the player
        # between regions as a random activity side effect.

    def _process_simulation(self, tick: int) -> None:
        from core.config import LAYER_INTERVALS

        if self._session_time_skip:
            # An atomic cultivation session still ages bodies and advances
            # demographic state, but it cannot generate a second player action
            # in the middle of its own command.
            self._tick_lifecycle(tick)
            return
        if self._pending_combat is not None:
            return
        if self._pending_cultivation_session is not None:
            return
        self.story_system.tick(tick, self)
        self.reedfall_campaign.tick(tick, self)
        self._tick_lifecycle(tick)
        self._advance_player_travel(tick)
        if tick % 24 == 0:
            economy_events = self.economy_system.update_day(tick)
            task_events = self.task_system.update_day(
                tick, self.player.active_quests if self.player else [],
            )
            for event in [*economy_events, *task_events]:
                if event.get("type") == "shortage":
                    definition = RESOURCE_DEFINITIONS[event["resourceId"]]
                    self.add_event(
                        "economy_shortage",
                        f"Market pressure: demand for {definition.name} went unmet by {event['missing']}.",
                        event,
                    )
                elif event.get("type") == "task_expired":
                    self.reedfall_campaign.on_task_failed(event["taskId"], self)
                    self.add_event(
                        "task_expired", f"{event['name']} resolved without the wanderer; its cause remained in the world.", event,
                    )
        if self._rebirth_pending is not None:
            # The world continues during a between-lives fast-forward, but the
            # dead player's personal event generator stays silent.
            pass

        if self.gacha_system.update(tick) and self.player and self.player.is_alive:
            self.add_event(
                "heavenly_eye_omen",
                "👁 The Heavenly Eye has opened. For a brief moment, fate can be observed.",
                {"available": True},
            )

        if self.player and self.player.is_alive and tick % LAYER_INTERVALS["personal"] == 0:
            qi_density, event_context = self._get_player_region_context()
            self._process_player_activity(tick, qi_density, event_context)
            if self.debug_auto_breakthrough and self.player.cultivation.can_breakthrough():
                if self.player.cultivation.is_major_breakthrough and not self.player.cultivation.breakthrough_plan:
                    self.prepare_player_breakthrough("balanced")
                self.attempt_player_breakthrough(use_item=True)
            self._maybe_player_npc_encounter(tick)

            # Existing chains resolve before a new root event, but have long delays
            # and strict active-chain caps so they do not become a parallel spam feed.
            for event in self.event_chain_system.update(
                current_tick=tick,
                character_name=self.player.name,
                character_stage=self.player.cultivation.stage,
                character_talent=self.player.talent / 100.0,
                character_luck=self.player.luck / 100.0,
                context=event_context,
            ):
                self._publish_procedural_event(event, allow_chain_start=False)

            event = self.random_events.generate_event(
                character_name=self.player.name,
                character_stage=self.player.cultivation.stage,
                character_talent=self.player.talent / 100.0,
                character_luck=self.player.luck / 100.0,
                current_tick=tick,
                context=event_context,
                frequency_multiplier=(
                    PLAYER_EVENT_FREQUENCY_MULTIPLIER
                    * (PLAYER_EXPLORE_EVENT_BONUS if getattr(self.player, "activity", "cultivate") == "explore" else (0.45 if getattr(self.player, "activity", "cultivate") == "rest" else 1.0))
                ),
                cooldown_multiplier=PLAYER_EVENT_COOLDOWN_MULTIPLIER,
            )
            if event:
                self._publish_procedural_event(event, allow_chain_start=True)
            if self._pending_combat is not None:
                return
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
            # M7 owns factions through explicit claims, duties, evidence and a
            # living council. The old random relation drift/strongest-NPC
            # promotion path is intentionally bypassed.
            faction_events = self.sect_system.update(tick, self.world)
            for event_data in faction_events[:4]:
                self.add_event(**event_data)
                data = event_data.get("data", {}) or {}
                if event_data.get("event_type") == "sect_war":
                    sect_a, sect_b = data.get("sect_a"), data.get("sect_b")
                    members_a = [npc for npc in self.world.npcs if npc.is_alive and npc.sect_id == sect_a]
                    members_b = [npc for npc in self.world.npcs if npc.is_alive and npc.sect_id == sect_b]
                    # War becomes personal memory for the small living cast, which
                    # can later bias encounters toward rivalry or violence.
                    for left in members_a[:8]:
                        for right in members_b[:8]:
                            self.relationship_manager.modify_relationship(left.id, right.id, "violent_conflict", -12)
                self._record_world_incident(event_data.get("event_type", "sect"), data.get("region_id", 0), event_data.get("message", "Sect incident"), data)
        if self.world and tick % LAYER_INTERVALS["regional"] == 0:
            regional_results = self.world.simulate_regional_layer(tick=tick, engine=self)
            for event_data in regional_results.get("events", [])[:2]:
                self.add_event(**event_data)
                data = event_data.get("data", {}) or {}
                self._record_world_incident(event_data.get("event_type", "regional"), data.get("region_id", 0), event_data.get("message", "Regional incident"), data)
        if self.world and tick % LAYER_INTERVALS["cosmological"] == 0:
            for event_data in self.world.simulate_cosmological_layer().get("events", []):
                self.add_event(**event_data)

    def _maybe_player_npc_encounter(self, tick: int) -> None:
        if not self.player or not self.world:
            return
        if tick - self._last_npc_encounter_tick < PLAYER_NPC_ENCOUNTER_COOLDOWN_TICKS:
            return
        nearby = [
            npc for npc in self.world.npcs
            if npc.is_alive
            and npc.region_id == self.player.region_id
            and npc.current_place_id == self.player.current_place_id
        ]
        if not nearby:
            return
        unknown = [npc for npc in nearby if npc.id not in self._known_npc_ids]
        chance = PLAYER_NPC_ENCOUNTER_CHANCE_PER_TICK * (1.7 if unknown else 1.0)
        if random.random() >= chance:
            return

        npc = random.choice(unknown or nearby)
        self._last_npc_encounter_tick = tick
        is_new = npc.id not in self._known_npc_ids
        self._known_npc_ids.add(npc.id)
        if is_new:
            traits = ", ".join(trait.value for trait in npc.personality_traits[:2]) or "reserved"
            self.relationship_manager.get_or_create_relationship(self.PLAYER_ID, npc.id)
            self.add_event(
                "npc_encounter",
                (
                    f"🤝 In {self.get_region_name(npc.region_id)}, {self.player.name} crossed paths with "
                    f"{npc.name}, a {npc.cultivation.get_stage_name()} cultivator. "
                    f"Something about them seemed {traits}. Their fate is now visible in Fates."
                ),
                {"other_character_id": npc.id, "region_id": npc.region_id, "new_acquaintance": True},
            )
            npc_message = f"{npc.name} first encountered {self.player.name} in {self.get_region_name(npc.region_id)}."
        else:
            npc_message = f"{npc.name} crossed paths with {self.player.name} again in {self.get_region_name(npc.region_id)}."
        self.add_npc_event(npc.id, "met_player", npc_message, {"character_id": npc.id, "region_id": npc.region_id})

    # ------------------------------------------------------------------
    # Procedural events and relationships
    # ------------------------------------------------------------------
    def _publish_procedural_event(self, event: GameEvent, allow_chain_start: bool) -> bool:
        situation, accepted = self.situation_director.consider_event(
            event,
            self.current_tick,
            bypass_repetition_decay=bool(event.data.get("debug_forced")),
        )
        if not accepted:
            return False
        if event.data.get("resolution_system") == "combat":
            incident = self._create_pending_combat(event, situation, allow_chain_start)
            if not incident:
                situation.presentation_state = "archived"
                return False
            self._pending_combat = incident
            self._combat_incident_history.append(incident)
            self._combat_incident_history = self._combat_incident_history[-40:]
            self._acquire_pause_token(incident.pause_token, incident.previous_speed)
            event.data["pending_combat_id"] = incident.incident_id
            event.data["combat_notified_before_resolution"] = True
            return True

        self._apply_procedural_event_effects(event)
        self._finalize_procedural_event(event, situation, allow_chain_start)
        return True

    def _finalize_procedural_event(self, event: GameEvent, situation, allow_chain_start: bool) -> None:
        if allow_chain_start:
            self.event_chain_system.maybe_start_chain(event, self.current_tick)

        other_id = event.data.get("other_character_id") or event.data.get("target_id")
        if other_id is not None:
            npc = self.get_npc_by_id(int(other_id))
            if npc:
                was_unknown = npc.id not in self._known_npc_ids
                self._known_npc_ids.add(npc.id)
                self.add_npc_event(
                    npc.id,
                    "player_intersection",
                    f"{npc.name} became involved in {self.player.name}'s event: {event.title}.",
                    {"character_id": npc.id, "player_event": event.to_dict()},
                )
                if was_unknown:
                    event.data["new_acquaintance"] = True

        self.situation_director.resolve_event(situation, event)
        prefix = event.to_log_string().replace(f"[Tick {event.timestamp}] ", "")
        self.add_event(event.event_type.value, prefix, event.to_dict())

    def _acquire_pause_token(self, token: str, previous_speed: str) -> None:
        self._pause_tokens[str(token)] = str(previous_speed)
        self.time_system.pause()

    def _release_pause_token(self, token: str) -> None:
        previous_speed = self._pause_tokens.pop(str(token), TimeSpeed.PAUSED.value)
        if self._pause_tokens:
            self.time_system.pause()
            return
        try:
            resume_speed = TimeSpeed(previous_speed)
        except ValueError:
            resume_speed = TimeSpeed.X1
        if resume_speed == TimeSpeed.PAUSED:
            self.time_system.pause()
        else:
            self.time_system.resume(resume_speed)

    def _create_pending_combat(self, event: GameEvent, situation, allow_chain_start: bool) -> Optional[CombatIncident]:
        if self._pending_combat is not None or not self.player or not self.current_place:
            return None
        data = event.data
        place = self.current_place
        target_npc = None
        if data.get("opponent_kind") == "cultivator" and data.get("target_id") is not None:
            target_npc = self.get_npc_by_id(int(data["target_id"]))
            if (
                not target_npc
                or not target_npc.is_alive
                or target_npc.current_place_id != self.player.current_place_id
            ):
                return None

        player_profile = character_power_profile(self.player)
        if target_npc:
            enemy_profile = character_power_profile(target_npc)
            opponent_name = target_npc.name
            opponent_kind = "cultivator"
            definition_id = target_npc.stable_id
            population_id = ""
            confidence = 0.82 if target_npc.id in self._known_npc_ids else 0.58
        else:
            definition_id = str(data.get("enemy_definition_id") or "enemy.injured_marsh_wolf")
            population_id = str(data.get("enemy_population_id") or data.get("target_stable_id") or "")
            archetype = get_enemy_archetype(definition_id)
            enemy_profile = archetype.profile
            opponent_name = archetype.name
            opponent_kind = archetype.kind
            confidence = 0.76

        surprise = bool(data.get("surprise", False))
        if surprise:
            enemy_profile = prepared_power_profile(
                target_npc.cultivation.stage if target_npc else get_enemy_archetype(definition_id).stage,
                target_npc.cultivation.sublevel if target_npc else get_enemy_archetype(definition_id).sublevel,
                foundation_factor=enemy_profile.foundation_factor,
                condition_factor=enemy_profile.condition_factor,
                setup_factor=1.18,
                exceptional_rules=("prepared_ambush",),
            )
        forecast = threat_forecast(
            player_profile,
            enemy_profile,
            information_confidence=confidence,
            context_factors=("surprise",) if surprise else (),
        )

        if target_npc and place.law_level >= 5:
            objective = "first_blood"
        elif target_npc:
            objective = "settle_claim"
        else:
            objective = get_enemy_archetype(definition_id).objective

        escape_chance = max(0.12, min(
            0.88,
            0.52 + (player_profile.prepared_budget - enemy_profile.prepared_budget)
            / max(200.0, enemy_profile.prepared_budget * 2.5) - (0.16 if surprise else 0.0),
        ))
        can_negotiate = bool(target_npc)
        can_call_aid = bool(place.security >= 5 and situation.place.witness_ids)
        choices = (
            CombatChoice("engage", "Engage", "Accept the objective and enter combat."),
            CombatChoice(
                "withdraw", "Withdraw", f"Attempt to leave before combat ({round(escape_chance * 100)}% known chance).",
            ),
            CombatChoice(
                "negotiate", "Negotiate", "Use law, relationship and the disputed claim to avoid bloodshed.",
                eligible=can_negotiate,
                reason="Beasts do not share a language or claim structure." if not can_negotiate else "",
            ),
            CombatChoice(
                "call_aid", "Call aid", "Invoke present witnesses or local authority.",
                eligible=can_call_aid,
                reason="No eligible authority or known ally is present." if not can_call_aid else "",
            ),
        )
        incident_id = new_instance_id("incident")
        previous_speed = self.time_system.speed.value
        data["allow_chain_start_after_resolution"] = bool(allow_chain_start)
        data["combat_objective"] = objective
        data["threat_forecast"] = forecast
        return CombatIncident(
            incident_id=incident_id,
            situation_id=situation.situation_id,
            title=event.title,
            cause=str(data.get("cause") or "an eligible conflict source intersected the player"),
            objective=objective,
            place_id=place.stable_id,
            place_name=place.name,
            law_level=place.law_level,
            security=place.security,
            witness_ids=tuple(situation.place.witness_ids),
            source_ids=tuple(situation.source_ids),
            opponent_name=opponent_name,
            opponent_kind=opponent_kind,
            opponent_definition_id=definition_id,
            opponent_population_id=population_id,
            target_npc_id=target_npc.id if target_npc else None,
            threat=forecast,
            escape_chance=escape_chance,
            choices=choices,
            created_tick=self.current_tick,
            deadline_tick=self.current_tick + 12,
            pause_token=f"combat:{incident_id}",
            previous_speed=previous_speed,
            surprise=surprise,
            event=event,
            situation_record=situation,
        )

    def get_pending_combat(self) -> dict:
        return self._pending_combat.to_projection() if self._pending_combat else {}

    def get_combat_incident_history(self, limit: int = 40) -> list[dict]:
        return [row.to_projection() for row in self._combat_incident_history[-max(1, int(limit)):]]

    def get_latest_situation(self) -> dict:
        record = self.situation_director.latest_visible(important_only=True)
        return record.to_projection() if record else {}

    def get_situation_history(self, limit: int = 40) -> list[dict]:
        return [row.to_projection() for row in self.situation_director.records[-max(1, int(limit)):]]

    def dismiss_situation(self, situation_id: str) -> bool:
        return self.situation_director.dismiss(str(situation_id))

    def _apply_procedural_event_effects(self, event: GameEvent) -> None:
        if not self.player:
            return
        data = event.data

        if data.get("resolution_system") == "combat":
            raise RuntimeError("Player combat must pass through a pending CombatIncident")

        progress_delta = float(data.get("progress_delta", 0.0) or 0.0)
        if progress_delta:
            self.player.cultivation.add_progress(progress_delta)
        hp_delta = float(data.get("hp_delta", 0.0) or 0.0)
        if hp_delta < 0:
            self.player.hp = max(1.0, self.player.hp - abs(hp_delta))
        elif hp_delta > 0:
            self.player.heal(hp_delta)

        reward_data = data.get("reward_item")
        if reward_data:
            reward = Item.from_dict(reward_data)
            reward.record_history(self.current_tick, "acquired", owner=self.player.name, detail=event.title)
            data["reward_item"] = reward.to_dict()
            data["reward_added"] = self.player.add_item(reward)
            self._record_world_item_if_needed(reward, event.title)

        other_id = data.get("other_character_id") or data.get("target_id")
        relationship_delta = data.get("relationship_delta")
        if other_id is not None and relationship_delta:
            rel = self.relationship_manager.modify_relationship(
                self.PLAYER_ID,
                int(other_id),
                data.get("relationship_event", "event"),
                int(relationship_delta),
            )
            data["relationship_after"] = rel.value
            data["relationship_type_after"] = rel.type.value

    def _record_world_item_if_needed(self, item: Item, source: str) -> None:
        if item.rarity.rank < ItemRarity.MYTHIC.rank:
            return
        self.add_event(
            "world_treasure",
            f"🌌 A {item.rarity.value} treasure entered the world's history: {item.name} ({source}).",
            {"item": item.to_dict(), "source": source},
        )

    # ------------------------------------------------------------------
    # Combat integration
    # ------------------------------------------------------------------
    def _skills_for_character(self, character) -> list[CombatSkill]:
        skills: list[CombatSkill] = []
        qi_efficiency = character.get_active_technique_combat_modifiers().get("qi_efficiency", 0.0)
        for technique in character.get_active_techniques():
            move = technique.move
            if not move or technique.mastery < move.unlock_mastery:
                continue
            wound_ids = {str(row.get("definition_id", "")) for row in character.wounds}
            disabled = (
                move.body_part == "sinew" and "wound.broken_sinew" in wound_ids
            ) or (
                move.body_part in {"bone", "skin"}
                and bool(wound_ids.intersection({"wound.cracked_rib", "wound.blood_loss"}))
            )
            if disabled:
                continue
            try:
                skill_id = int(technique.technique_id[:7], 16)
            except ValueError:
                skill_id = stable_numeric_id(technique.technique_id)
            skills.append(CombatSkill(
                id=skill_id,
                name=move.name,
                description=move.description,
                base_power=move.base_power,
                qi_cost=max(1, round(move.qi_cost * (1.0 - min(0.55, qi_efficiency)))),
                cooldown=move.cooldown,
                mastery=technique.mastery * 10,
                definition_id=technique.definition_id,
                instance_id=technique.technique_id,
                roles=list(move.roles),
                effect_modules=list(move.effect_modules),
                tells=list(move.tells),
                counters=list(move.counters),
                produces_tags=list(move.produces_tags),
                consumes_tags=list(move.consumes_tags),
            ))
        return skills

    def _combatant_for_character(self, character):
        combat_stats = character.get_base_combat_stats()
        condition = character_condition_factor(character)
        for stat_name in ("attack", "defense", "speed"):
            combat_stats[stat_name] *= condition
        # Player has equipment-aware sheet stats; NPCs intentionally use the
        # shared Character combat API and do not implement Player's UI helper.
        body = float(character.get_body_stat())
        # World HP remains a compact injury resource, while combat HP is a
        # derived endurance pool. This gives duels room for techniques, defense
        # and status effects without inflating healing/recovery everywhere else.
        combat_max_hp = max(1, int(round(
            character.max_hp * COMBAT_CHARACTER_HP_MULTIPLIER
            + body * COMBAT_BODY_HP_SCALING
        )))
        world_hp_ratio = max(0.0, min(1.0, character.hp / max(1.0, character.max_hp)))
        combat_stats["hp"] = combat_max_hp
        combatant = self.combat_system.create_combatant(
            character_id=int(character.id),
            name=character.name,
            cultivation_stage=character.cultivation.stage,
            cultivation_path=character.cultivation.path,
            base_stats=combat_stats,
            skills=self._skills_for_character(character),
        )
        combatant.max_hp = combat_max_hp
        combatant.current_hp = max(1, int(round(combat_max_hp * world_hp_ratio))) if character.is_alive else 0
        combatant.max_qi = max(1, int(round(character.max_qi)))
        combatant.current_qi = max(0, int(round(character.qi)))
        combatant.can_surrender = True
        combatant.surrender_threshold = 0.14
        combatant.prepared_power = character_power_profile(character).prepared_budget
        combatant.definition_id = getattr(character, "stable_id", "")
        combatant.combat_policy = dict(getattr(character, "combat_policy", {}))
        method = getattr(character, "cultivation_method", None)
        if method:
            if method.definition_id == "method.five_elements.fragmented":
                combatant.status_tags.update({"wood_reservoir", "water_reservoir"})
            elif method.definition_id == "method.yin_yang.faded_turning":
                combatant.status_tags.update({"yin", "yang"})
                if method.state.get("transition_count", 0):
                    combatant.status_tags.add("transitioned")
            elif method.definition_id == "method.precious_body.tarnished":
                combatant.status_tags.update({"bone_ready", "mobile", "guarded"})
        return combatant

    def _beast_combatant(self, definition_id: str, population_id: str = ""):
        archetype = get_enemy_archetype(definition_id)
        profile = archetype.profile
        stats = cultivation_stat_budget(
            archetype.stage, archetype.sublevel, 50, 50, archetype.path,
        )
        scale = archetype.foundation_factor * archetype.condition_factor
        beast_key = population_id or archetype.definition_id
        beast_id = -max(2, abs(stable_numeric_id(beast_key)))
        skills = []
        for move_id in archetype.move_ids:
            move = ENEMY_MOVES[move_id]
            skills.append(CombatSkill(
                id=stable_numeric_id(move.definition_id),
                name=move.name,
                description=move.description,
                base_power=max(1, round(move.base_power * archetype.move_power_factor)),
                qi_cost=move.qi_cost,
                cooldown=move.cooldown,
                mastery=45,
            ))
        combatant = self.combat_system.create_combatant(
            character_id=beast_id,
            name=archetype.name,
            cultivation_stage=archetype.stage,
            cultivation_path=archetype.path,
            base_stats={
                "hp": (100 + profile.realm_budget * 0.35) * scale * archetype.combat_hp_factor,
                "qi": 42 + archetype.stage * 18 + archetype.sublevel * 3,
                "attack": stats["attack"] * scale,
                "defense": stats["defense"] * scale,
                "speed": stats["speed"] * scale,
                "crit_chance": 0.08 + archetype.stage * 0.012,
                "crit_damage": 1.65,
            },
            skills=skills,
        )
        combatant.can_surrender = False
        combatant.prepared_power = profile.prepared_budget
        combatant.definition_id = archetype.definition_id
        return combatant

    def _sync_character_from_combat(self, character, combatant, defeated_nonlethal: bool = False) -> None:
        if not character.is_alive:
            return
        if combatant.current_hp <= 0:
            character.hp = max(1.0, character.max_hp * (0.10 if defeated_nonlethal else 0.04))
        else:
            # Convert combat endurance back into the compact persistent HP pool
            # by percentage instead of copying the larger combat number directly.
            hp_ratio = combatant.current_hp / max(1.0, combatant.max_hp)
            character.hp = max(1.0, min(character.max_hp, character.max_hp * hp_ratio))
        qi_ratio = combatant.current_qi / max(1.0, combatant.max_qi)
        character.qi = max(0.0, min(character.max_qi, character.max_qi * qi_ratio))

    def _practice_combat_techniques(self, character, outcome) -> list[str]:
        used: dict[str, int] = {}
        for entry in outcome.log:
            definition_id = entry.breakdown.get("techniqueDefinitionId")
            if entry.actor == character.name and definition_id:
                used[definition_id] = used.get(definition_id, 0) + 1
        if not used:
            return []
        # Real use, not battle duration, drives mastery. One short encounter can
        # train one form without mysteriously leveling the whole loadout.
        amount = 1.0 + max(used.values()) * 0.65
        leveled = character.practice_active_techniques(
            amount, tick=self.current_tick, reason="combat",
            technique_definition_ids=set(used),
        )
        return [technique.name for technique in leveled]

    def _combatant_snapshot(self, combatant) -> dict:
        return {
            "id": combatant.character_id,
            "name": combatant.name,
            "stage": combatant.cultivation_stage,
            "path": combatant.cultivation_path,
            "maxHp": combatant.max_hp,
            "maxQi": combatant.max_qi,
            "attack": combatant.attack,
            "defense": combatant.defense,
            "speed": combatant.speed,
            "skills": [skill.name for skill in combatant.skills],
            "kind": "beast" if combatant.character_id < -1 else "cultivator",
            "preparedPower": round(combatant.prepared_power, 1),
            "definitionId": combatant.definition_id,
        }

    def _record_battle(
        self,
        source: str,
        left,
        right,
        outcome,
        region_id: int,
        important: bool = False,
        incident: Optional[CombatIncident] = None,
    ) -> dict:
        self._battle_sequence += 1
        record = {
            "id": self._battle_sequence,
            "stable_id": new_instance_id("battle"),
            "tick": self.current_tick,
            "source": source,
            "region_id": int(region_id or 0),
            "region": self.get_region_name(region_id),
            "left": self._combatant_snapshot(left),
            "right": self._combatant_snapshot(right),
            "winner": outcome.winner,
            "result": outcome.result_type.value,
            "turns": outcome.turns,
            "log": [row.to_dict() for row in outcome.log],
            "casualties": list(outcome.casualties),
            "escaped": list(outcome.escaped),
            "surrendered": list(outcome.surrendered),
            "objective": incident.objective if incident else getattr(outcome, "objective", "defeat"),
            "important": bool(important),
            "involves_player": left.character_id == self.PLAYER_ID or right.character_id == self.PLAYER_ID,
            "incident_id": incident.incident_id if incident else "",
            "situation_id": incident.situation_id if incident else "",
            "place_id": incident.place_id if incident else "",
            "place": incident.place_name if incident else self.get_region_name(region_id),
            "cause": incident.cause if incident else source,
            "source_ids": list(incident.source_ids) if incident else [],
            "player_response": incident.response if incident else "",
            "threat": dict(incident.threat) if incident else {},
            "aftermath": {},
        }
        record["replay_link"] = f"battle:{record['stable_id']}"
        self._battle_records.append(record)
        self._battle_records = self._battle_records[-BATTLE_HISTORY_LIMIT:]
        if record["involves_player"]:
            self._player_battle_records.append(record)
            self._player_battle_records = self._player_battle_records[-PLAYER_BATTLE_HISTORY_LIMIT:]
        self._record_world_incident("combat", region_id, f"Battle: {left.name} vs {right.name}", {"battle_id": record["id"]})
        return record

    def get_battles(self, limit: int = BATTLE_HISTORY_LIMIT) -> list[dict]:
        return self._battle_records[-max(1, int(limit)):]

    def get_player_battles(self, limit: int = PLAYER_BATTLE_HISTORY_LIMIT) -> list[dict]:
        """Return only fights involving the current player identity.

        NPC battles remain available to NPC Fate Chronicles/world incidents but do
        not flood the player's dedicated Battle Observatory.
        """
        return self._player_battle_records[-max(1, int(limit)):]

    def get_battle(self, battle_id: int) -> Optional[dict]:
        return next((row for row in self._battle_records if row["id"] == int(battle_id)), None)

    def get_player_battle(self, battle_id: int) -> Optional[dict]:
        battle = self.get_battle(battle_id)
        return battle if battle and battle.get("involves_player") else None

    def _transfer_one_item(self, loser, winner, reason: str) -> Optional[Item]:
        if not hasattr(loser, "inventory") or not hasattr(winner, "inventory"):
            return None
        candidates = [
            item for item in loser.inventory
            if item.item_type != ItemType.CURRENCY
        ]
        if not candidates:
            return None
        item = max(candidates, key=lambda row: (row.rarity.rank, row.effect_value))
        removed = loser.inventory.remove_item(item.name, 1)
        if not removed:
            return None
        removed.quantity = 1
        removed.record_history(self.current_tick, "combat_transfer", owner=winner.name, detail=reason)
        if not winner.inventory.add_item(removed):
            loser.inventory.add_item(removed)
            return None
        return removed

    def respond_to_combat(self, choice_id: str) -> tuple[bool, str, Optional[int]]:
        incident = self._pending_combat
        if not incident or incident.status != CombatIncidentStatus.PENDING:
            return False, "No combat incident is waiting for a response.", None
        choice = next((row for row in incident.choices if row.choice_id == str(choice_id)), None)
        if not choice:
            return False, "Unknown combat response.", None
        if not choice.eligible:
            return False, choice.reason or "That response is not eligible here.", None

        incident.response = choice.choice_id
        decision_rng = self.rng_streams.stream("combat.decision")
        with self.domain_scope("command.combat_response"):
            if choice.choice_id == "withdraw":
                if decision_rng.random() < incident.escape_chance:
                    return self._complete_combat_without_battle(
                        incident,
                        f"You withdrew from {incident.opponent_name} before the conflict closed around you.",
                        "withdrawal_succeeded",
                    )
                incident.surprise = True
                incident.response = "failed_withdrawal"
            elif choice.choice_id == "negotiate":
                target = self.get_npc_by_id(incident.target_npc_id) if incident.target_npc_id else None
                relationship = self.relationship_manager.get_relationship(self.PLAYER_ID, target.id) if target else None
                chance = 0.32 + incident.law_level * 0.035 + ((relationship.value if relationship else 0) / 300.0)
                if decision_rng.random() < max(0.10, min(0.82, chance)):
                    if target:
                        self.relationship_manager.modify_relationship(self.PLAYER_ID, target.id, "negotiated_conflict", 4)
                    return self._complete_combat_without_battle(
                        incident,
                        f"The claim was settled with {incident.opponent_name} before techniques were released.",
                        "negotiated_resolution",
                    )
                incident.surprise = True
                incident.response = "failed_negotiation"
            elif choice.choice_id == "call_aid":
                law = resolve_law_response(
                    incident.law_level, incident.security, incident.witness_ids,
                    incident.objective, choice.choice_id, False, False,
                )
                law["intervention"] = "local authority separated the participants"
                law["stateChanged"] = True
                self._law_records.append({"tick": self.current_tick, "incidentId": incident.incident_id, **law})
                incident.event.data["law_outcome"] = law
                return self._complete_combat_without_battle(
                    incident,
                    f"Local authority answered the call and contained {incident.opponent_name}.",
                    "authority_intervention",
                )

            incident.status = CombatIncidentStatus.ACCEPTED
            battle_id = self._resolve_pending_combat(incident)
            return True, incident.result_summary, battle_id

    def _complete_combat_without_battle(
        self,
        incident: CombatIncident,
        summary: str,
        consequence: str,
    ) -> tuple[bool, str, Optional[int]]:
        incident.status = CombatIncidentStatus.AVOIDED
        incident.result_summary = summary
        event = incident.event
        event.description = summary
        event.data["combat_resolution"] = incident.status.value
        event.data["player_response"] = incident.response
        event.data["battle_id"] = None
        event.data["consequences"] = list(event.data.get("consequences") or []) + [consequence]
        self._finalize_procedural_event(
            event,
            incident.situation_record,
            bool(event.data.get("allow_chain_start_after_resolution")),
        )
        self._pending_combat = None
        self._release_pause_token(incident.pause_token)
        return True, summary, None

    def _resolve_pending_combat(self, incident: CombatIncident) -> int:
        event = incident.event
        data = event.data
        target_npc = self.get_npc_by_id(incident.target_npc_id) if incident.target_npc_id else None
        player_combatant = self._combatant_for_character(self.player)
        if target_npc and target_npc.is_alive and target_npc.current_place_id == self.player.current_place_id:
            opponent = self._combatant_for_character(target_npc)
        else:
            target_npc = None
            opponent = self._beast_combatant(
                incident.opponent_definition_id,
                incident.opponent_population_id,
            )

        if incident.response in {"failed_withdrawal", "failed_negotiation"}:
            player_combatant.add_buff(
                "defense exposed opening",
                -max(1, round(player_combatant.defense * 0.40)),
                7,
            )
            player_combatant.add_buff(
                "speed surprised opening",
                -max(1, round(player_combatant.speed * 0.40)),
                7,
            )
        if incident.objective == "first_blood":
            player_combatant.defeat_threshold = 0.55
            opponent.defeat_threshold = 0.55

        player_start_hp = player_combatant.current_hp
        opponent_start_hp = opponent.current_hp
        outcome = self.combat_system.resolve_duel(
            player_combatant,
            opponent,
            objective=incident.objective,
        )
        battle_record = self._record_battle(
            "player_incident",
            player_combatant,
            opponent,
            outcome,
            self.player.region_id,
            important=True,
            incident=incident,
        )
        incident.battle_id = battle_record["id"]
        data["battle_id"] = battle_record["id"]
        data["replay_link"] = battle_record["replay_link"]
        data["combat"] = outcome.to_dict()
        data["player_response"] = incident.response
        self.player.record_life_stat("battles")
        player_won = outcome.winner == self.PLAYER_ID
        if player_won:
            self.player.record_life_stat("victories")

        player_defeated = (
            self.PLAYER_ID in outcome.casualties
            or self.PLAYER_ID in outcome.surrendered
            or self.PLAYER_ID in outcome.escaped
        )
        opponent_defeated = (
            opponent.character_id in outcome.casualties
            or opponent.character_id in outcome.surrendered
            or opponent.character_id in outcome.escaped
        )
        player_casualty = self.PLAYER_ID in outcome.casualties
        opponent_casualty = opponent.character_id in outcome.casualties
        aftermath_rng = self.rng_streams.stream("combat.aftermath")
        lethal_objective = incident.objective != "first_blood"
        player_lethality = (
            PLAYER_COMBAT_LETHALITY_CHANCE if target_npc
            else PLAYER_BEAST_LETHALITY_CHANCE
        )
        player_death_pending = bool(
            player_casualty
            and lethal_objective
            and not self.debug_immortal
            and getattr(self.player, "death_escape_charges", 0) <= 0
            and aftermath_rng.random() < player_lethality
        )
        target_died = False
        if (
            target_npc
            and opponent_casualty
            and lethal_objective
            and aftermath_rng.random() < PLAYER_COMBAT_LETHALITY_CHANCE
        ):
            target_died = self._try_npc_death(
                target_npc,
                f"killed by {self.player.name} in combat",
                killer=self.player,
            )
            if target_died:
                self.player.record_life_stat("cultivator_kills")

        self._sync_character_from_combat(
            self.player,
            player_combatant,
            defeated_nonlethal=player_defeated,
        )
        if target_npc:
            self._sync_character_from_combat(
                target_npc,
                opponent,
                defeated_nonlethal=opponent_defeated,
            )

        consequences = list(data.get("consequences") or [])
        consequences.append("victory" if player_won else "defeat")
        if player_death_pending:
            consequences.append("player_death")
        if target_died:
            consequences.append("target_death")
        ownership_transfers = []
        wounds = []
        player_damage_ratio = max(0.0, (player_start_hp - player_combatant.current_hp) / max(1, player_combatant.max_hp))
        opponent_damage_ratio = max(0.0, (opponent_start_hp - opponent.current_hp) / max(1, opponent.max_hp))
        if player_damage_ratio >= 0.20 and not player_death_pending:
            wound = apply_combat_wound(
                self.player,
                aftermath_rng,
                battle_record["stable_id"],
                self.current_tick,
                severity="severe" if player_defeated else "moderate",
                preferred_tags=("qi",) if opponent.cultivation_path == "Soul" else ("body",),
            )
            wounds.append({"ownerId": self.player.stable_id, **wound})
            consequences.append("persistent_wound")
        if target_npc and opponent_damage_ratio >= 0.20 and not target_died:
            wound = apply_combat_wound(
                target_npc,
                aftermath_rng,
                battle_record["stable_id"],
                self.current_tick,
                severity="severe" if opponent_defeated else "moderate",
                preferred_tags=("body",),
            )
            wounds.append({"ownerId": target_npc.stable_id, **wound})

        if target_npc:
            self._known_npc_ids.add(target_npc.id)
            rel = self.relationship_manager.modify_relationship(
                self.PLAYER_ID,
                target_npc.id,
                "supervised_duel" if incident.objective == "first_blood" else "violent_conflict",
                -4 if incident.objective == "first_blood" else -14,
            )
            data["relationship_after"] = rel.value
            if incident.objective == "settle_claim" and (player_defeated or opponent_defeated):
                loser, winner = (target_npc, self.player) if player_won else (self.player, target_npc)
                transferred = self._transfer_one_item(loser, winner, f"claim resolved in {battle_record['stable_id']}")
                if transferred:
                    transfer = {
                        "itemId": transferred.item_id,
                        "itemName": transferred.name,
                        "from": loser.name,
                        "to": winner.name,
                        "reason": "settled combat claim",
                    }
                    ownership_transfers.append(transfer)
                    consequences.append("ownership_transfer")
            self.add_npc_event(
                target_npc.id,
                "combat_result",
                f"{target_npc.name}'s conflict with {self.player.name} ended: {outcome.result_type.value}.",
                {"battle_id": battle_record["id"], "objective": incident.objective},
            )
        elif player_won:
            self.player.record_life_stat("beast_kills")
            place = self.current_place
            population = next((
                row for row in getattr(place, "enemy_populations", [])
                if row.get("population_id") == incident.opponent_population_id
            ), None)
            if population:
                population["count"] = max(0, int(population.get("count", 1)) - 1)
                population["state_version"] = int(population.get("state_version", 0)) + 1
                consequences.append("ecology_population_changed")
            if self.rng_streams.stream("combat.loot").random() < BEAST_LOOT_CHANCE:
                reward = ProceduralItemFactory.create_random_item(
                    stage=max(1, get_enemy_archetype(incident.opponent_definition_id).stage),
                    luck=self.player.luck,
                    item_type=ItemType.MATERIAL,
                    source=incident.opponent_definition_id,
                    preferred_path=self.player.cultivation.path,
                )
                reward.record_history(
                    self.current_tick,
                    "ownership_transfer",
                    owner=self.player.name,
                    detail=f"claimed from {incident.opponent_population_id}",
                )
                if self.player.add_item(reward):
                    data["reward_item"] = reward.to_dict()
                    ownership_transfers.append({
                        "itemId": reward.item_id,
                        "itemName": reward.name,
                        "from": incident.opponent_population_id,
                        "to": self.player.name,
                        "reason": "ecological combat remains",
                    })
                    consequences.append("loot_acquired")

        data["player_died"] = player_death_pending
        data["target_died"] = target_died
        lethal = bool(player_death_pending or target_died)
        law = resolve_law_response(
            incident.law_level,
            incident.security,
            incident.witness_ids,
            incident.objective,
            incident.response,
            lethal,
            player_won,
        )
        if law["stateChanged"]:
            self._law_records.append({"tick": self.current_tick, "incidentId": incident.incident_id, **law})
        outcome_causes = outcome_cause_breakdown(
            incident.threat,
            outcome,
            incident.response,
            incident.objective,
        )
        aftermath = {
            "summary": (
                f"The encounter with {incident.opponent_name} ended the incarnation."
                if player_death_pending
                else f"Objective achieved against {incident.opponent_name}."
                if player_won
                else f"{incident.opponent_name} controlled the outcome."
            ),
            "playerWon": player_won,
            "objective": incident.objective,
            "wounds": wounds,
            "ownershipTransfers": ownership_transfers,
            "law": law,
            "topCauses": outcome_causes,
            "replayLink": battle_record["replay_link"],
        }
        battle_record["aftermath"] = aftermath
        data.update({
            "victory": player_won,
            "target_name": incident.opponent_name,
            "consequences": consequences,
            "wounds": wounds,
            "ownership_transfers": ownership_transfers,
            "law_outcome": law,
            "outcome_causes": outcome_causes,
            "aftermath": aftermath,
        })
        self._unlock_feature("combat_stance", "surviving a real exchange reveals how learned forms are assigned")
        mastery_gains = self._practice_combat_techniques(self.player, outcome)
        if mastery_gains:
            data["technique_mastery_up"] = mastery_gains

        event.description = (
            f"{incident.objective.replace('_', ' ').title()} ended after {outcome.turns} exchanges: "
            + (f"you prevailed over {incident.opponent_name}." if player_won else f"{incident.opponent_name} prevailed.")
        )
        incident.status = CombatIncidentStatus.RESOLVED
        incident.result_summary = event.description
        self._finalize_procedural_event(
            event,
            incident.situation_record,
            bool(data.get("allow_chain_start_after_resolution")),
        )
        self._pending_combat = None
        self._release_pause_token(incident.pause_token)
        if player_death_pending:
            self._handle_player_death(
                f"killed by {incident.opponent_name} in combat",
                killer=target_npc,
            )
        return battle_record["id"]

    def _seed_revenge(self, dead_character, killer) -> None:
        if not self.world:
            return
        for npc in self.world.npcs:
            if not npc.is_alive or npc.id in {dead_character.id, getattr(killer, "id", None)}:
                continue
            belief = self.npc_intent_system.belief(npc, "killed_by", dead_character.id)
            knows_killer = bool(
                belief and float(belief.get("confidence", 0.0)) >= 0.55
                and belief.get("value") == int(killer.id)
            )
            if dead_character.id in getattr(npc, "known_allies", []) and knows_killer:
                npc.add_threat(int(killer.id))
                self.add_npc_event(
                    npc.id,
                    "revenge_seed",
                    f"{npc.name} accepted sourced word that {killer.name} killed {dead_character.name} and swore to remember it.",
                    {"victim_id": dead_character.id, "killer_id": killer.id, "belief": dict(belief)},
                )

    def resolve_npc_combat(self, attacker) -> list[dict]:
        """Resolve one NPC's chosen fight action and return its private-log event."""
        if not self.world or not attacker.is_alive:
            return []
        last = self._npc_combat_cooldowns.get(attacker.id, -10_000)
        if self.current_tick - last < 30:
            return []

        attacker_place = self.get_place(attacker.current_place_id)
        nearby = [
            npc for npc in self.world.npcs
            if npc.is_alive
            and npc.id != attacker.id
            and npc.region_id == attacker.region_id
            and npc.current_place_id == attacker.current_place_id
        ]
        hostile = []
        for npc in nearby:
            rel = self.relationship_manager.get_relationship(attacker.id, npc.id)
            if npc.id in attacker.known_threats or (rel and rel.value <= -20):
                hostile.append(npc)

        wants_cultivator = bool(hostile) or (
            nearby
            and attacker_place is not None
            and "civilized" not in attacker_place.tags
            and any(trait.value in {"cruel", "vengeful"} for trait in attacker.personality_traits)
            and random.random() < 0.55
        )
        target = random.choice(hostile or nearby) if wants_cultivator and nearby else None
        self._npc_combat_cooldowns[attacker.id] = self.current_tick

        attacker_c = self._combatant_for_character(attacker)
        if target:
            self._npc_combat_cooldowns[target.id] = self.current_tick
            target_c = self._combatant_for_character(target)
            outcome = self.combat_system.resolve_duel(attacker_c, target_c)
            battle_record = self._record_battle(
                "npc_duel", attacker_c, target_c, outcome, attacker.region_id,
                important=(attacker.id in self._known_npc_ids or target.id in self._known_npc_ids or attacker.tracked_by_player or target.tracked_by_player),
            )
            attacker_won = outcome.winner == attacker.id
            attacker_down = attacker.id in outcome.casualties
            target_down = target.id in outcome.casualties
            self.relationship_manager.modify_relationship(attacker.id, target.id, "violent_conflict", -15)
            self._practice_combat_techniques(attacker, outcome)
            self._practice_combat_techniques(target, outcome)

            if attacker_won:
                self._sync_character_from_combat(attacker, attacker_c)
                if target_down and random.random() < CULTIVATOR_LETHALITY_CHANCE:
                    death_stuck = self._try_npc_death(target, f"killed by {attacker.name} in combat", killer=attacker)
                    if death_stuck:
                        transferred = self._transfer_one_item(target, attacker, f"taken after killing {target.name}")
                        message = f"{attacker.name} killed {target.name} after a {outcome.turns}-exchange duel."
                        if transferred:
                            message += f" {attacker.name} took {transferred.name}."
                    else:
                        message = f"{attacker.name} struck {target.name} down, but {target.name}'s {target.fate_grade} destiny escaped death."
                else:
                    self._sync_character_from_combat(target, target_c, defeated_nonlethal=target_down)
                    message = f"{attacker.name} defeated {target.name}; both survived the clash."
                    self.add_npc_event(target.id, "combat_loss", f"{target.name} lost a duel to {attacker.name}.", {})
            else:
                self._sync_character_from_combat(target, target_c)
                if attacker_down and random.random() < CULTIVATOR_LETHALITY_CHANCE:
                    death_stuck = self._try_npc_death(attacker, f"killed by {target.name} in combat", killer=target)
                    if death_stuck:
                        transferred = self._transfer_one_item(attacker, target, f"taken after killing {attacker.name}")
                        message = f"{target.name} killed {attacker.name} after a {outcome.turns}-exchange duel."
                        if transferred:
                            message += f" {target.name} claimed {transferred.name}."
                    else:
                        message = f"{attacker.name} should have died to {target.name}, but their {attacker.fate_grade} destiny forced one more escape."
                else:
                    self._sync_character_from_combat(attacker, attacker_c, defeated_nonlethal=attacker_down)
                    message = f"{attacker.name} challenged {target.name} and was forced to retreat."
                self.add_npc_event(target.id, "combat_win", f"{target.name} defeated {attacker.name}.", {})

            return [{
                "type": "npc_combat",
                "message": message,
                "data": {
                    "character_id": attacker.id,
                    "target_id": target.id,
                    "target_name": target.name,
                    "opponent_kind": "cultivator",
                    "combat": outcome.to_dict(),
                    "battle_id": battle_record["id"],
                },
            }]

        place = attacker_place
        if not place:
            return []
        populations = list(getattr(place, "enemy_populations", []) or [])
        if not populations:
            return []
        population = random.choice(populations)
        beast_context = {
            "actor_stable_id": attacker.stable_id,
            "place_stable_id": place.stable_id,
            "place_kind": place.kind,
            "place_tags": list(place.tags),
            "law_level": place.law_level,
            "security": place.security,
            "current_tick": self.current_tick,
            "situation_sources": ([{
                "actor_id": population["population_id"],
                "current_place_id": place.stable_id,
                "source_type": "local_population",
                "source_id": population["population_id"],
                "observed_tick": self.current_tick,
            }] if "beast_habitat" in place.tags else []),
        }
        if not validate_beast_incident_context(beast_context).allowed:
            return []

        beast_name = population["name"]
        beast = self._beast_combatant(population["definition_id"], population["population_id"])
        outcome = self.combat_system.resolve_duel(attacker_c, beast)
        battle_record = self._record_battle(
            "npc_beast", attacker_c, beast, outcome, attacker.region_id,
            important=(attacker.id in self._known_npc_ids or attacker.tracked_by_player),
        )
        won = outcome.winner == attacker.id
        attacker_down = attacker.id in outcome.casualties
        self._practice_combat_techniques(attacker, outcome)
        if won:
            self._sync_character_from_combat(attacker, attacker_c)
            message = f"{attacker.name} hunted and defeated a {beast_name}."
            if random.random() < BEAST_LOOT_CHANCE:
                loot = ProceduralItemFactory.create_random_item(
                    stage=attacker.cultivation.stage,
                    luck=attacker.luck,
                    item_type=ItemType.MATERIAL if random.random() < 0.82 else None,
                    source="npc_beast_combat",
                    preferred_path=attacker.cultivation.path,
                )
                loot.record_history(self.current_tick, "acquired", owner=attacker.name, detail=f"spoils from {beast_name}")
                if attacker.inventory.add_item(loot):
                    message += f" The beast yielded {loot.name}."
        else:
            if attacker_down and random.random() < NPC_BEAST_LETHALITY_CHANCE:
                death_stuck = self._try_npc_death(attacker, f"killed by a {beast_name}", killer=None)
                if death_stuck:
                    message = f"{attacker.name} was killed by a {beast_name} in {self.get_region_name(attacker.region_id)}."
                else:
                    message = f"A {beast_name} nearly ended {attacker.name}, but their {attacker.fate_grade} destiny carried them out alive."
            else:
                self._sync_character_from_combat(attacker, attacker_c, defeated_nonlethal=True)
                message = f"{attacker.name} survived a brutal encounter with a {beast_name} and retreated wounded."
        return [{
            "type": "npc_combat",
            "message": message,
            "data": {
                "character_id": attacker.id,
                "target_name": beast_name,
                "opponent_kind": "beast",
                "combat": outcome.to_dict(),
                "battle_id": battle_record["id"],
            },
        }]

    def _announce_npc_death_if_relevant(self, dead_npc, killer, message: str) -> None:
        if dead_npc.id in self._known_npc_ids or dead_npc.is_fated or dead_npc.tracked_by_player:
            self.add_event(
                "npc_death",
                f"☠ {message}",
                {"npc_id": dead_npc.id, "killer_id": getattr(killer, "id", None)},
            )

    # ------------------------------------------------------------------
    # Life ending / rebirth
    # ------------------------------------------------------------------
    def _calculate_dao_earned(self, player) -> int:
        stats = getattr(player, "life_stats", {})
        # Meta growth rewards distinct life achievements, not technique spam or
        # farming weak opponents. A failed first life still leaves one trace.
        meaningful = (
            max(0, player.cultivation.stage - 1) * 3
            + stats.get("breakthroughs", 0) // 3
            + min(3, stats.get("victories", 0) // 10)
            + min(3, stats.get("rare_treasures", 0) // 2)
            + (1 if player.age >= 60 else 0)
        )
        return max(1, min(15, 1 + int(meaningful)))

    def _handle_player_death(self, cause: str, killer=None) -> bool:
        if not self.player or not self.player.is_alive or self._rebirth_pending is not None:
            return False
        if self.debug_immortal:
            self.player.is_alive = True
            self.player.hp = max(1.0, self.player.hp, self.player.max_hp * 0.05)
            return False
        if cause != "old age" and getattr(self.player, "death_escape_charges", 0) > 0:
            self.player.death_escape_charges -= 1
            self.player.hp = max(1.0, self.player.max_hp * 0.12)
            self.player.qi = max(self.player.qi, self.player.max_qi * 0.10)
            self.add_event(
                "death_escaped",
                f"◈ Soul Anchor shattered. {self.player.name} escaped {cause} with one breath remaining.",
                {"cause": cause},
            )
            self._record_world_incident("destiny_escape", self.player.region_id, f"{self.player.name} escaped death", {"cause": cause})
            return False

        self.player.die(cause=cause, tick=self.current_tick, killer_id=getattr(killer, "id", None))
        earned = self._calculate_dao_earned(self.player)
        self.player.add_dao_points(earned)
        record = dict(self.player.death_record)
        record.update({
            "dao_earned": earned,
            "relationships": self._relationship_legacy(self.PLAYER_ID),
            "dao_available": self.player.dao_points,
            "life_stats": dict(self.player.life_stats),
            "items": [item.name for item in self.player.inventory.items[:8]],
            "equipment": [item.name for item in self.player.equipment.values() if item],
            "rebirth_count": self.player.rebirth_count,
        })
        record.update(self.reedfall_campaign.build_epitaph(self.player, cause, self))
        self._past_incarnations.append(record)
        self._rebirth_pending = record
        self.add_event(
            "player_death",
            f"☠ {self.player.name}'s incarnation ended at age {self.player.exact_age:.1f}: {cause}. +{earned} Dao Points await the next life.",
            record,
        )
        self._record_world_incident("player_death", self.player.region_id, f"{self.player.name}'s life ended", record)
        self.pause()
        return True

    def _archive_incarnation_relationships(self, old_player) -> None:
        """Move meaningful ties into NPC chronicles before PLAYER_ID is reused."""
        for rel in self.relationship_manager.get_all_relationships_for(self.PLAYER_ID):
            other_id = rel.char_b_id if rel.char_a_id == self.PLAYER_ID else rel.char_a_id
            npc = self.get_npc_by_id(other_id)
            if not npc:
                continue
            if abs(rel.value) < 15 and not rel.memories:
                continue
            memory = rel.strongest_memory
            suffix = f" Their strongest memory was {memory.get('type').replace('_', ' ')}." if memory else ""
            self.add_npc_event(
                npc.id,
                "past_incarnation_memory",
                f"{npc.name} remembers the late {old_player.name} as {rel.type.value} ({rel.value:+d}).{suffix}",
                {"past_player_name": old_player.name, "relationship": rel.type.value, "value": rel.value},
            )
            # The next incarnation is not literally the same social identity.
            npc.known_threats = [value for value in npc.known_threats if value != self.PLAYER_ID]
            npc.known_allies = [value for value in npc.known_allies if value != self.PLAYER_ID]

    def get_rebirth_state(self) -> dict:
        if self._rebirth_pending is None or not self.player:
            # QML evaluates bindings inside invisible controls too. Always return
            # a shape-complete object so a state transition cannot produce
            # `undefined could not be converted to an object` warnings.
            return {
                "pending": False,
                "summary": {},
                "daoPoints": 0,
                "perks": [],
                "techniques": [],
                "items": [],
            }
        player = self.player
        techniques = [{"id": "", "name": "No remembered technique", "rarity": ""}] + [
            {"id": tech.technique_id, "name": tech.name, "rarity": tech.rarity.value}
            for tech in player.techniques
        ]
        legacy_items = [{"name": "", "rarity": "", "type": "No legacy item"}]
        for item in list(player.inventory.items) + [row for row in player.equipment.values() if row]:
            if item and item.item_type != ItemType.CURRENCY:
                legacy_items.append({"name": item.name, "rarity": item.rarity.value, "type": item.item_type.value})
        perks = [{"id": "", "name": "Keep Dao Points for a later life", "cost": 0, "description": "Choose no new permanent perk.", "owned": False, "affordable": True}]
        for perk in REBIRTH_PERKS:
            owned = perk["id"] in self._persistent_bonuses
            row = dict(perk)
            row["owned"] = owned
            row["affordable"] = owned or player.dao_points >= perk["cost"]
            perks.append(row)
        summary = dict(self._rebirth_pending)
        summary.update(summary.get("life_stats", {}))
        return {
            "pending": True,
            "summary": summary,
            "daoPoints": player.dao_points,
            "perks": perks,
            "techniques": techniques,
            "items": legacy_items[:30],
        }

    def complete_rebirth(self, perk_id: str = "", technique_id: str = "", item_name: str = "") -> tuple[bool, str]:
        if self._rebirth_pending is None or not self.player:
            return False, "No incarnation is awaiting rebirth."
        old_player = self.player
        chosen_technique = old_player.get_technique(technique_id) if technique_id else None
        chosen_item = None
        if item_name:
            chosen_item = old_player.inventory.get_item(item_name)
            if chosen_item is None:
                chosen_item = next((row for row in old_player.equipment.values() if row and row.name == item_name), None)

        if perk_id:
            perk = next((row for row in REBIRTH_PERKS if row["id"] == perk_id), None)
            if not perk:
                return False, "Unknown rebirth perk."
            if perk_id not in self._persistent_bonuses:
                if old_player.dao_points < perk["cost"]:
                    return False, "Not enough Dao Points."
                old_player.spend_dao_points(perk["cost"])
                self._persistent_bonuses.append(perk_id)

        remaining_dao = old_player.dao_points
        rebirth_count = old_player.rebirth_count + 1
        legacy_technique = Technique.from_dict(chosen_technique.to_dict()) if chosen_technique else None
        legacy_item = Item.from_dict(chosen_item.to_dict()) if chosen_item else None
        legacy_claim = self.reedfall_campaign.register_legacy(
            old_player, legacy_technique, legacy_item, self.world,
        )

        self._archive_incarnation_relationships(old_player)
        self.add_event(
            "legacy_echo",
            f"✧ {old_player.name}'s final words and unfinished Dao remained in the world after death.",
            {"past_player_name": old_player.name, "region_id": old_player.region_id},
        )

        # Between lives the world continues without a player actor.
        skip_years = random.randint(REBIRTH_WORLD_SKIP_MIN_YEARS, REBIRTH_WORLD_SKIP_MAX_YEARS)
        skip_ticks = skip_years * GAME_HOURS_PER_YEAR
        for _ in range(skip_ticks):
            self.time_system.advance_tick()

        self.relationship_manager.clear_character(self.PLAYER_ID)
        self.random_events = RandomEventsGenerator()
        self.event_chain_system = EventChainSystem(self.random_events)
        self.player = self._create_player(self._persistent_bonuses)
        self.player.dao_points = remaining_dao
        self.player.rebirth_count = rebirth_count
        if self.world and self.world.regions:
            self.player.region_id = random.choice(self.world.regions).id
            rebirth_place = next(
                (place for place in self.world.places if place.region_id == self.player.region_id and place.kind in {"city", "settlement"}),
                None,
            )
            if rebirth_place:
                self.player.current_place_id = rebirth_place.id
        self._player_travel = None
        # Economy, task outcomes and unresolved obligations belong to the world,
        # not to an incarnation.  Recasting the task table here used to erase
        # completed/failed commissions and made rebirth a disguised campaign
        # reset, so the existing TaskSystem deliberately survives.
        # A selected echo is placed with an owner in the changed world. It is
        # a discoverable legacy objective, never free next-life inventory.
        self.gacha_system.initialize_clock(self.current_tick)
        self._last_breakthrough_ready_state = None
        self._last_npc_encounter_tick = self.current_tick
        self._rebirth_pending = None
        self.reedfall_campaign.begin_second_life(self, skip_years)
        self.add_event(
            "rebirth",
            f"☯ After {skip_years} world year{'s' if skip_years != 1 else ''}, a new incarnation awakened as {self.player.name} in {self.get_region_name(self.player.region_id)}.",
            {"rebirth_count": rebirth_count, "world_skip_years": skip_years, "legacyClaim": legacy_claim},
        )
        self.start(TimeSpeed.X1)
        return True, f"Reborn after {skip_years} years. The world did not wait."

    def get_past_incarnations(self) -> list[dict]:
        return list(self._past_incarnations)

    # ------------------------------------------------------------------
    # Player actions
    # ------------------------------------------------------------------
    def set_player_activity(self, activity: str) -> tuple[bool, str]:
        if not self.player or not self.player.is_alive:
            return False, "No living incarnation can act."
        if self._player_travel:
            return False, "You are already travelling. The route must be completed first."
        if not self.player.set_activity(activity):
            return False, "Unknown activity."
        labels = {"cultivate": "entered closed-door cultivation", "explore": "began wandering the connected regions", "rest": "withdrew to recover"}
        self.add_event("player_activity", f"◌ {self.player.name} {labels[activity]}.", {"activity": activity})
        return True, activity.title()

    def travel_player_to_region(self, region_id: int, automatic: bool = False) -> tuple[bool, str]:
        if not self.player or not self.world or not self.player.is_alive:
            return False, "Travel is unavailable."
        current = next((row for row in self.world.regions if row.id == self.player.region_id), None)
        target = next((row for row in self.world.regions if row.id == int(region_id)), None)
        if not current or not target:
            return False, "Unknown route."
        if target.id == current.id:
            return False, "You are already here."
        if target.id not in current.connections:
            return False, "Only connected regions can be reached directly."
        destination = next((place for place in self.world.places if place.region_id == target.id and place.kind in {"city", "settlement"}), None)
        return self.travel_player_to_place(destination.id) if destination else (False, "No known destination in that region.")

    def travel_player_to_place(self, place_id: int) -> tuple[bool, str]:
        if not self.player or not self.world or not self.player.is_alive:
            return False, "Travel is unavailable."
        if self._player_travel:
            return False, "A journey is already underway."
        target = self.get_place(place_id)
        origin = self.current_place
        if not target or not target.discovered:
            return False, "That place has not been discovered."
        if origin and origin.id == target.id:
            return False, "You are already here."
        if not self.can_enter_place(target):
            return False, f"The gates are closed. Reach {target.access_realm} realm or earn the sect's recognition."
        from_x = origin.map_x if origin else next((r.map_x for r in self.world.regions if r.id == self.player.region_id), 0.5)
        from_y = origin.map_y if origin else next((r.map_y for r in self.world.regions if r.id == self.player.region_id), 0.5)
        route_plan = self.world.route_plan(origin.id, target.id, discovered_only=True) if origin else []
        if origin and not route_plan and target.discovered:
            # Knowing a place includes at least one usable approach; reveal the
            # shortest authored path instead of allowing map teleportation.
            route_plan = self.world.route_plan(origin.id, target.id, discovered_only=False)
            for route in route_plan:
                route.discovered = True
        if origin and not route_plan:
            return False, "No discovered open route reaches that place. Follow a rumor, task or guide first."
        realm_factor = {1: 1.0, 2: 0.78, 3: 0.56, 4: 0.38, 5: 0.25}.get(self.player.cultivation.stage, 0.22)
        raw_hours = sum(route.base_hours for route in route_plan) if route_plan else 12
        hours = max(8, int(round(raw_hours * realm_factor)))
        self._player_travel = {
            "from_place_id": origin.id if origin else 0, "target_place_id": target.id,
            "depart_tick": self.current_tick, "arrive_tick": self.current_tick + hours,
            "from_x": from_x, "from_y": from_y, "to_x": target.map_x, "to_y": target.map_y,
            "route_ids": [route.route_id for route in route_plan],
            "route_names": [route.name for route in route_plan],
            "danger_tier": max((route.danger_tier for route in route_plan), default=0),
        }
        self.player.activity = "travel"
        self.player.auto_cultivate = False
        return True, f"Journey to {target.name} begun — approximately {hours} in-game hours."

    def _spirit_stones(self) -> int:
        if not self.player:
            return 0
        stack = self.player.inventory.get_item("Basic Spirit Stone")
        return stack.quantity if stack else 0

    def _add_spirit_stones(self, amount: int) -> bool:
        item = get_item_by_name("basic_spirit_stone")
        if not item or not self.player:
            return False
        item.quantity = max(1, int(amount))
        return self.player.add_item(item)

    def get_shop_stock(self, place_id: int) -> list[dict]:
        place = self.get_place(place_id)
        if not place or "Shop" not in place.services and "Pill Pavilion" not in place.services:
            return []
        rows = self.economy_system.market_stock(place.id)
        place_names = {row.id: row.name for row in self.world.places}
        for row in rows:
            row["origins"] = [place_names.get(place_id, "Unknown source") for place_id in row.pop("originPlaceIds", [])]
            row["reasonSummary"] = " · ".join(row.get("reasons", []))
            row["routeSummary"] = " / ".join(route["name"] for route in row.get("routes", []))
        return rows

    def get_resource_source_routes(self, place_id: int) -> list[dict]:
        rows = self.economy_system.source_routes(place_id, self.current_tick)
        place = self.get_place(place_id)
        for row in rows:
            row["sourceName"] = place.name if place else "Unknown source"
        return rows

    def acquire_resource_route(self, place_id: int, resource_id: str, route_id: str) -> tuple[bool, str]:
        place = self.get_place(place_id)
        if not self.player or not place or not self.current_place or self.current_place.id != place.id:
            return False, "You must stand at the resource source."
        definition = RESOURCE_DEFINITIONS.get(resource_id)
        if not definition:
            return False, "Unknown resource."
        item = get_item_by_name(definition.item_key)
        if not item:
            return False, "The resource has no item definition."
        if not self.player.inventory.get_item(item.name) and self.player.inventory.is_full():
            return False, "Inventory is full."
        success, message, lots, hours = self.economy_system.acquire_at_source(
            place.id, resource_id, route_id, self.player.stable_id, self.current_tick,
        )
        if not success:
            return False, message
        item.quantity = sum(row.quantity for row in lots)
        item.metadata.update({"lotIds": [row.lot_id for row in lots], "resourceId": definition.definition_id, "route": route_id})
        for lot in lots:
            item.record_history(self.current_tick, lot.state.lower(), owner=self.player.name, detail=f"lot={lot.lot_id}; route={route_id}; origin={lot.origin_place_id}")
        self.player.add_item(item)
        if hours:
            self._session_time_skip = True
            try:
                for _ in range(hours):
                    self.time_system.advance_tick()
            finally:
                self._session_time_skip = False
        self._unlock_feature("economy_provenance", "working a physical source reveals its owner, yield and recovery cycle")
        return True, f"{message} Time spent: {hours} hours."

    def buy_shop_item(self, place_id: int, item_key: str) -> tuple[bool, str]:
        place = self.get_place(place_id)
        if not place or not self.current_place or place.id != self.current_place.id:
            return False, "You must be at this place to trade."
        stock = next((row for row in self.get_shop_stock(place.id) if row["key"] == item_key), None)
        definition = next((row for row in RESOURCE_DEFINITIONS.values() if row.item_key == item_key), None)
        item = get_item_by_name(item_key)
        if not stock or not definition or not item:
            return False, "The merchant does not carry that item."
        if not stock.get("available"):
            return False, stock.get("accessReason") or "No free stock."
        if self._spirit_stones() < stock["price"]:
            return False, "Not enough spirit stones."
        existing = self.player.inventory.get_item(item.name)
        if not existing and self.player.inventory.is_full():
            return False, "Inventory is full."
        success, message, lots, total = self.economy_system.purchase(
            place.id, definition.definition_id, 1, self.player.stable_id, self.current_tick,
        )
        if not success:
            return False, message
        self.player.inventory.remove_item("Basic Spirit Stone", total)
        item.quantity = sum(row.quantity for row in lots)
        item.metadata.update({"lotIds": [row.lot_id for row in lots], "resourceId": definition.definition_id})
        for lot in lots:
            item.record_history(self.current_tick, "transferred", owner=self.player.name, detail=f"lot={lot.lot_id}; producer={lot.producer_id}; origin={lot.origin_place_id}")
        self.player.add_item(item)
        self._unlock_feature("economy_provenance", "market ownership, origin and scarcity can now be inspected")
        return True, f"Bought {item.name} for {total} spirit stones from finite stock."

    def sell_common_junk(self, place_id: int) -> tuple[bool, str]:
        place = self.get_place(place_id)
        if not place or not self.current_place or place.id != self.current_place.id or "Shop" not in place.services:
            return False, "A local shop is required."
        sellable = [
            item for item in list(self.player.inventory)
            if item.item_type in {ItemType.MATERIAL, ItemType.MISC}
            and item.rarity == ItemRarity.COMMON
            and item.name not in {"Five-Color Essence", "Moon Dew", "Refined Iron Sand"}
        ]
        if not sellable:
            return False, "No common junk or surplus materials to sell."
        earned = 0
        for item in sellable:
            earned += max(1, item.quantity * 2)
        treasury = self.economy_system.market_treasury.get(place.id, 0)
        if treasury < earned:
            return False, f"The shop can only pay {treasury} spirit stones today."
        for item in sellable:
            self.player.inventory.remove_item(item.name, item.quantity)
        self.economy_system.market_treasury[place.id] = treasury - earned
        self._add_spirit_stones(earned)
        return True, f"Sold common junk for {earned} spirit stones."

    def get_available_quest(self, place_id: int) -> Optional[dict]:
        active_ids = {quest.get("id") for quest in (self.player.active_quests if self.player else [])}
        quest = self.task_system.offer_at(place_id, active_ids)
        if quest:
            definition = RESOURCE_DEFINITIONS[quest["reward_resource_id"]]
            quest["reward_resource"] = definition.name
            quest["reward_resource_ru"] = definition.name_ru
        return quest

    def accept_place_quest(self, quest_id: str) -> tuple[bool, str]:
        if not self.player or not self.current_place:
            return False, "No quest can be accepted here."
        if any(row.get("id") == quest_id for row in self.player.active_quests):
            return False, "Quest already accepted."
        success, message, quest = self.task_system.accept(
            quest_id, self.current_place.id, self.current_tick,
        )
        if success and quest:
            definition = RESOURCE_DEFINITIONS[quest["reward_resource_id"]]
            self.player.active_quests.append({**quest, "reward_resource": definition.name, "reward_resource_ru": definition.name_ru})
            self._unlock_feature("economy_provenance", "this commission reserved a real owner-held reward lot")
            self.reedfall_campaign.discover_for_task(quest, self.world, self.player)
        return success, message

    def resolve_place_quest(self, quest_id: str, approach_id: str) -> tuple[bool, str]:
        if not self.player or not self.current_place:
            return False, "Reach the task location first."
        success, message = self.task_system.resolve(
            quest_id, approach_id, self.current_place.id,
            self.player.active_quests, self.current_tick,
        )
        if success:
            task = next((row for row in self.task_system.tasks if row.get("id") == quest_id), {})
            self.reedfall_campaign.on_task_resolved(task, approach_id, self)
        return success, message

    def claim_place_quest(self, quest_id: str) -> tuple[bool, str]:
        if not self.player or not self.current_place:
            return False, "Return to the quest giver first."
        success, message, lots, stones = self.task_system.claim(
            quest_id, self.current_place.id, self.player.active_quests,
            self.player.stable_id, self.current_tick,
        )
        if not success:
            return False, message
        if lots:
            definition = RESOURCE_DEFINITIONS[lots[0].resource_id]
            reward = get_item_by_name(definition.item_key)
            if reward:
                reward.quantity = sum(row.quantity for row in lots)
                reward.metadata.update({"lotIds": [row.lot_id for row in lots], "resourceId": definition.definition_id})
                for lot in lots:
                    reward.record_history(self.current_tick, "task_transfer", owner=self.player.name, detail=f"lot={lot.lot_id}; task={quest_id}")
                self.player.add_item(reward)
        self._add_spirit_stones(stones)
        return True, message

    def refine_player_cultivation_method(self) -> tuple[bool, str]:
        method = self.player.cultivation_method if self.player else None
        if not method:
            return False, "No primary cultivation method is known."
        if not method.refine(self.player.inventory):
            return False, f"Requires {method.resource_per_refinement} × {method.resource_name}."
        self.add_event("method_refinement", f"☯ {self.player.name} refined {method.name}: node {method.refinements}/{method.max_refinements} opened.", {"method": method.to_dict()})
        return True, f"Refinement succeeded. Cultivation multiplier is now ×{method.cultivation_multiplier:.3f}."

    # ------------------------------------------------------------------
    # M3 cultivation sessions, nodes and prepared breakthroughs
    # ------------------------------------------------------------------
    def _cultivation_context(self) -> dict:
        _qi, context = self._get_player_region_context()
        method = self.player.cultivation_method if self.player else None
        if method and self.player:
            item = self.player.inventory.get_item(method.resource_name)
            context["method_resource_owned"] = item.quantity if item else 0
        return context

    def preview_cultivation_session(self, plan: dict) -> dict:
        if not self.player or not self.player.cultivation_method:
            return {"eligible": False, "reasons": ["No living cultivator with a primary method."]}
        return self.cultivation_system.preview_session(
            self.player, self.player.cultivation_method, dict(plan or {}), self._cultivation_context(),
        )

    def get_pending_cultivation_session(self) -> dict:
        pending = self._pending_cultivation_session
        if not pending:
            return {}
        return {
            **dict(pending["preview"]),
            "status": "warning",
            "responses": [
                {"id": "continue", "label": "Continue", "description": "Accept the displayed load and full outcome range."},
                {"id": "reduce", "label": "Reduce load", "description": "Use about half the hours, gain and risk."},
                {"id": "stop", "label": "Stop safely", "description": "End before state or time changes."},
            ],
        }

    def get_cultivation_session_history(self, limit: int = 30) -> list[dict]:
        return list(self._cultivation_session_history[-max(1, int(limit)):])

    def start_cultivation_session(self, plan: dict) -> tuple[bool, str, dict]:
        if not self.player or not self.player.is_alive or not self.player.cultivation_method:
            return False, "No living cultivator can begin a session.", {}
        if self._pending_combat or self._pending_cultivation_session or self._rebirth_pending:
            return False, "Resolve the current important decision first.", {}
        if self._player_travel:
            return False, "A cultivation session cannot begin during travel.", {}
        preview = self.preview_cultivation_session(plan)
        if not preview.get("eligible"):
            return False, "; ".join(preview.get("reasons", [])), preview
        pending = {
            "preview": preview,
            "pauseToken": f"cultivation:{preview['planId']}",
            "previousSpeed": self.time_system.speed.value,
        }
        self._pending_cultivation_session = pending
        if preview.get("warningRequired"):
            self._acquire_pause_token(pending["pauseToken"], pending["previousSpeed"])
            return True, f"{preview['riskTier'].title()} risk warning: choose whether to continue, reduce load or stop.", self.get_pending_cultivation_session()
        result = self._finish_cultivation_session("continue")
        return bool(result.get("success")), result.get("summary", "Session resolved."), result

    def respond_to_cultivation_warning(self, response: str) -> tuple[bool, str, dict]:
        if not self._pending_cultivation_session:
            return False, "No cultivation warning awaits a response.", {}
        if response not in {"continue", "reduce", "stop"}:
            return False, "Unknown cultivation warning response.", self.get_pending_cultivation_session()
        result = self._finish_cultivation_session(response)
        return bool(result.get("success")), result.get("summary", "Session resolved."), result

    def _finish_cultivation_session(self, response: str) -> dict:
        pending = self._pending_cultivation_session
        if not pending or not self.player or not self.player.cultivation_method:
            return {"success": False, "status": "rejected", "summary": "No pending cultivation session."}
        preview = pending["preview"]
        method = self.player.cultivation_method
        if preview.get("actionId") == "infuse" and response != "stop":
            if not self.player.inventory.remove_item(method.resource_name, method.resource_per_refinement):
                self._pending_cultivation_session = None
                if pending["pauseToken"] in self._pause_tokens:
                    self._release_pause_token(pending["pauseToken"])
                return {"success": False, "status": "rejected", "summary": f"Requires {method.resource_name} for infusion."}
        with self.domain_scope("command.cultivation_session"):
            result = self.cultivation_system.resolve_session(
                self.player, method, preview,
                self.rng_streams.stream(f"cultivation.session.{preview['planId']}"),
                response=response,
            )
        if result.get("status") not in {"stopped", "rejected"}:
            hours = max(0, round(float(result.get("record", {}).get("hours", 0))))
            self._session_time_skip = True
            try:
                for _ in range(hours):
                    self.time_system.advance_tick()
            finally:
                self._session_time_skip = False
            record = dict(result.get("record", {}))
            record["completedTick"] = self.current_tick
            self._cultivation_session_history.append(record)
            self._cultivation_session_history = self._cultivation_session_history[-40:]
            self._unlock_feature("cultivation_anatomy", "your first deliberate session made the vessel and meridians legible")
            self.add_event(
                "cultivation_session",
                "☯ " + result.get("summary", "Cultivation session completed."),
                {"session": record, "method": method.definition_id},
            )
        self._pending_cultivation_session = None
        if pending["pauseToken"] in self._pause_tokens:
            self._release_pause_token(pending["pauseToken"])
        return result

    def choose_cultivation_method_node(self, node_id: str, option_id: str) -> tuple[bool, str]:
        method = self.player.cultivation_method if self.player else None
        if not method:
            return False, "No primary cultivation method is known."
        success, message = method.choose_node(str(node_id), str(option_id))
        if success:
            self._unlock_feature("session_planner", "the first irreversible method choice reveals deliberate cultivation sessions")
            self.add_event(
                "method_node",
                f"◆ {self.player.name} committed to {message}",
                {"method": method.definition_id, "node_id": node_id, "option_id": option_id},
            )
        return success, message

    def preview_player_breakthrough(self, approach: str = "balanced") -> dict:
        if not self.player or not self.player.cultivation_method:
            return {"eligible": False, "requirements": []}
        return self.cultivation_system.preview_breakthrough(
            self.player, self.player.cultivation_method, approach, self._cultivation_context(),
        )

    def prepare_player_breakthrough(self, approach: str = "balanced") -> tuple[bool, str, dict]:
        if not self.player or not self.player.cultivation_method:
            return False, "No primary cultivation method is known.", {}
        success, preview, message = self.cultivation_system.prepare_breakthrough(
            self.player, self.player.cultivation_method, approach, self._cultivation_context(),
        )
        if success:
            self.add_event("breakthrough_plan", f"◇ {message}", {"plan": preview})
        return success, message, preview

    def archive_npc(self, npc_id: int, archived: bool = True) -> bool:
        if not self.player or int(npc_id) not in self._known_npc_ids:
            return False
        if archived:
            self.player.archive_npc(int(npc_id))
        else:
            self.player.unarchive_npc(int(npc_id))
        npc = self.get_npc_by_id(int(npc_id))
        if npc and archived:
            npc.tracked_by_player = False
        return True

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
        self._unlock_feature("breakthrough_dossier", "reaching a genuine bottleneck reveals preparation requirements")
        preview = self.preview_player_breakthrough("balanced")
        chance = (
            (float(preview.get("successMin", 0)) + float(preview.get("successMax", 0))) / 200.0
            if cult.is_major_breakthrough else self.cultivation_system.get_breakthrough_chance(self.player)
        )
        self.add_event(
            "breakthrough_ready",
            f"✨ {self.player.name} reached the {cult.get_next_stage_name()} bottleneck. Inspect the preparation dossier ({chance * 100:.0f}% balanced estimate).",
            {"character_id": self.player.id, "next": cult.get_next_stage_name(), "preview": preview},
        )

    def attempt_player_breakthrough(self, use_item: bool = True) -> tuple[bool, str]:
        if not self.player:
            return False, "Player is not initialized"
        if self.player.cultivation.is_major_breakthrough:
            success, message, outcome = self.cultivation_system.attempt_prepared_breakthrough(
                self.player,
                self.player.cultivation_method,
                self._cultivation_context(),
                self.rng_streams.stream("cultivation.breakthrough"),
            )
            if outcome:
                outcome["tick"] = self.current_tick
                self._breakthrough_history.append(outcome)
                self._breakthrough_history = self._breakthrough_history[-20:]
        else:
            success, message = self.player.attempt_breakthrough(self.cultivation_system, use_items=use_item)
            outcome = {}
        if success:
            self.player.record_life_stat("breakthroughs")
        self._last_breakthrough_ready_state = None
        self.add_event(
            "breakthrough" if success else "breakthrough_fail",
            ("✅ " if success else "❌ ") + message,
            {"character_id": self.player.id, "stage": self.player.cultivation.stage, "sublevel": self.player.cultivation.sublevel, "success": success, "outcome": outcome},
        )
        return success, message

    def is_heavenly_eye_available(self) -> bool:
        return self.gacha_system.is_available(self.current_tick)

    def heavenly_eye_status(self) -> str:
        return "The omen is present. Fate can be observed now." if self.is_heavenly_eye_available() else "The heavens are silent. The next omen cannot be forced."

    def perform_gacha(self, count: int = 1) -> list[Item]:
        if not self.player or not self.gacha_system.is_available(self.current_tick):
            return []
        rolled = self.gacha_system.pull(count=1, luck=self.player.luck, stage=self.player.cultivation.stage)
        self.gacha_system.consume_opportunity(self.current_tick)
        obtained: list[Item] = []
        rejected: list[str] = []
        for item in rolled:
            item.record_history(self.current_tick, "acquired", owner=self.player.name, detail="revealed by the Heavenly Eye")
            if self.player.add_item(item):
                obtained.append(item)
                self._record_world_item_if_needed(item, "Heavenly Eye")
            else:
                rejected.append(item.name)
        names = ", ".join(f"{item.name} [{item.rarity.value}]" for item in obtained) or "nothing tangible"
        message = f"👁 Heavenly Eye revealed: {names}. Heavenly Debt: {self.gacha_system.pity_counter}."
        if rejected:
            message += f" Inventory full: {', '.join(rejected)}."
        self.add_event("gacha", message, {"items": [item.to_dict() for item in obtained], "pity": self.gacha_system.pity_counter})
        return obtained

    def use_player_item(self, item_name: str) -> tuple[bool, str]:
        if not self.player:
            return False, "Player is not initialized."
        before_ids = {technique.technique_id for technique in self.player.techniques}
        used = self.player.use_item(item_name)
        if not used:
            return False, "This item cannot be used right now."
        new_techniques = [technique for technique in self.player.techniques if technique.technique_id not in before_ids]
        if new_techniques:
            technique = new_techniques[0]
            message = f"📖 {self.player.name} studied {technique.name}. Mastery begins at {technique.mastery}/10."
            data = {"item": used.to_dict(), "technique": technique.to_dict()}
            self.add_event("technique_learned", message, data)
            return True, f"Learned {technique.name}."
        self.add_event("item", f"🧪 {self.player.name} used {used.name}. {used.effect_description}", {"item": used.to_dict()})
        return True, f"Used {used.name}."

    def activate_player_technique(self, technique_id: str) -> tuple[bool, str]:
        if not self.player:
            return False, "Player is not initialized."
        success, message = self.player.activate_technique(technique_id)
        if success:
            self._configure_default_stance(self.player)
            self.add_event("technique", f"☯ {self.player.name}: {message}", {"technique_id": technique_id})
        return success, message

    def deactivate_player_technique(self, technique_id: str) -> tuple[bool, str]:
        if not self.player:
            return False, "Player is not initialized."
        success, message = self.player.deactivate_technique(technique_id)
        if success:
            self._configure_default_stance(self.player)
            self.add_event("technique", f"☯ {self.player.name}: {message}", {"technique_id": technique_id})
        return success, message

    def set_player_combat_policy(self, policy: str) -> tuple[bool, str]:
        if not self.player:
            return False, "Player is not initialized."
        if policy not in {"method_flow", "balanced", "guarded", "aggressive"}:
            return False, "Unknown stance policy."
        self.player.combat_policy["policy"] = policy
        if self.player.cultivation_method:
            self.player.cultivation_method.stance_policy = policy
        return True, f"Combat policy changed to {policy.replace('_', ' ').title()}."

    def equip_player_item(self, item_name: str) -> tuple[bool, str]:
        if not self.player:
            return False, "Player is not initialized."
        success, message = self.player.equip_item(item_name)
        if success:
            item = next((row for row in self.player.equipment.values() if row and row.name == item_name), None)
            if item:
                item.record_history(self.current_tick, "equipped", owner=self.player.name, detail="equipped by owner")
            self.add_event("equipment", f"🗡 {self.player.name} {message.lower()}", {"item_name": item_name})
        return success, message

    def unequip_player_item(self, slot: str) -> tuple[bool, str]:
        if not self.player:
            return False, "Player is not initialized."
        success, message = self.player.unequip_item(slot)
        if success:
            self.add_event("equipment", f"🎒 {self.player.name} {message.lower()}", {"slot": slot})
        return success, message

    # ------------------------------------------------------------------
    # Queries / tracking / time
    # ------------------------------------------------------------------
    def get_region_name(self, region_id: int) -> str:
        if self.world:
            for region in self.world.regions:
                if region.id == region_id:
                    return region.name
        return f"Region {region_id}"

    def get_npc_by_id(self, npc_id: int):
        if not self.world:
            return None
        return next((npc for npc in self.world.npcs if npc.id == npc_id), None)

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

    # ------------------------------------------------------------------
    # M7 sect and authored story commands
    # ------------------------------------------------------------------
    def get_sect_state(self, language: str = "ru") -> dict:
        return self.sect_system.projection(self.PLAYER_ID, self.world, language) if self.world else {}

    def petition_verdant_reed(self) -> tuple[bool, str]:
        shen = next((npc for npc in self.world.npcs if npc.authored_core_id == "npc.shen_ru" and npc.is_alive), None)
        success, message = self.sect_system.petition(self.PLAYER_ID, self.current_tick, shen.id if shen else None)
        if success:
            self.add_event("sect_petition", message, {"sectId": self.sect_system.verdant_id, "significance": "turning_point"})
        return success, message

    def evaluate_sect_admission(self) -> tuple[bool, str]:
        success, message = self.sect_system.evaluate_admission(self.PLAYER_ID, self.current_tick)
        if success:
            member = self.sect_system.membership(self.PLAYER_ID)
            self.player.sect_id = self.sect_system.verdant_id if member.rank in {SectRank.OUTER, SectRank.INNER} else None
            self.add_event("sect_admission", message, {"rank": member.rank.value, "significance": "turning_point"})
        return success, message

    def accept_sect_duty(self, duty_id: str) -> tuple[bool, str]:
        success, message = self.sect_system.accept_duty(self.PLAYER_ID, duty_id, self.current_tick)
        if success:
            self.player.activity = "rest"
            self.player.auto_cultivate = False
            self.add_event("sect_duty", message, {"dutyId": duty_id, "status": "accepted"})
        return success, message

    def complete_sect_duty(self) -> tuple[bool, str]:
        success, message = self.sect_system.complete_duty(self.PLAYER_ID, self.current_tick)
        if success:
            self.add_event("sect_duty", message, {"status": "completed", "significance": "state_change"})
        return success, message

    def get_sect_mentors(self, language: str = "ru") -> list[dict]:
        if not self.world:
            return []
        allowed = {"npc.shen_ru", "npc.wei_nuo", "npc.mei_an", "npc.luo_sen", "npc.lin_shuo"}
        rows = []
        for npc in self.world.npcs:
            if npc.authored_core_id not in allowed:
                continue
            relation = self.relationship_manager.get_relationship(self.PLAYER_ID, npc.id)
            rows.append({
                "id": npc.id, "name": npc.name, "alive": npc.is_alive,
                "role": npc.narrative_role_ru if language == "ru" else npc.narrative_role,
                "trust": (relation.axes.get("trust", 0) if relation else 0),
                "respect": (relation.axes.get("respect", 0) if relation else 0),
                "scripture": npc.primary_scripture.get("nameRu" if language == "ru" else "name", ""),
            })
        return rows

    def choose_sect_mentor(self, npc_id: int) -> tuple[bool, str]:
        success, message = self.sect_system.choose_mentor(
            self.PLAYER_ID, self.get_npc_by_id(npc_id), self.relationship_manager, self.current_tick,
        )
        if success:
            self.add_event("relationship_turn", message, {"mentorId": npc_id, "significance": "turning_point"})
        return success, message

    def get_scripture_hall(self) -> list[dict]:
        return self.sect_system.scripture_projection(self.PLAYER_ID, self) if self.player else []

    def study_sect_scripture(self, scripture_id: str) -> tuple[bool, str]:
        success, message = self.sect_system.study_scripture(self.PLAYER_ID, scripture_id, self, self.current_tick)
        if success:
            self.add_event("scripture", message, {"scriptureId": scripture_id, "significance": "turning_point"})
        return success, message

    def leave_verdant_reed(self) -> tuple[bool, str]:
        success, message = self.sect_system.leave(self.PLAYER_ID, self.current_tick)
        if success:
            self.player.sect_id = None
            self.add_event("sect_departure", message, {"significance": "turning_point"})
        return success, message

    def get_pending_story(self, language: str = "ru") -> dict:
        return self.story_system.pending_projection(language)

    def get_pending_prologue(self, language: str = "ru") -> dict:
        return self.reedfall_campaign.pending_projection(language)

    def respond_to_prologue(self, choice_id: str) -> tuple[bool, str]:
        return self.reedfall_campaign.resolve_prologue(choice_id, self)

    def skip_prologue(self, fact_id: str) -> tuple[bool, str]:
        return self.reedfall_campaign.skip_prologue(fact_id, self)

    def get_regional_climax(self, language: str = "ru") -> dict:
        return self.reedfall_campaign.climax_projection(language)

    def resolve_regional_climax(self, solution_id: str, method_action: str) -> tuple[bool, str]:
        return self.reedfall_campaign.resolve_climax(solution_id, method_action, self)

    def acknowledge_second_life_report(self) -> None:
        self.reedfall_campaign.acknowledge_second_life_report()

    def respond_to_story(self, decision_id: str, choice_id: str) -> tuple[bool, str]:
        success, message, _events = self.story_system.resolve(decision_id, choice_id, self)
        return success, message

    def start(self, speed: TimeSpeed = TimeSpeed.X1) -> None:
        if not self._is_initialized:
            logger.error("Engine not initialized")
            return
        if self._pause_tokens:
            self.time_system.set_speed(TimeSpeed.PAUSED)
        else:
            self.time_system.resume(speed)
        if self.player:
            self.player.set_time_speed(speed.value)

    def pause(self) -> None:
        self.set_speed(TimeSpeed.PAUSED)

    def set_speed(self, speed: TimeSpeed) -> bool:
        if self._pause_tokens and speed != TimeSpeed.PAUSED:
            return False
        self.time_system.set_speed(speed)
        if self.player:
            self.player.set_time_speed(speed.value)
        return True

    # ------------------------------------------------------------------
    # Developer simulation controls
    # ------------------------------------------------------------------
    def get_debug_state(self) -> dict:
        return {
            "cultivationX10": self.debug_cultivation_x10,
            "immortal": self.debug_immortal,
            "autoBreakthrough": self.debug_auto_breakthrough,
        }

    def toggle_debug_cultivation(self) -> bool:
        self.debug_cultivation_x10 = not self.debug_cultivation_x10
        return self.debug_cultivation_x10

    def toggle_debug_immortality(self) -> bool:
        self.debug_immortal = not self.debug_immortal
        if self.player:
            self.player.debug_immortal = self.debug_immortal
        return self.debug_immortal

    def toggle_debug_auto_breakthrough(self) -> bool:
        self.debug_auto_breakthrough = not self.debug_auto_breakthrough
        return self.debug_auto_breakthrough

    def debug_kill_player(self) -> tuple[bool, str]:
        if not self.player:
            return False, "Player is not initialized."
        if self.debug_immortal:
            return False, "Death was blocked: debug immortality is enabled."
        if self._rebirth_pending is not None:
            return False, "This incarnation has already ended."
        died = self._handle_player_death("debug command", killer=None)
        return (True, "Debug death triggered.") if died else (False, "Death could not be triggered.")

    def debug_force_combat_incident(self) -> tuple[bool, str]:
        if not self.player or not self.current_place:
            return False, "Player has no current place."
        if self._pending_combat:
            return False, "A combat incident is already pending."
        _, context = self._get_player_region_context()
        if not validate_beast_incident_context(context).allowed:
            return False, "No valid hostile ecology exists here. Travel to a danger place first."
        context = dict(context)
        context["nearby_npcs"] = []
        with self.domain_scope("debug.force_combat"):
            event = self.random_events._build_event(
                EventType.COMBAT,
                self.player.name,
                self.player.cultivation.stage,
                self.player.talent / 100.0,
                self.player.luck / 100.0,
                self.current_tick,
                context,
            )
            if not event:
                return False, "Could not build a valid combat incident from this place."
            event.data["debug_forced"] = True
            accepted = self._publish_procedural_event(event, allow_chain_start=False)
        return (
            (True, f"Pending combat created: {event.data.get('target_name', 'unknown threat')}.")
            if accepted else (False, "The Situation Director rejected the forced candidate.")
        )

    def update(self) -> int:
        if not self._is_initialized:
            return 0
        ticks_to_process = self.time_system.update() or 0
        for _ in range(ticks_to_process):
            self.time_system.advance_tick()
        return ticks_to_process

    # ------------------------------------------------------------------
    # Chronicle storage
    # ------------------------------------------------------------------
    def _build_event(self, event_type: str, message: str, data: Optional[dict] = None) -> dict:
        self._event_sequence += 1
        return {
            "id": self._event_sequence,
            "stable_id": new_instance_id("event"),
            "tick": self.time_system.current_tick,
            "game_hours": self.time_system.game_hours,
            "type": event_type,
            "message": message,
            "data": data or {},
        }

    def add_event(self, event_type: str, message: str, data: Optional[dict] = None) -> None:
        self._event_log.append(self._build_event(event_type, message, data))
        if len(self._event_log) > LOG_MAX_ENTRIES:
            self._event_log = self._event_log[-LOG_MAX_ENTRIES:]

    def add_npc_event(self, npc_id: int, event_type: str, message: str, data: Optional[dict] = None) -> None:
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
            ok, message = self.save_game("autosave")
            if not ok:
                logger.warning("Autosave checkpoint failed: %s", message)

    def shutdown(self, save_on_exit: bool = False) -> None:
        if save_on_exit and self._is_initialized:
            self.save_game("autosave", locale=self.saved_locale)
        self.pause()
        if self.database:
            self.database.close()
        self.save_repository = None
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
