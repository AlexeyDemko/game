"""SB4: persistent encounter instances and a repeatable production fight loop."""

from __future__ import annotations

import copy
import unittest

from core.mecultivate import encounters
from core.mecultivate.prototype_state import PrototypeState
from core.mecultivate.savegame import CONTENT_VERSION_V3, decode_state, encode_state


def real_start(seed: str = "sb4-real") -> PrototypeState:
    state = PrototypeState(seed=seed, province_mode=True)
    state.dismiss_notice()
    state.set_paused(False)
    return state


def trained_start(seed: str = "sb4-trained") -> PrototypeState:
    state = real_start(seed)
    assert state.start_activity("road_training")
    state.advance(42.0)
    if state.activity is not None:
        state.stop_activity()
    assert "source_road_dodge" in state.build.technique_progress.observed_sources
    assert state.study_technique_source("source_road_dodge").ok
    assert state.practice_technique("dodge").ok
    return state


def finish_fight(state: PrototypeState) -> None:
    assert state.complete_combat_replay()
    assert state.close_combat()


class EncounterDataTests(unittest.TestCase):
    def test_three_profiles_are_valid_and_two_contexts_are_wired(self):
        self.assertEqual((), encounters.validate())
        self.assertEqual({"defender", "fast_rival", "spirit_beast"},
                         {row.definition_id for row in encounters.PROFILES})
        contexts = {row.location_kind for row in encounters.ENCOUNTERS
                    if row.definition_id in {"road_bandits", "training_duel"}}
        self.assertEqual({"map", "settlement"}, contexts)

    def test_training_is_refused_before_a_combat_technique_is_learned(self):
        state = real_start("sb4-refusal")
        row = state.presentation()["encounters"][0]
        self.assertFalse(row["available"])
        self.assertIn("боевой приём", row["reason"])
        self.assertFalse(state.begin_encounter("training_duel").ok)


class RealStartLoopTests(unittest.TestCase):
    def test_learn_fight_change_loadout_and_fight_again(self):
        state = trained_start()
        self.assertEqual(1, state.build.technique_progress.view("dodge")["level"])
        self.assertTrue(state.begin_encounter("training_duel").ok)
        first_seed = state.encounters.active().seed
        preparation = state.combat_view()["preparation"]
        self.assertTrue(all("не меняются" in row["successLine"]
                            for row in preparation["objectives"]))
        supplies_row = next(row for row in preparation["resources"]
                            if row["name"] == "Припасы")
        self.assertIn("не теряются", supplies_row["detail"])
        body, supplies = state.body, state.supplies
        self.assertTrue(state.start_combat("balanced", "defeat", ("dodge",)))
        self.assertEqual("победа", state.combat_result)
        self.assertEqual((body, supplies), (state.body, state.supplies))
        self.assertIn("source_block", state.build.technique_progress.observed_sources)
        self.assertLessEqual(len(state.combat_record["resultReasons"]), 3)
        finish_fight(state)

        self.assertTrue(state.study_technique_source("source_block").ok)
        insight_after_reward = state.build.insight
        self.assertTrue(state.begin_encounter("training_duel").ok)
        second_seed = state.encounters.active().seed
        self.assertNotEqual(first_seed, second_seed)
        self.assertTrue(state.start_combat(
            "balanced", "defeat", ("block", "dodge")))
        self.assertGreater(state.build.technique_progress.view("block")["experience"], 0)
        self.assertLessEqual(state.build.technique_progress.view("block")["experience"], 20)
        self.assertEqual(insight_after_reward, state.build.insight)
        self.assertEqual(2, state.encounters.combat_count)

    def test_two_preparations_are_viable_against_the_training_profile(self):
        source = trained_start("sb4-two-builds")
        cautious = decode_state(copy.deepcopy(encode_state(source)))
        pressure = decode_state(copy.deepcopy(encode_state(source)))
        self.assertTrue(cautious.begin_encounter("training_duel").ok)
        self.assertTrue(cautious.start_combat(
            "cautious", "hold_ground", ("dodge",)))
        self.assertTrue(pressure.begin_encounter("training_duel").ok)
        self.assertTrue(pressure.start_combat(
            "aggressive", "defeat", ("dodge",)))
        self.assertEqual("победа", cautious.combat_result)
        self.assertEqual("победа", pressure.combat_result)

    def test_road_defeat_is_still_a_real_costed_outcome(self):
        state = PrototypeState(seed="scan-aggressive-0")
        state.dismiss_notice()
        state.x, state.y = state.map_encounter_position
        state.set_paused(False)
        state.advance(1.0)
        self.assertTrue(state.resolve_encounter("fight"))
        before = state.supplies
        self.assertTrue(state.start_combat("aggressive", "defeat", ()))
        self.assertEqual("поражение", state.combat_result)
        self.assertEqual(before - 25, state.supplies)
        self.assertEqual(1, state.encounters.combat_count)


