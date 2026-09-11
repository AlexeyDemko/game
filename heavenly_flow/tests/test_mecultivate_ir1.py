"""IR1: надёжное нажатие и одна честная полоса.

Жалобы живого прогона были про ощущение, но причины оказались техническими и
проверяемыми.

* Полоса меняла толщину вместе с процентом: заливка двигала `scale`, а это
  двумерное преобразование — при десяти процентах заполнения высота тоже
  становилась десятью процентами.
* На границе круга полоса ехала назад с полного до нуля анимацией: игрок видел,
  как у него отнимают сделанное.
* Запуск дела закрывал страницу места — то есть уводил ровно оттуда, где игрок
  только что выбрал занятие и хотел на него посмотреть.
* Отказ команды был молчаливым `False`, неотличимым от промаха мимо кнопки.
* Карточка считала высоту от содержимого, а строки в ней появлялись по мере
  данных: первый же круг делал её выше и сдвигал весь список.

Пиксели этой средой не проверяются (Qt здесь не запускается — см. baseline).
Поэтому всё, что можно выразить числами, вынесено в проекцию и проверяется
здесь: доля выполнения, ключ фазы, пауза, отказ и устойчивость карточек.
Геометрия трека остаётся структурной проверкой и передаётся на живой прогон.
"""

from __future__ import annotations

import json
import unittest
from pathlib import Path

from core.mecultivate import savegame
from core.mecultivate.prototype_state import PrototypeState

QML = Path(__file__).resolve().parents[1] / "ui" / "qml" / "mecultivate"


def playing(seed: str = "ir1", **kwargs) -> PrototypeState:
    state = PrototypeState(seed=seed, **kwargs)
    state.dismiss_notice()
    state.set_paused(False)
    return state


def frames(state: PrototypeState, steps: int, seconds: float = 1.0) -> list[dict]:
    """Последовательность кадров: то, что рисовальщик увидит подряд."""
    rows = []
    for _ in range(steps):
        if state.paused or state.blocked_by_event():
            state.dismiss_notice()
            state.set_paused(False)
        state.advance(seconds)
        action = state.active_action_view()
        rows.append({
            "day": round(state.day, 4),
            "progress": round(float(action.get("progress", 0.0)), 6),
            "phase": action.get("phaseKey", ""),
            "paused": bool(action.get("paused", False)),
        })
    return rows


class ProgressGeometryTests(unittest.TestCase):
    """Толщина трека не имеет права зависеть от процента."""

    def setUp(self):
        self.text = (QML / "SmoothProgressBar.qml").read_text(encoding="utf-8")

    def test_the_fill_never_scales(self):
        """`scale` меняет обе оси сразу — это и была «то тонкая, то толстая»."""
        self.assertNotIn("scale:", self.text)
        self.assertNotIn("Behavior on scale", self.text)
        self.assertNotIn("transformOrigin", self.text)

    def test_only_the_width_moves(self):
        self.assertIn("Behavior on width", self.text)
        self.assertIn("width: track.width * root.clamped", self.text)

    def test_the_track_height_is_a_constant_not_a_function_of_progress(self):
        line = next(row for row in self.text.split("\n")
                    if row.strip().startswith("property real trackHeight"))

        self.assertNotIn("progress", line)
        self.assertNotIn("clamped", line)
        for size in ("9", "13"):
            self.assertIn(size, line)

    def test_the_fill_fills_the_track_vertically(self):
        """Заливка растянута по треку целиком, а не масштабируется."""
        self.assertIn("anchors.top: parent.top", self.text)
        self.assertIn("anchors.bottom: parent.bottom", self.text)

    def test_no_caller_forces_its_own_height_on_the_bar(self):
        """Иначе трек постоянной толщины вылезет за пределы своей коробки."""
        for name in ("ActiveActivityStrip.qml", "ActivityCard.qml",
                     "JobBoard.qml", "ActivityHotspot.qml"):
            text = (QML / name).read_text(encoding="utf-8")
            block = text.split("SmoothProgressBar {")
            for piece in block[1:]:
                body = piece.split("}")[0]
                with self.subTest(file=name):
                    self.assertNotIn("height:", body)


