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

from core.config import (
    BASE_CULTIVATION_PROGRESS_PER_TICK,
    CULTIVATION_FLOW_MAX,
    CULTIVATION_FLOW_MIN,
    CULTIVATION_PATHS,
    CULTIVATION_STAGES,
    CULTIVATION_SUBLEVELS,
)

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

    # Cultivation flow is a slowly drifting efficiency state. It creates organic
    # pacing without turning normal hourly cultivation into random setbacks.
    cultivation_flow: float = 1.0
    last_cultivation_gain: float = 0.0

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
        """Talent matters strongly, but no longer makes early realms race by."""
        return 0.65 + (self.talent / 100.0) * 0.70

    def _update_cultivation_flow(self) -> float:
        """
        Drift smoothly around equilibrium. This changes the *rate* of normal
        cultivation, while actual progress loss remains the job of meaningful
        events such as qi deviation, injuries and failed breakthroughs.
        """
        luck_bias = (self.luck - 50) / 1000.0
        equilibrium = 1.0 + luck_bias
        mean_reversion = (equilibrium - self.cultivation_flow) * 0.075
        noise = random.uniform(-0.014, 0.014)
        self.cultivation_flow += mean_reversion + noise
        self.cultivation_flow = max(CULTIVATION_FLOW_MIN, min(CULTIVATION_FLOW_MAX, self.cultivation_flow))
        return self.cultivation_flow

    @property
    def cultivation_flow_state(self) -> str:
        if self.cultivation_flow >= 1.13:
            return "Resonant"
        if self.cultivation_flow >= 1.04:
            return "Harmonious"
        if self.cultivation_flow <= 0.87:
            return "Turbulent"
        if self.cultivation_flow <= 0.96:
            return "Uneven"
        return "Steady"

    def cultivate(
        self,
        qi_density: int = 5,
        technique_multiplier: float = 1.0,
        bonuses: float = 0.0,
        penalties: float = 0.0,
    ) -> float:
        if not self.is_alive or self.cultivation.progress >= 100.0:
            self.last_cultivation_gain = 0.0
            return 0.0

        flow = self._update_cultivation_flow()
        talent_factor = self.cultivation_speed_multiplier
        # Qi density is deliberately compressed. A rich region should matter,
        # but moving from Qi 5 to Qi 9 must not double the entire game's pace.
        qi_factor = max(0.45, 0.72 + 0.056 * qi_density)
        realm_factor = 1.0 / (
            1.0
            + (self.cultivation.stage - 1) * 0.32
            + (self.cultivation.sublevel - 1) * 0.035
        )
        path_factor = {"Sword": 1.0, "Body": 0.9, "Soul": 1.1}.get(self.cultivation.path, 1.0)
        net_modifier = max(0.0, 1.0 + bonuses - penalties)
        requested_progress = (
            BASE_CULTIVATION_PROGRESS_PER_TICK
            * talent_factor
            * technique_multiplier
            * qi_factor
            * realm_factor
            * path_factor
            * flow
            * net_modifier
        )
        actual_progress = self.cultivation.add_progress(requested_progress)
        self.last_cultivation_gain = actual_progress

        self.qi = min(self.max_qi, self.qi + max(0.0, actual_progress) * 3.0)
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
            "cultivation_flow": self.cultivation_flow,
            "last_cultivation_gain": self.last_cultivation_gain,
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
            cultivation_flow=float(data.get("cultivation_flow", 1.0)),
            last_cultivation_gain=float(data.get("last_cultivation_gain", 0.0)),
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
