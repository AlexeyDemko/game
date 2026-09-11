"""Authored geography templates for coherent MeCultivate province maps.

The old B4 renderer treated every logical chunk as a separate picture.  A base
map instead fixes the large geography once: water, valleys and crossings do not
move between seeds.  Runtime assembly may later assign compatible content to
the invisible zones and sockets, but it must not redraw the land.
"""

from __future__ import annotations

from dataclasses import dataclass


Point = tuple[float, float]


@dataclass(frozen=True)
class MapZoneDefinition:
    definition_id: str
    slot_id: str
    debug_label: str
    polygon: tuple[Point, ...]
    terrain_tags: tuple[str, ...]
    compatible_roles: tuple[str, ...]


@dataclass(frozen=True)
class WaterwayDefinition:
    definition_id: str
    width: float
    points: tuple[Point, ...]


@dataclass(frozen=True)
class CrossingDefinition:
    definition_id: str
    waterway_id: str
    debug_label: str
    point: Point


@dataclass(frozen=True)
class RouteCorridorDefinition:
    definition_id: str
    debug_label: str
    points: tuple[Point, ...]
    crossing_ids: tuple[str, ...] = ()


@dataclass(frozen=True)
class BaseMapSocketDefinition:
    definition_id: str
    zone_id: str
    kind: str
    debug_label: str
    point: Point
    compatible_roles: tuple[str, ...]
    variant_points: tuple[Point, ...] = ()


@dataclass(frozen=True)
class BaseMapDefinition:
    definition_id: str
    layout_id: str
    aspect_ratio: float
    target_asset_filename: str
    temporary_asset_filename: str
    asset_status: str
    zones: tuple[MapZoneDefinition, ...]
    waterways: tuple[WaterwayDefinition, ...]
    crossings: tuple[CrossingDefinition, ...]
    route_corridors: tuple[RouteCorridorDefinition, ...]
    sockets: tuple[BaseMapSocketDefinition, ...]


def _points(*values: tuple[float, float]) -> tuple[Point, ...]:
    return tuple((float(x), float(y)) for x, y in values)


