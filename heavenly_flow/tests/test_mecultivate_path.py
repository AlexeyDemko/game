"""B2c: панель Пути и Тела, техники и вывод, контекст места вместо каталога.

Проверяется контракт данных, а не картинка: QML читает ровно то, что здесь
утверждается, и не имеет права показать больше.
"""

from __future__ import annotations

import json
import unittest

from core.mecultivate import definitions
from core.mecultivate import prototype_content as content
from core.mecultivate.cultivation import (
    NOT_ENOUGH_INSIGHT,
    RECIPE_NEEDS_PRINCIPLE,
    TECHNIQUE_VESSEL_MISMATCH,
    VESSEL_NOT_FOUND,
)
from core.mecultivate.prototype_state import PrototypeState


def clear(state: PrototypeState) -> None:
    state.dismiss_notice()
    state.set_paused(False)


def place_hero(state: PrototypeState, x: float, y: float) -> None:
    state.x, state.y = x, y


class VesselDiscoveryTests(unittest.TestCase):
    def test_nothing_can_be_chosen_before_the_world_shows_it(self):
        state = PrototypeState(seed="b2c-empty")
        self.assertEqual(state.presentation()["build"]["vesselCandidates"], [])
        result = state.choose_vessel("bones")
        self.assertFalse(result.ok)
        self.assertEqual(result.reason_code, VESSEL_NOT_FOUND)

    def test_a_found_place_shows_a_foundation(self):
        state = PrototypeState(seed="b2c-place")
        clear(state)
        monastery = next(row for row in content.OPPORTUNITIES
                         if row.definition_id == "ruined_monastery")
        place_hero(state, monastery.x, monastery.y)
        state.advance(1.0)

        candidates = {row["id"] for row in state.build.vessel_candidates()}
        self.assertIn("bones", candidates)
        self.assertTrue(state.choose_vessel("bones").ok)

    def test_a_conversation_shows_a_foundation_too(self):
        state = PrototypeState(seed="b2c-talk")
        clear(state)
        place_hero(state, 0.500, 0.580)
        state.advance(1.0)
        clear(state)
        self.assertTrue(state.start_activity("talk_quarry"))
        for _ in range(38):
            state.advance(1.0)
            clear(state)
        self.assertIn("bones", state.build.found_vessels)

    def test_a_fight_shows_the_blood(self):
        state = PrototypeState(seed="b2c-fight")
        clear(state)
        place_hero(state, *content.ENCOUNTER_POSITION)
        state.advance(1.0)
        state.resolve_encounter("fight")
        state.start_combat("balanced", "defeat", ())
        self.assertIn("blood", state.build.found_vessels)
        self.assertGreater(state.build.insight, 0)


