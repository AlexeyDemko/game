"""SB2: a real stage is a saved, bounded and visible increase in power."""

from __future__ import annotations

import copy
import unittest

from core.mecultivate import breakthroughs, combat, prototype_content as content
from core.mecultivate.definitions import FLAWS, PRINCIPLES, stages
from core.mecultivate.prototype_state import PrototypeState
from core.mecultivate.savegame import (
    CONTENT_VERSION, LEGACY_CONTENT_VERSION, decode_state, encode_state,
)
from core.mecultivate.vessel_loops import LoopContext, preparation_limit


def clear(state: PrototypeState) -> None:
    state.dismiss_notice()
    state.set_paused(False)


def prepared(seed: str, flaw_id: str = "empty_qi_sea",
             vessel_id: str = "bones") -> PrototypeState:
    state = PrototypeState(seed=seed, upkeep_per_day=0)
    clear(state)
    assert state.choose_flaw(flaw_id).ok
    state.reveal_vessel(vessel_id)
    assert state.choose_vessel(vessel_id).ok
    state.supplies = 100
    return state


def finish_attempt(state: PrototypeState) -> None:
    guard = 0
    while state.breakthrough.attempt is not None and guard < 500:
        if state.blocked_by_event():
            assert state.resolve_decision(breakthroughs.PHASE_CONTINUE)
        state.set_paused(False)
        state.advance(1.0)
        guard += 1
    assert guard < 500


def passed_stage() -> PrototypeState:
    for index in range(40):
        state = prepared(f"sb2-pass-{index}")
        before = state.hero_stats()
        assert state.begin_breakthrough().ok
        finish_attempt(state)
        if state.breakthrough.stage_index == 1:
            assert state.breakthrough.history[-1]["benefit"]["statsBefore"] == before
            return state
    raise AssertionError("no deterministic SB2 seed passed Tempering")


class StageBenefitTests(unittest.TestCase):
    def test_tempering_has_explicit_benefits_and_later_stages_are_not_invented(self):
        tempering = stages.stage("tempering")
        self.assertEqual(20, tempering.benefits.lifespan_years)
        self.assertGreater(tempering.benefits.stat_bonus()["attack"], 0)
        self.assertLess(tempering.benefits.practice_time_factor, 1.0)
        self.assertEqual(0, stages.stage("foundation").benefits.lifespan_years)

    def test_success_changes_lifespan_and_the_canonical_combat_snapshot_once(self):
        state = passed_stage()
        benefit = state.breakthrough.history[-1]["benefit"]

        self.assertEqual(20 * content.DAYS_PER_YEAR, benefit["lifespanDays"])
        self.assertEqual(44 * content.DAYS_PER_YEAR,
                         state.lifespan_expectation_days)
        self.assertGreater(state.hero_stats()["attack"],
                           benefit["statsBefore"]["attack"])
        self.assertGreater(state.hero_stats()["hp"], benefit["statsBefore"]["hp"])
        self.assertEqual(1, len([row for row in state.breakthrough.benefit_receipts
                                if row.startswith("stage:tempering:")]))

        limit = state.lifespan_expectation_days
        duplicate = breakthroughs.apply_stage_benefits(
            state, stages.stage("tempering"))
        self.assertFalse(duplicate["applied"])
        self.assertEqual(limit, state.lifespan_expectation_days)

    def test_old_body_trial_is_evidence_not_the_stage_reward(self):
        state = PrototypeState(seed="sb2-old-trial", upkeep_per_day=0)
        before_limit = state.lifespan_expectation_days
        before_stats = state.hero_stats()
        state.body_tempering = 1
        state.body_answer_found = True

        self.assertEqual(0, state.breakthrough.stage_index)
        self.assertEqual(before_limit, state.lifespan_expectation_days)
        self.assertEqual(before_stats, state.hero_stats())

    def test_loaded_success_and_retry_do_not_duplicate_the_reward(self):
        state = passed_stage()
        expected_limit = state.lifespan_expectation_days
        first = decode_state(copy.deepcopy(encode_state(state)))
        second = decode_state(copy.deepcopy(encode_state(first)))

        self.assertEqual(expected_limit, first.lifespan_expectation_days)
        self.assertEqual(expected_limit, second.lifespan_expectation_days)
        self.assertFalse(breakthroughs.apply_stage_benefits(
            second, stages.stage("tempering"))["applied"])

    def test_hero_lives_beyond_the_old_thirty_four_year_ceiling(self):
        state = passed_stage()
        state.age_days = 34 * content.DAYS_PER_YEAR + 1
        state.set_paused(False)
        state.advance(1.0)
        self.assertFalse(state.expired)
        self.assertGreater(state.remaining_days(), 0)


