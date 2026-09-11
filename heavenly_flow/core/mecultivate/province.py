"""B4 province assembly from eight author-written geographic chunks.

The algorithm chooses, moves and connects authored modules.  It does not draw
terrain or invent prose.  A province is world truth: QML receives geometry and
only separately receives the names the hero has actually learned.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
import math
from typing import Iterable

from core.mecultivate import prototype_content as content
from core.mecultivate.definitions.base_maps import BaseMapDefinition, base_map_for_layout
from core.mecultivate.definitions.landmarks import LANDMARKS, LandmarkDefinition
from core.mecultivate.definitions.chunks import (
    ANSWER_CATEGORIES,
    CHUNKS,
    TERRAIN_KINDS,
    ChunkDefinition,
)
from core.rng_streams import RngStreamRegistry


MIN_CHUNKS = 6
MAX_CHUNKS = 8
MAX_TEXTURE_BUDGET_KIB = 16 * 1024
CURATED_SEEDS = (
    "mecultivate-static-lowland",
    "mecultivate-static-ridge",
    "mecultivate-static-ford",
)
# Compatibility name for B4 tests/tools. Both seeds now intentionally share
# every fixed geographic coordinate; only their origins and world content vary.
SAME_BASE_SEEDS = CURATED_SEEDS[:2]
ORIGIN_CONTENT_BY_SEED = {
    CURATED_SEEDS[0]: "reed_bay",
    CURATED_SEEDS[1]: "grey_quarry",
    CURATED_SEEDS[2]: "quiet_ford",
}
TEMPORARY_BASE_MAP_ASSET = "reedfall-living-ink-base.png"

CORE_CHUNKS = (
    "home_lowland",
    "stone_ridge",
    "river_crossing",
    "bell_hills",
    "spirit_ravines",
    "wild_mire",
)
OPTIONAL_CHUNKS = ("trade_road", "sect_border")


@dataclass(frozen=True)
class LayoutSlot:
    slot_id: str
    x: float
    y: float
    rotation: float
    parent: int | None


@dataclass(frozen=True)
class LayoutDefinition:
    definition_id: str
    slots: tuple[LayoutSlot, ...]


@dataclass(frozen=True)
class ChunkInstance:
    instance_id: str
    definition: ChunkDefinition
    x: float
    y: float
    width: float
    height: float
    rotation: float
    parent_id: str
    slot_id: str

    def point(self, local_x: float, local_y: float) -> tuple[float, float]:
        angle = math.radians(self.rotation)
        rx = local_x * math.cos(angle) - local_y * math.sin(angle)
        ry = local_x * math.sin(angle) + local_y * math.cos(angle)
        return (_clamp(self.x + rx, 0.025, 0.975),
                _clamp(self.y + ry, 0.025, 0.975))

    def socket(self, socket_id: str) -> tuple[float, float]:
        definition = next((row for row in self.definition.sockets
                           if row.socket_id == socket_id), None)
        if definition is None:
            raise KeyError(f"{self.definition.definition_id}:{socket_id}")
        return self.point(definition.local_x, definition.local_y)


@dataclass(frozen=True)
class LandmarkInstance:
    definition: LandmarkDefinition
    x: float
    y: float


@dataclass(frozen=True)
class ProvinceMap:
    seed: str
    revision: int
    layout_id: str
    chunks: tuple[ChunkInstance, ...]
    roads: tuple[tuple[tuple[float, float], ...], ...]
    terrain_areas: tuple[content.TerrainArea, ...]
    places: tuple[content.Place, ...]
    opportunities: tuple[content.Opportunity, ...]
    rumors: tuple[content.Rumor, ...]
    clues: tuple[content.Clue, ...]
    waypoints: tuple[content.Waypoint, ...]
    pressures: tuple[content.WorldPressure, ...]
    landmarks: tuple[LandmarkInstance, ...]
    origin_id: str
    origin_name: str
    start_position: tuple[float, float]
    encounter_position: tuple[float, float] | None

    def chunk(self, definition_id: str) -> ChunkInstance | None:
        return next((row for row in self.chunks
                     if row.definition.definition_id == definition_id), None)

    def opportunity(self, definition_id: str) -> content.Opportunity | None:
        return next((row for row in self.opportunities
                     if row.definition_id == definition_id), None)

    def place(self, definition_id: str) -> content.Place | None:
        return next((row for row in self.places if row.definition_id == definition_id), None)

    def rumor(self, definition_id: str) -> content.Rumor | None:
        return next((row for row in self.rumors if row.definition_id == definition_id), None)

    def view(self) -> dict:
        base_map = base_map_for_layout(self.layout_id)
        return {
            "revision": self.revision,
            "layoutId": self.layout_id,
            "chunkCount": len(self.chunks),
            "textureBudgetKib": sum(row.definition.texture_budget_kib for row in self.chunks),
            "origin": {"id": self.origin_id, "name": self.origin_name},
            "baseMap": {
                "id": base_map.definition_id if base_map else "base_map.temporary",
                "asset": (base_map.target_asset_filename
                          if base_map else TEMPORARY_BASE_MAP_ASSET),
                "status": base_map.asset_status if base_map else "temporary",
                "aspectRatio": (round(base_map.aspect_ratio, 6)
                                if base_map else round(16.0 / 9.0, 6)),
                # Broad physical geography is visible. Stable IDs, names,
                # crossings and landmark sockets remain world truth only.
                "waterways": [
                    {
                        "width": round(row.width, 5),
                        "points": [{"x": round(x, 5), "y": round(y, 5)}
                                   for x, y in row.points],
                    }
                    for row in base_map.waterways
                ] if base_map else [],
            },
            "chunks": [
                {
                    "id": row.instance_id,
                    "x": round(row.x, 5),
                    "y": round(row.y, 5),
                    "width": round(row.width, 5),
                    "height": round(row.height, 5),
                    "rotation": round(row.rotation, 2),
                }
                for row in self.chunks
            ],
        }


LAYOUTS: tuple[LayoutDefinition, ...] = (
    LayoutDefinition("river_arc", (
        LayoutSlot("birth", 0.25, 0.72, -7, None),
        LayoutSlot("lower_ford", 0.45, 0.66, 5, 0),
        LayoutSlot("east_bank", 0.68, 0.70, -4, 1),
        LayoutSlot("east_height", 0.76, 0.48, 8, 2),
        LayoutSlot("north_fold", 0.63, 0.29, -8, 3),
        LayoutSlot("north_west", 0.39, 0.28, 4, 4),
        LayoutSlot("west_march", 0.20, 0.42, -5, 0),
        LayoutSlot("inner_vale", 0.48, 0.48, 2, 1),
    )),
    LayoutDefinition("ridge_spine", (
        LayoutSlot("birth", 0.69, 0.72, 6, None),
        LayoutSlot("south_pass", 0.49, 0.68, -5, 0),
        LayoutSlot("west_basin", 0.27, 0.64, 4, 1),
        LayoutSlot("west_height", 0.20, 0.41, -7, 2),
        LayoutSlot("high_spine", 0.37, 0.26, 7, 3),
        LayoutSlot("north_spring", 0.61, 0.28, -4, 4),
        LayoutSlot("east_mire", 0.78, 0.45, 5, 0),
        LayoutSlot("middle_road", 0.50, 0.47, -2, 1),
    )),
    LayoutDefinition("crosswinds", (
        LayoutSlot("birth", 0.23, 0.36, -4, None),
        LayoutSlot("west_road", 0.37, 0.54, 6, 0),
        LayoutSlot("south_water", 0.47, 0.73, -6, 1),
        LayoutSlot("middle", 0.56, 0.48, 3, 1),
        LayoutSlot("north_road", 0.50, 0.25, -3, 3),
        LayoutSlot("east_height", 0.73, 0.31, 7, 4),
        LayoutSlot("east_low", 0.78, 0.58, -5, 3),
        LayoutSlot("far_south", 0.68, 0.76, 4, 6),
    )),
)

_CHUNK_BY_ID = {row.definition_id: row for row in CHUNKS}
_LAYOUT_BY_ID = {row.definition_id: row for row in LAYOUTS}

PLACE_SOCKETS = {
    "reed_bay": ("home_lowland", "home"),
    "grey_quarry": ("stone_ridge", "quarry"),
    "quiet_ford": ("river_crossing", "ford"),
    "rivergate_city": ("trade_road", "city"),
    "cloud_step_sect": ("sect_border", "sect"),
}
OPPORTUNITY_SOCKETS = {
    "ruined_monastery": ("bell_hills", "monastery"),
    "spirit_spring": ("spirit_ravines", "spring"),
    "road_cache": ("trade_road", "cache"),
    "quarry_mount": ("stone_ridge", "mount"),
    "iron_grove": ("sect_border", "iron_grove"),
    "mirror_pond": ("river_crossing", "mirror"),
    "abandoned_kiln": ("wild_mire", "kiln"),
    "hermit_court": ("home_lowland", "hermit"),
}
WAYPOINT_SOCKETS = {
    "wp_milestone": ("home_lowland", "waystone"),
    "wp_quarry_smoke": ("stone_ridge", "quarry_smoke"),
    "wp_ford": ("river_crossing", "ford_mark"),
    "wp_north_turn": ("bell_hills", "hill_edge"),
    "wp_burnt_camp": ("trade_road", "burnt_camp"),
    "wp_hill_edge": ("bell_hills", "bell_clue"),
    "wp_east_gully": ("spirit_ravines", "cold_gully"),
    "wp_east_ridge": ("sect_border", "boundary_stone"),
}


def validate_definitions(definitions: Iterable[ChunkDefinition] = CHUNKS) -> list[str]:
    rows = tuple(definitions)
    problems: list[str] = []
    ids = [row.definition_id for row in rows]
    if len(rows) != 8:
        problems.append(f"expected 8 chunks, got {len(rows)}")
    if len(ids) != len(set(ids)):
        problems.append("duplicate chunk definition id")
    if len({row.role for row in rows}) != len(rows):
        problems.append("duplicate chunk role")
    if sum(row.texture_budget_kib for row in rows) > MAX_TEXTURE_BUDGET_KIB:
        problems.append("texture budget exceeds 16 MiB")
    covered: set[str] = set()
    for row in rows:
        if row.terrain_kind not in TERRAIN_KINDS:
            problems.append(f"{row.definition_id}: unknown terrain {row.terrain_kind}")
        socket_ids = [socket.socket_id for socket in row.sockets]
        if len(socket_ids) != len(set(socket_ids)):
            problems.append(f"{row.definition_id}: duplicate socket")
        if not row.sockets:
            problems.append(f"{row.definition_id}: no placement sockets")
        covered.update(row.answer_categories)
    missing = ANSWER_CATEGORIES - covered
    if missing:
        problems.append("missing answer categories: " + ", ".join(sorted(missing)))
    return problems


def assemble(seed: str) -> ProvinceMap:
    """Build one deterministic, connected province from six to eight chunks."""
    if validate_definitions():
        raise ValueError("invalid chunk definitions: " + "; ".join(validate_definitions()))
    registry = RngStreamRegistry(str(seed))
    rng = registry.stream("run.province")
    layout = _choose_layout(str(seed), rng)
    base_map = base_map_for_layout(layout.definition_id)
    count = _choose_count(str(seed), rng)

    optional = list(OPTIONAL_CHUNKS)
    rng.shuffle(optional)
    if str(seed) == CURATED_SEEDS[0]:
        optional = ["sect_border", "trade_road"]
    elif str(seed) == CURATED_SEEDS[1]:
        optional = ["trade_road", "sect_border"]
    chosen_ids = list(CORE_CHUNKS) + optional[:count - len(CORE_CHUNKS)]
    movable = chosen_ids[1:]
    rng.shuffle(movable)
    chosen_ids = ["home_lowland"] + movable

    assignments = _slot_assignments(chosen_ids, layout, base_map)
    instances: list[ChunkInstance] = []
    for index, (definition_id, slot) in enumerate(assignments):
        # A painted base has fixed geography.  Logical content may change by
        # seed, but the zones themselves must not jitter away from the art.
        fixed_geography = base_map is not None
        jitter_x = 0.0 if fixed_geography or str(seed) in CURATED_SEEDS else rng.uniform(-0.012, 0.012)
        jitter_y = 0.0 if fixed_geography or str(seed) in CURATED_SEEDS else rng.uniform(-0.010, 0.010)
        parent_id = _nearest_parent_id(instances, slot.x + jitter_x, slot.y + jitter_y)
        instances.append(ChunkInstance(
            f"chunk:{index}", _CHUNK_BY_ID[definition_id],
            _clamp(slot.x + jitter_x, 0.16, 0.84),
            _clamp(slot.y + jitter_y, 0.16, 0.84),
            0.36, 0.31, slot.rotation + rng.uniform(-2.0, 2.0), parent_id,
            slot.slot_id,
        ))

    by_definition = {row.definition.definition_id: row for row in instances}
    roads = (_base_map_roads(base_map) if base_map is not None
             else _roads(instances, layout))
    terrain = (_base_map_terrain(base_map) if base_map is not None
               else _chunk_terrain(instances))
    landmark_points = _landmark_points(str(seed), base_map, registry)
    origin_content_id = _choose_origin_content(str(seed), registry)
    places = _move_places(by_definition, landmark_points, origin_content_id)
    opportunities = _move_opportunities(by_definition, landmark_points)
    rumors = _move_rumors(opportunities, places)
    clues = _move_clues(by_definition, opportunities)
    waypoints = _move_waypoints(by_definition)
    opportunity_ids = {row.definition_id for row in opportunities}
    pressures = tuple(row for row in content.WORLD_PRESSURES
                      if row.target_id in opportunity_ids)
    present_content = ({row.definition_id for row in places}
                       | {row.definition_id for row in opportunities})
    landmarks = tuple(
        LandmarkInstance(definition, *landmark_points[definition.content_id])
        for definition in LANDMARKS
        if definition.content_id in present_content
        and definition.content_id in landmark_points
    )
    origin_place = next(row for row in places
                        if row.definition_id == origin_content_id)
    spawn = (origin_place.x, origin_place.y)
    encounter_chunk = by_definition.get("trade_road")
    encounter = encounter_chunk.socket("ambush") if encounter_chunk is not None else None

    province = ProvinceMap(
        str(seed), 5, layout.definition_id, tuple(instances), roads, terrain,
        places, opportunities, rumors, clues, waypoints, pressures, landmarks,
        origin_place.definition_id, origin_place.name, spawn, encounter,
    )
    problems = validate_province(province)
    if problems:
        raise ValueError("invalid assembled province: " + "; ".join(problems))
    return province


def validate_province(province: ProvinceMap) -> list[str]:
    problems: list[str] = []
    if not MIN_CHUNKS <= len(province.chunks) <= MAX_CHUNKS:
        problems.append("chunk count outside 6..8")
    ids = {row.instance_id for row in province.chunks}
    for row in province.chunks:
        if row.parent_id and row.parent_id not in ids:
            problems.append(f"{row.instance_id}: missing parent")
    reached = _reachable_chunk_ids(province.chunks)
    if reached != ids:
        problems.append("chunk graph is disconnected")
    home = province.chunk("home_lowland")
    if home is None or home.definition.terrain_kind != "land":
        problems.append("start chunk missing or impassable")
    categories = {category for row in province.chunks
                  for category in row.definition.answer_categories}
    missing = ANSWER_CATEGORIES - categories
    if missing:
        problems.append("required answers unreachable: " + ", ".join(sorted(missing)))
    if sum(row.definition.texture_budget_kib for row in province.chunks) > MAX_TEXTURE_BUDGET_KIB:
        problems.append("runtime texture budget exceeds 16 MiB")
    all_points = [province.start_position]
    all_points += [(row.x, row.y) for row in province.places]
    all_points += [(row.x, row.y) for row in province.opportunities]
    all_points += [(row.x, row.y) for row in province.clues]
    if any(not (0.0 <= x <= 1.0 and 0.0 <= y <= 1.0) for x, y in all_points):
        problems.append("content outside normalized map")
    return problems


def _choose_layout(seed: str, rng) -> LayoutDefinition:
    # Revision 6: geography is authored once. A seed changes the life that
    # begins on it, never the mountain range underneath it.
    return _LAYOUT_BY_ID["river_arc"]


def _choose_count(seed: str, rng) -> int:
    # The permanent map owns all authored macro-regions. Variation now lives
    # in origin/content state, not in deleting geography between runs.
    return MAX_CHUNKS


def _slot_assignments(chosen_ids: list[str], layout: LayoutDefinition,
                      base_map: BaseMapDefinition | None
                      ) -> list[tuple[str, LayoutSlot]]:
    """Assign roles to authored zones without exposing those zones to QML."""
    if base_map is None:
        return list(zip(chosen_ids, layout.slots[:len(chosen_ids)]))

    slots = {row.slot_id: row for row in layout.slots}
    zones = {row.definition_id: row for row in base_map.zones}
    preferred_slot_by_role: dict[str, str] = {}
    for socket in base_map.sockets:
        if socket.kind != "landmark":
            continue
        zone = zones[socket.zone_id]
        for role in socket.compatible_roles:
            preferred_slot_by_role.setdefault(role, zone.slot_id)

    used: set[str] = set()
    result: list[tuple[str, LayoutSlot]] = []
    for definition_id in chosen_ids:
        role = _CHUNK_BY_ID[definition_id].role
        preferred = preferred_slot_by_role.get(role, "")
        candidates = ([preferred] if preferred else []) + [
            zone.slot_id for zone in base_map.zones
            if role in zone.compatible_roles and zone.slot_id != preferred
        ]
        slot_id = next((candidate for candidate in candidates
                        if candidate in slots and candidate not in used), "")
        if not slot_id:
            raise ValueError(f"{base_map.definition_id}: no compatible zone for {role}")
        used.add(slot_id)
        result.append((definition_id, slots[slot_id]))
    return result


def _nearest_parent_id(instances: list[ChunkInstance], x: float, y: float) -> str:
    if not instances:
        return ""
    parent = min(instances, key=lambda row: math.hypot(row.x - x, row.y - y))
    return parent.instance_id


def _base_map_roads(base_map: BaseMapDefinition
                    ) -> tuple[tuple[tuple[float, float], ...], ...]:
    return tuple(row.points for row in base_map.route_corridors)


def _base_map_terrain(base_map: BaseMapDefinition
                      ) -> tuple[content.TerrainArea, ...]:
    hill_tags = {"hills", "mountains", "foothills", "ravines"}
    result: list[content.TerrainArea] = []
    for zone in base_map.zones:
        if not hill_tags.intersection(zone.terrain_tags):
            continue
        center_x = sum(point[0] for point in zone.polygon) / len(zone.polygon)
        center_y = sum(point[1] for point in zone.polygon) / len(zone.polygon)
        result.append(content.TerrainArea(
            f"terrain:{zone.definition_id}", "hills", center_x, center_y, 0.0,
            zone.polygon,
        ))
    return tuple(result)


def _chunk_terrain(instances: list[ChunkInstance]
                   ) -> tuple[content.TerrainArea, ...]:
    return tuple(
        content.TerrainArea(
            f"terrain:{row.instance_id}", row.definition.terrain_kind,
            row.x, row.y, min(row.width, row.height) * 0.43,
        )
        for row in instances if row.definition.terrain_kind != "land"
    )


def _roads(instances: list[ChunkInstance], layout: LayoutDefinition) -> tuple[tuple[tuple[float, float], ...], ...]:
    roads: list[tuple[tuple[float, float], ...]] = []
    for index, instance in enumerate(instances):
        parent = layout.slots[index].parent
        if parent is None or parent >= len(instances):
            continue
        first = instances[parent]
        dx, dy = instance.x - first.x, instance.y - first.y
        bend = 0.018 if index % 2 else -0.018
        mid = ((first.x + instance.x) * 0.5 - dy * bend,
               (first.y + instance.y) * 0.5 + dx * bend)
        roads.append(((first.x, first.y), mid, (instance.x, instance.y)))
    return tuple(roads)


def _landmark_points(seed: str, base_map: BaseMapDefinition | None,
                     registry: RngStreamRegistry) -> dict[str, tuple[float, float]]:
    """Fixed world: permanent landmarks never jump between safe variants."""
    if base_map is None:
        return {}
    result: dict[str, tuple[float, float]] = {}
    for definition in LANDMARKS:
        socket = next((row for row in base_map.sockets
                       if definition.role in row.compatible_roles), None)
        if socket is None:
            continue
        result[definition.content_id] = socket.point
    return result


def _choose_origin_content(seed: str, registry: RngStreamRegistry) -> str:
    if seed in ORIGIN_CONTENT_BY_SEED:
        return ORIGIN_CONTENT_BY_SEED[seed]
    return registry.stream("run.origin").choice(
        ("reed_bay", "grey_quarry", "quiet_ford"))


def _move_places(by_definition: dict[str, ChunkInstance],
                 landmark_points: dict[str, tuple[float, float]] | None = None,
                 origin_content_id: str = "reed_bay",
                 ) -> tuple[content.Place, ...]:
    moved: list[content.Place] = []
    landmark_points = landmark_points or {}
    for row in content.PLACES:
        ref = PLACE_SOCKETS.get(row.definition_id)
        instance = by_definition.get(ref[0]) if ref else None
        if instance is None:
            continue
        x, y = landmark_points.get(row.definition_id, instance.socket(ref[1]))
        moved.append(replace(row, x=x, y=y,
                             known_at_start=row.definition_id == origin_content_id))
    return tuple(moved)


def _move_opportunities(by_definition: dict[str, ChunkInstance],
                        landmark_points: dict[str, tuple[float, float]] | None = None
                        ) -> tuple[content.Opportunity, ...]:
    moved: list[content.Opportunity] = []
    landmark_points = landmark_points or {}
    for row in content.OPPORTUNITIES:
        ref = OPPORTUNITY_SOCKETS.get(row.definition_id)
        instance = by_definition.get(ref[0]) if ref else None
        if instance is None:
            continue
        x, y = landmark_points.get(row.definition_id, instance.socket(ref[1]))
        moved.append(replace(row, x=x, y=y))
    return tuple(moved)


def _move_rumors(opportunities: tuple[content.Opportunity, ...],
                 places: tuple[content.Place, ...]) -> tuple[content.Rumor, ...]:
    opportunities_by_id = {row.definition_id: row for row in opportunities}
    places_by_id = {row.definition_id: row for row in places}
    moved: list[content.Rumor] = []
    offsets = ((0.025, 0.018), (-0.020, 0.026), (0.018, -0.022))
    for index, row in enumerate(content.RUMORS):
        targets = places_by_id if row.target_kind == "place" else opportunities_by_id
        target = targets.get(row.opportunity_id)
        if target is None:
            continue
        ox, oy = offsets[index % len(offsets)]
        moved.append(replace(row, area_x=_clamp(target.x + ox, 0.03, 0.97),
                             area_y=_clamp(target.y + oy, 0.03, 0.97)))
    return tuple(moved)


def _move_clues(by_definition: dict[str, ChunkInstance],
                opportunities: tuple[content.Opportunity, ...]) -> tuple[content.Clue, ...]:
    targets = {row.definition_id: row for row in opportunities}
    moved: list[content.Clue] = []
    ordinal: dict[str, int] = {}
    for row in content.CLUES:
        target = targets.get(row.opportunity_id)
        ref = OPPORTUNITY_SOCKETS.get(row.opportunity_id)
        instance = by_definition.get(ref[0]) if ref else None
        if target is None or instance is None:
            continue
        index = ordinal.get(row.opportunity_id, 0)
        ordinal[row.opportunity_id] = index + 1
        sign = -1 if index % 2 == 0 else 1
        x, y = instance.point((target.x - instance.x) + sign * (0.055 + index * 0.015),
                              (target.y - instance.y) + 0.045 + index * 0.012)
        moved.append(replace(row, x=x, y=y))
    return tuple(moved)


def _move_waypoints(by_definition: dict[str, ChunkInstance]) -> tuple[content.Waypoint, ...]:
    moved: list[content.Waypoint] = []
    for row in content.WAYPOINTS:
        ref = WAYPOINT_SOCKETS.get(row.definition_id)
        instance = by_definition.get(ref[0]) if ref else None
        if instance is None:
            continue
        x, y = instance.socket(ref[1])
        moved.append(replace(row, x=x, y=y))
    return tuple(moved)


def _reachable_chunk_ids(chunks: tuple[ChunkInstance, ...]) -> set[str]:
    if not chunks:
        return set()
    children: dict[str, set[str]] = {row.instance_id: set() for row in chunks}
    for row in chunks:
        if row.parent_id:
            children[row.instance_id].add(row.parent_id)
            children[row.parent_id].add(row.instance_id)
    reached = {chunks[0].instance_id}
    frontier = list(reached)
    while frontier:
        current = frontier.pop()
        for neighbor in children[current] - reached:
            reached.add(neighbor)
            frontier.append(neighbor)
    return reached


def _clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, float(value)))
