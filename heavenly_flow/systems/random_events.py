"""Systemic procedural event generation for Heavenly Flow.

Iteration 2 creates a *situation* first and prose second. Combat is not resolved in
this module: events reference real actors/targets and ask GameEngine/CombatSystem
to resolve the situation. The same context is carried into causal follow-ups.
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, Optional

from core.ids import new_instance_id
from core.situations import validate_beast_incident_context
from systems.enemies import get_enemy_archetype
from systems.items import ItemRarity, ItemType, ProceduralItemFactory


class EventType(Enum):
    DISCOVERY = "discovery"
    COMBAT = "combat"
    SOCIAL = "social"
    SECT = "sect"
    LEGACY = "legacy"
    BREAKTHROUGH = "breakthrough"
    CULTIVATION = "cultivation"
    MISFORTUNE = "misfortune"
    OPPORTUNITY = "opportunity"


class EventImportance(Enum):
    TRIVIAL = 1
    MINOR = 2
    NORMAL = 3
    IMPORTANT = 4
    CRITICAL = 5


@dataclass
class GameEvent:
    event_type: EventType
    title: str
    description: str
    source: str
    importance: EventImportance = EventImportance.NORMAL
    timestamp: int = 0
    data: Dict = field(default_factory=dict)
    situation_id: str = field(default_factory=lambda: new_instance_id("situation"))

    def to_log_string(self) -> str:
        icon = {
            EventType.DISCOVERY: "🔍",
            EventType.COMBAT: "⚔️",
            EventType.SOCIAL: "💬",
            EventType.SECT: "🏯",
            EventType.LEGACY: "📜",
            EventType.BREAKTHROUGH: "✨",
            EventType.CULTIVATION: "🧘",
            EventType.MISFORTUNE: "⚠️",
            EventType.OPPORTUNITY: "🌟",
        }.get(self.event_type, "📝")
        return f"[Tick {self.timestamp}] {icon} {self.source}: {self.title} - {self.description}"

    def to_dict(self) -> Dict:
        return {
            "situation_id": self.situation_id,
            "type": self.event_type.value,
            "title": self.title,
            "description": self.description,
            "source": self.source,
            "importance": self.importance.value,
            "timestamp": self.timestamp,
            "data": dict(self.data),
        }


class RandomEventsGenerator:
    """Condition-aware root/follow-up event generator."""

    BASE_EVENT_CHANCE = 0.07
    EVENT_COOLDOWN_TICKS = 10

    NAMES = [
        "Li Wei", "Zhang San", "Wu Feng", "Chen Yu", "Liu Xiang",
        "Zhao Min", "Sun Mei", "Zhou Lan", "Huang Long", "Xu Jing",
    ]
    BEASTS = [
        "ironhide boar", "moonfang wolf", "storm crane", "ashen serpent",
        "jade mantis", "blood-eyed ape", "mist fox",
    ]
    ANOMALIES = [
        "a spiral of reversed Qi", "a rain of pale spirit sparks",
        "a crack in the local ley line", "a field where sound disappears",
        "a sudden tide of ancient sword intent",
    ]
    INSIGHTS = [
        "the rhythm between breath and meridian", "a flaw in your circulation cycle",
        "the balance between intent and restraint", "the hidden cadence of the local Qi",
        "a fragment of meaning within your cultivation path",
    ]

    def __init__(self):
        self._last_event_tick: Dict[str, int] = {}

    def generate_event(
        self,
        character_name: str,
        character_stage: int,
        character_talent: float,
        character_luck: float,
        current_tick: int,
        context: Optional[Dict] = None,
        force: bool = False,
        frequency_multiplier: float = 1.0,
        cooldown_multiplier: float = 1.0,
    ) -> Optional[GameEvent]:
        context = dict(context or {})
        last_tick = self._last_event_tick.get(character_name, -10_000)
        cooldown = max(1, round(self.EVENT_COOLDOWN_TICKS * max(0.2, cooldown_multiplier)))
        if not force and current_tick - last_tick < cooldown:
            return None

        luck = max(0.0, min(1.0, character_luck))
        danger = max(1, int(context.get("danger", 5)))
        raw_chance = self.BASE_EVENT_CHANCE + luck * 0.035 + max(0, danger - 5) * 0.004
        chance = min(0.18, raw_chance * max(0.0, frequency_multiplier))
        if not force and random.random() > chance:
            return None

        event_type = self._select_event_type(character_stage, luck, context)
        event = self._build_event(
            event_type=event_type,
            character_name=character_name,
            stage=character_stage,
            talent=character_talent,
            luck=luck,
            current_tick=current_tick,
            context=context,
        )
        if event:
            self._last_event_tick[character_name] = current_tick
        return event

    def generate_followup(
        self,
        previous_event: GameEvent,
        character_name: str,
        character_stage: int,
        character_talent: float,
        character_luck: float,
        current_tick: int,
        context: Optional[Dict] = None,
    ) -> Optional[GameEvent]:
        """Generate a consequence that keeps concrete references from its cause."""
        context = dict(context or {})
        followup_map = {
            EventType.DISCOVERY: [EventType.COMBAT, EventType.LEGACY, EventType.OPPORTUNITY],
            EventType.COMBAT: [EventType.SOCIAL, EventType.MISFORTUNE, EventType.DISCOVERY],
            EventType.SOCIAL: [EventType.OPPORTUNITY, EventType.COMBAT, EventType.SECT],
            EventType.OPPORTUNITY: [EventType.LEGACY, EventType.CULTIVATION, EventType.DISCOVERY],
            EventType.LEGACY: [EventType.COMBAT, EventType.CULTIVATION, EventType.OPPORTUNITY],
            EventType.MISFORTUNE: [EventType.CULTIVATION, EventType.SOCIAL, EventType.OPPORTUNITY],
            EventType.CULTIVATION: [EventType.OPPORTUNITY, EventType.DISCOVERY, EventType.MISFORTUNE],
            EventType.SECT: [EventType.SOCIAL, EventType.COMBAT, EventType.OPPORTUNITY],
        }
        candidates = followup_map.get(previous_event.event_type)
        if not candidates:
            return None

        previous = previous_event.data
        context.update({
            "cause": f"consequences of {previous_event.title}",
            "previous_title": previous_event.title,
            "chain_object": previous.get("object") or previous.get("reward_item", {}).get("name"),
            "preferred_target_id": previous.get("target_id") or previous.get("other_character_id"),
            "preferred_target_name": previous.get("target_name") or previous.get("other_name"),
            "stakes": previous.get("stakes"),
        })
        event_type = random.choice(candidates)
        return self._build_event(
            event_type=event_type,
            character_name=character_name,
            stage=character_stage,
            talent=character_talent,
            luck=max(0.0, min(1.0, character_luck)),
            current_tick=current_tick,
            context=context,
        )

    def _select_event_type(self, stage: int, luck: float, context: Dict) -> EventType:
        danger = max(1, int(context.get("danger", 5)))
        qi_density = max(1, int(context.get("qi_density", 5)))
        has_sect = bool(context.get("sect"))
        nearby = list(context.get("nearby_npcs") or [])
        hostile_memory = any(
            row.get("relationship_value", 0) <= -25
            or row.get("relationship_memory") in {"blood_feud", "murder", "betrayal", "humiliation"}
            for row in nearby
        )
        meaningful_memory = any(row.get("relationship_memory") for row in nearby)
        beast_incident_allowed = validate_beast_incident_context(context).allowed
        weights = {
            EventType.DISCOVERY: 18 + luck * 6,
            EventType.COMBAT: (
                8 + danger * 2.2 + (10 if hostile_memory else 0)
                if beast_incident_allowed or hostile_memory else 0
            ),
            EventType.SOCIAL: (11 + (5 if meaningful_memory else 0)) if nearby else 0,
            EventType.SECT: 8 if has_sect else 0,
            EventType.LEGACY: 1.4 + max(0, stage - 2) * 1.2 + luck * 1.5,
            EventType.CULTIVATION: 9 + max(0, qi_density - 5) * 1.4,
            EventType.MISFORTUNE: 8 + max(0, danger - 5) * 1.6,
            EventType.OPPORTUNITY: 5 + luck * 4,
        }
        choices = list(weights)
        return random.choices(choices, weights=[weights[key] for key in choices], k=1)[0]

    def _common_data(self, character_name: str, context: Dict) -> Dict:
        region = context.get("region_name", "the surrounding region")
        data = {
            "actor": character_name,
            "actor_id": context.get("actor_id"),
            "actor_stable_id": context.get("actor_stable_id"),
            "location": region,
            "region": context.get("region"),
            "region_name": region,
            "place_id": context.get("place_id"),
            "place_stable_id": context.get("place_stable_id"),
            "place_name": context.get("place_name"),
            "place_kind": context.get("place_kind"),
            "place_tags": list(context.get("place_tags") or []),
            "law_level": context.get("law_level", 0),
            "security": context.get("security", 0),
            "witness_ids": list(context.get("witness_ids") or []),
            "witness_policy": context.get("witness_policy", "none"),
            "controller_stable_id": context.get("controller_stable_id"),
            "sources": [dict(source) for source in context.get("situation_sources", [])],
            "source_ids": [
                source.get("source_id") or source.get("actor_id")
                for source in context.get("situation_sources", [])
            ],
            "cause": context.get("cause") or "the shifting circumstances of the region",
            "stakes": context.get("stakes") or "cultivation, safety, or opportunity",
            "resolution_system": "event",
            "consequences": [],
        }
        return data

    def _choose_nearby_target(self, context: Dict) -> Optional[Dict]:
        nearby = list(context.get("nearby_npcs") or [])
        preferred_id = context.get("preferred_target_id")
        if preferred_id is not None:
            preferred = next((row for row in nearby if row.get("id") == preferred_id), None)
            if preferred:
                return preferred
        if not nearby:
            return None
        # Existing history has gravity: old enemies, debts and betrayals are more
        # likely to return than a completely unrelated face in the same region.
        weights = []
        for row in nearby:
            weight = 1.0
            memory = row.get("relationship_memory", "")
            value = abs(int(row.get("relationship_value", 0) or 0))
            weight += min(3.0, value / 25.0)
            if memory in {"blood_feud", "murder", "betrayal", "rescue", "debt", "inheritance", "shared_battle"}:
                weight += 3.0
            weights.append(weight)
        return random.choices(nearby, weights=weights, k=1)[0]

    def _build_event(
        self,
        event_type: EventType,
        character_name: str,
        stage: int,
        talent: float,
        luck: float,
        current_tick: int,
        context: Dict,
    ) -> GameEvent:
        region = context.get("region_name", "the surrounding region")
        common = self._common_data(character_name, context)

        if event_type == EventType.DISCOVERY:
            item = ProceduralItemFactory.create_random_item(
                stage=stage,
                luck=luck * 100,
                source="discovery",
                preferred_path=context.get("path"),
            )
            locations = [
                "beneath a split boulder", "inside a collapsed shrine",
                "under tangled spirit roots", "beside a dried ley-line well",
            ]
            common.update({
                "object": item.name,
                "reward_item": item.to_dict(),
                "stakes": "whether the spiritual trace hides something worth claiming",
                "consequences": ["item_acquisition"],
            })
            return GameEvent(
                event_type, "Unexpected Find",
                f"A faint spiritual trace {random.choice(locations)} in {region} led to {item.name}.",
                character_name,
                EventImportance.IMPORTANT if item.rarity.rank >= ItemRarity.RARE.rank else EventImportance.NORMAL,
                current_tick, common,
            )

        if event_type == EventType.CULTIVATION:
            if random.random() < 0.84:
                delta = round(random.uniform(2.2, 5.5) * (0.85 + talent * 0.30), 1)
                common.update({
                    "object": "cultivation insight",
                    "progress_delta": delta,
                    "stakes": "a rare moment of comprehension",
                    "consequences": ["cultivation_gain"],
                })
                return GameEvent(
                    event_type, "Sudden Insight",
                    f"Meditation in {region} revealed {random.choice(self.INSIGHTS)}. Cultivation advanced by {delta}%.",
                    character_name, EventImportance.IMPORTANT, current_tick, common,
                )
            delta = -round(random.uniform(2.0, 5.0), 1)
            common.update({"progress_delta": delta, "consequences": ["cultivation_setback"]})
            return GameEvent(
                EventType.MISFORTUNE, "Qi Deviation",
                f"A hidden imbalance erupted during meditation; cultivation fell by {abs(delta)}%.",
                character_name, EventImportance.IMPORTANT, current_tick, common,
            )

        if event_type == EventType.MISFORTUNE:
            problem = random.choice(["poisonous miasma", "a ruptured ley line", "hostile spiritual intent"])
            progress_loss = -round(random.uniform(1.5, 5.0), 1)
            hp_loss = -round(random.uniform(3.0, 11.0), 1)
            common.update({
                "object": problem,
                "progress_delta": progress_loss,
                "hp_delta": hp_loss,
                "stakes": "escaping without damaging the cultivation foundation",
                "consequences": ["injury", "cultivation_setback"],
            })
            return GameEvent(
                event_type, "Unstable Spiritual Current",
                f"{problem.capitalize()} swept through {region}. You escaped, but not unchanged.",
                character_name, EventImportance.NORMAL, current_tick, common,
            )

        if event_type == EventType.COMBAT:
            nearby_target = self._choose_nearby_target(context)
            # Real cultivators become more likely in dangerous/aggressive regions or
            # when a chain explicitly carries the same target forward.
            prefer_cultivator = nearby_target and (
                context.get("preferred_target_id") is not None
                or nearby_target.get("relationship_value", 0) <= -15
                or random.random() < min(0.52, 0.20 + context.get("danger", 5) * 0.035)
            )
            if prefer_cultivator:
                relationship = nearby_target.get("relationship", "neutral")
                relationship_value = nearby_target.get("relationship_value", 0)
                memory = nearby_target.get("relationship_memory", "")
                remembered_causes = {
                    "murder": "a remembered killing that could no longer go unanswered",
                    "blood_feud": "a blood feud carried across years finally demanded payment",
                    "betrayal": "an old betrayal resurfaced when both cultivators met again",
                    "humiliation": "an old humiliation sharpened into open violence",
                    "debt": "a spiritual debt was called in under dangerous circumstances",
                }
                reason = remembered_causes.get(memory) or random.choice([
                    "a dispute over a spiritual trace",
                    "old hostility that finally broke into violence",
                    "both sides refusing to yield a valuable route",
                    "an accusation over ownership of a discovered resource",
                ])
                common.update({
                    "target_id": nearby_target.get("id"),
                    "target_stable_id": nearby_target.get("stable_id"),
                    "other_character_id": nearby_target.get("id"),
                    "target_name": nearby_target.get("name"),
                    "relationship": relationship,
                    "relationship_value": relationship_value,
                    "opponent_kind": "cultivator",
                    "resolution_system": "combat",
                    "cause": context.get("cause") or reason,
                    "stakes": context.get("chain_object") or "face, resources, and survival",
                    "object": context.get("chain_object"),
                    "consequences": ["combat", "relationship_change", "possible_item_transfer"],
                })
                return GameEvent(
                    event_type, "Cultivator Conflict",
                    f"Tension with {nearby_target.get('name')} in {region} crossed the point where words could settle it.",
                    character_name, EventImportance.IMPORTANT, current_tick, common,
                )

            if not validate_beast_incident_context(context).allowed:
                common.update({
                    "opponent_kind": "none",
                    "resolution_system": "event",
                    "cause": "local security and the absence of a credible hostile source",
                    "stakes": "whether a tense encounter becomes public disorder",
                    "consequences": ["warning", "local_witnesses"],
                })
                return GameEvent(
                    EventType.SOCIAL, "Tension Under Watch",
                    f"A tense encounter in {region} dissolved before local witnesses allowed it to become a fight.",
                    character_name, EventImportance.MINOR, current_tick, common,
                )

            beast_sources = [
                row for row in common.get("sources", [])
                if row.get("source_type") in {
                    "local_population", "beast_tide", "summoning",
                    "menagerie_escape", "companion",
                }
            ]
            chosen_source = random.choice(beast_sources)
            enemy_definition_id = chosen_source.get("enemy_definition_id") or (
                "enemy.red_mist_crane"
                if chosen_source.get("source_type") in {"beast_tide", "menagerie_escape", "companion"}
                else "enemy.burrow_guardian"
            )
            archetype = get_enemy_archetype(enemy_definition_id)
            enemy = archetype.name.lower()
            common.update({
                "target_name": enemy,
                "target_stable_id": chosen_source.get("actor_id"),
                "opponent_kind": "beast",
                "enemy_name": enemy,
                "enemy_definition_id": archetype.definition_id,
                "enemy_population_id": chosen_source.get("enemy_population_id") or chosen_source.get("actor_id"),
                "danger": context.get("danger", 5),
                "resolution_system": "combat",
                "cause": context.get("cause") or f"a territorial {enemy} sensed spiritual movement",
                "stakes": "survival and whatever the beast guards",
                "consequences": ["combat", "injury_or_loot"],
            })
            return GameEvent(
                event_type, "Predator in the Mist",
                f"A {enemy} emerged from the terrain of {region}; retreat was no longer certain.",
                character_name, EventImportance.IMPORTANT, current_tick, common,
            )

        if event_type == EventType.SOCIAL:
            other_info = self._choose_nearby_target(context)
            if not other_info:
                return None
            other = other_info.get("name")
            situation = random.choice([
                ("shared a warning about a dangerous road", 4),
                ("offered a fragment of local knowledge", 5),
                ("challenged your interpretation of a cultivation principle", -3),
                ("asked for help identifying an old inscription", 3),
                ("made a cutting remark about your cultivation path", -8),
            ])
            common.update({
                "target_name": other,
                "other_name": other,
                "relationship_delta": situation[1],
                "relationship_event": "meaningful_encounter",
                "stakes": "a relationship that may matter years later",
                "consequences": ["relationship_change"],
            })
            if other_info and other_info.get("id") is not None:
                common.update({
                    "target_id": other_info["id"],
                    "target_stable_id": other_info.get("stable_id"),
                    "other_character_id": other_info["id"],
                    "other_stable_id": other_info.get("stable_id"),
                    "relationship": other_info.get("relationship", "neutral"),
                    "relationship_value": other_info.get("relationship_value", 0),
                })
            return GameEvent(
                event_type, "A Meaningful Encounter",
                f"You met {other} in {region}. The cultivator {situation[0]}.",
                character_name, EventImportance.NORMAL, current_tick, common,
            )

        if event_type == EventType.SECT:
            sect = context.get("sect", "a nearby sect")
            common.update({
                "object": sect,
                "stakes": "control of a newly exposed spiritual vein",
                "consequences": ["sect_tension_seed"],
            })
            return GameEvent(
                event_type, "Sect Rumor",
                f"Disciples of {sect} are gathering after a dispute over a spiritual vein in {region}.",
                character_name, EventImportance.NORMAL, current_tick, common,
            )

        if event_type == EventType.LEGACY:
            item = ProceduralItemFactory.create_random_item(
                stage=stage,
                luck=min(100, luck * 100 + 18),
                min_rarity=ItemRarity.RARE,
                exceptional=True,
                source="legacy",
                preferred_path=context.get("path"),
            )
            ancestor = random.choice([
                "Immortal Void", "Sage of Nine Rivers", "the Ashen Sword Monarch", "Lady Starweaver",
            ])
            delta = round(random.uniform(3.0, 7.0), 1)
            common.update({
                "object": item.name,
                "reward_item": item.to_dict(),
                "progress_delta": delta,
                "ancestor": ancestor,
                "stakes": "claiming a fragment of a dead cultivator's inheritance",
                "consequences": ["item_acquisition", "cultivation_gain", "legacy_seed"],
            })
            return GameEvent(
                event_type, "Fragment of an Ancient Legacy",
                f"A damaged inheritance of {ancestor} resonated in {region}, revealing {item.name}.",
                character_name, EventImportance.CRITICAL, current_tick, common,
            )

        if event_type == EventType.OPPORTUNITY:
            anomaly = random.choice(self.ANOMALIES)
            if random.random() < 0.48:
                item = ProceduralItemFactory.create_random_item(
                    stage=stage,
                    luck=min(100, luck * 100 + 10),
                    min_rarity=ItemRarity.UNCOMMON,
                    exceptional=True,
                    source="qi_anomaly",
                    preferred_path=context.get("path"),
                )
                common.update({
                    "object": item.name,
                    "reward_item": item.to_dict(),
                    "stakes": "reaching the center of a transient Qi anomaly",
                    "consequences": ["item_acquisition"],
                })
                return GameEvent(
                    event_type, "Qi Anomaly",
                    f"{anomaly.capitalize()} formed in {region}. At its center rested {item.name}.",
                    character_name, EventImportance.IMPORTANT, current_tick, common,
                )
            delta = round(random.uniform(2.5, 6.0), 1)
            common.update({"progress_delta": delta, "object": anomaly, "consequences": ["cultivation_gain"]})
            return GameEvent(
                event_type, "Qi Anomaly",
                f"{anomaly.capitalize()} formed in {region}; studying it refined cultivation by {delta}%.",
                character_name, EventImportance.IMPORTANT, current_tick, common,
            )

        return GameEvent(
            event_type, "Unrecorded Phenomenon", f"Something unusual occurred in {region}.",
            character_name, EventImportance.NORMAL, current_tick, common,
        )


_events_generator = RandomEventsGenerator()


def get_events_generator() -> RandomEventsGenerator:
    return _events_generator


def generate_random_event(
    character_name: str,
    character_stage: int,
    character_talent: float,
    character_luck: float,
    current_tick: int,
    context: Optional[Dict] = None,
    frequency_multiplier: float = 1.0,
    cooldown_multiplier: float = 1.0,
) -> Optional[GameEvent]:
    return _events_generator.generate_event(
        character_name=character_name,
        character_stage=character_stage,
        character_talent=character_talent,
        character_luck=character_luck,
        current_tick=current_tick,
        context=context,
        frequency_multiplier=frequency_multiplier,
        cooldown_multiplier=cooldown_multiplier,
    )
