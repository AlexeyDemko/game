"""Interactive places drawn inside world regions."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

from core.ids import new_instance_id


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
        }
