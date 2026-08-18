"""Generate the reproducible Situated Situation Kernel report for M1."""

from __future__ import annotations

import json
from collections import Counter

from core.engine import GameEngine
from core.ids import InstanceIdFactory, use_instance_id_factory
from core.rng_streams import RngStreamRegistry
from core.situations import PLACE_KIND_DEFINITIONS, validate_beast_incident_context
from systems.random_events import RandomEventsGenerator
from systems.situation_director import SituationDirector, all_situation_specs


def _source(source_type: str, place_id: str, actor_id: str) -> dict:
    return {
        "actor_id": actor_id,
        "current_place_id": place_id,
        "source_type": source_type,
        "source_id": f"source:{actor_id}",
        "observed_tick": 0,
        "verified": True,
    }


def _context(kind: str, place_id: str) -> dict:
    definition = PLACE_KIND_DEFINITIONS[kind]
    context = {
        "actor_id": 0,
        "actor_stable_id": "actor_m1_report",
        "region_name": "M1 Report Region",
        "region_stable_id": "region_m1_report",
        "place_stable_id": place_id,
        "place_name": f"Report {kind}",
        "place_kind": kind,
        "place_tags": sorted(definition.tags),
        "law_level": definition.law_level,
        "security": definition.security,
        "witness_policy": definition.witness_policy,
        "witness_ids": [f"public:{place_id}"] if kind == "city" else [],
        "nearby_npcs": [{
            "id": 77,
            "stable_id": "actor_m1_nearby",
            "name": "Report Cultivator",
            "current_place_id": place_id,
            "relationship": "neutral",
            "relationship_value": 0,
            "relationship_memory": "",
        }],
        "danger": 8 if kind == "danger" else 3,
        "qi_density": 6,
        "situation_sources": [
            _source("place_state", place_id, place_id),
            _source("present_actor", place_id, "actor_m1_nearby"),
        ],
    }
    if kind == "danger":
        context["situation_sources"].append(_source("local_population", place_id, "wildlife_m1"))
    return context


def _eligibility_fixtures() -> dict:
    city = _context("city", "place_m1_city")
    danger = _context("danger", "place_m1_danger")
    invented_city = {**city, "situation_sources": []}
    beast_tide_city = {
        **city,
        "situation_sources": [_source("beast_tide", city["place_stable_id"], "pressure_m1_tide")],
    }
    wrong_place = {
        **danger,
        "situation_sources": [_source("local_population", "place_elsewhere", "wildlife_elsewhere")],
    }
    return {
        "invented_beast_in_city": validate_beast_incident_context(invented_city).allowed,
        "explicit_beast_tide_in_city": validate_beast_incident_context(beast_tide_city).allowed,
        "local_beast_in_habitat": validate_beast_incident_context(danger).allowed,
        "source_from_another_place": validate_beast_incident_context(wrong_place).allowed,
    }


def _candidate_stress(samples: int = 200) -> dict:
    registry = RngStreamRegistry("m1-report")
    ids = InstanceIdFactory("m1-report")
    director = SituationDirector(registry.stream("director.schedule"))
    generator = RandomEventsGenerator()
    city = _context("city", "place_m1_stress_city")
    danger = _context("danger", "place_m1_stress_danger")
    event_counts = Counter()
    city_beasts = 0

    with registry.legacy_scope("m1.report.candidates"), use_instance_id_factory(ids):
        for index in range(samples):
            context = city if index < samples // 2 else danger
            event = generator.generate_event(
                "M1 Reporter", 2, 0.5, 0.5, index * 20,
                context=context, force=True,
            )
            if event is None:
                continue
            event_counts[event.event_type.value] += 1
            record, accepted = director.consider_event(event, index * 20)
            if accepted:
                director.resolve_event(record, event)
                if record.place.kind == "city" and event.data.get("opponent_kind") == "beast":
                    city_beasts += 1

    metrics = director.metrics()
    reasons = Counter(
        reason
        for record in director.rejected
        for reason in record.eligibility.reason_codes
    )
    return {
        "candidates": samples,
        "event_types": dict(sorted(event_counts.items())),
        "accepted": metrics["accepted"],
        "rejected_by_budget_or_eligibility": metrics["rejected"],
        "rejection_reasons": dict(sorted(reasons.items())),
        "important": metrics["important"],
        "important_contract_complete": metrics["important_contract_complete"],
        "incompatible_place_accepted": metrics["incompatible_place_accepted"],
        "city_beast_incidents": city_beasts,
    }


def _engine_propagation() -> dict:
    engine = GameEngine()
    if not engine.initialize(seed="m1-report-engine", selected_bonuses=[], db_path=":memory:"):
        raise RuntimeError("Could not initialize M1 report engine")
    try:
        _, context = engine._get_player_region_context()
        place_id = context.get("place_stable_id")
        sources = list(context.get("situation_sources") or [])
        return {
            "current_place": place_id,
            "source_count": len(sources),
            "all_sources_at_current_place": all(row.get("current_place_id") == place_id for row in sources),
            "nearby_actor_count": len(context.get("nearby_npcs") or []),
            "all_nearby_at_current_place": all(
                row.get("current_place_id") == engine.player.current_place_id
                for row in context.get("nearby_npcs") or []
            ),
        }
    finally:
        engine.shutdown()


def build_report() -> dict:
    return {
        "contract_version": 1,
        "place_kinds": sorted(PLACE_KIND_DEFINITIONS),
        "situation_specs": [spec.definition_id for spec in all_situation_specs()],
        "eligibility_fixtures": _eligibility_fixtures(),
        "current_place_propagation": _engine_propagation(),
        "candidate_stress": _candidate_stress(),
    }


if __name__ == "__main__":
    print(json.dumps(build_report(), ensure_ascii=False, indent=2, sort_keys=True))
