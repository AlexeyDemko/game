"""H1: схема занятия и опорная трасса первого часа.

До этой вехи исход занятия был размазан по восьми таблицам содержания и цепочке
`elif activity_id == ...`. Прочитать по одному занятию, что оно на самом деле
даёт, было негде — поэтому занятия и ощущались одинаковыми.

Проверяется не наличие полей, а три обещания H1:

* план описывает то, что занятие действительно делает, и расхождение ловится;
* у занятия бывает несколько настоящих выходов, а не одна награда;
* устойчивая фаза переживает прерывание, и это меняет решение игрока.
"""

from __future__ import annotations

import json
import unittest

from core.mecultivate import activities as activity_schema
from core.mecultivate import prototype_content as content
from core.mecultivate.province import CURATED_SEEDS
from core.mecultivate.prototype_state import PrototypeState
from tools import mecultivate_hour_report as hour


def clear(state: PrototypeState) -> None:
    state.dismiss_notice()
    state.set_paused(False)


def practising(seed: str = "h1") -> PrototypeState:
    state = PrototypeState(seed=seed)
    clear(state)
    assert state.start_activity("qi_meditation")
    return state


def run(state: PrototypeState, days: int) -> None:
    for _ in range(days):
        if state.paused:
            clear(state)
        else:
            state.advance(1.0)


class SchemaTests(unittest.TestCase):
    def test_every_plan_matches_the_activity_it_describes(self):
        problems = activity_schema.validate(
            content.ACTIVITIES, content.ACTIVITY_MASTERIES, content.RUMORS)
        self.assertEqual([], problems)

    def test_validation_catches_a_plan_that_promises_what_is_not_there(self):
        """Гарантия смысла проверки: несовпадение обязано падать."""
        broken = activity_schema.ActivityPlan(
            "qi_meditation",
            goal_contribution=activity_schema.GOAL_UNDERSTAND_FLAW,
            gains=(activity_schema.Gain(activity_schema.GAIN_MASTERY, 99,
                                        ref="riverwork"),),
            costs=(activity_schema.Cost(activity_schema.COST_DAYS, 3),),
        )
        original = activity_schema.PLANS
        try:
            activity_schema.PLANS = (broken,)
            problems = activity_schema.validate(
                content.ACTIVITIES, content.ACTIVITY_MASTERIES, content.RUMORS)
        finally:
            activity_schema.PLANS = original

        self.assertTrue(any("опыта мастерства" in row for row in problems))
        self.assertTrue(any("дней" in row for row in problems))

    def test_a_migrated_activity_gives_the_player_more_than_one_term(self):
        """Одна награда — это не выбор.

        У содержательного занятия выборов несколько, потому что выходов
        несколько. У повторяемой практики выход бывает один, но к нему
        прилагаются объявленная цена и объявленный предел: решение игрока —
        докуда идти и чем платить. Пустой ни того, ни другого план не проходит.
        """
        for activity_id in activity_schema.migrated():
            with self.subTest(activity=activity_id):
                self.assertGreaterEqual(activity_schema.real_terms(activity_id), 2)

    def test_a_content_activity_still_needs_several_outputs(self):
        """Послабление сделано только для повторяемой практики."""
        for row in activity_schema.PLANS:
            if row.repeat.mode != activity_schema.REPEAT_ONCE:
                continue
            with self.subTest(activity=row.definition_id):
                self.assertGreaterEqual(
                    activity_schema.real_outputs(row.definition_id), 2)

    def test_only_the_first_set_is_migrated(self):
        """H1 берёт форму, а не переносит каталог."""
        migrated = set(activity_schema.migrated())

        self.assertLessEqual(len(migrated), 12)
        self.assertIn("qi_meditation", migrated)
        self.assertTrue(migrated & {"talk_reed_bay", "ask_city_reed"})

    def test_an_unmigrated_activity_simply_has_no_plan(self):
        self.assertIsNone(activity_schema.plan("forage_roadside"))
        self.assertEqual(0, activity_schema.real_outputs("forage_roadside"))
        self.assertEqual((), activity_schema.milestone_effects("forage_roadside"))
        self.assertFalse(activity_schema.keeps_milestones("forage_roadside"))
        self.assertFalse(activity_schema.repeats("forage_roadside"))

    def test_a_declared_phase_must_be_kept_by_the_interrupt_policy(self):
        for row in activity_schema.PLANS:
            if row.milestone_effects:
                self.assertEqual(activity_schema.INTERRUPT_KEEP_MILESTONES,
                                 row.interrupt_policy, row.definition_id)


