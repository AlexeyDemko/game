import unittest

from systems.techniques import Technique, create_starter_techniques


class StarterTechniqueTests(unittest.TestCase):
    def test_three_starters_cover_the_three_core_paths(self):
        techniques = create_starter_techniques()

        self.assertEqual(3, len(techniques))
        self.assertEqual({"Sword", "Body", "Soul"}, {row.paths[0] for row in techniques})
        self.assertTrue(all(row.drawback for row in techniques))
        self.assertTrue(all(len(row.growth_steps) == 3 for row in techniques))

    def test_new_fields_survive_save_round_trip(self):
        original = create_starter_techniques()[0]
        restored = Technique.from_dict(original.to_dict())

        self.assertEqual(original.drawback, restored.drawback)
        self.assertEqual(original.growth_steps, restored.growth_steps)

    def test_mastery_unlocks_real_growth_bonus(self):
        technique = create_starter_techniques()[0]
        technique.mastery = 2
        before = technique.growth_bonus("qi_efficiency")
        technique.mastery = 3

        self.assertGreater(technique.growth_bonus("qi_efficiency"), before)
        self.assertIn("Mastery 6", technique.next_growth_summary())


if __name__ == "__main__":
    unittest.main()
