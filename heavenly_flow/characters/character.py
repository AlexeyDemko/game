"""
Base Character class for Heavenly Flow.
Based on GDD sections 6 (Cultivation) and 8 (NPC System).
"""

from __future__ import annotations

import logging
import random
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional

from core.config import CULTIVATION_PATHS, CULTIVATION_STAGES, CULTIVATION_SUBLEVELS

logger = logging.getLogger(__name__)


class CharacterType(Enum):
    PLAYER = "player"
    NPC = "npc"
    FATED = "fated_npc"


class PersonalityTrait(Enum):
    AMBITIOUS = "ambitious"
    CAUTIOUS = "cautious"
    CRUEL = "cruel"
    KIND = "kind"
    CURIOUS = "curious"
    LAZY = "lazy"
    FANATIC = "fanatic"
    PRAGMATIC = "pragmatic"
    VENGEFUL = "vengeful"
    GENEROUS = "generous"


@dataclass
class CultivationState:
    """Current cultivation realm, sublevel and progress."""

    stage: int = 1
    sublevel: int = 1
    progress: float = 0.0
    path: str = "Sword"

    def get_stage_name(self) -> str:
        if 1 <= self.stage <= len(CULTIVATION_STAGES):
            return CULTIVATION_STAGES[self.stage - 1]
        return f"Unknown Stage {self.stage}"

    def get_next_stage_name(self) -> str:
        if self.sublevel < CULTIVATION_SUBLEVELS:
            return f"{self.get_stage_name()} Lvl {self.sublevel + 1}"
        if self.stage < len(CULTIVATION_STAGES):
            return CULTIVATION_STAGES[self.stage]
        return "Maximum Realm"

    @property
    def is_maximum_realm(self) -> bool:
        return self.stage >= len(CULTIVATION_STAGES) and self.sublevel >= CULTIVATION_SUBLEVELS

    @property
    def is_major_breakthrough(self) -> bool:
        return self.sublevel >= CULTIVATION_SUBLEVELS and self.stage < len(CULTIVATION_STAGES)

    def can_breakthrough(self) -> bool:
        """
        A manual breakthrough is available whenever the current sublevel reaches
        100%. At sublevel 9 the same action advances to the next major realm.

        The old implementation required sublevel 9 before *any* breakthrough,
        which made levels 1 -> 2 impossible to reach.
        """
        return self.progress >= 100.0 and not self.is_maximum_realm

    def add_progress(self, amount: float) -> float:
        old = self.progress
        self.progress = max(0.0, min(100.0, self.progress + amount))
        return self.progress - old

    def set_progress(self, value: float) -> None:
        self.progress = max(0.0, min(100.0, value))

    def attempt_breakthrough(self) -> tuple[bool, str]:
        """Simple deterministic fallback; normal gameplay uses CultivationSystem."""
        if not self.can_breakthrough():
            return False, "Not ready for breakthrough"

        if self.sublevel < CULTIVATION_SUBLEVELS:
            self.sublevel += 1
            self.progress = 0.0
            return True, f"Breakthrough successful! Reached {self.get_stage_name()} Level {self.sublevel}"

        if self.stage < len(CULTIVATION_STAGES):
            old_stage = self.get_stage_name()
            self.stage += 1
            self.sublevel = 1
            self.progress = 0.0
            return True, f"Major Breakthrough! Advanced from {old_stage} to {self.get_stage_name()}"

        return False, "Already at maximum cultivation"


