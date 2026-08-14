"""Core character and cultivation model for Heavenly Flow."""

from __future__ import annotations

import logging
import random
import copy
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional

from core.config import (
    ACTIVE_TECHNIQUE_SLOTS,
    BASE_CULTIVATION_PROGRESS_PER_TICK,
    CULTIVATION_FLOW_MAX,
    CULTIVATION_FLOW_MIN,
    CULTIVATION_PATHS,
    CULTIVATION_STAGES,
    CULTIVATION_SUBLEVELS,
    GAME_HOURS_PER_YEAR,
    LIFESPAN_BY_STAGE,
)
from core.ids import new_instance_id
from systems.power_budget import cultivation_stat_budget
from systems.techniques import Technique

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
    """Realm plus the persistent vessel/meridian/foundation state introduced in M3."""

    stage: int = 1
    sublevel: int = 1
    progress: float = 0.0
    path: str = "Sword"
    vessel: Dict[str, float] = field(default_factory=lambda: {
        "skin": 35.0, "sinew": 35.0, "bone": 35.0, "organs": 35.0, "marrow": 35.0,
    })
    meridians: Dict[str, Any] = field(default_factory=lambda: {
        "opened": [], "blocked": [], "strain_by_id": {}, "topology_id": "",
    })
    foundation: Dict[str, Any] = field(default_factory=lambda: {
        "stability": 30.0, "purity": 30.0, "coherence": 30.0, "grade": "unformed",
    })
    qi_pressure: float = 10.0
    impurities: Dict[str, float] = field(default_factory=dict)
    conditions: List[Dict[str, Any]] = field(default_factory=list)
    deviations: List[Dict[str, Any]] = field(default_factory=list)
    fatigue: float = 0.0
    breakthrough_plan: Dict[str, Any] = field(default_factory=dict)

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
        return self.progress >= 100.0 and not self.is_maximum_realm

    def add_progress(self, amount: float) -> float:
        old = self.progress
        self.progress = max(0.0, min(100.0, self.progress + amount))
        return self.progress - old

    def set_progress(self, value: float) -> None:
        self.progress = max(0.0, min(100.0, value))

    @property
    def vessel_readiness(self) -> float:
        values = [float(self.vessel.get(part, 0.0)) for part in ("skin", "sinew", "bone", "organs", "marrow")]
        return sum(values) / max(1, len(values))

    @property
    def meridian_coherence(self) -> float:
        opened = len(self.meridians.get("opened", []))
        strain = sum(float(value) for value in self.meridians.get("strain_by_id", {}).values())
        blocked = len(self.meridians.get("blocked", []))
        return max(0.0, min(100.0, opened * 14.0 + (20.0 if self.meridians.get("topology_id") else 0.0) - strain * 0.08 - blocked * 12.0))

    def clamp_internal_state(self) -> None:
        for part in ("skin", "sinew", "bone", "organs", "marrow"):
            self.vessel[part] = max(0.0, min(100.0, float(self.vessel.get(part, 0.0))))
        for key in ("stability", "purity", "coherence"):
            self.foundation[key] = max(0.0, min(100.0, float(self.foundation.get(key, 0.0))))
        self.qi_pressure = max(0.0, min(100.0, float(self.qi_pressure)))
        self.fatigue = max(0.0, min(100.0, float(self.fatigue)))

    def to_dict(self) -> Dict[str, Any]:
        return {
            "stage": self.stage, "sublevel": self.sublevel, "progress": self.progress, "path": self.path,
            "vessel": dict(self.vessel),
            "meridians": {
                "opened": list(self.meridians.get("opened", [])),
                "blocked": list(self.meridians.get("blocked", [])),
                "strain_by_id": dict(self.meridians.get("strain_by_id", {})),
                "topology_id": self.meridians.get("topology_id", ""),
            },
            "foundation": dict(self.foundation), "qi_pressure": self.qi_pressure,
            "impurities": dict(self.impurities),
            "conditions": [dict(row) for row in self.conditions],
            "deviations": [dict(row) for row in self.deviations],
            "fatigue": self.fatigue,
            "breakthrough_plan": dict(self.breakthrough_plan),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CultivationState":
        state = cls(
            stage=int(data.get("stage", 1)), sublevel=int(data.get("sublevel", 1)),
            progress=float(data.get("progress", 0.0)), path=data.get("path", "Sword"),
            vessel=dict(data.get("vessel", {})) or cls().vessel,
            meridians=dict(data.get("meridians", {})) or cls().meridians,
            foundation=dict(data.get("foundation", {})) or cls().foundation,
            qi_pressure=float(data.get("qi_pressure", 10.0)),
            impurities=dict(data.get("impurities", {})),
            conditions=[dict(row) for row in data.get("conditions", [])],
            deviations=[dict(row) for row in data.get("deviations", [])],
            fatigue=float(data.get("fatigue", 0.0)),
            breakthrough_plan=dict(data.get("breakthrough_plan", {})),
        )
        # Additive migration for saves made before a body part/field existed.
        defaults = cls()
        for key, value in defaults.vessel.items():
            state.vessel.setdefault(key, value)
        for key, value in defaults.meridians.items():
            state.meridians.setdefault(key, copy.deepcopy(value) if hasattr(value, "copy") else value)
        for key, value in defaults.foundation.items():
            state.foundation.setdefault(key, value)
        state.clamp_internal_state()
        return state

    def attempt_breakthrough(self) -> tuple[bool, str]:
        """Deterministic fallback. Normal gameplay uses CultivationSystem."""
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
    stable_id: str = field(default_factory=lambda: new_instance_id("actor"))
    name: str = ""
    char_type: CharacterType = CharacterType.NPC
    age: int = 20
    gender: str = "M"

    cultivation: CultivationState = field(default_factory=CultivationState)
    talent: int = 30
    luck: int = 50

    region_id: int = 1
    sect_id: Optional[int] = None
    current_place_id: Optional[int] = None

    hp: float = 100.0
    max_hp: float = 100.0
    qi: float = 0.0
    max_qi: float = 100.0
    is_alive: bool = True
    wounds: List[Dict[str, Any]] = field(default_factory=list)

    # Iteration 3 — one incarnation has a real clock and a recorded ending.
    age_hours: int = 0
    lifespan_bonus_years: float = 0.0
    death_cause: str = ""
    killer_id: Optional[int] = None
    death_tick: Optional[int] = None
    death_record: Dict[str, Any] = field(default_factory=dict)

    is_fated: bool = False
    tracked_by_player: bool = False

    personality_traits: List[PersonalityTrait] = field(default_factory=list)
    goals: List[str] = field(default_factory=list)

    # Iteration 2: techniques are simulation entities shared by Player and NPC.
    techniques: List[Technique] = field(default_factory=list)
    active_technique_ids: List[str] = field(default_factory=list)
    combat_policy: Dict[str, Any] = field(default_factory=lambda: {
        "policy": "method_flow", "opener": "", "reaction": "", "movement": "", "core": [],
    })

    cultivation_flow: float = 1.0
    last_cultivation_gain: float = 0.0

    def __post_init__(self) -> None:
        self.talent = max(1, min(100, int(self.talent)))
        self.luck = max(1, min(100, int(self.luck)))
        if self.cultivation.path not in CULTIVATION_PATHS:
            self.cultivation.path = CULTIVATION_PATHS[0]

        # Accept legacy dict techniques when loading older saves/tests.
        normalized: List[Technique] = []
        for technique in self.techniques:
            if isinstance(technique, Technique):
                normalized.append(technique)
            elif isinstance(technique, dict):
                normalized.append(
                    Technique.from_dict(technique)
                    if "technique_id" in technique
                    else Technique.from_legacy_dict(technique)
                )
        self.techniques = normalized
        self._normalize_active_techniques()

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

    # ------------------------------------------------------------------
    # Life cycle
    # ------------------------------------------------------------------
    @property
    def exact_age(self) -> float:
        return float(self.age) + self.age_hours / float(GAME_HOURS_PER_YEAR)

    @property
    def lifespan_years(self) -> float:
        base = float(LIFESPAN_BY_STAGE.get(self.cultivation.stage, 82))
        # Each sublevel slightly stabilizes the body even before a major realm.
        return base + max(0, self.cultivation.sublevel - 1) * 1.5 + self.lifespan_bonus_years

    @property
    def years_remaining(self) -> float:
        return max(0.0, self.lifespan_years - self.exact_age)

    def age_tick(self, hours: int = 1) -> bool:
        """Advance biological age; return True when natural lifespan is exhausted."""
        if not self.is_alive:
            return False
        elapsed = max(0, int(hours))
        self.age_hours += elapsed
        active_wounds = []
        for wound in self.wounds:
            updated = dict(wound)
            updated["remaining_ticks"] = max(0, int(updated.get("remaining_ticks", 0)) - elapsed)
            if updated["remaining_ticks"] > 0:
                active_wounds.append(updated)
        self.wounds = active_wounds
        while self.age_hours >= GAME_HOURS_PER_YEAR:
            self.age += 1
            self.age_hours -= GAME_HOURS_PER_YEAR
        return self.exact_age >= self.lifespan_years

    def build_death_record(self, cause: str, tick: int = 0, killer_id: Optional[int] = None) -> Dict[str, Any]:
        return {
            "character_id": self.id,
            "name": self.name,
            "age": round(self.exact_age, 1),
            "realm": self.cultivation.get_stage_name(),
            "stage": self.cultivation.stage,
            "sublevel": self.cultivation.sublevel,
            "cause": cause,
            "killer_id": killer_id,
            "tick": int(tick),
            "techniques": [tech.name for tech in self.techniques[:5]],
        }

    # ------------------------------------------------------------------
    # Technique model
    # ------------------------------------------------------------------
    def add_technique(self, technique: Technique | Dict[str, Any], auto_activate: bool = True) -> Technique:
        if not isinstance(technique, Technique):
            technique = (
                Technique.from_dict(technique)
                if "technique_id" in technique
                else Technique.from_legacy_dict(technique)
            )
        existing = self.get_technique(technique.technique_id) or self.get_technique_by_name(technique.name)
        if existing:
            return existing
        self.techniques.append(technique)
        if auto_activate and len(self.active_technique_ids) < ACTIVE_TECHNIQUE_SLOTS:
            self.activate_technique(technique.technique_id)
        logger.debug("%s learned technique: %s", self.name, technique.name)
        return technique

    def has_technique(self, technique_name: str) -> bool:
        return self.get_technique_by_name(technique_name) is not None

    def get_technique(self, technique_id: str) -> Optional[Technique]:
        return next((tech for tech in self.techniques if tech.technique_id == technique_id), None)

    def get_technique_by_name(self, name: str) -> Optional[Technique]:
        return next((tech for tech in self.techniques if tech.name == name), None)

    def _normalize_active_techniques(self) -> None:
        valid_ids = {tech.technique_id for tech in self.techniques}
        self.active_technique_ids = [
            tech_id for tech_id in self.active_technique_ids if tech_id in valid_ids
        ][:ACTIVE_TECHNIQUE_SLOTS]
        active_set = set(self.active_technique_ids)
        for tech in self.techniques:
            tech.active = tech.technique_id in active_set

    def activate_technique(self, technique_id: str) -> tuple[bool, str]:
        technique = self.get_technique(technique_id)
        if not technique:
            return False, "Technique is unknown."
        if technique_id in self.active_technique_ids:
            return True, f"{technique.name} is already active."
        if len(self.active_technique_ids) >= ACTIVE_TECHNIQUE_SLOTS:
            return False, f"All {ACTIVE_TECHNIQUE_SLOTS} active technique slots are occupied."
        self.active_technique_ids.append(technique_id)
        technique.active = True
        return True, f"Activated {technique.name}."

    def deactivate_technique(self, technique_id: str) -> tuple[bool, str]:
        technique = self.get_technique(technique_id)
        if not technique or technique_id not in self.active_technique_ids:
            return False, "Technique is not active."
        self.active_technique_ids.remove(technique_id)
        technique.active = False
        return True, f"Deactivated {technique.name}."

    def get_active_techniques(self) -> List[Technique]:
        active = []
        for technique_id in self.active_technique_ids:
            technique = self.get_technique(technique_id)
            if technique:
                active.append(technique)
        return active

    def _technique_path_factor(self, technique: Technique) -> float:
        return 1.0 if self.cultivation.path in technique.paths else 0.68

    def _technique_build_factor(self, technique: Technique) -> float:
        """Small systemic synergy/conflict modifier between active techniques."""
        active_elements = {row.element for row in self.get_active_techniques() if row.technique_id != technique.technique_id}
        factor = self._technique_path_factor(technique)
        if technique.synergy_element and technique.synergy_element in active_elements:
            factor *= 1.12
        if technique.conflict_element and technique.conflict_element in active_elements:
            factor *= 0.82
        return factor

    def get_active_technique_multiplier(self) -> float:
        bonus = 0.0
        for technique in self.get_active_techniques():
            bonus += (
                (technique.cultivation_bonus + technique.growth_bonus("cultivation_bonus"))
                * technique.mastery_factor
                * self._technique_build_factor(technique)
            )
        # A three-slot early build matters, but must not trivialize cultivation pacing.
        return min(1.85, 1.0 + bonus)

    def get_active_technique_combat_modifiers(self) -> Dict[str, float]:
        modifiers = {"attack": 0.0, "defense": 0.0, "speed": 0.0, "qi_efficiency": 0.0}
        for technique in self.get_active_techniques():
            factor = technique.mastery_factor * self._technique_build_factor(technique)
            modifiers["attack"] += (technique.attack_bonus + technique.growth_bonus("attack_bonus")) * factor
            modifiers["defense"] += (technique.defense_bonus + technique.growth_bonus("defense_bonus")) * factor
            modifiers["speed"] += (technique.speed_bonus + technique.growth_bonus("speed_bonus")) * factor
            modifiers["qi_efficiency"] += (technique.qi_efficiency + technique.growth_bonus("qi_efficiency")) * factor
        return {key: min(0.85, value) for key, value in modifiers.items()}

    def practice_active_techniques(
        self, amount: float, tick: int = 0, reason: str = "use",
        technique_definition_ids: Optional[set[str]] = None,
    ) -> List[Technique]:
        leveled: List[Technique] = []
        if amount <= 0:
            return leveled
        for technique in self.get_active_techniques():
            if technique_definition_ids is not None and technique.definition_id not in technique_definition_ids:
                continue
            if technique.practice(amount, tick=tick, reason=reason):
                leveled.append(technique)
        return leveled

    # ------------------------------------------------------------------
    # Cultivation / combat state
    # ------------------------------------------------------------------
    @property
    def cultivation_speed_multiplier(self) -> float:
        return 0.65 + (self.talent / 100.0) * 0.70

    def _update_cultivation_flow(self) -> float:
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
        technique_multiplier: Optional[float] = None,
        bonuses: float = 0.0,
        penalties: float = 0.0,
        current_tick: int = 0,
    ) -> float:
        if not self.is_alive or self.cultivation.progress >= 100.0:
            self.last_cultivation_gain = 0.0
            return 0.0

        if technique_multiplier is None:
            technique_multiplier = self.get_active_technique_multiplier()
        flow = self._update_cultivation_flow()
        talent_factor = self.cultivation_speed_multiplier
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

        # Cultivation is not free combat-school training. Only one technique
        # with an actual cultivation component receives slow background use;
        # battle forms advance only when their move appears in a combat log.
        if actual_progress > 0:
            practice_target = next(
                (row for row in self.get_active_techniques() if row.cultivation_bonus > 0),
                None,
            )
            if practice_target:
                practice_target.practice(actual_progress * 0.20, tick=current_tick, reason="cultivation")
        return actual_progress

    def get_base_combat_stats(self) -> Dict[str, float]:
        budget = cultivation_stat_budget(
            self.cultivation.stage,
            self.cultivation.sublevel,
            self.talent,
            self.luck,
            self.cultivation.path,
        )
        technique_mods = self.get_active_technique_combat_modifiers()
        return {
            "attack": budget["attack"] * (1.0 + technique_mods["attack"]),
            "defense": budget["defense"] * (1.0 + technique_mods["defense"]),
            "speed": budget["speed"] * (1.0 + technique_mods["speed"]),
            "hp": self.max_hp,
            "qi": self.max_qi,
            "crit_chance": min(0.32, 0.06 + self.luck / 1000.0),
            "crit_damage": 1.7,
        }

    def get_body_stat(self) -> float:
        return cultivation_stat_budget(
            self.cultivation.stage,
            self.cultivation.sublevel,
            self.talent,
            self.luck,
            self.cultivation.path,
        )["body"]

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

    def die(self, cause: str = "unknown", tick: int = 0, killer_id: Optional[int] = None) -> None:
        if not self.is_alive:
            return
        self.is_alive = False
        self.hp = 0.0
        self.death_cause = cause
        self.killer_id = killer_id
        self.death_tick = int(tick)
        self.death_record = self.build_death_record(cause, tick=tick, killer_id=killer_id)
        logger.info("%s died at %s: %s", self.name, self.cultivation.get_stage_name(), cause)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "stable_id": self.stable_id,
            "name": self.name,
            "char_type": self.char_type.value,
            "age": self.age,
            "gender": self.gender,
            "stage": self.cultivation.stage,
            "sublevel": self.cultivation.sublevel,
            "progress": self.cultivation.progress,
            "path": self.cultivation.path,
            "cultivation_state": self.cultivation.to_dict(),
            "talent": self.talent,
            "luck": self.luck,
            "region_id": self.region_id,
            "sect_id": self.sect_id,
            "current_place_id": self.current_place_id,
            "hp": self.hp,
            "max_hp": self.max_hp,
            "qi": self.qi,
            "max_qi": self.max_qi,
            "is_alive": self.is_alive,
            "wounds": [dict(row) for row in self.wounds],
            "age_hours": self.age_hours,
            "lifespan_bonus_years": self.lifespan_bonus_years,
            "death_cause": self.death_cause,
            "killer_id": self.killer_id,
            "death_tick": self.death_tick,
            "death_record": dict(self.death_record),
            "is_fated": self.is_fated,
            "tracked_by_player": self.tracked_by_player,
            "personality": [trait.value for trait in self.personality_traits],
            "goals": list(self.goals),
            "techniques": [technique.to_dict() for technique in self.techniques],
            "active_technique_ids": list(self.active_technique_ids),
            "combat_policy": copy.deepcopy(self.combat_policy),
            "cultivation_flow": self.cultivation_flow,
            "last_cultivation_gain": self.last_cultivation_gain,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Character":
        char = cls(
            id=data.get("id"),
            stable_id=data.get("stable_id") or new_instance_id("actor"),
            name=data.get("name", "Unknown"),
            char_type=CharacterType(data.get("char_type", "npc")),
            age=data.get("age", 20),
            gender=data.get("gender", "M"),
            talent=data.get("talent", 30),
            luck=data.get("luck", 50),
            region_id=data.get("region_id", 1),
            sect_id=data.get("sect_id"),
            current_place_id=data.get("current_place_id"),
            hp=data.get("hp", 100.0),
            max_hp=data.get("max_hp", 100.0),
            qi=data.get("qi", 0.0),
            max_qi=data.get("max_qi", 100.0),
            is_alive=data.get("is_alive", True),
            wounds=[dict(row) for row in data.get("wounds", [])],
            age_hours=data.get("age_hours", 0),
            lifespan_bonus_years=data.get("lifespan_bonus_years", 0.0),
            death_cause=data.get("death_cause", ""),
            killer_id=data.get("killer_id"),
            death_tick=data.get("death_tick"),
            death_record=dict(data.get("death_record", {}) or {}),
            is_fated=data.get("is_fated", False),
            tracked_by_player=data.get("tracked_by_player", False),
            techniques=[
                Technique.from_dict(row) if "technique_id" in row else Technique.from_legacy_dict(row)
                for row in data.get("techniques", [])
            ],
            active_technique_ids=list(data.get("active_technique_ids", [])),
            combat_policy=copy.deepcopy(data.get("combat_policy", {})) or {
                "policy": "method_flow", "opener": "", "reaction": "", "movement": "", "core": [],
            },
            cultivation_flow=float(data.get("cultivation_flow", 1.0)),
            last_cultivation_gain=float(data.get("last_cultivation_gain", 0.0)),
        )
        cultivation_payload = dict(data.get("cultivation_state", {}) or {})
        if not cultivation_payload:
            cultivation_payload = {
                "stage": data.get("stage", 1), "sublevel": data.get("sublevel", 1),
                "progress": data.get("progress", 0.0), "path": data.get("path", "Sword"),
            }
        char.cultivation = CultivationState.from_dict(cultivation_payload)
        if "personality" in data:
            char.personality_traits = [PersonalityTrait(value) for value in data["personality"]]
        char.goals = list(data.get("goals", []))
        char._normalize_active_techniques()
        return char
