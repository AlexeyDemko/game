"""
Relationship System for Heavenly Flow.
Based on GDD.md section 9 (Relationship System)
Manages relationships between characters: allies, enemies, mentors, etc.
"""

import logging
from typing import Dict, Any, List, Optional, Tuple
from enum import Enum
from dataclasses import dataclass, field


logger = logging.getLogger(__name__)


class RelationshipType(Enum):
    """Types of relationships (GDD 9.2)."""
    ALLY = "ally"
    FRIEND = "friend"
    MENTOR = "mentor"
    STUDENT = "student"
    ENEMY = "enemy"
    RIVAL = "rival"
    DEBTOR = "debtor"
    CREDITOR = "creditor"
    LOVER = "lover"
    RELATIVE = "relative"
    NEUTRAL = "neutral"


@dataclass
class Relationship:
    """
    Represents a relationship between two characters.
    Based on GDD 9.2.
    """
    char_a_id: int
    char_b_id: int
    type: RelationshipType = RelationshipType.NEUTRAL
    value: int = 0  # -100 to +100 (GDD 9.2)
    history: List[Dict[str, Any]] = field(default_factory=list)
    obligations: List[Dict[str, Any]] = field(default_factory=list)
    memories: List[Dict[str, Any]] = field(default_factory=list)
    
    def add_event(self, event: Dict[str, Any]) -> None:
        """Record an event that affected this relationship."""
        self.history.append(event)
        
        # Update value based on event
        change = event.get('value_change', 0)
        self.value = max(-100, min(100, self.value + change))
        
        # Update type based on value
        self._update_type_from_value()
    
    def add_memory(self, memory_type: str, detail: str = "", weight: int = 1) -> None:
        self.memories.append({"type": memory_type, "detail": detail, "weight": int(weight)})
        self.memories = self.memories[-12:]

    @property
    def strongest_memory(self) -> Optional[Dict[str, Any]]:
        if not self.memories:
            return None
        return max(self.memories, key=lambda row: abs(int(row.get("weight", 1))))

    def _update_type_from_value(self) -> None:
        """Update relationship type based on current value."""
        if self.value >= 80:
            self.type = RelationshipType.ALLY
        elif self.value >= 40:
            self.type = RelationshipType.FRIEND
        elif self.value >= 10:
            self.type = RelationshipType.NEUTRAL  # Positive neutral
        elif self.value >= -10:
            self.type = RelationshipType.NEUTRAL  # Negative neutral
        elif self.value >= -40:
            self.type = RelationshipType.RIVAL
        else:
            self.type = RelationshipType.ENEMY
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            'char_a_id': self.char_a_id,
            'char_b_id': self.char_b_id,
            'type': self.type.value,
            'value': self.value,
            'history_length': len(self.history),
            'obligations_count': len(self.obligations),
            'memories': list(self.memories),
        }


