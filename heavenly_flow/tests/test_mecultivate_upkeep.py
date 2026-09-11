"""Содержание: герой ест каждый день.

Раньше припасы уходили только в дороге — один на двенадцать дней. За жизнь
можно было заработать вчетверо больше, чем в игре вообще было на что
потратить, и работа была не решением, а формальностью.

Здесь проверяется не наличие расхода, а то, ради чего он введён:

* день жизни стоит припасов **везде**, а не только на дороге;
* дорога дороже, и удешевляет её знание пути, а не сытость;
* пустой мешок — это голод, а голод берёт своё **сроком**, не припасами;
* у застрявшего всегда есть чем себя накормить;
* самая дешёвая работа — ровно выживание, каждая следующая даёт свободные дни.
"""

from __future__ import annotations

import unittest

from core.mecultivate import buildings, jobs, shops
from core.mecultivate import prototype_content as content
from core.mecultivate.province import CURATED_SEEDS
from core.mecultivate.prototype_state import (SUPPLY_CAP, TIME_SCALES,
                                              PrototypeState)

REED = "reed_bay"


def clear(state: PrototypeState) -> None:
    state.dismiss_notice()
    state.set_paused(False)


def run(state: PrototypeState, days: float) -> None:
    spent = 0.0
    guard = 0
    while spent < days and guard < 8000:
        if state.paused:
            clear(state)
        else:
            state.advance(1.0)
            spent += 1.0
        guard += 1
    assert guard < 8000


class PriceOfADayTests(unittest.TestCase):
    def test_a_day_costs_supplies_wherever_the_hero_stands(self):
        state = PrototypeState("upkeep-still")
        clear(state)
        state.supplies = 60

        run(state, 25.0)

        self.assertLess(state.supplies, 60)
        self.assertAlmostEqual(25 * content.UPKEEP_PER_DAY,
                               60 - state.supplies, delta=1.5)

    def test_the_road_costs_more_than_the_roof(self):
        state = PrototypeState("upkeep-road")
        self.assertGreater(state.road_upkeep_per_day(), content.UPKEEP_PER_DAY)

    def test_the_road_is_made_cheaper_by_knowing_it_and_not_by_eating_less(self):
        state = PrototypeState(CURATED_SEEDS[2], province_mode=True)
        plain = state.road_upkeep_per_day()
        home = state.upkeep_per_day()

        state.activity_mastery_xp["fordcraft"] = 400

        self.assertLess(state.road_upkeep_per_day(), plain)
        self.assertEqual(home, state.upkeep_per_day())

    def test_the_fraction_is_kept_and_never_becomes_a_debt(self):
        state = PrototypeState("upkeep-fraction")
        clear(state)
        state.supplies = 40
        run(state, 4.0)
        self.assertGreater(state.upkeep_owed, 0.0)
        self.assertLess(state.upkeep_owed, 1.0)

        # Неоплаченный день не догоняет героя позже: он превращается в голод.
        state.supplies = 0
        run(state, 6.0)
        state.supplies = 40
        before = state.supplies
        run(state, 1.0)
        self.assertGreaterEqual(state.supplies, before - 1)

    def test_a_scenario_may_declare_that_it_is_not_about_food(self):
        state = PrototypeState("upkeep-none", upkeep_per_day=0.0)
        clear(state)
        state.supplies = 3

        run(state, 60.0)

        self.assertEqual(3, state.supplies)
        self.assertEqual(0.0, state.hungry_days_total)