@dataclass
class Character:
    id: Optional[int] = None
    name: str = ""
    char_type: CharacterType = CharacterType.NPC
    age: int = 20
    gender: str = "M"

    cultivation: CultivationState = field(default_factory=CultivationState)
    talent: int = 30
    luck: int = 50

    region_id: int = 1
    sect_id: Optional[int] = None

    hp: float = 100.0
    max_hp: float = 100.0
    qi: float = 0.0
    max_qi: float = 100.0
    is_alive: bool = True

    is_fated: bool = False
    tracked_by_player: bool = False

    personality_traits: List[PersonalityTrait] = field(default_factory=list)
    goals: List[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.talent = max(1, min(100, int(self.talent)))
        self.luck = max(1, min(100, int(self.luck)))
        if self.cultivation.path not in CULTIVATION_PATHS:
            self.cultivation.path = CULTIVATION_PATHS[0]

        if not self.personality_traits and self.char_type != CharacterType.PLAYER:
            self.personality_traits = self._generate_personality()
        if not self.goals and self.char_type != CharacterType.PLAYER:
            self.goals = self._generate_goals()

    def _generate_personality(self) -> List[PersonalityTrait]:
        traits = list(PersonalityTrait)
        return random.sample(traits, min(random.randint(2, 3), len(traits)))

    def _generate_goals(self) -> List[str]:
        goal_pool = [
            "Become stronger", "Found a sect", "Find a legacy", "Take revenge",
            "Protect loved ones", "Achieve immortality", "Master a technique", "Defeat a rival",
        ]
        return random.sample(goal_pool, random.randint(1, 3))

    @property
    def cultivation_speed_multiplier(self) -> float:
        return 0.5 + (self.talent / 100.0) * 1.5

    def cultivate(
        self,
        qi_density: int = 5,
        technique_multiplier: float = 1.0,
        bonuses: float = 0.0,
        penalties: float = 0.0,
    ) -> float:
        if not self.is_alive or self.cultivation.progress >= 100.0:
            return 0.0

        base_progress = self.cultivation_speed_multiplier * technique_multiplier
        qi_factor = max(0.0, qi_density / 5.0)
        net_modifier = max(0.0, 1.0 + bonuses - penalties)
        requested_progress = base_progress * qi_factor * net_modifier
        actual_progress = self.cultivation.add_progress(requested_progress)

        self.qi = min(self.max_qi, self.qi + max(0.0, actual_progress) * 2)
        return actual_progress

    def take_damage(self, amount: float) -> float:
        if not self.is_alive:
            return 0.0
        actual_damage = min(max(0.0, amount), self.hp)
        self.hp -= actual_damage
        if self.hp <= 0:
            self.die()
        return actual_damage

    def heal(self, amount: float) -> float:
        if not self.is_alive:
            return 0.0
        actual_heal = min(max(0.0, amount), self.max_hp - self.hp)
        self.hp += actual_heal
        return actual_heal

    def die(self) -> None:
        self.is_alive = False
        self.hp = 0
        logger.info("%s has died at cultivation stage %s", self.name, self.cultivation.get_stage_name())

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "char_type": self.char_type.value,
            "age": self.age,
            "gender": self.gender,
            "stage": self.cultivation.stage,
            "sublevel": self.cultivation.sublevel,
            "progress": self.cultivation.progress,
            "path": self.cultivation.path,
            "talent": self.talent,
            "luck": self.luck,
            "region_id": self.region_id,
            "sect_id": self.sect_id,
            "hp": self.hp,
            "max_hp": self.max_hp,
            "qi": self.qi,
            "max_qi": self.max_qi,
            "is_alive": self.is_alive,
            "is_fated": self.is_fated,
            "tracked_by_player": self.tracked_by_player,
            "personality": [trait.value for trait in self.personality_traits],
            "goals": list(self.goals),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Character":
        char = cls(
            id=data.get("id"),
            name=data.get("name", "Unknown"),
            char_type=CharacterType(data.get("char_type", "npc")),
            age=data.get("age", 20),
            gender=data.get("gender", "M"),
            talent=data.get("talent", 30),
            luck=data.get("luck", 50),
            region_id=data.get("region_id", 1),
            sect_id=data.get("sect_id"),
            hp=data.get("hp", 100.0),
            max_hp=data.get("max_hp", 100.0),
            qi=data.get("qi", 0.0),
            max_qi=data.get("max_qi", 100.0),
            is_alive=data.get("is_alive", True),
            is_fated=data.get("is_fated", False),
            tracked_by_player=data.get("tracked_by_player", False),
        )
        char.cultivation = CultivationState(
            stage=data.get("stage", 1),
            sublevel=data.get("sublevel", 1),
            progress=data.get("progress", 0.0),
            path=data.get("path", "Sword"),
        )
        if "personality" in data:
            char.personality_traits = [PersonalityTrait(value) for value in data["personality"]]
        char.goals = list(data.get("goals", []))
        return char
