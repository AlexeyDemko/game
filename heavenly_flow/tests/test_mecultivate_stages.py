"""B3: три ступени и подготовленные прорывы.

Проверяется, что готовность — это набор вопросов, а не одно число, что провал
не обнуляет заход, что подготовка тратится один раз и что принятые принципы
меняют само испытание.
"""

from __future__ import annotations

import json
import unittest

from core.mecultivate import breakthroughs
from core.mecultivate import prototype_content as content
from core.mecultivate.definitions import stages
from core.mecultivate.prototype_state import PrototypeState


def clear(state: PrototypeState) -> None:
    state.dismiss_notice()
    state.set_paused(False)


# Даньтянь закрыт Пустым морем Ци, поэтому у каждого основания свой изъян.
FLAW_FOR_VESSEL = {"bones": "empty_qi_sea", "dantian": "devouring_blood",
                   "blood": "devouring_blood"}


def ready_hero(seed: str, vessel: str = "bones") -> PrototypeState:
    """Герой, готовый к первой ступени: основание найдено, тело целое."""
    state = PrototypeState(seed=seed)
    clear(state)
    state.choose_flaw(FLAW_FOR_VESSEL[vessel])
    state.reveal_vessel(vessel)
    result = state.choose_vessel(vessel)
    assert result.ok, result.reason_code
    return state


def run_attempt(state: PrototypeState, limit_days: float = 900.0) -> None:
    """Пройти испытание до конца, отвечая «продолжать» на каждой фазе."""
    guard = 0
    while state.breakthrough.attempt is not None and guard < 4000:
        if state.blocked_by_event():
            state.resolve_decision(breakthroughs.PHASE_CONTINUE)
        if state.paused:
            clear(state)
        state.advance(1.0)
        guard += 1


class StageDefinitionTests(unittest.TestCase):
    def test_five_stages_exist_but_only_three_are_player_content(self):
        self.assertEqual(len(stages.STAGES), 5)
        self.assertEqual(len(stages.PLAYER_STAGES), 3)
        for row in stages.STAGES:
            if row.player_content:
                self.assertTrue(row.groups, row.definition_id)
                self.assertTrue(row.phases, row.definition_id)
            else:
                self.assertFalse(row.groups, row.definition_id)

    def test_the_fourth_stage_never_reaches_the_player(self):
        state = ready_hero("b3-hidden")
        state.breakthrough.stage_index = 3
        view = state.breakthrough_view()
        self.assertEqual(view["next"], {})
        blob = json.dumps(view, ensure_ascii=False)
        self.assertNotIn("reflection", blob)
        self.assertNotIn("ascension", blob)

    def test_every_stage_asks_three_groups(self):
        for row in stages.PLAYER_STAGES:
            group_ids = {group.group_id for group in row.groups}
            self.assertEqual(group_ids, {stages.GROUP_BODY, stages.GROUP_RESOURCE,
                                         stages.GROUP_BUILD}, row.definition_id)


class ReadinessTests(unittest.TestCase):
    def test_readiness_is_questions_with_evidence_not_one_number(self):
        state = ready_hero("b3-ready")
        groups = state.breakthrough_view()["groups"]
        self.assertEqual(len(groups), 3)
        for group in groups:
            self.assertTrue(group["title"])
            for row in group["requirements"]:
                self.assertTrue(row["title"])
                self.assertTrue(row["evidence"], row["id"])
                self.assertIn("met", row)

    def test_an_unmet_requirement_raises_the_known_risk(self):
        calm = ready_hero("b3-risk")
        risky = ready_hero("b3-risk")
        risky.injury_days = 40.0
        self.assertGreater(risky.breakthrough_view()["next"]["knownRisk"],
                           calm.breakthrough_view()["next"]["knownRisk"])

    def test_a_conflict_changes_the_trial(self):
        plain = ready_hero("b3-conflict")
        conflicted = ready_hero("b3-conflict")
        conflicted.accept_principle("yield_to_force")
        conflicted.accept_principle("held_is_not_given")
        self.assertTrue(conflicted.build.conflicts())
        self.assertGreater(conflicted.breakthrough_view()["next"]["knownRisk"],
                           plain.breakthrough_view()["next"]["knownRisk"])

    def test_the_second_stage_needs_a_place_of_power(self):
        state = ready_hero("b3-place")
        state.breakthrough.stage_index = 1
        can, code, _ = breakthroughs.can_begin(state)
        self.assertFalse(can)
        self.assertEqual(code, "needs_place")


