"""COMBAT-1: preparation choices around the shared automatic resolver."""

from __future__ import annotations

import json
import inspect
import unittest
from unittest.mock import patch

from core.mecultivate import combat
from core.mecultivate import combat_resolver
from core.mecultivate.definitions import combat_forms
from core.mecultivate import prototype_content as content
from core.mecultivate.cultivation import BuildRuntime
from core.mecultivate.prototype_state import PrototypeState


def begin_fight(state: PrototypeState) -> None:
    state.dismiss_notice()
    state.x, state.y = state.map_encounter_position
    state.set_paused(False)
    state.advance(1.0)
    assert state.resolve_encounter("fight")


def prepared_state(seed: str, vessel_id: str, technique_id: str) -> PrototypeState:
    flaw_id = "empty_qi_sea" if vessel_id == "bones" else "torn_meridians"
    state = PrototypeState(seed=seed)
    state.build = BuildRuntime(flaw_id=flaw_id)
    state.build.reveal_vessel(vessel_id)
    assert state.build.choose_vessel(vessel_id).ok
    assert state.build.learn_technique(technique_id).ok
    state.build.loop.stored = 40.0
    state.build.loop.scars = 1
    if vessel_id == "blood":
        state.build.loop.window_days = 5.0
    return state


class PreparationTests(unittest.TestCase):
    def test_fight_opens_preparation_and_holds_world(self):
        state = PrototypeState(seed="combat-prepare")
        state.destination = (.8, .2)
        state.moving = True
        begin_fight(state)

        self.assertEqual("prepare", state.combat_phase)
        self.assertTrue(state.blocked_by_event())
        self.assertEqual((.8, .2), state.destination)
        day = state.day
        state.advance(30)
        self.assertEqual(day, state.day)
        payload = state.presentation()["combat"]
        self.assertEqual(3, len(payload["preparation"]["stances"]))
        self.assertEqual(4, len(payload["preparation"]["objectives"]))

    def test_unavailable_technique_is_rejected_without_spending_resource(self):
        state = prepared_state("combat-no-resource", "dantian", "thread_of_qi")
        state.build.loop.stored = 5
        begin_fight(state)
        before = state.build.loop.stored

        self.assertFalse(state.start_combat("balanced", "defeat", ("thread_of_qi",)))
        self.assertEqual("prepare", state.combat_phase)
        self.assertEqual(before, state.build.loop.stored)
        row = state.presentation()["combat"]["preparation"]["techniques"][0]
        self.assertFalse(row["available"])
        self.assertIn("10", row["reason"])

    def test_unknown_stance_and_too_many_slots_are_refused(self):
        state = PrototypeState(seed="combat-invalid")
        begin_fight(state)
        self.assertFalse(state.start_combat("missing", "defeat", ()))
        self.assertFalse(state.start_combat("balanced", "defeat", ("a", "b", "c", "d", "e")))

    def test_card_separates_effect_breath_cost_condition_and_details(self):
        state = prepared_state("combat-card", "dantian", "thread_of_qi")
        begin_fight(state)
        preparation = state.presentation()["combat"]["preparation"]
        row = preparation["techniques"][0]

        self.assertEqual("Защита +12. Один раз за бой.", row["effect"])
        self.assertIn("4 дыхания", row["cost"])
        self.assertNotIn("4 Ци", row["cost"])
        self.assertTrue(row["condition"])
        self.assertEqual({"when", "hits", "counter", "availability"},
                         set(row["details"]))

    def test_preparation_shows_resources_entry_cost_and_public_enemy_preview(self):
        state = prepared_state("combat-preview", "dantian", "thread_of_qi")
        begin_fight(state)
        preparation = state.presentation()["combat"]["preparation"]

        self.assertEqual(["Тело в бою", "Припасы", "Ци"],
                         [row["name"] for row in preparation["resources"]])
        self.assertEqual(10, preparation["entryCost"]["amount"])
        self.assertEqual(content.BANDIT_NAME, preparation["enemy"]["name"])
        self.assertTrue(preparation["enemy"]["known"])
        self.assertTrue(preparation["enemy"]["unknown"])
        enemy_blob = json.dumps(preparation["enemy"], ensure_ascii=False)
        self.assertNotIn("crit_chance", enemy_blob)
        self.assertNotIn('"attack"', enemy_blob)

    def test_every_plan_explains_success_failure_and_retreat_before_confirmation(self):
        state = PrototypeState(seed="combat-consequences")
        begin_fight(state)
        preparation = state.presentation()["combat"]["preparation"]

        for objective in preparation["objectives"]:
            with self.subTest(objective=objective["id"]):
                self.assertTrue(objective["successLine"])
                self.assertTrue(objective["failureLine"])
        self.assertTrue(all(row["retreatLine"] for row in preparation["stances"]))
        self.assertTrue(preparation["orderRule"])
        self.assertEqual("iron_palm", preparation["fallback"]["id"])
        self.assertIn("ни один выбранный", preparation["fallback"]["rule"])

    def test_low_qi_preview_says_that_unenhanced_fight_remains_possible(self):
        state = prepared_state("combat-low-qi", "dantian", "thread_of_qi")
        state.build.loop.stored = 5
        begin_fight(state)
        preparation = state.presentation()["combat"]["preparation"]

        self.assertFalse(preparation["entryCost"]["available"])
        self.assertIn("Бой возможен без усиления", preparation["entryCost"]["line"])
        self.assertFalse(preparation["techniques"][0]["available"])


