"""Лавка: одна полка вместо трёх интерфейсов покупки.

Раньше одна и та же мысль «отдать припасы и получить вещь» была рассказана
тремя способами: руководства — занятиями на сорок припасов, сырьё — кнопкой в
досье хозяйства, дорожный запас — подработкой на двадцать шесть дней.

Проверяется не наличие лавки, а то, ради чего она введена: короб поднимает
потолок один раз, запись даёт знание, мера сырья уходит из настоящего запаса
места, и у каждого места ассортимент свой.
"""

from __future__ import annotations

import unittest

from core.mecultivate import crafting, economy, shops
from core.mecultivate import prototype_content as content
from core.mecultivate.province import CURATED_SEEDS
from core.mecultivate.prototype_state import PrototypeState

REED = "reed_bay"
CITY = "rivergate_city"


def at(place_id: str, seed: str = "shop") -> PrototypeState:
    state = PrototypeState(seed=seed)
    place = next(row for row in content.PLACES if row.definition_id == place_id)
    state.x, state.y = place.x, place.y
    state.known_places.add(place_id)
    state.dismiss_notice()
    state.set_paused(False)
    state.supplies = 300
    return state


class ShelfTests(unittest.TestCase):
    def test_every_good_says_what_it_does_in_one_line(self):
        for shop in shops.SHOPS:
            for good in shop.goods:
                with self.subTest(good=good.definition_id):
                    self.assertTrue(good.name)
                    self.assertTrue(good.line)
                    self.assertLess(len(good.line), 90, good.definition_id)
                    self.assertGreater(good.price, 0)

    def test_the_shelves_of_a_shop_are_few_and_named(self):
        for shop in shops.SHOPS:
            shelves = shops.shelves(shop)
            self.assertTrue(shelves)
            self.assertLessEqual(len(shelves), 3, shop.definition_id)

    def test_places_do_not_all_sell_the_same_thing(self):
        assortment = {shop.place_id: {good.name for good in shop.goods}
                      for shop in shops.SHOPS}
        self.assertGreaterEqual(len(assortment), 3)
        self.assertNotEqual(assortment["reed_bay"], assortment["rivergate_city"])

    def test_a_recipe_on_a_shelf_points_at_a_real_recipe(self):
        for shop in shops.SHOPS:
            for good in shop.goods:
                if good.kind == shops.KIND_RECIPE:
                    self.assertIsNotNone(crafting.recipe(good.payload),
                                         good.definition_id)


class BuyingTests(unittest.TestCase):
    def test_the_shop_of_a_place_is_the_shop_of_that_place(self):
        state = at(REED)
        view = state.presentation()["shop"]

        self.assertEqual(REED, view["placeId"])
        self.assertTrue(view["goods"])
        self.assertEqual("shop_not_sold",
                         state.buy_good("mecu.good.city_seat_note").reason_code)

    def test_a_pack_is_bought_once_and_raises_what_can_be_carried(self):
        state = at(REED)
        before = state.supply_cap()
        supplies = state.supplies

        self.assertTrue(state.buy_good(shops.PACK_SMALL).ok)

        self.assertGreater(state.supply_cap(), before)
        self.assertLess(state.supplies, supplies)
        self.assertEqual("shop_already_bought",
                         state.buy_good(shops.PACK_SMALL).reason_code)

    def test_packs_stack_because_the_road_is_long(self):
        state = at(REED)
        state.buy_good(shops.PACK_SMALL)
        carried = state.supply_cap()

        city = at(CITY, "shop-city")
        city.pack_bonus = state.pack_bonus
        city.supplies = 300
        self.assertTrue(city.buy_good(shops.PACK_LARGE).ok)

        self.assertGreater(city.supply_cap(), carried)

    def test_a_note_teaches_the_recipe_and_is_refused_afterwards(self):
        state = at(REED)
        self.assertFalse(state.crafting.knows("mecu.craft.reed_salve"))

        self.assertTrue(state.buy_good("mecu.good.reed_salve_note").ok)

        self.assertTrue(state.crafting.knows("mecu.craft.reed_salve"))
        self.assertEqual("shop_already_bought",
                         state.buy_good("mecu.good.reed_salve_note").reason_code)

    def test_a_measure_of_stock_leaves_the_real_store(self):
        state = at(REED)
        before = state.economy.free_quantity(economy.HEMP_ROPE)
        carried = state.carried_units(economy.HEMP_ROPE)

        result = state.buy_good("mecu.good.reed_rope")

        if result.ok:
            self.assertGreater(state.carried_units(economy.HEMP_ROPE), carried)
            self.assertLess(state.economy.free_quantity(economy.HEMP_ROPE), before)
            self.assertTrue(state.economy.balance()["balanced"])
        else:
            self.assertEqual("shop_out_of_stock", result.reason_code)

    def test_an_empty_purse_is_refused_with_the_number(self):
        state = at(REED)
        state.supplies = 3

        result = state.buy_good(shops.PACK_SMALL)

        self.assertFalse(result.ok)
        self.assertEqual("shop_no_supplies", result.reason_code)
        self.assertIn("3", result.text)

    def test_the_road_has_no_shop(self):
        state = at(REED)
        state.x, state.y = 0.5, 0.5

        self.assertEqual({}, state.shop_view())
        self.assertEqual("shop_not_sold",
                         state.buy_good(shops.PACK_SMALL).reason_code)

    def test_the_shelf_says_what_is_already_taken(self):
        state = at(REED)
        state.buy_good(shops.PACK_SMALL)

        row = next(good for good in state.shop_view()["goods"]
                   if good["id"] == shops.PACK_SMALL)

        self.assertTrue(row["bought"])


class ReachTests(unittest.TestCase):
    def test_the_bell_is_reachable_with_earned_supplies(self):
        """Ответ на «я не могу дойти до колокола».

        Раньше ответом были короба: переход стоил больше, чем герой способен
        унести. Но настоящей причиной была скорость — уезд мерился месяцами.
        Теперь Колокол берётся заработанными припасами, а короба остаются для
        дальних переходов и запаса на месте, а не как пропуск на карту.
        """
        state = PrototypeState(CURATED_SEEDS[0], province_mode=True)
        state.dismiss_notice()
        state.set_paused(False)
        bell = next(row for row in state.map_opportunities
                    if row.definition_id == "ruined_monastery")

        price = state.estimate_supplies_to(bell.x, bell.y)

        self.assertGreater(price, 0)
        self.assertLessEqual(price, state.supply_cap())


if __name__ == "__main__":
    unittest.main()
