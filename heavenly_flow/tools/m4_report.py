"""Deterministic acceptance report for the M4 finite economy."""

from __future__ import annotations

import json

from core.engine import GameEngine
from systems.crafting import RECIPE_DEFINITIONS
from systems.economy import RESOURCE_DEFINITIONS
from systems.tasks import TASK_TEMPLATES


CRITICAL = (
    "resource.moon_dew",
    "resource.five_color_essence",
    "resource.refined_iron_sand",
)


def build_report(seed: str = "m4-acceptance") -> dict:
    engine = GameEngine()
    if not engine.initialize(seed=seed, selected_bonuses=[], db_path=":memory:"):
        raise RuntimeError("M4 report world failed to initialize")
    try:
        economy = engine.economy_system
        initial = {}
        for resource_id in CRITICAL:
            producer = economy.producer_for(resource_id)
            initial[resource_id] = {
                "total": economy.total_quantity(resource_id),
                "free": economy.free_quantity(resource_id),
                "reserved": sum(lot.reserved_quantity for lot in economy.lots if lot.resource_id == resource_id),
                "sourcePlaceId": producer.place_id,
                "acquisitionRoutes": [row["id"] for row in economy.acquisition_routes(resource_id)],
            }

        day_events = []
        for day in range(1, 91):
            day_events.extend(economy.update_day(day * 24))

        deadlocks = []
        for resource_id in CRITICAL:
            producer = economy.producer_for(resource_id)
            if producer is None or producer.condition <= 0 or len(economy.acquisition_routes(resource_id)) < 3:
                deadlocks.append(resource_id)
        produced = sum(row.produced_total for row in economy.producers.values())
        ledger = sum(row.quantity for row in economy.lots)
        return {
            "seed": seed,
            "content": {
                "resources": len(RESOURCE_DEFINITIONS),
                "recipes": len(RECIPE_DEFINITIONS),
                "worldStateTasks": len(TASK_TEMPLATES),
                "markets": len(economy.market_place_ids),
            },
            "criticalInitialState": initial,
            "ninetyDaySoak": {
                "producedQuantity": produced,
                "ledgerQuantityIncludingConsumed": ledger,
                "conservationPass": produced == ledger,
                "shortageCount": len(economy.shortages),
                "shortageResources": sorted({row["resourceId"] for row in economy.shortages}),
                "productionEvents": sum(row.get("type") == "production" for row in day_events),
                "shipmentEvents": sum(row.get("type") == "shipment" for row in day_events),
                "negativeLots": sum(row.quantity <= 0 or row.reserved_quantity > row.quantity for row in economy.lots),
                "permanentDeadlocks": deadlocks,
            },
            "progression": {
                "startingTechniques": len(engine.player.techniques),
                "omenFirstMinDays": 10,
                "omenCooldownDays": "30–90",
                "freshLifeDaoPoints": engine._calculate_dao_earned(engine.player),
                "progressiveDisclosureFlags": dict(engine.player.feature_unlocks),
            },
        }
    finally:
        engine.shutdown()


def main() -> None:
    print(json.dumps(build_report(), ensure_ascii=False, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()

