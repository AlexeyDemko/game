"""
World generator for Heavenly Flow.
Procedural generation based on GDD Section 4 and DevelopmentRules 2.4
"""

import random
import logging
from typing import Optional, List

from core.ids import new_instance_id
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
    
    def __init__(self, database: Database, seed: Optional[str] = None, rng=None):
        self.db = database
        
        # Initialize RNG with seed
        if rng is not None:
            self.seed = str(seed)
            self.rng = rng
        elif seed:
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

        # Step 4: concrete places that make geography playable
        places = self._generate_places(regions, sects)
        
        # Step 5: NPCs - generate some NPCs for the world
        npcs = self._generate_npcs(regions, sects, places)
        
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
            places=places,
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
        
        anchors = [
            (0.18, 0.36), (0.39, 0.25), (0.65, 0.30),
            (0.78, 0.58), (0.51, 0.70), (0.25, 0.65),
        ]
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
                map_x=anchors[i % len(anchors)][0],
                map_y=anchors[i % len(anchors)][1],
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
                'stable_id': new_instance_id("sect"),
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

    def _generate_places(self, regions: list[Region], sects: list[dict]) -> list:
        """Populate a compact map without turning every service into a marker."""
        from world.places import WorldPlace
        from systems.enemies import create_place_ecology

        places = []
        next_id = 1
        hubs = ["Jade Crossing", "Willow Rest", "Cloudmarket", "River Lantern", "Stone Bell", "Autumn Gate"]
        dangers = ["Howling Ravine", "Ashen Beastwood", "Drowned Catacombs", "Red Mist Hollow", "Broken Sword Field", "Whispering Fen"]
        landmarks = ["Moonwatch Peak", "Five-Colored Spring", "Silent Grotto", "Old Dragon Ridge", "Starfall Terrace", "Yin Mirror Lake"]

        for index, region in enumerate(regions):
            offsets = [(-0.045, 0.025), (0.055, 0.040), (0.015, -0.070), (-0.065, -0.045)]
            hub_kind = "city" if index in {1, 4} else "settlement"
            hub_services = ["Shop", "Quest Board", "Tavern"] if hub_kind == "city" else ["Shop", "Quest Board"]
            places.append(WorldPlace(
                next_id, hubs[index % len(hubs)], hub_kind, region.id,
                region.map_x + offsets[0][0], region.map_y + offsets[0][1],
                "A living crossroads where mortals, wanderers and low-realm cultivators exchange news.",
                services=hub_services,
            ))
            next_id += 1
            places.append(WorldPlace(
                next_id, dangers[index % len(dangers)], "danger", region.id,
                region.map_x + offsets[1][0], region.map_y + offsets[1][1],
                "An unstable wild place. Expeditions can bring resources, injuries or worse.",
                danger=min(10, region.danger_level + 1), services=["Expedition"],
            ))
            next_id += 1

            sect = next((row for row in sects if row["region_id"] == region.id), None)
            if sect:
                places.append(WorldPlace(
                    next_id, sect["name"], "sect", region.id,
                    region.map_x + offsets[2][0], region.map_y + offsets[2][1],
                    "A protected mountain gate. Outsiders are turned away until they prove their cultivation.",
                    services=["Sect Hall", "Pill Pavilion", "Scripture Hall"],
                    sect_id=sect["id"], access_realm=2,
                ))
                next_id += 1

            if region.hidden_locations:
                places.append(WorldPlace(
                    next_id, landmarks[index % len(landmarks)], "landmark", region.id,
                    region.map_x + offsets[3][0], region.map_y + offsets[3][1],
                    "A place where the land's spiritual character gathers into a visible omen.",
                    danger=region.danger_level, services=["Cultivation", "Discovery"],
                ))
                next_id += 1
        for place in places:
            place.enemy_populations = create_place_ecology(place, self.rng)
        return places
    
    def _generate_npcs(self, regions: list[Region], sects: list[dict], places: list) -> list:
        """Generate NPCs for the world (GDD 8.2)."""
        from characters.npc import NPC
        
        # M5 needs all ten authored Reedfall cores in every valid seed. Larger
        # worlds still scale the procedural background with region count.
        num_npcs = min(20, max(10, len(regions) * 3))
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
            region_places = [place for place in places if place.region_id == region.id]
            sect_place = next((
                place for place in region_places
                if sect_id is not None and place.kind == "sect" and place.sect_id == sect_id
            ), None)
            public_places = [place for place in region_places if place.kind in {"city", "settlement"}]
            npc.current_place_id = (
                sect_place.id if sect_place
                else self.rng.choice(public_places or region_places).id if region_places
                else None
            )
            
            npcs.append(npc)
        
        # GDD 8.5: a few NPCs have unusually high narrative potential. The
        # player does not automatically know who they are.
        for npc in self.rng.sample(npcs, min(3, len(npcs))):
            npc.is_fated = True
            npc.assign_fate_profile(force_fated=True)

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
        
        # Regions and sects reference each other. Insert the geography without
        # controllers first, then factions, then wire control in a final pass.
        # This also keeps repeated worlds coherent when SQLite auto IDs no longer
        # happen to match the simulation's small per-world IDs.
        region_db_ids = {}
        for region in world.regions:
            cursor.execute("""
                INSERT INTO regions (name, type, qi_density, element, danger_level, controller_id, parent_world)
                VALUES (?, ?, ?, ?, ?, NULL, 1)
            """, (
                region.name, region.type, region.qi_density,
                region.element, region.danger_level
            ))
            region_db_ids[region.id] = cursor.lastrowid
        
        # Save sects
        sect_db_ids = {}
        for sect in world.sects:
            cursor.execute("""
                INSERT INTO sects (name, philosophy, speciality, character, region_id, reputation, resources_spirit_stones)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                sect['name'], sect['philosophy'], sect['speciality'],
                sect['character'], region_db_ids.get(sect['region_id']), sect['reputation'],
                sect['resources_spirit_stones']
            ))
            sect_db_ids[sect['id']] = cursor.lastrowid

        for region in world.regions:
            controller_db_id = sect_db_ids.get(region.controller_id)
            if controller_db_id:
                cursor.execute(
                    "UPDATE regions SET controller_id = ? WHERE id = ?",
                    (controller_db_id, region_db_ids[region.id]),
                )
        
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
        places: Optional[list] = None,
    ):
        self.name = name
        self.seed = seed
        self.era = era
        self.qi_density = qi_density
        self.aggressiveness = aggressiveness
        self.regions = regions
        self.sects = sects
        self.npcs = npcs or []  # List of NPC objects
        self.places = places or []
        
        # Legacy generosity and other world rules (GDD 3.3)
        self.legacy_generosity = 5
        self.sect_stability = 5
        self.has_demons = False
        self.heavenly_law = 5

        # Iteration 3 systemic world continuity. Deceased NPCs remain in npcs;
        # new generations receive monotonically increasing IDs.
        self.next_npc_id = max((npc.id for npc in self.npcs), default=0) + 1
        self.generation = 1
        self.sect_relations = {}
        self.active_wars = set()
        for sect in self.sects:
            sect.setdefault('leader_id', None)
            sect.setdefault('leader_name', 'Vacant')
            sect.setdefault('leadership_changes', 0)
        for i, sect_a in enumerate(self.sects):
            for sect_b in self.sects[i + 1:]:
                key = tuple(sorted((int(sect_a['id']), int(sect_b['id']))))
                self.sect_relations[key] = random.randint(-12, 12)
        # Give each generated sect at least one visible territorial foothold.
        for index, region in enumerate(self.regions):
            if self.sects and region.controller_id is None:
                region.controller_id = self.sects[index % len(self.sects)]['id']
        # Establish first masters from the generated living membership.
        self._refresh_sect_state(0)

    def get_place(self, place_id: int):
        return next((place for place in self.places if place.id == int(place_id)), None)
    
    def spawn_new_npc(self):
        """Create a new mortal generation without deleting historical characters."""
        from characters.npc import NPC
        surnames = ["Zhang", "Li", "Wang", "Liu", "Chen", "Zhao", "Sun", "Wu", "Xu", "Hua", "Feng", "Guo", "He", "Jiang", "Kong", "Bai", "Mo", "Yan", "Ling", "Qin"]
        given = ["Wei", "Fang", "Qiang", "Jing", "Yu", "Min", "Tao", "Lan", "Mei", "Xiao", "Feng", "Ling", "Yun", "Ming", "Rui", "An", "Shen", "Jie", "Yue", "Han"]
        region = random.choice(self.regions)
        sect_id = random.choice(self.sects)['id'] if self.sects and random.random() < 0.42 else None
        npc = NPC(
            id=self.next_npc_id,
            name=f"{random.choice(surnames)} {random.choice(given)}",
            age=random.randint(16, 28),
            region_id=region.id,
            sect_id=sect_id,
            talent=max(10, min(96, int(random.gauss(34, 17)))),
            luck=max(8, min(98, int(random.gauss(50, 20)))),
        )
        region_places = [place for place in self.places if place.region_id == region.id]
        sect_place = next((
            place for place in region_places
            if sect_id is not None and place.kind == "sect" and place.sect_id == sect_id
        ), None)
        public_places = [place for place in region_places if place.kind in {"city", "settlement"}]
        npc.current_place_id = (
            sect_place.id if sect_place
            else random.choice(public_places or region_places).id if region_places
            else None
        )
        self.next_npc_id += 1
        # Truly exceptional new births are rare but keep the world capable of
        # producing future protagonists after old generations die.
        if random.random() < 0.035:
            npc.is_fated = True
            npc.assign_fate_profile(force_fated=True)
        self.npcs.append(npc)
        return npc

    def get_sect_name(self, sect_id):
        sect = next((row for row in self.sects if row.get('id') == sect_id), None)
        return sect.get('name', f'Sect {sect_id}') if sect else 'Unaffiliated'

    def simulate_personal_layer(self, tick: int, engine=None) -> dict:
        """Layer 4: Personal simulation (every tick)."""
        results = {'events': []}
        
        if not self.npcs:
            return results
        
        # Simulate each NPC (limit to avoid performance issues)
        import logging
        logger = logging.getLogger(__name__)
        
        # Simulate living cultivators, not merely the first generated rows.
        # Dead NPCs remain in history/Fates, while new generations continue to act.
        living_npcs = [npc for npc in self.npcs if npc.is_alive]
        for npc in living_npcs[:20]:  # bounded for MVP performance
            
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
                'places': self.places,
                'region_places': {
                    region.id: [place.id for place in self.places if place.region_id == region.id]
                    for region in self.regions
                },
                'cultivation_system': getattr(engine, 'cultivation_system', None) if engine else None,
                'engine': engine,
                'aggressiveness': self.aggressiveness,
            }
            
            # M5 replaces hourly random action rolls with a scheduled planner.
            # Isolated world tests without an engine keep the legacy fallback.
            intent_system = getattr(engine, 'npc_intent_system', None) if engine else None
            npc_result = (
                intent_system.tick(npc, self, engine, tick)
                if intent_system is not None
                else npc.tick(tick, world_state)
            )
            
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
    
    def _sect_rank_for(self, npc, sect: dict) -> str:
        if sect.get('leader_id') == npc.id:
            return "Sect Master"
        if npc.cultivation.stage >= 4:
            return "Grand Elder"
        if npc.cultivation.stage >= 3:
            return "Elder"
        if npc.cultivation.stage >= 2 or npc.cultivation.sublevel >= 7:
            return "Inner Disciple"
        return "Outer Disciple"

    def get_sect_rank(self, npc) -> str:
        if not npc or not npc.sect_id:
            return "Unaffiliated"
        sect = next((row for row in self.sects if row.get('id') == npc.sect_id), None)
        return self._sect_rank_for(npc, sect) if sect else "Unaffiliated"

    def _refresh_sect_state(self, tick: int = 0) -> list[dict]:
        """Update resources and leadership from the actual living membership."""
        events = []
        for sect in self.sects:
            sect_id = int(sect['id'])
            members = [npc for npc in self.npcs if npc.is_alive and npc.sect_id == sect_id]
            territories = sum(1 for region in self.regions if region.controller_id == sect_id)
            income = territories * 5 + max(0, len(members) // 3)
            upkeep = len(members)
            sect['resources_spirit_stones'] = max(0, int(sect.get('resources_spirit_stones', 0) + income - upkeep))

            candidate = max(
                members,
                key=lambda npc: (npc.cultivation.stage, npc.cultivation.sublevel, npc.talent, npc.fate_rank),
                default=None,
            )
            old_id = sect.get('leader_id')
            new_id = candidate.id if candidate else None
            if old_id != new_id:
                old_name = sect.get('leader_name', 'Vacant')
                sect['leader_id'] = new_id
                sect['leader_name'] = candidate.name if candidate else 'Vacant'
                if old_id is not None:
                    sect['leadership_changes'] = int(sect.get('leadership_changes', 0)) + 1
                    if candidate:
                        events.append({
                            'event_type': 'sect_succession',
                            'message': f"⌂ After the fall or departure of {old_name}, {candidate.name} rose as master of {sect['name']}.",
                            'data': {'sect_id': sect_id, 'leader_id': candidate.id, 'region_id': sect.get('region_id')},
                        })
                    else:
                        events.append({
                            'event_type': 'sect_crisis',
                            'message': f"⌂ {sect['name']} was left without a living master.",
                            'data': {'sect_id': sect_id, 'region_id': sect.get('region_id')},
                        })
        return events

    def simulate_faction_layer(self, tick: int = 0, engine=None) -> dict:
        """Slow sect diplomacy plus leadership/resources grounded in living NPCs."""
        results = {'events': self._refresh_sect_state(tick)}
        if len(self.sects) < 2 or random.random() > 0.08:
            return results
        sect_a, sect_b = random.sample(self.sects, 2)
        a_id, b_id = int(sect_a['id']), int(sect_b['id'])
        key = tuple(sorted((a_id, b_id)))
        relation = self.sect_relations.get(key, 0)
        same_character = sect_a.get('character') == sect_b.get('character')
        drift = random.randint(-6, 4) + (2 if same_character else -2) + int((5 - self.aggressiveness) / 3)
        relation = max(-100, min(100, relation + drift))
        self.sect_relations[key] = relation
        if relation <= -45 and key not in self.active_wars:
            self.active_wars.add(key)
            results['events'].append({
                'event_type': 'sect_war',
                'message': f"🔥 {sect_a['name']} and {sect_b['name']} entered open war after years of accumulating hostility.",
                'data': {'sect_a': a_id, 'sect_b': b_id, 'relation': relation, 'region_id': sect_a.get('region_id')},
            })
        elif relation >= -12 and key in self.active_wars and random.random() < 0.24:
            self.active_wars.discard(key)
            results['events'].append({
                'event_type': 'sect_peace',
                'message': f"🕊 {sect_a['name']} and {sect_b['name']} agreed to a fragile peace.",
                'data': {'sect_a': a_id, 'sect_b': b_id, 'relation': relation},
            })
        return results
    
    def simulate_regional_layer(self, tick: int = 0, engine=None) -> dict:
        """Wars occasionally change territorial control instead of being flavour text."""
        results = {'events': []}
        if not self.active_wars or not self.regions or random.random() > 0.18:
            return results
        a_id, b_id = random.choice(list(self.active_wars))
        contested = [region for region in self.regions if region.controller_id in {a_id, b_id}]
        if not contested:
            return results
        region = random.choice(contested)
        attacker = b_id if region.controller_id == a_id else a_id
        defender = region.controller_id
        living_a = sum(1 for npc in self.npcs if npc.is_alive and npc.sect_id == attacker)
        living_d = sum(1 for npc in self.npcs if npc.is_alive and npc.sect_id == defender)
        chance = 0.34 + (living_a - living_d) * 0.025
        if random.random() < max(0.12, min(0.72, chance)):
            region.controller_id = attacker
            results['events'].append({
                'event_type': 'territory_shift',
                'message': f"⚑ {self.get_sect_name(attacker)} seized influence over {region.name} from {self.get_sect_name(defender)}.",
                'data': {'region_id': region.id, 'old_controller': defender, 'new_controller': attacker},
            })
        return results
    
    def simulate_cosmological_layer(self) -> dict:
        """Layer 1: Cosmological simulation (every 1000 ticks)."""
        results = {'events': []}
        # Implemented post-MVP
        logger = logging.getLogger(__name__)
        logger.debug("Simulating cosmological layer")
        return results
