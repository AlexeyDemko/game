import unittest

from core.engine import GameEngine


class WorldPlaceTests(unittest.TestCase):
    def setUp(self):
        self.engine = GameEngine()
        self.assertTrue(self.engine.initialize(seed="place-system", selected_bonuses=[], db_path=":memory:"))

    def tearDown(self):
        self.engine.shutdown()

    def finish_travel(self):
        arrival = self.engine._player_travel["arrive_tick"]
        self.engine.time_system._current_tick = arrival
        self.engine._advance_player_travel(arrival)

    def test_world_contains_playable_place_types(self):
        kinds = {place.kind for place in self.engine.world.places}
        self.assertTrue({"settlement", "danger", "sect"}.issubset(kinds))
        self.assertIsNotNone(self.engine.current_place)

    def test_travel_takes_time_and_depends_on_a_destination(self):
        target = next(place for place in self.engine.world.places if place.region_id == self.engine.player.region_id and place.kind == "danger")
        target.discovered = True

        success, _ = self.engine.travel_player_to_place(target.id)

        self.assertTrue(success)
        self.assertTrue(self.engine.travel_status()["active"])
        self.assertGreaterEqual(self.engine.travel_status()["hoursRemaining"], 8)
        self.finish_travel()
        self.assertEqual(target.id, self.engine.player.current_place_id)

    def test_shop_resource_can_refine_primary_method(self):
        method = self.engine.player.cultivation_method
        key_by_name = {
            "Five-Color Essence": "five_color_essence",
            "Moon Dew": "moon_dew",
            "Refined Iron Sand": "refined_iron_sand",
        }

        wanted = key_by_name[method.resource_name]
        market_id = next(
            place_id for place_id in self.engine.economy_system.market_place_ids
            if any(row["key"] == wanted and row["available"] for row in self.engine.get_shop_stock(place_id))
        )
        self.engine.player.current_place_id = market_id
        self.engine.player.region_id = self.engine.get_place(market_id).region_id
        self.engine._add_spirit_stones(20)
        bought, _ = self.engine.buy_shop_item(market_id, wanted)
        refined, _ = self.engine.refine_player_cultivation_method()

        self.assertTrue(bought)
        self.assertTrue(refined)
        self.assertEqual(1, method.refinements)

    def test_local_quest_requires_outbound_and_return_journeys(self):
        giver = self.engine.current_place
        quest = self.engine.get_available_quest(giver.id)
        self.assertIsNotNone(quest)
        self.assertTrue(self.engine.accept_place_quest(quest["id"])[0])

        self.assertTrue(self.engine.travel_player_to_place(quest["target_place_id"])[0])
        self.finish_travel()
        self.assertEqual("decision", self.engine.player.active_quests[0]["state"])
        approach = self.engine.player.active_quests[0]["approaches"][0]["id"]
        self.assertTrue(self.engine.resolve_place_quest(quest["id"], approach)[0])
        self.assertEqual("return", self.engine.player.active_quests[0]["state"])

        self.assertTrue(self.engine.travel_player_to_place(giver.id)[0])
        self.finish_travel()
        claimed, _ = self.engine.claim_place_quest(quest["id"])
        self.assertTrue(claimed)
        self.assertEqual([], self.engine.player.active_quests)


if __name__ == "__main__":
    unittest.main()
