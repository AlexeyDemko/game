"""ECON-1: маленькое живое хозяйство трёх мест.

Проверяется не наличие полей, а то, что запас ведёт себя как запас: мера не
появляется и не пропадает, занятое нельзя отдать дважды, доля за работу уходит
из настоящего лота, отношение решает цену и доступ, а дефицит кончается сам.

Отдельно проверяется граница знания: герой видит хозяйство только там, где
стоит, и узнаёт сроки только там, где работал.
"""

from __future__ import annotations

import json
import unittest

from core.mecultivate import economy
from core.mecultivate import factions
from core.mecultivate import prototype_content as content
from core.mecultivate import situations
from core.mecultivate.prototype_state import PrototypeState

REED = "reed_bay"
QUARRY = "grey_quarry"
CITY = "rivergate_city"
SHARE_ACTIVITY = "reed_night_catch"


def clear(state: PrototypeState) -> None:
    if state.blocked_by_event():
        notice = state.notice or {}
        if notice.get("kind") == "situation":
            definition = situations.situation(notice["situationId"])
            state.resolve_decision(situations.fallback_choice(definition).choice_id)
        elif notice.get("choices"):
            state.resolve_decision(notice["choices"][0]["id"])
    state.dismiss_notice()
    state.set_paused(False)


def place_hero(state: PrototypeState, place_id: str) -> None:
    place = next(row for row in content.PLACES if row.definition_id == place_id)
    state.x, state.y = place.x, place.y
    state.known_places.add(place_id)


def at(place_id: str, seed: str = "econ") -> PrototypeState:
    state = PrototypeState(seed=seed)
    clear(state)
    place_hero(state, place_id)
    return state


def run_days(state: PrototypeState, days: int) -> PrototypeState:
    for _ in range(days):
        clear(state)
        if state.expired or state.ending:
            break
        state.advance(1.0)
    clear(state)
    return state


def finish(state: PrototypeState, activity_id: str, guard: int = 4000) -> bool:
    if not state.start_activity(activity_id):
        return False
    steps = 0
    while state.activity is not None and steps < guard:
        clear(state)
        state.advance(1.0)
        steps += 1
    clear(state)
    return True


class DefinitionTests(unittest.TestCase):
    def test_the_slice_stays_small(self):
        """Три ресурса — это потолок среза, а не начальная точка роста."""
        self.assertEqual(len(economy.RESOURCES), 3)
        self.assertGreaterEqual(len(economy.PRODUCERS), 2)
        self.assertGreaterEqual(len(economy.CONSUMERS), 1)
        self.assertGreaterEqual(len(economy.ROUTES), 1)

    def test_every_definition_id_is_stable_and_unique(self):
        rows = ([row.definition_id for row in economy.RESOURCES]
                + [row.definition_id for row in economy.PRODUCERS]
                + [row.definition_id for row in economy.CONSUMERS]
                + [row.definition_id for row in economy.ROUTES])
        self.assertEqual(len(rows), len(set(rows)))
        for row in rows:
            with self.subTest(definition=row):
                self.assertTrue(row.startswith("mecu."))
                self.assertEqual(row, row.lower())

    def test_every_place_and_faction_exists(self):
        places = {row.definition_id for row in content.PLACES}
        for definition in economy.PRODUCERS:
            with self.subTest(producer=definition.definition_id):
                self.assertIn(definition.place_id, places)
                self.assertIn(definition.resource_id,
                              {row.definition_id for row in economy.RESOURCES})
                if definition.owner_id:
                    self.assertIsNotNone(factions.faction(definition.owner_id))
                if definition.needs_id:
                    self.assertIsNotNone(economy.resource(definition.needs_id))
        for definition in economy.CONSUMERS:
            with self.subTest(consumer=definition.definition_id):
                self.assertIn(definition.place_id, places)
        for definition in economy.ROUTES:
            with self.subTest(route=definition.definition_id):
                self.assertIn(definition.from_place_id, places)
                self.assertIn(definition.to_place_id, places)
                self.assertNotEqual(definition.from_place_id, definition.to_place_id)

    def test_every_resource_names_its_own_shortage_and_way_round(self):
        for row in economy.RESOURCES:
            with self.subTest(resource=row.definition_id):
                self.assertTrue(row.shortage_note.strip())
                self.assertTrue(row.alternative.strip())
                self.assertGreater(row.base_value, 0)
                self.assertGreater(row.supplies_per_unit, 0)

    def test_the_share_activity_exists_in_the_world(self):
        for activity_id, producer_id in economy.ACTIVITY_SHARE.items():
            with self.subTest(activity=activity_id):
                self.assertTrue(any(row.definition_id == activity_id
                                    for row in content.ACTIVITIES))
                self.assertIsNotNone(economy.producer(producer_id))

    def test_no_new_currency_was_introduced(self):
        """Припасы остаются общей мерой расходов."""
        for row in economy.RESOURCES:
            with self.subTest(resource=row.definition_id):
                self.assertNotIn("валют", row.summary.lower())
        self.assertTrue(all(hasattr(row, "supplies_per_unit") for row in economy.RESOURCES))


