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
    axes: Dict[str, int] = field(default_factory=lambda: {
        "trust": 0, "affection": 0, "respect": 0, "fear": 0, "obligation": 0,
    })
    
    def add_event(self, event: Dict[str, Any]) -> None:
        """Record an event that affected this relationship."""
        self.history.append(event)
        
        # Update value based on event
        change = event.get('value_change', 0)
        self.value = max(-100, min(100, self.value + change))
        
        # Update type based on value
        self._update_type_from_value()
    
    def add_memory(
        self, memory_type: str, detail: str = "", weight: int = 1,
        cause_id: str = "", tick: int = 0, source: str = "experienced",
    ) -> None:
        self.memories.append({
            "type": memory_type, "detail": detail, "weight": int(weight),
            "valence": 1 if weight > 0 else -1 if weight < 0 else 0,
            "causeId": cause_id or memory_type, "tick": int(tick), "source": source,
        })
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

    def adjust_axes(self, changes: Dict[str, int]) -> None:
        for axis, amount in changes.items():
            if axis not in self.axes:
                continue
            lower = 0 if axis in {"fear", "obligation"} else -100
            self.axes[axis] = max(lower, min(100, int(self.axes.get(axis, 0)) + int(amount)))
        # The legacy scalar remains a compact derived sentiment used by old
        # callers. Fear and obligation are not friendship and therefore do not
        # inflate it.
        self.value = max(-100, min(100, round(
            self.axes["trust"] * 0.38 + self.axes["affection"] * 0.34
            + self.axes["respect"] * 0.28 - self.axes["fear"] * 0.18
        )))
        self._update_type_from_value()

    def payoffs(self) -> Dict[str, bool]:
        """Three visible systemic payoffs required by the M5 slice."""
        callable_debt = any(row.get("state", "Owed") in {"Owed", "Called"} for row in self.obligations)
        return {
            "informationAccess": self.axes.get("trust", 0) >= 20,
            "teachingAccess": self.axes.get("respect", 0) >= 20,
            "aidAccess": callable_debt or self.axes.get("obligation", 0) >= 20,
        }
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            'char_a_id': self.char_a_id,
            'char_b_id': self.char_b_id,
            'type': self.type.value,
            'value': self.value,
            'history_length': len(self.history),
            'obligations_count': len(self.obligations),
            'obligations': [dict(row) for row in self.obligations],
            'memories': list(self.memories),
            'axes': dict(self.axes),
            'payoffs': self.payoffs(),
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
        legacy_value = rel.value
        axis_map = {
            "fight_together": {"trust": 8, "respect": 8},
            "save_life": {"trust": 22, "affection": 8, "obligation": 28},
            "betrayal": {"trust": -45, "affection": -20, "fear": 12},
            "teach": {"respect": 16, "trust": 6},
            "gift": {"affection": 5},
            "help_in_need": {"trust": 14, "obligation": 18},
            "violent_conflict": {"trust": -22, "respect": 3, "fear": 9},
            "murder": {"trust": -40, "affection": -28, "fear": 24},
            "insult": {"respect": -12, "affection": -6},
            "negotiated_conflict": {"trust": 4, "respect": 3},
        }
        rel.adjust_axes(axis_map.get(event_type, {"trust": int(value_change * 0.45)}))
        # Existing combat/event tuning still consumes the scalar delta exactly;
        # axes are a richer parallel model until all callers migrate.
        rel.value = legacy_value
        rel._update_type_from_value()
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

    def adjust_axes(
        self, char_a_id: int, char_b_id: int, changes: Dict[str, int],
        cause_id: str, tick: int = 0, detail: str = "",
    ) -> Relationship:
        rel = self.get_or_create_relationship(char_a_id, char_b_id)
        rel.adjust_axes(changes)
        weight = max(changes.values(), key=abs, default=0)
        rel.add_memory("relationship_change", detail or cause_id, weight, cause_id, tick)
        rel.history.append({"type": cause_id, "axis_changes": dict(changes), "tick": int(tick)})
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
    
    def record_obligation(
        self, debtor_id: int, creditor_id: int, description: str,
        fulfilled: bool = False, due_tick: Optional[int] = None,
    ) -> Dict[str, Any]:
        """Record an obligation/debt between characters."""
        rel = self.get_or_create_relationship(debtor_id, creditor_id)
        obligation = {
            'id': f"obligation:{debtor_id}:{creditor_id}:{len(rel.obligations) + 1}",
            'debtor': debtor_id,
            'creditor': creditor_id,
            'description': description,
            'fulfilled': fulfilled,
            'state': 'Honored' if fulfilled else 'Owed',
            'dueTick': due_tick,
        }
        rel.obligations.append(obligation)
        if not fulfilled:
            rel.adjust_axes({"obligation": 20})
        return obligation

    def transition_obligation(
        self, debtor_id: int, creditor_id: int, obligation_id: str, state: str,
    ) -> bool:
        """Advance None/Owed/Called/Honored/Broken/Forgiven explicitly."""
        allowed = {
            "Owed": {"Called", "Honored", "Broken", "Forgiven"},
            "Called": {"Honored", "Broken", "Forgiven"},
            "Broken": {"Forgiven"},
            "Honored": set(), "Forgiven": set(),
        }
        rel = self.get_relationship(debtor_id, creditor_id)
        if not rel:
            return False
        row = next((item for item in rel.obligations if item.get("id") == obligation_id), None)
        if not row or state not in allowed.get(row.get("state", "Owed"), set()):
            return False
        row["state"] = state
        row["fulfilled"] = state == "Honored"
        if state == "Honored":
            rel.adjust_axes({"trust": 10, "obligation": -20})
        elif state == "Broken":
            rel.adjust_axes({"trust": -18, "respect": -12})
        elif state == "Forgiven":
            rel.adjust_axes({"affection": 5, "obligation": -20})
        return True
    
    def fulfill_obligation(self, debtor_id: int, creditor_id: int, 
                          description: str) -> bool:
        """Mark an obligation as fulfilled."""
        rel = self.get_relationship(debtor_id, creditor_id)
        if not rel:
            return False
        
        for obl in rel.obligations:
            if obl['debtor'] == debtor_id and obl['description'] == description:
                obligation_id = obl.get("id")
                if obligation_id:
                    return self.transition_obligation(debtor_id, creditor_id, obligation_id, "Honored")
                obl['fulfilled'] = True
                obl['state'] = "Honored"
                self.modify_relationship(debtor_id, creditor_id, 'fulfill_obligation', 10)
                return True
        
        return False
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        return {
            'total_relationships': len(self.relationships),
            'relationships': [rel.to_dict() for rel in self.relationships.values()]
        }