class TechniqueTests(unittest.TestCase):
    def _at_monastery(self, seed: str) -> PrototypeState:
        state = PrototypeState(seed=seed)
        clear(state)
        monastery = next(row for row in content.OPPORTUNITIES
                         if row.definition_id == "ruined_monastery")
        place_hero(state, monastery.x, monastery.y)
        state.advance(1.0)
        clear(state)
        return state

    def test_a_place_teaches_only_a_matching_foundation(self):
        state = self._at_monastery("b2c-teach")
        self.assertEqual(state.build.technique_views(), [])

        state.choose_vessel("bones")
        result = state.build.learn_technique("iron_stance")
        self.assertTrue(result.ok)
        self.assertIn("iron_stance", {row["id"] for row in state.build.technique_views()})

        mismatched = state.build.learn_technique("first_spark")
        self.assertFalse(mismatched.ok)
        self.assertEqual(mismatched.reason_code, TECHNIQUE_VESSEL_MISMATCH)

    def test_derivation_needs_a_principle_insight_and_pays_days(self):
        state = self._at_monastery("b2c-derive")
        state.choose_vessel("bones")

        needs_principle = state.derive_technique("derive_iron_stance")
        self.assertFalse(needs_principle.ok)
        self.assertEqual(needs_principle.reason_code, RECIPE_NEEDS_PRINCIPLE)

        state.accept_principle("broken_holds_better")
        state.build.insight = 0
        poor = state.derive_technique("derive_iron_stance")
        self.assertFalse(poor.ok)
        self.assertEqual(poor.reason_code, NOT_ENOUGH_INSIGHT)

        state.build.insight = 5
        day_before = state.day
        result = state.derive_technique("derive_iron_stance")
        self.assertTrue(result.ok)
        self.assertGreater(state.day, day_before)
        self.assertLess(state.build.insight, 5)
        self.assertIn("iron_stance", state.build.technique_ids)

    def test_a_flawed_derivation_is_known_but_does_not_work(self):
        """Несовершенная версия остаётся в списке, но правило не включает."""
        found = None
        for index in range(12):
            state = self._at_monastery(f"b2c-flawed-{index}")
            state.choose_vessel("bones")
            state.accept_principle("broken_holds_better")
            state.build.insight = 5
            state.derive_technique("derive_iron_stance")
            if state.build.flawed_techniques:
                found = state
                break
        self.assertIsNotNone(found, "риск несовершенной версии не срабатывает ни на одном seed")
        self.assertIn("iron_stance", found.build.technique_ids)
        self.assertNotIn("iron_stance", found.build.loop.techniques)

    def test_a_working_technique_changes_the_loop_rule(self):
        state = self._at_monastery("b2c-rule")
        state.choose_vessel("bones")
        plain = state.build.loop.combat_bonus()
        state.build.loop.scars = 2
        before = state.build.loop.combat_bonus()["hp"]
        state.build.learn_technique("iron_stance")
        after = state.build.loop.combat_bonus()["hp"]
        self.assertGreater(after, before)
        self.assertIsInstance(plain, dict)