class WordingTests(unittest.TestCase):
    """Найдено живым прогоном: «свободно 8 связка» и «Спрашивают больше, чем лежит»."""

    def test_a_measure_agrees_with_its_number(self):
        rows = {
            economy.SALT_FISH: {1: "связка", 2: "связки", 5: "связок",
                                0: "связок", 11: "связок", 21: "связка"},
            economy.CUT_STONE: {1: "плита", 3: "плиты", 8: "плит"},
            economy.HEMP_ROPE: {1: "моток", 4: "мотка", 7: "мотков"},
        }
        for resource_id, cases in rows.items():
            row = economy.resource(resource_id)
            for count, word in cases.items():
                with self.subTest(resource=resource_id, count=count):
                    self.assertEqual(economy.unit_word(row, count), word)

    def test_every_resource_declares_all_four_forms(self):
        for row in economy.RESOURCES:
            with self.subTest(resource=row.definition_id):
                for form in (row.unit, row.unit_few, row.unit_many, row.unit_acc):
                    self.assertTrue(form.strip())

    def test_the_card_hands_the_ready_wording_to_the_interface(self):
        """Интерфейс не должен склеивать число с именительным падежом сам."""
        state = at(REED, "wording")
        for row in state.economy_view()["rows"]:
            with self.subTest(resource=row["resourceId"]):
                self.assertIn("freeLabel", row)
                self.assertIn("reservedLabel", row)
                self.assertIn("unitAcc", row)
                self.assertTrue(row["freeLabel"].split(" ", 1)[1].strip())

    def test_a_price_reason_is_a_short_human_phrase(self):
        """Причина цены — реплика торговца, а не строка отчёта."""
        state = at(REED, "reasons")
        seen = 0
        for row in state.economy_view()["rows"]:
            for reason in row["priceReasons"]:
                seen += 1
                with self.subTest(reason=reason["key"]):
                    self.assertLessEqual(len(reason["text"]), 24)
                    self.assertEqual(reason["text"], reason["text"].lower())
                    self.assertNotIn(",", reason["text"])
        self.assertGreater(seen, 0)


