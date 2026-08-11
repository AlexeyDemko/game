"""Procedural cultivation techniques for Heavenly Flow.

Techniques are typed simulation entities, not UI dictionaries. A manual carries a
serialized Technique payload; studying it moves that entity into the character's
known-technique collection. Active techniques affect cultivation and combat, and
mastery grows from actual use.
"""

from __future__ import annotations

import random
import uuid
from dataclasses import dataclass, field
from typing import Dict, List, Optional

from systems.items import ItemRarity


ELEMENTS = [
    "Fire", "Water", "Wood", "Metal", "Earth", "Lightning", "Wind", "Ice",
    "Darkness", "Light", "Void", "Chaos", "Blood", "Time", "Space",
]
CONCEPTS = [
    "Sword", "Fist", "Body", "Soul", "Shield", "Step", "Eye", "Heart",
    "Bone", "Breath", "Shadow", "Sound",
]
PHILOSOPHIES = [
    "Imperial", "Wandering", "Monastic", "Demonic", "Sage", "Warrior",
    "Creator", "Destroyer",
]
FORMS = ["Sutra", "Art", "Method", "Mantra", "Canon", "Scripture"]

OPPOSITES = {
    "Fire": "Water", "Water": "Fire", "Wood": "Metal", "Metal": "Wood",
    "Earth": "Wind", "Wind": "Earth", "Light": "Darkness", "Darkness": "Light",
    "Void": "Space", "Space": "Void", "Blood": "Light", "Ice": "Fire",
    "Lightning": "Earth", "Chaos": "Monastic",
}


@dataclass
class TechniqueMove:
    name: str
    description: str
    base_power: int
    qi_cost: int
    unlock_mastery: int = 1

    def to_dict(self) -> Dict:
        return {
            "name": self.name,
            "description": self.description,
            "base_power": self.base_power,
            "qi_cost": self.qi_cost,
            "unlock_mastery": self.unlock_mastery,
        }

    @classmethod
    def from_dict(cls, data: Dict) -> "TechniqueMove":
        return cls(
            name=data.get("name", "Unnamed Move"),
            description=data.get("description", ""),
            base_power=int(data.get("base_power", 10)),
            qi_cost=int(data.get("qi_cost", 8)),
            unlock_mastery=int(data.get("unlock_mastery", 1)),
        )


