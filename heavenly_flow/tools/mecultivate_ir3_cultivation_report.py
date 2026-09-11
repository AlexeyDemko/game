"""Partial IR3 continuation: ordinary diagnosis and a bell-free Tempering route."""
import json

from core.mecultivate import breakthroughs
from tools.mecultivate_ir3_report import start


def advance_until(state, predicate, limit=4000):
    for _ in range(limit):
        if predicate():
            return
        if state.blocked_by_event():
            notice = state.notice or {}
            if notice.get("kind") == "breakthrough":
                assert state.resolve_decision(breakthroughs.PHASE_CONTINUE)
            else:
                raise AssertionError(f"Unscripted decision: {notice}")
        state.set_paused(False)
        state.advance(.25)
    raise AssertionError("Cultivation trace exceeded its time budget")


def prepare(flaw="empty_qi_sea"):
    state = start(flaw)
    assert state.start_activity("study_body_limits")
    advance_until(state, lambda: state.activity is None)
    assert state.flaw_understood
    assert state.choose_vessel("bones").ok
    assert state.start_activity("stone_carry")
    advance_until(state, lambda: state.activity is None or state.activity.get("cycle", 0) >= 1)
    state.stop_activity()
    assert state.build.loop.stored >= 4
    # The current food economy is measured, not bypassed with debug supplies.
    while state.supplies < 110:
        assert state.start_activity("forage_roadside")
        advance_until(state, lambda: state.activity is None)
    assert state.hungry_days_total == 0
    return state


def finish_trial(state):
    assert state.begin_breakthrough(("aid_insight", "aid_rest")).ok
    advance_until(state, lambda: state.breakthrough.attempt is None)
    assert state.breakthrough.stage_index == 1, state.breakthrough.history
    assert state.hungry_days_total == 0
    return state


def trace(flaw="empty_qi_sea"):
    state = prepare(flaw)
    before = state.hero_stats()
    lifespan = state.lifespan_expectation_days
    prepared_day = state.day
    finish_trial(state)
    return state, {"flaw": flaw, "preparedDay": prepared_day, "temperingDay": state.day,
                   "supplies": state.supplies, "hungryDays": state.hungry_days_total,
                   "before": before, "after": state.hero_stats(),
                   "extraLifeDays": state.lifespan_expectation_days - lifespan,
                   "activities": state.activity_completion_counts}


if __name__ == "__main__":
    print(json.dumps([trace(f)[1] for f in ("empty_qi_sea", "torn_meridians", "devouring_blood")],
                     ensure_ascii=False, indent=2))
    print("Одна телесная трасса с тремя изъянами, не две разные трассы IR3.")
