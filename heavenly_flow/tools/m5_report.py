"""Acceptance and long-horizon integrity report for M5 NPC intent."""

from __future__ import annotations

import json

from core.engine import GameEngine
from systems.npc_intent import AUTHORED_NPC_CORES


REQUIRED_JOURNEY_FIELDS = {
    "originName", "destinationName", "intent", "why", "departTick",
    "arrivalTick", "duration", "route", "result",
}


def build_report(seed: str = "m5-acceptance", soak_years: int = 30) -> dict:
    engine = GameEngine()
    if not engine.initialize(seed=seed, selected_bonuses=[], db_path=":memory:"):
        raise RuntimeError("M5 report world failed to initialize")
    try:
        cast = engine.world.npcs[:10]
        # Make three lives observable at different LOD levels for the report.
        engine._known_npc_ids.update(npc.id for npc in cast[:3])
        engine.player.add_tracked_npc(cast[0].id)

        for tick in range(45 * 24):
            for npc in cast:
                engine.npc_intent_system.tick(npc, engine.world, engine, tick)

        journeys = [row for npc in cast for row in npc.journey_history]
        completed = [row for row in journeys if row.get("status") == "arrived"]
        invalid = [row.get("journeyId") for row in journeys if not REQUIRED_JOURNEY_FIELDS <= set(row) or int(row.get("duration", 0)) <= 0]
        provenance_counts: dict[str, int] = {}
        for npc in cast:
            for belief in npc.beliefs:
                key = str(belief.get("sourceType", "unknown"))
                provenance_counts[key] = provenance_counts.get(key, 0) + 1

        # Daily stepping is intentional for the long horizon: Background LOD
        # aggregates ordinary hours while still resolving persistent travel and
        # tasks. This tests state growth rather than rendering 262,800 frames.
        start_day = 45
        for day in range(start_day, max(start_day, soak_years * 365)):
            tick = day * 24
            for npc in cast:
                engine.npc_intent_system.tick(npc, engine.world, engine, tick)

        relationships = []
        for rel in engine.relationship_manager.relationships.values():
            relationships.append({
                "pair": [rel.char_a_id, rel.char_b_id], "axes": dict(rel.axes),
                "memories": len(rel.memories), "obligations": len(rel.obligations),
                "payoffs": rel.payoffs(),
            })
        return {
            "seed": seed,
            "authoredCast": {
                "definitions": len(AUTHORED_NPC_CORES),
                "instantiated": len(cast),
                "uniqueCoreIds": len({npc.authored_core_id for npc in cast}),
                "fated": sum(npc.is_fated for npc in cast),
                "scriptureGrades": sorted({npc.primary_scripture.get("grade", "") for npc in cast}),
                "roles": [npc.narrative_role for npc in cast],
            },
            "fortyFiveDayTrace": {
                "journeys": len(journeys), "completedJourneys": len(completed),
                "invalidJourneyContracts": invalid,
                "tasksCompleted": sum(len(npc.task_history) for npc in cast),
                "meanJourneyHours": round(sum(row["duration"] for row in journeys) / max(1, len(journeys)), 2),
                "beliefProvenance": provenance_counts,
                "allActorsExplainable": all(npc.planner_explanation for npc in cast),
            },
            "lod": {
                "tracked": engine.npc_intent_system.lod_for(cast[0], engine),
                "known": engine.npc_intent_system.lod_for(cast[1], engine),
                "background": engine.npc_intent_system.lod_for(next(npc for npc in cast[3:] if not npc.is_fated), engine),
                "fated": engine.npc_intent_system.lod_for(next(npc for npc in cast if npc.is_fated), engine),
            },
            "relationships": relationships,
            "longHorizonSoak": {
                "years": soak_years,
                "actorsAlive": sum(npc.is_alive for npc in cast),
                "activeJourneys": sum(bool(npc.travel_state.get("active")) for npc in cast),
                "boundedJourneyHistory": max(len(npc.journey_history) for npc in cast) <= 20,
                "boundedTaskHistory": max(len(npc.task_history) for npc in cast) <= 24,
                "boundedBeliefs": max(len(npc.beliefs) for npc in cast) <= 80,
                "missingPlans": [npc.name for npc in cast if not npc.planner_explanation],
            },
        }
    finally:
        engine.shutdown()


def main() -> None:
    print(json.dumps(build_report(), ensure_ascii=False, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()