class SurfaceTests(unittest.TestCase):
    def test_the_world_has_no_permanent_action_list(self):
        state = PrototypeState(seed="b2c-surface")
        payload = state.presentation()
        self.assertEqual(payload["activities"], [])
        self.assertEqual(payload["selectedPlace"], {})

        ordinary = {row["id"] for row in payload["pathActivities"]}
        self.assertIn("qi_meditation", ordinary)

    def test_selecting_a_place_opens_its_actions_and_travel_closes_them(self):
        state = PrototypeState(seed="b2c-select")
        clear(state)
        self.assertTrue(state.select_place("reed_bay").ok)
        payload = state.presentation()
        self.assertEqual(payload["selectedPlace"]["id"], "reed_bay")
        self.assertIn("talk_reed_bay", {row["id"] for row in payload["activities"]})

        state.set_destination(0.500, 0.580)
        self.assertEqual(state.presentation()["selectedPlace"], {})

    def test_a_distant_place_card_can_be_made_a_destination(self):
        """Выбранное место должно уметь стать целью пути прямо из карточки."""
        state = PrototypeState(seed="b2c-goto")
        clear(state)
        self.assertTrue(state.select_place("grey_quarry").ok)
        card = state.presentation()["selectedPlace"]
        self.assertIn("x", card)
        self.assertIn("y", card)
        self.assertFalse(card["here"])
        self.assertGreater(card["days"], 0)

        state.set_destination(card["x"], card["y"])
        self.assertTrue(state.moving)
        self.assertAlmostEqual(state.destination[0], card["x"])
        self.assertAlmostEqual(state.destination[1], card["y"])

    def test_an_unknown_place_cannot_be_selected(self):
        state = PrototypeState(seed="b2c-unknown")
        result = state.select_place("ruined_monastery")
        self.assertFalse(result.ok)
        self.assertEqual(result.reason_code, "unknown_place")

    def test_automatic_road_effects_are_visible(self):
        state = PrototypeState(seed="b2c-mount")
        clear(state)
        self.assertEqual(state.road_effects(), [])
        place_hero(state, 0.500, 0.580)
        state.advance(1.0)

        effects = state.presentation()["roadEffects"]
        mount = next(row for row in effects if row["id"] == "mount")
        self.assertTrue(mount["automatic"])
        self.assertIn("1.45", mount["effect"])

    def test_city_is_a_place_scene_with_work_mentors_and_honest_build_gates(self):
        state = PrototypeState(seed="b4-city")
        clear(state)
        city = next(row for row in state.map_places if row.definition_id == "rivergate_city")
        state.known_places.add(city.definition_id)
        state.x, state.y = city.x, city.y
        self.assertTrue(state.select_place(city.definition_id).ok)

        cards = {row["id"]: row for row in state.presentation()["activities"]}
        self.assertIn("city_teahouse", cards)
        self.assertIn("city_physician", cards)
        self.assertIn("city_buy_red_rush_manual", cards)
        self.assertTrue(cards["city_physician"]["available"])
        self.assertFalse(cards["city_buy_red_rush_manual"]["available"])
        self.assertEqual("vessel_not_chosen",
                         cards["city_buy_red_rush_manual"]["reasonCode"])
        self.assertTrue(cards["city_buy_red_rush_manual"]["summary"])
        self.assertTrue(cards["city_buy_red_rush_manual"]["reward"])

        self.assertTrue(state.start_activity("city_physician"))
        state.advance(14.0)
        self.assertIn("dantian", state.build.found_vessels)
        self.assertIn("blood", state.build.found_vessels)
        clear(state)
        self.assertTrue(state.choose_vessel("blood").ok)
        state.supplies = 50
        before = state.supplies
        self.assertTrue(state.start_activity("city_buy_red_rush_manual"))
        self.assertEqual(before - 40, state.supplies)
        state.advance(8.0)
        self.assertIn("red_rush", state.build.technique_ids)

    def test_sect_entry_opens_build_specific_training_instead_of_everything(self):
        state = PrototypeState(seed="b4-sect")
        clear(state)
        sect = next(row for row in state.map_places if row.definition_id == "cloud_step_sect")
        state.known_places.add(sect.definition_id)
        state.x, state.y = sect.x, sect.y
        state.reveal_vessel("bones")
        self.assertTrue(state.choose_vessel("bones").ok)
        self.assertTrue(state.select_place(sect.definition_id).ok)

        before = {row["id"]: row for row in state.presentation()["activities"]}
        self.assertTrue(before["sect_request_entry"]["available"])
        self.assertEqual("sect_entry_required",
                         before["sect_temper_cloud_stairs"]["reasonCode"])
        self.assertTrue(state.start_activity("sect_request_entry"))
        state.advance(16.0)
        self.assertTrue(state.sect_admitted)
        clear(state)

        after = {row["id"]: row for row in state.presentation()["activities"]}
        self.assertTrue(after["sect_temper_cloud_stairs"]["available"])
        self.assertFalse(after["sect_study_qi_steps"]["available"])
        self.assertEqual("activity_vessel_mismatch",
                         after["sect_study_qi_steps"]["reasonCode"])


class ProjectionTests(unittest.TestCase):
    def test_the_panel_never_leaks_what_was_not_found(self):
        state = PrototypeState(seed="b2c-leak")
        clear(state)
        payload = state.presentation()
        blob = json.dumps(payload, ensure_ascii=False)

        for technique in definitions.TECHNIQUES:
            # Match a serialized value, not an arbitrary substring: the common
            # technique id ``block`` is also an English fragment of public
            # projection keys such as ``blocked``.
            self.assertNotIn(f'"{technique.definition_id}"', blob,
                             technique.definition_id)
        for recipe in definitions.RECIPES:
            self.assertNotIn(recipe.definition_id, blob, recipe.definition_id)
        self.assertEqual(payload["build"]["vesselCandidates"], [])

    def test_recipes_appear_only_for_the_chosen_foundation(self):
        state = PrototypeState(seed="b2c-recipes")
        state.reveal_vessel("bones")
        state.choose_vessel("bones")
        recipes = {row["techniqueId"] for row in state.presentation()["build"]["recipes"]}
        self.assertTrue(recipes)
        for technique_id in recipes:
            self.assertEqual(definitions.technique(technique_id).vessel_id, "bones")


if __name__ == "__main__":
    unittest.main()
