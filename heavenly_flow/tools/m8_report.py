"""Acceptance evidence for the integrated M8 Reedfall vertical slice."""

from __future__ import annotations

import json

from core.engine import GameEngine
from systems.enemies import ENEMY_ARCHETYPES, THREAT_LADDER
from systems.reedfall_campaign import CAMPAIGN_EVENTS, PROLOGUE_SCENES, SCRIPTURE_TRAILS
from systems.story_runtime import STORIES
from systems.tasks import TASK_TEMPLATES


def _finish_prologue(engine: GameEngine) -> None:
    for choice in ("save_slate", "warn_lines", "continue", "method.five_elements.fragmented"):
        success, message = engine.respond_to_prologue(choice)
        if not success:
            raise RuntimeError(message)


def build_report(seed: str = "m8-acceptance") -> dict:
    engine = GameEngine()
    if not engine.initialize(seed=seed, selected_bonuses=[], db_path=":memory:"):
        raise RuntimeError("M8 world failed to initialize")
    try:
        initial_known = [row.definition_id for row in engine.world.places if row.discovered]
        _finish_prologue(engine)
        quest = engine.get_available_quest(engine.current_place.id)
        accepted, accept_message = engine.accept_place_quest(quest["id"])
        target = engine.get_place(quest["target_place_id"])
        route = engine.world.route_plan(engine.current_place.id, target.id, discovered_only=True)
        travelled, travel_message = engine.travel_player_to_place(target.id)
        if travelled:
            engine._advance_player_travel(engine._player_travel["arrive_tick"])
        resolved, resolve_message = engine.resolve_place_quest(quest["id"], "rescue")
        task_target_state = target.province_state

        engine.reedfall_campaign.climax_status = "available"
        climax_ok, climax_message = engine.resolve_regional_climax("civic", "redirect")

        return {
            "seed": seed,
            "contentCeilings": {
                "places": len(engine.world.places), "routes": len(engine.world.routes),
                "significantNpcs": len(engine.world.npcs), "tasks": len(TASK_TEMPLATES),
                "situatedEvents": len(CAMPAIGN_EVENTS), "enemyArchetypes": len(ENEMY_ARCHETYPES),
                "threatTiers": [row.tier for row in THREAT_LADDER],
                "storyAndPrologueBeats": sum(len(row.beats) for row in STORIES.values()) + len(PROLOGUE_SCENES),
                "scriptures": {
                    "damaged": sum(row.tier == "damaged" for row in SCRIPTURE_TRAILS),
                    "attainable": sum(row.tier in {"mortal", "spirit"} for row in SCRIPTURE_TRAILS),
                    "highTrails": sum(row.tier == "high_trail" for row in SCRIPTURE_TRAILS),
                },
            },
            "onboarding": {
                "initialKnownPlaces": initial_known,
                "prologueComplete": engine.reedfall_campaign.prologue_status == "complete",
                "worldFact": "save_slate" in engine.reedfall_campaign.prologue_facts,
                "starterGrade": engine.player.cultivation_method.grade,
            },
            "taskRouteConsequence": {
                "accepted": accepted, "acceptMessage": accept_message,
                "revealedRouteIds": [row.route_id for row in route],
                "travelled": travelled, "travelMessage": travel_message,
                "resolved": resolved, "resolveMessage": resolve_message,
                "targetState": task_target_state,
            },
            "regionalClimax": {
                "resolved": climax_ok, "message": climax_message,
                "outcome": engine.reedfall_campaign.climax_outcome,
                "placeStates": dict(engine.reedfall_campaign.place_states),
            },
            "map": {
                "artDirection": "Living Ink",
                "terrainAsset": "ui/assets/maps/reedfall-living-ink-base.png",
                "runtimeRoutes": len(engine.world.routes),
                "unknownFogPockets": sum(not row.discovered for row in engine.world.places),
            },
        }
    finally:
        engine.shutdown()


def main() -> None:
    print(json.dumps(build_report(), ensure_ascii=False, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