class AttemptTests(unittest.TestCase):
    def test_a_passed_stage_moves_the_index_and_is_recorded(self):
        for index in range(12):
            state = ready_hero(f"b3-pass-{index}")
            state.build.loop.stored = 80.0
            self.assertTrue(state.begin_breakthrough().ok)
            run_attempt(state)
            if state.breakthrough.stage_index == 1:
                self.assertEqual(state.breakthrough.history[-1]["result"], "passed")
                self.assertTrue(state.breakthrough.history[-1]["stageName"])
                return
        self.fail("ни один seed не даёт успешного прорыва — риск сломан")

    def test_a_failed_stage_costs_but_never_resets_the_run(self):
        for index in range(12):
            state = ready_hero(f"b3-fail-{index}")
            state.injury_days = 0.0
            state.body = 72
            state.supplies = 10          # заведомо неготов: риск высокий
            day_before = state.day
            self.assertTrue(state.begin_breakthrough().ok)
            run_attempt(state)
            if state.breakthrough.history[-1]["result"] == "failed":
                self.assertEqual(state.breakthrough.stage_index, 0)
                self.assertGreater(state.day, day_before)
                self.assertLess(state.body, 72)
                self.assertGreater(state.breakthrough.ready_after_day, state.day)
                self.assertFalse(state.expired)
                self.assertTrue(state.build.vessel_id)      # билд цел
                return
        self.fail("ни один seed не даёт срыва — риск сломан")

    def test_a_retry_is_refused_until_the_delay_passes(self):
        state = ready_hero("b3-retry")
        state.breakthrough.ready_after_day = state.day + 50
        can, code, text = breakthroughs.can_begin(state)
        self.assertFalse(can)
        self.assertEqual(code, "too_soon")
        self.assertIn("дн", text)

    def test_aids_are_consumed_once_and_lower_the_known_risk(self):
        state = ready_hero("b3-aids")
        state.supplies = 90
        before = state.breakthrough_view()["next"]["knownRisk"]
        with_aid = breakthroughs.forecast(state, ("aid_supplies",))["knownRisk"]
        self.assertLess(with_aid, before)

        self.assertTrue(state.begin_breakthrough(("aid_supplies",)).ok)
        self.assertEqual(state.supplies, 90 - breakthroughs.AID_SUPPLIES_COST)
        self.assertIn("aid_supplies", state.breakthrough.used_aids)

        breakthroughs.retreat(state)
        again = [row for row in breakthroughs.available_aids(state)
                 if row["id"] == "aid_supplies"][0]
        self.assertFalse(again["available"])
        self.assertTrue(again["used"])

    def test_phases_stop_the_world_and_ask(self):
        state = ready_hero("b3-phase")
        self.assertTrue(state.begin_breakthrough().ok)
        for _ in range(60):
            state.advance(1.0)
            if state.blocked_by_event():
                break
        self.assertTrue(state.blocked_by_event())
        self.assertEqual(state.notice["kind"], "breakthrough")
        choices = {row["id"] for row in state.notice["choices"]}
        self.assertEqual(choices, {breakthroughs.PHASE_CONTINUE, breakthroughs.PHASE_RETREAT})

        day = state.day
        state.advance(10.0)
        self.assertEqual(state.day, day)     # мир стоит, пока не ответишь

    def test_the_first_decision_comes_after_a_phase_not_at_the_start(self):
        """Решение спрашивают на границе фаз, а не в первый же день."""
        state = ready_hero("b3-phase-start")
        state.begin_breakthrough()
        state.advance(1.0)
        self.assertFalse(state.blocked_by_event())
        definition = stages.stage_by_index(1)
        phase_size = definition.days / len(definition.phases)
        for _ in range(120):
            if state.blocked_by_event():
                break
            state.advance(1.0)
        self.assertTrue(state.blocked_by_event())
        self.assertGreaterEqual(state.breakthrough.attempt.days_done, phase_size)

    def test_retreat_keeps_the_body_and_the_run(self):
        state = ready_hero("b3-retreat")
        state.begin_breakthrough()
        body = state.body
        for _ in range(60):
            state.advance(1.0)
            if state.blocked_by_event():
                break
        self.assertTrue(state.resolve_decision(breakthroughs.PHASE_RETREAT))
        self.assertIsNone(state.breakthrough.attempt)
        self.assertEqual(state.body, body)
        self.assertEqual(state.breakthrough.history[-1]["result"], "retreated")
        self.assertEqual(state.breakthrough.stage_index, 0)