class ResolutionTests(unittest.TestCase):
    def resolve(self, seed: str, stance: str, objective: str) -> PrototypeState:
        state = PrototypeState(seed=seed)
        begin_fight(state)
        self.assertTrue(state.start_combat(stance, objective, ()))
        return state

    def test_same_seed_and_preparation_make_identical_record(self):
        first = self.resolve("combat-repeat", "aggressive", "break_through")
        second = self.resolve("combat-repeat", "aggressive", "break_through")
        self.assertEqual(first.combat_record, second.combat_record)
        self.assertEqual(first.snapshot()["combat"], second.snapshot()["combat"])

    def test_victory_defeat_and_retreat_are_all_real_outcomes(self):
        victory = self.resolve("scan-aggressive-1", "aggressive", "defeat")
        defeat = self.resolve("scan-aggressive-0", "aggressive", "defeat")
        retreat = self.resolve("matrix-withdraw-balanced", "balanced", "withdraw")
        self.assertEqual("победа", victory.combat_result)
        self.assertEqual("поражение", defeat.combat_result)
        self.assertEqual("отступление", retreat.combat_result)

    def test_hold_ground_never_uses_retreat_threshold(self):
        state = self.resolve("combat-hold", "cautious", "hold_ground")
        self.assertNotEqual("retreat", state.combat_record["result"])

    def test_aftermath_is_applied_once_and_replay_is_presentation_only(self):
        state = self.resolve("combat-aftermath", "aggressive", "break_through")
        after_resolution = (state.supplies, state.body, state.injury_days, state.build.insight)
        self.assertTrue(state.complete_combat_replay())
        self.assertTrue(state.close_combat())
        self.assertEqual(after_resolution,
                         (state.supplies, state.body, state.injury_days, state.build.insight))
        self.assertFalse(state.complete_combat_replay())

    def test_record_is_finite_semantic_and_serializable(self):
        state = self.resolve("combat-record", "balanced", "defeat")
        events = state.combat_record["events"]
        self.assertGreater(len(events), 3)
        self.assertLess(len(events), 400)
        self.assertEqual(list(range(len(events))), [row["sequence"] for row in events])
        self.assertTrue({"move_start", "hit", "finish"}.issubset(
            {row["type"] for row in events}))
        self.assertEqual((), combat_resolver.validate_record(state.combat_record))
        json.dumps(state.presentation(), ensure_ascii=False)

    def test_no_unknown_place_or_actor_truth_leaks_through_combat(self):
        state = self.resolve("combat-knowledge", "balanced", "defeat")
        blob = json.dumps(state.presentation()["combat"], ensure_ascii=False)
        self.assertNotIn("spirit_spring", blob)
        self.assertNotIn("pressure_", blob)
        self.assertNotIn("private", blob.lower())


class VesselTechniqueTests(unittest.TestCase):
    def test_each_vertical_slice_vessel_changes_the_fight_through_its_technique(self):
        cases = (
            ("dantian", "thread_of_qi", "qi_thread"),
            ("bones", "iron_stance", "iron_guard"),
            ("blood", "red_rush", "red_rush"),
        )
        for vessel_id, technique_id, cue in cases:
            with self.subTest(vessel=vessel_id):
                state = prepared_state("combat-" + vessel_id, vessel_id, technique_id)
                begin_fight(state)
                self.assertTrue(state.start_combat("balanced", "defeat", (technique_id,)))
                technique_events = [row for row in state.combat_record["events"]
                                    if row["techniqueId"] == technique_id]
                self.assertTrue(technique_events)
                self.assertIn("move_start", {row["type"] for row in technique_events})
                self.assertIn(cue, {row["animationCue"] for row in technique_events})
                releases = [row for row in technique_events if row["type"] == "move_start"]
                definition = combat.techniques.combat_technique(technique_id)
                self.assertLessEqual(len(releases), definition.uses)

    def test_technique_contracts_have_animation_and_cost_data(self):
        for definition in combat.techniques.COMBAT_TECHNIQUES:
            self.assertTrue(definition.technique_id)
            self.assertTrue(definition.role)
            self.assertTrue(definition.condition)
            self.assertGreater(definition.priority, 0)
            self.assertGreater(definition.uses, 0)
            self.assertTrue(definition.animation_cue)
            self.assertTrue(definition.vfx_cue)
            self.assertTrue(definition.sfx_cue)

    def test_thread_of_qi_spends_the_existing_vessel_resource(self):
        state = prepared_state("combat-resource", "dantian", "thread_of_qi")
        before = state.build.loop.stored
        begin_fight(state)
        self.assertTrue(state.start_combat("balanced", "defeat", ("thread_of_qi",)))
        self.assertEqual(before - 10, state.build.loop.stored)
        self.assertEqual(10, state.combat_record["spentResource"])
        self.assertIn("10", state.combat_record["spendNote"])


