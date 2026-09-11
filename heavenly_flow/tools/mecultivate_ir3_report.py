"""Partial IR3: real start, conditioning, unarmed duel, spend its reward."""
from __future__ import annotations

import json
from statistics import mean

from core.mecultivate import combat, encounters, prototype_content as content
from core.mecultivate.prototype_state import PrototypeState

SEED = "mecultivate-static-lowland"


def start(flaw_id="empty_qi_sea"):
    state = PrototypeState(SEED, province_mode=True)
    state.dismiss_notice()
    assert state.choose_flaw(flaw_id).ok
    state.set_paused(False)
    return state


def advance_until(state, predicate, limit=400):
    for _ in range(limit):
        if predicate():
            return
        # No automatic choice of unknown events or bypass of modal decisions.
        assert not state.blocked_by_event(), state.notice
        state.set_paused(False)
        state.advance(.25)
    raise AssertionError("IR3 trace exceeded its day budget")


def train(state):
    assert state.start_activity("body_conditioning")
    advance_until(state, lambda: state.activity is None)
    assert state.conditioning_level == state.conditioning_cap()


def fight(state, loadout=()):
    assert state.begin_encounter("training_duel").ok
    assert state.start_combat("balanced", "defeat", loadout)
    assert state.complete_combat_replay()
    assert state.close_combat()


def trace(flaw_id="empty_qi_sea"):
    state = start(flaw_id)
    before = state.hero_stats()
    train(state)
    after = state.hero_stats()
    training_day = state.day
    assert not state.build.technique_ids
    fight(state)
    assert state.combat_result == "победа"
    assert state.build.insight == 1
    assert "source_block" in state.build.technique_progress.observed_sources
    fight_day = state.day
    assert state.study_technique_source("source_block").ok
    assert state.build.insight == 0
    assert "block" in state.build.technique_ids
    assert state.base_upkeep_per_day == content.UPKEEP_PER_DAY
    assert state.supplies < content.STARTING_SUPPLIES
    assert state.hungry_days_total == 0
    return state, {"flaw": flaw_id, "trainingDay": training_day,
                   "fightDay": fight_day, "blockDay": state.day,
                   "supplies": state.supplies, "before": before, "after": after,
                   "reward": state.combat_record["aftermath"]}


def comparison():
    state = start()
    before = state.hero_stats()
    train(state)
    result = []
    for stats in (before, state.hero_stats()):
        outcomes = []
        for index in range(30):
            _, outcome, _, _ = combat.resolve_fight(
                seed=f"ir3-matrix-{index}", build=start().build, hero_stats=stats,
                enemy_profile=encounters.profile("fast_rival"), encounter_id="comparison",
                stance_id="balanced", objective_id="defeat", prepared_ids=(), safe_training=True)
            outcomes.append(outcome)
        result.append({"wins": sum(o.success for o in outcomes),
                       "turns": mean(o.turns for o in outcomes),
                       "remainingHp": mean(o.hero_hp for o in outcomes)})
    assert result[1]["turns"] < result[0]["turns"]
    assert result[1]["remainingHp"] > result[0]["remainingHp"]
    return result


if __name__ == "__main__":
    rows = [trace(flaw)[1] for flaw in ("empty_qi_sea", "torn_meridians", "devouring_blood")]
    print(json.dumps({"partialIR3": rows, "sameSeedsCombatComparison": comparison()},
                     ensure_ascii=False, indent=2))
    print("Только первая часть IR3. Интерес и ручная приёмка не проверены.")
