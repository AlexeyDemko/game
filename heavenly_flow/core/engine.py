"""Main simulation engine for Heavenly Flow.

The engine is the gameplay boundary used by QML. Iteration 2 integrates typed
techniques, relationships, real combat resolution, causal events and item history.
"""

from __future__ import annotations

import logging
import random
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
)
from core.time_system import TimeSpeed, TimeSystem
from systems.combat import CombatSkill, CombatSystem
from systems.cultivation import CultivationSystem
from systems.event_chains import EventChainSystem
from systems.items import (
    GachaSystem,
    Item,
    ItemRarity,
    ItemType,
    ProceduralItemFactory,
    get_item_by_name,
)
from systems.random_events import EventType, GameEvent, generate_random_event
from systems.relationships import RelationshipManager
from systems.techniques import ProceduralTechniqueFactory, Technique
from utils.random_gen import RandomGen

logger = logging.getLogger(__name__)


class GameEngine:
    """Central coordinator and the only gameplay API used by presentation code."""

    PLAYER_ID = 0

    def __init__(self):
        self.time_system = TimeSystem()
        self.cultivation_system = CultivationSystem()
        self.gacha_system = GachaSystem()
        self.event_chain_system = EventChainSystem()
        self.relationship_manager = RelationshipManager()
        self.combat_system = CombatSystem(RandomGen())

        self.database = None
        self.world = None
        self.player = None

        self._event_log: list[dict] = []
        self._npc_event_logs: dict[int, list[dict]] = {}
        self._known_npc_ids: set[int] = set()
        self._event_sequence = 0
        self._npc_combat_cooldowns: dict[int, int] = {}

        self._is_initialized = False
        self._last_save_tick = 0
        self._last_breakthrough_ready_state: Optional[tuple[int, int]] = None
        self._last_npc_encounter_tick = -10_000

        self.time_system.register_tick_callback(self._on_tick)

    # ------------------------------------------------------------------
    # Initialization
    # ------------------------------------------------------------------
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
            self.combat_system = CombatSystem(RandomGen(f"{self.world.seed}:combat"))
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
            id=self.PLAYER_ID,
            name=random.choice(player_names),
            region_id=starting_region_id,
            talent=50,
            luck=50,
        )
        self._apply_player_bonuses(player, selected_bonuses)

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
    def _on_tick(self, tick: int) -> None:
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
        context = {
            "actor_id": self.PLAYER_ID,
            "path": getattr(getattr(self.player, "cultivation", None), "path", "Sword"),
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

            nearby = []
            for npc in self.world.npcs:
                if not npc.is_alive or npc.region_id != self.player.region_id:
                    continue
                value, rel_type = self._relationship_snapshot(self.PLAYER_ID, npc.id)
                nearby.append({
                    "id": npc.id,
                    "name": npc.name,
                    "stage": npc.cultivation.stage,
                    "sublevel": npc.cultivation.sublevel,
                    "path": npc.cultivation.path,
                    "sect_id": npc.sect_id,
                    "relationship": rel_type,
                    "relationship_value": value,
                    "traits": [trait.value for trait in npc.personality_traits],
                })
            context["nearby_npcs"] = nearby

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
            self.player.cultivate_tick(qi_density=qi_density, current_tick=tick)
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

            event = generate_random_event(
                character_name=self.player.name,
                character_stage=self.player.cultivation.stage,
                character_talent=self.player.talent / 100.0,
                character_luck=self.player.luck / 100.0,
                current_tick=tick,
                context=event_context,
                frequency_multiplier=PLAYER_EVENT_FREQUENCY_MULTIPLIER,
                cooldown_multiplier=PLAYER_EVENT_COOLDOWN_MULTIPLIER,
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
            for event_data in self.world.simulate_cosmological_layer().get("events", []):
                self.add_event(**event_data)

    def _maybe_player_npc_encounter(self, tick: int) -> None:
        if not self.player or not self.world:
            return
        if tick - self._last_npc_encounter_tick < PLAYER_NPC_ENCOUNTER_COOLDOWN_TICKS:
            return
        nearby = [npc for npc in self.world.npcs if npc.is_alive and npc.region_id == self.player.region_id]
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
    def _publish_procedural_event(self, event: GameEvent, allow_chain_start: bool) -> None:
        self._apply_procedural_event_effects(event)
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

        prefix = event.to_log_string().replace(f"[Tick {event.timestamp}] ", "")
        self.add_event(event.event_type.value, prefix, event.to_dict())

    def _apply_procedural_event_effects(self, event: GameEvent) -> None:
        if not self.player:
            return
        data = event.data

        if data.get("resolution_system") == "combat":
            self._resolve_player_combat_event(event)
            return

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
            try:
                skill_id = int(technique.technique_id[:7], 16)
            except ValueError:
                skill_id = abs(hash(technique.technique_id)) % 1_000_000
            skills.append(CombatSkill(
                id=skill_id,
                name=move.name,
                description=move.description,
                base_power=move.base_power,
                qi_cost=max(1, round(move.qi_cost * (1.0 - min(0.55, qi_efficiency)))),
                cooldown=2,
                mastery=technique.mastery * 10,
            ))
        return skills

    def _combatant_for_character(self, character):
        combatant = self.combat_system.create_combatant(
            character_id=int(character.id),
            name=character.name,
            cultivation_stage=character.cultivation.stage,
            cultivation_path=character.cultivation.path,
            base_stats=character.get_base_combat_stats(),
            skills=self._skills_for_character(character),
        )
        combatant.max_hp = max(1, int(round(character.max_hp)))
        combatant.current_hp = max(1, int(round(character.hp))) if character.is_alive else 0
        combatant.max_qi = max(1, int(round(character.max_qi)))
        combatant.current_qi = max(0, int(round(character.qi)))
        return combatant

    def _beast_combatant(self, stage: int, danger: int, name: str):
        stage = max(1, stage + random.choice([-1, 0, 0, 0, 1]))
        danger = max(1, int(danger))
        scale = 0.78 + danger * 0.055
        beast_id = -(100_000 + self.current_tick + random.randint(1, 999))
        skill = CombatSkill(
            id=abs(beast_id),
            name=random.choice(["Savage Pounce", "Venom Breath", "Spirit Rend", "Bone-Crushing Charge"]),
            description="An instinctive spirit-beast attack.",
            base_power=int((13 + stage * 5 + danger) * scale),
            qi_cost=7,
            cooldown=3,
            mastery=min(80, 25 + danger * 4),
        )
        return self.combat_system.create_combatant(
            character_id=beast_id,
            name=name.title(),
            cultivation_stage=stage,
            cultivation_path="Body",
            base_stats={
                "hp": (70 + stage * 18 + danger * 5) * scale,
                "qi": 45 + stage * 10,
                "attack": (12 + stage * 6 + danger * 1.2) * scale,
                "defense": (8 + stage * 5 + danger) * scale,
                "speed": 10 + stage * 2 + danger * 0.6,
                "crit_chance": 0.06 + danger * 0.007,
                "crit_damage": 1.65,
            },
            skills=[skill],
        )

    def _sync_character_from_combat(self, character, combatant, defeated_nonlethal: bool = False) -> None:
        if not character.is_alive:
            return
        if combatant.current_hp <= 0:
            character.hp = max(1.0, character.max_hp * (0.10 if defeated_nonlethal else 0.04))
        else:
            character.hp = min(character.max_hp, float(combatant.current_hp))
        character.qi = max(0.0, min(character.max_qi, float(combatant.current_qi)))

    def _practice_combat_techniques(self, character, turns: int) -> list[str]:
        leveled = character.practice_active_techniques(
            3.5 + turns * 0.55,
            tick=self.current_tick,
            reason="combat",
        )
        return [technique.name for technique in leveled]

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

    def _resolve_player_combat_event(self, event: GameEvent) -> None:
        data = event.data
        player_combatant = self._combatant_for_character(self.player)
        target_npc = None

        if data.get("opponent_kind") == "cultivator" and data.get("target_id") is not None:
            target_npc = self.get_npc_by_id(int(data["target_id"]))
        if target_npc and target_npc.is_alive and target_npc.region_id == self.player.region_id:
            opponent = self._combatant_for_character(target_npc)
            opponent_name = target_npc.name
        else:
            target_npc = None
            opponent_name = data.get("enemy_name") or data.get("target_name") or "spirit beast"
            opponent = self._beast_combatant(
                self.player.cultivation.stage,
                int(data.get("danger", 5) or 5),
                opponent_name,
            )
            data["opponent_kind"] = "beast"

        outcome = self.combat_system.resolve_duel(player_combatant, opponent)
        player_won = outcome.winner == self.PLAYER_ID
        data["combat"] = outcome.to_dict()
        data["victory"] = player_won
        data["target_name"] = opponent_name
        consequences = list(data.get("consequences") or [])
        consequences.append("victory" if player_won else "defeat")
        data["consequences"] = consequences
        mastery_gains = self._practice_combat_techniques(self.player, outcome.turns)
        if mastery_gains:
            data["technique_mastery_up"] = mastery_gains

        if target_npc:
            self._known_npc_ids.add(target_npc.id)
            rel = self.relationship_manager.modify_relationship(
                self.PLAYER_ID, target_npc.id, "violent_conflict", -18
            )
            data["relationship_after"] = rel.value

            target_defeated = target_npc.id in outcome.casualties
            player_defeated = self.PLAYER_ID in outcome.casualties
            if player_won:
                self._sync_character_from_combat(self.player, player_combatant)
                if target_defeated and random.random() < CULTIVATOR_LETHALITY_CHANCE:
                    target_npc.die()
                    data["target_died"] = True
                    data["consequences"].append("cultivator_death")
                    transferred = self._transfer_one_item(target_npc, self.player, f"claimed after defeating {target_npc.name}")
                    if transferred:
                        data["transferred_item"] = transferred.to_dict()
                        data["consequences"].append("item_transfer")
                    event.description = f"The clash with {target_npc.name} ended decisively. {target_npc.name} died from the wounds."
                    self.add_npc_event(target_npc.id, "death", f"{target_npc.name} was killed by {self.player.name} in combat.", {"killer_id": self.PLAYER_ID})
                    self._seed_revenge(target_npc, self.player)
                else:
                    self._sync_character_from_combat(target_npc, opponent, defeated_nonlethal=target_defeated)
                    event.description = f"After {outcome.turns} exchanges, {target_npc.name} yielded and survived the defeat."
                    self.add_npc_event(target_npc.id, "combat_loss", f"{target_npc.name} was defeated by {self.player.name} but survived.", {})
            else:
                # Player death/rebirth is Iteration 3. For now combat can bring the
                # incarnation to the edge of death and impose a real setback.
                self._sync_character_from_combat(target_npc, opponent)
                self._sync_character_from_combat(self.player, player_combatant, defeated_nonlethal=True)
                setback = round(random.uniform(2.0, 6.0), 1)
                self.player.cultivation.add_progress(-setback)
                data["near_death"] = True
                data["progress_setback"] = setback
                data["consequences"].extend(["near_death", "cultivation_setback"])
                stolen = None
                if random.random() < 0.32:
                    stolen = self._transfer_one_item(self.player, target_npc, f"taken after defeating {self.player.name}")
                if stolen:
                    data["transferred_item"] = stolen.to_dict()
                    data["consequences"].append("item_stolen")
                event.description = f"{target_npc.name} won the fight. You survived near death and lost {setback}% cultivation progress."
                self.add_npc_event(target_npc.id, "combat_win", f"{target_npc.name} defeated {self.player.name} in {self.get_region_name(target_npc.region_id)}.", {})
        else:
            player_defeated = self.PLAYER_ID in outcome.casualties
            if player_won:
                self._sync_character_from_combat(self.player, player_combatant)
                reward = None
                if random.random() < BEAST_LOOT_CHANCE:
                    reward = ProceduralItemFactory.create_random_item(
                        stage=self.player.cultivation.stage,
                        luck=self.player.luck,
                        item_type=ItemType.MATERIAL if random.random() < 0.78 else None,
                        source="beast_combat",
                        preferred_path=self.player.cultivation.path,
                    )
                    reward.record_history(self.current_tick, "acquired", owner=self.player.name, detail=f"spoils from {opponent_name}")
                    if self.player.add_item(reward):
                        data["reward_item"] = reward.to_dict()
                        data["consequences"].append("loot_acquired")
                    else:
                        reward = None
                event.description = f"You defeated the {opponent_name} after {outcome.turns} exchanges."
                if reward:
                    event.description += f" The remains yielded {reward.name}."
            else:
                self._sync_character_from_combat(self.player, player_combatant, defeated_nonlethal=True)
                setback = round(random.uniform(1.0, 4.0), 1)
                self.player.cultivation.add_progress(-setback)
                data["near_death"] = bool(player_defeated)
                data["progress_setback"] = setback
                data["consequences"].extend(["forced_retreat", "cultivation_setback"])
                event.description = f"The {opponent_name} forced you to retreat badly wounded; cultivation slipped by {setback}%."

    def _seed_revenge(self, dead_character, killer) -> None:
        if not self.world:
            return
        for npc in self.world.npcs:
            if not npc.is_alive or npc.id in {dead_character.id, getattr(killer, "id", None)}:
                continue
            if dead_character.id in getattr(npc, "known_allies", []):
                npc.add_threat(int(killer.id))
                self.add_npc_event(
                    npc.id,
                    "revenge_seed",
                    f"{npc.name} learned that {killer.name} killed {dead_character.name} and swore to remember it.",
                    {"victim_id": dead_character.id, "killer_id": killer.id},
                )

    def resolve_npc_combat(self, attacker) -> list[dict]:
        """Resolve one NPC's chosen fight action and return its private-log event."""
        if not self.world or not attacker.is_alive:
            return []
        last = self._npc_combat_cooldowns.get(attacker.id, -10_000)
        if self.current_tick - last < 30:
            return []

        nearby = [
            npc for npc in self.world.npcs
            if npc.is_alive and npc.id != attacker.id and npc.region_id == attacker.region_id
        ]
        hostile = []
        for npc in nearby:
            rel = self.relationship_manager.get_relationship(attacker.id, npc.id)
            if npc.id in attacker.known_threats or (rel and rel.value <= -20):
                hostile.append(npc)

        wants_cultivator = bool(hostile) or (
            nearby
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
            attacker_won = outcome.winner == attacker.id
            attacker_down = attacker.id in outcome.casualties
            target_down = target.id in outcome.casualties
            self.relationship_manager.modify_relationship(attacker.id, target.id, "violent_conflict", -15)
            self._practice_combat_techniques(attacker, outcome.turns)
            self._practice_combat_techniques(target, outcome.turns)

            if attacker_won:
                self._sync_character_from_combat(attacker, attacker_c)
                if target_down and random.random() < CULTIVATOR_LETHALITY_CHANCE:
                    target.die()
                    transferred = self._transfer_one_item(target, attacker, f"taken after killing {target.name}")
                    message = f"{attacker.name} killed {target.name} after a {outcome.turns}-exchange duel."
                    if transferred:
                        message += f" {attacker.name} took {transferred.name}."
                    self.add_npc_event(target.id, "death", f"{target.name} was killed by {attacker.name}.", {"killer_id": attacker.id})
                    self._seed_revenge(target, attacker)
                    self._announce_npc_death_if_relevant(target, attacker, message)
                else:
                    self._sync_character_from_combat(target, target_c, defeated_nonlethal=target_down)
                    message = f"{attacker.name} defeated {target.name}; both survived the clash."
                    self.add_npc_event(target.id, "combat_loss", f"{target.name} lost a duel to {attacker.name}.", {})
            else:
                self._sync_character_from_combat(target, target_c)
                if attacker_down and random.random() < CULTIVATOR_LETHALITY_CHANCE:
                    attacker.die()
                    transferred = self._transfer_one_item(attacker, target, f"taken after killing {attacker.name}")
                    message = f"{target.name} killed {attacker.name} after a {outcome.turns}-exchange duel."
                    if transferred:
                        message += f" {target.name} claimed {transferred.name}."
                    self._seed_revenge(attacker, target)
                    self._announce_npc_death_if_relevant(attacker, target, message)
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
                },
            }]

        region = next((region for region in self.world.regions if region.id == attacker.region_id), None)
        danger = region.danger_level if region else 5
        beast_name = random.choice(["ironhide boar", "moonfang wolf", "ashen serpent", "jade mantis", "mist fox"])
        beast = self._beast_combatant(attacker.cultivation.stage, danger, beast_name)
        outcome = self.combat_system.resolve_duel(attacker_c, beast)
        won = outcome.winner == attacker.id
        attacker_down = attacker.id in outcome.casualties
        self._practice_combat_techniques(attacker, outcome.turns)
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
                attacker.die()
                message = f"{attacker.name} was killed by a {beast_name} in {self.get_region_name(attacker.region_id)}."
                self._announce_npc_death_if_relevant(attacker, None, message)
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
    # Player actions
    # ------------------------------------------------------------------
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
            "breakthrough_ready",
            f"✨ {self.player.name} is ready to break through to {cult.get_next_stage_name()} (prepared chance {chance * 100:.0f}%).",
            {"character_id": self.player.id, "next": cult.get_next_stage_name()},
        )

    def attempt_player_breakthrough(self, use_item: bool = True) -> tuple[bool, str]:
        if not self.player:
            return False, "Player is not initialized"
        success, message = self.player.attempt_breakthrough(self.cultivation_system, use_items=use_item)
        self._last_breakthrough_ready_state = None
        self.add_event(
            "breakthrough" if success else "breakthrough_fail",
            ("✅ " if success else "❌ ") + message,
            {"character_id": self.player.id, "stage": self.player.cultivation.stage, "sublevel": self.player.cultivation.sublevel, "success": success},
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
            self.add_event("technique", f"☯ {self.player.name}: {message}", {"technique_id": technique_id})
        return success, message

    def deactivate_player_technique(self, technique_id: str) -> tuple[bool, str]:
        if not self.player:
            return False, "Player is not initialized."
        success, message = self.player.deactivate_technique(technique_id)
        if success:
            self.add_event("technique", f"☯ {self.player.name}: {message}", {"technique_id": technique_id})
        return success, message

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

    # ------------------------------------------------------------------
    # Chronicle storage
    # ------------------------------------------------------------------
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
