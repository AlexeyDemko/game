"""Real Qt clicks for the partial IR3 loop; no replacement navigation."""
import unittest

from tests import test_mecultivate_ir2_ui as ui


@unittest.skipIf(ui.QGuiApplication is None, "PySide6 required")
class IR3QtTests(unittest.TestCase):
    setUpClass = classmethod(ui.IR2QtTests.setUpClass.__func__)
    tearDown = ui.IR2QtTests.tearDown
    game = ui.IR2QtTests.game
    items = ui.IR2QtTests.items
    item = ui.IR2QtTests.item
    click = ui.IR2QtTests.click
    reveal_activity = ui.IR2QtTests.reveal_activity
    snapshot = ui.IR2QtTests.snapshot

    def click_text(self, text):
        buttons = [item for item in self.items() if item.isVisible()
                   and item.property("text") == text and item.property("down") is not None]
        self.assertEqual(1, len(buttons), text)
        button = buttons[0]
        point = button.mapToScene(ui.QPointF(button.width()/2, button.height()/2)).toPoint()
        self.assertTrue(0 <= point.x() < self.window.width() and 0 <= point.y() < self.window.height())
        ui.QTest.mousePress(self.window, ui.Qt.LeftButton, pos=point)
        ui.QTest.mouseRelease(self.window, ui.Qt.LeftButton, pos=point)
        ui.QTest.qWait(25)

    def test_pointer_training_fight_and_reward_at_two_sizes(self):
        self.game()
        state = self.bridge.model
        self.click("navPractice")
        self.snapshot("ir3-start")
        # The suggested command is visible without hunting for the training card.
        self.click("firstFightNext")
        self.assertEqual("body_conditioning", state.activity["id"])
        self.reveal_activity("body_conditioning")
        card = self.item("activityCard_body_conditioning")
        for _ in range(80):
            state.advance(.25)
            self.bridge.stateChanged.emit()
        ui.QTest.qWait(60)
        self.assertEqual(5, state.conditioning_level)
        self.assertIs(card, self.item("activityCard_body_conditioning"))
        self.assertFalse(self.item("activityStart_body_conditioning").isEnabled())
        self.assertIn("удар 19", self.item("practiceActualResult").property("text"))
        for width, height in ((1366, 768), (1920, 1080)):
            self.window.resize(width, height)
            ui.QTest.qWait(60)
            self.snapshot(f"ir3-practice-{width}x{height}")
        self.click("navPlace")
        self.click("tabFights")
        for width, height in ((1366, 768), (1920, 1080)):
            self.window.resize(width, height)
            ui.QTest.qWait(60)
            self.snapshot(f"ir3-fights-{width}x{height}")
        self.window.resize(1366, 768)
        ui.QTest.qWait(60)
        self.click("prepareEncounter")
        self.assertEqual("prepare", state.combat_phase)
        self.snapshot("ir3-unarmed-prepare")
        self.click_text("ВСТУПИТЬ В БОЙ")
        self.assertEqual("replay", state.combat_phase)
        self.assertEqual([], state.combat_record["preparedTechniqueIds"])
        self.click_text("ПРОПУСТИТЬ")
        self.assertEqual("result", state.combat_phase)
        self.assertIn("Награда", state.combat_record["aftermath"])
        self.snapshot("ir3-first-reward")
        self.click_text("ВЕРНУТЬСЯ К КАРТЕ")
        if not self.window.property("activitiesShown"):
            self.click("navPlace")
        self.assertEqual("Изучить Блок", self.item("firstFightNext").property("text"))
        self.click("firstFightNext")
        self.assertIn("block", state.build.technique_ids)
        self.assertEqual(0, state.build.insight)
        self.assertEqual(29, state.day)
        self.assertEqual([], self.warnings)
