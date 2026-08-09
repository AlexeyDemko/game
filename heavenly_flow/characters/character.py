"""
Base Character class for Heavenly Flow.
Based on GDD.md sections 6 (Cultivation System), 8 (NPC System)
"""

import logging
from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any
from enum import Enum

from core.config import CULTIVATION_STAGES, CULTIVATION_PATHS, CULTIVATION_SUBLLEVELS


logger = logging.getLogger(__name__)


class CharacterType(Enum):
    """Type of character."""
    PLAYER = "player"
    NPC = "npc"
    FATED = "fated_npc"  # Special destiny NPC (GDD 8.5)


class PersonalityTrait(Enum):
    """Character personality traits (GDD 8.2)."""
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
    """Represents current cultivation state (GDD 6.2-6.4)."""
    stage: int = 1  # 1-10 (MVP: 1-5)
    sublevel: int = 1  # 1-9
    progress: float = 0.0  # 0-100%
    path: str = "Sword"
    
    def get_stage_name(self) -> str:
        """Get human-readable stage name."""
        if self.stage <= len(CULTIVATION_STAGES):
            return CULTIVATION_STAGES[self.stage - 1]
        return f"Unknown Stage {self.stage}"
    
    def get_next_stage_name(self) -> str:
        """Get human-readable next stage name."""
        if self.sublevel < CULTIVATION_SUBLLEVELS:
            # Next sublevel of same stage
            return f"{self.get_stage_name()} Lvl {self.sublevel + 1}"
        elif self.stage < len(CULTIVATION_STAGES):
            # Next major stage
            return CULTIVATION_STAGES[self.stage]
        return "Maximum Realm"
    
    def can_breakthrough(self) -> bool:
        """Check if ready for breakthrough (GDD 6.3)."""
        return self.progress >= 100.0 and self.sublevel >= CULTIVATION_SUBLLEVELS
    
    def add_progress(self, amount: float) -> None:
        """Add cultivation progress."""
        self.progress = min(100.0, self.progress + amount)
    
    def attempt_breakthrough(self) -> tuple[bool, str]:
        """
        Attempt to breakthrough to next sublevel or stage.
        Returns (success, message).
        Based on GDD 6.3.
        """
        if not self.can_breakthrough():
            return False, "Not ready for breakthrough"
        
        # Simple MVP logic - full implementation in Iteration 2 systems
        if self.sublevel < CULTIVATION_SUBLLEVELS:
            # Progress to next sublevel
            self.sublevel += 1
            self.progress = 0.0
            return True, f"Breakthrough successful! Reached {self.get_stage_name()} Level {self.sublevel}"
        elif self.stage < len(CULTIVATION_STAGES):
            # Progress to next stage
            self.stage += 1
            self.sublevel = 1
            self.progress = 0.0
            return True, f"Major Breakthrough! Advanced to {self.get_stage_name()}"
        else:
            return False, "Already at maximum cultivation"