class LedgerTests(unittest.TestCase):
    def setUp(self):
        self.ledger = economy.EconomyLedger()
        self.ledger.initialize(0.0)

    def test_the_world_starts_with_stock_that_was_already_worked(self):
        for definition in economy.PRODUCERS:
            with self.subTest(producer=definition.definition_id):
                free, _ = self.ledger.stock_at(definition.place_id, definition.resource_id)
                self.assertEqual(free, definition.start_stock)

    def test_a_lot_carries_its_whole_story(self):
        lot = self.ledger.lots[0]
        for field in ("lot_id", "resource_id", "quantity", "quality",
                      "origin_place_id", "producer_id", "owner_id", "created_day"):
            self.assertTrue(hasattr(lot, field))
        self.assertTrue(lot.history)
        self.assertEqual(lot.history[0]["kind"], "produced")

    def test_reservation_never_hands_out_the_same_unit_twice(self):
        free_before, _ = self.ledger.stock_at(REED, economy.SALT_FISH)
        taken = self.ledger.reserve(economy.SALT_FISH, REED, free_before, "first")
        self.assertEqual(taken, free_before)
        again = self.ledger.reserve(economy.SALT_FISH, REED, 3, "second")
        self.assertEqual(again, 0)
        free_now, reserved = self.ledger.stock_at(REED, economy.SALT_FISH)
        self.assertEqual(free_now, 0)
        self.assertEqual(reserved, free_before)

    def test_releasing_a_reservation_gives_the_stock_back(self):
        self.ledger.reserve(economy.SALT_FISH, REED, 4, "hold")
        self.assertEqual(self.ledger.reserved_quantity("hold"), 4)
        self.assertEqual(self.ledger.release("hold"), 4)
        self.assertEqual(self.ledger.reserved_quantity("hold"), 0)
        free, reserved = self.ledger.stock_at(REED, economy.SALT_FISH)
        self.assertEqual(reserved, 0)
        self.assertEqual(free, 8)

    def test_claiming_moves_an_existing_lot_and_writes_its_history(self):
        total_before = self.ledger.total_quantity(economy.SALT_FISH)
        self.ledger.reserve(economy.SALT_FISH, REED, 3, "order:test")
        lot = self.ledger.lots_of(economy.SALT_FISH, REED)[0]
        taken = self.ledger.claim("order:test", "hero", 5.0)
        self.assertEqual(taken, 3)
        self.assertEqual(self.ledger.total_quantity(economy.SALT_FISH), total_before - 3)
        moves = [row for row in lot.history if row["kind"] == "transferred"]
        self.assertTrue(moves)
        self.assertEqual(moves[-1]["owner"], "hero")

    def test_taking_more_than_exists_takes_only_what_exists(self):
        taken, _ = self.ledger.take_free(economy.SALT_FISH, REED, 999, "hero", 1.0, "тест")
        self.assertEqual(taken, 8)
        free, _ = self.ledger.stock_at(REED, economy.SALT_FISH)
        self.assertEqual(free, 0)
        for lot in self.ledger.lots:
            self.assertGreaterEqual(lot.quantity, 0)

    def test_carrying_and_handing_over_is_a_transfer_not_a_copy(self):
        total_before = self.ledger.total_quantity(economy.HEMP_ROPE)
        taken, quality = self.ledger.take_free(economy.HEMP_ROPE, CITY, 2, "hero",
                                               1.0, "куплено", sink="")
        self.ledger.carry(economy.HEMP_ROPE, taken, quality, CITY,
                          "mecu.prod.city_ropewalk", 1.0)
        self.assertEqual(self.ledger.total_quantity(economy.HEMP_ROPE), total_before)
        target = economy.producer("mecu.prod.reed_salting")
        moved = self.ledger.hand_over(economy.HEMP_ROPE, 2, REED, target, 2.0)
        self.assertEqual(moved, 2)
        self.assertEqual(self.ledger.total_quantity(economy.HEMP_ROPE), total_before)
        free, _ = self.ledger.stock_at(REED, economy.HEMP_ROPE)
        self.assertEqual(free, 2)

    def test_a_price_names_every_reason_it_is_not_the_base_price(self):
        definition = economy.producer("mecu.prod.reed_salting")
        quote = economy.quote(self.ledger, definition, REED, 0)
        self.assertGreater(quote["price"], 0)
        for row in quote["reasons"]:
            self.assertTrue(row["text"].strip())
            self.assertIn("key", row)

    def test_standing_lowers_the_price_for_the_trusted(self):
        definition = economy.producer("mecu.prod.reed_salting")
        plain = economy.quote(self.ledger, definition, REED, 0)["price"]
        trusted = economy.quote(self.ledger, definition, REED, factions.TRUSTED)["price"]
        self.assertLess(trusted, plain)


