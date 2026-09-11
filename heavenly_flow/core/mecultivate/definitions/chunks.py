"""Author-written province modules used by the B4 assembler.

A chunk is not a square room and not a generated quest.  It is a geographic
identity with placement sockets, terrain rules and a future painted asset.
The assembler decides where the identity appears; world content is attached to
stable socket ids and moves with it.
"""

from __future__ import annotations

from dataclasses import dataclass


ANSWER_DANTIAN = "dantian"
ANSWER_BONES = "bones"
ANSWER_BLOOD = "blood"
ANSWER_CATEGORIES = frozenset((ANSWER_DANTIAN, ANSWER_BONES, ANSWER_BLOOD))

TERRAIN_LAND = "land"
TERRAIN_HILLS = "hills"
TERRAIN_KINDS = frozenset((TERRAIN_LAND, TERRAIN_HILLS))


@dataclass(frozen=True)
class PlacementSocket:
    socket_id: str
    kind: str
    local_x: float
    local_y: float
    tags: tuple[str, ...] = ()


@dataclass(frozen=True)
class ChunkDefinition:
    definition_id: str
    role: str
    name: str
    biome: str
    terrain_kind: str
    palette: str
    tags: tuple[str, ...]
    answer_categories: tuple[str, ...]
    sockets: tuple[PlacementSocket, ...]
    asset_filename: str
    texture_budget_kib: int = 1900


def _socket(socket_id: str, kind: str, x: float, y: float, *tags: str) -> PlacementSocket:
    return PlacementSocket(socket_id, kind, x, y, tuple(tags))


CHUNKS: tuple[ChunkDefinition, ...] = (
    ChunkDefinition(
        "home_lowland", "home", "Родная низина", "reed_lowland", TERRAIN_LAND,
        "#8d9b78", ("water", "reeds", "settlement", "start"), (),
        (
            _socket("home", "place", -0.02, 0.04, "known", "start"),
            _socket("hermit", "opportunity", -0.08, -0.05, "principle"),
            _socket("waystone", "waypoint", 0.07, 0.02, "road"),
        ),
        "home-lowland.png",
    ),
    ChunkDefinition(
        "stone_ridge", "ridge", "Каменный кряж", "quarry_ridge", TERRAIN_HILLS,
        "#777765", ("stone", "quarry", "mount", "ore"), (ANSWER_BONES,),
        (
            _socket("quarry", "place", -0.02, 0.03, "known", "trade"),
            _socket("mount", "opportunity", 0.025, 0.005, "travel"),
            _socket("quarry_smoke", "waypoint", -0.08, 0.06, "road"),
        ),
        "stone-ridge.png",
    ),
    ChunkDefinition(
        "river_crossing", "crossing", "Речная переправа", "river_ford", TERRAIN_LAND,
        "#799998", ("river", "ford", "roads", "trade"), (ANSWER_DANTIAN,),
        (
            _socket("ford", "place", 0.00, 0.00, "known", "road"),
            _socket("mirror", "opportunity", -0.075, -0.045, "dantian"),
            _socket("ford_mark", "waypoint", 0.06, 0.02, "road"),
        ),
        "river-crossing.png",
    ),
    ChunkDefinition(
        "bell_hills", "bells", "Колокольные холмы", "monastery_hills", TERRAIN_HILLS,
        "#74786b", ("hills", "ruins", "bell", "monastery"), (ANSWER_BONES,),
        (
            _socket("monastery", "opportunity", -0.01, -0.025, "bones", "trial"),
            _socket("bell_clue", "clue", 0.075, 0.055, "trail"),
            _socket("hill_edge", "waypoint", 0.10, 0.07, "road"),
        ),
        "bell-hills.png",
    ),
    ChunkDefinition(
        "spirit_ravines", "ravines", "Духовные распадки", "spring_ravines", TERRAIN_HILLS,
        "#6f9690", ("ravines", "spring", "mist", "qi"), (ANSWER_DANTIAN,),
        (
            _socket("spring", "opportunity", 0.02, -0.015, "dantian", "power"),
            _socket("spring_clue", "clue", -0.08, 0.05, "trail"),
            _socket("cold_gully", "waypoint", 0.09, 0.04, "offroad"),
        ),
        "spirit-ravines.png",
    ),
    ChunkDefinition(
        "trade_road", "trade", "Торговый тракт", "caravan_road", TERRAIN_LAND,
        "#9b8767", ("road", "caravan", "supplies", "bandits"), (ANSWER_BLOOD,),
        (
            _socket("city", "place", 0.04, -0.04, "city", "trade", "cultivation"),
            _socket("cache", "opportunity", 0.075, 0.045, "supplies"),
            _socket("ambush", "encounter", -0.025, -0.02, "combat", "blood"),
            _socket("burnt_camp", "waypoint", -0.09, 0.06, "road"),
        ),
        "trade-road.png",
    ),
    ChunkDefinition(
        "sect_border", "border", "Граница секты", "iron_grove", TERRAIN_HILLS,
        "#667b6a", ("grove", "boundary", "seals", "body"), (ANSWER_BONES,),
        (
            _socket("sect", "place", 0.03, -0.08, "sect", "mountain", "cultivation"),
            _socket("iron_grove", "opportunity", 0.025, -0.015, "bones", "trial"),
            _socket("boundary_stone", "waypoint", -0.08, 0.05, "border"),
        ),
        "sect-border.png",
    ),
    ChunkDefinition(
        "wild_mire", "mire", "Дикая топь", "gravewood_mire", TERRAIN_LAND,
        "#6f7565", ("mire", "gravewood", "kiln", "blood"), (ANSWER_BLOOD,),
        (
            _socket("kiln", "opportunity", 0.04, 0.015, "blood", "supplies"),
            _socket("mire_clue", "clue", -0.09, -0.02, "trail"),
            _socket("gravewood", "waypoint", 0.09, 0.065, "offroad"),
        ),
        "wild-mire.png",
    ),
)

_CHUNKS = {row.definition_id: row for row in CHUNKS}


def chunk(definition_id: str) -> ChunkDefinition | None:
    return _CHUNKS.get(definition_id)