class MotionContractTests(unittest.TestCase):
    """Движение полосы описано числами, а не анимацией."""

    def test_progress_only_grows_inside_one_phase(self):
        state = playing("ir1-grow")
        self.assertTrue(state.start_activity("body_conditioning"))

        rows = frames(state, 24)

        by_phase: dict[str, list[float]] = {}
        for row in rows:
            by_phase.setdefault(row["phase"], []).append(row["progress"])
        self.assertGreater(len(by_phase), 3, "круги вообще не сменялись")
        for phase, values in by_phase.items():
            with self.subTest(phase=phase):
                self.assertEqual(values, sorted(values))

    def test_a_new_cycle_changes_the_phase_key_instead_of_running_backwards(self):
        state = playing("ir1-cycle")
        state.start_activity("body_conditioning")

        rows = frames(state, 24)

        drops = [(before, after) for before, after in zip(rows, rows[1:])
                 if after["progress"] < before["progress"]]
        self.assertTrue(drops, "круг ни разу не завершился")
        for before, after in drops:
            with self.subTest(day=after["day"]):
                self.assertNotEqual(before["phase"], after["phase"])

    def test_the_bar_never_leaves_its_own_bounds(self):
        state = playing("ir1-bounds")
        state.start_activity("body_conditioning")

        for row in frames(state, 30):
            self.assertGreaterEqual(row["progress"], 0.0)
            self.assertLessEqual(row["progress"], 1.0)

    def test_a_pause_freezes_the_bar(self):
        state = playing("ir1-pause")
        state.start_activity("body_conditioning")
        state.advance(1.0)
        before = state.active_action_view()

        state.set_paused(True)
        for _ in range(6):
            state.advance(1.0)
        after = state.active_action_view()

        self.assertTrue(after["paused"])
        self.assertEqual(before["progress"], after["progress"])
        self.assertEqual(before["phaseKey"], after["phaseKey"])

    def test_ten_times_speed_draws_the_same_phases_as_one(self):
        """×10 вправе пропустить показ круга, но не нарисовать ложный ход."""
        def walk(scale: float, days: float):
            state = playing(f"ir1-scale-{scale}", upkeep_per_day=0.0)
            state.set_time_scale(scale)
            state.start_activity("body_conditioning")
            seen: list[str] = []
            while state.day < days - 1e-9:
                if state.paused:
                    state.dismiss_notice()
                    state.set_paused(False)
                state.advance(min(1.0, (days - state.day) / scale))
                action = state.active_action_view()
                key = action.get("phaseKey", "")
                if key and (not seen or seen[-1] != key):
                    seen.append(key)
                self.assertLessEqual(action.get("progress", 0.0), 1.0)
            return seen, state

        slow, slow_state = walk(1.0, 20.0)
        fast, fast_state = walk(10.0, 20.0)

        # Быстрая скорость вправе не показать промежуточный круг: за один вызов
        # она проходит их несколько, и рисовальщик видит не каждый. Придумать
        # фазу, которой на медленной не было, она не вправе.
        self.assertTrue(set(fast) <= set(slow), (fast, slow))
        self.assertTrue(fast, "на быстрой скорости не показано ни одной фазы")
        # Мир за одинаковые игровые дни обязан прийти в одну и ту же точку:
        # пропущенный показ круга не то же самое, что пропущенный круг.
        self.assertEqual(slow_state.day, fast_state.day)
        self.assertEqual(slow_state.conditioning_level,
                         fast_state.conditioning_level)
        self.assertEqual(slow_state.activity_receipts,
                         fast_state.activity_receipts)

    def test_the_phase_survives_save_and_load(self):
        state = playing("ir1-save", upkeep_per_day=0.0)
        state.start_activity("body_conditioning")
        state.advance(2.0)
        before = state.active_action_view()

        payload = json.loads(json.dumps(savegame.encode_state(state),
                                        ensure_ascii=False))
        restored = savegame.decode_state(payload)
        after = restored.active_action_view()

        self.assertEqual(before["phaseKey"], after["phaseKey"])
        self.assertEqual(before["progress"], after["progress"])
        # Загруженный мир стоит на паузе по контракту SB1 — полоса не движется.
        self.assertTrue(after["paused"])

    def test_a_stopped_activity_leaves_no_action_to_draw(self):
        state = playing("ir1-stop")
        state.start_activity("body_conditioning")
        state.advance(1.0)

        state.stop_activity()

        self.assertEqual({}, state.active_action_view())


