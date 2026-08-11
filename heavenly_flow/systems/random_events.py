"""
Procedural event generation for Heavenly Flow.

Events are assembled from character/world state and procedural item rewards.
Ordinary cultivation ticks are deliberately excluded: only noticeable changes,
opportunities, setbacks and discoveries enter the journal.
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, Optional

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
        cause = self.data.get("cause")
        because = f" Because {cause}." if cause else ""
        return f"[Tick {self.timestamp}] {icon} {self.source}: {self.title} - {self.description}{because}"

    def to_dict(self) -> Dict:
        return {
            "type": self.event_type.value,
            "title": self.title,
            "description": self.description,
            "source": self.source,
            "importance": self.importance.value,
            "timestamp": self.timestamp,
            "data": dict(self.data),
        }


class RandomEventsGenerator:
    """Condition-aware procedural event generator."""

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
    ) -> Optional[GameEvent]:
        context = dict(context or {})
        last_tick = self._last_event_tick.get(character_name, -10_000)
        if not force and current_tick - last_tick < self.EVENT_COOLDOWN_TICKS:
            return None

        luck = max(0.0, min(1.0, character_luck))
        danger = max(1, int(context.get("danger", 5)))
        chance = self.BASE_EVENT_CHANCE + luck * 0.035 + max(0, danger - 5) * 0.004
        if not force and random.random() > min(0.16, chance):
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
        """Generate a consequence whose type depends on the previous event."""
        context = dict(context or {})
        followup_map = {
            EventType.DISCOVERY: [EventType.COMBAT, EventType.LEGACY, EventType.OPPORTUNITY],
            EventType.COMBAT: [EventType.DISCOVERY, EventType.MISFORTUNE, EventType.SOCIAL],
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

        event_type = random.choice(candidates)
        context["cause"] = f"the earlier event '{previous_event.title}' left unresolved consequences"
        context["previous_title"] = previous_event.title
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

        weights = {
            EventType.DISCOVERY: 22 + luck * 8,
            EventType.COMBAT: 8 + danger * 2.5,
            EventType.SOCIAL: 10,
            EventType.SECT: 9 if has_sect else 2,
            EventType.LEGACY: 2 + max(0, stage - 2) * 1.5 + luck * 3,
            EventType.CULTIVATION: 10 + max(0, qi_density - 5) * 2,
            EventType.MISFORTUNE: 10 + max(0, danger - 5) * 2,
            EventType.OPPORTUNITY: 7 + luck * 7,
        }
        choices = list(weights)
        return random.choices(choices, weights=[weights[key] for key in choices], k=1)[0]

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
        cause = context.get("cause")
        common_data = {"region": context.get("region"), "region_name": region}
        if cause:
            common_data["cause"] = cause

        if event_type == EventType.DISCOVERY:
            item = ProceduralItemFactory.create_random_item(stage=stage, luck=luck * 100)
            locations = ["beneath a split boulder", "inside a collapsed shrine", "under tangled spirit roots", "beside a dried ley-line well"]
            return GameEvent(
                event_type, "Unexpected Find",
                f"You noticed a hidden spiritual trace {random.choice(locations)} and recovered {item.name}.",
                character_name,
                EventImportance.IMPORTANT if item.rarity.rank >= ItemRarity.EPIC.rank else EventImportance.NORMAL,
                current_tick,
                {**common_data, "reward_item": item.to_dict()},
            )

        if event_type == EventType.CULTIVATION:
            if random.random() < 0.82:
                delta = round(random.uniform(3.0, 7.0) * (0.85 + talent * 0.30), 1)
                return GameEvent(
                    event_type, "Sudden Insight",
                    f"While meditating in {region}, you understood {random.choice(self.INSIGHTS)}. Cultivation surged by {delta}%.",
                    character_name, EventImportance.IMPORTANT, current_tick,
                    {**common_data, "progress_delta": delta},
                )
            delta = -round(random.uniform(2.5, 6.0), 1)
            return GameEvent(
                EventType.MISFORTUNE, "Qi Deviation",
                f"A hidden imbalance erupted during meditation. Your circulation destabilized and cultivation fell by {abs(delta)}%.",
                character_name, EventImportance.IMPORTANT, current_tick,
                {**common_data, "progress_delta": delta},
            )

        if event_type == EventType.MISFORTUNE:
            choices = ["poisonous miasma", "a ruptured ley line", "a backlash of hostile spiritual intent"]
            progress_loss = -round(random.uniform(2.0, 7.0), 1)
            hp_loss = -round(random.uniform(3.0, 12.0), 1)
            return GameEvent(
                event_type, "Unstable Spiritual Current",
                f"You were caught in {random.choice(choices)} near {region}. Your foundation shook before you escaped.",
                character_name, EventImportance.NORMAL, current_tick,
                {**common_data, "progress_delta": progress_loss, "hp_delta": hp_loss},
            )

        if event_type == EventType.COMBAT:
            enemy = random.choice(self.BEASTS)
            win_chance = min(0.90, 0.48 + talent * 0.30 + stage * 0.035)
            victory = random.random() < win_chance
            if victory:
                reward = ProceduralItemFactory.create_random_item(
                    stage=stage,
                    luck=min(100, luck * 100 + 8),
                    item_type=ItemType.MATERIAL if random.random() < 0.65 else None,
                )
                return GameEvent(
                    event_type, "Predator in the Mist",
                    f"A {enemy} attacked near {region}. You defeated it and recovered {reward.name} from the aftermath.",
                    character_name, EventImportance.NORMAL, current_tick,
                    {**common_data, "victory": True, "reward_item": reward.to_dict()},
                )
            hp_loss = -round(random.uniform(8.0, 22.0), 1)
            return GameEvent(
                event_type, "Predator in the Mist",
                f"A {enemy} forced you into a difficult retreat near {region}. You escaped wounded.",
                character_name, EventImportance.IMPORTANT, current_tick,
                {**common_data, "victory": False, "hp_delta": hp_loss},
            )

        if event_type == EventType.SOCIAL:
            nearby = list(context.get("nearby_npcs") or [])
            other_info = random.choice(nearby) if nearby else None
            other = other_info.get("name") if other_info else random.choice(self.NAMES)
            situations = [
                "shared a warning about a dangerous road",
                "offered a fragment of local knowledge",
                "challenged your interpretation of a cultivation principle",
                "asked for help identifying an old inscription",
            ]
            social_data = {**common_data, "other_name": other}
            if other_info and other_info.get("id") is not None:
                social_data["other_character_id"] = other_info["id"]
                social_data["other_stage"] = other_info.get("stage")
                social_data["other_sublevel"] = other_info.get("sublevel")
            return GameEvent(
                event_type, "A Meaningful Encounter",
                f"You met {other} in {region}. The cultivator {random.choice(situations)}.",
                character_name, EventImportance.NORMAL, current_tick,
                social_data,
            )

        if event_type == EventType.SECT:
            sect = context.get("sect", "a nearby sect")
            return GameEvent(
                event_type, "Sect Rumor",
                f"Disciples of {sect} are gathering after a dispute over a newly discovered spiritual vein in {region}.",
                character_name, EventImportance.NORMAL, current_tick,
                {**common_data, "sect": sect},
            )

        if event_type == EventType.LEGACY:
            item = ProceduralItemFactory.create_random_item(
                stage=stage,
                luck=min(100, luck * 100 + 20),
                min_rarity=ItemRarity.RARE,
            )
            ancestor = random.choice(["Immortal Void", "Sage of Nine Rivers", "the Ashen Sword Monarch", "Lady Starweaver"])
            delta = round(random.uniform(4.0, 9.0), 1)
            return GameEvent(
                event_type, "Fragment of an Ancient Legacy",
                f"A damaged inheritance left by {ancestor} resonated with you. It revealed {item.name} and sharpened your understanding.",
                character_name, EventImportance.CRITICAL, current_tick,
                {**common_data, "reward_item": item.to_dict(), "progress_delta": delta, "ancestor": ancestor},
            )

        anomaly = random.choice(self.ANOMALIES)
        if event_type == EventType.OPPORTUNITY:
            if random.random() < 0.55:
                item = ProceduralItemFactory.create_random_item(
                    stage=stage,
                    luck=min(100, luck * 100 + 12),
                    min_rarity=ItemRarity.UNCOMMON,
                )
                return GameEvent(
                    event_type, "Qi Anomaly",
                    f"You discovered {anomaly} in {region}. At its center rested {item.name}.",
                    character_name, EventImportance.IMPORTANT, current_tick,
                    {**common_data, "reward_item": item.to_dict()},
                )
            delta = round(random.uniform(3.0, 8.0), 1)
            return GameEvent(
                event_type, "Qi Anomaly",
                f"You discovered {anomaly} in {region} and used it to refine your cultivation by {delta}%.",
                character_name, EventImportance.IMPORTANT, current_tick,
                {**common_data, "progress_delta": delta},
            )

        return GameEvent(
            event_type, "Unrecorded Phenomenon", f"Something unusual occurred in {region}.",
            character_name, EventImportance.NORMAL, current_tick, common_data,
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
) -> Optional[GameEvent]:
    return _events_generator.generate_event(
        character_name=character_name,
        character_stage=character_stage,
        character_talent=character_talent,
        character_luck=character_luck,
        current_tick=current_tick,
        context=context,
    )
