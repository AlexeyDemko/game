"""Situated-event contracts: place, provenance and eligibility."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Mapping, Optional


class PlaceTag(str, Enum):
    CIVILIZED = "civilized"
    INHABITED = "inhabited"
    LAWFUL = "lawful"
    PUBLIC = "public"
    RESTRICTED = "restricted"
    WILD = "wild"
    DANGEROUS = "dangerous"
    BEAST_HABITAT = "beast_habitat"
    SPIRITUAL = "spiritual"
    REMOTE = "remote"


class SourceType(str, Enum):
    PLACE_STATE = "place_state"
    LOCAL_POPULATION = "local_population"
    PRESENT_ACTOR = "present_actor"
    ORGANIZATION = "organization"
    REGIONAL_PRESSURE = "regional_pressure"
    PRIOR_SITUATION = "prior_situation"
    BEAST_TIDE = "beast_tide"
    SUMMONING = "summoning"
    MENAGERIE_ESCAPE = "menagerie_escape"
    COMPANION = "companion"


class EligibilityReason(str, Enum):
    ALLOWED = "situation.allowed"
    CAUSE_REQUIRED = "situation.cause_required"
    SOURCE_REQUIRED = "situation.source_required"
    SOURCE_UNVERIFIED = "situation.source_unverified"
    SOURCE_TYPE_FORBIDDEN = "situation.source_type_forbidden"
    SOURCE_NOT_PRESENT = "situation.source_not_present"
    SOURCE_AUTHORITY_REQUIRED = "situation.source_authority_required"
    LOCATION_INELIGIBLE = "situation.location_ineligible"
    LAW_INELIGIBLE = "situation.law_ineligible"
    WITNESS_REQUIRED = "situation.witness_required"
    COOLDOWN_ACTIVE = "situation.cooldown_active"
    REPETITION_DECAY = "situation.repetition_decay"
    REPETITION_EXHAUSTED = "situation.repetition_exhausted"
    CAUSAL_CYCLE = "situation.causal_cycle"


@dataclass(frozen=True)
class PlaceKindDefinition:
    definition_id: str
    kind: str
    tags: frozenset[str]
    law_level: int
    security: int
    witness_policy: str


PLACE_KIND_DEFINITIONS: dict[str, PlaceKindDefinition] = {
    "settlement": PlaceKindDefinition(
        "place_kind.settlement", "settlement",
        frozenset({"settlement", "civilized", "inhabited", "lawful", "public"}),
        law_level=5, security=5, witness_policy="public_if_populated",
    ),
    "city": PlaceKindDefinition(
        "place_kind.city", "city",
        frozenset({"city", "civilized", "inhabited", "lawful", "public"}),
        law_level=8, security=8, witness_policy="public",
    ),
    "wilderness": PlaceKindDefinition(
        "place_kind.wilderness", "wilderness",
        frozenset({"wilderness", "wild", "remote", "beast_habitat"}),
        law_level=0, security=0, witness_policy="actors_only",
    ),
    "danger": PlaceKindDefinition(
        "place_kind.danger", "danger",
        frozenset({"danger", "wild", "dangerous", "remote", "beast_habitat"}),
        law_level=0, security=1, witness_policy="actors_only",
    ),
    "sect": PlaceKindDefinition(
        "place_kind.sect_gate", "sect",
        frozenset({"sect", "civilized", "inhabited", "lawful", "restricted"}),
        law_level=9, security=9, witness_policy="sect_members",
    ),
    "landmark": PlaceKindDefinition(
        "place_kind.landmark", "landmark",
        frozenset({"landmark", "wild", "spiritual", "remote"}),
        law_level=1, security=1, witness_policy="actors_only",
    ),
}


def place_kind_definition(kind: str) -> PlaceKindDefinition:
    return PLACE_KIND_DEFINITIONS.get(str(kind), PlaceKindDefinition(
        "place_kind.unknown", str(kind or "unknown"),
        frozenset({str(kind or "unknown"), "unclassified"}),
        law_level=0, security=0, witness_policy="none",
    ))


def tags_for_place_kind(kind: str) -> frozenset[str]:
    return place_kind_definition(kind).tags


@dataclass(frozen=True)
class PlaceContext:
    place_id: str
    kind: str
    tags: frozenset[str]
    region_id: str = ""
    law_level: int = 0
    security: int = 0
    witness_ids: tuple[str, ...] = ()
    controller_id: str = ""
    witness_policy: str = "none"

    @classmethod
    def from_mapping(cls, context: Mapping) -> "PlaceContext":
        kind = str(context.get("place_kind") or "unknown")
        definition = place_kind_definition(kind)
        tags = frozenset(context.get("place_tags") or definition.tags)
        return cls(
            place_id=str(context.get("place_stable_id") or context.get("place_id") or "place.unknown"),
            kind=kind,
            tags=tags,
            region_id=str(context.get("region_stable_id") or context.get("region") or ""),
            law_level=int(context.get("law_level", definition.law_level) or 0),
            security=int(context.get("security", definition.security) or 0),
            witness_ids=tuple(str(row) for row in context.get("witness_ids", ()) if row),
            controller_id=str(context.get("controller_stable_id") or context.get("controller_id") or ""),
            witness_policy=str(context.get("witness_policy") or definition.witness_policy),
        )

    def to_dict(self) -> dict:
        return {
            "place_id": self.place_id,
            "kind": self.kind,
            "tags": sorted(self.tags),
            "region_id": self.region_id,
            "law_level": self.law_level,
            "security": self.security,
            "witness_ids": list(self.witness_ids),
            "controller_id": self.controller_id,
            "witness_policy": self.witness_policy,
        }


@dataclass(frozen=True)
class ActorProvenance:
    actor_id: str
    current_place_id: str
    source_type: str
    source_id: str = ""
    owner_actor_id: str = ""
    assigned_actor_ids: tuple[str, ...] = ()
    observed_tick: int = 0
    departed_tick: Optional[int] = None
    verified: bool = True
    source_state_version: int = 0
    label: str = ""

    def is_present(self, place_id: str, current_tick: int) -> bool:
        return (
            self.current_place_id == place_id
            and self.observed_tick <= current_tick
            and (self.departed_tick is None or current_tick < self.departed_tick)
        )

    def grants_authority(self, actor_id: str) -> bool:
        return actor_id == self.owner_actor_id or actor_id in self.assigned_actor_ids

    def fingerprint(self) -> str:
        return f"{self.source_id or self.actor_id}@{self.current_place_id}:v{self.source_state_version}"

    def to_dict(self) -> dict:
        return {
            "actor_id": self.actor_id,
            "current_place_id": self.current_place_id,
            "source_type": self.source_type,
            "source_id": self.source_id,
            "owner_actor_id": self.owner_actor_id,
            "assigned_actor_ids": list(self.assigned_actor_ids),
            "observed_tick": self.observed_tick,
            "departed_tick": self.departed_tick,
            "verified": self.verified,
            "source_state_version": self.source_state_version,
            "label": self.label,
        }


@dataclass(frozen=True)
class SituationSpec:
    definition_id: str
    required_all_tags: frozenset[str] = field(default_factory=frozenset)
    required_any_tags: frozenset[str] = field(default_factory=frozenset)
    forbidden_tags: frozenset[str] = field(default_factory=frozenset)
    allowed_source_types: frozenset[str] = field(default_factory=frozenset)
    source_required: bool = False
    source_can_override_location: bool = False
    cause_required: bool = True
    requires_actor_authority: bool = False
    min_law_level: Optional[int] = None
    max_law_level: Optional[int] = None
    witnesses_required: bool = False
    resolver_id: str = "resolver.event"
    cooldown_ticks: int = 8
    repetition_key: str = ""


@dataclass(frozen=True)
class SituationCandidate:
    spec: SituationSpec
    place: PlaceContext
    provenance: Optional[ActorProvenance] = None
    actor_id: str = ""
    current_tick: int = 0
    cause_ids: tuple[str, ...] = ()


@dataclass(frozen=True)
class EligibilityResult:
    allowed: bool
    reason_codes: tuple[str, ...] = ()
    checks: tuple[tuple[str, bool], ...] = ()

    def to_dict(self) -> dict:
        return {
            "allowed": self.allowed,
            "reason_codes": list(self.reason_codes),
            "checks": [{"rule": rule, "passed": passed} for rule, passed in self.checks],
        }


class SituationValidator:
    def validate(self, candidate: SituationCandidate) -> EligibilityResult:
        spec = candidate.spec
        place = candidate.place
        source = candidate.provenance
        reasons: list[str] = []
        checks: list[tuple[str, bool]] = []

        cause_ok = bool(candidate.cause_ids) or not spec.cause_required
        checks.append(("cause", cause_ok))
        if not cause_ok:
            reasons.append(EligibilityReason.CAUSE_REQUIRED.value)

        source_exists = source is not None
        checks.append(("source_exists", source_exists or not spec.source_required))
        if spec.source_required and not source_exists:
            reasons.append(EligibilityReason.SOURCE_REQUIRED.value)

        source_allowed = bool(source and (
            not spec.allowed_source_types or source.source_type in spec.allowed_source_types
        ))
        checks.append(("source_type", source_allowed or not source_exists))
        if source and not source.verified:
            reasons.append(EligibilityReason.SOURCE_UNVERIFIED.value)
        if source and spec.allowed_source_types and not source_allowed:
            reasons.append(EligibilityReason.SOURCE_TYPE_FORBIDDEN.value)

        source_present = bool(source and source.is_present(place.place_id, candidate.current_tick))
        checks.append(("source_present", source_present or not source_exists))
        if source and not source_present:
            reasons.append(EligibilityReason.SOURCE_NOT_PRESENT.value)

        authority_ok = bool(source and source.grants_authority(candidate.actor_id))
        checks.append(("source_authority", authority_ok or not spec.requires_actor_authority))
        if spec.requires_actor_authority and not authority_ok:
            reasons.append(EligibilityReason.SOURCE_AUTHORITY_REQUIRED.value)

        location_allowed = (
            spec.required_all_tags.issubset(place.tags)
            and (not spec.required_any_tags or bool(spec.required_any_tags & place.tags))
            and not bool(spec.forbidden_tags & place.tags)
        )
        if not location_allowed and spec.source_can_override_location and source_allowed and source_present:
            location_allowed = True
        checks.append(("location", location_allowed))
        if not location_allowed:
            reasons.append(EligibilityReason.LOCATION_INELIGIBLE.value)

        law_allowed = (
            (spec.min_law_level is None or place.law_level >= spec.min_law_level)
            and (spec.max_law_level is None or place.law_level <= spec.max_law_level)
        )
        checks.append(("law", law_allowed))
        if not law_allowed:
            reasons.append(EligibilityReason.LAW_INELIGIBLE.value)

        witnesses_allowed = bool(place.witness_ids) or not spec.witnesses_required
        checks.append(("witnesses", witnesses_allowed))
        if not witnesses_allowed:
            reasons.append(EligibilityReason.WITNESS_REQUIRED.value)

        unique_reasons = tuple(sorted(set(reasons)))
        return EligibilityResult(not unique_reasons, unique_reasons, tuple(checks))


BEAST_INCIDENT_SPEC = SituationSpec(
    definition_id="situation.beast_incident",
    required_any_tags=frozenset({"wild", "beast_habitat"}),
    allowed_source_types=frozenset({
        SourceType.LOCAL_POPULATION.value,
        SourceType.BEAST_TIDE.value,
        SourceType.SUMMONING.value,
        SourceType.MENAGERIE_ESCAPE.value,
        SourceType.COMPANION.value,
    }),
    source_required=True,
    source_can_override_location=True,
    cause_required=False,
    resolver_id="resolver.combat",
    cooldown_ticks=18,
    repetition_key="beast_incident",
)


def provenance_from_mapping(source_data: Mapping, place: PlaceContext, current_tick: int = 0) -> ActorProvenance:
    return ActorProvenance(
        actor_id=str(source_data.get("actor_id") or "actor.unknown"),
        current_place_id=str(source_data.get("current_place_id") or place.place_id),
        source_type=str(source_data.get("source_type") or "unknown"),
        source_id=str(source_data.get("source_id") or ""),
        owner_actor_id=str(source_data.get("owner_actor_id") or ""),
        assigned_actor_ids=tuple(str(row) for row in source_data.get("assigned_actor_ids", ()) if row),
        observed_tick=int(source_data.get("observed_tick", current_tick) or 0),
        departed_tick=(
            int(source_data["departed_tick"])
            if source_data.get("departed_tick") is not None else None
        ),
        verified=bool(source_data.get("verified", True)),
        source_state_version=int(source_data.get("source_state_version", 0) or 0),
        label=str(source_data.get("label") or source_data.get("name") or ""),
    )


def validate_beast_incident_context(context: Mapping) -> EligibilityResult:
    place = PlaceContext.from_mapping(context)
    sources = list(context.get("situation_sources") or context.get("sources") or [])
    allowed = BEAST_INCIDENT_SPEC.allowed_source_types
    source_data = next((row for row in sources if str(row.get("source_type")) in allowed), None)
    source = provenance_from_mapping(source_data, place) if source_data else None
    return SituationValidator().validate(SituationCandidate(
        BEAST_INCIDENT_SPEC,
        place,
        source,
        actor_id=str(context.get("actor_stable_id") or context.get("actor_id") or ""),
        current_tick=int(context.get("current_tick", 0) or 0),
    ))