class DayTests(unittest.TestCase):
    def test_one_seed_gives_one_economy(self):
        first = run_days(at(REED, "replay"), 200).economy.snapshot()
        second = run_days(at(REED, "replay"), 200).economy.snapshot()
        self.assertEqual(json.dumps(first, ensure_ascii=False),
                         json.dumps(second, ensure_ascii=False))

    def test_different_seeds_may_differ(self):
        rows = {json.dumps(run_days(at(REED, f"s{index}"), 120).economy.snapshot(),
                           ensure_ascii=False)
                for index in range(4)}
        self.assertGreater(len(rows), 1)

    def test_the_economy_runs_on_whole_days_not_on_every_tick(self):
        state = at(REED, "tick")
        state.advance(0.2)
        self.assertEqual(state.economy_day, 0)
        run_days(state, 12)
        self.assertGreaterEqual(state.economy_day, 11)

    def test_nothing_is_produced_into_a_full_yard(self):
        state = run_days(at(REED, "full"), 300)
        for definition in economy.PRODUCERS:
            with self.subTest(producer=definition.definition_id):
                free, reserved = state.economy.stock_at(definition.place_id,
                                                        definition.resource_id)
                self.assertLessEqual(
                    free, state.economy.desired_stock(definition) + reserved + definition.capacity)

    def test_a_producer_keeps_a_shelf_for_whoever_comes_by(self):
        """Место, пустеющее сразу после обоза, читается как закрытая лавка."""
        state = run_days(at(QUARRY, "shelf"), 400)
        free, _ = state.economy.stock_at(QUARRY, economy.CUT_STONE)
        self.assertGreater(free, 0)


class ShortageTests(unittest.TestCase):
    def test_a_shortage_starts_and_ends_by_itself(self):
        state = run_days(at(REED, "shortage"), 1200)
        telemetry = state.economy.snapshot()["telemetry"]
        self.assertGreater(telemetry["shortages"], 0)
        self.assertGreater(telemetry["recoveries"], 0)
        self.assertLessEqual(telemetry["recoveries"], telemetry["shortages"])

    def test_a_producer_without_its_input_stops_instead_of_inventing_stock(self):
        ledger = economy.EconomyLedger()
        ledger.initialize(0.0)
        ledger.take_free(economy.HEMP_ROPE, REED, 99, "test", 0.0, "убрано")
        for lot in list(ledger.lots):
            if lot.resource_id == economy.HEMP_ROPE:
                lot.quantity = 0
        definition = economy.producer("mecu.prod.reed_salting")
        ledger.take_free(economy.SALT_FISH, REED, 99, "test", 0.0, "убрано")
        ledger.next_production[definition.definition_id] = 0.0
        events = ledger.advance_day(1.0, "Лето", _FixedRng())
        idle = [row for row in events
                if row["kind"] == "idle" and row.get("reason") == "no_input"]
        self.assertTrue(idle)
        self.assertEqual(ledger.stock_at(REED, economy.SALT_FISH)[0], 0)

    def test_a_shortage_offers_an_alternative_rather_than_a_dead_end(self):
        state = at(REED, "alt")
        for lot in state.economy.lots:
            if lot.resource_id == economy.SALT_FISH:
                lot.quantity = 0
        row = next(item for item in state.economy_view()["rows"]
                   if item["resourceId"] == economy.SALT_FISH)
        self.assertTrue(row["shortage"])
        self.assertTrue(row["shortageNote"])
        self.assertTrue(row["alternative"])


class _FixedRng:
    def uniform(self, low: float, high: float) -> float:
        return (low + high) / 2.0


