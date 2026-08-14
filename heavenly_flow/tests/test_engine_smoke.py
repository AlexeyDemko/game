import unittest
from unittest.mock import patch

from core.engine import GameEngine


class EngineSmokeTests(unittest.TestCase):
    def test_new_world_starts_with_a_disgraced_root_and_playable_stance(self):
        engine = GameEngine()
        try:
            self.assertTrue(engine.initialize(seed="smoke-test", selected_bonuses=[], db_path=":memory:"))
            self.assertEqual(1, len(engine.player.techniques))
            self.assertEqual(1, len(engine.player.active_technique_ids))
            self.assertTrue(any(row.drawback and row.definition_id in {
                "technique.cracked_reed_breathing",
                "technique.crooked_iron_skin_primer",
                "technique.thirteen_blunt_edge_motions",
            } for row in engine.player.techniques))
            self.assertEqual("method_flow", engine.player.combat_policy["policy"])
            self.assertTrue(engine.player.combat_policy["opener"])
            self.assertIn(engine.player.cultivation.path, {"Sword", "Body", "Soul"})
        finally:
            engine.shutdown()

    def test_npc_can_be_converted_to_combatant(self):
        engine = GameEngine()
        try:
            self.assertTrue(engine.initialize(seed="npc-combat", selected_bonuses=[], db_path=":memory:"))
            npc = engine.world.npcs[0]

            combatant = engine._combatant_for_character(npc)

            self.assertEqual(npc.id, combatant.character_id)
            self.assertGreater(combatant.max_hp, 0)
        finally:
            engine.shutdown()

    def test_debug_cultivation_runs_ten_practice_cycles(self):
        engine = GameEngine()
        try:
            self.assertTrue(engine.initialize(seed="debug-cultivation", selected_bonuses=[], db_path=":memory:"))
            engine.toggle_debug_cultivation()
            with patch.object(engine.player, "cultivate_tick", wraps=engine.player.cultivate_tick) as cultivate_tick:
                engine._process_player_activity(10, qi_density=5, event_context={})
            self.assertEqual(10, cultivate_tick.call_count)
        finally:
            engine.shutdown()

    def test_debug_immortality_blocks_every_death_command(self):
        engine = GameEngine()
        try:
            self.assertTrue(engine.initialize(seed="debug-immortality", selected_bonuses=[], db_path=":memory:"))
            self.assertTrue(engine.toggle_debug_immortality())

            success, _ = engine.debug_kill_player()
            engine.player.take_damage(engine.player.max_hp * 10)

            self.assertFalse(success)
            self.assertTrue(engine.player.is_alive)
            self.assertGreater(engine.player.hp, 0)
            self.assertEqual({}, engine.get_rebirth_state().get("summary"))
        finally:
            engine.shutdown()

    def test_debug_death_enters_rebirth_when_immortality_is_off(self):
        engine = GameEngine()
        try:
            self.assertTrue(engine.initialize(seed="debug-death", selected_bonuses=[], db_path=":memory:"))
            success, _ = engine.debug_kill_player()

            self.assertTrue(success)
            self.assertFalse(engine.player.is_alive)
            self.assertTrue(engine.get_rebirth_state()["pending"])
        finally:
            engine.shutdown()


if __name__ == "__main__":
    unittest.main()