RIVER_ARC = BaseMapDefinition(
    definition_id="base_map.river_arc",
    layout_id="river_arc",
    aspect_ratio=16.0 / 9.0,
    target_asset_filename="mecultivate/static-world-living-jade-v1.png",
    temporary_asset_filename="reedfall-living-ink-base.png",
    # The permanent 1+3 Living Ink / Celestial Jade world approved for the
    # static-map branch. Rivers and permanent roads belong to this painting;
    # normalized geometry below remains simulation truth and is not repainted.
    asset_status="production",
    zones=(
        MapZoneDefinition(
            "zone.river_arc.birth", "birth", "Z1 · родная низина",
            _points((0.04, 0.57), (0.31, 0.54), (0.42, 0.70),
                    (0.38, 0.96), (0.04, 0.96)),
            ("lowland", "reeds", "delta"), ("home",),
        ),
        MapZoneDefinition(
            "zone.river_arc.lower_ford", "lower_ford", "Z2 · нижняя переправа",
            _points((0.30, 0.50), (0.53, 0.49), (0.61, 0.69),
                    (0.54, 0.94), (0.37, 0.95), (0.41, 0.70)),
            ("river", "ford", "lowland"), ("crossing",),
        ),
        MapZoneDefinition(
            "zone.river_arc.east_bank", "east_bank", "Z3 · восточная заводь",
            _points((0.54, 0.55), (0.82, 0.52), (0.97, 0.64),
                    (0.97, 0.96), (0.55, 0.96)),
            ("wetland", "mire", "lowland"), ("mire", "trade"),
        ),
        MapZoneDefinition(
            "zone.river_arc.east_height", "east_height", "Z4 · восточные высоты",
            _points((0.67, 0.31), (0.97, 0.25), (0.97, 0.64),
                    (0.80, 0.55), (0.54, 0.56)),
            ("hills", "ravines", "spring"),
            ("ridge", "bells", "ravines", "border"),
        ),
        MapZoneDefinition(
            "zone.river_arc.north_fold", "north_fold", "Z5 · северная дуга",
            _points((0.43, 0.05), (0.78, 0.05), (0.91, 0.25),
                    (0.67, 0.34), (0.50, 0.30)),
            ("mountains", "hills", "mist"),
            ("bells", "ravines", "ridge", "border", "sect"),
        ),
        MapZoneDefinition(
            "zone.river_arc.north_west", "north_west", "Z6 · каменный северо-запад",
            _points((0.04, 0.05), (0.45, 0.05), (0.50, 0.30),
                    (0.32, 0.43), (0.04, 0.35)),
            ("mountains", "quarry", "hills"),
            ("ridge", "bells", "border", "ravines"),
        ),
        MapZoneDefinition(
            "zone.river_arc.west_march", "west_march", "Z7 · западная окраина",
            _points((0.04, 0.34), (0.32, 0.40), (0.36, 0.58),
                    (0.04, 0.61)),
            ("grove", "foothills", "road"),
            ("border", "trade", "mire", "ridge"),
        ),
        MapZoneDefinition(
            "zone.river_arc.inner_vale", "inner_vale", "Z8 · внутренняя долина",
            _points((0.30, 0.36), (0.50, 0.28), (0.69, 0.34),
                    (0.75, 0.55), (0.54, 0.62), (0.35, 0.56)),
            ("valley", "road", "riverbank"),
            ("trade", "ravines", "crossing", "mire", "city"),
        ),
    ),
    waterways=(
        WaterwayDefinition(
            "water.river_arc.main", 0.030,
            _points((0.58, 0.00), (0.56, 0.12), (0.60, 0.24),
                    (0.55, 0.36), (0.58, 0.47), (0.53, 0.55),
                    (0.51, 0.59), (0.49, 0.68), (0.55, 0.82), (0.59, 1.00)),
        ),
        WaterwayDefinition(
            "water.river_arc.west", 0.014,
            _points((0.05, 0.39), (0.18, 0.42), (0.29, 0.47),
                    (0.41, 0.51), (0.53, 0.55)),
        ),
        WaterwayDefinition(
            "water.river_arc.east", 0.012,
            _points((0.94, 0.28), (0.83, 0.31), (0.70, 0.34),
                    (0.63, 0.42), (0.58, 0.47)),
        ),
    ),
    crossings=(
        CrossingDefinition(
            "crossing.river_arc.lower_ford", "water.river_arc.main",
            "нижний брод", (0.49, 0.68),
        ),
        CrossingDefinition(
            "crossing.river_arc.stone_pass", "water.river_arc.main",
            "каменный переход", (0.55, 0.36),
        ),
        CrossingDefinition(
            "crossing.river_arc.west_causeway", "water.river_arc.west",
            "западная гать", (0.29, 0.47),
        ),
        CrossingDefinition(
            "crossing.river_arc.spring_steps", "water.river_arc.east",
            "ступени у ручья", (0.70, 0.34),
        ),
    ),
    route_corridors=(
        RouteCorridorDefinition(
            "route.river_arc.south", "южный тракт",
            _points((0.20, 0.76), (0.34, 0.72), (0.49, 0.68),
                    (0.65, 0.70), (0.82, 0.72)),
            ("crossing.river_arc.lower_ford",),
        ),
        RouteCorridorDefinition(
            "route.river_arc.west", "дорога вдоль западных склонов",
            _points((0.20, 0.76), (0.25, 0.60), (0.29, 0.47),
                    (0.34, 0.32), (0.43, 0.20)),
            ("crossing.river_arc.west_causeway",),
        ),
        RouteCorridorDefinition(
            "route.river_arc.central", "поперечный путь",
            _points((0.29, 0.47), (0.42, 0.42), (0.55, 0.36),
                    (0.70, 0.34), (0.82, 0.28)),
            ("crossing.river_arc.west_causeway",
             "crossing.river_arc.stone_pass",
             "crossing.river_arc.spring_steps"),
        ),
        RouteCorridorDefinition(
            "route.river_arc.inner", "дорога внутренней долины",
            _points((0.34, 0.32), (0.43, 0.37), (0.55, 0.36)),
            ("crossing.river_arc.stone_pass",),
        ),
        RouteCorridorDefinition(
            "route.river_arc.east", "восточная тропа",
            _points((0.70, 0.34), (0.73, 0.50), (0.82, 0.72)),
            ("crossing.river_arc.spring_steps",),
        ),
    ),
    sockets=(
        BaseMapSocketDefinition(
            "socket.river_arc.spawn", "zone.river_arc.birth", "spawn",
            "рождение", (0.20, 0.76), ("home",),
        ),
        BaseMapSocketDefinition(
            "socket.river_arc.home", "zone.river_arc.birth", "landmark",
            "родное поселение", (0.22, 0.73), ("home",),
        ),
        BaseMapSocketDefinition(
            "socket.river_arc.ford", "zone.river_arc.lower_ford", "landmark",
            "переправа", (0.49, 0.68), ("crossing",),
        ),
        BaseMapSocketDefinition(
            "socket.river_arc.quarry", "zone.river_arc.north_west", "landmark",
            "карьер", (0.30, 0.26), ("ridge",), _points((0.36, 0.24)),
        ),
        BaseMapSocketDefinition(
            "socket.river_arc.bell", "zone.river_arc.north_fold", "landmark",
            "руины с колоколом", (0.63, 0.19), ("bells",), _points((0.57, 0.16)),
        ),
        BaseMapSocketDefinition(
            "socket.river_arc.spring", "zone.river_arc.east_height", "landmark",
            "духовный источник", (0.83, 0.30), ("ravines",),
        ),
        BaseMapSocketDefinition(
            "socket.river_arc.caravan", "zone.river_arc.inner_vale", "landmark",
            "караванный привал", (0.43, 0.42), ("trade",),
        ),
        BaseMapSocketDefinition(
            "socket.river_arc.city", "zone.river_arc.inner_vale", "landmark",
            "уездный город", (0.56, 0.40), ("city",),
        ),
        BaseMapSocketDefinition(
            "socket.river_arc.sect", "zone.river_arc.north_fold", "landmark",
            "горная секта", (0.72, 0.14), ("sect",),
        ),
        BaseMapSocketDefinition(
            "socket.river_arc.iron_grove", "zone.river_arc.west_march", "landmark",
            "роща железной коры", (0.16, 0.42), ("border",), _points((0.22, 0.47)),
        ),
        BaseMapSocketDefinition(
            "socket.river_arc.kiln", "zone.river_arc.east_bank", "landmark",
            "печь в топи", (0.82, 0.72), ("mire",),
        ),
    ),
)


