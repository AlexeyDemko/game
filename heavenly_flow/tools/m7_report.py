"""Acceptance report for the M7 sect and authored-story vertical system."""

from __future__ import annotations

import json

from core.engine import GameEngine
from systems.factions import SCRIPTURES
from systems.story_runtime import STORIES


def build_report(seed: str = "m7-acceptance") -> dict:
    engine = GameEngine()
    if not engine.initialize(seed=seed, selected_bonuses=[], db_path=":memory:"):
        raise RuntimeError("M7 report world failed to initialize")
    try:
        accepted, _ = engine.petition_verdant_reed()
        committed_hours = 0
        for duty_id in ("duty.garden_shift", "duty.clinic_watch", "duty.reed_route"):
            duty_accepted, message = engine.accept_sect_duty(duty_id)
            if not duty_accepted:
                raise RuntimeError(message)
            assignment = engine.sect_system.membership(0).active_duty
            committed_hours += assignment["workUntilTick"] - assignment["acceptedTick"]
            engine.time_system._current_tick = assignment["workUntilTick"]
            engine.time_system._game_hours = assignment["workUntilTick"]
            completed, message = engine.complete_sect_duty()
            if not completed:
                raise RuntimeError(message)
        admitted, _ = engine.evaluate_sect_admission()

        member = engine.sect_system.membership(0)
        scripture = next(
            row for row in SCRIPTURES.values()
            if row.family_method_id == engine.player.cultivation_method.definition_id
        )
        teacher = next(
            npc for npc in engine.world.npcs
            if npc.authored_core_id in scripture.teacher_cores
        )
        engine.relationship_manager.get_or_create_relationship(0, teacher.id).adjust_axes(
            {"trust": 20, "respect": 20}
        )
        member.sponsor_id = teacher.id
        mentor_accepted, _ = engine.choose_sect_mentor(teacher.id)
        old_method_id = engine.player.cultivation_method.method_id
        old_node_choices = dict(engine.player.cultivation_method.node_choices)
        restored, _ = engine.study_sect_scripture(scripture.scripture_id)

        transformations = {}
        for outcome in ("reform", "orthodox", "split"):
            probe = GameEngine()
            if not probe.initialize(seed=f"{seed}-{outcome}", selected_bonuses=[], db_path=":memory:"):
                raise RuntimeError(f"M7 {outcome} probe failed to initialize")
            try:
                applied, _ = probe.sect_system.apply_council_outcome(
                    outcome, ["evidence:garden_draw"], 100
                )
                state = probe.sect_system.verdant
                transformations[outcome] = {
                    "applied": applied,
                    "state": state.transformation,
                    "publicClinic": state.public_clinic,
                    "gardenDraw": state.garden_draw,
                }
            finally:
                probe.shutdown()

        routine = [
            {
                "id": index,
                "tick": index * 2,
                "type": "npc_travel",
                "message": "routine duty",
                "data": {"intent": "stand watch"},
            }
            for index in range(12)
        ]
        routine.append({
            "id": 99,
            "tick": 25,
            "type": "story_beat",
            "message": "a council refusal changed the relationship",
            "data": {"significance": "turning_point"},
        })
        fates = engine.story_system.filter_fate_events(routine, "x8")

        return {
            "seed": seed,
            "sect": {
                "singleAuthoritativeState": engine.sect_system.verdant.name,
                "petitionAccepted": accepted,
                "threeProofs": sorted(member.proofs),
                "committedHours": committed_hours,
                "admitted": admitted,
                "rank": member.rank.value,
                "oathLiability": member.oath_liability,
                "transformations": transformations,
            },
            "stories": {
                "authoredChains": len(STORIES),
                "authoredBeats": sum(len(row.beats) for row in STORIES.values()),
                "types": sorted(row.scope for row in STORIES.values()),
                "fatesRowsAfter12RoutineAnd1TurningPointAtX8": len(fates),
                "routineRowsCollapsed": any(row["type"] == "routine_summary" for row in fates),
            },
            "scripture": {
                "mentorAccepted": mentor_accepted,
                "restored": restored,
                "scripture": engine.player.cultivation_method.scripture_name,
                "grade": engine.player.cultivation_method.scripture_grade,
                "realmCeiling": engine.player.cultivation_method.realm_ceiling_name,
                "mechanicalMethodPreserved": old_method_id == engine.player.cultivation_method.method_id,
                "nodeChoicesPreserved": old_node_choices == engine.player.cultivation_method.node_choices,
            },
        }
    finally:
        engine.shutdown()


def main() -> None:
    print(json.dumps(build_report(), ensure_ascii=False, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
