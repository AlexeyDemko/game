"""Location/source eligibility contracts shared by events and future situations."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterable, Mapping, Optional


def tags_for_place_kind(kind: str) -> frozenset[str]:
    base = {str(kind or "unknown").lower()}
    if kind in {"city", "settlement", "sect"}:
        base.update({"civilized", "inhabited", "lawful"})
    elif kind == "danger":
        base.update({"wild", "dangerous", "beast_habitat"})
    elif kind == "landmark":
        base.update({"wild", "spiritual", "remote"})
    else:
        base.add("unclassified")
    return frozenset(base)


@dataclass(frozen=True)
class PlaceContext:
    place_id: str
    kind: str
    tags: frozenset[str]
    security: int = 0

    @classmethod
    def from_mapping(cls, context: Mapping) -> "PlaceContext":
        kind = str(context.get("place_kind") or "unknown")
        tags = frozenset(context.get("place_tags") or tags_for_place_kind(kind))
        return cls(
            place_id=str(context.get("place_stable_id") or context.get("place_id") or "place.unknown"),
            kind=kind,
            tags=tags,
            security=int(context.get("security", 0) or 0),
        )


@dataclass(frozen=True)
class ActorProvenance:
    actor_id: str
    current_place_id: str
    source_type: str
    source_id: str = ""


@dataclass(frozen=True)
class SituationSpec:
    definition_id: str
    required_all_tags: frozenset[str] = field(default_factory=frozenset)
    required_any_tags: frozenset[str] = field(default_factory=frozenset)
    forbidden_tags: frozenset[str] = field(default_factory=frozenset)
    allowed_source_types: frozenset[str] = field(default_factory=frozenset)
    source_required: bool = False
    source_can_override_location: bool = False


@dataclass(frozen=True)
class SituationCandidate:
    spec: SituationSpec
    place: PlaceContext
    provenance: Optional[ActorProvenance] = None


@dataclass(frozen=True)
class EligibilityResult:
    allowed: bool
    reason_codes: tuple[str, ...] = ()


class SituationValidator:
    def validate(self, candidate: SituationCandidate) -> EligibilityResult:
        spec = candidate.spec
        place = candidate.place
        source = candidate.provenance
        reasons: list[str] = []

        source_allowed = bool(
            source and (
                not spec.allowed_source_types or source.source_type in spec.allowed_source_types
            )
        )
        if spec.source_required and source is None:
            reasons.append("situation.source_required")
        elif source and spec.allowed_source_types and not source_allowed:
            reasons.append("situation.source_type_forbidden")
        if source and source.current_place_id != place.place_id:
            reasons.append("situation.source_not_present")

        location_allowed = (
            spec.required_all_tags.issubset(place.tags)
            and (not spec.required_any_tags or bool(spec.required_any_tags & place.tags))
            and not bool(spec.forbidden_tags & place.tags)
        )
        if not location_allowed and not (spec.source_can_override_location and source_allowed):
            reasons.append("situation.location_ineligible")

        return EligibilityResult(not reasons, tuple(sorted(set(reasons))))


BEAST_INCIDENT_SPEC = SituationSpec(
    definition_id="situation.beast_incident",
    required_any_tags=frozenset({"wild", "beast_habitat"}),
    allowed_source_types=frozenset({
        "local_population", "beast_tide", "summoning", "menagerie_escape", "companion",
    }),
    source_required=True,
    source_can_override_location=True,
)


def validate_beast_incident_context(context: Mapping) -> EligibilityResult:
    place = PlaceContext.from_mapping(context)
    sources = list(context.get("situation_sources") or [])
    source = None
    if sources:
        source_data = sources[0]
        source = ActorProvenance(
            actor_id=str(source_data.get("actor_id") or "actor.unknown"),
            current_place_id=str(source_data.get("current_place_id") or place.place_id),
            source_type=str(source_data.get("source_type") or "unknown"),
            source_id=str(source_data.get("source_id") or ""),
        )
    return SituationValidator().validate(SituationCandidate(BEAST_INCIDENT_SPEC, place, source))
