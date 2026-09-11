"""World truth and player knowledge for the in-place MeCultivate prototype.

The world may know that a seeker exists, where an opportunity is and when it
will change.  The player snapshot may know none of those things.  Keeping the
two aggregates separate makes an information leak a code error instead of a
wording convention.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterable


TRUTH_AVAILABLE = "available"
TRUTH_CLAIMED = "claimed"
TRUTH_RESOLVED = "resolved"

HIDDEN = "hidden"
RUMORED = "rumored"
DISCOVERED = "discovered"
CHANGED = "changed"
RESOLVED = "resolved"


@dataclass(frozen=True)
class WorldPressure:
    """An anonymous actor pursuing one opportunity in world truth.

    ``definition_id`` is an internal reproducibility key, never a public name.
    The prototype deliberately does not give this actor identity or a moving
    map marker.  A later milestone may reveal a person only through a meeting.
    """

    definition_id: str
    target_id: str
    arrival_day: int


@dataclass
class PressureRuntime:
    definition_id: str
    target_id: str
    arrival_day: int
    result: str = "pending"


@dataclass
class WorldTruth:
    opportunity_status: dict[str, str]
    pressures: dict[str, PressureRuntime]

    @classmethod
    def create(cls, opportunity_ids: Iterable[str], pressures: Iterable[WorldPressure]) -> "WorldTruth":
        opportunity_status = {str(definition_id): TRUTH_AVAILABLE for definition_id in opportunity_ids}
        runtime: dict[str, PressureRuntime] = {}
        for row in pressures:
            if row.definition_id in runtime:
                raise ValueError(f"Duplicate world pressure id: {row.definition_id}")
            if row.target_id not in opportunity_status:
                raise ValueError(f"Unknown pressure target: {row.target_id}")
            runtime[row.definition_id] = PressureRuntime(
                row.definition_id, row.target_id, int(row.arrival_day)
            )
        return cls(opportunity_status, runtime)

    def advance_to(self, day: float) -> list[PressureRuntime]:
        """Resolve due pressures and return only changes that happened now."""
        changes: list[PressureRuntime] = []
        for pressure in sorted(self.pressures.values(), key=lambda row: (row.arrival_day, row.definition_id)):
            if pressure.result != "pending" or day < pressure.arrival_day:
                continue
            if self.opportunity_status.get(pressure.target_id) == TRUTH_AVAILABLE:
                self.opportunity_status[pressure.target_id] = TRUTH_CLAIMED
                pressure.result = "claimed"
            else:
                pressure.result = "missed"
            changes.append(pressure)
        return changes

    def resolve(self, opportunity_id: str) -> None:
        if opportunity_id not in self.opportunity_status:
            raise KeyError(opportunity_id)
        self.opportunity_status[opportunity_id] = TRUTH_RESOLVED


@dataclass
class KnowledgeState:
    opportunity_state: dict[str, str]
    known_rumors: list[str] = field(default_factory=list)
    verified_rumors: set[str] = field(default_factory=set)
    found_clues: set[str] = field(default_factory=set)
    finished_talks: set[str] = field(default_factory=set)
    discovery_source: dict[str, str] = field(default_factory=dict)
    known_world_changes: set[str] = field(default_factory=set)

    @classmethod
    def create(cls, opportunity_ids: Iterable[str]) -> "KnowledgeState":
        return cls({str(definition_id): HIDDEN for definition_id in opportunity_ids})
