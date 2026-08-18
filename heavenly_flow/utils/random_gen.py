"""
Random generation utilities for Heavenly Flow.
Based on GDD 4.3 (Seed System) and 4.4 (Naming)
"""

import random
from typing import Optional, List


class SeededRandom:
    """
    Seeded random number generator for reproducible world generation.
    
    Features:
    - Deterministic results from seed
    - Multiple independent generators possible
    - Utility methods for common game needs
    """
    
    def __init__(self, seed: Optional[str] = None):
        if seed is None:
            seed = str(random.randint(1000000, 9999999))
        
        self.seed = seed
        self.rng = random.Random(seed)
    
    def randint(self, a: int, b: int) -> int:
        """Get random integer in [a, b]."""
        return self.rng.randint(a, b)
    
    def choice(self, seq: List) -> any:
        """Get random element from sequence."""
        return self.rng.choice(seq)
    
    def sample(self, population: List, k: int) -> list:
        """Get k unique elements from population."""
        return self.rng.sample(population, k)
    
    def random(self) -> float:
        """Get random float in [0.0, 1.0)."""
        return self.rng.random()
    
    def shuffle(self, seq: List) -> None:
        """Shuffle list in place."""
        self.rng.shuffle(seq)


# Alias for backward compatibility
RandomGen = SeededRandom


class NameGenerator:
    """
    Procedural name generator based on GDD 4.4.
    
    Generates names from syllable tables for:
    - Characters (Chinese-style)
    - Sects (Prefix + Root + Suffix)
    - Regions (Prefix + Root)
    - Techniques (Element + Concept)
    """
    
    # Chinese-style syllables for character names
    SYLLABLES = [
        'Wei', 'Zhang', 'Liu', 'Chen', 'Yang', 'Huang', 'Zhao', 'Wu',
        'Feng', 'Jin', 'Xiao', 'Song', 'Bai', 'Cao', 'Lian', 'Mei',
        'Qiang', 'Lei', 'Long', 'Tian', 'Ming', 'Hua', 'Jun', 'Kai',
        'Rui', 'Tao', 'Xin', 'Yan', 'Yu', 'Zhen', 'An', 'Bo',
        'Chun', 'Dong', 'Gang', 'Hai', 'Jie', 'Kang', 'Li', 'Min',
        'Ning', 'Ping', 'Qi', 'Rong', 'Shan', 'Ting', 'Wen', 'Xia',
        'Ying', 'Zhi', 'Ai', 'Bin', 'Cheng', 'Dan', 'En', 'Fan'
    ]
    
    # Sect naming components
    SECT_PREFIXES = [
        'Heavenly', 'Eternal', 'Divine', 'Mystic', 'Jade',
        'Golden', 'Silver', 'Azure', 'Crimson', 'Void',
        'Dark', 'Emerald', 'Iron', 'Blood', 'Spirit',
        'Cloud', 'Thunder', 'Frozen', 'Blazing', 'Shadow'
    ]
    
    SECT_ROOTS = [
        'Sword', 'Lotus', 'Dragon', 'Phoenix', 'Tiger',
        'Crane', 'Snake', 'Demon', 'Immortal', 'Mystic',
        'Star', 'Moon', 'Sun', 'Wind', 'Rain',
        'Fire', 'Water', 'Mountain', 'River', 'Forest'
    ]
    
    SECT_SUFFIXES = [
        'Sect', 'Order', 'Pavilion', 'Hall', 'Gate',
        'Valley', 'Peak', 'Temple', 'Manor', 'Castle'
    ]
    
    # Technique naming
    ELEMENTS = [
        'Fire', 'Water', 'Wood', 'Metal', 'Earth',
        'Lightning', 'Ice', 'Wind', 'Shadow', 'Light'
    ]
    
    TECHNIQUE_CONCEPTS = [
        'Strike', 'Slash', 'Wave', 'Storm', 'Burst',
        'Flow', 'Step', 'Form', 'Art', 'Method',
        'Circle', 'Palm', 'Fist', 'Blade', 'Shield',
        'Vision', 'Sense', 'Touch', 'Voice', 'Heart'
    ]
    
    def __init__(self, rng: SeededRandom):
        self.rng = rng
    
    def generate_character_name(self) -> str:
        """Generate a Chinese-style character name (2-3 syllables)."""
        num_syllables = self.rng.randint(2, 3)
        syllables = self.rng.sample(self.SYLLABLES, num_syllables)
        return ' '.join(syllables)
    
    def generate_sect_name(self) -> str:
        """Generate a sect name."""
        prefix = self.rng.choice(self.SECT_PREFIXES)
        root = self.rng.choice(self.SECT_ROOTS)
        suffix = self.rng.choice(self.SECT_SUFFIXES)
        return f"{prefix} {root} {suffix}"
    
    def generate_region_name(self) -> str:
        """Generate a region name."""
        prefixes = [
            'Northern', 'Southern', 'Eastern', 'Western', 'Central',
            'Upper', 'Lower', 'Inner', 'Outer', 'Ancient',
            'Hidden', 'Lost', 'Sacred', 'Cursed', 'Bright'
        ]
        roots = [
            'Peak', 'Valley', 'River', 'Sea', 'Forest',
            'Desert', 'Plain', 'Lake', 'Cliff', 'Cave',
            'Mountain', 'Island', 'Grove', 'Marsh', 'Ruins'
        ]
        
        prefix = self.rng.choice(prefixes)
        root = self.rng.choice(roots)
        return f"{prefix} {root}"
    
    def generate_technique_name(self) -> str:
        """Generate a cultivation technique name."""
        element = self.rng.choice(self.ELEMENTS)
        concept = self.rng.choice(self.TECHNIQUE_CONCEPTS)
        
        # Sometimes add adjective
        adjectives = ['Heavenly', 'Divine', 'Secret', 'Ancient', 'Supreme']
        if self.rng.random() < 0.3:
            adj = self.rng.choice(adjectives)
            return f"{adj} {element} {concept}"
        
        return f"{element} {concept}"
    
    def generate_world_name(self) -> str:
        """Generate a world/realm name."""
        prefixes = [
            'Heavenly', 'Eternal', 'Divine', 'Mystic', 'Jade',
            'Golden', 'Silver', 'Azure', 'Crimson', 'Void'
        ]
        suffixes = [
            'Realm', 'World', 'Domain', 'Plane', 'Expanse'
        ]
        
        prefix = self.rng.choice(prefixes)
        suffix = self.rng.choice(suffixes)
        return f"{prefix} {suffix}"
