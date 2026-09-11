"""COMBAT-I5: found techniques, practice and discrete upgrades."""

from __future__ import annotations

import unittest

from core.mecultivate import combat_resolver, prototype_content, technique_progress
from core.mecultivate.cultivation import BuildRuntime
from core.mecultivate.definitions import combat_forms
from core.mecultivate.prototype_state import PrototypeState


def practice_record(seed: str, technique_id: str, uses: int,
                    *, actor_id: str = "hero") -> dict:
    return {
        "seed": seed,
        "events": [
            {"type": "move_start", "actorId": actor_id, "moveId": technique_id}
            for _ in range(uses)
        ],
    }


def begin_fight(state: PrototypeState) -> None:
    state.dismiss_notice()
    state.x, state.y = state.map_encounter_position
    state.set_paused(False)
    state.advance(1.0)
    assert state.resolve_encounter("fight")


class TechniqueSourceTests(unittest.TestCase):
    def test_source_is_hidden_until_its_world_trigger(self):
        state = PrototypeState(seed="i5-hidden-source")
        self.assertEqual([], state.technique_source_views())

        found = state._observe_technique_sources(
            "activity", "quarry_resonance_drill")

        self.assertEqual(("source_stone_root",), found)
        row = state.technique_source_views()[0]
        self.assertEqual("stone_root", row["techniqueId"])
        self.assertFalse(row["available"])
        self.assertEqual("technique_vessel_mismatch", row["reasonCode"])

    def test_observed_source_costs_days_and_insight_then_disappears(self):
        state = PrototypeState(seed="i5-study-source")
        state.build.reveal_vessel("bones")
        self.assertTrue(state.build.choose_vessel("bones").ok)
        state.build.insight = 3
        state._observe_technique_sources("activity", "quarry_resonance_drill")
        day = state.day

        result = state.study_technique_source("source_stone_root")

        self.assertTrue(result.ok)
        self.assertEqual(day + 16, state.day)
        self.assertEqual(2, state.build.insight)
        self.assertIn("stone_root", state.build.technique_ids)
        self.assertEqual("source_stone_root",
                         state.build.technique_progress.records["stone_root"].source_id)
        self.assertEqual([], state.technique_source_views())

    def test_catalogue_has_two_core_sources_per_path_plus_common_and_rare(self):
        by_path = {"body": set(), "qi": set(), "blood": set(), "": set()}
        for source in technique_progress.SOURCES:
            form = combat_forms.move(source.technique_id)
            self.assertIsNotNone(form)
            by_path[form.school_id].add(source.technique_id)

        self.assertTrue({"stone_root", "bone_lock"}.issubset(by_path["body"]))
        self.assertEqual({"still_barrier", "five_step_wind"}, by_path["qi"])
        self.assertEqual({"boiling_step", "blood_lash"}, by_path["blood"])
        self.assertEqual({"block", "dodge"}, by_path[""])
        rare = [row for row in technique_progress.SOURCES if row.rare]
        self.assertEqual(["spirit_bell"], [row.technique_id for row in rare])

    def test_first_victory_and_bell_trial_have_distinct_sources(self):
        ledger = technique_progress.TechniqueLedger()
        self.assertEqual(("source_block",),
                         ledger.observe_trigger("combat", "first_victory"))
        self.assertEqual(("source_spirit_bell",),
                         ledger.observe_trigger("activity", "bell_trial"))

    def test_finishing_the_authored_activity_reveals_its_source(self):
        state = PrototypeState(seed="i5-activity-hook")
        activity = next(row for row in prototype_content.ACTIVITIES
                        if row.definition_id == "quarry_resonance_drill")

        state._apply_activity_result(activity)

        self.assertIn("source_stone_root",
                      state.build.technique_progress.observed_sources)


