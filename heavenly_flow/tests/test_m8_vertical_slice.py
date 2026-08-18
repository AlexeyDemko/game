import tempfile
import unittest
from pathlib import Path

from core.engine import GameEngine
from core.save_game import GameStateCodec
from systems.enemies import ENEMY_ARCHETYPES, THREAT_LADDER
from systems.reedfall_campaign import CAMPAIGN_EVENTS, PROLOGUE_SCENES, SCRIPTURE_TRAILS
from systems.story_runtime import STORIES
from systems.tasks import TASK_TEMPLATES


PROLOGUE_CHOICES = ("save_slate", "warn_lines", "continue", "method.five_elements.fragmented")


class M8VerticalSlice(unittest.TestCase):
    def setUp(self):
        self.engine = GameEngine()
        self.assertTrue(self.engine.initialize(seed="m8-reedfall", selected_bonuses=[], db_path=":memory:"))

    def tearDown(self):
        self.engine.shutdown()

    def finish_prologue(self):
        for choice in PROLOGUE_CHOICES:
            self.assertTrue(self.engine.respond_to_prologue(choice)[0])

    def test_authored_content_ceiling_is_exact_and_finite(self):
        world = self.engine.world
        self.assertEqual(1, len(world.regions))
        self.assertEqual(7, len(world.places))
        self.assertEqual(9, len(world.routes))
        self.assertEqual(10, len(world.npcs))
        self.assertEqual(12, len(TASK_TEMPLATES))
        self.assertEqual(24, len(CAMPAIGN_EVENTS))
        self.assertEqual(6, len(ENEMY_ARCHETYPES))
        self.assertEqual(list(range(6)), [row.tier for row in THREAT_LADDER])
        self.assertEqual(3, sum(row.tier == "damaged" for row in SCRIPTURE_TRAILS))
        self.assertEqual(3, sum(row.tier in {"mortal", "spirit"} for row in SCRIPTURE_TRAILS))
        self.assertEqual(2, sum(row.tier == "high_trail" for row in SCRIPTURE_TRAILS))
        self.assertLessEqual(sum(len(row.beats) for row in STORIES.values()) + len(PROLOGUE_SCENES), 42)

    def test_initial_map_knows_two_places_and_one_real_route(self):
        world = self.engine.world
        self.assertEqual(
            {"place.reedbank_hamlet", "place.jadebridge_city"},
            {row.definition_id for row in world.places if row.discovered},
        )
        known_routes = [row for row in world.routes if row.discovered]
        self.assertEqual(["route.reedbank_jadebridge"], [row.route_id for row in known_routes])
        destination = world.get_place_by_definition("place.jadebridge_city")
        success, _ = self.engine.travel_player_to_place(destination.id)
        self.assertTrue(success)
        self.assertEqual(["route.reedbank_jadebridge"], self.engine._player_travel["route_ids"])
        self.assertEqual(22, self.engine.travel_status()["hoursRemaining"])

    def test_prologue_writes_world_fact_and_unlocks_damaged_method(self):
        self.assertTrue(self.engine.time_system.is_paused)
        self.assertIn("campaign:prologue", self.engine._pause_tokens)
        dao_before = self.engine.player.dao_points
        self.finish_prologue()
        campaign = self.engine.reedfall_campaign
        self.assertEqual("complete", campaign.prologue_status)
        self.assertEqual(dao_before, self.engine.player.dao_points)
        self.assertGreaterEqual(campaign.preparation["ley_knowledge"], 1)
        self.assertEqual("method.five_elements.fragmented", self.engine.player.cultivation_method.definition_id)
        self.assertEqual("Disgraced", self.engine.player.cultivation_method.grade)
        self.assertTrue(self.engine.player.feature_unlocks["session_planner"])
        self.assertFalse(self.engine.player.feature_unlocks["nav_fates"])

    def test_task_reveals_route_and_resolution_changes_province(self):
        self.finish_prologue()
        quest = self.engine.get_available_quest(self.engine.current_place.id)
        self.assertEqual("task.reedbank.broken_gate", quest["id"])
        self.assertTrue(self.engine.accept_place_quest(quest["id"])[0])
        target = self.engine.get_place(quest["target_place_id"])
        self.assertTrue(target.discovered)
        self.assertTrue(self.engine.world.route_plan(self.engine.current_place.id, target.id, discovered_only=True))
        self.assertTrue(self.engine.travel_player_to_place(target.id)[0])
        arrival = self.engine._player_travel["arrive_tick"]
        self.engine._advance_player_travel(arrival)
        self.assertTrue(self.engine.resolve_place_quest(quest["id"], "rescue")[0])
        self.assertTrue(target.province_state.startswith("altered_by_"))
        self.assertTrue(self.engine.player.feature_unlocks["nav_fates"])

    def test_realm_changes_travel_time_but_not_world_route_or_enemy(self):
        self.finish_prologue()
        destination = self.engine.world.get_place_by_definition("place.jadebridge_city")
        population = self.engine.world.get_place_by_definition("place.siltwood_marsh").enemy_populations[0]
        before = self.engine._beast_combatant(population["definition_id"], population["population_id"])
        self.assertTrue(self.engine.travel_player_to_place(destination.id)[0])
        mortal_hours = self.engine._player_travel["arrive_tick"] - self.engine._player_travel["depart_tick"]
        self.engine._player_travel = None
        self.engine.player.cultivation.stage = 4
        self.assertTrue(self.engine.travel_player_to_place(destination.id)[0])
        high_hours = self.engine._player_travel["arrive_tick"] - self.engine._player_travel["depart_tick"]
        after = self.engine._beast_combatant(population["definition_id"], population["population_id"])
        self.assertLess(high_hours, mortal_hours)
        self.assertEqual(before.prepared_power, after.prepared_power)
        self.assertEqual(before.max_hp, after.max_hp)

    def test_regional_climax_transforms_all_seven_places(self):
        self.finish_prologue()
        campaign = self.engine.reedfall_campaign
        campaign.climax_status = "available"
        success, _ = self.engine.resolve_regional_climax("civic", "redirect")
        self.assertTrue(success)
        self.assertEqual("civic", campaign.climax_outcome)
        self.assertEqual(7, len(campaign.place_states))
        self.assertEqual("public_array", self.engine.world.get_place_by_definition("place.drowned_observatory").province_state)
        self.assertEqual("worker_run", self.engine.world.get_place_by_definition("place.hollow_iron_quarry").province_state)

    def test_borrowed_breath_death_has_causal_epitaph(self):
        self.finish_prologue()
        condition = next(row for row in self.engine.player.cultivation.conditions if row["definition_id"] == "condition.borrowed_breath")
        condition["daysRemaining"] = 0
        self.engine.reedfall_campaign.tick(24, self.engine)
        pending = self.engine.get_rebirth_state()
        self.assertTrue(pending["pending"])
        summary = pending["summary"]
        self.assertIn("Borrowed Breath", summary["epitaph"])
        self.assertTrue(summary["causalChain"])
        self.assertIn("placeChanges", summary)

    def test_first_rebirth_skips_years_and_places_legacy_in_world(self):
        self.finish_prologue()
        technique = self.engine.player.techniques[0]
        remembered_task = self.engine.task_system.tasks[0]
        remembered_task["state"] = "failed"
        remembered_task["resolution"] = "ignored_in_first_life"
        self.assertTrue(self.engine.debug_kill_player()[0])
        success, _ = self.engine.complete_rebirth(technique_id=technique.technique_id)
        self.assertTrue(success)
        report = self.engine.reedfall_campaign.second_life_report
        self.assertGreaterEqual(report["years"], 6)
        self.assertLessEqual(report["years"], 12)
        self.assertGreaterEqual(len(report["changes"]), 5)
        claim = self.engine.reedfall_campaign.legacy_claims[-1]
        self.assertEqual("discoverable", claim["status"])
        self.assertFalse(claim["automaticallyOwned"])
        self.assertEqual("failed", self.engine.task_system.tasks[0]["state"])
        self.assertEqual("ignored_in_first_life", self.engine.task_system.tasks[0]["resolution"])
        self.assertFalse(any(row.name == technique.name and row.origin.startswith("A remembered") for row in self.engine.player.techniques))

    def test_campaign_aggregate_round_trips(self):
        with tempfile.TemporaryDirectory() as folder:
            path = str(Path(folder) / "m8.db")
            first = GameEngine()
            self.assertTrue(first.initialize(seed="m8-save", selected_bonuses=[], db_path=path))
            try:
                first.respond_to_prologue("save_herbalist")
                first.respond_to_prologue("name_dead")
                before = GameStateCodec.state_hash(GameStateCodec.snapshot(first))
                self.assertTrue(first.save_game("m8")[0])
            finally:
                first.shutdown()
            loaded = GameEngine()
            self.assertTrue(loaded.initialize_from_save("m8", path))
            try:
                self.assertEqual(before, GameStateCodec.state_hash(GameStateCodec.snapshot(loaded)))
                self.assertEqual(["save_herbalist", "name_dead"], loaded.reedfall_campaign.prologue_facts)
                self.assertTrue(loaded.get_pending_prologue())
            finally:
                loaded.shutdown()


if __name__ == "__main__":
    unittest.main()
