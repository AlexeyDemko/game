"""Small relationship ledger for a short MeCultivate run.

The campaign relationship manager is intentionally not imported: B5 needs
stable string ids, causal memories and obligations, not a life-long social sim.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class ActorMemory:
    cause_id: str
    day: int
    text: str
    weight: int


@dataclass
class Obligation:
    obligation_id: str
    actor_id: str
    description: str
    due_day: int
    call_place_id: str
    state: str = "owed"
    called_day: int = -1
    expires_day: int = -1


@dataclass
class RelationshipRuntime:
    actor_id: str
    trust: int = 0
    respect: int = 0
    fear: int = 0
    pursuit_heat: int = 0
    pursuit_state: str = "idle"
    pursuit_due_day: int = -1
    pursuit_events: int = 0
    memories: list[ActorMemory] = field(default_factory=list)
    obligations: list[Obligation] = field(default_factory=list)

    def remember(self, cause_id: str, day: float, text: str, weight: int,
                 *, trust: int = 0, respect: int = 0, fear: int = 0) -> None:
        self.trust = max(-100, min(100, self.trust + int(trust)))
        self.respect = max(-100, min(100, self.respect + int(respect)))
        self.fear = max(0, min(100, self.fear + int(fear)))
        self.memories.append(ActorMemory(cause_id, int(day), text, int(weight)))
        self.memories = self.memories[-8:]

    def add_obligation(self, day: float, description: str, call_place_id: str,
                       due_in: int = 180) -> Obligation:
        obligation = Obligation(
            f"obligation:{self.actor_id}:{len(self.obligations) + 1}",
            self.actor_id, description, int(day) + int(due_in), call_place_id,
        )
        self.obligations.append(obligation)
        return obligation

    def due_obligation(self, day: float) -> Obligation | None:
        return next((row for row in self.obligations
                     if row.state == "owed" and day >= row.due_day), None)

    def owed_obligation(self) -> Obligation | None:
        return next((row for row in self.obligations if row.state == "owed"), None)

    def called_obligation(self) -> Obligation | None:
        return next((row for row in self.obligations if row.state == "called"), None)

    def transition_obligation(self, obligation: Obligation, state: str,
                              *, day: float | None = None,
                              window_days: int = 0) -> bool:
        allowed = {
            "owed": {"called", "honored", "broken", "released"},
            "called": {"honored", "broken", "released"},
            "honored": set(),
            "broken": set(),
            "released": set(),
        }
        if state not in allowed.get(obligation.state, set()):
            return False
        obligation.state = state
        if state == "called" and day is not None:
            obligation.called_day = int(day)
            obligation.expires_day = int(day) + max(1, int(window_days))
        return True

    def start_pursuit(self, day: float, *, delay_days: int = 18) -> None:
        self.pursuit_heat = max(1, self.pursuit_heat)
        self.pursuit_state = "active"
        self.pursuit_due_day = int(day) + max(0, int(delay_days))

    def postpone_pursuit(self, day: float, *, delay_days: int = 75,
                         max_events: int = 2) -> None:
        self.pursuit_events += 1
        if self.pursuit_events >= max_events:
            self.pursuit_state = "exhausted"
            self.pursuit_due_day = -1
            return
        self.pursuit_state = "active"
        self.pursuit_due_day = int(day) + max(1, int(delay_days))

    def settle_pursuit(self) -> None:
        self.pursuit_heat = 0
        self.pursuit_state = "settled"
        self.pursuit_due_day = -1

    def stance(self) -> str:
        if self.pursuit_heat > 0:
            return "считает тебя помехой"
        if self.trust >= 15:
            return "готов иметь с тобой дело"
        if self.respect >= 10:
            return "относится с уважением"
        if self.trust <= -10:
            return "не доверяет"
        return "отношение неясно"

    def view(self) -> dict:
        owed = next((row for row in self.obligations if row.state in {"owed", "called"}), None)
        memory = self.memories[-1].text if self.memories else ""
        return {
            "stance": self.stance(),
            "obligation": owed.description if owed is not None else "",
            "obligationState": owed.state if owed is not None else "",
            "obligationDueDay": owed.due_day if owed is not None else 0,
            "obligationExpiresDay": owed.expires_day if owed is not None else 0,
            "lastMemory": memory,
            "pursuit": ("связанные с ним люди готовят новую помеху дороге или занятию"
                        if self.pursuit_state == "active" else ""),
            "pursuitHeat": self.pursuit_heat,
        }

    def snapshot(self) -> dict:
        return {
            "actorId": self.actor_id,
            "trust": self.trust,
            "respect": self.respect,
            "fear": self.fear,
            "pursuitHeat": self.pursuit_heat,
            "pursuitState": self.pursuit_state,
            "pursuitDueDay": self.pursuit_due_day,
            "pursuitEvents": self.pursuit_events,
            "memories": [memory.__dict__.copy() for memory in self.memories],
            "obligations": [obligation.__dict__.copy() for obligation in self.obligations],
        }


class RelationshipLedger:
    def __init__(self) -> None:
        self._relations: dict[str, RelationshipRuntime] = {}

    def for_actor(self, actor_id: str) -> RelationshipRuntime:
        if actor_id not in self._relations:
            self._relations[actor_id] = RelationshipRuntime(actor_id)
        return self._relations[actor_id]

    def known(self, actor_id: str) -> RelationshipRuntime | None:
        return self._relations.get(actor_id)

    def obligation_count(self) -> int:
        return sum(len(row.obligations) for row in self._relations.values())

    def snapshot(self) -> dict:
        return {key: row.snapshot() for key, row in sorted(self._relations.items())}