@dataclass
class Technique:
    name: str
    paths: List[str]
    element: str
    concept: str
    philosophy: str
    rarity: ItemRarity
    origin: str
    creator: str = "Unknown"
    technique_id: str = field(default_factory=lambda: uuid.uuid4().hex[:12])
    mastery: int = 1
    mastery_xp: float = 0.0
    cultivation_bonus: float = 0.0
    attack_bonus: float = 0.0
    defense_bonus: float = 0.0
    speed_bonus: float = 0.0
    qi_efficiency: float = 0.0
    synergy_element: str = ""
    conflict_element: str = ""
    move: Optional[TechniqueMove] = None
    active: bool = False
    history: List[Dict] = field(default_factory=list)

    @property
    def mastery_factor(self) -> float:
        return 1.0 + (self.mastery - 1) * 0.075

    @property
    def mastery_xp_required(self) -> float:
        return 45.0 + self.mastery * 22.0

    @property
    def mastery_progress(self) -> float:
        if self.mastery >= 10:
            return 100.0
        return min(100.0, self.mastery_xp / self.mastery_xp_required * 100.0)

    def practice(self, amount: float, tick: int = 0, reason: str = "practice") -> bool:
        """Increase mastery and return True if a mastery level was gained."""
        if self.mastery >= 10 or amount <= 0:
            return False
        self.mastery_xp += float(amount)
        leveled = False
        while self.mastery < 10 and self.mastery_xp >= self.mastery_xp_required:
            required = self.mastery_xp_required
            self.mastery_xp -= required
            self.mastery += 1
            leveled = True
            self.history.append({
                "tick": int(tick),
                "type": "mastery",
                "mastery": self.mastery,
                "reason": reason,
            })
        if self.mastery >= 10:
            self.mastery_xp = 0.0
        return leveled

    def passive_summary(self) -> str:
        parts = []
        if self.cultivation_bonus:
            parts.append(f"Cultivation +{self.cultivation_bonus * 100:.0f}%")
        if self.attack_bonus:
            parts.append(f"Attack +{self.attack_bonus * 100:.0f}%")
        if self.defense_bonus:
            parts.append(f"Defense +{self.defense_bonus * 100:.0f}%")
        if self.speed_bonus:
            parts.append(f"Speed +{self.speed_bonus * 100:.0f}%")
        if self.qi_efficiency:
            parts.append(f"Qi efficiency +{self.qi_efficiency * 100:.0f}%")
        return " • ".join(parts) or "No passive bonus"

    def to_dict(self) -> Dict:
        return {
            "technique_id": self.technique_id,
            "name": self.name,
            "paths": list(self.paths),
            "element": self.element,
            "concept": self.concept,
            "philosophy": self.philosophy,
            "rarity": self.rarity.value,
            "origin": self.origin,
            "creator": self.creator,
            "mastery": self.mastery,
            "mastery_xp": self.mastery_xp,
            "cultivation_bonus": self.cultivation_bonus,
            "attack_bonus": self.attack_bonus,
            "defense_bonus": self.defense_bonus,
            "speed_bonus": self.speed_bonus,
            "qi_efficiency": self.qi_efficiency,
            "synergy_element": self.synergy_element,
            "conflict_element": self.conflict_element,
            "move": self.move.to_dict() if self.move else None,
            "active": self.active,
            "history": list(self.history),
        }

    @classmethod
    def from_dict(cls, data: Dict) -> "Technique":
        move_data = data.get("move")
        return cls(
            technique_id=data.get("technique_id") or uuid.uuid4().hex[:12],
            name=data.get("name", "Unknown Technique"),
            paths=list(data.get("paths") or [data.get("path", "Sword")]),
            element=data.get("element", "Qi"),
            concept=data.get("concept", "Breath"),
            philosophy=data.get("philosophy", "Wandering"),
            rarity=ItemRarity.from_value(data.get("rarity", "Common")),
            origin=data.get("origin", "Unknown"),
            creator=data.get("creator", "Unknown"),
            mastery=max(1, min(10, int(data.get("mastery", 1)))),
            mastery_xp=float(data.get("mastery_xp", 0.0)),
            cultivation_bonus=float(data.get("cultivation_bonus", 0.0)),
            attack_bonus=float(data.get("attack_bonus", 0.0)),
            defense_bonus=float(data.get("defense_bonus", 0.0)),
            speed_bonus=float(data.get("speed_bonus", 0.0)),
            qi_efficiency=float(data.get("qi_efficiency", 0.0)),
            synergy_element=data.get("synergy_element", ""),
            conflict_element=data.get("conflict_element", ""),
            move=TechniqueMove.from_dict(move_data) if move_data else None,
            active=bool(data.get("active", False)),
            history=list(data.get("history", [])),
        )

    @classmethod
    def from_legacy_dict(cls, data: Dict) -> "Technique":
        """Convert Iteration-1 technique dictionaries without breaking saves/tests."""
        multiplier = float(data.get("multiplier", 1.0))
        tier = max(1, int(data.get("tier", 1)))
        rarity = list(ItemRarity)[min(tier - 1, len(ItemRarity) - 1)]
        return cls(
            name=data.get("name", "Ancient Breathing Technique"),
            paths=[data.get("path", "Soul")],
            element=data.get("element", "Qi"),
            concept=data.get("concept", "Breath"),
            philosophy=data.get("philosophy", "Sage"),
            rarity=rarity,
            origin=data.get("origin", "Remembered from a previous life."),
            cultivation_bonus=max(0.0, multiplier - 1.0),
            move=TechniqueMove(
                name=f"{data.get('name', 'Ancient Breath')} Form",
                description="A remembered combat application of the technique.",
                base_power=12 + tier * 4,
                qi_cost=8 + tier * 2,
            ),
        )