class EncounterRestoreTests(unittest.TestCase):
    def clone(self, state: PrototypeState) -> PrototypeState:
        return decode_state(copy.deepcopy(encode_state(state)))

    def test_prepare_restore_keeps_instance_seed_and_outcome(self):
        first = trained_start("sb4-save-prepare")
        self.assertTrue(first.begin_encounter("training_duel").ok)
        second = self.clone(first)
        self.assertEqual(first.encounters.active().seed,
                         second.encounters.active().seed)
        self.assertTrue(first.start_combat("balanced", "defeat", ("dodge",)))
        self.assertTrue(second.start_combat("balanced", "defeat", ("dodge",)))
        self.assertEqual(first.combat_record, second.combat_record)
        self.assertEqual(first.encounters.combat_count, second.encounters.combat_count)

    def test_schema_three_first_fight_migrates_to_one_instance(self):
        state = PrototypeState(seed="sb4-v3-migration")
        state.dismiss_notice()
        state.x, state.y = state.map_encounter_position
        state.set_paused(False)
        state.advance(1.0)
        self.assertTrue(state.resolve_encounter("fight"))
        payload = encode_state(state)
        payload["schemaVersion"] = 3
        payload["contentVersion"] = CONTENT_VERSION_V3
        payload["runtime"].pop("encounters")

        restored = decode_state(payload)

        self.assertEqual("prepare", restored.combat_phase)
        self.assertEqual("road_bandits", restored.encounters.active().definition_id)
        self.assertEqual(restored.combat_seed, restored.encounters.active().seed)
        self.assertEqual(0, restored.encounters.combat_count)
        self.assertTrue(restored.start_combat("balanced", "defeat", ()))
        self.assertEqual(1, restored.encounters.combat_count)

    def test_replay_and_result_restore_do_not_duplicate_receipts(self):
        state = trained_start("sb4-save-replay")
        self.assertTrue(state.begin_encounter("training_duel").ok)
        self.assertTrue(state.start_combat("balanced", "defeat", ("dodge",)))
        replay = self.clone(state)
        before = (replay.body, replay.supplies, replay.build.insight,
                  replay.encounters.combat_count,
                  set(replay.encounters.outcome_receipts))
        self.assertTrue(replay.complete_combat_replay())
        result = self.clone(replay)
        self.assertTrue(result.close_combat())
        after = (result.body, result.supplies, result.build.insight,
                 result.encounters.combat_count,
                 set(result.encounters.outcome_receipts))
        self.assertEqual(before, after)

    def test_animation_replay_controls_never_increment_world_battles(self):
        state = trained_start("sb4-replay-count")
        state.begin_encounter("training_duel")
        state.start_combat("balanced", "defeat", ("dodge",))
        count = state.encounters.combat_count
        self.assertTrue(state.complete_combat_replay())  # same as Skip
        self.assertEqual(count, state.encounters.combat_count)
        self.assertFalse(state.complete_combat_replay())
        self.assertEqual(count, state.encounters.combat_count)


if __name__ == "__main__":
    unittest.main()