class CanonicalStatsAndLimitsTests(unittest.TestCase):
    def test_preparation_preview_and_resolver_receive_the_same_stats(self):
        state = prepared("sb2-one-stats")
        expected = state.hero_stats()
        state.combat_phase = "prepare"
        state.combat_seed = "sb2-fixed-combat"
        preparation = state.combat_view()["preparation"]
        shown_hp = next(row["value"] for row in preparation["resources"]
                        if row["name"] == "Тело в бою")
        self.assertEqual(int(expected["hp"]), shown_hp)

        self.assertTrue(state.start_combat("balanced", "defeat", ()))
        self.assertEqual(combat.HERO_ID, state.combat_record["left"]["id"])
        self.assertEqual(int(expected["hp"]),
                         int(state.combat_record["left"]["maxHp"]))

    def test_bones_saturate_after_long_roads_and_repeated_healing(self):
        state = prepared("sb2-bones-cap")
        loop = state.build.loop
        context = LoopContext(moving=True, terrain="hills", stage_index=0)
        loop.advance(context, 5000)
        at_cap = loop.combat_bonus(0)
        for _ in range(100):
            loop.on_wound_healed(0)
        after_scars = loop.combat_bonus(0)

        self.assertEqual(preparation_limit("bones", 0), loop.stored)
        self.assertGreaterEqual(after_scars["hp"], at_cap["hp"])
        for _ in range(100):
            loop.on_wound_healed(0)
        self.assertEqual(after_scars, loop.combat_bonus(0))

    def test_three_vessels_expose_stage_bounded_preparation_budgets(self):
        limits = {vessel: preparation_limit(vessel, 0)
                  for vessel in ("dantian", "bones", "blood")}
        self.assertEqual({"dantian": 60.0, "bones": 40.0, "blood": 30.0}, limits)
        for vessel in limits:
            self.assertGreater(preparation_limit(vessel, 1), limits[vessel])

    def test_same_old_enemy_is_more_reliably_beaten_after_tempering(self):
        before = prepared("sb2-matrix-before")
        after = prepared("sb2-matrix-after")
        before.build.loop.stored = preparation_limit("bones", 0)
        after.build.loop.stored = preparation_limit("bones", 0)
        after.breakthrough.stage_index = 1
        wins = {"before": 0, "after": 0}
        for index in range(30):
            for name, state in (("before", before), ("after", after)):
                _record, result, _spent, _note = combat.resolve_bandit_fight(
                    seed=f"sb2-matrix-{index}", build=state.build,
                    hero_stats=state.hero_stats(), enemy_name=content.BANDIT_NAME,
                    enemy_stage=content.BANDIT_STAGE, enemy_path=content.BANDIT_PATH,
                    enemy_stats=dict(content.BANDIT_STATS), stance_id="balanced",
                    objective_id="defeat", prepared_ids=())
                wins[name] += int(result.success)
        self.assertGreater(wins["after"], wins["before"])
        self.assertGreaterEqual(wins["after"], 20)


class CompatibilityAndFlawTests(unittest.TestCase):
    @staticmethod
    def legacy_payload(*, stage_index: int, body_tempering: int,
                       lifespan_years: int) -> dict:
        payload = encode_state(PrototypeState(seed="sb2-migration", upkeep_per_day=0))
        payload["schemaVersion"] = 1
        payload["contentVersion"] = LEGACY_CONTENT_VERSION
        fields = payload["runtime"]["breakthrough"]["fields"]
        fields.pop("benefit_receipts")
        # Схема 1 не знала ни квитанций ступени, ни квитанций круга занятия.
        payload["runtime"].pop("activity_runs_started")
        payload["runtime"].pop("activity_receipts")
        fields["stage_index"] = stage_index
        payload["runtime"]["body_tempering"] = body_tempering
        payload["runtime"]["lifespan_expectation_days"] = (
            lifespan_years * content.DAYS_PER_YEAR)
        return payload

    def test_v1_trial_keeps_its_ten_years_and_combat_bonus_without_becoming_stage(self):
        state = decode_state(self.legacy_payload(
            stage_index=0, body_tempering=1, lifespan_years=34))
        plain = PrototypeState(seed="sb2-plain", upkeep_per_day=0)

        self.assertEqual(0, state.breakthrough.stage_index)
        self.assertEqual(34 * content.DAYS_PER_YEAR,
                         state.lifespan_expectation_days)
        self.assertGreater(state.hero_stats()["attack"], plain.hero_stats()["attack"])
        self.assertIn(breakthroughs.LEGACY_BODY_TEMPERING_RECEIPT,
                      state.breakthrough.benefit_receipts)

    def test_v1_completed_stage_is_topped_up_to_new_reward_once(self):
        state = decode_state(self.legacy_payload(
            stage_index=1, body_tempering=1, lifespan_years=34))
        self.assertEqual(44 * content.DAYS_PER_YEAR,
                         state.lifespan_expectation_days)
        self.assertIn(breakthroughs.stage_benefit_receipt("tempering"),
                      state.breakthrough.benefit_receipts)
        self.assertEqual(CONTENT_VERSION, encode_state(state)["contentVersion"])
        again = decode_state(encode_state(state))
        self.assertEqual(state.lifespan_expectation_days,
                         again.lifespan_expectation_days)

    def test_each_flaw_keeps_two_independent_reachable_answer_kinds(self):
        principles = {row.definition_id: row for row in PRINCIPLES}
        for flaw in FLAWS:
            reachable = []
            for answer in flaw.answers:
                if answer.kind == "vessel":
                    reachable.append(answer.ref_id not in flaw.blocked_vessels)
                elif answer.kind == "principle":
                    principle = principles[answer.ref_id]
                    reachable.append(any(vessel not in flaw.blocked_vessels
                                         for vessel in principle.eligible_vessels))
                else:
                    reachable.append(bool(answer.summary))
            self.assertGreaterEqual(sum(reachable), 2, flaw.definition_id)

    def test_incompatible_vessel_is_rejected_with_a_stable_reason(self):
        state = PrototypeState(seed="sb2-incompatible")
        state.reveal_vessel("dantian")
        result = state.choose_vessel("dantian")
        self.assertFalse(result.ok)
        self.assertEqual("vessel_blocked_by_flaw", result.reason_code)
        self.assertTrue(result.text)


if __name__ == "__main__":
    unittest.main()
