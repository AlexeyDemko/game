from __future__ import annotations

import copy
import unittest
import wave
from pathlib import Path

from core.mecultivate import prototype_content as content
from core.mecultivate.prototype_state import PrototypeState


def ready(seed: str = "ux") -> PrototypeState:
    state = PrototypeState(seed=seed)
    state.dismiss_notice()
    state.set_paused(False)
    state.situations.next_day = 99_999
    return state


class WaypointRouteTests(unittest.TestCase):
    def test_preview_is_deterministic_and_does_not_mutate_state(self):
        state = ready()
        points = ({"x": state.x + .04, "y": state.y},
                  {"x": state.x + .04, "y": state.y - .04})
        before = copy.deepcopy(state.snapshot())

        first = state.estimate_route(points)
        second = state.estimate_route(points)

        self.assertEqual(first, second)
        self.assertEqual(2, first["waypoints"])
        self.assertGreater(first["days"], 0)
        self.assertEqual(before, state.snapshot())

    def test_confirmed_route_is_capped_and_exposed_as_player_authored_points(self):
        state = ready()
        points = [{"x": state.x + .02 * index, "y": state.y - .01 * index}
                  for index in range(1, 7)]

        self.assertTrue(state.set_route(points))

        self.assertEqual(content.MAX_ROUTE_WAYPOINTS, len(state.route_waypoints))
        self.assertEqual(content.MAX_ROUTE_WAYPOINTS,
                         len(state.presentation()["routeWaypoints"]))
        self.assertEqual(state.route_waypoints[0], state.destination)

    def test_intermediate_waypoint_continues_and_final_waypoint_pauses(self):
        state = ready()
        first = (state.x + .002, state.y)
        final = (state.x + .004, state.y)
        self.assertTrue(state.set_route((first, final)))

        state._advance_travel(2.0)
        self.assertTrue(state.moving)
        self.assertFalse(state.paused)
        self.assertEqual(final, state.destination)

        state._advance_travel(2.0)
        self.assertFalse(state.moving)
        self.assertTrue(state.paused)
        self.assertIsNone(state.destination)
        self.assertEqual([], state.route_waypoints)
        self.assertEqual(1, state.arrival_serial)
        self.assertIn("token", state.presentation()["travelFeedback"])

    def test_large_frame_cannot_spend_time_after_arrival_pause(self):
        state = ready()
        self.assertTrue(state.set_route(((state.x + .002, state.y),)))

        state.advance(20.0)

        arrived_day = state.day
        self.assertTrue(state.paused)
        state.advance(20.0)
        self.assertEqual(arrived_day, state.day)

    def test_stop_clears_the_entire_route(self):
        state = ready()
        self.assertTrue(state.set_route(((state.x + .03, state.y),
                                         (state.x + .05, state.y))))

        state.stop_travel()

        self.assertFalse(state.moving)
        self.assertIsNone(state.destination)
        self.assertEqual([], state.route_waypoints)

    def test_single_click_remains_a_one_leg_route(self):
        state = ready()
        target = (state.x + .03, state.y)

        self.assertTrue(state.set_destination(*target))

        self.assertEqual([target], state.route_waypoints)
        self.assertEqual(target, state.destination)

    def test_route_without_supplies_is_rejected(self):
        state = ready()
        state.supplies = 0

        self.assertFalse(state.set_route(((state.x + .03, state.y),)))

        self.assertFalse(state.moving)
        self.assertEqual("travel", state.notice["kind"])


class ArrivalFeedbackTests(unittest.TestCase):
    def test_known_place_arrival_names_the_place_without_hidden_data(self):
        state = ready("arrival-place")
        place = state.map_places[0]
        state.known_places.add(place.definition_id)
        state.x, state.y = place.x - .004, place.y
        self.assertTrue(state.set_destination(place.x, place.y))

        state._advance_travel(3.0)

        feedback = state.presentation()["travelFeedback"]
        self.assertIn(place.name, feedback["title"])
        self.assertNotIn("definition", str(feedback).lower())
        self.assertTrue(state.paused)


class PresentationSurfaceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = Path(__file__).resolve().parents[1]
        cls.qml = cls.root / "ui" / "qml"

    def test_the_place_scene_is_two_scales_and_not_three(self):
        window = (self.qml / "MeCultivatePrototypeWindow.qml").read_text(encoding="utf-8")
        panel = (self.qml / "mecultivate" / "ActivitiesPanel.qml").read_text(encoding="utf-8")

        self.assertIn("ActiveActivityStrip", window)
        self.assertIn("ArrivalToast", window)

        # Место и личная практика теперь отдельные смысловые входы рельса.
        # Одна внутренняя панель только переиспользует сцену и не создаёт
        # второй набор навигационных вкладок.
        for label in ('objectName: "navWorld"', 'objectName: "navPlace"',
                      'objectName: "navPractice"', 'objectName: "navPath"'):
            self.assertIn(label, window)
        self.assertIn('readonly property string activeTab:', panel)
        self.assertNotIn('text: "ЛАГЕРЬ"', panel)
        self.assertNotIn("СПИСОК", panel)

        # Работа места живёт доской, дела — по домам, начатое дело идёт прямо
        # в сцене, а ремесло — у своего костра в лагере.
        self.assertIn("JobBoard", panel)
        self.assertIn("ActivityList", panel)
        self.assertIn("ActiveActivityStrip", window)
        self.assertIn("CraftDossier", panel)
        self.assertIn("root.displayedRows", panel)

        houses = (self.qml / "mecultivate" / "PlaceBuildings.qml").read_text(
            encoding="utf-8")
        self.assertIn("ShopPanel", houses)
        self.assertNotIn("SupplyCard", panel)

    def test_activity_feedback_is_stable_and_visible_on_the_map(self):
        window = (self.qml / "MeCultivatePrototypeWindow.qml").read_text(
            encoding="utf-8")
        panel = (self.qml / "mecultivate" / "ActivitiesPanel.qml").read_text(
            encoding="utf-8")
        card = (self.qml / "mecultivate" / "ActivityCard.qml").read_text(
            encoding="utf-8")
        progress = (self.qml / "mecultivate" / "SmoothProgressBar.qml").read_text(
            encoding="utf-8")

        self.assertIn("compact: true", window)
        self.assertIn("paused: window.view.paused", window)
        self.assertIn("mecultivateBridge.unlimitedSupplies", window)
        self.assertIn("anchors.bottomMargin: 62", window)
        self.assertIn("SmoothedAnimation", progress)

        # IR1. Запуск больше не закрывает страницу места: игрок остаётся там,
        # где выбрал дело, и видит, как оно идёт.
        self.assertNotIn("root.closeRequested();\n        }\n    }\n\n    // Выбор",
                         panel)
        self.assertIn("mecultivateBridge.stopActivity()", panel)
        # Полоса меняет только ширину: `scale` — двумерное преобразование, и
        # при десяти процентах заполнения высота тоже становилась десятью.
        self.assertNotIn("Behavior on scale", progress)
        self.assertNotIn("scale:", progress)
        self.assertIn("Behavior on width", progress)
        # Протяжка по карточке обязана прокручивать список, а не застревать.
        self.assertNotIn("preventStealing: true", card)

    def test_current_place_is_not_duplicated_by_the_map_side_card(self):
        overlay = (self.qml / "mecultivate" / "OpportunityOverlay.qml").read_text(
            encoding="utf-8")

        self.assertIn("root.place.here === true", overlay)

    def test_the_panel_eats_clicks_instead_of_letting_them_through(self):
        """Промах мимо кнопки не должен уводить героя из деревни.

        Прямоугольник мышь не ловит: клик мимо вкладки проваливался на карту
        под панелью и ставил там приказ идти. Игрок целился во вкладку, а
        герой уходил.
        """
        panel = (self.qml / "mecultivate" / "ActivitiesPanel.qml").read_text(
            encoding="utf-8")

        head = panel[:panel.index("Column {")]
        self.assertIn("MouseArea", head)
        self.assertIn("anchors.fill: parent", head)

    def test_a_rumour_area_is_visible_and_can_be_walked_to(self):
        """Слух даёт район, а не точку, — но район должен быть виден.

        Круг без имени и без способа туда пойти игрок читает как «непонятно
        куда идти», и он прав.
        """
        map_qml = (self.qml / "mecultivate" / "PrototypeMap.qml").read_text(
            encoding="utf-8")

        self.assertIn("function activateRumor", map_qml)
        self.assertIn("model: root.view.rumors || []", map_qml)
        self.assertIn("modelData.title", map_qml)

    def test_the_speed_switch_is_in_compact_navigation(self):
        window = (self.qml / "MeCultivatePrototypeWindow.qml").read_text(
            encoding="utf-8")

        self.assertIn("mecultivateBridge.setTimeScale", window)
        self.assertIn('text: "×" + (window.view.timeScale || 1)', window)

    def test_the_codex_folds_its_sections_instead_of_one_endless_list(self):
        """К середине жизни развёрнутый справочник — лента на несколько экранов.

        Свежая запись в ней теряется среди трёх десятков прочитанных, поэтому
        раздел свёрнут и открывается по клику, а раздел со свежим — сам.
        """
        panel = (self.qml / "mecultivate" / "CodexPanel.qml").read_text(
            encoding="utf-8")

        self.assertIn("function isOpen", panel)
        self.assertIn("function toggle", panel)
        self.assertIn("model: opened ? modelData.entries : []", panel)
        self.assertIn("(section.fresh || 0) > 0", panel)

    def test_map_exposes_player_authored_route_controls(self):
        map_qml = (self.qml / "mecultivate" / "PrototypeMap.qml").read_text(encoding="utf-8")

        self.assertIn("property bool routePlanning", map_qml)
        self.assertIn("mecultivateBridge.estimateRoute(next)", map_qml)
        self.assertIn("mecultivateBridge.setRoute(root.draftWaypoints)", map_qml)

    def test_information_notices_are_not_fullscreen_modals(self):
        overlay = (self.qml / "mecultivate" / "PrototypeEventOverlay.qml").read_text(
            encoding="utf-8")

        self.assertIn("readonly property bool largeCard: root.choices.length > 0", overlay)
        self.assertIn("visible: root.largeCard", overlay)

    def test_event_sound_is_a_short_valid_wave(self):
        sound = self.root / "ui" / "assets" / "mecultivate" / "sounds" / "event.wav"
        self.assertTrue(sound.is_file())
        with wave.open(str(sound), "rb") as source:
            self.assertEqual(1, source.getnchannels())
            self.assertLess(source.getnframes() / source.getframerate(), 1.0)


if __name__ == "__main__":
    unittest.main()
