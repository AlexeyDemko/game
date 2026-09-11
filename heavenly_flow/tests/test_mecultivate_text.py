"""Editorial gate for the player-facing MeCultivate text inventory."""

from __future__ import annotations

import unittest
from pathlib import Path

from core.mecultivate import prototype_content as content
from core.mecultivate import situations
from tools import mecultivate_text_report as report


class MeCultivateTextTests(unittest.TestCase):
    def test_style_guide_is_part_of_the_project(self):
        path = Path(__file__).resolve().parents[2] / "docs" / "design" / "baselines" / "MECULTIVATE_TEXT_STYLE.md"
        text = path.read_text(encoding="utf-8")
        self.assertIn("редакционный стандарт", text)
        self.assertIn("Скрытая цена", text)

    def test_inventory_covers_content_runtime_and_qml(self):
        entries = report.collect_entries()
        sections = report.inventory_counts(entries)
        self.assertGreaterEqual(len(entries), 1300)
        self.assertGreaterEqual(sections["activities"], 300)
        self.assertGreaterEqual(sections["runtime"], 400)
        self.assertGreaterEqual(sections["qml"], 190)

    def test_editorial_validation_is_clean(self):
        self.assertEqual(report.validate_text(), [])

    def test_every_activity_explains_action_and_reward(self):
        for activity in content.ACTIVITIES:
            with self.subTest(activity=activity.definition_id):
                self.assertTrue(activity.summary.strip())
                self.assertTrue(activity.reward.strip())

    def test_situation_prices_are_visible_before_choice(self):
        for definition in situations.SITUATIONS:
            for choice in definition.choices:
                with self.subTest(situation=definition.definition_id,
                                  choice=choice.choice_id):
                    for value in (choice.days, choice.supplies, choice.body):
                        if value:
                            self.assertIn(str(abs(value)), choice.hint)


if __name__ == "__main__":
    unittest.main()
