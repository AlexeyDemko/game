"""Generate deterministic combat, event and economy baselines for M0."""

from __future__ import annotations

import json
from collections import Counter

from characters.character import Character, CultivationState
from core.content_validation import build_core_definition_registry
from core.rng_streams import RngStreamRegistry
from core.scenario import ScenarioCommand, ScenarioHarness
from core.situations import validate_beast_incident_context
from systems.random_events import RandomEventsGenerator


def _combat_report() -> dict:
    report = {}
    for path in ("Sword", "Body", "Soul"):
        before = Character(
            talent=50, luck=50,
            cultivation=CultivationState(stage=1, sublevel=9, path=path),
        )
        after = Character(
            talent=50, luck=50,
            cultivation=CultivationState(stage=2, sublevel=1, path=path),
        )
        before_stats = before.get_base_combat_stats()
        after_stats = after.get_base_combat_stats()
        report[path] = {
            "body_refinement_9": {
                key: round(before_stats[key], 2) for key in ("attack", "defense", "speed")
            },
            "qi_condensation_1": {
                key: round(after_stats[key], 2) for key in ("attack", "defense", "speed")
            },
            "monotonic": all(after_stats[key] > before_stats[key] for key in ("attack", "defense", "speed")),
        }
    return report


def _event_report(samples: int = 250) -> dict:
    city = {
        "region_name": "Baseline City",
        "place_stable_id": "place_aaaaaaaaaaaaaaaaaaaa",
        "place_kind": "city",
        "place_tags": ["city", "civilized", "lawful"],
        "nearby_npcs": [],
        "danger": 5,
        "qi_density": 5,
    }
    wild = {
        "region_name": "Baseline Wilds",
        "place_stable_id": "place_bbbbbbbbbbbbbbbbbbbb",
        "place_kind": "danger",
        "place_tags": ["danger", "wild", "beast_habitat"],
        "situation_sources": [{
            "actor_id": "wildlife:baseline",
            "current_place_id": "place_bbbbbbbbbbbbbbbbbbbb",
            "source_type": "local_population",
        }],
        "nearby_npcs": [],
        "danger": 7,
        "qi_density": 5,
    }
    registry = RngStreamRegistry("m0-event-baseline")
    counts = {}
    beast_counts = {}
    for label, context in (("city", city), ("wild", wild)):
        generator = RandomEventsGenerator()
        with registry.legacy_scope(f"director.baseline.{label}"):
            events = [
                generator.generate_event("Baseline", 1, 0.5, 0.5, tick, context=context, force=True)
                for tick in range(1, samples + 1)
            ]
        counts[label] = dict(sorted(Counter(event.event_type.value for event in events if event).items()))
        beast_counts[label] = sum(event.data.get("opponent_kind") == "beast" for event in events if event)
    return {
        "samples_per_context": samples,
        "event_type_counts": counts,
        "beast_incidents": beast_counts,
        "city_beast_eligible": validate_beast_incident_context(city).allowed,
        "wild_beast_eligible": validate_beast_incident_context(wild).allowed,
    }


def _economy_report() -> dict:
    from core.engine import GameEngine

    engine = GameEngine()
    if not engine.initialize(seed="m0-economy-baseline", selected_bonuses=[], db_path=":memory:"):
        raise RuntimeError("Could not initialize economy baseline")
    try:
        shops = [place for place in engine.world.places if "Shop" in place.services]
        stocks = {place.stable_id: engine.get_shop_stock(place.id) for place in shops}
        method_resources = {method.resource_name for method in [engine.player.cultivation_method] if method}
        quest_resources = {quest["reward_resource"] for quest in engine._place_quests}
        return {
            "shop_count": len(shops),
            "stock_rows": sum(len(rows) for rows in stocks.values()),
            "price_range": [
                min(row["price"] for rows in stocks.values() for row in rows),
                max(row["price"] for rows in stocks.values() for row in rows),
            ],
            "starter_method_resource_has_quest_source": method_resources.issubset(quest_resources),
            "quest_count": len(engine._place_quests),
        }
    finally:
        engine.shutdown()


def build_report() -> dict:
    registry = build_core_definition_registry()
    scenario = ScenarioHarness().run(
        "m0-report-repro",
        [ScenarioCommand("set_player_activity", ("cultivate",)), ScenarioCommand("advance_ticks", (12,))],
    )
    return {
        "contract_version": 1,
        "combat": _combat_report(),
        "events": _event_report(),
        "economy": _economy_report(),
        "definitions": {
            "count": len(registry.records),
            "issues": [issue.__dict__ for issue in registry.validate()],
        },
        "repro": {
            "seed": scenario.seed,
            "commands": len(scenario.commands),
            "state_hash": scenario.state_hash,
        },
    }


if __name__ == "__main__":
    print(json.dumps(build_report(), ensure_ascii=False, indent=2, sort_keys=True))
