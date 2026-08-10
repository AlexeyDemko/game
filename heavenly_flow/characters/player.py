"""
Player character for Heavenly Flow.
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

from .character import Character, CharacterType
from systems.items import Inventory, Item, ItemType

logger = logging.getLogger(__name__)


class Player(Character):
    """Player-controlled cultivator with inventory, techniques and meta progression."""

    def __init__(self, name: str = "Cultivator", **kwargs):
        super().__init__(name=name, char_type=CharacterType.PLAYER, **kwargs)

        self.tracked_npcs: List[int] = []
        self.active_quests: List[Dict[str, Any]] = []
        self.inventory = Inventory(max_slots=50)
        self.techniques: List[Dict[str, Any]] = []

        self.dao_points = 0
        self.rebirth_count = 0

        self.time_speed = "x1"
        self.auto_cultivate = True

        # Rebirth/temporary modifiers. Engine bonuses can modify these directly.
        self.cultivation_speed_bonus = 0.0
        self.breakthrough_chance_bonus = 0.0

    def add_tracked_npc(self, npc_id: int) -> bool:
        from core.config import MAX_TRACKED_NPCS

        if npc_id in self.tracked_npcs or len(self.tracked_npcs) >= MAX_TRACKED_NPCS:
            return False
        self.tracked_npcs.append(npc_id)
        return True

    def remove_tracked_npc(self, npc_id: int) -> bool:
        if npc_id not in self.tracked_npcs:
            return False
        self.tracked_npcs.remove(npc_id)
        return True

    def add_technique(self, technique: Dict[str, Any]) -> None:
        self.techniques.append(technique)
        logger.info("%s learned technique: %s", self.name, technique.get("name", "Unknown"))

    def has_technique(self, technique_name: str) -> bool:
        return any(technique.get("name") == technique_name for technique in self.techniques)

    def get_active_technique_multiplier(self) -> float:
        if not self.techniques:
            return 1.0
        return float(self.techniques[0].get("multiplier", 1.0))

    def add_item(self, item: Item | Dict[str, Any]) -> bool:
        """Single compatibility entry point for all player item rewards."""
        typed_item = item if isinstance(item, Item) else Item.from_dict(item)
        added = self.inventory.add_item(typed_item)
        if added:
            logger.info("%s obtained: %s", self.name, typed_item)
        else:
            logger.warning("%s could not obtain %s: inventory full", self.name, typed_item.name)
        return added

    def remove_item(self, item_name: str, quantity: int = 1) -> bool:
        return self.inventory.remove_item(item_name, quantity) is not None

    def has_item(self, item_name: str, quantity: int = 1) -> bool:
        return self.inventory.has_item(item_name, quantity)

    def use_item(self, item_name: str) -> Optional[Item]:
        """
        Use an immediately consumable item.

        Breakthrough pills are intentionally not consumed here: the best suitable
        pill is consumed automatically only when a breakthrough is actually attempted.
        """
        item = self.inventory.get_item(item_name)
        if item is None or not item.can_use_at_stage(self.cultivation.stage):
            return None

        if item.item_type == ItemType.CULTIVATION_PILL:
            removed = self.inventory.remove_item(item.name, 1)
            if removed:
                self.cultivation.add_progress(item.effect_value)
            return removed

        if item.item_type == ItemType.TECHNIQUE:
            removed = self.inventory.remove_item(item.name, 1)
            if removed:
                self.add_technique({
                    "name": item.name,
                    "multiplier": 1.0 + item.effect_value,
                    "tier": max(1, item.rarity.rank + 1),
                    "origin": item.origin,
                })
            return removed

        return None

    def attempt_breakthrough(self, cultivation_system, use_items: bool = True) -> tuple[bool, str]:
        """Attempt a breakthrough through the shared CultivationSystem."""
        if not self.cultivation.can_breakthrough():
            return False, "Not ready for breakthrough"

        pill = self.inventory.get_best_breakthrough_item(self.cultivation.stage) if use_items else None
        item_bonus = pill.effect_value if pill else 0.0

        success, message = cultivation_system.attempt_breakthrough(
            self,
            use_items=pill is not None,
            items_bonus=item_bonus,
        )

        # A pill is preparation for the attempt, so it is spent on success or failure.
        if pill is not None:
            self.inventory.remove_item(pill.name, 1)
            message += f" Used {pill.name} (+{pill.effect_value * 100:.0f}%)."

        return success, message

    def cultivate_tick(self, qi_density: int = 5) -> float:
        if not self.auto_cultivate:
            return 0.0

        return self.cultivate(
            qi_density=qi_density,
            technique_multiplier=self.get_active_technique_multiplier(),
            bonuses=self.cultivation_speed_bonus,
        )

    def set_time_speed(self, speed: str) -> bool:
        from core.config import TIME_SPEEDS

        if speed not in TIME_SPEEDS:
            return False
        self.time_speed = speed
        return True

    def add_dao_points(self, amount: int) -> None:
        self.dao_points += max(0, int(amount))

    def spend_dao_points(self, amount: int) -> bool:
        amount = max(0, int(amount))
        if self.dao_points < amount:
            return False
        self.dao_points -= amount
        return True

    def record_rebirth(self) -> None:
        self.rebirth_count += 1

    def to_dict(self) -> Dict[str, Any]:
        data = super().to_dict()
        data.update({
            "tracked_npcs": list(self.tracked_npcs),
            "dao_points": self.dao_points,
            "rebirth_count": self.rebirth_count,
            "time_speed": self.time_speed,
            "auto_cultivate": self.auto_cultivate,
            "techniques": list(self.techniques),
            "inventory": self.inventory.to_list(),
            "cultivation_speed_bonus": self.cultivation_speed_bonus,
            "breakthrough_chance_bonus": self.breakthrough_chance_bonus,
        })
        return data
