"""
World generator for Heavenly Flow.
Procedural generation based on GDD Section 4 and DevelopmentRules 2.4
"""

import random
import logging
from typing import Optional, List

from data.database import Database
from world.regions import Region


logger = logging.getLogger(__name__)


class WorldGenerator:
    """
    Procedural world generator.
    
    Implements GDD 4.2 algorithm:
    1. Cosmological framework
    2. Geography (regions)
    3. Factions (sects)
    4. NPCs
    5. Legacies
    6. Initial conflicts
    """
    
    # Name generation syllables (GDD 4.4)
    WORLD_NAME_PREFIXES = [
        "Heavenly", "Eternal", "Divine", "Mystic", "Jade",
        "Golden", "Silver", "Azure", "Crimson", "Void"
    ]
    
    WORLD_NAME_SUFFIXES = [
        "Realm", "World", "Domain", "Plane", "Expanse"
    ]
    
    REGION_PREFIXES = [
        "Northern", "Southern", "Eastern", "Western", "Central",
        "Upper", "Lower", "Inner", "Outer", "Ancient"
    ]
    
    REGION_ROOTS = [
        "Peak", "Valley", "River", "Sea", "Forest",
        "Desert", "Plain", "Lake", "Cliff", "Cave"
    ]
    
    SECT_PREFIXES = [
        "Heavenly", "Dark", "Emerald", "Golden", "Jade",
        "Iron", "Blood", "Spirit", "Cloud", "Thunder"
    ]
    
    SECT_ROOTS = [
        "Sword", "Lotus", "Dragon", "Phoenix", "Tiger",
        "Crane", "Snake", "Demon", "Immortal", "Mystic"
    ]
    
    SECT_SUFFIXES = [
        "Sect", "Order", "Pavilion", "Hall", "Gate"
    ]
    
    def __init__(self, database: Database, seed: Optional[str] = None):
        self.db = database
        
        # Initialize RNG with seed
        if seed:
            self.rng = random.Random(seed)
            self.seed = seed
        else:
            self.seed = str(random.randint(1000000, 9999999))
            self.rng = random.Random(self.seed)
        
        logger.info(f"WorldGenerator initialized with seed: {self.seed}")
    
    def generate_world(self, engine=None) -> 'World':
        """
        Generate a complete world.
        
        Args:
            engine: Optional GameEngine reference for event logging
            
        Returns:
            World object with all generated data
        """
        logger.info("Generating world...")
        
        # Step 1: Cosmological framework
        world_settings = self._generate_cosmology()
        
        # Step 2: Geography
        regions = self._generate_geography(world_settings)
        
        # Step 3: Factions
        sects = self._generate_factions(regions)
        
        # Step 4: NPCs - generate some NPCs for the world
        npcs = self._generate_npcs(regions, sects)
        
        # Create World object
        world = World(
            name=world_settings['name'],
            seed=self.seed,
            era=world_settings['era'],
            qi_density=world_settings['qi_density'],
            aggressiveness=world_settings['aggressiveness'],
            regions=regions,
            sects=sects,
            npcs=npcs,
        )
        
        # Save to database
        self._save_world(world)
        
        # Log world generation event
        if engine:
            engine.add_event(
                event_type="world",
                message=f"World '{world.name}' created in the {world_settings['era']} era",
                data={
                    'world_name': world.name,
                    'era': world_settings['era'],
                    'qi_density': world_settings['qi_density'],
                    'num_regions': len(regions),
                    'num_sects': len(sects)
                }
            )
            
            # Log region creation events
            for region in regions[:3]:  # First 3 regions
                engine.add_event(
                    event_type="exploration",
                    message=f"Region discovered: {region.name} ({region.type})",
                    data={'region': region.name, 'type': region.type}
                )
            
            # Log sect creation events
            for sect in sects[:3]:  # First 3 sects
                engine.add_event(
                    event_type="sect",
                    message=f"Sect established: {sect['name']} ({sect['philosophy']})",
                    data={'sect': sect['name'], 'philosophy': sect['philosophy']}
                )
        
        logger.info(f"World '{world.name}' generated successfully")
        return world
    
    def _generate_cosmology(self) -> dict:
        """Generate cosmological framework (GDD 4.2 Step 1)."""
        eras = ['Dawn of Qi', 'Flourishing Age', 'Decline', 'Resurgence']
        
        return {
            'name': self._generate_world_name(),
            'era': self.rng.choice(eras),
            'qi_density': self.rng.randint(3, 8),
            'aggressiveness': self.rng.randint(3, 7),
            'legacy_generosity': self.rng.randint(4, 7),
            'sect_stability': self.rng.randint(4, 6),
            'has_demons': self.rng.randint(0, 1),
            'heavenly_law': self.rng.randint(4, 6),
        }
    
    def _generate_world_name(self) -> str:
        """Generate procedural world name."""
        prefix = self.rng.choice(self.WORLD_NAME_PREFIXES)
        suffix = self.rng.choice(self.WORLD_NAME_SUFFIXES)
        return f"{prefix} {suffix}"
    
    def _generate_geography(self, world_settings: dict) -> list[Region]:
        """Generate regions (GDD 4.2 Step 2, GDD 5.2)."""
        from core.config import DEFAULT_WORLD_REGIONS
        
        num_regions = self.rng.randint(3, DEFAULT_WORLD_REGIONS)
        regions = []
        
        for i in range(num_regions):
            region = Region(
                id=i + 1,
                name=self._generate_region_name(),
                type=self.rng.choice(Region.LANDSCAPE_TYPES),
                qi_density=self.rng.randint(3, 9),
                element=self.rng.choice(Region.ELEMENTS[:-1]),  # Exclude 'None'
                danger_level=self.rng.randint(2, 8),
                resources=self._generate_resources(),
                hidden_locations=self.rng.randint(0, 2),
            )
            regions.append(region)
        
        # Create connections between regions (simple linear for MVP)
        for i in range(len(regions) - 1):
            regions[i].connections.append(regions[i + 1].id)
            regions[i + 1].connections.append(regions[i].id)
        
        return regions
    
    def _generate_region_name(self) -> str:
        """Generate procedural region name."""
        prefix = self.rng.choice(self.REGION_PREFIXES)
        root = self.rng.choice(self.REGION_ROOTS)
        return f"{prefix} {root}"
    
    def _generate_resources(self) -> list[str]:
        """Generate resource list for a region."""
        resource_pool = [
            'Spirit Stones', 'Fire Grass', 'Water Lotus', 'Iron Ore',
            'Wood Essence', 'Lightning Crystal', 'Earth Core', 'Moon Flower'
        ]
        num_resources = self.rng.randint(2, 4)
        return self.rng.sample(resource_pool, num_resources)
    
    def _generate_factions(self, regions: list[Region]) -> list[dict]:
        """Generate sects (GDD 4.2 Step 3, GDD 10.2)."""
        from core.config import DEFAULT_WORLD_SECTS
        
        num_sects = min(DEFAULT_WORLD_SECTS, len(regions))
        sects = []
        
        philosophies = ['Sword', 'Body', 'Soul', 'Elements', 'Alchemy', 'Demon']
        characters = ['Righteous', 'Neutral', 'Demonic']
        
        used_regions = set()
        
        for i in range(num_sects):
            # Pick a region not yet used
            available_regions = [r for r in regions if r.id not in used_regions]
            if not available_regions:
                break
            
            region = self.rng.choice(available_regions)
            used_regions.add(region.id)
            
            sect = {
                'id': i + 1,
                'name': self._generate_sect_name(),
                'philosophy': self.rng.choice(philosophies),
                'speciality': self.rng.choice(['Cultivation', 'Combat', 'Crafting', 'Research']),
                'character': self.rng.choice(characters),
                'region_id': region.id,
                'reputation': self.rng.randint(-20, 20),
                'resources_spirit_stones': self.rng.randint(100, 500),
            }
            sects.append(sect)
        
        return sects
    
    def _generate_sect_name(self) -> str:
        """Generate procedural sect name."""
        prefix = self.rng.choice(self.SECT_PREFIXES)
        root = self.rng.choice(self.SECT_ROOTS)
        suffix = self.rng.choice(self.SECT_SUFFIXES)
        return f"{prefix} {root} {suffix}"
    
    def _generate_npcs(self, regions: list[Region], sects: list[dict]) -> list:
        """Generate NPCs for the world (GDD 8.2)."""
        from characters.npc import NPC
        
        num_npcs = min(20, len(regions) * 3)  # Generate some NPCs based on world size
        npcs = []
        
        npc_names = [
            "Zhang Wei", "Li Fang", "Wang Qiang", "Liu Jing", "Chen Yu",
            "Zhao Min", "Sun Li", "Wu Tao", "Xu Lan", "Hua Mei",
            "Feng Xiao", "Guo Feng", "He Ling", "Jiang Yun", "Kong Ming"
        ]
        
        generated_names = self.rng.sample(npc_names, min(num_npcs, len(npc_names)))

        for i in range(num_npcs):
            # Pick a random region
            region = self.rng.choice(regions)
            
            # Determine if NPC belongs to a sect
            sect_id = None
            if sects and self.rng.random() < 0.5:  # 50% chance to be in a sect
                sect = self.rng.choice(sects)
                sect_id = sect['id']
            
            # Create NPC with varied talent
            talent = max(10, min(80, int(self.rng.gauss(30, 15))))
            
            npc = NPC(
                id=i + 1,
                name=generated_names[i % len(generated_names)],
                region_id=region.id,
                sect_id=sect_id,
                talent=talent,
                luck=max(10, min(90, int(self.rng.gauss(50, 18)))),
            )
            
            npcs.append(npc)
        
        # GDD 8.5: a few NPCs have unusually high narrative potential. The
        # player does not automatically know who they are.
        for npc in self.rng.sample(npcs, min(3, len(npcs))):
            npc.is_fated = True

        logger.info(f"Generated {len(npcs)} NPCs")
        return npcs
    
    def _save_world(self, world: 'World') -> None:
        """Save generated world to database."""
        cursor = self.db.connection.cursor()
        
        # Save world settings
        cursor.execute("""
            INSERT OR REPLACE INTO world_settings 
            (id, seed, name, era, qi_density, aggressiveness, legacy_generosity, sect_stability, has_demons, heavenly_law)
            VALUES (1, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            world.seed, world.name, world.era, world.qi_density,
            world.aggressiveness, world.legacy_generosity,
            world.sect_stability, world.has_demons, world.heavenly_law
        ))
        
        # Save regions
        for region in world.regions:
            cursor.execute("""
                INSERT INTO regions (name, type, qi_density, element, danger_level, controller_id, parent_world)
                VALUES (?, ?, ?, ?, ?, ?, 1)
            """, (
                region.name, region.type, region.qi_density,
                region.element, region.danger_level, region.controller_id
            ))
        
        # Save sects
        for sect in world.sects:
            cursor.execute("""
                INSERT INTO sects (name, philosophy, speciality, character, region_id, reputation, resources_spirit_stones)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                sect['name'], sect['philosophy'], sect['speciality'],
                sect['character'], sect['region_id'], sect['reputation'],
                sect['resources_spirit_stones']
            ))
        
        self.db.commit()
        logger.info("World saved to database")


