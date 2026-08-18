"""Eligibility-first Event Director with causal and anti-spam budgets."""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from enum import Enum
from typing import Iterable, Optional

from core.ids import make_definition_id, new_instance_id
from core.situations import (
    ActorProvenance,
    BEAST_INCIDENT_SPEC,
    EligibilityReason,
    EligibilityResult,
    PlaceContext,
    SituationCandidate,
    SituationSpec,
    SituationValidator,
    SourceType,
    provenance_from_mapping,
)


class SituationStatus(str, Enum):
    CANDIDATE = "candidate"
    INELIGIBLE = "ineligible"
    ELIGIBLE = "eligible"
    VISIBLE = "visible"
    RESOLVED = "resolved"
    CLOSED = "closed"


PLACE_SOURCE_TYPES = frozenset({
    SourceType.PLACE_STATE.value,
    SourceType.REGIONAL_PRESSURE.value,
    SourceType.PRIOR_SITUATION.value,
})
ACTOR_SOURCE_TYPES = frozenset({SourceType.PRESENT_ACTOR.value, SourceType.PRIOR_SITUATION.value})


SITUATION_SPECS: dict[str, SituationSpec] = {
    "beast": BEAST_INCIDENT_SPEC,
    "cultivator_combat": SituationSpec(
        "situation.cultivator_conflict",
        allowed_source_types=ACTOR_SOURCE_TYPES,
        source_required=True,
        resolver_id="resolver.combat",
        cooldown_ticks=18,
        repetition_key="cultivator_conflict",
    ),
    "social": SituationSpec(
        "situation.social_encounter",
        allowed_source_types=ACTOR_SOURCE_TYPES,
        source_required=True,
        resolver_id="resolver.relationship",
        cooldown_ticks=12,
        repetition_key="social_encounter",
    ),
    "sect": SituationSpec(
        "situation.sect_contact",
        required_any_tags=frozenset({"sect", "civilized"}),
        allowed_source_types=frozenset({SourceType.ORGANIZATION.value, SourceType.PRESENT_ACTOR.value}),
        source_required=True,
        resolver_id="resolver.sect",
        cooldown_ticks=24,
        repetition_key="sect_contact",
    ),
    "discovery": SituationSpec(
        "situation.place_discovery",
        allowed_source_types=PLACE_SOURCE_TYPES,
        source_required=True,
        resolver_id="resolver.discovery",
        cooldown_ticks=10,
        repetition_key="place_discovery",
    ),
    "cultivation": SituationSpec(
        "situation.cultivation_insight",
        allowed_source_types=PLACE_SOURCE_TYPES,
        source_required=True,
        resolver_id="resolver.cultivation",
        cooldown_ticks=10,
        repetition_key="cultivation_insight",
    ),
    "misfortune": SituationSpec(
        "situation.local_misfortune",
        allowed_source_types=PLACE_SOURCE_TYPES,
        source_required=True,
        resolver_id="resolver.condition",
        cooldown_ticks=12,
        repetition_key="local_misfortune",
    ),
    "opportunity": SituationSpec(
        "situation.qi_opportunity",
        allowed_source_types=PLACE_SOURCE_TYPES,
        source_required=True,
        resolver_id="resolver.opportunity",
        cooldown_ticks=14,
        repetition_key="qi_opportunity",
    ),
    "legacy": SituationSpec(
        "situation.legacy_trace",
        allowed_source_types=PLACE_SOURCE_TYPES,
        source_required=True,
        resolver_id="resolver.legacy",
        cooldown_ticks=36,
        repetition_key="legacy_trace",
    ),
    "breakthrough": SituationSpec(
        "situation.breakthrough_omen",
        allowed_source_types=PLACE_SOURCE_TYPES,
        source_required=True,
        resolver_id="resolver.cultivation",
        cooldown_ticks=18,
        repetition_key="breakthrough_omen",
    ),
}


def all_situation_specs() -> tuple[SituationSpec, ...]:
    unique = {spec.definition_id: spec for spec in SITUATION_SPECS.values()}
    return tuple(unique[key] for key in sorted(unique))