class PrincipleHookTests(unittest.TestCase):
    def test_broken_holds_better_lets_scars_answer_for_the_body(self):
        state = ready_hero("b3-hook-scars")
        state.body = 40
        met, _ = breakthroughs.check(state, "body_whole")
        self.assertFalse(met)

        state.accept_principle("broken_holds_better")
        state.build.loop.scars = 2
        met, evidence = breakthroughs.check(state, "body_whole")
        self.assertTrue(met)
        self.assertIn("рубц", evidence)

    def test_yield_to_force_makes_a_retreat_free(self):
        patient = ready_hero("b3-hook-yield")
        patient.accept_principle("yield_to_force")
        patient.begin_breakthrough()
        breakthroughs.retreat(patient)
        self.assertEqual(patient.breakthrough.ready_after_day, 0.0)

        plain = ready_hero("b3-hook-plain")
        plain.begin_breakthrough()
        breakthroughs.retreat(plain)
        self.assertGreater(plain.breakthrough.ready_after_day, plain.day)

    def test_do_not_hoard_changes_what_the_foundation_check_asks(self):
        hoarder = ready_hero("b3-hook-hoard", vessel="dantian")
        hoarder.build.loop.stored = 5.0
        met, _ = breakthroughs.check(hoarder, "vessel_charged")
        self.assertFalse(met)

        spender = ready_hero("b3-hook-spend", vessel="dantian")
        spender.accept_principle("do_not_hoard")
        spender.build.loop.stored = 5.0
        met, evidence = breakthroughs.check(spender, "vessel_charged")
        self.assertTrue(met)
        self.assertIn("расход", evidence)

    def test_blood_is_asked_for_heat_now_not_for_a_hoard(self):
        state = ready_hero("b3-hook-blood", vessel="blood")
        met, evidence = breakthroughs.check(state, "vessel_charged")
        self.assertFalse(met)
        self.assertIn("не активен", evidence)

        state.supplies = 90
        state.stoke_blood()
        met, evidence = breakthroughs.check(state, "vessel_charged")
        self.assertTrue(met)
        self.assertIn("активен", evidence)


class SerializationTests(unittest.TestCase):
    def test_the_breakthrough_snapshot_survives_json(self):
        state = ready_hero("b3-json")
        state.begin_breakthrough(("aid_rest",))
        for _ in range(40):
            state.advance(1.0)
            if state.blocked_by_event():
                break
        json.dumps(state.snapshot(), ensure_ascii=False)
        payload = state.presentation()
        json.dumps(payload, ensure_ascii=False)
        self.assertIn("breakthrough", payload)
        self.assertIn("attempt", state.snapshot()["breakthrough"])

    def test_a_trial_runs_at_the_same_speed_as_everything_else(self):
        """Множителя нет нигде: секунда — это день, чем бы герой ни занимался.

        Раньше испытание шло вдвое быстрее дороги. Из-за этого вся жизнь
        укладывалась в восемнадцать минут, а лестница работ проходилась за
        полторы, и уровень открывался раньше, чем игрок успевал прочитать, за что.
        """
        state = ready_hero("b3-rate")
        state.begin_breakthrough()
        before = state.day
        state.advance(1.0)
        moved = state.day - before
        self.assertEqual(content.DAYS_PER_REAL_SECOND,
                         content.ACTIVITY_DAYS_PER_REAL_SECOND)
        self.assertAlmostEqual(content.DAYS_PER_REAL_SECOND, moved, places=6)

    def test_two_runs_with_one_seed_resolve_identically(self):
        first = ready_hero("b3-same")
        second = ready_hero("b3-same")
        for state in (first, second):
            state.begin_breakthrough()
            run_attempt(state)
        self.assertEqual(first.breakthrough.snapshot(), second.breakthrough.snapshot())


if __name__ == "__main__":
    unittest.main()