@dataclass
class Character:
    """
    Base character class for both Player and NPCs.
    Based on GDD 8.2 (NPC Generation) and cultivation system.
    """
    id: Optional[int] = None
    name: str = ""
    char_type: CharacterType = CharacterType.NPC
    age: int = 20
    gender: str = "M"
    
    # Cultivation
    cultivation: CultivationState = field(default_factory=CultivationState)
    talent: int = 30  # 1-100 (GDD 8.2: normal distribution, avg 30)
    
    # Location and affiliation
    region_id: int = 1
    sect_id: Optional[int] = None
    
    # Vitals
    hp: float = 100.0
    max_hp: float = 100.0
    qi: float = 0.0
    max_qi: float = 100.0
    is_alive: bool = True
    
    # Special flags
    is_fated: bool = False  # Destiny character (GDD 8.5)
    tracked_by_player: bool = False
    
    # Personality (for NPCs)
    personality_traits: List[PersonalityTrait] = field(default_factory=list)
    
    # Goals (for NPCs, GDD 8.2)
    goals: List[str] = field(default_factory=list)
    
    def __post_init__(self):
        """Initialize derived values."""
        if not self.personality_traits and self.char_type != CharacterType.PLAYER:
            # Give random personality traits to NPCs
            self.personality_traits = self._generate_personality()
        
        if not self.goals and self.char_type != CharacterType.PLAYER:
            self.goals = self._generate_goals()
    
    def _generate_personality(self) -> List[PersonalityTrait]:
        """Generate 2-3 random personality traits (GDD 8.2)."""
        import random
        traits = list(PersonalityTrait)
        count = random.randint(2, 3)
        return random.sample(traits, min(count, len(traits)))
    
    def _generate_goals(self) -> List[str]:
        """Generate 1-3 active goals (GDD 8.2)."""
        import random
        goal_pool = [
            "Become stronger",
            "Found a sect",
            "Find a legacy",
            "Take revenge",
            "Protect loved ones",
            "Achieve immortality",
            "Master a technique",
            "Defeat a rival"
        ]
        count = random.randint(1, 3)
        return random.sample(goal_pool, min(count, len(goal_pool)))
    
    @property
    def cultivation_speed_multiplier(self) -> float:
        """
        Calculate cultivation speed multiplier based on talent.
        Formula concept from GDD 6.4.
        """
        # Talent 1-100, multiplier 0.5x to 2.0x
        base = 0.5
        talent_bonus = (self.talent / 100.0) * 1.5
        return base + talent_bonus
    
    def cultivate(self, qi_density: int = 5, technique_multiplier: float = 1.0, 
                  bonuses: float = 0.0, penalties: float = 0.0) -> float:
        """
        Perform cultivation action.
        Returns progress gained.
        Based on GDD 6.4 formula.
        """
        if not self.is_alive:
            return 0.0
        
        # Base formula: Talent × Technique × Qi Density × Bonuses
        base_progress = self.cultivation_speed_multiplier * technique_multiplier
        qi_factor = qi_density / 5.0  # Normalize around 5
        net_modifier = 1.0 + bonuses - penalties
        
        progress = base_progress * qi_factor * net_modifier
        self.cultivation.add_progress(progress)
        
        # Also regenerate Qi
        self.qi = min(self.max_qi, self.qi + progress * 2)
        
        return progress
    
    def take_damage(self, amount: float) -> float:
        """Take damage, return actual damage dealt."""
        if not self.is_alive:
            return 0.0
        
        actual_damage = min(amount, self.hp)
        self.hp -= actual_damage
        
        if self.hp <= 0:
            self.die()
        
        return actual_damage
    
    def heal(self, amount: float) -> float:
        """Heal HP, return actual healing done."""
        if not self.is_alive:
            return 0.0
        
        actual_heal = min(amount, self.max_hp - self.hp)
        self.hp += actual_heal
        return actual_heal
    
    def die(self) -> None:
        """Mark character as dead."""
        self.is_alive = False
        self.hp = 0
        logger.info(f"{self.name} has died at cultivation stage {self.cultivation.get_stage_name()}")
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        return {
            'id': self.id,
            'name': self.name,
            'char_type': self.char_type.value,
            'age': self.age,
            'gender': self.gender,
            'stage': self.cultivation.stage,
            'sublevel': self.cultivation.sublevel,
            'progress': self.cultivation.progress,
            'path': self.cultivation.path,
            'talent': self.talent,
            'region_id': self.region_id,
            'sect_id': self.sect_id,
            'hp': self.hp,
            'max_hp': self.max_hp,
            'qi': self.qi,
            'max_qi': self.max_qi,
            'is_alive': self.is_alive,
            'is_fated': self.is_fated,
            'tracked_by_player': self.tracked_by_player,
            'personality': [t.value for t in self.personality_traits],
            'goals': self.goals
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Character':
        """Create from dictionary."""
        char = cls(
            id=data.get('id'),
            name=data.get('name', 'Unknown'),
            char_type=CharacterType(data.get('char_type', 'npc')),
            age=data.get('age', 20),
            gender=data.get('gender', 'M'),
            talent=data.get('talent', 30),
            region_id=data.get('region_id', 1),
            sect_id=data.get('sect_id'),
            hp=data.get('hp', 100.0),
            max_hp=data.get('max_hp', 100.0),
            qi=data.get('qi', 0.0),
            max_qi=data.get('max_qi', 100.0),
            is_alive=data.get('is_alive', True),
            is_fated=data.get('is_fated', False),
            tracked_by_player=data.get('tracked_by_player', False),
        )
        
        char.cultivation = CultivationState(
            stage=data.get('stage', 1),
            sublevel=data.get('sublevel', 1),
            progress=data.get('progress', 0.0),
            path=data.get('path', 'Sword'),
        )
        
        # Restore personality traits
        if 'personality' in data:
            char.personality_traits = [
                PersonalityTrait(t) for t in data['personality']
            ]
        
        char.goals = data.get('goals', [])
        
        return char