class TechniquePracticeTests(unittest.TestCase):
    def test_only_actual_hero_uses_gain_experience_and_record_is_credited_once(self):
        ledger = technique_progress.TechniqueLedger()
        ledger.learn("stone_root")

        no_use = ledger.gain_from_record(
            practice_record("prepared-only", "stone_root", 0), {"stone_root"})
        enemy_use = ledger.gain_from_record(
            practice_record("enemy-use", "stone_root", 3, actor_id="enemy"),
            {"stone_root"})
        gain = ledger.gain_from_record(
            practice_record("actual-use", "stone_root", 4), {"stone_root"})
        duplicate = ledger.gain_from_record(
            practice_record("actual-use", "stone_root", 4), {"stone_root"})

        self.assertEqual((), no_use)
        self.assertEqual((), enemy_use)
        self.assertEqual(24, gain[0]["experience"])
        self.assertEqual(24, ledger.records["stone_root"].experience)
        self.assertEqual((), duplicate)

    def test_threshold_opens_one_choice_and_upgrade_changes_runtime_copy_only(self):
        ledger = technique_progress.TechniqueLedger()
        progress = ledger.learn("stone_root")
        progress.experience = 20
        self.assertTrue(ledger.choose_upgrade("stone_root", "stone_root:force"))
        self.assertFalse(ledger.choose_upgrade("stone_root", "stone_root:tempo"))

        canonical = combat_forms.move("stone_root")
        upgraded = ledger.apply_form(canonical)

        self.assertEqual(9, canonical.guard_gain)
        self.assertEqual(12, upgraded.guard_gain)
        self.assertIsNot(canonical, upgraded)

        hero = combat_resolver.make_fighter(
            "hero", "Ты", combat_forms.BODY, ("stone_root", "iron_palm"),
            move_overrides={"stone_root": upgraded})
        enemy = combat_resolver.make_fighter(
            "enemy", "Противник", combat_forms.BODY, ("iron_palm",))
        record = combat_resolver.duel(hero, enemy, "i5-upgrade-resolver")
        guard = next(row for row in record["events"]
                     if row["type"] == "guard" and row["actor"] == "hero")
        self.assertEqual(12, guard["amount"])

    def test_snapshot_preserves_sources_mastery_choices_and_combat_dedupe(self):
        ledger = technique_progress.TechniqueLedger()
        progress = ledger.learn("stone_root", source_id="source_stone_root")
        progress.experience = 60
        self.assertTrue(ledger.choose_upgrade("stone_root", "stone_root:tempo"))
        ledger.observe_trigger("combat", "first_victory")
        ledger.gain_from_record(
            practice_record("credited", "stone_root", 1), {"stone_root"})

        restored = technique_progress.TechniqueLedger.from_snapshot(ledger.snapshot())

        self.assertEqual(ledger.snapshot(), restored.snapshot())
        self.assertEqual((), restored.gain_from_record(
            practice_record("credited", "stone_root", 1), {"stone_root"}))

    def test_common_reactions_survive_vessel_choice_and_have_preparation_cards(self):
        build = BuildRuntime(flaw_id="empty_qi_sea")
        self.assertTrue(build.learn_technique("block").ok)
        self.assertTrue(build.learn_technique("dodge").ok)
        build.reveal_vessel("bones")
        self.assertTrue(build.choose_vessel("bones").ok)

        self.assertEqual(["block", "dodge"], build.technique_ids)
        self.assertEqual("", build.combat_form("block").school_id)
        self.assertEqual("", build.combat_form("dodge").school_id)

        state = PrototypeState(seed="i5-common-preparation")
        state.build = build
        begin_fight(state)
        rows = {row["id"]: row for row in state.combat_view()["preparation"]["techniques"]}
        self.assertTrue(rows["block"]["available"])
        self.assertTrue(rows["dodge"]["available"])
        self.assertTrue(state.start_combat("balanced", "defeat", ("block", "dodge")))

    def test_main_fight_awards_practice_before_replay_and_never_on_replay(self):
        state = PrototypeState(seed="i5-production-practice")
        state.build = BuildRuntime(flaw_id="empty_qi_sea")
        state.build.reveal_vessel("bones")
        self.assertTrue(state.build.choose_vessel("bones").ok)
        self.assertTrue(state.build.learn_technique("stone_root").ok)
        begin_fight(state)

        self.assertTrue(state.start_combat("balanced", "defeat", ("stone_root",)))
        after_resolution = state.build.technique_progress.records["stone_root"].experience
        self.assertGreater(after_resolution, 0)
        self.assertTrue(state.complete_combat_replay())
        self.assertTrue(state.close_combat())
        self.assertEqual(
            after_resolution,
            state.build.technique_progress.records["stone_root"].experience)

    def test_first_production_victory_reveals_the_block_source(self):
        state = PrototypeState(seed="scan-aggressive-1")
        begin_fight(state)

        self.assertTrue(state.start_combat("aggressive", "defeat", ()))

        self.assertEqual("победа", state.combat_result)
        self.assertIn("source_block",
                      state.build.technique_progress.observed_sources)

    def test_qi_link_commits_enough_for_the_most_expensive_selected_form(self):
        state = PrototypeState(seed="i5-qi-commitment")
        state.build = BuildRuntime(flaw_id="torn_meridians")
        state.build.reveal_vessel("dantian")
        self.assertTrue(state.build.choose_vessel("dantian").ok)
        self.assertTrue(state.build.learn_technique("thread_of_qi").ok)
        self.assertTrue(state.build.learn_technique("five_step_wind").ok)
        state.build.loop.stored = 17
        begin_fight(state)

        rows = {row["id"]: row for row in state.combat_view()["preparation"]["techniques"]}
        self.assertFalse(rows["five_step_wind"]["available"])
        self.assertIn("18 Ци", rows["five_step_wind"]["reason"])

        state.build.loop.stored = 18
        self.assertTrue(state.start_combat(
            "balanced", "defeat", ("five_step_wind",)))
        self.assertEqual(18, state.combat_record["spentResource"])
        self.assertEqual(0, state.build.loop.stored)


if __name__ == "__main__":
    unittest.main()