class World:
    """
    Container for world data.
    """
    
    def __init__(
        self,
        name: str,
        seed: str,
        era: str,
        qi_density: int,
        aggressiveness: int,
        regions: list[Region],
        sects: list[dict],
        npcs: Optional[list] = None,
    ):
        self.name = name
        self.seed = seed
        self.era = era
        self.qi_density = qi_density
        self.aggressiveness = aggressiveness
        self.regions = regions
        self.sects = sects
        self.npcs = npcs or []  # List of NPC objects
        
        # Legacy generosity and other world rules (GDD 3.3)
        self.legacy_generosity = 5
        self.sect_stability = 5
        self.has_demons = False
        self.heavenly_law = 5
    
    def simulate_personal_layer(self, tick: int, engine=None) -> dict:
        """Layer 4: Personal simulation (every tick)."""
        results = {'events': []}
        
        if not self.npcs:
            return results
        
        # Simulate each NPC (limit to avoid performance issues)
        import logging
        logger = logging.getLogger(__name__)
        
        for npc in self.npcs[:20]:  # Limit to 20 NPCs per tick for MVP
            if not npc.is_alive:
                continue
            
            # Build world state for NPC
            region_qi = {}
            for region in self.regions:
                region_qi[region.id] = region.qi_density
            
            world_state = {
                'current_tick': tick,
                'region_qi_density': region_qi,
                'region_names': {region.id: region.name for region in self.regions},
                'region_danger': {region.id: region.danger_level for region in self.regions},
                'region_connections': {region.id: list(region.connections) for region in self.regions},
                'regions': self.regions,
                'sects': self.sects,
                'cultivation_system': getattr(engine, 'cultivation_system', None) if engine else None,
                'engine': engine,
                'aggressiveness': self.aggressiveness,
            }
            
            # NPC takes action
            npc_result = npc.tick(tick, world_state)
            
            # Convert NPC events to engine event format
            for event in npc_result.get('events', []):
                results['events'].append({
                    'event_type': event.get('type', 'npc_action'),
                    'message': event.get('message', ''),
                    'data': {
                        **event.get('data', {}),
                        'character_id': npc.id,
                        'character_name': npc.name,
                    }
                })
        
        return results
    
    def simulate_faction_layer(self) -> dict:
        """Layer 3: Faction simulation (every 10 ticks)."""
        results = {'events': []}
        # Implemented in Iteration 3
        logger = logging.getLogger(__name__)
        logger.debug("Simulating faction layer")
        return results
    
    def simulate_regional_layer(self) -> dict:
        """Layer 2: Regional simulation (every 100 ticks)."""
        results = {'events': []}
        # Implemented in Iteration 3
        logger = logging.getLogger(__name__)
        logger.debug("Simulating regional layer")
        return results
    
    def simulate_cosmological_layer(self) -> dict:
        """Layer 1: Cosmological simulation (every 1000 ticks)."""
        results = {'events': []}
        # Implemented post-MVP
        logger = logging.getLogger(__name__)
        logger.debug("Simulating cosmological layer")
        return results