class HeroTests(unittest.TestCase):
    def test_the_share_comes_out_of_a_real_lot(self):
        # Мерка — не остаток в мешке: герой ест, пока работает, и дельта
        # припасов теперь говорит о содержании, а не о доле.
        state = at(REED, "share")
        before_world = state.economy.free_quantity(economy.SALT_FISH)
        finish(state, SHARE_ACTIVITY)
        self.assertEqual(state.snapshot()["economy_telemetry"]["shares"], 1)
        units = state.snapshot()["economy_telemetry"]["shareUnits"]
        self.assertGreater(units, 0)
        self.assertEqual(state.economy.sinks["hero"], units)
        self.assertGreaterEqual(before_world + 20, state.economy.free_quantity(economy.SALT_FISH))

    def test_an_empty_store_pays_nothing_and_says_why(self):
        state = at(REED, "empty-share")
        for lot in state.economy.lots:
            if lot.resource_id == economy.SALT_FISH:
                lot.quantity = 0
        for definition in economy.PRODUCERS:
            state.economy.next_production[definition.definition_id] = 10_000.0
        finish(state, SHARE_ACTIVITY)
        self.assertEqual(0, state.snapshot()["economy_telemetry"]["shareUnits"])
        self.assertEqual(0, state.economy.sinks["hero"])
        self.assertTrue(any("делить нечего" in text
                            for _, text in state.personal_log))

    def test_buying_moves_stock_and_spends_supplies(self):
        state = at(CITY, "buy")
        state.supplies = 120
        before_supplies = state.supplies
        before_city, _ = state.economy.stock_at(CITY, economy.HEMP_ROPE)
        result = state.buy_resource(economy.HEMP_ROPE, 2)
        self.assertTrue(result.ok, result.text)
        self.assertEqual(state.carried_units(economy.HEMP_ROPE), 2)
        self.assertLess(state.supplies, before_supplies)
        after_city, _ = state.economy.stock_at(CITY, economy.HEMP_ROPE)
        self.assertEqual(after_city, before_city - 2)

    def test_buying_what_is_not_sold_here_is_refused_with_a_reason(self):
        state = at(REED, "nosale")
        state.supplies = 120
        result = state.buy_resource(economy.CUT_STONE, 1)
        self.assertFalse(result.ok)
        self.assertTrue(result.text)

    def test_buying_without_supplies_is_refused_with_the_price_named(self):
        state = at(CITY, "poor")
        state.supplies = 1
        result = state.buy_resource(economy.HEMP_ROPE, 1)
        self.assertFalse(result.ok)
        self.assertEqual(result.reason_code, "economy_no_supplies")
        self.assertIn("припас", result.text)

    def test_delivering_restarts_a_stopped_yard_and_is_remembered(self):
        state = at(CITY, "deliver")
        state.supplies = 200
        self.assertTrue(state.buy_resource(economy.HEMP_ROPE, 2).ok)
        place_hero(state, REED)
        for lot in state.economy.lots:
            if lot.resource_id == economy.HEMP_ROPE and lot.origin_place_id == REED:
                lot.quantity = 0
        before = state.faction_standing("river_guild")
        result = state.deliver_resource(economy.HEMP_ROPE)
        self.assertTrue(result.ok, result.text)
        self.assertEqual(state.carried_units(economy.HEMP_ROPE), 0)
        self.assertGreater(state.faction_standing("river_guild"), before)

    def test_delivering_where_nothing_is_needed_is_refused(self):
        state = at(CITY, "nodeliver")
        state.supplies = 200
        state.buy_resource(economy.HEMP_ROPE, 1)
        result = state.deliver_resource(economy.HEMP_ROPE)
        self.assertFalse(result.ok)
        self.assertEqual(result.reason_code, "economy_not_needed")

    def test_the_hero_cannot_carry_a_warehouse(self):
        state = at(CITY, "carry")
        state.supplies = 900
        for _ in range(20):
            state.buy_resource(economy.HEMP_ROPE, 1)
        self.assertLessEqual(state.carried_units(economy.HEMP_ROPE), economy.CARRY_CAP)


class RelationTests(unittest.TestCase):
    def test_hostility_closes_the_trade_and_names_the_reason(self):
        state = at(REED, "hostile")
        state.supplies = 200
        state.factions.get("river_guild").standing = factions.HOSTILE - 1
        result = state.buy_resource(economy.SALT_FISH, 1)
        self.assertFalse(result.ok)
        self.assertEqual(result.reason_code, "economy_refused")
        self.assertTrue(result.text)

    def test_trust_lowers_the_price_at_the_same_stock(self):
        state = at(REED, "trust")
        plain = state.economy_quote(REED, economy.SALT_FISH)["price"]
        state.factions.get("river_guild").standing = factions.TRUSTED
        trusted = state.economy_quote(REED, economy.SALT_FISH)["price"]
        self.assertLess(trusted, plain)

    def test_trust_widens_the_share_of_a_days_work(self):
        plain = at(REED, "share-plain")
        finish(plain, SHARE_ACTIVITY)
        rich = at(REED, "share-plain")
        rich.factions.get("river_guild").standing = factions.TRUSTED
        finish(rich, SHARE_ACTIVITY)
        self.assertGreater(rich.snapshot()["economy_telemetry"]["shareUnits"],
                           plain.snapshot()["economy_telemetry"]["shareUnits"])


