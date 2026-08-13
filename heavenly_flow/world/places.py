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

    def __post_init__(self) -> None:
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
        }