@dataclass
class SituationRecord:
    situation_id: str
    archetype_id: str
    title: str
    description: str
    importance: int
    status: SituationStatus
    actor_id: str
    cause_ids: tuple[str, ...]
    source_ids: tuple[str, ...]
    place: PlaceContext
    eligibility: EligibilityResult
    stakes: str
    resolver_id: str
    consequence_ids: tuple[str, ...]
    created_tick: int
    deadline_tick: int
    repetition_key: str
    source_fingerprint: str
    provenance: Optional[ActorProvenance] = None
    parent_ids: tuple[str, ...] = ()
    result_id: str = ""
    result_summary: str = ""
    interrupt_allowed: bool = False
    presentation_state: str = "visible"

    @property
    def contract_complete(self) -> bool:
        return all((
            self.situation_id,
            self.archetype_id,
            self.cause_ids,
            self.source_ids,
            self.place.place_id,
            self.stakes,
            self.resolver_id,
            self.consequence_ids,
            self.result_id,
        )) and self.eligibility.allowed

    def to_dict(self) -> dict:
        return {
            "situation_id": self.situation_id,
            "archetype_id": self.archetype_id,
            "title": self.title,
            "description": self.description,
            "importance": self.importance,
            "status": self.status.value,
            "actor_id": self.actor_id,
            "cause_ids": list(self.cause_ids),
            "source_ids": list(self.source_ids),
            "place": self.place.to_dict(),
            "eligibility": self.eligibility.to_dict(),
            "stakes": self.stakes,
            "resolver_id": self.resolver_id,
            "consequence_ids": list(self.consequence_ids),
            "created_tick": self.created_tick,
            "deadline_tick": self.deadline_tick,
            "repetition_key": self.repetition_key,
            "source_fingerprint": self.source_fingerprint,
            "provenance": self.provenance.to_dict() if self.provenance else None,
            "parent_ids": list(self.parent_ids),
            "result_id": self.result_id,
            "result_summary": self.result_summary,
            "interrupt_allowed": self.interrupt_allowed,
            "presentation_state": self.presentation_state,
            "contract_complete": self.contract_complete,
        }

    def to_projection(self) -> dict:
        source_label = self.provenance.label if self.provenance else ""
        checks = self.eligibility.to_dict()["checks"]
        breakdown = [
            {"label": "Eligibility", "value": "Allowed" if self.eligibility.allowed else "Rejected", "ok": self.eligibility.allowed},
            {"label": "Place", "value": f"{self.place.kind} · security {self.place.security}/10", "ok": True},
            {"label": "Law", "value": f"level {self.place.law_level}/10", "ok": True},
            {"label": "Witnesses", "value": str(len(self.place.witness_ids)), "ok": not any(row == EligibilityReason.WITNESS_REQUIRED.value for row in self.eligibility.reason_codes)},
            {"label": "Resolver", "value": self.resolver_id, "ok": bool(self.resolver_id)},
        ]
        breakdown.extend({
            "label": row["rule"].replace("_", " ").title(),
            "value": "pass" if row["passed"] else "blocked",
            "ok": row["passed"],
        } for row in checks)
        return {
            "situationId": self.situation_id,
            "archetypeId": self.archetype_id,
            "title": self.title,
            "what": self.description,
            "whyHere": f"Eligible at {self.place.kind}: {', '.join(sorted(self.place.tags))}",
            "source": source_label or ", ".join(self.source_ids),
            "place": self.place.place_id,
            "stakes": self.stakes,
            "status": self.status.value,
            "result": self.result_summary,
            "deadlineTick": self.deadline_tick,
            "causeIds": list(self.cause_ids),
            "sourceIds": list(self.source_ids),
            "consequenceIds": list(self.consequence_ids),
            "reasonCodes": list(self.eligibility.reason_codes) or [EligibilityReason.ALLOWED.value],
            "ruleBreakdown": breakdown,
            "importance": self.importance,
            "interruptAllowed": self.interrupt_allowed,
        }


class RepetitionBudget:
    DECAY = (1.0, 0.35, 0.10)

    def __init__(self):
        self._rows: dict[str, dict] = {}

    def evaluate(self, key: str, fingerprint: str, tick: int, cooldown: int, rng, bypass_decay: bool = False) -> EligibilityResult:
        row = self._rows.get(key)
        if not row or row["fingerprint"] != fingerprint:
            return EligibilityResult(True)
        if tick - row["last_tick"] < max(0, cooldown):
            return EligibilityResult(False, (EligibilityReason.COOLDOWN_ACTIVE.value,))
        count = int(row["count"])
        if count >= len(self.DECAY):
            return EligibilityResult(False, (EligibilityReason.REPETITION_EXHAUSTED.value,))
        if not bypass_decay and rng.random() > self.DECAY[count]:
            return EligibilityResult(False, (EligibilityReason.REPETITION_DECAY.value,))
        return EligibilityResult(True)

    def commit(self, key: str, fingerprint: str, tick: int) -> None:
        row = self._rows.get(key)
        count = int(row["count"]) + 1 if row and row["fingerprint"] == fingerprint else 1
        self._rows[key] = {"fingerprint": fingerprint, "count": count, "last_tick": int(tick)}

    def snapshot(self) -> dict:
        return {key: dict(value) for key, value in sorted(self._rows.items())}


