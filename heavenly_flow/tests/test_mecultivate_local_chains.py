"""Локальные цепочки трёх origins и первого города.

Проверяется контракт содержания, а не текст: места должны различаться набором
дел и навыком, ступени цепочки должны честно отказывать до опыта, сведения не
должны выдаваться кнопкой, а проекция не должна называть то, чего герой не
нашёл.
"""

from __future__ import annotations

import json
import unittest

from core.mecultivate import prototype_content as content
from core.mecultivate import situations
from core.mecultivate import shops
from core.mecultivate.prototype_state import PrototypeState

START_PLACES = ("reed_bay", "grey_quarry", "quiet_ford")
CITY = "rivergate_city"
LOCAL_PLACES = START_PLACES + (CITY,)

# Слухи, у которых должен быть больше одного независимого источника: пропущенный
# разговор не имеет права закрыть направление.
SHARED_RUMORS = ("rumor_bell", "rumor_spring", "rumor_iron_grove")


def answer_situation(state) -> bool:
    """Ответить на свободный случай исходом по умолчанию (`fallback`)."""
    notice = state.notice or {}
    if notice.get("kind") != "situation":
        return False
    definition = situations.situation(notice.get("situationId", ""))
    if definition is None:
        return False
    state.resolve_decision(situations.fallback_choice(definition, state).choice_id)
    return True


def clear(state: PrototypeState) -> None:
    answer_situation(state)
    state.dismiss_notice()
    state.set_paused(False)


def place_hero(state: PrototypeState, place_id: str) -> None:
    place = next(row for row in content.PLACES if row.definition_id == place_id)
    state.x, state.y = place.x, place.y


def at_place(place_id: str, seed: str = "chains") -> PrototypeState:
    state = PrototypeState(seed=seed)
    clear(state)
    state.known_places.add(place_id)
    place_hero(state, place_id)
    return state


def finish(state: PrototypeState, activity_id: str, guard: int = 8000) -> bool:
    """Довести занятие до конца. False, если начать его нельзя."""
    if not state.start_activity(activity_id):
        return False
    steps = 0
    while state.activity is not None and steps < guard:
        if state.blocked_by_event() or state.paused:
            clear(state)
        state.advance(1.0)
        steps += 1
    clear(state)
    return True


def local(place_id: str) -> list:
    return [row for row in content.ACTIVITIES
            if row.place_id == place_id and row.surface == "local"]


def card(state: PrototypeState, activity_id: str) -> dict:
    return next(row for row in state.current_activities() if row["id"] == activity_id)


class PlaceIdentityTests(unittest.TestCase):
    def test_every_start_place_and_the_city_carry_a_full_chain(self):
        for place_id in LOCAL_PLACES:
            rows = local(place_id)
            with self.subTest(place=place_id):
                self.assertGreaterEqual(len(rows), 6)
                levels = {row.requires_mastery for row in rows if row.mastery_id}
                self.assertEqual(levels, {0, 1, 2})
                self.assertGreaterEqual(
                    len({row.category for row in rows}), 3,
                    "место без нескольких контуров читается как один список кнопок")

    def test_no_two_places_share_a_local_mastery(self):
        seen = {}
        for place_id in LOCAL_PLACES:
            masteries = {row.mastery_id for row in local(place_id) if row.mastery_id}
            with self.subTest(place=place_id):
                self.assertEqual(len(masteries), 1)
            mastery = masteries.pop()
            self.assertNotIn(mastery, seen,
                             f"{place_id} и {seen.get(mastery)} растят один навык")
            seen[mastery] = place_id

    def test_each_place_owns_a_category_the_others_do_not_have(self):
        profile = {place_id: {row.category for row in local(place_id)}
                   for place_id in LOCAL_PLACES}
        for place_id, categories in profile.items():
            others = set().union(*(rows for key, rows in profile.items()
                                   if key != place_id))
            with self.subTest(place=place_id):
                self.assertTrue(categories - others,
                                "у места нет ни одного собственного рода занятий")

    def test_every_local_activity_states_time_result_and_reason(self):
        for place_id in LOCAL_PLACES:
            for row in local(place_id):
                with self.subTest(activity=row.definition_id):
                    self.assertGreater(row.days, 0)
                    self.assertTrue(row.summary)
                    self.assertTrue(row.reward)
                    self.assertTrue(row.result_note)

    def test_repeatable_work_decays_and_one_off_work_does_not(self):
        for place_id in LOCAL_PLACES:
            for row in local(place_id):
                sequence = content.ACTIVITY_SUPPLY_REWARD_SEQUENCE.get(row.definition_id)
                with self.subTest(activity=row.definition_id):
                    if row.repeatable and row.definition_id in content.ACTIVITY_SUPPLY_REWARD:
                        self.assertIsNotNone(
                            sequence, "повторяемая работа обязана дешеветь")
                        self.assertEqual(list(sequence), sorted(sequence, reverse=True))
                    else:
                        self.assertIsNone(
                            sequence, "разовое дело не нуждается в кривой убывания")


