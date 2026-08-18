import json
import tempfile
import unittest
from pathlib import Path

from core.quiet_cultivation import DEFAULT_REALMS, QuietCultivationState, QuietRealm
from ui.companion_bridge import CompanionBridge


def tiny_realms():
    return (
        QuietRealm("body_refinement", "Закалка тела", "Закалка", 2, 10, "mortal.png", "#111111"),
        QuietRealm("foundation_establishment", "Возведение основания", "Основание", 2, 20, "foundation.png", "#222222"),
        QuietRealm("golden_core", "Золотое ядро", "Ядро", 2, 30, "golden.png", "#333333"),
    )


class QuietCultivationTests(unittest.TestCase):
    def test_default_path_has_many_slow_real_time_stages(self):
        self.assertEqual(36, sum(row.sublevels for row in DEFAULT_REALMS))
        self.assertEqual([2, 3, 5, 8], [row.seconds_per_sublevel // 3600 for row in DEFAULT_REALMS])
        self.assertEqual(
            ["cultivator-mortal.png", "cultivator-mortal.png", "cultivator-foundation.png", "cultivator-golden-core.png"],
            [row.image_name for row in DEFAULT_REALMS],
        )

    def test_progress_uses_elapsed_real_time_and_breaks_through_automatically(self):
        with tempfile.TemporaryDirectory() as folder:
            model = QuietCultivationState(
                Path(folder) / "quiet.json", realms=tiny_realms(), journal_interval_seconds=1000, clock=lambda: 1000,
            )
            events = model.advance_to(1013)
            state = model.presentation()
            self.assertEqual(1, state["stageIndex"])
            self.assertAlmostEqual(0.3, state["stageProgress"])
            self.assertEqual("stage", events[0]["kind"])
            self.assertIn("Малая ступень", events[0]["title"])
            self.assertTrue(state["immortal"])

    def test_journal_appears_on_cadence_and_is_bounded(self):
        with tempfile.TemporaryDirectory() as folder:
            model = QuietCultivationState(
                Path(folder) / "quiet.json", realms=tiny_realms(), journal_interval_seconds=3, clock=lambda: 1000,
            )
            model.advance_to(1240)
            state = model.presentation()
            self.assertEqual(80, len(state["journal"]))
            self.assertTrue(any(row["kind"] == "ambient" for row in state["journal"]))
            self.assertTrue(any(row["kind"] == "breakthrough" for row in state["journal"]))

    def test_small_setback_never_erases_a_completed_stage(self):
        with tempfile.TemporaryDirectory() as folder:
            realms = (QuietRealm("body_refinement", "Закалка тела", "Закалка", 3, 100, "mortal.png", "#111"),)
            model = QuietCultivationState(
                Path(folder) / "quiet.json", realms=realms, journal_interval_seconds=1000, clock=lambda: 1000,
            )
            model.advance_to(1101)
            self.assertEqual(1, model.presentation()["stageIndex"])
            model.journal_interval_seconds = 10
            model.data["journalElapsedSeconds"] = 0
            model.advance_to(1171)  # includes the deterministic seventh journal setback
            self.assertEqual(1, model.presentation()["stageIndex"])
            self.assertGreaterEqual(model.presentation()["stageProgress"], 0)

    def test_closed_time_is_loaded_and_applied_from_separate_save(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "quiet.json"
            first = QuietCultivationState(path, realms=tiny_realms(), journal_interval_seconds=1000, clock=lambda: 1000)
            first.advance_to(1005)
            first.save()
            second = QuietCultivationState(path, realms=tiny_realms(), journal_interval_seconds=1000, clock=lambda: 1035)
            self.assertEqual(2, second.presentation()["stageIndex"])
            self.assertAlmostEqual(0.75, second.presentation()["stageProgress"])
            payload = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(1, payload["schemaVersion"])

    def test_visual_state_changes_at_foundation_and_golden_core(self):
        with tempfile.TemporaryDirectory() as folder:
            model = QuietCultivationState(
                Path(folder) / "quiet.json", realms=tiny_realms(), journal_interval_seconds=1000, clock=lambda: 1000,
            )
            model.advance_to(1021)
            self.assertEqual("foundation.png", model.presentation()["imageName"])
            model.advance_to(1061)
            self.assertEqual("golden.png", model.presentation()["imageName"])

    def test_final_golden_core_is_immortal_and_keeps_writing(self):
        with tempfile.TemporaryDirectory() as folder:
            model = QuietCultivationState(
                Path(folder) / "quiet.json", realms=tiny_realms(), journal_interval_seconds=10, clock=lambda: 1000,
            )
            events = model.advance_to(1300)
            before = len(model.presentation()["journal"])
            model.advance_to(1330)
            state = model.presentation()
            self.assertTrue(state["atPeak"])
            self.assertEqual(1.0, state["stageProgress"])
            self.assertTrue(state["immortal"])
            self.assertGreater(len(state["journal"]), before)
            self.assertTrue(any(row["title"] == "Вершина Золотого ядра" for row in events))

    def test_bridge_exposes_russian_countdown_without_speed_controls(self):
        with tempfile.TemporaryDirectory() as folder:
            model = QuietCultivationState(
                Path(folder) / "quiet.json", realms=tiny_realms(), journal_interval_seconds=1000, clock=lambda: 1000,
            )
            bridge = CompanionBridge(model=model)
            try:
                state = bridge.state
                self.assertEqual("Закалка тела", state["realmName"])
                self.assertEqual("10 с", state["remainingText"])
                self.assertNotIn("speed", state)
            finally:
                bridge._timer.stop()


if __name__ == "__main__":
    unittest.main()
