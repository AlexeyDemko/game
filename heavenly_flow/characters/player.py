"""
Player character class for Heavenly Flow.
Based on GDD.md sections 6 (Cultivation), 2 (Core Loop)
"""

import logging
from typing import Optional, List, Dict, Any

from .character import Character, CharacterType


logger = logging.getLogger(__name__)


class Player(Character):
    """
    Player-controlled character.
    Extends base Character with player-specific features.
    """
    
    def __init__(self, name: str = "Cultivator", **kwargs):
        super().__init__(
            name=name,
            char_type=CharacterType.PLAYER,
            **kwargs
        )
        
        # Player-specific state
        self.tracked_npcs: List[int] = []  # IDs of NPCs being tracked (GDD 21.2: max 5)
        self.active_quests: List[Dict[str, Any]] = []
        self.inventory: List[Dict[str, Any]] = []
        self.techniques: List[Dict[str, Any]] = []
        
        # Meta-progression
        self.dao_points: int = 0
        self.rebirth_count: int = 0
        
        # Settings
        self.time_speed: str = 'x1'
        self.auto_cultivate: bool = True
    
    def add_tracked_npc(self, npc_id: int) -> bool:
        """
        Add NPC to tracking list.
        Returns False if already at max capacity (GDD 21.2: max 5).
        """
        from core.config import MAX_TRACKED_NPCS
        
        if npc_id in self.tracked_npcs:
            return False
        
        if len(self.tracked_npcs) >= MAX_TRACKED_NPCS:
            logger.warning(f"Cannot track more than {MAX_TRACKED_NPCS} NPCs")
            return False
        
        self.tracked_npcs.append(npc_id)
        return True
    
    def remove_tracked_npc(self, npc_id: int) -> bool:
        """Remove NPC from tracking list."""
        if npc_id in self.tracked_npcs:
            self.tracked_npcs.remove(npc_id)
            return True
        return False
    
    def add_technique(self, technique: Dict[str, Any]) -> None:
        """Add a cultivation technique to known techniques."""
        self.techniques.append(technique)
        logger.info(f"{self.name} learned technique: {technique.get('name', 'Unknown')}")
    
    def has_technique(self, technique_name: str) -> bool:
        """Check if player knows a technique."""
        return any(t.get('name') == technique_name for t in self.techniques)
    
    def get_active_technique_multiplier(self) -> float:
        """Get cultivation multiplier from active technique."""
        if not self.techniques:
            return 1.0
        
        # For MVP, use the first technique
        # Full implementation would have active/inactive techniques
        return self.techniques[0].get('multiplier', 1.0)
    
    def add_item(self, item: Dict[str, Any]) -> None:
        """Add item to inventory."""
        self.inventory.append(item)
        logger.info(f"{self.name} obtained: {item.get('name', 'Unknown')}")
    
    def remove_item(self, item_name: str) -> bool:
        """Remove item from inventory by name."""
        for i, item in enumerate(self.inventory):
            if item.get('name') == item_name:
                self.inventory.pop(i)
                return True
        return False
    
    def has_item(self, item_name: str) -> bool:
        """Check if player has an item."""
        return any(item.get('name') == item_name for item in self.inventory)
    
    def use_item(self, item_name: str) -> Optional[Dict[str, Any]]:
        """
        Use an item from inventory.
        Returns item data if successful, None otherwise.
        """
        item = None
        for i, inv_item in enumerate(self.inventory):
            if inv_item.get('name') == item_name:
                item = self.inventory.pop(i)
                break
        
        if not item:
            return None
        
        # Apply item effects based on type
        item_type = item.get('type', 'generic')
        
        if item_type == 'pill':
            # Cultivation pill
            bonus = item.get('cultivation_bonus', 0)
            self.cultivation.add_progress(bonus)
            logger.info(f"{self.name} used {item_name}, gained {bonus}% progress")
        
        elif item_type == 'healing':
            # Healing item
            heal_amount = item.get('heal_amount', 50)
            self.heal(heal_amount)
            logger.info(f"{self.name} used {item_name}, healed {heal_amount} HP")
        
        elif item_type == 'breakthrough':
            # Breakthrough assistance item
            # This would modify breakthrough chance in full implementation
            logger.info(f"{self.name} prepared to use {item_name} for breakthrough")
        
        return item
    
    def attempt_breakthrough(self, use_items: bool = True) -> tuple[bool, str]:
        """
        Attempt cultivation breakthrough.
        Can use items to boost success chance.
        Based on GDD 6.3.
        """
        if not self.cultivation.can_breakthrough():
            return False, "Not ready for breakthrough. Need 100% progress and max sublevel."
        
        # Check for breakthrough assistance items
        breakthrough_bonus = 0.0
        if use_items:
            # Look for pills that help with breakthroughs
            for item in self.inventory:
                if item.get('type') == 'breakthrough':
                    breakthrough_bonus += item.get('success_bonus', 0.1)
        
        # For MVP, simple success check
        # Full implementation would have complex chance calculation
        import random
        base_chance = 0.7  # 70% base chance
        talent_bonus = (self.talent / 100.0) * 0.2  # Up to +20% from talent
        total_chance = min(0.95, base_chance + talent_bonus + breakthrough_bonus)
        
        if random.random() < total_chance:
            success, message = self.cultivation.attempt_breakthrough()
            if success:
                # Remove used breakthrough items
                if use_items and breakthrough_bonus > 0:
                    for item in self.inventory[:]:
                        if item.get('type') == 'breakthrough':
                            self.inventory.remove(item)
                            break
            return success, message
        else:
            # Failed breakthrough
            self.cultivation.progress = max(0, self.cultivation.progress - 20)
            return False, f"Breakthrough failed! Lost 20% progress. Try again when ready."
    
    def cultivate_tick(self, qi_density: int = 5) -> float:
        """
        Perform one tick of cultivation.
        Called automatically if auto_cultivate is enabled.
        """
        if not self.auto_cultivate:
            return 0.0
        
        technique_mult = self.get_active_technique_multiplier()
        progress = self.cultivate(
            qi_density=qi_density,
            technique_multiplier=technique_mult
        )
        
        return progress
    
    def set_time_speed(self, speed: str) -> bool:
        """Set game time speed."""
        from core.config import TIME_SPEEDS
        
        if speed in TIME_SPEEDS:
            self.time_speed = speed
            logger.info(f"Time speed set to {speed}")
            return True
        return False
    
    def add_dao_points(self, amount: int) -> None:
        """Add Dao Points (meta-progression currency)."""
        self.dao_points += amount
        logger.info(f"{self.name} earned {amount} Dao Points (total: {self.dao_points})")
    
    def spend_dao_points(self, amount: int) -> bool:
        """Spend Dao Points. Returns False if insufficient points."""
        if self.dao_points >= amount:
            self.dao_points -= amount
            return True
        return False
    
    def record_rebirth(self) -> None:
        """Record a rebirth event."""
        self.rebirth_count += 1
        logger.info(f"{self.name} has been reborn ({self.rebirth_count} times)")
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary including player-specific data."""
        data = super().to_dict()
        data.update({
            'tracked_npcs': self.tracked_npcs,
            'dao_points': self.dao_points,
            'rebirth_count': self.rebirth_count,
            'time_speed': self.time_speed,
            'auto_cultivate': self.auto_cultivate,
            'techniques': self.techniques,
            'inventory': [item.get('name') for item in self.inventory],
        })
        return data
