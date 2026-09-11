"""Real Qt clicks for the city job board of the IR3 continuation."""
import unittest

from tests import test_mecultivate_ir2_ui as ui
from tools import mecultivate_ir3_routes_report as routes


@unittest.skipIf(ui.QGuiApplication is None, "PySide6 required")
class IR3CityWorkQtTests(unittest.TestCase):
    setUpClass = classmethod(ui.IR2QtTests.setUpClass.__func__)
    tearDown = ui.IR2QtTests.tearDown
    game = ui.IR2QtTests.game
    items = ui.IR2QtTests.items
    item = ui.IR2QtTests.item
    click = ui.IR2QtTests.click
    snapshot = ui.IR2QtTests.snapshot

    def label(self, fragment):
        found = [item for item in self.items() if item.isVisible()
                 and fragment in str(item.property("text") or "")
                 and item.property("down") is None]
        self.assertTrue(found, fragment)
        return found[0]

    def press(self, item):
        point = item.mapToScene(ui.QPointF(item.width() / 2, item.height() / 2)).toPoint()
        self.assertTrue(0 <= point.x() < self.window.width()
                        and 0 <= point.y() < self.window.height(), point)
        ui.QTest.mousePress(self.window, ui.Qt.LeftButton, pos=point)
        ui.QTest.mouseRelease(self.window, ui.Qt.LeftButton, pos=point)
        ui.QTest.qWait(30)

    def test_job_board_net_income_and_real_click_start_stop(self):
        self.game()
        route = routes.Route("empty_qi_sea")
        route.state = self.bridge.model
        route.go_to_city()
        state = route.state
        self.bridge.stateChanged.emit()
        ui.QTest.qWait(60)
        if not self.window.property("activitiesShown"):
            self.click("navPlace")
        self.click("tabWork")
        line = self.label("чистыми +1.6 после еды")
        self.assertIn("способ изучить «Уворот»", self.label("откроет:").property("text"))
        for width, height in ((1366, 768), (1920, 1080)):
            self.window.resize(width, height)
            ui.QTest.qWait(60)
            right = line.mapToScene(ui.QPointF(line.width(), 0)).x()
            self.assertLessEqual(right, self.window.width())
            self.snapshot(f"ir3c-jobs-{width}x{height}")
        self.window.resize(1366, 768)
        ui.QTest.qWait(60)
        self.press(self.label("Таскать короба на переправе"))
        self.assertEqual("city_job_porter", state.jobs.current)
        for _ in range(4 * 25):
            state.set_paused(False)
            state.advance(.25)
            self.bridge.stateChanged.emit()
        ui.QTest.qWait(60)
        self.assertEqual(2, state.jobs.level("city_job_porter"))
        self.assertIn("source_porter_dodge", state.build.technique_progress.observed_sources)
        self.snapshot("ir3c-jobs-level2")
        self.press(self.label("Таскать короба на переправе"))
        self.assertEqual("", state.jobs.current)
        self.assertEqual([], self.warnings)


if __name__ == "__main__":
    unittest.main()