RIDGE_SPINE = BaseMapDefinition(
    definition_id="base_map.ridge_spine",
    layout_id="ridge_spine",
    aspect_ratio=16.0 / 9.0,
    target_asset_filename="ridge-spine.png",
    temporary_asset_filename="reedfall-living-ink-base.png",
    asset_status="rejected",
    zones=(
        MapZoneDefinition(
            "zone.ridge_spine.birth", "birth", "Z1 · юго-восточный дом",
            _points((0.58, 0.58), (0.88, 0.56), (0.96, 0.70),
                    (0.90, 0.96), (0.58, 0.96)),
            ("lowland", "reeds", "delta"), ("home",),
        ),
        MapZoneDefinition(
            "zone.ridge_spine.south_pass", "south_pass", "Z2 · южный проход",
            _points((0.38, 0.56), (0.60, 0.55), (0.65, 0.75),
                    (0.58, 0.96), (0.36, 0.96), (0.32, 0.72)),
            ("river", "ford", "lowland"), ("crossing",),
        ),
        MapZoneDefinition(
            "zone.ridge_spine.west_basin", "west_basin", "Z3 · западная котловина",
            _points((0.04, 0.50), (0.35, 0.50), (0.38, 0.72),
                    (0.36, 0.96), (0.04, 0.96)),
            ("grove", "basin", "foothills"), ("border",),
        ),
        MapZoneDefinition(
            "zone.ridge_spine.west_height", "west_height", "Z4 · западные высоты",
            _points((0.04, 0.22), (0.30, 0.20), (0.38, 0.36),
                    (0.35, 0.52), (0.04, 0.52)),
            ("hills", "ruins", "mist"), ("bells",),
        ),
        MapZoneDefinition(
            "zone.ridge_spine.high_spine", "high_spine", "Z5 · высокий кряж",
            _points((0.22, 0.04), (0.52, 0.04), (0.60, 0.27),
                    (0.48, 0.39), (0.30, 0.35)),
            ("mountains", "quarry", "stone"), ("ridge",),
        ),
        MapZoneDefinition(
            "zone.ridge_spine.north_spring", "north_spring", "Z6 · северный исток",
            _points((0.50, 0.04), (0.82, 0.04), (0.96, 0.22),
                    (0.84, 0.40), (0.58, 0.36)),
            ("ravines", "spring", "hills"), ("ravines",),
        ),
        MapZoneDefinition(
            "zone.ridge_spine.east_mire", "east_mire", "Z7 · восточная топь",
            _points((0.68, 0.34), (0.96, 0.30), (0.96, 0.70),
                    (0.86, 0.62), (0.60, 0.56)),
            ("mire", "wetland", "lowland"), ("mire",),
        ),
        MapZoneDefinition(
            "zone.ridge_spine.middle_road", "middle_road", "Z8 · средняя дорога",
            _points((0.34, 0.34), (0.60, 0.32), (0.72, 0.46),
                    (0.60, 0.62), (0.37, 0.58)),
            ("valley", "road", "riverbank"), ("trade",),
        ),
    ),
    waterways=(
        WaterwayDefinition(
            "water.ridge_spine.main", 0.028,
            _points((0.64, 0.00), (0.62, 0.15), (0.61, 0.28),
                    (0.56, 0.42), (0.50, 0.47), (0.49, 0.68), (0.43, 1.00)),
        ),
        WaterwayDefinition(
            "water.ridge_spine.west", 0.013,
            _points((0.04, 0.58), (0.18, 0.61), (0.27, 0.64),
                    (0.39, 0.58), (0.50, 0.47)),
        ),
        WaterwayDefinition(
            "water.ridge_spine.east", 0.012,
            _points((0.98, 0.43), (0.78, 0.45), (0.66, 0.44), (0.56, 0.42)),
        ),
    ),
    crossings=(
        CrossingDefinition("crossing.ridge_spine.south", "water.ridge_spine.main",
                           "южный брод", (0.49, 0.68)),
        CrossingDefinition("crossing.ridge_spine.middle", "water.ridge_spine.main",
                           "средняя переправа", (0.50, 0.47)),
        CrossingDefinition("crossing.ridge_spine.west", "water.ridge_spine.west",
                           "западная гать", (0.27, 0.64)),
        CrossingDefinition("crossing.ridge_spine.east", "water.ridge_spine.east",
                           "восточные камни", (0.78, 0.45)),
    ),
    route_corridors=(
        RouteCorridorDefinition(
            "route.ridge_spine.south", "южный тракт",
            _points((0.70, 0.74), (0.59, 0.70), (0.49, 0.68),
                    (0.38, 0.66), (0.27, 0.64), (0.18, 0.64)),
            ("crossing.ridge_spine.south", "crossing.ridge_spine.west"),
        ),
        RouteCorridorDefinition(
            "route.ridge_spine.spine", "дорога к кряжу",
            _points((0.49, 0.68), (0.50, 0.57), (0.50, 0.47),
                    (0.44, 0.36), (0.37, 0.24)),
            ("crossing.ridge_spine.south", "crossing.ridge_spine.middle"),
        ),
        RouteCorridorDefinition(
            "route.ridge_spine.north", "северная дорога",
            _points((0.50, 0.47), (0.56, 0.38), (0.61, 0.28), (0.72, 0.24)),
            ("crossing.ridge_spine.middle",),
        ),
        RouteCorridorDefinition(
            "route.ridge_spine.west", "западный подъём",
            _points((0.27, 0.64), (0.20, 0.52), (0.19, 0.39),
                    (0.26, 0.30), (0.37, 0.24)),
            ("crossing.ridge_spine.west",),
        ),
        RouteCorridorDefinition(
            "route.ridge_spine.east", "восточный обход",
            _points((0.50, 0.47), (0.64, 0.44), (0.78, 0.45),
                    (0.82, 0.58), (0.70, 0.74)),
            ("crossing.ridge_spine.middle", "crossing.ridge_spine.east"),
        ),
    ),
    sockets=(
        BaseMapSocketDefinition("socket.ridge_spine.spawn", "zone.ridge_spine.birth",
                                "spawn", "рождение", (0.70, 0.74), ("home",)),
        BaseMapSocketDefinition("socket.ridge_spine.home", "zone.ridge_spine.birth",
                                "landmark", "родное поселение", (0.69, 0.72), ("home",)),
        BaseMapSocketDefinition("socket.ridge_spine.ford", "zone.ridge_spine.south_pass",
                                "landmark", "переправа", (0.49, 0.68), ("crossing",)),
        BaseMapSocketDefinition("socket.ridge_spine.quarry", "zone.ridge_spine.high_spine",
                                "landmark", "карьер", (0.37, 0.24), ("ridge",),
                                _points((0.43, 0.20))),
        BaseMapSocketDefinition("socket.ridge_spine.bell", "zone.ridge_spine.west_height",
                                "landmark", "руины с колоколом", (0.19, 0.39), ("bells",),
                                _points((0.24, 0.34))),
        BaseMapSocketDefinition("socket.ridge_spine.spring", "zone.ridge_spine.north_spring",
                                "landmark", "духовный источник", (0.65, 0.25), ("ravines",)),
        BaseMapSocketDefinition("socket.ridge_spine.caravan", "zone.ridge_spine.middle_road",
                                "landmark", "караванный привал", (0.50, 0.48), ("trade",)),
        BaseMapSocketDefinition("socket.ridge_spine.iron_grove", "zone.ridge_spine.west_basin",
                                "landmark", "роща железной коры", (0.22, 0.64), ("border",),
                                _points((0.16, 0.70))),
        BaseMapSocketDefinition("socket.ridge_spine.kiln", "zone.ridge_spine.east_mire",
                                "landmark", "печь в топи", (0.81, 0.48), ("mire",)),
    ),
)