class ProductionResolverTests(unittest.TestCase):
    def test_main_facade_calls_the_same_resolver_as_combat_lab(self):
        state = PrototypeState(seed="combat-production-resolver")
        begin_fight(state)
        with patch.object(combat_resolver, "duel", wraps=combat_resolver.duel) as resolver:
            self.assertTrue(state.start_combat("balanced", "defeat", ()))
        resolver.assert_called_once()
        self.assertEqual(2, state.combat_record["schemaVersion"])
        self.assertEqual((), combat_resolver.validate_record(state.combat_record))

    def test_main_facade_no_longer_imports_the_shared_legacy_combat(self):
        source = inspect.getsource(combat)
        self.assertNotIn("systems.combat", source)
        self.assertNotIn("CombatSystem", source)

    def test_existing_world_forms_keep_ids_costs_and_use_limits(self):
        expected = {
            "thread_of_qi": (combat_forms.QI, 4, 99, 1),
            "iron_stance": (combat_forms.BODY, 0, 4, 3),
            "red_rush": (combat_forms.BLOOD, 0, 99, 1),
        }
        self.assertEqual(15, len(combat_forms.MOVES))
        for definition_id, contract in expected.items():
            with self.subTest(form=definition_id):
                form = combat_forms.move(definition_id)
                self.assertIsNotNone(form)
                self.assertEqual(contract, (form.school_id, form.breath,
                                            form.cooldown, form.max_uses))
                self.assertNotIn(form, combat_forms.MOVES)


class CombatCheckpointTests(unittest.TestCase):
    def test_prepare_checkpoint_replays_the_reserved_seed_exactly(self):
        first = prepared_state("combat-checkpoint-prepare", "dantian", "thread_of_qi")
        begin_fight(first)
        checkpoint = first.combat_checkpoint()
        self.assertEqual(2, checkpoint["schemaVersion"])
        self.assertEqual("prepare", checkpoint["phase"])
        self.assertTrue(checkpoint["seed"])
        self.assertFalse(checkpoint["aftermathApplied"])

        second = prepared_state("combat-checkpoint-prepare", "dantian", "thread_of_qi")
        self.assertTrue(second.restore_combat_checkpoint(checkpoint))
        self.assertTrue(first.start_combat("balanced", "defeat", ("thread_of_qi",)))
        self.assertTrue(second.start_combat("balanced", "defeat", ("thread_of_qi",)))
        self.assertEqual(first.combat_record, second.combat_record)

    def test_replay_and_result_restore_never_apply_aftermath_twice(self):
        state = PrototypeState(seed="combat-checkpoint-replay")
        begin_fight(state)
        self.assertTrue(state.start_combat("aggressive", "break_through", ()))
        after_resolution = (state.supplies, state.body, state.injury_days,
                            state.build.insight, len(state.personal_log))
        replay_checkpoint = state.combat_checkpoint()
        self.assertTrue(replay_checkpoint["aftermathApplied"])
        self.assertTrue(state.restore_combat_checkpoint(replay_checkpoint))
        duplicate = combat.FightResolution(
            result_id=state.combat_record["result"],
            turns=state.combat_record["turns"],
            hero_hp=state.combat_record["heroHp"],
            hero_max_hp=state.combat_record["heroMaxHp"],
            hero_escaped=state.combat_record["result"] == "retreat",
            success=state.combat_record["result"] == "victory",
        )
        self.assertFalse(state._apply_combat_aftermath(
            duplicate, state.combat_record["objectiveId"]))
        self.assertTrue(state.complete_combat_replay())
        result_checkpoint = state.combat_checkpoint()
        self.assertTrue(state.restore_combat_checkpoint(result_checkpoint))
        self.assertTrue(state.close_combat())
        self.assertEqual(after_resolution,
                         (state.supplies, state.body, state.injury_days,
                          state.build.insight, len(state.personal_log)))

    def test_schema_one_unfinished_replay_is_kept_displayable_and_safe(self):
        state = PrototypeState(seed="combat-checkpoint-legacy")
        legacy = {
            "phase": "replay",
            "record": {
                "schemaVersion": 1,
                "events": [{"sequence": 0, "type": "finish", "text": "Бой завершён."}],
                "resultTitle": "Старый бой",
                "aftermath": "Исход уже применён.",
            },
            "combat_result": "победа",
        }
        self.assertTrue(state.restore_combat_checkpoint(legacy))
        self.assertTrue(state.combat_record["legacyReplay"])
        self.assertTrue(state.combat_aftermath_applied)
        self.assertEqual("победа", state.combat_result)
        self.assertTrue(state.complete_combat_replay())

    def test_invalid_checkpoint_does_not_replace_current_phase(self):
        state = PrototypeState(seed="combat-checkpoint-invalid")
        begin_fight(state)
        self.assertFalse(state.restore_combat_checkpoint({"schemaVersion": 99}))
        self.assertEqual("prepare", state.combat_phase)


if __name__ == "__main__":
    unittest.main()