class SpeedTests(unittest.TestCase):
    """Ускорение — средство проверки. Мир от него меняться не должен."""

    def test_the_scale_multiplies_seconds_and_nothing_else(self):
        slow = PrototypeState("speed-slow")
        clear(slow)
        run(slow, 30.0)

        fast = PrototypeState("speed-fast")
        clear(fast)
        fast.set_time_scale(10.0)
        run(fast, 3.0)

        self.assertAlmostEqual(slow.day, fast.day, places=6)

    def test_the_same_seed_gives_the_same_world_at_any_speed(self):
        """Одинаковые игровые дни дают одинаковый мир на любой скорости.

        Мерить это реальными секундами нельзя, и раньше проверка держалась
        только на том, что герой за тридцать дней никуда не доходил. Прибытие
        останавливает мир и гасит неизрасходованный остаток пачки: на ×3 такая
        пачка крупнее, поэтому одна и та же реальная секунда покупает разное
        число дней. Сравниваются прожитые дни — величина, которую игрок и
        видит.
        """
        def play(scale: float, days: float) -> dict:
            state = PrototypeState("speed-same", upkeep_per_day=0.0)
            clear(state)
            state.set_time_scale(scale)
            state.set_destination(0.500, 0.580)
            guard = 0
            while state.day < days - 1e-9 and guard < 4000:
                if state.paused:
                    clear(state)
                else:
                    state.advance(min(1.0, (days - state.day) / scale))
                guard += 1
            return state.snapshot()

        self.assertEqual(play(1.0, 30.0), play(3.0, 30.0))
        self.assertEqual(play(1.0, 30.0), play(10.0, 30.0))

    def test_only_declared_speeds_are_accepted(self):
        state = PrototypeState("speed-clamp")

        state.set_time_scale(7.0)

        self.assertIn(state.time_scale, TIME_SCALES)
        self.assertEqual(10.0, state.time_scale)


class HungerTests(unittest.TestCase):
    def test_an_empty_pack_burns_the_day_twice(self):
        state = PrototypeState("upkeep-hunger")
        clear(state)
        state.supplies = 0
        age = state.age_days
        day = state.day

        run(state, 10.0)

        self.assertGreater(state.hungry_days_total, 0)
        # Срок уходит быстрее календаря: голодный день не даёт ничего взамен.
        self.assertGreater(state.age_days - age, state.day - day)

    def test_hunger_says_so_once_and_stops_the_road(self):
        state = PrototypeState("upkeep-stop")
        clear(state)
        state.supplies = 1
        self.assertTrue(state.set_route(((0.90, 0.10),)))

        for _ in range(30):
            state.advance(1.0)
            if not state.moving:
                break

        self.assertFalse(state.moving)
        self.assertEqual("travel", (state.notice or {})["kind"])
        self.assertIn("кончил", (state.notice or {})["title"].lower())

    def test_hunger_ends_the_moment_there_is_food(self):
        state = PrototypeState("upkeep-fed-again")
        clear(state)
        state.supplies = 0
        run(state, 5.0)
        self.assertGreater(state.hungry_days_total, 0)

        state.supplies = 40
        run(state, 5.0)

        self.assertEqual(0.0, state.hungry_days)
        self.assertLess(state.supplies, 40)

    def test_gathering_feeds_itself_and_never_starves_the_hero(self):
        """Последняя опора застрявшего обязана работать при пустом мешке."""
        state = PrototypeState("upkeep-forage")
        clear(state)
        state.supplies = 0
        self.assertTrue(state.start_activity("forage_roadside"))

        guard = 0
        while state.activity is not None and guard < 400:
            clear(state)
            state.advance(1.0)
            guard += 1

        self.assertEqual(0.0, state.hungry_days_total)
        self.assertGreater(state.supplies, 0)


