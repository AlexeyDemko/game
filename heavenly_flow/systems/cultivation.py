"""
Cultivation System for Heavenly Flow.
Based on GDD.md sections 6.2-6.5 (Cultivation mechanics)
Handles breakthroughs, cultivation speeds, and stage progression.
"""

import logging
from typing import Dict, Any, List, Optional, TYPE_CHECKING

from ..core.config import CULTIVATION_STAGES, CULTIVATION_SUBLLEVELS


if TYPE_CHECKING:
    from ..characters.character import Character


logger = logging.getLogger(__name__)


class CultivationSystem:
    """
    Manages cultivation mechanics for all characters.
    Based on GDD 6.2-6.5.
    
    Features:
    - Stage and sublevel progression
    - Breakthrough mechanics with success/failure
    - Cultivation speed calculation
    - Path-specific bonuses
    """
    
    def __init__(self):
        # Cultivation path bonuses (GDD 6.5)
        self.path_bonuses = {
            'Sword': {'attack': 1.2, 'defense': 0.9, 'speed': 1.0},
            'Body': {'attack': 1.0, 'defense': 1.3, 'speed': 0.9},
            'Soul': {'attack': 1.1, 'defense': 0.8, 'speed': 1.1},
        }
        
        # Base progress required per sublevel (increases with stage)
        self.base_progress_per_sublevel = 100.0
        
        # Breakthrough base chances by stage
        self.breakthrough_chances = {
            1: 0.95,  # Body Refinement - very high
            2: 0.85,  # Qi Condensation
            3: 0.70,  # Foundation Building
            4: 0.55,  # Golden Core
            5: 0.40,  # Soul Formation
        }
    
    def calculate_cultivation_speed(self, character: 'Character', 
                                     qi_density: int = 5,
                                     technique_multiplier: float = 1.0,
                                     bonuses: float = 0.0,
                                     penalties: float = 0.0) -> float:
        """
        Calculate cultivation speed for a character.
        Based on GDD 6.4 formula.
        
        Formula:
        Base × Talent × Technique × Qi Density × (1 + Bonuses - Penalties) × Path Modifier
        
        Returns progress gained per tick.
        """
        # Base progress rate
        base_rate = 1.0
        
        # Talent modifier (1-100 talent → 0.5x to 2.0x)
        talent_modifier = 0.5 + (character.talent / 100.0) * 1.5
        
        # Qi density modifier (normalize around 5)
        qi_modifier = qi_density / 5.0
        
        # Path modifier
        path_mod = self.get_path_speed_bonus(character.cultivation.path)
        
        # Net modifier from bonuses/penalties
        net_modifier = 1.0 + bonuses - penalties
        
        # Calculate final progress
        progress = (base_rate * talent_modifier * technique_multiplier * 
                   qi_modifier * path_mod * net_modifier)
        
        return progress
    
    def get_path_speed_bonus(self, path: str) -> float:
        """Get cultivation speed bonus for a path."""
        if path in self.path_bonuses:
            return self.path_bonuses[path].get('speed', 1.0)
        return 1.0
    
    def attempt_breakthrough(self, character: 'Character', 
                            use_items: bool = False,
                            items_bonus: float = 0.0) -> tuple[bool, str]:
        """
        Attempt a breakthrough for a character.
        Based on GDD 6.3.
        
        Returns (success, message).
        """
        if not character.is_alive:
            return False, "Cannot breakthrough: character is dead"
        
        if not character.cultivation.can_breakthrough():
            return False, "Not ready for breakthrough"
        
        # Get base chance for current stage
        stage = character.cultivation.stage
        base_chance = self.breakthrough_chances.get(stage, 0.3)
        
        # Talent bonus (higher talent = better chance)
        talent_bonus = (character.talent / 100.0) * 0.15  # Up to +15%
        
        # Items bonus (pill, formations, etc.)
        item_bonus = items_bonus if use_items else 0.0
        
        # Calculate total chance
        total_chance = min(0.95, base_chance + talent_bonus + item_bonus)
        
        # Roll for success
        import random
        roll = random.random()
        
        if roll < total_chance:
            # Success!
            return self._apply_successful_breakthrough(character)
        else:
            # Failure - apply consequences
            return self._apply_failed_breakthrough(character, roll)
    
    def _apply_successful_breakthrough(self, character: 'Character') -> tuple[bool, str]:
        """Apply successful breakthrough."""
        cult = character.cultivation
        
        if cult.sublevel < CULTIVATION_SUBLLEVELS:
            # Progress to next sublevel
            cult.sublevel += 1
            cult.progress = 0.0
            stage_name = cult.get_stage_name()
            return True, f"Breakthrough successful! Reached {stage_name} Level {cult.sublevel}"
        
        elif cult.stage < len(CULTIVATION_STAGES):
            # Major breakthrough to next stage
            old_stage = cult.get_stage_name()
            cult.stage += 1
            cult.sublevel = 1
            cult.progress = 0.0
            new_stage = cult.get_stage_name()
            
            # Heal on major breakthrough
            character.heal(character.max_hp)
            
            return True, f"Major Breakthrough! Advanced from {old_stage} to {new_stage}!"
        
        else:
            return False, "Already at maximum cultivation realm"
    
    def _apply_failed_breakthrough(self, character: 'Character', 
                                   roll: float) -> tuple[bool, str]:
        """
        Apply failed breakthrough consequences.
        Based on GDD 6.3:
        - Light failure: lose progress
        - Heavy failure: lose sublevel
        - Critical failure: damage foundation (rare)
        """
        cult = character.cultivation
        fail_margin = roll - self.breakthrough_chances.get(cult.stage, 0.3)
        
        if fail_margin > 0.5:
            # Critical failure (very rare)
            # Damage foundation - reduce max progress temporarily
            cult.progress = max(0, cult.progress - 30)
            character.take_damage(character.max_hp * 0.3)
            return False, f"Critical failure! Lost 30% progress and took heavy damage!"
        
        elif fail_margin > 0.2:
            # Heavy failure
            if cult.sublevel > 1:
                cult.sublevel -= 1
                cult.progress = 50.0  # Halfway through previous sublevel
                return False, f"Heavy failure! Dropped to sublevel {cult.sublevel}"
            else:
                cult.progress = max(0, cult.progress - 40)
                return False, f"Heavy failure! Lost 40% progress"
        
        else:
            # Light failure
            cult.progress = max(0, cult.progress - 15)
            return False, f"Breakthrough failed. Lost 15% progress. Try again when ready."
    
    def can_reach_next_stage(self, character: 'Character') -> bool:
        """Check if character can potentially reach next stage."""
        return character.cultivation.stage < len(CULTIVATION_STAGES)
    
    def get_requirements_for_next(self, character: 'Character') -> Dict[str, Any]:
        """Get requirements for next breakthrough."""
        cult = character.cultivation
        
        if cult.sublevel < CULTIVATION_SUBLLEVELS:
            return {
                'type': 'sublevel',
                'progress_needed': 100.0 - cult.progress,
                'requirements': ['Reach 100% progress']
            }
        elif cult.stage < len(CULTIVATION_STAGES):
            return {
                'type': 'stage',
                'progress_needed': 100.0 - cult.progress,
                'requirements': [
                    'Reach 100% progress',
                    'Be at sublevel 9',
                    'Have sufficient resources (optional but recommended)'
                ],
                'success_chance': self.breakthrough_chances.get(cult.stage + 1, 0.3)
            }
        else:
            return {
                'type': 'maxed',
                'message': 'Maximum cultivation reached'
            }
    
    def estimate_time_to_breakthrough(self, character: 'Character',
                                       qi_density: int = 5) -> int:
        """
        Estimate ticks needed for breakthrough.
        Returns approximate number of ticks.
        """
        if not character.is_alive:
            return -1
        
        progress_needed = 100.0 - character.cultivation.progress
        if progress_needed <= 0:
            return 0
        
        speed = self.calculate_cultivation_speed(character, qi_density=qi_density)
        if speed <= 0:
            return float('inf')
        
        return int(progress_needed / speed) + 1