class ProceduralTechniqueFactory:
    """Combinatorial technique generation following GDD section 14."""

    CREATORS = [
        "Master Yun", "Sage Lian", "Sword Saint Mu", "Lady Starweaver",
        "Demon Lord Hei", "Wandering Immortal Xu", "Elder Shen",
    ]
    ORIGIN_PLACES = [
        "Cloudpeak", "Nine Rivers Valley", "Starfall Crater", "the Silent Sea",
        "the Red Lotus ruins", "the Hollow Moon grotto",
    ]

    @classmethod
    def path_for_concept(cls, concept: str) -> str:
        if concept in {"Sword", "Step", "Sound"}:
            return "Sword"
        if concept in {"Fist", "Body", "Shield", "Bone"}:
            return "Body"
        return "Soul"

    @classmethod
    def generate(
        cls,
        stage: int = 1,
        luck: float = 50.0,
        rarity: ItemRarity = ItemRarity.COMMON,
        preferred_path: Optional[str] = None,
    ) -> Technique:
        element = random.choice(ELEMENTS)
        if preferred_path == "Sword":
            concept = random.choice(["Sword", "Step", "Heart", "Sound"])
        elif preferred_path == "Body":
            concept = random.choice(["Fist", "Body", "Shield", "Bone", "Heart"])
        elif preferred_path == "Soul":
            concept = random.choice(["Soul", "Eye", "Breath", "Shadow", "Heart"])
        else:
            concept = random.choice(CONCEPTS)
        path = cls.path_for_concept(concept)
        philosophy = random.choice(PHILOSOPHIES)
        form = random.choice(FORMS)
        creator = random.choice(cls.CREATORS)
        place = random.choice(cls.ORIGIN_PLACES)
        name = f"{philosophy} {element} {concept} {form}"

        rank = rarity.rank
        power = rarity.power_multiplier
        cultivation_bonus = min(0.38, 0.012 + 0.008 * power + 0.004 * stage)
        attack_bonus = 0.0
        defense_bonus = 0.0
        speed_bonus = 0.0
        if path == "Sword":
            attack_bonus = min(0.55, 0.035 + 0.014 * power)
            speed_bonus = min(0.24, 0.01 + 0.006 * power)
        elif path == "Body":
            defense_bonus = min(0.60, 0.045 + 0.015 * power)
            attack_bonus = min(0.28, 0.015 + 0.007 * power)
        else:
            cultivation_bonus *= 1.18
            speed_bonus = min(0.30, 0.02 + 0.007 * power)

        if philosophy == "Demonic":
            attack_bonus += 0.05 + rank * 0.01
            cultivation_bonus += 0.02
        elif philosophy == "Monastic":
            defense_bonus += 0.04
        elif philosophy == "Sage":
            cultivation_bonus += 0.025

        move = TechniqueMove(
            name=f"{element} {concept} — {random.choice(['First Form', 'Severing Form', 'Hidden Form', 'True Intent'])}",
            description=f"Channels {element.lower()} intent through the {concept.lower()} concept.",
            base_power=int(12 + stage * 5 + 7 * power),
            qi_cost=int(7 + stage * 2 + rank * 2),
            unlock_mastery=1 if rank <= ItemRarity.UNCOMMON.rank else 2,
        )
        origin = f"Created by {creator} near {place}; its surviving copy preserves only the most stable circulation route."
        technique = Technique(
            name=name,
            paths=[path],
            element=element,
            concept=concept,
            philosophy=philosophy,
            rarity=rarity,
            origin=origin,
            creator=creator,
            cultivation_bonus=round(cultivation_bonus, 4),
            attack_bonus=round(attack_bonus, 4),
            defense_bonus=round(defense_bonus, 4),
            speed_bonus=round(speed_bonus, 4),
            qi_efficiency=round(min(0.30, 0.01 + rank * 0.025 + luck / 5000.0), 4),
            synergy_element=element,
            conflict_element=OPPOSITES.get(element, ""),
            move=move,
        )
        technique.history.append({"tick": 0, "type": "created", "creator": creator, "place": place})
        return technique