CROSSWINDS = BaseMapDefinition(
    definition_id="base_map.crosswinds",
    layout_id="crosswinds",
    aspect_ratio=16.0 / 9.0,
    target_asset_filename="crosswinds.png",
    temporary_asset_filename="reedfall-living-ink-base.png",
    asset_status="rejected",
    zones=(
        MapZoneDefinition(
            "zone.crosswinds.birth", "birth", "Z1 · западный дом",
            _points((0.04, 0.18), (0.34, 0.16), (0.42, 0.34),
                    (0.34, 0.48), (0.04, 0.48)),
            ("lowland", "reeds", "riverbank"), ("home",),
        ),
        MapZoneDefinition(
            "zone.crosswinds.west_road", "west_road", "Z2 · западный тракт",
            _points((0.24, 0.38), (0.50, 0.36), (0.55, 0.58),
                    (0.42, 0.67), (0.22, 0.60)),
            ("road", "valley", "trade"), ("trade",),
        ),
        MapZoneDefinition(
            "zone.crosswinds.south_water", "south_water", "Z3 · южние воды",
            _points((0.30, 0.60), (0.58, 0.58), (0.65, 0.96), (0.30, 0.96)),
            ("river", "ford", "lowland"), ("crossing",),
        ),
        MapZoneDefinition(
            "zone.crosswinds.middle", "middle", "Z4 · срединные распадки",
            _points((0.42, 0.34), (0.68, 0.32), (0.74, 0.55),
                    (0.60, 0.66), (0.43, 0.58)),
            ("ravines", "spring", "hills"), ("ravines",),
        ),
        MapZoneDefinition(
            "zone.crosswinds.north_road", "north_road", "Z5 · северные холмы",
            _points((0.34, 0.04), (0.65, 0.04), (0.69, 0.32),
                    (0.52, 0.38), (0.37, 0.30)),
            ("hills", "ruins", "mist"), ("bells",),
        ),
        MapZoneDefinition(
            "zone.crosswinds.east_height", "east_height", "Z6 · восточный кряж",
            _points((0.62, 0.05), (0.96, 0.05), (0.96, 0.38),
                    (0.74, 0.42), (0.65, 0.31)),
            ("mountains", "quarry", "stone"), ("ridge",),
        ),
        MapZoneDefinition(
            "zone.crosswinds.east_low", "east_low", "Z7 · восточная топь",
            _points((0.68, 0.35), (0.96, 0.32), (0.96, 0.70),
                    (0.80, 0.70), (0.66, 0.58)),
            ("mire", "wetland", "lowland"), ("mire",),
        ),
        MapZoneDefinition(
            "zone.crosswinds.far_south", "far_south", "Z8 · дальняя окраина",
            _points((0.56, 0.58), (0.82, 0.60), (0.96, 0.76),
                    (0.90, 0.96), (0.57, 0.96)),
            ("grove", "foothills", "boundary"), ("border",),
        ),
    ),
    waterways=(
        WaterwayDefinition(
            "water.crosswinds.main", 0.027,
            _points((0.00, 0.24), (0.12, 0.28), (0.23, 0.36),
                    (0.39, 0.49), (0.47, 0.73), (0.54, 1.00)),
        ),
        WaterwayDefinition(
            "water.crosswinds.east", 0.013,
            _points((0.98, 0.42), (0.88, 0.50), (0.78, 0.58),
                    (0.61, 0.55), (0.39, 0.49)),
        ),
        WaterwayDefinition(
            "water.crosswinds.north", 0.012,
            _points((0.54, 0.00), (0.52, 0.14), (0.50, 0.25),
                    (0.56, 0.48), (0.61, 0.55)),
        ),
    ),
    crossings=(
        CrossingDefinition("crossing.crosswinds.south", "water.crosswinds.main",
                           "южний брод", (0.47, 0.73)),
        CrossingDefinition("crossing.crosswinds.west", "water.crosswinds.main",
                           "западное слияние", (0.39, 0.49)),
        CrossingDefinition("crossing.crosswinds.middle", "water.crosswinds.north",
                           "средние камни", (0.56, 0.48)),
        CrossingDefinition("crossing.crosswinds.east", "water.crosswinds.east",
                           "восточная гать", (0.78, 0.58)),
    ),
    route_corridors=(
        RouteCorridorDefinition(
            "route.crosswinds.west_south", "западно-южный тракт",
            _points((0.20, 0.34), (0.30, 0.42), (0.39, 0.49),
                    (0.37, 0.54), (0.47, 0.73), (0.68, 0.76)),
            ("crossing.crosswinds.west", "crossing.crosswinds.south"),
        ),
        RouteCorridorDefinition(
            "route.crosswinds.north", "северная дорога",
            _points((0.39, 0.49), (0.46, 0.36), (0.50, 0.25),
                    (0.61, 0.24), (0.73, 0.31)),
            ("crossing.crosswinds.west",),
        ),
        RouteCorridorDefinition(
            "route.crosswinds.middle_east", "средний поперечный путь",
            _points((0.39, 0.49), (0.48, 0.50), (0.56, 0.48),
                    (0.67, 0.52), (0.78, 0.58)),
            ("crossing.crosswinds.west", "crossing.crosswinds.middle",
             "crossing.crosswinds.east"),
        ),
        RouteCorridorDefinition(
            "route.crosswinds.south_east", "южный обход",
            _points((0.47, 0.73), (0.60, 0.68), (0.78, 0.58)),
            ("crossing.crosswinds.south", "crossing.crosswinds.east"),
        ),
        RouteCorridorDefinition(
            "route.crosswinds.far", "дорога дальней окраины",
            _points((0.68, 0.76), (0.80, 0.72), (0.88, 0.62), (0.78, 0.58)),
            ("crossing.crosswinds.east",),
        ),
    ),
    sockets=(
        BaseMapSocketDefinition("socket.crosswinds.spawn", "zone.crosswinds.birth",
                                "spawn", "рождение", (0.20, 0.34), ("home",)),
        BaseMapSocketDefinition("socket.crosswinds.home", "zone.crosswinds.birth",
                                "landmark", "родное поселение", (0.23, 0.36), ("home",)),
        BaseMapSocketDefinition("socket.crosswinds.ford", "zone.crosswinds.south_water",
                                "landmark", "переправа", (0.47, 0.73), ("crossing",)),
        BaseMapSocketDefinition("socket.crosswinds.quarry", "zone.crosswinds.east_height",
                                "landmark", "карьер", (0.74, 0.29), ("ridge",),
                                _points((0.83, 0.27))),
        BaseMapSocketDefinition("socket.crosswinds.bell", "zone.crosswinds.north_road",
                                "landmark", "руины с колоколом", (0.50, 0.23), ("bells",),
                                _points((0.44, 0.22))),
        BaseMapSocketDefinition("socket.crosswinds.spring", "zone.crosswinds.middle",
                                "landmark", "духовный источник", (0.56, 0.48), ("ravines",)),
        BaseMapSocketDefinition("socket.crosswinds.caravan", "zone.crosswinds.west_road",
                                "landmark", "караванный привал", (0.37, 0.54), ("trade",)),
        BaseMapSocketDefinition("socket.crosswinds.iron_grove", "zone.crosswinds.far_south",
                                "landmark", "роща железной коры", (0.68, 0.78), ("border",),
                                _points((0.75, 0.82))),
        BaseMapSocketDefinition("socket.crosswinds.kiln", "zone.crosswinds.east_low",
                                "landmark", "печь в топи", (0.79, 0.59), ("mire",)),
    ),
)


