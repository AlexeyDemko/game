"""
NPC class with AI behavior for Heavenly Flow.
Based on GDD.md sections 8 (NPC System), 8.3 (AI NPC)
"""

import logging
from typing import Optional, List, Dict, Any, TYPE_CHECKING
from enum import Enum
import random

from .character import Character, CharacterType, PersonalityTrait


if TYPE_CHECKING:
    from systems.relationships import RelationshipManager


logger = logging.getLogger(__name__)


class AIAction(Enum):
    """Possible AI actions for NPCs (GDD 8.3)."""
    CULTIVATE = "cultivate"
    SEEK_RESOURCES = "seek_resources"
    EXPLORE = "explore"
    FIGHT = "fight"
    FLEE = "flee"
    HIDE = "hide"
    SEEK_ALLY = "seek_ally"
    SEEK_MENTOR = "seek_mentor"
    TEACH = "teach"
    FOUND_SECT = "found_sect"
    JOIN_SECT = "join_sect"
    AVENGE = "avenge"
    REST = "rest"


class NPC(Character):
    """
    NPC with autonomous AI behavior.
    Implements priority-based decision making (GDD 8.3).
    """
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.char_type = CharacterType.NPC
        
        # AI state
        self.current_action: Optional[AIAction] = None
        self.action_ticks_remaining: int = 0
        self.last_evaluated_tick: int = 0
        
        # Memory of threats and opportunities
        self.known_threats: List[int] = []  # Character IDs
        self.known_allies: List[int] = []
        self.known_resources: List[Dict[str, Any]] = []
        
        # Inventory for items found/generated
        self.inventory: List[Dict[str, Any]] = []
    
    def evaluate_priorities(self, tick: int, world_state: Dict[str, Any]) -> AIAction:
        """
        Evaluate priorities and choose action (GDD 8.3).
        
        Priority order:
        1. Survival - Is there a threat?
        2. Development - Can I cultivate?
        3. Goals - What brings me closer to my goals?
        4. Relationships - Do I need allies/mentor?
        5. Curiosity - Is there something interesting nearby?
        
        Modified by personality traits.
        """
        self.last_evaluated_tick = tick
        
        # Check survival first
        if self.hp < self.max_hp * 0.3 or self.known_threats:
            if self._should_fight(world_state):
                return AIAction.FIGHT
            elif self._should_flee():
                return AIAction.FLEE
            else:
                return AIAction.HIDE
        
        # Check development opportunities
        if self.can_cultivate_effectively(world_state):
            return AIAction.CULTIVATE
        
        # Check goals
        goal_action = self._evaluate_goals(world_state)
        if goal_action:
            return goal_action
        
        # Check relationships
        if self._needs_ally():
            return AIAction.SEEK_ALLY
        
        if self._needs_mentor():
            return AIAction.SEEK_MENTOR
        
        # Default: cultivate or explore
        if PersonalityTrait.CURIOUS in self.personality_traits:
            return AIAction.EXPLORE
        
        return AIAction.CULTIVATE
    
    def _should_fight(self, world_state: Dict[str, Any]) -> bool:
        """Determine if NPC should fight based on personality and odds."""
        if not self.known_threats:
            return False
        
        # Cruel or Vengeful characters more likely to fight
        if PersonalityTrait.CRUEL in self.personality_traits:
            return True
        if PersonalityTrait.VENGEFUL in self.personality_traits:
            return True
        
        # Ambitious might fight for resources
        if PersonalityTrait.AMBITIOUS in self.personality_traits:
            # Check if opponent is weaker
            return self._estimate_odds(world_state) > 0.6
        
        # Cautious characters rarely fight
        if PersonalityTrait.CAUTIOUS in self.personality_traits:
            return False
        
        return False
    
    def _should_flee(self) -> bool:
        """Determine if NPC should flee."""
        if PersonalityTrait.CAUTIOUS in self.personality_traits:
            return True
        if PersonalityTrait.LAZY in self.personality_traits:
            return True
        
        return self.hp < self.max_hp * 0.2
    
    def can_cultivate_effectively(self, world_state: Dict[str, Any]) -> bool:
        """Check if current conditions are good for cultivation."""
        if not self.is_alive:
            return False
        
        # Need safe environment
        if self.known_threats:
            return False
        
        # Need sufficient Qi density
        region_qi = world_state.get('region_qi_density', {}).get(self.region_id, 5)
        if region_qi < 3:
            return False
        
        # Lazy characters less likely to cultivate
        if PersonalityTrait.LAZY in self.personality_traits:
            import random
            return random.random() > 0.5
        
        return True
    
    def _evaluate_goals(self, world_state: Dict[str, Any]) -> Optional[AIAction]:
        """Evaluate actions based on current goals."""
        if not self.goals:
            return None
        
        for goal in self.goals:
            if goal == "Become stronger":
                return AIAction.CULTIVATE
            elif goal == "Found a sect":
                if self._can_found_sect(world_state):
                    return AIAction.FOUND_SECT
            elif goal == "Find a legacy":
                return AIAction.EXPLORE
            elif goal == "Take revenge":
                if self.known_threats:
                    return AIAction.AVENGE
            elif goal == "Protect loved ones":
                if self.known_allies:
                    return AIAction.SEEK_ALLY
            elif goal == "Master a technique":
                return AIAction.SEEK_MENTOR
        
        return None
    
    def _can_found_sect(self, world_state: Dict[str, Any]) -> bool:
        """Check if NPC can found a sect."""
        # Need high cultivation
        if self.cultivation.stage < 3:
            return False
        
        # Need sufficient reputation/resources
        # Simplified for MVP
        return True
    
    def _needs_ally(self) -> bool:
        """Check if NPC should seek allies."""
        if len(self.known_allies) < 2:
            if PersonalityTrait.GENEROUS in self.personality_traits:
                return True
            if PersonalityTrait.PRAGMATIC in self.personality_traits:
                return True
        return False
    
    def _needs_mentor(self) -> bool:
        """Check if NPC should seek a mentor."""
        if self.cultivation.stage < 3:
            if PersonalityTrait.AMBITIOUS in self.personality_traits:
                return True
            if PersonalityTrait.PRAGMATIC in self.personality_traits:
                return True
        return False
    
    def _estimate_odds(self, world_state: Dict[str, Any]) -> float:
        """Estimate combat odds (0.0 to 1.0)."""
        # Simplified for MVP
        import random
        base = random.random()
        
        # Factor in cultivation difference
        # This would be more sophisticated in full implementation
        return base
    
    def execute_action(self, action: AIAction, world_state: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute chosen action and return result.
        Returns dict with action taken and any events generated.
        """
        self.current_action = action
        result = {
            'action': action.value,
            'character_id': self.id,
            'character_name': self.name,
            'events': []
        }
        
        if action == AIAction.CULTIVATE:
            result = self._execute_cultivate(world_state, result)
        elif action == AIAction.EXPLORE:
            result = self._execute_explore(world_state, result)
        elif action == AIAction.FIGHT:
            result = self._execute_fight(world_state, result)
        elif action == AIAction.FLEE:
            result = self._execute_flee(world_state, result)
        elif action == AIAction.SEEK_MENTOR:
            result = self._execute_seek_mentor(world_state, result)
        elif action == AIAction.JOIN_SECT:
            result = self._execute_join_sect(world_state, result)
        # Other actions are placeholders for future iterations
        
        return result
    
    def _execute_cultivate(self, world_state: Dict[str, Any], result: Dict[str, Any]) -> Dict[str, Any]:
        """Execute cultivation action."""
        qi_density = world_state.get('region_qi_density', {}).get(self.region_id, 5)
        progress = self.cultivate(qi_density=qi_density)
        
        # Don't log every cultivation tick - only every 10 ticks or on breakthrough
        if self.cultivation.progress >= 100 or world_state.get('current_tick', 0) % 10 == 0:
            result['events'].append({
                'type': 'npc_cultivation',
                'message': f"{self.name} cultivated diligently, gaining {progress:.1f}% progress",
                'data': {'progress': progress, 'character_id': self.id}
            })
        
        return result
    
    def _execute_explore(self, world_state: Dict[str, Any], result: Dict[str, Any]) -> Dict[str, Any]:
        """Execute exploration action - can find items or trigger events."""
        # 30% chance to find something interesting
        if random.random() < 0.3:
            # Generate random event using the new system
            try:
                from systems.random_events import generate_random_event
                
                event = generate_random_event(
                    character_name=self.name,
                    character_stage=self.cultivation.stage,
                    character_talent=self.talent / 100.0,
                    character_luck=self.luck / 100.0,
                    current_tick=world_state.get('current_tick', 0),
                    context={'region': self.region_id}
                )
                
                if event:
                    result['events'].append({
                        'type': 'npc_exploration',
                        'message': f"{event.title} - {event.description}",
                        'event_data': event.to_dict()
                    })
                    
                    # If it's a discovery event, maybe add item to inventory
                    if event.event_type.value == 'discovery':
                        item_found = {
                            'name': f"Found Item #{random.randint(1, 100)}",
                            'type': 'material',
                            'rarity': 'common'
                        }
                        self.inventory.append(item_found)
                        result['events'].append({
                            'type': 'item_found',
                            'message': f"{self.name} found: {item_found['name']}",
                        })
            except Exception as e:
                # Fallback if import fails
                result['events'].append({
                    'type': 'npc_exploration',
                    'message': f"{self.name} explored and found something interesting",
                })
        else:
            result['events'].append({
                'type': 'npc_exploration',
                'message': f"{self.name} explored the region",
            })
        
        return result
    
    def _execute_fight(self, world_state: Dict[str, Any], result: Dict[str, Any]) -> Dict[str, Any]:
        """Execute fight action - generates combat event."""
        if not self.known_threats:
            # No specific threats, random encounter
            enemy_types = ["spirit beast", "rogue cultivator", "demonic beast", "rival"]
            enemy = random.choice(enemy_types)
            victory = random.random() > 0.4  # 60% win rate
            
            result['events'].append({
                'type': 'npc_combat',
                'message': f"{self.name} fought a {enemy}. Victory: {victory}",
                'data': {'enemy': enemy, 'victory': victory}
            })
            
            if victory and random.random() < 0.3:
                # 30% chance to loot something
                loot = {
                    'name': f"Looted Item #{random.randint(1, 100)}",
                    'type': 'material',
                    'rarity': 'common'
                }
                self.inventory.append(loot)
                result['events'].append({
                    'type': 'item_looted',
                    'message': f"{self.name} looted: {loot['name']}",
                })
        else:
            # Fight specific threat
            result['events'].append({
                'type': 'npc_combat',
                'message': f"{self.name} engaged in combat with known threat",
            })
        
        return result
    
    def _execute_flee(self, world_state: Dict[str, Any], result: Dict[str, Any]) -> Dict[str, Any]:
        """Execute flee action."""
        result['events'].append({
            'type': 'npc_flee',
            'message': f"{self.name} fled from danger",
        })
        
        # Clear threats after fleeing
        self.known_threats.clear()
        
        return result
    
    def _execute_seek_mentor(self, world_state: Dict[str, Any], result: Dict[str, Any]) -> Dict[str, Any]:
        """Execute seek mentor action."""
        result['events'].append({
            'type': 'npc_seek_mentor',
            'message': f"{self.name} is seeking a mentor",
        })
        
        return result
    
    def _execute_join_sect(self, world_state: Dict[str, Any], result: Dict[str, Any]) -> Dict[str, Any]:
        """Execute join sect action."""
        result['events'].append({
            'type': 'npc_join_sect',
            'message': f"{self.name} seeks to join a sect",
        })
        
        return result
    
    def tick(self, tick: int, world_state: Dict[str, Any]) -> Dict[str, Any]:
        """
        Process one tick for this NPC.
        Evaluates priorities and executes action.
        """
        if not self.is_alive:
            return {'action': 'dead', 'events': []}
        
        # Re-evaluate priorities every tick (could be optimized)
        action = self.evaluate_priorities(tick, world_state)
        
        # Execute the action
        result = self.execute_action(action, world_state)
        
        # Set action duration based on type
        if action == AIAction.CULTIVATE:
            self.action_ticks_remaining = 5  # Cultivation takes multiple ticks
        else:
            self.action_ticks_remaining = 1
        
        return result
    
    def add_threat(self, character_id: int) -> None:
        """Add a known threat."""
        if character_id not in self.known_threats:
            self.known_threats.append(character_id)
    
    def remove_threat(self, character_id: int) -> None:
        """Remove a known threat."""
        if character_id in self.known_threats:
            self.known_threats.remove(character_id)
    
    def add_ally(self, character_id: int) -> None:
        """Add a known ally."""
        if character_id not in self.known_allies:
            self.known_allies.append(character_id)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary including NPC-specific data."""
        data = super().to_dict()
        data.update({
            'current_action': self.current_action.value if self.current_action else None,
            'known_threats': self.known_threats,
            'known_allies': self.known_allies,
        })
        return data