class RelationshipManager:
    """
    Manages all relationships in the world.
    Based on GDD 9.2-9.6.
    
    Features:
    - Create/query/update relationships
    - Relationship chains (friend of friend, enemy of enemy)
    - Sect-wide relationships
    - Event-driven relationship changes
    """
    
    def __init__(self):
        # Store relationships as dict: (char_a_id, char_b_id) -> Relationship
        # Always store with lower ID first for consistency
        self.relationships: Dict[Tuple[int, int], Relationship] = {}
        
        # Relationship change events from GDD 9.3
        self.event_values = {
            'fight_together': 10,
            'save_life': 25,
            'betrayal': -40,
            'steal_technique': -30,
            'teach': 15,
            'compete_resource': -5,
            'gift': 5,
            'insult': -10,
            'help_in_need': 20,
            'break_promise': -15,
        }
    
    def _get_key(self, char_a_id: int, char_b_id: int) -> Tuple[int, int]:
        """Get consistent key for relationship (lower ID first)."""
        return (min(char_a_id, char_b_id), max(char_a_id, char_b_id))
    
    def get_relationship(self, char_a_id: int, char_b_id: int) -> Optional[Relationship]:
        """Get relationship between two characters."""
        if char_a_id == char_b_id:
            return None
        
        key = self._get_key(char_a_id, char_b_id)
        return self.relationships.get(key)
    
    def get_or_create_relationship(self, char_a_id: int, char_b_id: int) -> Relationship:
        """Get or create relationship between two characters."""
        if char_a_id == char_b_id:
            raise ValueError("Cannot have relationship with self")
        
        key = self._get_key(char_a_id, char_b_id)
        
        if key not in self.relationships:
            self.relationships[key] = Relationship(char_a_id=char_a_id, char_b_id=char_b_id)
        
        return self.relationships[key]
    
    def modify_relationship(self, char_a_id: int, char_b_id: int, 
                           event_type: str, value_change: Optional[int] = None) -> Relationship:
        """
        Modify relationship based on an event.
        Based on GDD 9.3.
        
        Returns the updated relationship.
        """
        rel = self.get_or_create_relationship(char_a_id, char_b_id)
        
        if value_change is None:
            value_change = self.event_values.get(event_type, 0)
        
        event = {
            'type': event_type,
            'value_change': value_change,
        }
        
        rel.add_event(event)
        memory_map = {
            "save_life": ("rescue", 5),
            "help_in_need": ("debt", 3),
            "gift": ("gift", 2),
            "betrayal": ("betrayal", -7),
            "violent_conflict": ("blood_feud", -4),
            "murder": ("murder", -9),
            "teach": ("inheritance", 4),
            "fight_together": ("shared_battle", 4),
            "insult": ("humiliation", -3),
        }
        if event_type in memory_map:
            memory_type, weight = memory_map[event_type]
            rel.add_memory(memory_type, event_type.replace("_", " "), weight)
        
        logger.debug(f"Relationship {char_a_id} <-> {char_b_id}: {event_type} ({value_change:+d}) → {rel.value}")
        
        return rel
    
    def clear_character(self, char_id: int) -> None:
        """Remove one incarnation's direct relationships while preserving the world graph."""
        for key in [key for key in self.relationships if int(char_id) in key]:
            self.relationships.pop(key, None)

    def get_relationship_value(self, char_a_id: int, char_b_id: int) -> int:
        """Get numeric relationship value (-100 to 100)."""
        rel = self.get_relationship(char_a_id, char_b_id)
        return rel.value if rel else 0
    
    def get_relationship_type(self, char_a_id: int, char_b_id: int) -> RelationshipType:
        """Get relationship type."""
        rel = self.get_relationship(char_a_id, char_b_id)
        return rel.type if rel else RelationshipType.NEUTRAL
    
    def are_allies(self, char_a_id: int, char_b_id: int) -> bool:
        """Check if two characters are allies."""
        rel = self.get_relationship(char_a_id, char_b_id)
        return rel and rel.type == RelationshipType.ALLY
    
    def are_enemies(self, char_a_id: int, char_b_id: int) -> bool:
        """Check if two characters are enemies."""
        rel = self.get_relationship(char_a_id, char_b_id)
        return rel and rel.type == RelationshipType.ENEMY
    
    def get_all_relationships_for(self, char_id: int) -> List[Relationship]:
        """Get all relationships for a character."""
        result = []
        for key, rel in self.relationships.items():
            if char_id in key:
                result.append(rel)
        return result
    
    def get_allies_of(self, char_id: int) -> List[int]:
        """Get list of ally character IDs."""
        return [
            rel.char_a_id if rel.char_b_id == char_id else rel.char_b_id
            for rel in self.get_all_relationships_for(char_id)
            if rel.type == RelationshipType.ALLY
        ]
    
    def get_enemies_of(self, char_id: int) -> List[int]:
        """Get list of enemy character IDs."""
        return [
            rel.char_a_id if rel.char_b_id == char_id else rel.char_b_id
            for rel in self.get_all_relationships_for(char_id)
            if rel.type == RelationshipType.ENEMY
        ]
    
    def apply_sect_hostility(self, sect_a_id: int, sect_b_id: int, 
                            members_a: List[int], members_b: List[int]) -> None:
        """
        Apply sect-wide hostility between two sects.
        Based on GDD 9.4: all members get -20 to all members of opposing sect.
        """
        for member_a in members_a:
            for member_b in members_b:
                self.modify_relationship(member_a, member_b, 'sect_enemy', -20)
    
    def check_relationship_chain(self, char_a_id: int, char_b_id: int, 
                                 chain_length: int = 2) -> List[Dict[str, Any]]:
        """
        Check relationship chains (GDD 9.4).
        E.g., A is enemy of B, B is friend of C → C is suspicious of A.
        
        Returns list of indirect relationships found.
        """
        chains = []
        
        # Get direct relationships of char_a
        direct_rels = self.get_all_relationships_for(char_a_id)
        
        for rel in direct_rels[:chain_length]:  # Limit chain length
            other_id = rel.char_a_id if rel.char_b_id == char_a_id else rel.char_b_id
            
            # Check if this other character has relationship with target
            if other_id != char_b_id:
                indirect_rel = self.get_relationship(other_id, char_b_id)
                if indirect_rel:
                    chains.append({
                        'intermediary': other_id,
                        'direct_relation': rel.type.value,
                        'indirect_relation': indirect_rel.type.value,
                    })
        
        return chains
    
    def record_obligation(self, debtor_id: int, creditor_id: int, 
                         description: str, fulfilled: bool = False) -> None:
        """Record an obligation/debt between characters."""
        rel = self.get_or_create_relationship(debtor_id, creditor_id)
        rel.obligations.append({
            'debtor': debtor_id,
            'creditor': creditor_id,
            'description': description,
            'fulfilled': fulfilled
        })
    
    def fulfill_obligation(self, debtor_id: int, creditor_id: int, 
                          description: str) -> bool:
        """Mark an obligation as fulfilled."""
        rel = self.get_relationship(debtor_id, creditor_id)
        if not rel:
            return False
        
        for obl in rel.obligations:
            if obl['debtor'] == debtor_id and obl['description'] == description:
                obl['fulfilled'] = True
                # Bonus for fulfilling obligation
                self.modify_relationship(debtor_id, creditor_id, 'fulfill_obligation', 10)
                return True
        
        return False
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        return {
            'total_relationships': len(self.relationships),
            'relationships': [rel.to_dict() for rel in self.relationships.values()]
        }