class StageTests(unittest.TestCase):
    """Долгий горизонт: после ступени работа отдаётся, а не повторяется руками."""

    def _proven(self, seed: str) -> PrototypeState:
        state = at(REED, seed)
        finish(state, SHARE_ACTIVITY)
        finish(state, SHARE_ACTIVITY)
        return state

    def test_before_the_stage_the_order_is_refused_and_names_the_stage(self):
        state = self._proven("before")
        offer = state.standing_order_offer()
        self.assertFalse(offer["available"])
        self.assertIn("ступень", offer["reason"])
        self.assertFalse(state.place_standing_order().ok)

    def test_without_proof_the_order_is_refused_even_after_the_stage(self):
        state = at(REED, "unproven")
        state.breakthrough.stage_index = economy.STANDING_ORDER_STAGE
        offer = state.standing_order_offer()
        self.assertFalse(offer["available"])
        self.assertIn("руками", offer["reason"])

    def test_after_the_stage_the_work_can_be_delegated(self):
        state = self._proven("after")
        state.breakthrough.stage_index = economy.STANDING_ORDER_STAGE
        self.assertTrue(state.standing_order_offer()["available"])
        self.assertTrue(state.place_standing_order().ok)
        self.assertIsNotNone(state.economy.order)

    def test_a_delegated_order_sets_stock_aside_without_the_hero_working(self):
        state = self._proven("delegate")
        state.breakthrough.stage_index = economy.STANDING_ORDER_STAGE
        state.place_standing_order()
        run_days(state, 40)
        order = state.economy.order
        self.assertGreater(order.accrued, 0)
        self.assertEqual(state.economy.reserved_quantity(order.reservation_id),
                         order.accrued)

    def test_collecting_the_order_turns_reserved_stock_into_supplies(self):
        state = self._proven("collect")
        state.breakthrough.stage_index = economy.STANDING_ORDER_STAGE
        state.place_standing_order()
        run_days(state, 40)
        before = state.supplies
        result = state.collect_standing_order()
        self.assertTrue(result.ok, result.text)
        self.assertGreater(state.supplies, before)
        self.assertEqual(state.economy.reserved_quantity(
            state.economy.order.reservation_id), 0)

    def test_the_order_never_grows_past_its_cap(self):
        state = self._proven("cap")
        state.breakthrough.stage_index = economy.STANDING_ORDER_STAGE
        state.place_standing_order()
        run_days(state, 400)
        self.assertLessEqual(state.economy.order.accrued, economy.STANDING_ORDER_CAP)

    def test_only_one_order_at_a_time(self):
        state = self._proven("single")
        state.breakthrough.stage_index = economy.STANDING_ORDER_STAGE
        state.place_standing_order()
        second = state.place_standing_order()
        self.assertFalse(second.ok)
        self.assertTrue(state.cancel_standing_order().ok)
        self.assertIsNone(state.economy.order)

    def test_cancelling_releases_the_stock_back_to_the_yard(self):
        state = self._proven("release")
        state.breakthrough.stage_index = economy.STANDING_ORDER_STAGE
        state.place_standing_order()
        run_days(state, 40)
        reservation = state.economy.order.reservation_id
        self.assertGreater(state.economy.reserved_quantity(reservation), 0)
        state.cancel_standing_order()
        self.assertEqual(state.economy.reserved_quantity(reservation), 0)

    def test_the_old_activity_still_works_after_delegation(self):
        """Старое занятие остаётся частью хозяйства, а не отменяется подрядом."""
        state = self._proven("both")
        state.breakthrough.stage_index = economy.STANDING_ORDER_STAGE
        state.place_standing_order()
        run_days(state, 30)
        before = state.snapshot()["economy_telemetry"]["shareUnits"]
        finish(state, SHARE_ACTIVITY)
        self.assertGreater(state.snapshot()["economy_telemetry"]["shareUnits"], before)