class ProgressionGateTests(unittest.TestCase):
    def test_a_second_step_refuses_with_a_named_reason(self):
        state = at_place("reed_bay")
        row = card(state, "reed_upstream_word")
        self.assertFalse(row["available"])
        self.assertEqual(row["reasonCode"], "activity_mastery_required")
        self.assertIn("Речное ремесло", row["reason"])
        self.assertFalse(state.start_activity("reed_upstream_word"))

    def test_the_same_step_opens_after_local_experience(self):
        state = at_place("reed_bay")
        self.assertTrue(finish(state, "mend_reed_nets"))
        self.assertTrue(finish(state, "reed_night_catch"))
        self.assertGreaterEqual(state.activity_mastery_level("riverwork"), 1)
        self.assertTrue(card(state, "reed_upstream_word")["available"])

    def test_a_third_step_needs_the_second_level(self):
        state = at_place("grey_quarry")
        self.assertTrue(finish(state, "quarry_carry_yoke"))
        self.assertEqual(state.activity_mastery_level("stonework"), 0)
        self.assertFalse(state.start_activity("quarry_night_stone"))

        self.assertTrue(finish(state, "quarry_shift"))
        self.assertTrue(finish(state, "quarry_wedge_rhythm"))
        self.assertTrue(finish(state, "quarry_carry_yoke"))
        self.assertGreaterEqual(state.activity_mastery_level("stonework"), 2)
        self.assertTrue(finish(state, "quarry_night_stone"))

    def test_milestones_pay_before_the_end_and_only_once_per_cycle(self):
        state = at_place("quiet_ford")
        definition = next(row for row in content.ACTIVITIES
                          if row.definition_id == "ford_rope_duty")
        needed = state.activity_days(definition)
        self.assertTrue(state.start_activity("ford_rope_duty"))
        while state.activity is not None and state.activity["days_done"] < needed * 0.5:
            if state.blocked_by_event() or state.paused:
                clear(state)
            state.advance(1.0)
        clear(state)
        self.assertGreater(state.activity_mastery_xp.get("fordcraft", 0.0), 0.0,
                           "промежуточный этап обязан платить до финала")
        claimed = set(state.activity_milestones_claimed)
        state.stop_activity()
        self.assertEqual(claimed, set(state.activity_milestones_claimed),
                         "прерывание не имеет права выдать этап второй раз")

    def test_a_one_off_step_cannot_be_taken_twice(self):
        state = at_place("quiet_ford")
        self.assertTrue(finish(state, "ford_rope_duty"))
        self.assertTrue(finish(state, "help_at_ford"))
        self.assertTrue(finish(state, "ford_guide_talk"))
        row = card(state, "ford_guide_talk")
        self.assertFalse(row["available"])
        self.assertEqual(row["reasonCode"], "activity_completed")

    def test_simple_work_pays_less_every_time(self):
        state = at_place("reed_bay")
        payouts = []
        for _ in range(3):
            payouts.append(state.activity_supply_reward("reed_night_catch"))
            self.assertTrue(finish(state, "reed_night_catch"))
        self.assertEqual(payouts, sorted(payouts, reverse=True))
        self.assertLess(payouts[-1], payouts[0])