BASE_MAPS: tuple[BaseMapDefinition, ...] = (RIVER_ARC, RIDGE_SPINE, CROSSWINDS)
_BASE_MAPS_BY_LAYOUT = {row.layout_id: row for row in BASE_MAPS}


def base_map_for_layout(layout_id: str) -> BaseMapDefinition | None:
    return _BASE_MAPS_BY_LAYOUT.get(layout_id)


def validate_base_map(definition: BaseMapDefinition) -> list[str]:
    problems: list[str] = []
    if not 6 <= len(definition.zones) <= 8:
        problems.append(f"{definition.definition_id}: expected 6..8 zones")
    if definition.aspect_ratio <= 1.0:
        problems.append(f"{definition.definition_id}: map must be landscape")
    if definition.asset_status not in {"candidate", "production", "rejected"}:
        problems.append(f"{definition.definition_id}: invalid asset status")

    collections = (
        ("zone", [row.definition_id for row in definition.zones]),
        ("waterway", [row.definition_id for row in definition.waterways]),
        ("crossing", [row.definition_id for row in definition.crossings]),
        ("route", [row.definition_id for row in definition.route_corridors]),
        ("socket", [row.definition_id for row in definition.sockets]),
    )
    for label, ids in collections:
        if len(ids) != len(set(ids)):
            problems.append(f"{definition.definition_id}: duplicate {label} id")

    zone_ids = {row.definition_id for row in definition.zones}
    waterway_ids = {row.definition_id for row in definition.waterways}
    crossing_by_id = {row.definition_id: row for row in definition.crossings}
    waterway_by_id = {row.definition_id: row for row in definition.waterways}

    for zone in definition.zones:
        if len(zone.polygon) < 3:
            problems.append(f"{zone.definition_id}: polygon has fewer than 3 points")
        if not zone.compatible_roles:
            problems.append(f"{zone.definition_id}: no compatible roles")
        problems.extend(_point_problems(zone.definition_id, zone.polygon))

    for waterway in definition.waterways:
        if len(waterway.points) < 2 or waterway.width <= 0:
            problems.append(f"{waterway.definition_id}: invalid waterway geometry")
        problems.extend(_point_problems(waterway.definition_id, waterway.points))

    referenced_crossings: set[str] = set()
    for crossing in definition.crossings:
        if crossing.waterway_id not in waterway_ids:
            problems.append(f"{crossing.definition_id}: unknown waterway")
        else:
            waterway = waterway_by_id[crossing.waterway_id]
            if not _contains_point(waterway.points, crossing.point):
                problems.append(f"{crossing.definition_id}: point is not on authored waterway")
        problems.extend(_point_problems(crossing.definition_id, (crossing.point,)))

    for route in definition.route_corridors:
        if len(route.points) < 2:
            problems.append(f"{route.definition_id}: route needs at least 2 points")
        problems.extend(_point_problems(route.definition_id, route.points))
        for crossing_id in route.crossing_ids:
            crossing = crossing_by_id.get(crossing_id)
            if crossing is None:
                problems.append(f"{route.definition_id}: unknown crossing {crossing_id}")
                continue
            referenced_crossings.add(crossing_id)
            if not _contains_point(route.points, crossing.point):
                problems.append(f"{route.definition_id}: misses crossing {crossing_id}")

    unused_crossings = set(crossing_by_id) - referenced_crossings
    if unused_crossings:
        problems.append("unused crossings: " + ", ".join(sorted(unused_crossings)))

    for socket in definition.sockets:
        zone = next((row for row in definition.zones
                     if row.definition_id == socket.zone_id), None)
        if socket.zone_id not in zone_ids or zone is None:
            problems.append(f"{socket.definition_id}: unknown zone")
            continue
        if not _point_in_polygon(socket.point, zone.polygon):
            problems.append(f"{socket.definition_id}: point is outside its zone")
        if not set(socket.compatible_roles).issubset(set(zone.compatible_roles)):
            problems.append(f"{socket.definition_id}: role is incompatible with zone")
        socket_points = (socket.point,) + socket.variant_points
        if any(not _point_in_polygon(point, zone.polygon)
               for point in socket.variant_points):
            problems.append(f"{socket.definition_id}: variant is outside its zone")
        problems.extend(_point_problems(socket.definition_id, socket_points))
    return problems


def _point_problems(owner: str, points: tuple[Point, ...]) -> list[str]:
    if any(not (0.0 <= x <= 1.0 and 0.0 <= y <= 1.0) for x, y in points):
        return [f"{owner}: point outside normalized map"]
    return []


def _contains_point(points: tuple[Point, ...], target: Point) -> bool:
    return any(abs(x - target[0]) < 1e-9 and abs(y - target[1]) < 1e-9
               for x, y in points)


def _point_in_polygon(point: Point, polygon: tuple[Point, ...]) -> bool:
    x, y = point
    inside = False
    previous_x, previous_y = polygon[-1]
    for current_x, current_y in polygon:
        intersects = ((current_y > y) != (previous_y > y)) and (
            x < (previous_x - current_x) * (y - current_y)
            / (previous_y - current_y) + current_x
        )
        if intersects:
            inside = not inside
        previous_x, previous_y = current_x, current_y
    return inside