class KnowledgeTests(unittest.TestCase):
    def test_the_card_is_empty_where_the_hero_is_not_standing(self):
        state = PrototypeState(seed="knowledge")
        clear(state)
        state.x, state.y = 0.05, 0.05
        self.assertEqual(state.economy_view(), {})

    def test_the_card_never_shows_another_place(self):
        state = at(REED, "one-place")
        view = state.economy_view()
        self.assertEqual(view["placeId"], REED)
        for row in view["rows"]:
            self.assertNotIn("Тёсаный ряд", row["source"])

    def test_the_restock_day_is_known_only_where_the_hero_worked(self):
        state = at(REED, "rhythm")
        self.assertFalse(state.economy_view()["knowsRhythm"])
        for row in state.economy_view()["rows"]:
            self.assertEqual(row["restockIn"], -1)
        finish(state, SHARE_ACTIVITY)
        self.assertTrue(state.economy_view()["knowsRhythm"])
        local = [row for row in state.economy_view()["rows"]
                 if row["resourceId"] == economy.SALT_FISH]
        self.assertGreaterEqual(local[0]["restockIn"], 0)

    def test_an_unknown_faction_is_not_named_as_the_owner(self):
        state = at(QUARRY, "owner")
        view = state.economy_view()
        row = next(item for item in view["rows"]
                   if item["resourceId"] == economy.CUT_STONE)
        self.assertNotIn("товарищество", row["owner"].lower())
        finish(state, "quarry_carry_yoke")
        view = state.economy_view()
        row = next(item for item in view["rows"]
                   if item["resourceId"] == economy.CUT_STONE)
        self.assertIn("товарищество", row["owner"].lower())

    def test_the_projection_leaks_no_internal_state(self):
        state = run_days(at(REED, "leak"), 120)
        blob = json.dumps(state.presentation(), ensure_ascii=False)
        for secret in ("shortage_days", "next_consumption", "next_shipment",
                       "sinks", "producer_id", "lot_id"):
            with self.subTest(secret=secret):
                self.assertNotIn(secret, blob)


class SerializationTests(unittest.TestCase):
    def test_the_card_and_the_snapshot_survive_json(self):
        state = run_days(at(REED, "json"), 60)
        json.dumps(state.economy_view(), ensure_ascii=False)
        json.dumps(state.snapshot(), ensure_ascii=False)
        json.dumps(state.presentation(), ensure_ascii=False)

    def test_the_snapshot_declares_its_schema(self):
        state = at(REED, "schema")
        self.assertEqual(state.economy.snapshot()["schemaVersion"],
                         economy.SCHEMA_VERSION)

    def test_the_card_answers_every_question_it_promises(self):
        state = run_days(at(REED, "card"), 40)
        view = state.economy_view()
        self.assertIn("rows", view)
        for row in view["rows"]:
            for key in ("source", "owner", "free", "reserved", "restockIn",
                        "price", "priceReasons", "shortage", "alternative"):
                with self.subTest(field=key):
                    self.assertIn(key, row)


class SoakTests(unittest.TestCase):
    def test_two_thousand_days_conserve_every_unit(self):
        state = run_days(at(REED, "soak"), 2200)
        balance = state.economy.balance()
        self.assertTrue(balance["balanced"], balance)
        self.assertEqual(balance["produced"] + balance["start"],
                         balance["held"] + balance["spent"])
        self.assertGreaterEqual(state.day, 2000)

    def test_two_thousand_days_never_go_negative(self):
        state = run_days(at(QUARRY, "soak-neg"), 2200)
        for lot in state.economy.lots:
            with self.subTest(lot=lot.lot_id):
                self.assertGreaterEqual(lot.quantity, 0)
                self.assertGreaterEqual(lot.free, 0)
                for value in lot.reservations.values():
                    self.assertGreaterEqual(value, 0)

    def test_the_ledger_does_not_grow_without_bound(self):
        """Пустые лоты убираются: иначе список растёт линейно по времени."""
        state = run_days(at(REED, "soak-size"), 2200)
        self.assertLess(len(state.economy.lots), 200)
        self.assertGreater(state.economy.retired_lots, 100)

    def test_the_world_keeps_producing_and_eating_the_whole_time(self):
        state = run_days(at(REED, "soak-live"), 2200)
        telemetry = state.economy.snapshot()["telemetry"]
        self.assertGreater(telemetry["produced"], 500)
        self.assertGreater(telemetry["sinks"]["consumer"], 500)
        self.assertGreater(telemetry["shipped"], 500)


if __name__ == "__main__":
    unittest.main()