class StartingIsReliableTests(unittest.TestCase):
    """Первое нажатие запускает; второе не платит дважды; отказ говорит."""

    def test_the_first_press_starts_the_activity(self):
        state = playing("ir1-first")

        self.assertTrue(state.start_activity("body_conditioning"))
        self.assertIsNotNone(state.activity)
        self.assertEqual("body_conditioning", state.activity["id"])

    def test_pressing_a_running_activity_again_changes_nothing(self):
        state = playing("ir1-double", upkeep_per_day=0.0)
        state.start_activity("body_conditioning")
        state.advance(2.0)
        run_id = state.activity["run_id"]
        done = state.activity["days_done"]
        supplies = state.supplies

        self.assertFalse(state.start_activity("body_conditioning"))

        self.assertEqual(run_id, state.activity["run_id"])
        self.assertEqual(done, state.activity["days_done"])
        self.assertEqual(supplies, state.supplies)

    def test_a_refused_start_says_why(self):
        state = playing("ir1-refuse")
        before = len(state.personal_log)

        self.assertFalse(state.start_activity("talk_reed_bay"))

        notes = [text for _, text in state.personal_log[before:]]
        self.assertTrue(notes, "отказ промолчал")
        self.assertIn("Речное ремесло", " ".join(notes))

    def test_switching_activities_keeps_the_days_already_lived(self):
        state = playing("ir1-switch", upkeep_per_day=0.0)
        state.start_activity("body_conditioning")
        state.advance(2.0)

        self.assertTrue(state.start_activity("tend_wounds"))

        self.assertEqual("tend_wounds", state.activity["id"])
        self.assertGreater(state.activity_progress["body_conditioning"], 0.0)


class CardsHoldStillTests(unittest.TestCase):
    """Список не двигается под курсором, пока идут круги."""

    def test_a_card_declares_a_constant_height(self):
        text = (QML / "ActivityCard.qml").read_text(encoding="utf-8")
        line = next(row for row in text.split("\n")
                    if row.strip().startswith("height:") and "132" in row)

        self.assertIn("132", line)
        self.assertNotIn("implicitHeight", text.split("MouseArea")[0])

    def test_the_row_click_only_selects_and_a_button_starts(self):
        text = (QML / "ActivityCard.qml").read_text(encoding="utf-8")

        self.assertIn("onClicked: root.picked(root.activity.id)", text)
        self.assertIn("onClicked: root.chosen(root.activity.id)", text)
        self.assertIn('text: root.running ? "ОСТАНОВИТЬ" : "ЗАНЯТЬСЯ"', text)

    def test_the_order_of_cards_does_not_change_while_cycles_run(self):
        """Ключевая проверка: десять кругов не переставляют список."""
        state = playing("ir1-order", upkeep_per_day=0.0)
        order = [row["id"] for row in state.presentation()["pathActivities"]]
        state.start_activity("body_conditioning")

        for _ in range(40):
            state.advance(1.0)
            if state.paused:
                state.dismiss_notice()
                state.set_paused(False)
            now = [row["id"] for row in state.presentation()["pathActivities"]]
            self.assertEqual(order, now)

    def test_a_running_card_knows_it_is_running(self):
        state = playing("ir1-running")
        state.start_activity("body_conditioning")

        rows = {row["id"]: row for row in state.presentation()["pathActivities"]}

        self.assertTrue(rows["body_conditioning"]["running"])
        self.assertFalse(rows["tend_wounds"]["running"])

    def test_starting_does_not_close_the_place_page(self):
        panel = (QML / "ActivitiesPanel.qml").read_text(encoding="utf-8")
        body = panel.split("function start(activityId) {")[1].split("\n    }")[0]

        self.assertNotIn("closeRequested", body)
        self.assertIn("stopActivity", body)


if __name__ == "__main__":
    unittest.main()
