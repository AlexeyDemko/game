import unittest

from core.engine import GameEngine
from systems.crafting import RECIPE_DEFINITIONS, validate_recipes
from systems.economy import RESOURCE_DEFINITIONS
from systems.tasks import TASK_TEMPLATES


class M4ContentContracts(unittest.TestCase):
    def test_exact_slice_content_and_every_critical_resource_has_three_routes(self):
        self.assertEqual(18, len(RESOURCE_DEFINITIONS))
        self.assertEqual(12, len(RECIPE_DEFINITIONS))
        self.assertEqual(12, len(TASK_TEMPLATES))
        self.assertEqual([], validate_recipes(set(RESOURCE_DEFINITIONS)))
        critical = [row for row in RESOURCE_DEFINITIONS.values() if row.critical]
        self.assertEqual(3, len(critical))
        self.assertTrue(all(len(row.routes) >= 3 for row in critical))


class EconomyAndTaskIntegration(unittest.TestCase):
    def setUp(self):
        self.engine = GameEngine()
        self.assertTrue(self.engine.initialize(seed="m4-economy", selected_bonuses=[], db_path=":memory:"))

    def tearDown(self):
        self.engine.shutdown()

    def _stand_at(self, place_id):
        self.engine.player.current_place_id = place_id
        self.engine.player.region_id = self.engine.get_place(place_id).region_id

    def _finish_travel(self):
        arrival = self.engine._player_travel["arrive_tick"]
        self.engine.time_system._current_tick = arrival
        self.engine._advance_player_travel(arrival)

    def test_market_transfers_one_existing_lot_and_never_sells_absent_stock(self):
        market_id = self.engine.economy_system.market_place_ids[0]
        stock = next(row for row in self.engine.get_shop_stock(market_id) if row["available"])
        before = stock["quantity"]
        self._stand_at(market_id)
        self.engine._add_spirit_stones(50)
        success, _message = self.engine.buy_shop_item(market_id, stock["key"])
        self.assertTrue(success)
        after = next(row for row in self.engine.get_shop_stock(market_id) if row["key"] == stock["key"])["quantity"]
        self.assertEqual(before - 1, after)
        item = next(row for row in self.engine.player.inventory if row.metadata.get("lotIds"))
        self.assertTrue(item.metadata.get("lotIds"))

        # Exhaust the remaining seller-owned stock. A further purchase cannot
        # fabricate a factory item even though get_item_by_name still exists.
        while any(row["key"] == stock["key"] and row["available"] for row in self.engine.get_shop_stock(market_id)):
            self.assertTrue(self.engine.buy_shop_item(market_id, stock["key"])[0])
        denied, message = self.engine.buy_shop_item(market_id, stock["key"])
        self.assertFalse(denied)
        self.assertIn("stock", message.lower())

    def test_task_acceptance_reserves_reward_and_arrival_requires_a_decision(self):
        giver_id = self.engine.current_place.id
        task = self.engine.get_available_quest(giver_id)
        self.assertIsNotNone(task)
        before_free = self.engine.economy_system.free_quantity(task["reward_resource_id"])
        self.assertTrue(self.engine.accept_place_quest(task["id"])[0])
        self.assertEqual(task["reward_quantity"], self.engine.economy_system.reserved_quantity(task["reservation_id"]))
        self.assertEqual(before_free - task["reward_quantity"], self.engine.economy_system.free_quantity(task["reward_resource_id"]))

        self.assertTrue(self.engine.travel_player_to_place(task["target_place_id"])[0])
        self._finish_travel()
        active = self.engine.player.active_quests[0]
        self.assertEqual("decision", active["state"])
        producer = self.engine.economy_system.producer_for(active["reward_resource_id"])
        condition_before = producer.condition
        self.assertTrue(self.engine.resolve_place_quest(active["id"], active["approaches"][0]["id"])[0])
        self.assertGreater(producer.condition, condition_before)

        self.assertTrue(self.engine.travel_player_to_place(giver_id)[0])
        self._finish_travel()
        self.assertTrue(self.engine.claim_place_quest(active["id"])[0])
        self.assertEqual([], self.engine.player.active_quests)
        self.assertEqual(0, self.engine.economy_system.reserved_quantity(task["reservation_id"]))

    def test_each_critical_resource_has_a_working_non_market_source_action(self):
        risky_route = {
            "resource.moon_dew": "night_harvest",
            "resource.five_color_essence": "ruin_salvage",
            "resource.refined_iron_sand": "tailings_gather",
        }
        for resource_id, route_id in risky_route.items():
            producer = self.engine.economy_system.producer_for(resource_id)
            self._stand_at(producer.place_id)
            before = producer.produced_total
            success, message = self.engine.acquire_resource_route(producer.place_id, resource_id, route_id)
            self.assertTrue(success, message)
            self.assertEqual(before + 1, producer.produced_total)
            item_key = RESOURCE_DEFINITIONS[resource_id].item_key
            item_name = {
                "five_color_essence": "Five-Color Essence",
                "moon_dew": "Moon Dew",
                "refined_iron_sand": "Refined Iron Sand",
            }[item_key]
            self.assertTrue(self.engine.player.inventory.get_item(item_name).metadata.get("lotIds"))

    def test_ninety_day_economy_has_shortage_and_recovery_without_negative_stock(self):
        economy = self.engine.economy_system
        produced_before = sum(row.produced_total for row in economy.producers.values())
        for day in range(1, 91):
            economy.update_day(day * 24)
        produced_after = sum(row.produced_total for row in economy.producers.values())
        self.assertGreater(produced_after, produced_before)
        self.assertTrue(economy.shortages)
        self.assertTrue(all(lot.quantity > 0 and lot.reserved_quantity <= lot.quantity for lot in economy.lots))
        self.assertTrue(all(producer.condition > 0 and producer.next_tick > 90 * 24 for producer in economy.producers.values()))
        for definition in RESOURCE_DEFINITIONS.values():
            if definition.resource_class == "currency":
                continue
            self.assertIsNotNone(economy.producer_for(definition.definition_id))
            self.assertGreaterEqual(len(economy.acquisition_routes(definition.definition_id)), 3)


class ProgressionCorrections(unittest.TestCase):
    def test_beggar_start_rare_omen_and_no_bulk_background_mastery(self):
        engine = GameEngine()
        try:
            self.assertTrue(engine.initialize(seed="m4-start", selected_bonuses=[], db_path=":memory:"))
            self.assertEqual(1, len(engine.player.techniques))
            self.assertGreaterEqual(engine.gacha_system.next_available_tick - engine.current_tick, 10 * 24)
            technique = engine.player.techniques[0]
            xp_before = technique.mastery_xp
            engine.player.cultivate_tick(current_tick=1)
            self.assertLess(technique.mastery_xp - xp_before, 0.1)
            self.assertEqual(1, engine._calculate_dao_earned(engine.player))
        finally:
            engine.shutdown()


if __name__ == "__main__":
    unittest.main()
