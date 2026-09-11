"""Partial IR3 acceptance and persistence through real public commands."""
import copy
import unittest

from core.mecultivate.savegame import decode_state, encode_state
from tools import mecultivate_ir3_report as ir3


def clone(state):
    return decode_state(copy.deepcopy(encode_state(state)))


class IR3LoopTests(unittest.TestCase):
    def test_real_start_to_spent_reward_for_each_flaw(self):
        for flaw in ("empty_qi_sea", "torn_meridians", "devouring_blood"):
            with self.subTest(flaw=flaw):
                state, report = ir3.trace(flaw)
                self.assertEqual((20, 21, 29),
                                 (report["trainingDay"], report["fightDay"], report["blockDay"]))
                self.assertEqual(0, state.hungry_days_total)
                self.assertEqual(29, state.supplies)
                self.assertEqual({"body_conditioning"}, set(state.activity_completion_counts))
                self.assertEqual(0, state.breakthrough.stage_index)
                self.assertEqual("", state.build.vessel_id)

    def test_one_circle_opens_unarmed_fight_and_can_be_interrupted(self):
        state = ir3.start()
        self.assertFalse(state.begin_encounter("training_duel").ok)
        before = state.hero_stats()
        self.assertTrue(state.start_activity("body_conditioning"))
        ir3.advance_until(state, lambda: state.conditioning_level == 1)
        self.assertEqual(4, state.day)
        self.assertEqual(before["attack"] + 1, state.hero_stats()["attack"])
        self.assertFalse(state.begin_encounter("training_duel").ok)
        state.stop_activity()
        self.assertTrue(state.first_fight_view()["nextAvailable"])
        ir3.fight(state)
        self.assertEqual([], state.combat_record["preparedTechniqueIds"])
        self.assertEqual("победа", state.combat_result)

    def test_capped_restart_cannot_spend_or_reward(self):
        state = ir3.start()
        ir3.train(state)
        before = (state.day, state.body, state.supplies, set(state.activity_receipts))
        for _ in range(2):
            self.assertFalse(state.start_activity("body_conditioning"))
        self.assertEqual(before, (state.day, state.body, state.supplies, state.activity_receipts))
        card = next(r for r in state.presentation()["pathActivities"] if r["id"] == "body_conditioning")
        self.assertFalse(card["available"])
        self.assertEqual("conditioning_capped", card["reasonCode"])

    def test_mid_circle_and_reward_boundary_restore_continue_identically(self):
        first = ir3.start()
        self.assertTrue(first.start_activity("body_conditioning"))
        first.advance(3.75)
        second = clone(first)
        for state in (first, second):
            ir3.advance_until(state, lambda: state.conditioning_level == 1)
        self.assertEqual(encode_state(first), encode_state(second))
        second = clone(second)
        for state in (first, second):
            ir3.advance_until(state, lambda: state.activity is None)
        self.assertEqual(encode_state(first), encode_state(second))
        self.assertEqual(5, len(first.activity_receipts))

    def test_prepare_replay_result_and_learned_reward_restore_without_duplicate(self):
        first = ir3.start()
        ir3.train(first)
        self.assertTrue(first.begin_encounter("training_duel").ok)
        objective = first.combat_view()["preparation"]["objectives"][0]
        self.assertIn("Припасов за него не дают", objective["description"])
        second = clone(first)
        for state in (first, second):
            self.assertTrue(state.start_combat("balanced", "defeat", ()))
            self.assertFalse(state.start_combat("balanced", "defeat", ()))
        self.assertEqual(encode_state(first), encode_state(second))
        second = clone(second)
        self.assertEqual(1, second.build.insight)
        self.assertTrue(second.complete_combat_replay())
        second = clone(second)
        self.assertFalse(second.complete_combat_replay())
        self.assertTrue(second.close_combat())
        self.assertFalse(second.close_combat())
        self.assertTrue(second.study_technique_source("source_block").ok)
        second = clone(second)
        before = second.day
        self.assertFalse(second.study_technique_source("source_block").ok)
        self.assertEqual(before, second.day)
        self.assertEqual(0, second.build.insight)
        ir3.fight(second, ("block",))
        self.assertEqual("победа", second.combat_result)
        self.assertEqual(20, second.build.technique_progress.view("block")["experience"])
        self.assertEqual(0, second.build.insight)
        self.assertEqual(1, sum(row.reward_claimed for row in second.encounters.instances.values()))
        self.assertFalse(second.begin_encounter("training_duel").ok)
        self.assertEqual(2, len(second.encounters.outcome_receipts))

    def test_conditioning_changes_actual_resolver_outcomes_on_same_seeds(self):
        before, after = ir3.comparison()
        self.assertEqual(30, after["wins"])
        self.assertLess(after["turns"], before["turns"])
        self.assertGreater(after["remainingHp"], before["remainingHp"])

    def test_projection_is_read_only_and_shows_cost_limit_and_actual_stats(self):
        state = ir3.start()
        before = encode_state(state)
        for _ in range(3):
            view = state.presentation()
        self.assertEqual(before, encode_state(state))
        card = next(r for r in view["pathActivities"] if r["id"] == "body_conditioning")
        self.assertIn("3.2", card["costLine"])
        self.assertIn("0/5", card["repeatNote"])
        self.assertIn("удар 14", card["currentResult"])
        self.assertIn("Блока", view["encounters"][0]["reward"])
        self.assertIn("один раз", view["encounters"][0]["repeatNote"])
