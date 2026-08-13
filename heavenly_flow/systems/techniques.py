"""Procedural cultivation techniques for Heavenly Flow.

Techniques are typed simulation entities, not UI dictionaries. A manual carries a
serialized Technique payload; studying it moves that entity into the character's
known-technique collection. Active techniques affect cultivation and combat, and
mastery grows from actual use.
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from typing import Dict, List, Optional

from core.ids import make_definition_id, new_instance_id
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
    definition_id: str = ""
    technique_id: str = field(default_factory=lambda: new_instance_id("technique"))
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
    drawback: str = ""
    growth_steps: List[Dict] = field(default_factory=list)
    active: bool = False
    history: List[Dict] = field(default_factory=list)

    def __post_init__(self) -> None:
        if not self.definition_id:
            self.definition_id = make_definition_id("technique", self.name)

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
            parts.append(f"Cultivation {self.cultivation_bonus * 100:+.0f}%")
        if self.attack_bonus:
            parts.append(f"Attack {self.attack_bonus * 100:+.0f}%")
        if self.defense_bonus:
            parts.append(f"Defense {self.defense_bonus * 100:+.0f}%")
        if self.speed_bonus:
            parts.append(f"Speed {self.speed_bonus * 100:+.0f}%")
        if self.qi_efficiency:
            parts.append(f"Qi efficiency {self.qi_efficiency * 100:+.0f}%")
        return " • ".join(parts) or "No passive bonus"

    def growth_bonus(self, stat: str) -> float:
        """Return bonuses earned from technique-specific mastery insights."""
        return sum(
            float(step.get(stat, 0.0))
            for step in self.growth_steps
            if self.mastery >= int(step.get("mastery", 99))
        )

    def next_growth_summary(self) -> str:
        locked = sorted(
            (step for step in self.growth_steps if self.mastery < int(step.get("mastery", 99))),
            key=lambda step: int(step.get("mastery", 99)),
        )
        if not locked:
            return "All recorded insights unlocked"
        step = locked[0]
        return f"Mastery {step.get('mastery')}: {step.get('name', 'new insight')} — {step.get('description', '')}"

    def to_dict(self) -> Dict:
        return {
            "definition_id": self.definition_id,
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
            "drawback": self.drawback,
            "growth_steps": list(self.growth_steps),
            "active": self.active,
            "history": list(self.history),
        }

    @classmethod
    def from_dict(cls, data: Dict) -> "Technique":
        move_data = data.get("move")
        return cls(
            definition_id=data.get("definition_id", ""),
            technique_id=data.get("technique_id") or new_instance_id("technique"),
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
            drawback=data.get("drawback", ""),
            growth_steps=list(data.get("growth_steps", [])),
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


def create_starter_techniques() -> List[Technique]:
    """The three disgraced manuals available to an unaffiliated beginner.

    They are intentionally weak at mastery 1, but each teaches a different way
    of improving. This makes the first technique a build seed instead of a flat
    multiplier that is discarded without thought.
    """
    return [
        Technique(
            definition_id="technique.cracked_reed_breathing",
            name="Cracked Reed Breathing",
            paths=["Soul"], element="Wood", concept="Breath", philosophy="Wandering",
            rarity=ItemRarity.COMMON,
            origin="Copied from a rain-damaged village scroll. Proper sects use it to teach children how not to choke on qi.",
            creator="Unknown village healer",
            cultivation_bonus=0.02, qi_efficiency=0.01,
            drawback="Leaking circulation: almost no combat power before deeper insight.",
            move=TechniqueMove("Reed-Swaying Exhale", "A weak pulse of qi that disrupts balance.", 10, 6),
            growth_steps=[
                {"mastery": 3, "name": "Hollow Reed", "description": "Qi cost −4%", "qi_efficiency": 0.04},
                {"mastery": 6, "name": "Roots Below Mud", "description": "Cultivation +6%", "cultivation_bonus": 0.06},
                {"mastery": 9, "name": "Reed Survives the Storm", "description": "Speed +7%", "speed_bonus": 0.07},
            ],
        ),
        Technique(
            definition_id="technique.crooked_iron_skin_primer",
            name="Crooked Iron Skin Primer",
            paths=["Body"], element="Metal", concept="Body", philosophy="Warrior",
            rarity=ItemRarity.COMMON,
            origin="A rejected guard-school primer with half the diagrams printed backwards.",
            creator="Instructor Bo",
            cultivation_bonus=0.01, defense_bonus=0.04, speed_bonus=-0.02,
            drawback="Stiff meridians: −2% speed until the crooked forms are understood.",
            move=TechniqueMove("Bent-Iron Shoulder", "An inelegant shoulder check performed behind a hardened guard.", 12, 7),
            growth_steps=[
                {"mastery": 3, "name": "Accept the Crookedness", "description": "Defense +5%", "defense_bonus": 0.05},
                {"mastery": 6, "name": "Iron Through Marrow", "description": "Cultivation +5%", "cultivation_bonus": 0.05},
                {"mastery": 9, "name": "Unbroken Gate", "description": "Attack +8%, defense +7%", "attack_bonus": 0.08, "defense_bonus": 0.07},
            ],
        ),
        Technique(
            definition_id="technique.thirteen_blunt_edge_motions",
            name="Thirteen Blunt Edge Motions",
            paths=["Sword"], element="Metal", concept="Sword", philosophy="Wandering",
            rarity=ItemRarity.COMMON,
            origin="A pawnshop manual mocked for containing thirteen ways to swing and none to cut.",
            creator="Failed Disciple Ren",
            cultivation_bonus=0.01, attack_bonus=0.04, defense_bonus=-0.02,
            drawback="Open stance: −2% defense while relying on crude momentum.",
            move=TechniqueMove("Third Motion: Heavy Knock", "The flat of the blade lands like a wooden club.", 13, 8),
            growth_steps=[
                {"mastery": 3, "name": "Edge Is Intent", "description": "Attack +5%", "attack_bonus": 0.05},
                {"mastery": 6, "name": "Fourteenth Motion", "description": "Speed +5%", "speed_bonus": 0.05},
                {"mastery": 9, "name": "Nothing Blunt Beneath Heaven", "description": "Attack +10%", "attack_bonus": 0.10},
            ],
        ),
    ]