class InterruptionBudget:
    def __init__(self, maximum: int = 4, window_ticks: int = 24):
        self.maximum = max(1, int(maximum))
        self.window_ticks = max(1, int(window_ticks))
        self._claimed_ticks: list[int] = []

    def claim(self, tick: int) -> bool:
        threshold = int(tick) - self.window_ticks
        self._claimed_ticks = [row for row in self._claimed_ticks if row > threshold]
        if len(self._claimed_ticks) >= self.maximum:
            return False
        self._claimed_ticks.append(int(tick))
        return True

    def snapshot(self) -> list[int]:
        return list(self._claimed_ticks)


class CausalGraph:
    def __init__(self):
        self.parents: dict[str, set[str]] = {}

    def _reaches(self, start: str, target: str, seen: Optional[set[str]] = None) -> bool:
        if start == target:
            return True
        seen = seen or set()
        if start in seen:
            return False
        seen.add(start)
        return any(self._reaches(parent, target, seen) for parent in self.parents.get(start, set()))

    def add(self, node_id: str, parent_ids: Iterable[str]) -> bool:
        parents = {str(row) for row in parent_ids if row}
        if node_id in parents or any(self._reaches(parent, node_id) for parent in parents):
            return False
        self.parents.setdefault(node_id, set()).update(parents)
        for parent in parents:
            self.parents.setdefault(parent, set())
        return True

    def snapshot(self) -> dict[str, list[str]]:
        return {key: sorted(value) for key, value in sorted(self.parents.items())}


