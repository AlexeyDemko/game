"""Interactive places drawn inside world regions."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

from core.ids import new_instance_id
from core.situations import place_kind_definition


@dataclass
class WorldPlace:
    id: int
    name: str
    kind: str
    region_id: int
    map_x: float
    map_y: float
    description: str
    danger: int = 0
    services: list[str] = field(default_factory=list)
    sect_id: Optional[int] = None
    access_realm: int = 1
    discovered: bool = True
    stable_id: str = field(default_factory=lambda: new_instance_id("place"))
    tags: list[str] = field(default_factory=list)
    law_level: int = -1
    security: int = -1
    witness_policy: str = ""
    enemy_populations: list[dict] = field(default_factory=list)
    definition_id: str = ""
    name_ru: str = ""
    description_ru: str = ""
    province_state: str = "stable"

    def __post_init__(self) -> None:
        if not self.definition_id:
            self.definition_id = f"place.{self.stable_id.replace('_', '.')}"
        if not self.name_ru:
            self.name_ru = self.name
        if not self.description_ru:
            self.description_ru = self.description
        definition = place_kind_definition(self.kind)
        if not self.tags:
            self.tags = sorted(definition.tags)
        if self.law_level < 0:
            self.law_level = definition.law_level
        if self.security < 0:
            self.security = definition.security
        if not self.witness_policy:
            self.witness_policy = definition.witness_policy

    @property
    def is_civilized(self) -> bool:
        return self.kind in {"city", "settlement", "sect"}

    def to_dict(self) -> dict:
        return {
            "id": self.id, "stable_id": self.stable_id,
            "name": self.name, "kind": self.kind,
            "region_id": self.region_id, "map_x": self.map_x, "map_y": self.map_y,
            "description": self.description, "danger": self.danger,
            "services": list(self.services), "sect_id": self.sect_id,
            "access_realm": self.access_realm, "discovered": self.discovered,
            "tags": list(self.tags), "law_level": self.law_level,
            "security": self.security, "witness_policy": self.witness_policy,
            "enemy_populations": [dict(row) for row in self.enemy_populations],
            "definition_id": self.definition_id, "name_ru": self.name_ru,
            "description_ru": self.description_ru, "province_state": self.province_state,
        }


@dataclass
class WorldRoute:
    """An authored traversable edge. Route time is world truth, not UI distance."""

    route_id: str
    from_place_id: int
    to_place_id: int
    name: str
    name_ru: str
    base_hours: int
    danger_tier: int
    terrain: str
    discovered: bool = False
    open: bool = True
    state: str = "open"
    waypoints: list[tuple[float, float]] = field(default_factory=list)

    def connects(self, place_a: int, place_b: int) -> bool:
        return {int(self.from_place_id), int(self.to_place_id)} == {int(place_a), int(place_b)}

    def other(self, place_id: int) -> Optional[int]:
        if int(place_id) == self.from_place_id:
            return self.to_place_id
        if int(place_id) == self.to_place_id:
            return self.from_place_id
        return None

    def to_dict(self) -> dict:
        return {
            "route_id": self.route_id, "from_place_id": self.from_place_id,
            "to_place_id": self.to_place_id, "name": self.name, "name_ru": self.name_ru,
            "base_hours": self.base_hours, "danger_tier": self.danger_tier,
            "terrain": self.terrain, "discovered": self.discovered, "open": self.open,
            "state": self.state, "waypoints": [list(row) for row in self.waypoints],
        }
