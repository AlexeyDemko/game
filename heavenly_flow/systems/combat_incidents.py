"""Pending player-combat contract: warning first, resolution only by command."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Optional


class CombatIncidentStatus(str, Enum):
    PENDING = "pending"
    ACCEPTED = "accepted"
    AVOIDED = "avoided"
    RESOLVED = "resolved"
    CANCELLED = "cancelled"


@dataclass(frozen=True)
class CombatChoice:
    choice_id: str
    label: str
    description: str
    eligible: bool = True
    reason: str = ""

    def to_dict(self) -> dict:
        return {
            "id": self.choice_id,
            "label": self.label,
            "description": self.description,
            "eligible": self.eligible,
            "reason": self.reason,
        }


@dataclass
class CombatIncident:
    incident_id: str
    situation_id: str
    title: str
    cause: str
    objective: str
    place_id: str
    place_name: str
    law_level: int
    security: int
    witness_ids: tuple[str, ...]
    source_ids: tuple[str, ...]
    opponent_name: str
    opponent_kind: str
    opponent_definition_id: str
    opponent_population_id: str
    target_npc_id: Optional[int]
    threat: dict
    escape_chance: float
    choices: tuple[CombatChoice, ...]
    created_tick: int
    deadline_tick: int
    pause_token: str
    previous_speed: str
    surprise: bool = False
    status: CombatIncidentStatus = CombatIncidentStatus.PENDING
    response: str = ""
    battle_id: Optional[int] = None
    result_summary: str = ""
    event: Any = field(default=None, repr=False)
    situation_record: Any = field(default=None, repr=False)

    def to_projection(self) -> dict:
        return {
            "incidentId": self.incident_id,
            "situationId": self.situation_id,
            "title": self.title,
            "cause": self.cause,
            "objective": self.objective,
            "placeId": self.place_id,
            "placeName": self.place_name,
            "lawLevel": self.law_level,
            "security": self.security,
            "witnessCount": len(self.witness_ids),
            "witnessIds": list(self.witness_ids),
            "sourceIds": list(self.source_ids),
            "opponentName": self.opponent_name,
            "opponentKind": self.opponent_kind,
            "opponentDefinitionId": self.opponent_definition_id,
            "threat": dict(self.threat),
            "escapeChance": round(self.escape_chance * 100),
            "choices": [row.to_dict() for row in self.choices],
            "createdTick": self.created_tick,
            "deadlineTick": self.deadline_tick,
            "status": self.status.value,
            "response": self.response,
            "battleId": self.battle_id,
            "result": self.result_summary,
            "surprise": self.surprise,
            "mandatory": self.status == CombatIncidentStatus.PENDING,
        }