class SituationDirector:
    """Accept only eligible situations, then attach one complete causal contract."""

    def __init__(self, rng):
        self.rng = rng
        self.validator = SituationValidator()
        self.repetition = RepetitionBudget()
        self.interruptions = InterruptionBudget()
        self.causal_graph = CausalGraph()
        self.records: list[SituationRecord] = []
        self.rejected: list[SituationRecord] = []

    def _spec_for_event(self, event) -> SituationSpec:
        event_type = getattr(event.event_type, "value", str(event.event_type))
        if event_type == "combat":
            return SITUATION_SPECS["cultivator_combat" if event.data.get("opponent_kind") == "cultivator" else "beast"]
        return SITUATION_SPECS.get(event_type, SITUATION_SPECS["discovery"])

    def _source_for(self, spec: SituationSpec, event, place: PlaceContext, tick: int) -> Optional[ActorProvenance]:
        sources = list(event.data.get("sources") or event.data.get("situation_sources") or [])
        target_stable_id = str(event.data.get("target_stable_id") or event.data.get("other_stable_id") or "")
        candidates = [provenance_from_mapping(row, place, tick) for row in sources]
        if target_stable_id:
            matched = next((row for row in candidates if row.actor_id == target_stable_id), None)
            if matched and matched.source_type in spec.allowed_source_types:
                return matched
        return next((row for row in candidates if row.source_type in spec.allowed_source_types), None)

    def consider_event(self, event, tick: int, bypass_repetition_decay: bool = False) -> tuple[SituationRecord, bool]:
        spec = self._spec_for_event(event)
        place = PlaceContext.from_mapping(event.data)
        actor_id = str(event.data.get("actor_stable_id") or event.data.get("actor_id") or "")
        parent_ids = tuple(str(row) for row in event.data.get("chronicle_parent_ids", ()) if row)
        cause_ids = tuple(str(row) for row in event.data.get("cause_ids", ()) if row)
        if not cause_ids:
            cause_ids = parent_ids or (new_instance_id("cause"),)
        source = self._source_for(spec, event, place, tick)
        source_ids = (source.source_id or source.actor_id,) if source else ()
        candidate = SituationCandidate(
            spec=spec,
            place=place,
            provenance=source,
            actor_id=actor_id,
            current_tick=int(tick),
            cause_ids=cause_ids,
        )
        eligibility = self.validator.validate(candidate)
        fingerprint = source.fingerprint() if source else f"missing@{place.place_id}"
        repetition_key = f"{spec.repetition_key or spec.definition_id}@{place.place_id}"
        consequence_ids = tuple(
            make_definition_id("consequence", row)
            for row in (event.data.get("consequences") or [getattr(event.event_type, "value", "event")])
        )
        record = SituationRecord(
            situation_id=str(event.situation_id),
            archetype_id=spec.definition_id,
            title=str(event.title),
            description=str(event.description),
            importance=int(getattr(event.importance, "value", 3)),
            status=SituationStatus.CANDIDATE,
            actor_id=actor_id,
            cause_ids=cause_ids,
            source_ids=source_ids,
            place=place,
            eligibility=eligibility,
            stakes=str(event.data.get("stakes") or "an unresolved local consequence"),
            resolver_id=str(event.data.get("resolver_id") or spec.resolver_id),
            consequence_ids=consequence_ids,
            created_tick=int(tick),
            deadline_tick=int(event.data.get("deadline_tick", tick + max(1, spec.cooldown_ticks)) or tick),
            repetition_key=repetition_key,
            source_fingerprint=fingerprint,
            provenance=source,
            parent_ids=parent_ids,
        )

        if not eligibility.allowed:
            record.status = SituationStatus.INELIGIBLE
            self.rejected.append(record)
            return record, False

        repetition_result = self.repetition.evaluate(
            repetition_key,
            fingerprint,
            tick,
            spec.cooldown_ticks,
            self.rng,
            bypass_decay=bypass_repetition_decay,
        )
        if not repetition_result.allowed:
            record.eligibility = replace(
                eligibility,
                allowed=False,
                reason_codes=tuple(sorted(set(eligibility.reason_codes + repetition_result.reason_codes))),
            )
            record.status = SituationStatus.INELIGIBLE
            self.rejected.append(record)
            return record, False

        if not self.causal_graph.add(record.situation_id, parent_ids):
            record.eligibility = replace(
                eligibility,
                allowed=False,
                reason_codes=(EligibilityReason.CAUSAL_CYCLE.value,),
            )
            record.status = SituationStatus.INELIGIBLE
            self.rejected.append(record)
            return record, False

        self.repetition.commit(repetition_key, fingerprint, tick)
        record.interrupt_allowed = record.importance >= 4 and self.interruptions.claim(tick)
        record.status = SituationStatus.VISIBLE
        self.records.append(record)

        event.data.update({
            "situation_id": record.situation_id,
            "archetype_id": record.archetype_id,
            "cause_ids": list(record.cause_ids),
            "source_ids": list(record.source_ids),
            "eligibility": record.eligibility.to_dict(),
            "resolver_id": record.resolver_id,
            "consequence_ids": list(record.consequence_ids),
            "chronicle_parent_ids": list(record.parent_ids),
        })
        return record, True

    def resolve_event(self, record: SituationRecord, event) -> SituationRecord:
        record.status = SituationStatus.RESOLVED
        record.result_id = new_instance_id("result")
        record.result_summary = str(event.description)
        record.consequence_ids = tuple(
            make_definition_id("consequence", row)
            for row in (event.data.get("consequences") or ["none"])
        )
        event.data["result_id"] = record.result_id
        event.data["consequence_ids"] = list(record.consequence_ids)
        event.data["situation_contract"] = record.to_dict()
        return record

    def dismiss(self, situation_id: str) -> bool:
        record = next((row for row in self.records if row.situation_id == situation_id), None)
        if not record:
            return False
        record.status = SituationStatus.CLOSED
        record.presentation_state = "archived"
        return True

    def latest_visible(self, important_only: bool = True) -> Optional[SituationRecord]:
        return next((
            row for row in reversed(self.records)
            if row.presentation_state == "visible" and (not important_only or row.importance >= 4)
        ), None)

    def snapshot(self) -> dict:
        return {
            "records": [row.to_dict() for row in self.records],
            "rejected": [row.to_dict() for row in self.rejected[-100:]],
            "repetition": self.repetition.snapshot(),
            "interruptions": self.interruptions.snapshot(),
            "causal_graph": self.causal_graph.snapshot(),
        }

    def metrics(self) -> dict:
        important = [row for row in self.records if row.importance >= 4]
        return {
            "accepted": len(self.records),
            "rejected": len(self.rejected),
            "important": len(important),
            "important_contract_complete": sum(row.contract_complete for row in important),
            "incompatible_place_accepted": sum(
                not row.eligibility.allowed for row in self.records
            ),
        }
