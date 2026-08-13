"""
Region model for Heavenly Flow.
Based on GDD Section 5 and DevelopmentRules 2.4
"""

from dataclasses import dataclass, field
from typing import Optional

from core.ids import new_instance_id


@dataclass
class Region:
    """
    Represents a region in the cultivation world.
    
    Attributes from GDD 5.2:
    - name: Procedural name
    - type: Landscape type (Mountain, Forest, Desert, etc.)
    - qi_density: 1-10, affects cultivation speed
    - element: Dominant element (Fire, Water, Wood, Metal, Earth, etc.)
    - danger_level: 1-10, affects beast/monster encounters
    - resources: List of available resources
    - controller_id: ID of controlling sect (optional)
    - hidden_locations: Count of hidden caves/ruins (0-3)
    """
    
    id: int = 0
    stable_id: str = field(default_factory=lambda: new_instance_id("region"))
    name: str = ""
    type: str = "Mountain"
    qi_density: int = 5
    element: str = "None"
    danger_level: int = 5
    resources: list[str] = field(default_factory=list)
    controller_id: Optional[int] = None
    hidden_locations: int = 0
    connections: list[int] = field(default_factory=list)  # Connected region IDs
    map_x: float = 0.5
    map_y: float = 0.5
    
    # Landscape types from GDD 5.2
    LANDSCAPE_TYPES = [
        "Mountain", "Forest", "Desert", "Lake", "Plains",
        "Swamp", "Volcano", "Glacier", "Heavenly Island", "Underworld"
    ]
    
    # Elements from GDD 5.2
    ELEMENTS = [
        "Fire", "Water", "Wood", "Metal", "Earth",
        "Lightning", "Darkness", "Light", "Chaos", "None"
    ]
    
    def get_cultivation_bonus(self, path: str) -> float:
        """
        Get cultivation speed bonus for a path in this region.
        
        Args:
            path: Cultivation path (Sword, Body, Soul, etc.)
            
        Returns:
            Multiplier (1.0 = normal, >1.0 = bonus, <1.0 = penalty)
        """
        base_multiplier = self.qi_density / 5.0  # Base on qi density
        
        # Element synergy (simplified for MVP)
        element_bonuses = {
            'Fire': {'Sword': 1.1},
            'Water': {'Soul': 1.1},
            'Wood': {'Body': 1.1},
            'Metal': {'Sword': 1.1},
            'Earth': {'Body': 1.1},
            'Lightning': {'Sword': 1.15},
        }
        
        if self.element in element_bonuses:
            path_bonus = element_bonuses[self.element].get(path, 1.0)
            base_multiplier *= path_bonus
        
        return base_multiplier
    
    def to_dict(self) -> dict:
        """Convert region to dictionary for serialization."""
        return {
            'id': self.id,
            'stable_id': self.stable_id,
            'name': self.name,
            'type': self.type,
            'qi_density': self.qi_density,
            'element': self.element,
            'danger_level': self.danger_level,
            'resources': self.resources,
            'controller_id': self.controller_id,
            'hidden_locations': self.hidden_locations,
            'connections': self.connections,
            'map_x': self.map_x,
            'map_y': self.map_y,
        }
    
    @classmethod
    def from_row(cls, row) -> 'Region':
        """Create Region from database row."""
        return cls(
            id=row['id'],
            stable_id=row.get('stable_id') or new_instance_id("region"),
            name=row['name'],
            type=row['type'],
            qi_density=row['qi_density'],
            element=row['element'],
            danger_level=row['danger_level'],
            controller_id=row['controller_id'],
            hidden_locations=row.get('hidden_locations', 0),
        )