class MilestoneEffectTests(unittest.TestCase):
    def test_the_phase_pays_before_the_activity_ends(self):
        state = practising("h1-phase")
        self.assertFalse(state.flaw_understood)

        run(state, 45)

        self.assertTrue(state.flaw_understood)
        self.assertIn("qi_meditation.leak", state.activity_effects)
        self.assertIsNotNone(state.activity)

    def test_an_interrupted_practice_keeps_what_was_understood(self):
        """Ради этого фаза и заводится: сорок дней не пропадают зря."""
        state = practising("h1-interrupt")
        run(state, 45)
        state.stop_activity()

        self.assertTrue(state.flaw_understood)
        self.assertIn("qi_meditation.leak", state.activity_effects)
        self.assertTrue(any("остаётся с тобой" in text
                            for _, text in state.personal_log))

    def test_stopping_early_avoids_the_price_of_finishing(self):
        """Знание приходит на середине, цена телом — только в конце."""
        early = practising("h1-early")
        run(early, 45)
        early.stop_activity()

        full = practising("h1-full")
        run(full, 200)

        self.assertTrue(early.flaw_understood)
        self.assertTrue(full.flaw_understood)
        self.assertGreater(early.body, full.body)
        self.assertEqual(0, early.build.insight)
        self.assertGreater(full.build.insight, 0)

    def test_the_phase_is_paid_once_in_a_life(self):
        state = practising("h1-once")
        run(state, 45)
        state.stop_activity()
        clear(state)
        self.assertTrue(state.start_activity("qi_meditation"))

        before = len(state.personal_log)
        run(state, 45)

        notes = [text for _, text in state.personal_log[before:]]
        self.assertFalse(any("утечка видна без слов" in row for row in notes))
        self.assertEqual({"qi_meditation.leak"}, state.activity_effects)

    def test_an_activity_without_a_plan_keeps_the_old_interruption(self):
        state = PrototypeState(seed="h1-old")
        clear(state)
        self.assertTrue(state.start_activity("forage_roadside"))
        run(state, 10)
        state.stop_activity()

        self.assertEqual(set(), state.activity_effects)
        self.assertGreater(state.activity_progress["forage_roadside"], 0)
        self.assertFalse(any("остаётся с тобой" in text
                             for _, text in state.personal_log))


class RoundTripTests(unittest.TestCase):
    def test_the_running_activity_survives_json(self):
        state = practising("h1-json")
        run(state, 30)

        payload = json.loads(json.dumps(state.snapshot(), ensure_ascii=False))
        restored = PrototypeState(seed="h1-json")
        clear(restored)
        self.assertTrue(restored.restore_activity_state(payload["activity"]))

        self.assertEqual(state.activity["id"], restored.activity["id"])
        self.assertAlmostEqual(state.activity["days_done"],
                               restored.activity["days_done"], places=6)

    def test_the_snapshot_carries_the_earned_phases(self):
        state = practising("h1-json-effects")
        run(state, 45)

        payload = json.loads(json.dumps(state.snapshot(), ensure_ascii=False))

        self.assertEqual(["qi_meditation.leak"], payload["activity_effects"])

    def test_an_idle_hero_saves_no_activity(self):
        state = PrototypeState(seed="h1-json-idle")
        clear(state)

        payload = state.snapshot()

        self.assertEqual({}, payload["activity"])
        self.assertFalse(state.restore_activity_state(payload["activity"]))
        self.assertIsNone(state.activity)

    def test_an_unknown_activity_restores_as_nothing(self):
        state = PrototypeState(seed="h1-json-unknown")
        clear(state)

        self.assertFalse(state.restore_activity_state({"id": "no_such_activity"}))
        self.assertIsNone(state.activity)


class HourTraceTests(unittest.TestCase):
    def test_the_trace_reaches_the_first_hook_of_the_path(self):
        trace = hour.run_trace()

        self.assertTrue(hour.hook_found(trace.state))
        self.assertTrue(trace.state.flaw_understood)
        self.assertIn("rumor_bell", trace.state.known_rumors)

    def test_the_same_seed_gives_the_same_trace(self):
        first = hour.run_trace()
        second = hour.run_trace()

        self.assertEqual([row["day"] for row in first.rows],
                         [row["day"] for row in second.rows])
        self.assertEqual([row["changes"] for row in first.rows],
                         [row["changes"] for row in second.rows])

    def test_trace_does_not_count_elapsed_days_as_a_reward(self):
        """SB1 честно оставляет найденный провал темпа для SB2–SB4."""
        trace = hour.run_trace()
        quiet = [row["title"] for row in trace.rows[1:]
                 if row["changes"] == "без изменений"]

        self.assertEqual(["Работа: чинить сети до уровня 1"], quiet)
        self.assertEqual(10, trace.rows[1]["elapsed"])

    def test_the_hero_stays_alive_and_fed_along_the_trace(self):
        trace = hour.run_trace()

        self.assertFalse(trace.state.expired)
        self.assertEqual("", trace.state.ending)
        self.assertGreater(trace.state.supplies, 0)

    def test_the_trace_hides_what_the_hero_has_not_found(self):
        trace = hour.run_trace()
        blob = json.dumps(trace.state.presentation(), ensure_ascii=False)

        for hidden in ("iron_grove", "spirit_spring", "hermit_court"):
            self.assertNotIn(hidden, blob)

    def test_the_trace_costs_a_small_part_of_the_life(self):
        """Час игры не должен съедать половину срока."""
        trace = hour.run_trace()

        self.assertLess(trace.state.day, 400)
        self.assertGreater(trace.state.remaining_days(), 1500)

    def test_the_reference_seed_is_a_curated_start(self):
        self.assertIn(hour.HOUR_SEED, CURATED_SEEDS)


if __name__ == "__main__":
    unittest.main()
