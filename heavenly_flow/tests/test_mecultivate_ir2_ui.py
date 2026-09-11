"""Real Qt geometry and pointer gates for the IR2 presentation changes."""
import os
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("QT_QUICK_CONTROLS_STYLE", "Basic")
os.environ.setdefault("QT_QUICK_BACKEND", "software")
for font_dir in ("C:/Windows/Fonts", "/usr/share/fonts", "/System/Library/Fonts"):
    if Path(font_dir).is_dir():
        os.environ.setdefault("QT_QPA_FONTDIR", font_dir)
        break
try:
    from PySide6.QtCore import QPoint, QPointF, QUrl, Qt
    from PySide6.QtGui import QGuiApplication
    from PySide6.QtQml import QQmlApplicationEngine
    from PySide6.QtQuick import QQuickItem, QQuickWindow
    from PySide6.QtTest import QTest
except ImportError:
    QGuiApplication = None

QML = Path(__file__).resolve().parents[1] / "ui" / "qml"


@unittest.skipIf(QGuiApplication is None, "PySide6 required for actual pointer/pixel checks")
class IR2QtTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QGuiApplication.instance() or QGuiApplication([])

    def tearDown(self):
        if hasattr(self, "bridge"):
            self.bridge._timer.stop()
        if hasattr(self, "window"):
            self.window.close()
        if hasattr(self, "engine"):
            self.engine.deleteLater()
        self.app.processEvents()

    def game(self, width=1366, height=768):
        from ui.mecultivate_prototype_bridge import MeCultivatePrototypeBridge
        from core.mecultivate.prototype_state import PrototypeState
        self.sandbox = tempfile.TemporaryDirectory(prefix="ir2-pointer-")
        self.addCleanup(self.sandbox.cleanup)
        self.engine = QQmlApplicationEngine()
        self.warnings = []
        self.engine.warnings.connect(lambda rows: self.warnings.extend(r.toString() for r in rows))
        self.bridge = MeCultivatePrototypeBridge(
            parent=self.engine, model=PrototypeState("mecultivate-static-lowland", province_mode=True),
            save_path=Path(self.sandbox.name) / "save.json", autosave=False)
        self.bridge._timer.stop()
        self.bridge.dismissNotice()
        self.engine.rootContext().setContextProperty("mecultivateBridge", self.bridge)
        self.engine.load(QUrl.fromLocalFile(str(QML / "MeCultivatePrototypeWindow.qml")))
        self.assertTrue(self.engine.rootObjects(), self.warnings)
        self.window = self.engine.rootObjects()[0]
        self.window.setVisibility(QQuickWindow.Visibility.Windowed)
        self.window.resize(width, height)
        QTest.qWait(100)

    def items(self, parent=None):
        parent = parent or self.window.contentItem()
        for child in parent.childItems():
            yield child
            yield from self.items(child)

    def item(self, name):
        found = [i for i in self.items() if i.objectName() == name and i.isVisible()]
        self.assertTrue(found, f"visible item missing: {name}")
        return found[0]

    def click(self, name):
        item = self.item(name)
        point = item.mapToScene(QPointF(item.width()/2, item.height()/2)).toPoint()
        self.assertTrue(0 <= point.x() < self.window.width() and 0 <= point.y() < self.window.height(), name)
        QTest.mousePress(self.window, Qt.LeftButton, pos=point)
        QTest.mouseRelease(self.window, Qt.LeftButton, pos=point)
        QTest.qWait(25)

    def reveal_activity(self, activity_id):
        page = self.item("placePage")
        rows = page.property("displayedRows")
        index = next(i for i, row in enumerate(rows) if row["id"] == activity_id)
        scroll = self.item("activityListScroll")
        scroll.setProperty("contentY", min(index * 142, max(0, scroll.property("contentHeight") - scroll.height())))
        QTest.qWait(35)

    def snapshot(self, name):
        folder = os.environ.get("IR2_CAPTURE_DIR")
        if folder:
            QTest.qWait(150)
            target = Path(folder)
            target.mkdir(parents=True, exist_ok=True)
            self.assertTrue(self.window.grabWindow().save(str(target / (name + ".png"))))

    def test_navigation_services_and_menu_at_two_window_sizes(self):
        self.game()
        for width, height in ((1366, 768), (1920, 1080)):
            self.window.resize(width, height)
            QTest.qWait(60)
            self.snapshot(f"world-{width}x{height}")
            for name in ("navPlace", "navPractice", "navPath", "mainMenu"):
                item = self.item(name)
                pos = item.mapToScene(QPointF())
                self.assertLessEqual(pos.x() + item.width(), width)
                self.assertLess(pos.y() + item.height(), 112)
            self.click("navPlace")
            for tab in ("tabLocal", "tabPractice", "tabWork", "tabShop", "tabCraft", "tabFights"):
                self.click(tab)
                self.assertTrue(self.window.property("activitiesShown"))
                self.assertFalse(self.bridge.model.moving)
                self.snapshot(f"{tab}-{width}x{height}")
            self.click("navWorld")
            self.click("mainMenu")
            buttons = [i for i in self.items() if i.isVisible() and i.property("down") is not None]
            for label in ("Сохранить", "Загрузить", "Хроника", "Справочник", "∞ Припасы"):
                self.assertTrue(any(str(i.property("text") or "").startswith(label) for i in buttons), label)
            QTest.keyClick(self.window, Qt.Key_Escape)
            QTest.qWait(40)
        self.assertEqual([], self.warnings)

    def test_save_load_keeps_place_and_action_and_loads_paused(self):
        self.game()
        self.click("navPractice")
        self.reveal_activity("body_conditioning")
        self.click("activityStart_body_conditioning")
        self.bridge.model.advance(.5)
        self.bridge.stateChanged.emit()
        before = self.bridge.model.active_action_view()
        QTest.keyClick(self.window, Qt.Key_S, Qt.ControlModifier)
        QTest.qWait(30)
        self.assertTrue(self.bridge.hasSave)
        self.bridge.model.advance(.5)
        self.bridge.stateChanged.emit()
        QTest.keyClick(self.window, Qt.Key_L, Qt.ControlModifier)
        QTest.qWait(60)
        after = self.bridge.model.active_action_view()
        self.assertEqual(before["phaseKey"], after["phaseKey"])
        self.assertEqual(before["progress"], after["progress"])
        self.assertTrue(after["paused"])
        self.click("navWorld")
        self.click("placeMarker_reed_bay")
        self.assertTrue(self.window.property("activitiesShown"))
        self.assertEqual([], self.warnings)

    def test_real_click_starts_stops_and_keeps_delegate_and_page(self):
        self.game()
        self.click("navPlace")
        self.click("tabPractice")
        self.reveal_activity("body_conditioning")
        self.click("activityStart_body_conditioning")
        self.assertEqual(self.bridge.model.activity["id"], "body_conditioning")
        self.assertTrue(self.window.property("activitiesShown"))
        card = self.item("activityCard_body_conditioning")
        before = card.mapToScene(QPointF(0, 0))
        for _ in range(10):
            self.bridge.model.advance(.25)
            self.bridge.stateChanged.emit()
            QTest.qWait(8)
            self.assertIs(card, self.item("activityCard_body_conditioning"))
            self.assertEqual(before, card.mapToScene(QPointF(0, 0)))
        self.click("navWorld")
        strip = self.item("globalActionStrip")
        self.assertLessEqual(strip.height(), 56)
        self.assertGreater(strip.mapToScene(QPointF()).y(), self.window.height() - 70)
        self.click("navPlace")
        self.assertEqual(self.item("placePage").property("activeTab"), "practice")
        self.click("activityStart_body_conditioning")
        self.assertIsNone(self.bridge.model.activity)
        self.assertEqual([], self.warnings)

    def test_round_trip_to_quarry_city_and_reed_with_real_map_clicks(self):
        self.game()
        state = self.bridge.model
        # Real preparation, not a supply override: forage using the same button.
        self.click("navPractice")
        self.reveal_activity("forage_roadside")
        self.click("activityStart_forage_roadside")
        for _ in range(1400):
            if state.supplies >= 180:
                break
            self.assertFalse(state.blocked_by_event(), state.notice)
            if state.activity is None:
                self.bridge.dismissNotice()
                self.bridge.stateChanged.emit()
                QTest.qWait(15)
                self.click("activityStart_forage_roadside")
            if state.paused:
                self.bridge.dismissNotice()
                self.bridge.togglePaused()
            state.advance(.25)
        self.bridge.stateChanged.emit()
        self.assertGreaterEqual(state.supplies, 180)
        self.click("navWorld")
        map_item = self.item("mecultivateMap")
        map_item.setProperty("worldScale", 1.0)
        QTest.qWait(50)
        trace = []
        for target in ("grey_quarry", "rivergate_city", "reed_bay"):
            place = next(p for p in state.map_places if p.definition_id == target)
            # Unknown places are approached by clicking terrain, then discovered
            # by the real walking simulation. No knowledge/position is injected.
            marker = [i for i in self.items() if i.objectName() == "placeMarker_" + target and i.isVisible()]
            if marker:
                self.click("placeMarker_" + target)
            else:
                x = map_item.property("worldLeft") + place.x * map_item.property("worldWidth")
                y = map_item.property("worldTop") + place.y * map_item.property("worldHeight")
                point = map_item.mapToScene(QPointF(x, y)).toPoint()
                QTest.mouseClick(self.window, Qt.LeftButton, pos=point)
            self.assertTrue(state.moving, (target, state.notice))
            for _ in range(700):
                if not state.moving:
                    break
                if state.blocked_by_event():
                    # Explicitly chosen safe answer, not an automatic unknown choice.
                    self.assertEqual("road_washed_ford", (state.notice or {}).get("situationId"))
                    self.bridge.stateChanged.emit()
                    QTest.qWait(40)
                    button = next(i for i in self.items() if i.isVisible()
                                  and str(i.property("text") or "").startswith("Переждать воду")
                                  and i.property("down") is not None)
                    point = button.mapToScene(QPointF(button.width()/2, button.height()/2)).toPoint()
                    QTest.mouseClick(self.window, Qt.LeftButton, pos=point)
                    print("IR2 route choice: ford_wait — 6 days, no injury")
                if state.paused:
                    self.bridge.dismissNotice()
                    self.bridge.togglePaused()
                state.advance(.25)
            self.bridge.stateChanged.emit()
            QTest.qWait(40)
            self.assertFalse(state.moving)
            self.assertTrue(state.paused)
            self.assertEqual(target, state.current_place_view().get("id"),
                             (state.x, state.y, state.supplies, state.notice, state.arrival_feedback, trace))
            self.assertFalse(self.window.property("activitiesShown"), "arrival must not open a page")
            self.click("placeMarker_" + target)
            self.assertTrue(self.window.property("activitiesShown"))
            self.assertEqual(target, self.item("placePage").property("place")["id"])
            self.assertTrue(state.current_activities())
            trace.append((target, round(state.day, 2), state.supplies))
            self.click("navWorld")
        self.assertEqual(0, state.hungry_days_total)
        self.assertEqual([], self.warnings)
        print("IR2 actual start/map pointer route (place/day/supplies):", trace)

    def test_page_background_does_not_set_a_map_destination(self):
        self.game()
        self.click("navPlace")
        QTest.mouseClick(self.window, Qt.LeftButton, pos=QPoint(950, 700))
        self.assertIsNone(self.bridge.model.destination)
        self.assertFalse(self.bridge.model.moving)
        self.assertEqual([], self.warnings)

    def test_marker_label_is_clickable_at_two_scales_and_drag_does_not_travel(self):
        self.game()
        map_item = self.item("mecultivateMap")
        for scale in (1.0, 2.05):
            map_item.setProperty("worldScale", scale)
            QTest.qWait(25)
            marker = self.item("placeMarker_reed_bay")
            self.assertGreaterEqual(marker.height(), 48)
            self.click("placeMarker_reed_bay")
            self.assertTrue(self.window.property("activitiesShown"))
            self.assertFalse(self.bridge.model.moving)
            self.click("navWorld")
        marker = self.item("placeMarker_reed_bay")
        point = marker.mapToScene(QPointF(90, 25)).toPoint()
        QTest.mousePress(self.window, Qt.LeftButton, pos=point)
        QTest.mouseMove(self.window, point + QPoint(60, 40), 40)
        QTest.mouseRelease(self.window, Qt.LeftButton, pos=point + QPoint(60, 40))
        self.assertIsNone(self.bridge.model.destination)
        self.assertFalse(self.window.property("activitiesShown"))
        self.assertEqual([], self.warnings)

    def test_scroll_reaches_last_activity_and_does_not_issue_commands(self):
        self.game()
        self.click("navPractice")
        scroll = self.item("activityListScroll")
        point = scroll.mapToScene(QPointF(250, 290)).toPoint()
        QTest.mousePress(self.window, Qt.LeftButton, pos=point)
        for y in range(20, 261, 20):
            QTest.mouseMove(self.window, point - QPoint(0, y), 15)
        QTest.mouseRelease(self.window, Qt.LeftButton, pos=point - QPoint(0, 260))
        QTest.qWait(120)
        self.assertGreater(scroll.property("contentY"), 0)
        self.assertIsNone(self.bridge.model.activity)
        self.assertIsNone(self.bridge.model.destination)
        self.assertEqual([], self.warnings)

    def test_ir1_fill_pixel_height_at_four_percentages(self):
        self.engine = QQmlApplicationEngine()
        self.engine.loadData(f'''
import QtQuick
import QtQuick.Window
import "{(QML / 'mecultivate').as_uri()}"
Window {{ width: 640; height: 300; visible: true; color: "white"
    Repeater {{ model: [0.01, 0.1, 0.5, 1.0]
        SmoothProgressBar {{ x: 20; y: 30 + index * 55; width: 500
            progress: modelData; paused: true; fillColor: "#00aa00"
        }}
    }}
}}'''.encode(), QUrl.fromLocalFile(str(QML / "ir2-gate.qml")))
        self.assertTrue(self.engine.rootObjects())
        self.window = self.engine.rootObjects()[0]
        QTest.qWait(150)
        image = self.window.grabWindow()
        self.assertFalse(image.isNull())
        heights = []
        for i, value in enumerate((.01, .1, .5, 1)):
            x = 20 + int(500 * value / 2)
            heights.append(sum(image.pixelColor(x, y).name() == "#00aa00"
                               for y in range(30 + i * 55, 50 + i * 55)))
        self.assertEqual(heights, [13, 13, 13, 13])
        print("IR1 pixel gate: fill heights at 1/10/50/100% =", heights)


class IR2PlaceBoundaryTests(unittest.TestCase):
    def test_place_page_and_activity_command_agree_at_entry_boundary(self):
        from core.mecultivate.prototype_state import PrototypeState
        state = PrototypeState("mecultivate-static-lowland", province_mode=True)
        state.dismiss_notice()
        place = next(p for p in state.map_places if p.definition_id == "reed_bay")
        radius = state.place_interaction_radius("reed_bay")
        for offset, expected in ((radius - .0001, True), (radius + .0001, False)):
            state.x, state.y = place.x + offset, place.y
            self.assertEqual(expected, state.current_place_view().get("id") == "reed_bay")
            self.assertEqual(expected, state.start_activity("ask_city_reed"))
            state.stop_activity()
