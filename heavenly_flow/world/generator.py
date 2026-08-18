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
        routes = self._generate_routes(places)
        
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
            routes=routes,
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
        """Build the authored M8 vertical-slice province."""
        return [Region(
            id=1, name="Reedfall Basin", type="River Basin",
            qi_density=5, element="Water", danger_level=3,
            resources=["Bitter Reed", "Moon Dew", "Iron Sand", "Marsh Resin"],
            hidden_locations=1, map_x=0.50, map_y=0.50,
        )]
    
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
        """The first province has one internally divided local power."""
        return [{
            "id": 1, "stable_id": new_instance_id("sect"),
            "name": "Verdant Reed Sect", "name_ru": "Секта Изумрудного Тростника",
            "philosophy": "Elements", "speciality": "Cultivation",
            "character": "Righteous", "region_id": 1, "reputation": -5,
            "resources_spirit_stones": 280,
        }]
    
    def _generate_sect_name(self) -> str:
        """Generate procedural sect name."""
        prefix = self.rng.choice(self.SECT_PREFIXES)
        root = self.rng.choice(self.SECT_ROOTS)
        suffix = self.rng.choice(self.SECT_SUFFIXES)
        return f"{prefix} {root} {suffix}"

    def _generate_places(self, regions: list[Region], sects: list[dict]) -> list:
        """Seven authored places; services remain inside places, never markers."""
        from world.places import WorldPlace
        from systems.enemies import create_place_ecology

        rows = (
            (1, "place.reedbank_hamlet", "Reedbank Hamlet", "Тростниковая Заводь", "settlement", .49, .68, 1,
             ["Shop", "Quest Board", "Clinic"], "A hungry riverside hamlet whose broken irrigation gate is more important than any hero.", "Голодное селение у реки, где сломанные шлюзы важнее подвигов любого героя.", True, 1),
            (2, "place.jadebridge_city", "Jadebridge City", "Нефритовый Мост", "city", .54, .49, 2,
             ["Shop", "Quest Board", "Tavern", "Registry"], "A toll city profiting from every delayed caravan and every disputed seal.", "Город пошлин, наживающийся на задержанных караванах и спорных печатях.", True, 1),
            (3, "place.verdant_reed_sect", "Verdant Reed Sect", "Секта Изумрудного Тростника", "sect", .28, .55, 4,
             ["Sect Hall", "Pill Pavilion", "Scripture Hall"], "A guarded mountain gate split between reform, duty and fear of losing its gardens.", "Охраняемые горные врата, разрываемые между реформой, долгом и страхом потерять сады.", False, 2),
            (4, "place.siltwood_marsh", "Siltwood Marsh", "Илистые Топи", "danger", .78, .72, 3,
             ["Expedition", "Night Harvest"], "A living wetland pressed by migrating beasts and a harvest already promised elsewhere.", "Живые топи, куда вытеснены звери и чей ночной урожай уже кому-то обещан.", False, 1),
            (5, "place.dawnspine_ridge", "Dawnspine Ridge", "Хребет Рассвета", "landmark", .57, .18, 5,
             ["Cultivation", "Pilgrimage"], "A wind-cut ridge where storm glass records changes in the basin's spiritual pressure.", "Продуваемый ветрами хребет, где грозовое стекло хранит следы перемен духовного давления.", False, 1),
            (6, "place.hollow_iron_quarry", "Hollow-Iron Quarry", "Каменоломня Полого Железа", "danger", .80, .31, 4,
             ["Quarry Shift", "Tailings Gather"], "A worked-out mine made dangerous by the Metal vein it removed from the five-line cycle.", "Истощённая шахта, ставшая опасной из-за вырванной из цикла жилы Металла.", False, 1),
            (7, "place.drowned_observatory", "Drowned Observatory", "Затопленная Обсерватория", "landmark", .23, .27, 6,
             ["Discovery", "Array Service"], "The sealed regulator where five ley-lines meet beneath black water.", "Запечатанный регулятор, где под чёрной водой сходятся пять духовных жил.", False, 1),
        )
        places = [WorldPlace(
            id=row[0], definition_id=row[1], name=row[2], name_ru=row[3], kind=row[4], region_id=1,
            map_x=row[5], map_y=row[6], danger=row[7], services=list(row[8]), description=row[9],
            description_ru=row[10], discovered=row[11], access_realm=row[12],
            sect_id=1 if row[4] == "sect" else None,
        ) for row in rows]
        for place in places:
            place.enemy_populations = create_place_ecology(place, self.rng)
        return places

    def _generate_routes(self, places: list) -> list:
        from world.places import WorldRoute
        by_definition = {row.definition_id: row.id for row in places}
        rows = (
            ("route.reedbank_jadebridge", "place.reedbank_hamlet", "place.jadebridge_city", "Reed Ferry Road", "Дорога Тростниковой Переправы", 22, 1, "river road", True, ((.50,.61),(.52,.56))),
            ("route.reedbank_siltwood", "place.reedbank_hamlet", "place.siltwood_marsh", "Siltwood Causeway", "Насыпь к Илистым Топям", 31, 2, "marsh causeway", False, ((.59,.69),(.69,.71))),
            ("route.reedbank_verdant", "place.reedbank_hamlet", "place.verdant_reed_sect", "Pilgrim Reed Path", "Тростниковая Тропа Паломников", 38, 2, "foothill path", False, ((.42,.65),(.34,.61))),
            ("route.jadebridge_verdant", "place.jadebridge_city", "place.verdant_reed_sect", "Garden Levy Road", "Дорога Садовой Десятины", 29, 2, "terraced road", False, ((.44,.50),(.35,.52))),
            ("route.jadebridge_quarry", "place.jadebridge_city", "place.hollow_iron_quarry", "North Shaft Road", "Дорога Северной Шахты", 34, 2, "cart road", False, ((.63,.43),(.72,.36))),
            ("route.quarry_dawnspine", "place.hollow_iron_quarry", "place.dawnspine_ridge", "Broken Metal Stair", "Расколотая Лестница Металла", 46, 4, "mountain stair", False, ((.72,.27),(.64,.21))),
            ("route.dawnspine_observatory", "place.dawnspine_ridge", "place.drowned_observatory", "Five-Line Traverse", "Переход Пяти Жил", 58, 5, "high traverse", False, ((.47,.17),(.34,.21))),
            ("route.siltwood_observatory", "place.siltwood_marsh", "place.drowned_observatory", "Drowned Weir Track", "Тропа Затопленной Плотины", 64, 4, "flooded track", False, ((.62,.63),(.44,.49),(.31,.36))),
            ("route.verdant_observatory", "place.verdant_reed_sect", "place.drowned_observatory", "Old Garden Aqueduct", "Старый Садовый Акведук", 35, 3, "aqueduct", False, ((.25,.45),(.24,.36))),
        )
        return [WorldRoute(
            route_id=row[0], from_place_id=by_definition[row[1]], to_place_id=by_definition[row[2]],
            name=row[3], name_ru=row[4], base_hours=row[5], danger_tier=row[6], terrain=row[7],
            discovered=row[8], waypoints=list(row[9]),
        ) for row in rows]
    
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
        routes: Optional[list] = None,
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
        self.routes = routes or []
        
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
        # M7 SectSystem establishes councils and succession from explicit roles.
        # World keeps only a compatibility projection for map/controller reads.

    def get_place(self, place_id: int):
        return next((place for place in self.places if place.id == int(place_id)), None)

    def get_place_by_definition(self, definition_id: str):
        return next((place for place in self.places if place.definition_id == str(definition_id)), None)

    def route_plan(self, from_place_id: int, to_place_id: int, discovered_only: bool = True) -> list:
        """Return the lowest-hour open path between two places."""
        import heapq
        start, goal = int(from_place_id), int(to_place_id)
        frontier = [(0, start, [])]
        best = {start: 0}
        while frontier:
            cost, place_id, path = heapq.heappop(frontier)
            if place_id == goal:
                return path
            if cost != best.get(place_id):
                continue
            for route in self.routes:
                if not route.open or discovered_only and not route.discovered:
                    continue
                other = route.other(place_id)
                if other is None:
                    continue
                next_cost = cost + int(route.base_hours)
                if next_cost < best.get(other, 10 ** 9):
                    best[other] = next_cost
                    heapq.heappush(frontier, (next_cost, other, path + [route]))
        return []
    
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
        """Compatibility shim; M7 SectSystem is the only mutable faction path."""
        return []

    def simulate_faction_layer(self, tick: int = 0, engine=None) -> dict:
        """Compatibility query; random relation drift was retired in M7."""
        system = getattr(engine, 'sect_system', None) if engine else None
        return {'events': system.update(tick, self) if system else []}
    
    def simulate_regional_layer(self, tick: int = 0, engine=None) -> dict:
        """Territory changes now require an explicit conflict/story consequence."""
        return {'events': []}
    
    def simulate_cosmological_layer(self) -> dict:
        """Layer 1: Cosmological simulation (every 1000 ticks)."""
        results = {'events': []}
        # Implemented post-MVP
        logger = logging.getLogger(__name__)
        logger.debug("Simulating cosmological layer")
        return results
