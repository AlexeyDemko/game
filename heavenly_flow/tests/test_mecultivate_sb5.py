"""SB5: the playable life is presented as world, place, practice and path.

These tests protect semantic projections rather than pixel coordinates.  QML
must consume the same combat rules and breakthrough requirements as core, and
the one foreground action must remain legible on every surface.
"""

from __future__ import annotations

import copy
import unittest
from pathlib import Path

from core.mecultivate import combat as combat_adapter
from core.mecultivate import jobs
from core.mecultivate.prototype_state import PrototypeState


def ready(seed: str = "sb5") -> PrototypeState:
    state = PrototypeState(seed=seed, upkeep_per_day=0.0)
    state.dismiss_notice()
    state.set_paused(False)
    state.situations.next_day = 99_999
    return state


class DevelopmentProjectionTests(unittest.TestCase):
    def test_development_summary_is_deterministic_and_does_not_mutate_world(self):
        state = ready()
        before = copy.deepcopy(state.snapshot())

        first = state.development_view()
        second = state.development_view()

        self.assertEqual(first, second)
        self.assertEqual(before, state.snapshot())
        self.assertEqual("Мирское тело", first["stageName"])
        self.assertEqual("Закалка", first["nextStage"])
        self.assertIn("срок жизни", first["benefitLine"])
        self.assertTrue(first["unmet"])
        self.assertTrue(all(row["preparation"] for row in first["unmet"]))

    def test_technique_card_comes_from_the_real_combat_adapter(self):
        state = ready("sb5-card")
        self.assertTrue(state.build.learn_technique("bone_lock").ok)

        shown = state.presentation()["build"]["techniques"][0]["combatCard"]
        expected = combat_adapter.preparation_view(state.build)["techniques"][0]

        self.assertEqual(expected, shown)
        self.assertIn("18 урона", shown["effect"])
        self.assertIn("дыхания", shown["cost"])

    def test_last_real_combat_selection_becomes_the_working_loadout(self):
        state = ready("sb5-loadout")
        for technique_id in ("bone_lock", "stone_root"):
            self.assertTrue(state.build.learn_technique(technique_id).ok)
        state.combat_record = {
            "preparedTechniqueIds": ["stone_root", "bone_lock"],
        }

        shown = state.development_view()

        self.assertEqual(["stone_root", "bone_lock"],
                         [row["id"] for row in shown["loadout"]])
        self.assertIn("Последняя", shown["loadoutSource"])


class ForegroundActionTests(unittest.TestCase):
    def test_practice_exposes_one_honest_progress_receipt(self):
        state = ready("sb5-action")
        self.assertTrue(state.start_activity("qi_meditation"))

        active = state.presentation()["activeAction"]
        self.assertEqual("activity", active["type"])
        self.assertEqual("Обычная медитация", active["name"])
        self.assertIn("80", active["progressLabel"])
        self.assertIn("прозрения", active["nextResult"])

        for _ in range(90):
            if state.activity is None:
                break
            state.advance(1.0)

        self.assertIsNone(state.activity)
        self.assertTrue(state.paused)
        self.assertIsNone(state.notice)
        self.assertIn("Занятие завершено", state.arrival_feedback["title"])
        self.assertIn("Прозрение: 0 → 1", state.arrival_feedback["text"])

    def test_header_resource_projection_includes_current_daily_upkeep(self):
        state = ready("sb5-upkeep")

        shown = state.presentation()

        self.assertEqual(state.supply_cap(), shown["supplyCap"])
        self.assertEqual(round(state.upkeep_per_day(), 2), shown["upkeepPerDay"])

    def test_continuous_job_uses_the_same_foreground_contract(self):
        state = ready("mecultivate-static-lowland")
        self.assertTrue(state.start_job("reed_job_nets").ok)

        active = state.active_action_view()

        self.assertEqual("job", active["type"])
        self.assertEqual(jobs.job("reed_job_nets").name, active["name"])
        self.assertIn("уровня", active["remainingLabel"])
        self.assertIn("припаса в день", active["costLine"])

    def test_travel_is_visible_without_a_fake_progress_fraction(self):
        state = ready("sb5-road")
        self.assertTrue(state.set_route(((state.x + 0.01, state.y),)))

        active = state.active_action_view()

        self.assertEqual("travel", active["type"])
        self.assertFalse(active["showProgress"])
        self.assertIn("прибытии время остановится", active["nextResult"].lower())


class QmlCompositionContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.qml = Path(__file__).resolve().parents[1] / "ui" / "qml"

    def test_four_semantic_destinations_replace_duplicate_system_buttons(self):
        window = (self.qml / "MeCultivatePrototypeWindow.qml").read_text(
            encoding="utf-8")
        for label in ('objectName: "navWorld"', 'objectName: "navPlace"',
                      'objectName: "navPractice"', 'objectName: "navPath"'):
            self.assertIn(label, window)
        self.assertNotIn('label: "ТЕЛО"', window)
        self.assertNotIn('label: "ПРОРЫВ"', window)
        self.assertIn("window.view.upkeepPerDay", window)

    def test_place_and_practice_group_decisions_instead_of_scattering_them(self):
        panel = (self.qml / "mecultivate" / "ActivitiesPanel.qml").read_text(
            encoding="utf-8")
        practice = (self.qml / "mecultivate" / "PracticeDeck.qml").read_text(
            encoding="utf-8")
        self.assertIn("ActivityList", panel)
        self.assertIn("JobBoard", panel)
        self.assertIn("root.displayedRows", panel)
        self.assertIn("root.visibleRows()", practice)
        # Категория показывает всё, что в ней есть. Жёсткая обрезка теряла
        # четвёртую карточку целиком: другого пути к ней в интерфейсе не было.
        self.assertNotIn("slice(0, 3)", practice)
        self.assertNotIn("slice(0,3)", practice)

    def test_path_uses_real_cards_and_embeds_the_stage_in_one_surface(self):
        path = (self.qml / "mecultivate" / "PathPanel.qml").read_text(
            encoding="utf-8")
        self.assertIn("modelData.combatCard", path)
        self.assertIn("root.development.unmet", path)
        self.assertIn("root.development.loadout", path)
        self.assertIn("root.build.principles", path)
        self.assertIn("BreakthroughPanel", path)

    def test_primary_panels_consume_clicks_before_the_map_can_receive_them(self):
        for name in ("ActivitiesPanel.qml", "PathPanel.qml"):
            text = (self.qml / "mecultivate" / name).read_text(encoding="utf-8")
            self.assertIn("MouseArea", text, name)
            self.assertIn("acceptedButtons: Qt.LeftButton | Qt.RightButton", text, name)


if __name__ == "__main__":
    unittest.main()
