"""
Cultivation System for Heavenly Flow.
Handles cultivation speed and manual breakthroughs.
"""

from __future__ import annotations

import random
from typing import Any, Dict, TYPE_CHECKING

from core.config import BASE_CULTIVATION_PROGRESS_PER_TICK, CULTIVATION_STAGES, CULTIVATION_SUBLEVELS

if TYPE_CHECKING:
    from characters.character import Character


class CultivationSystem:
    """Single source of truth for breakthrough resolution."""

    def __init__(self):
        self.path_bonuses = {
            "Sword": {"attack": 1.2, "defense": 0.9, "speed": 1.0},
            "Body": {"attack": 1.0, "defense": 1.3, "speed": 0.9},
            "Soul": {"attack": 1.1, "defense": 0.8, "speed": 1.1},
        }
        self.base_progress_per_sublevel = 100.0
        self.breakthrough_chances = {
            1: 0.95,
            2: 0.85,
            3: 0.70,
            4: 0.55,
            5: 0.40,
        }

    def calculate_cultivation_speed(
        self,
        character: "Character",
        qi_density: int = 5,
        technique_multiplier: float = 1.0,
        bonuses: float = 0.0,
        penalties: float = 0.0,
    ) -> float:
        talent_modifier = character.cultivation_speed_multiplier
        qi_modifier = max(0.45, 0.72 + 0.056 * qi_density)
        path_modifier = self.get_path_speed_bonus(character.cultivation.path)
        realm_modifier = 1.0 / (
            1.0
            + (character.cultivation.stage - 1) * 0.32
            + (character.cultivation.sublevel - 1) * 0.035
        )
        flow_modifier = float(getattr(character, "cultivation_flow", 1.0))
        net_modifier = max(0.0, 1.0 + bonuses - penalties)
        return (
            BASE_CULTIVATION_PROGRESS_PER_TICK
            * talent_modifier
            * technique_multiplier
            * qi_modifier
            * path_modifier
            * realm_modifier
            * flow_modifier
            * net_modifier
        )

    def get_path_speed_bonus(self, path: str) -> float:
        return self.path_bonuses.get(path, {}).get("speed", 1.0)

    def get_breakthrough_chance(
        self,
        character: "Character",
        items_bonus: float = 0.0,
    ) -> float:
        """Return the final success probability for the next manual breakthrough."""
        if not character.cultivation.can_breakthrough():
            return 0.0

        stage = character.cultivation.stage
        base_chance = self.breakthrough_chances.get(stage, 0.30)

        # Advancing within a realm is intentionally easier than crossing into a new realm.
        if character.cultivation.sublevel < CULTIVATION_SUBLEVELS:
            base_chance = min(0.98, base_chance + 0.08)

        talent_bonus = (character.talent / 100.0) * 0.15
        character_bonus = float(getattr(character, "breakthrough_chance_bonus", 0.0))
        return max(0.05, min(0.95, base_chance + talent_bonus + items_bonus + character_bonus))

    def attempt_breakthrough(
        self,
        character: "Character",
        use_items: bool = False,
        items_bonus: float = 0.0,
    ) -> tuple[bool, str]:
        if not character.is_alive:
            return False, "Cannot breakthrough: character is dead"
        if not character.cultivation.can_breakthrough():
            return False, "Not ready for breakthrough"

        item_bonus = items_bonus if use_items else 0.0
        total_chance = self.get_breakthrough_chance(character, item_bonus)
        roll = random.random()

        if roll < total_chance:
            return self._apply_successful_breakthrough(character)
        return self._apply_failed_breakthrough(character, roll, total_chance)

    def _apply_successful_breakthrough(self, character: "Character") -> tuple[bool, str]:
        cult = character.cultivation

        if cult.sublevel < CULTIVATION_SUBLEVELS:
            cult.sublevel += 1
            cult.progress = 0.0
            return True, f"Breakthrough successful! Reached {cult.get_stage_name()} Level {cult.sublevel}."

        if cult.stage < len(CULTIVATION_STAGES):
            old_stage = cult.get_stage_name()
            cult.stage += 1
            cult.sublevel = 1
            cult.progress = 0.0
            character.heal(character.max_hp)
            return True, f"Major Breakthrough! Advanced from {old_stage} to {cult.get_stage_name()}!"

        return False, "Already at maximum cultivation realm"

    def _apply_failed_breakthrough(
        self,
        character: "Character",
        roll: float,
        total_chance: float,
    ) -> tuple[bool, str]:
        cult = character.cultivation
        fail_margin = roll - total_chance

        if fail_margin > 0.45:
            cult.add_progress(-30.0)
            character.take_damage(character.max_hp * 0.30)
            return False, "Critical failure! Lost 30% progress and suffered heavy meridian damage."

        if fail_margin > 0.18:
            if cult.sublevel > 1:
                cult.sublevel -= 1
                cult.progress = 50.0
                return False, f"Heavy failure! Cultivation fell back to {cult.get_stage_name()} Level {cult.sublevel}."
            cult.add_progress(-40.0)
            return False, "Heavy failure! Lost 40% progress."

        cult.add_progress(-15.0)
        return False, "Breakthrough failed. Lost 15% progress."

    def can_reach_next_stage(self, character: "Character") -> bool:
        return character.cultivation.stage < len(CULTIVATION_STAGES)

    def get_requirements_for_next(self, character: "Character") -> Dict[str, Any]:
        cult = character.cultivation
        if cult.is_maximum_realm:
            return {"type": "maxed", "message": "Maximum cultivation reached"}

        major = cult.sublevel >= CULTIVATION_SUBLEVELS
        return {
            "type": "stage" if major else "sublevel",
            "progress_needed": max(0.0, 100.0 - cult.progress),
            "requirements": [
                "Reach 100% progress",
                *( ["Prepare a breakthrough resource if available"] if major else [] ),
            ],
            "next": cult.get_next_stage_name(),
            "success_chance": self.get_breakthrough_chance(character),
        }

    def estimate_time_to_breakthrough(self, character: "Character", qi_density: int = 5) -> int:
        if not character.is_alive:
            return -1
        progress_needed = 100.0 - character.cultivation.progress
        if progress_needed <= 0:
            return 0
        speed = self.calculate_cultivation_speed(character, qi_density=qi_density)
        if speed <= 0:
            return float("inf")
        return int(progress_needed / speed) + 1
