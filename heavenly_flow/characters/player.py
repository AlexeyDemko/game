"""Player character for Heavenly Flow."""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

from core.config import ACTIVE_TECHNIQUE_SLOTS, PLAYER_INVENTORY_SLOTS
from systems.items import Inventory, Item, ItemType
from systems.techniques import Technique
from systems.cultivation_methods import CultivationMethod
from systems.power_budget import cultivation_stat_budget

from .character import Character, CharacterType

logger = logging.getLogger(__name__)


class Player(Character):
    """Player-controlled cultivator with inventory, equipment and meta progression."""

    EQUIPMENT_SLOTS = ("weapon", "armor", "artifact_1", "artifact_2")

    def __init__(self, name: str = "Cultivator", **kwargs):
        super().__init__(name=name, char_type=CharacterType.PLAYER, **kwargs)

        self.tracked_npcs: List[int] = []
        self.active_quests: List[Dict[str, Any]] = []
        self.inventory = Inventory(max_slots=PLAYER_INVENTORY_SLOTS)

        self.equipment: Dict[str, Optional[Item]] = {
            "weapon": None,
            "armor": None,
            "artifact_1": None,
            "artifact_2": None,
        }

        self.dao_points = 0
        self.rebirth_count = 0
        self.time_speed = "x1"
        self.auto_cultivate = True
        self.activity = "cultivate"
        self.archived_npc_ids: List[int] = []
        self.life_stats: Dict[str, int] = {
            "battles": 0, "victories": 0, "cultivator_kills": 0,
            "beast_kills": 0, "rare_treasures": 0, "breakthroughs": 0,
        }

        self.cultivation_speed_bonus = 0.0
        self.breakthrough_chance_bonus = 0.0
        self.defense_bonus = 0.0
        self.sword_damage_bonus = 0.0
        self.treasure_find_bonus = 0.0
        self.has_qi_vision = False
        self.death_escape_charges = 0
        self.cultivation_method: Optional[CultivationMethod] = None
        self.debug_immortal = False
        # Progressive disclosure is gameplay state, not a presentation-only
        # toggle. Later save work will persist this same dictionary.
        self.feature_unlocks: Dict[str, bool] = {
            "method_intro": True,
            "session_planner": False,
            "cultivation_anatomy": False,
            "combat_stance": False,
            "economy_provenance": False,
            "breakthrough_dossier": False,
            "crafting": False,
        }

    def die(self, cause: str = "unknown", tick: int = 0, killer_id: Optional[int] = None) -> None:
        """Honor the engine's developer immortality across every damage path."""
        if self.debug_immortal:
            self.is_alive = True
            self.hp = max(1.0, self.max_hp * 0.05)
            return
        super().die(cause=cause, tick=tick, killer_id=killer_id)

    # ------------------------------------------------------------------
    # Observation / inventory
    # ------------------------------------------------------------------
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

    def add_item(self, item: Item | Dict[str, Any]) -> bool:
        """Single typed entry point for every player reward.

        Ordinary loot is DEBUG-level information. The Chronicle is populated by
        the event that caused the acquisition, not by duplicate console INFO spam.
        """
        typed_item = item if isinstance(item, Item) else Item.from_dict(item)
        added = self.inventory.add_item(typed_item)
        if added:
            logger.debug("%s obtained: %s", self.name, typed_item)
        else:
            logger.warning("%s could not obtain %s: inventory full", self.name, typed_item.name)
        return added

    def remove_item(self, item_name: str, quantity: int = 1) -> bool:
        return self.inventory.remove_item(item_name, quantity) is not None

    def has_item(self, item_name: str, quantity: int = 1) -> bool:
        return self.inventory.has_item(item_name, quantity)

    def use_item(self, item_name: str) -> Optional[Item]:
        """Consume a pill or study a technique manual."""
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
            if not removed:
                return None

            payload = removed.metadata.get("technique") if removed.metadata else None
            if payload:
                technique = Technique.from_dict(payload)
            else:
                # Compatibility for Iteration-1/manual test items.
                technique = Technique.from_legacy_dict({
                    "name": removed.name.replace(" — Jade Manual", ""),
                    "multiplier": 1.0 + max(0.01, removed.effect_value),
                    "tier": max(1, removed.rarity.rank + 1),
                    "origin": removed.origin,
                    "path": self.cultivation.path,
                })
            self.add_technique(technique, auto_activate=True)
            return removed

        return None

    # ------------------------------------------------------------------
    # Equipment
    # ------------------------------------------------------------------
    def _equipment_slot_for_item(self, item: Item) -> Optional[str]:
        if item.item_type == ItemType.WEAPON:
            return "weapon"
        if item.item_type == ItemType.ARMOR:
            return "armor"
        if item.item_type == ItemType.ARTIFACT:
            if self.equipment["artifact_1"] is None:
                return "artifact_1"
            if self.equipment["artifact_2"] is None:
                return "artifact_2"
        return None

    def equip_item(self, item_name: str) -> tuple[bool, str]:
        item = self.inventory.get_item(item_name)
        if item is None:
            return False, "Item is not in inventory."
        if not item.can_use_at_stage(self.cultivation.stage):
            return False, f"Requires cultivation stage {item.stage_requirement}."
        if item.item_type not in {ItemType.WEAPON, ItemType.ARMOR, ItemType.ARTIFACT}:
            return False, "This item cannot be equipped."

        if item.item_type == ItemType.WEAPON and self.equipment["weapon"] is not None:
            return False, "Weapon slot is occupied. Unequip the current weapon first."
        if item.item_type == ItemType.ARMOR and self.equipment["armor"] is not None:
            return False, "Armor slot is occupied. Unequip the current armor first."

        slot = self._equipment_slot_for_item(item)
        if slot is None:
            return False, "No compatible equipment slot is free."

        removed = self.inventory.remove_item(item_name, 1)
        if removed is None:
            return False, "Failed to remove item from inventory."
        removed.quantity = 1
        self.equipment[slot] = removed
        return True, f"Equipped {removed.name}."

    def unequip_item(self, slot: str) -> tuple[bool, str]:
        if slot not in self.EQUIPMENT_SLOTS:
            return False, "Unknown equipment slot."
        item = self.equipment.get(slot)
        if item is None:
            return False, "Equipment slot is empty."
        if not self.inventory.add_item(item):
            return False, "Inventory is full."
        self.equipment[slot] = None
        return True, f"Unequipped {item.name}."

    # ------------------------------------------------------------------
    # Transparent derived build stats
    # ------------------------------------------------------------------
    def get_derived_stats(self) -> Dict[str, float]:
        path = self.cultivation.path
        budget = cultivation_stat_budget(
            self.cultivation.stage,
            self.cultivation.sublevel,
            self.talent,
            self.luck,
            path,
        )
        base_attack = budget["attack"]
        base_defense = budget["defense"] * (1.0 + self.defense_bonus)
        base_speed = budget["speed"]

        technique_mods = self.get_active_technique_combat_modifiers()
        technique_attack = base_attack * technique_mods["attack"]
        technique_defense = base_defense * technique_mods["defense"]
        technique_speed = base_speed * technique_mods["speed"]

        weapon = self.equipment.get("weapon")
        armor = self.equipment.get("armor")
        artifacts = [
            item for key, item in self.equipment.items()
            if key.startswith("artifact_") and item is not None
        ]

        weapon_power = float(weapon.effect_value) if weapon else 0.0
        armor_power = float(armor.effect_value) if armor else 0.0
        fortune_resonance = sum(float(item.effect_value) for item in artifacts)

        attack = base_attack + technique_attack
        if path == "Sword":
            attack *= 1.0 + self.sword_damage_bonus
        attack += weapon_power
        defense = base_defense + technique_defense + armor_power
        speed = base_speed + technique_speed

        body = budget["body"]
        soul = budget["soul"]
        perception = 15.0 + self.talent * 0.35 + self.luck * 0.18 + fortune_resonance * 30.0
        treasure_sense = self.luck + self.treasure_find_bonus * 100.0 + fortune_resonance * 100.0
        cultivation_efficiency = (
            self.get_active_technique_multiplier()
            * (self.cultivation_method.cultivation_multiplier if self.cultivation_method else 1.0)
            * (1.0 + self.cultivation_speed_bonus)
            * self.cultivation_flow
        )

        return {
            "attack": round(attack, 1),
            "attack_base": round(base_attack, 1),
            "attack_technique": round(technique_attack, 1),
            "attack_equipment": round(weapon_power, 1),
            "defense": round(defense, 1),
            "defense_base": round(base_defense, 1),
            "defense_technique": round(technique_defense, 1),
            "defense_equipment": round(armor_power, 1),
            "speed": round(speed, 1),
            "speed_base": round(base_speed, 1),
            "speed_technique": round(technique_speed, 1),
            "body": round(body, 1),
            "soul": round(soul, 1),
            "perception": round(perception, 1),
            "treasure_sense": round(treasure_sense, 1),
            "fortune_resonance": round(fortune_resonance * 100.0, 1),
            "cultivation_efficiency": round(cultivation_efficiency * 100.0, 1),
            "active_techniques": len(self.active_technique_ids),
            "technique_slots": ACTIVE_TECHNIQUE_SLOTS,
        }

    def get_base_combat_stats(self) -> Dict[str, float]:
        stats = self.get_derived_stats()
        return {
            "attack": stats["attack"],
            "defense": stats["defense"],
            "speed": stats["speed"],
            "hp": self.max_hp,
            "qi": self.max_qi,
            "crit_chance": min(0.35, 0.06 + self.luck / 900.0),
            "crit_damage": 1.8,
        }

    # ------------------------------------------------------------------
    # Activity / observation organization
    # ------------------------------------------------------------------
    def set_activity(self, activity: str) -> bool:
        if activity not in {"cultivate", "explore", "rest"}:
            return False
        self.activity = activity
        self.auto_cultivate = activity == "cultivate"
        return True

    def archive_npc(self, npc_id: int) -> None:
        if npc_id not in self.archived_npc_ids:
            self.archived_npc_ids.append(npc_id)
        self.remove_tracked_npc(npc_id)

    def unarchive_npc(self, npc_id: int) -> None:
        if npc_id in self.archived_npc_ids:
            self.archived_npc_ids.remove(npc_id)

    def record_life_stat(self, key: str, amount: int = 1) -> None:
        self.life_stats[key] = self.life_stats.get(key, 0) + int(amount)

    # ------------------------------------------------------------------
    # Cultivation / time / meta
    # ------------------------------------------------------------------
    def attempt_breakthrough(self, cultivation_system, use_items: bool = True) -> tuple[bool, str]:
        if not self.cultivation.can_breakthrough():
            return False, "Not ready for breakthrough"

        pill = self.inventory.get_best_breakthrough_item(self.cultivation.stage) if use_items else None
        item_bonus = pill.effect_value if pill else 0.0
        success, message = cultivation_system.attempt_breakthrough(
            self,
            use_items=pill is not None,
            items_bonus=item_bonus,
        )
        if pill is not None:
            self.inventory.remove_item(pill.name, 1)
            message += f" Used {pill.name} (+{pill.effect_value * 100:.0f}%)."
        return success, message

    def cultivate_tick(self, qi_density: int = 5, current_tick: int = 0) -> float:
        if not self.auto_cultivate:
            return 0.0
        method_multiplier = self.cultivation_method.cultivation_multiplier if self.cultivation_method else 1.0
        gained = self.cultivate(
            qi_density=qi_density,
            technique_multiplier=self.get_active_technique_multiplier() * method_multiplier,
            bonuses=self.cultivation_speed_bonus,
            current_tick=current_tick,
        )
        if self.cultivation_method:
            self.cultivation_method.practice(gained)
        return gained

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
            "activity": self.activity,
            "archived_npc_ids": list(self.archived_npc_ids),
            "life_stats": dict(self.life_stats),
            "inventory": self.inventory.to_list(),
            "equipment": {
                slot: item.to_dict() if item else None
                for slot, item in self.equipment.items()
            },
            "cultivation_speed_bonus": self.cultivation_speed_bonus,
            "breakthrough_chance_bonus": self.breakthrough_chance_bonus,
            "defense_bonus": self.defense_bonus,
            "sword_damage_bonus": self.sword_damage_bonus,
            "treasure_find_bonus": self.treasure_find_bonus,
            "has_qi_vision": self.has_qi_vision,
            "death_escape_charges": self.death_escape_charges,
            "current_place_id": self.current_place_id,
            "cultivation_method": self.cultivation_method.to_dict() if self.cultivation_method else None,
            "feature_unlocks": dict(self.feature_unlocks),
        })
        return data