class LivelihoodTests(unittest.TestCase):
    """Балансный гейт: ради чего вообще стоять на доске работ."""

    def test_the_cheapest_work_is_exactly_survival(self):
        nets = jobs.job("reed_job_nets")
        self.assertGreater(nets.supplies_per_day, content.UPKEEP_PER_DAY)
        self.assertLess(nets.supplies_per_day, content.UPKEEP_PER_DAY * 1.5)

    def test_every_step_of_the_ladder_buys_more_free_days(self):
        chain = jobs.jobs_at(REED)
        surplus = [row.supplies_per_day - content.UPKEEP_PER_DAY for row in chain]
        self.assertEqual(surplus, sorted(surplus))
        # Последняя ступень должна оплачивать заметно больше одного своего дня.
        self.assertGreater(surplus[-1], content.UPKEEP_PER_DAY * 8)

    def test_standing_on_the_board_actually_outruns_the_upkeep(self):
        state = PrototypeState(CURATED_SEEDS[0], province_mode=True)
        clear(state)
        state.supplies = 20
        self.assertTrue(state.start_job("reed_job_nets").ok)

        run(state, 120.0)

        self.assertEqual(0.0, state.hungry_days_total)
        self.assertGreaterEqual(state.supplies, 20)

    def test_the_far_edge_costs_real_work_but_not_a_whole_life(self):
        """Дальний край — расход, а не запрет.

        Прежде переход через уезд стоил дороже, чем герой вообще способен
        унести: карта мерилась месяцами, и «дойти» означало «отработать
        сезон». Живой прогон назвал это неиграбельным, и замер подтвердил —
        ближайшее поселение лежало в 66 днях. Теперь дальний край стоит
        заметных припасов, но берётся работой, а не подготовкой всей жизни.
        """
        state = PrototypeState(CURATED_SEEDS[0], province_mode=True)
        clear(state)
        far = max((row for row in state.map_places),
                  key=lambda row: (row.x - state.x) ** 2 + (row.y - state.y) ** 2)

        price = state.estimate_supplies_to(far.x, far.y)

        self.assertGreater(price, state.supplies)
        self.assertLessEqual(price, state.supply_cap())

    def test_a_near_place_is_reachable_from_the_first_day(self):
        """Ближний сосед не должен требовать подготовки всей жизни."""
        state = PrototypeState(CURATED_SEEDS[0], province_mode=True)
        clear(state)
        near = min((row for row in state.map_places
                    if (row.x, row.y) != (state.x, state.y)),
                   key=lambda row: (row.x - state.x) ** 2 + (row.y - state.y) ** 2)

        self.assertLessEqual(state.estimate_supplies_to(near.x, near.y),
                             state.supply_cap())

    def test_the_ladder_is_what_buys_the_road(self):
        """Каждая ступень должна заметно сокращать срок сборов в дорогу."""
        journey = 400
        saved = []
        for row in jobs.jobs_at(REED):
            surplus = row.supplies_per_day - content.UPKEEP_PER_DAY
            self.assertGreater(surplus, 0, row.definition_id)
            saved.append(journey / surplus)

        self.assertEqual(saved, sorted(saved, reverse=True))
        # На нижней ступени дорога не собирается за жизнь — за этим и лезут выше.
        self.assertGreater(saved[0], 2190)
        # На верхней — меньше двух месяцев работы.
        self.assertLess(saved[-1], 60)

    def test_a_job_is_a_trade_and_not_an_address(self):
        """Дом и должность — разные вещи и не могут называться одинаково.

        «Засолочные сараи» были и домом, куда пускают сразу, и работой, на
        которую берут с десятого уровня. Игрок читал это как противоречие и
        был прав.
        """
        houses = {row.name for row in buildings.BUILDINGS}
        for row in jobs.JOBS:
            self.assertNotIn(row.name, houses, row.definition_id)

    def test_a_route_is_priced_by_the_cost_of_a_road_day(self):
        state = PrototypeState("upkeep-route")
        clear(state)
        plan = state.estimate_route(((0.90, 0.10),))

        self.assertGreater(plan["days"], 0)
        # Дни в смете округлены для показа, припасы считаются по неокруглённым:
        # расхождение не может превышать стоимость одного дорожного дня.
        self.assertAlmostEqual(plan["days"] * state.road_upkeep_per_day(),
                               plan["supplies"],
                               delta=state.road_upkeep_per_day() + 0.01)
        self.assertEqual(plan["supplies"] <= state.supplies,
                         plan["suppliesEnough"])


if __name__ == "__main__":
    unittest.main()
