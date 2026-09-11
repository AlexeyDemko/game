"""Coarse B5 seeker truth and knowledge-safe people projection."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterable

from core.mecultivate.definitions.actors import ACTORS, ActorDefinition
from core.mecultivate.relationships import RelationshipLedger


ACTOR_PRESENCE_DAYS = 120
DEBT_CALL_PRESENCE_DAYS = 75
ACTOR_REST_DAYS = 18


@dataclass
class ActorLeg:
    """One coarse journey whose duration is calculated by the world map."""

    leg_id: str
    purpose: str
    from_place_id: str
    destination_id: str
    depart_day: int
    arrive_day: int
    status: str = "waiting"


@dataclass
class ActorRuntime:
    definition: ActorDefinition
    pressure_id: str
    target_id: str
    arrival_day: int
    pressure_result: str = "pending"
    current_place_id: str = ""
    present_until_day: int = -1
    met: bool = False
    meeting_resolved: bool = False
    known_facets: set[str] = field(default_factory=set)
    meeting_choice: str = ""
    meeting_phase: str = "first"
    known_where: str = ""
    known_agenda: str = ""
    home_place_id: str = ""
    last_place_id: str = ""
    leg: ActorLeg | None = None
    agenda_revision: int = 0
    agenda_cursor: int = 0
    competition_count: int = 0
    active: bool = True

    @property
    def actor_id(self) -> str:
        return self.definition.definition_id

    def schedule_leg(self, purpose: str, from_place_id: str,
                     destination_id: str, depart_day: float,
                     arrive_day: float) -> ActorLeg:
        self.agenda_revision += 1
        self.leg = ActorLeg(
            f"actor-leg:{self.actor_id}:{self.agenda_revision}", purpose,
            str(from_place_id), str(destination_id), int(depart_day),
            max(int(depart_day), int(arrive_day)),
        )
        self.last_place_id = str(from_place_id or self.last_place_id)
        self.current_place_id = str(from_place_id)
        self.present_until_day = -1
        return self.leg

    def advance_leg(self, day: float) -> list[str]:
        if not self.active or self.leg is None:
            return []
        events = []
        if self.leg.status == "waiting" and day >= self.leg.depart_day:
            self.leg.status = "travelling"
            self.last_place_id = self.leg.from_place_id or self.last_place_id
            self.current_place_id = ""
            events.append("departed")
        if self.leg.status == "travelling" and day >= self.leg.arrive_day:
            self.leg.status = "arrived"
            self.current_place_id = self.leg.destination_id
            self.last_place_id = self.leg.destination_id
            events.append("arrived")
        return events

    def arrive_for_meeting(self, place_id: str, day: float, phase: str,
                           *, window_days: int = ACTOR_PRESENCE_DAYS) -> None:
        self.current_place_id = str(place_id)
        self.last_place_id = str(place_id)
        self.present_until_day = int(day) + int(window_days)
        self.meeting_resolved = False
        self.meeting_phase = str(phase)
        if self.leg is not None:
            self.leg.status = "arrived"

    def leave_presence(self) -> str:
        place_id = self.current_place_id or self.last_place_id
        self.last_place_id = place_id
        self.current_place_id = ""
        self.present_until_day = -1
        return place_id

    def on_pressure_result(self, result: str, day: float) -> None:
        self.pressure_result = str(result)
        if result == "claimed":
            self.arrive_for_meeting(self.target_id, day, "first")
        else:
            self.current_place_id = ""
            self.present_until_day = -1
            if self.leg is not None:
                self.leg.status = "missed"

    def available_for_meeting(self, day: float) -> bool:
        return bool(
            self.active
            and not self.meeting_resolved
            and self.current_place_id
            and day <= self.present_until_day
        )

    def reveal_meeting_facets(self) -> None:
        self.met = True
        self.known_facets.update(("name", "role", "impression"))

    def schedule_debt_call(self, place_id: str, place_name: str, day: float) -> None:
        self.arrive_for_meeting(
            place_id, day, "debt_call", window_days=DEBT_CALL_PRESENCE_DAYS)
        self.known_where = f"ждёт у места «{place_name}»"

    def known_view(self, relationships: RelationshipLedger) -> dict:
        relation = relationships.known(self.actor_id)
        relation_view = relation.view() if relation is not None else {
            "stance": "отношение неясно", "obligation": "", "obligationState": "",
            "lastMemory": "",
        }
        return {
            "id": self.actor_id,
            "name": self.definition.name,
            "role": self.definition.role,
            "impression": self.definition.first_impression,
            "relation": relation_view["stance"],
            "obligation": relation_view["obligation"],
            "obligationState": relation_view["obligationState"],
            "memory": relation_view["lastMemory"],
            "where": self.known_where,
            "agenda": self.known_agenda,
            "obligationDueDay": relation_view.get("obligationDueDay", 0),
            "obligationExpiresDay": relation_view.get("obligationExpiresDay", 0),
            "pursuit": relation_view.get("pursuit", ""),
            "pursuitHeat": relation_view.get("pursuitHeat", 0),
        }

    def truth_snapshot(self) -> dict:
        return {
            "actorId": self.actor_id,
            "pressureId": self.pressure_id,
            "targetId": self.target_id,
            "arrivalDay": self.arrival_day,
            "pressureResult": self.pressure_result,
            "currentPlaceId": self.current_place_id,
            "presentUntilDay": self.present_until_day,
            "met": self.met,
            "meetingResolved": self.meeting_resolved,
            "meetingChoice": self.meeting_choice,
            "meetingPhase": self.meeting_phase,
            "knownWhere": self.known_where,
            "knownAgenda": self.known_agenda,
            "homePlaceId": self.home_place_id,
            "lastPlaceId": self.last_place_id,
            "leg": self.leg.__dict__.copy() if self.leg is not None else {},
            "agendaRevision": self.agenda_revision,
            "agendaCursor": self.agenda_cursor,
            "competitionCount": self.competition_count,
            "active": self.active,
        }


class ActorRoster:
    def __init__(self, rows: Iterable[ActorRuntime]) -> None:
        rows = tuple(rows)
        self.actors = {row.actor_id: row for row in rows}
        self._by_pressure = {row.pressure_id: row.actor_id for row in rows}

    @classmethod
    def spawn(cls, pressures, rng, definitions: Iterable[ActorDefinition] = ACTORS) -> "ActorRoster":
        pressure_rows = sorted(tuple(pressures), key=lambda row: row.definition_id)
        pool = list(definitions)
        if len(pool) < len(pressure_rows):
            raise ValueError("Not enough actor definitions for active pressures")
        rng.shuffle(pool)
        return cls(
            ActorRuntime(
                definition, pressure.definition_id, pressure.target_id,
                int(pressure.arrival_day), home_place_id=definition.home_place_id,
                agenda_cursor=rng.randrange(len(definition.agenda_targets)),
            )
            for pressure, definition in zip(pressure_rows, pool)
        )

    def advance(self, day: float) -> list[tuple[ActorRuntime, str]]:
        events = []
        for actor in sorted(self.actors.values(), key=lambda row: row.actor_id):
            events.extend((actor, event) for event in actor.advance_leg(day))
        return events

    def actor_for_pressure(self, pressure_id: str) -> ActorRuntime | None:
        actor_id = self._by_pressure.get(pressure_id, "")
        return self.actors.get(actor_id)

    def on_pressure_result(self, pressure, day: float) -> None:
        actor = self.actor_for_pressure(pressure.definition_id)
        if actor is not None:
            actor.on_pressure_result(pressure.result, day)

    def meeting_at(self, place_id: str, day: float) -> ActorRuntime | None:
        return next((row for row in self.actors.values()
                     if row.current_place_id == place_id and row.available_for_meeting(day)), None)

    def known_views(self, relationships: RelationshipLedger) -> list[dict]:
        return [row.known_view(relationships)
                for row in sorted(self.actors.values(), key=lambda actor: actor.definition.name)
                if row.met]

    def snapshot(self) -> dict:
        return {key: row.truth_snapshot() for key, row in sorted(self.actors.items())}