class InformationTests(unittest.TestCase):
    def test_a_run_starts_without_a_single_rumour(self):
        state = at_place("reed_bay")
        self.assertEqual(state.known_rumors, [])
        self.assertEqual(state.knowledge.verified_rumors, set())

    def test_information_arrives_by_progress_and_is_confirmed_at_the_end(self):
        state = at_place("quiet_ford")
        self.assertTrue(finish(state, "ford_rope_duty"))
        self.assertTrue(finish(state, "help_at_ford"))
        self.assertEqual(state.known_rumors, [])

        definition = next(row for row in content.ACTIVITIES
                          if row.definition_id == "ford_guide_talk")
        needed = state.activity_days(definition)
        self.assertTrue(state.start_activity("ford_guide_talk"))
        while state.activity is not None and state.activity["days_done"] < needed * 0.4:
            if state.blocked_by_event() or state.paused:
                clear(state)
            state.advance(1.0)
        self.assertEqual(state.known_rumors, [],
                         "слух не имеет права появиться в начале разговора")

        while state.activity is not None:
            if state.blocked_by_event() or state.paused:
                clear(state)
            state.advance(1.0)
            if state.known_rumors and state.activity is not None:
                self.assertNotIn("rumor_bell", state.knowledge.verified_rumors,
                                 "непроверенный слух не может быть точным")
        clear(state)
        self.assertIn("rumor_bell", state.known_rumors)
        self.assertIn("rumor_bell", state.knowledge.verified_rumors)

    def test_every_shared_lead_has_sources_in_two_different_places(self):
        for rumor_id in SHARED_RUMORS:
            sources = [row for row in content.ACTIVITIES
                       if rumor_id in content.ACTIVITY_RUMOR_GRANTS.get(
                           row.definition_id, ())]
            places = {row.place_id for row in sources}
            with self.subTest(rumor=rumor_id):
                self.assertGreaterEqual(len(places), 2)

    def test_every_talk_that_gives_a_lead_reveals_it_gradually(self):
        for activity_id, rumors in content.ACTIVITY_RUMOR_GRANTS.items():
            definition = next((row for row in content.ACTIVITIES
                               if row.definition_id == activity_id), None)
            if definition is None or definition.kind != "talk":
                continue
            with self.subTest(activity=activity_id):
                progress = content.ACTIVITY_RUMOR_PROGRESS.get(activity_id)
                self.assertIsNotNone(progress, "разговор обязан открывать след постепенно")
                fraction, rumor_id = progress
                self.assertTrue(0.0 < fraction < 1.0)
                self.assertIn(rumor_id, rumors)


class ProjectionTests(unittest.TestCase):
    def test_the_projection_never_names_an_unfound_place_or_lead(self):
        state = at_place("reed_bay")
        payload = json.dumps(state.presentation(), ensure_ascii=False)
        hidden = ["ruined_monastery", "spirit_spring", "iron_grove", "mirror_pond",
                  "abandoned_kiln", "rivergate_city", "cloud_step_sect",
                  "rumor_bell", "rumor_spring", "rumor_iron_grove",
                  "rumor_rivergate_city", "rumor_cloud_step_sect"]
        for row in hidden:
            with self.subTest(hidden=row):
                self.assertNotIn(row, payload)

    def test_a_locked_step_is_shown_with_its_reason_rather_than_hidden(self):
        state = at_place("reed_bay")
        ids = {row["id"] for row in state.current_activities()}
        self.assertIn("reed_upstream_word", ids)
        row = card(state, "reed_upstream_word")
        self.assertFalse(row["available"])
        self.assertTrue(row["reason"])

    def test_travel_stores_are_bought_at_the_shop_and_only_once(self):
        """Короба перестали быть подработкой на двадцать шесть дней.

        Была работа хуже любой другой ради пятидесяти пяти припасов и непонятно
        зачем. Стала полка в лавке: отдал припасы — унесёшь больше.
        """
        state = at_place("reed_bay")
        state.supplies = 300
        before = state.supply_cap()

        self.assertTrue(state.buy_good(shops.PACK_SMALL).ok)

        self.assertGreater(state.supply_cap(), before)
        self.assertEqual("shop_already_bought",
                         state.buy_good(shops.PACK_SMALL).reason_code)

    def test_the_new_chains_introduce_no_new_global_resource(self):
        state = at_place("reed_bay")
        before = set(state.presentation())
        self.assertTrue(finish(state, "mend_reed_nets"))
        self.assertTrue(finish(state, "reed_night_catch"))
        self.assertEqual(before, set(state.presentation()))


if __name__ == "__main__":
    unittest.main()
