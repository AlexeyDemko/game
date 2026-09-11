from __future__ import annotations

from pathlib import Path
import unittest

from core.mecultivate import prototype_content as content
from core.mecultivate.province import CURATED_SEEDS
from core.mecultivate import jobs, situations
from core.mecultivate.prototype_state import PrototypeState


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


def finish_activity(state: PrototypeState, activity_id: str) -> None:
    clear(state)
    assert state.start_activity(activity_id)
    guard = 0
    while state.activity is not None and guard < 1000:
        if state.paused:
            clear(state)
        else:
            state.advance(1.0)
        guard += 1
    assert guard < 1000


def work_job(state: PrototypeState, job_id: str, level: int) -> None:
    """Стоять на работе, пока не возьмётся нужный уровень."""
    clear(state)
    assert state.start_job(job_id).ok
    guard = 0
    while state.jobs.level(job_id) < level and guard < 4000:
        if state.paused:
            clear(state)
        else:
            state.advance(1.0)
        guard += 1
    assert guard < 4000, (job_id, state.jobs.level(job_id))


def follow_route(state: PrototypeState, x: float, y: float) -> None:
    clear(state)
    assert state.set_destination(x, y)
    guard = 0
    while state.destination is not None and guard < 2000:
        if state.blocked_by_event():
            if (state.notice or {}).get("kind") == "encounter":
                assert state.resolve_encounter("avoid")
            elif answer_situation(state):
                state.set_paused(False)
            else:
                raise AssertionError(state.notice)
        elif state.paused:
            clear(state)
        else:
            state.advance(1.0)
        guard += 1
    assert guard < 2000


class StartingLoopTests(unittest.TestCase):
    def test_every_curated_origin_has_real_local_activities_without_selecting_a_marker(self):
        for seed in CURATED_SEEDS:
            state = PrototypeState(seed, province_mode=True)
            payload = state.presentation()
            self.assertTrue(payload["currentPlace"], seed)
            ids = {row["id"] for row in payload["currentActivities"]}
            self.assertGreaterEqual(len(ids), 3, seed)
            # Работа доступна с первого дня и без выбора точки на карте: либо
            # доской работ, либо повторяемым подрядом. Каким именно способом —
            # дело места; важно, что герою есть на что жить сразу.
            board = payload["jobs"].get("rows", [])
            open_jobs = [row["id"] for row in board if row["unlocked"]]
            open_work = [row["id"] for row in payload["currentActivities"]
                         if row["kind"] == "work" and row["repeatable"]
                         and row["available"]]
            self.assertTrue(open_jobs or open_work, seed)

    def test_start_has_no_rumor_but_information_appears_during_a_bar(self):
        state = PrototypeState(CURATED_SEEDS[0], province_mode=True)
        clear(state)
        self.assertEqual([], state.presentation()["rumors"])
        # Расспрос — не занятие на месяц: это короткий разговор, и открывает
        # его работа. С первого дня спрашивать нечего и не у кого.
        self.assertFalse(state.start_activity("talk_reed_bay"))

        work_job(state, "reed_job_nets", jobs.job("reed_job_night").requires_level)
        self.assertTrue(state.stop_job().ok)
        clear(state)
        self.assertTrue(state.start_activity("talk_reed_bay"))

        state.advance(1.0)
        self.assertNotIn("rumor_bell", state.known_rumors)
        state.advance(1.0)
        self.assertIn("rumor_bell", state.known_rumors)
        broad = state.presentation()["rumors"][0]
        self.assertFalse(broad["verified"])

        state.advance(3.0)
        verified = state.presentation()["rumors"][0]
        self.assertTrue(verified["verified"])
        self.assertLess(verified["areaRadius"], broad["areaRadius"])

    def test_road_training_and_travel_share_one_small_mastery(self):
        state = PrototypeState("onboarding-journey")
        clear(state)
        target = (0.60, 0.70)
        before = state.estimate_days_to(*target)
        self.assertTrue(state.start_activity("road_training"))
        state.advance(42.0)

        self.assertGreaterEqual(state.journey_level(), 1)
        self.assertGreater(state.presentation()["journey"]["speedBonus"], 0)
        self.assertLess(state.estimate_days_to(*target), before)

    def test_travel_consumes_supplies_and_stops_instead_of_free_fast_forward(self):
        state = PrototypeState("onboarding-supplies")
        clear(state)
        state.supplies = 1
        state.set_destination(0.90, 0.10)
        for _ in range(20):
            state.advance(1.0)
            if not state.moving:
                break

        self.assertEqual(0, state.supplies)
        self.assertFalse(state.moving)
        self.assertEqual("travel", state.notice["kind"])
        self.assertIn("кончил", state.notice["title"].lower())

        clear(state)
        self.assertTrue(state.start_activity("forage_roadside"))
        state.advance(20.0)
        self.assertGreater(state.supplies, 0)

    def test_900_days_is_not_an_ending_while_life_remains(self):
        state = PrototypeState("onboarding-life")
        clear(state)
        state._spend_days(900)
        state._check_ending()
        self.assertEqual("", state.ending)
        self.assertGreater(state.remaining_days(), 0)

    def test_bell_has_a_searchable_radius_on_the_large_map(self):
        state = PrototypeState(CURATED_SEEDS[0], province_mode=True)
        bell = state._opportunity("ruined_monastery")
        self.assertGreaterEqual(bell.direct_radius, 0.025)

    def test_a_prepared_beginning_learns_where_the_bell_is_and_what_it_costs(self):
        """Подготовка — это работа, слух и честная смета, а не один рывок.

        Раньше герой доходил до района слуха на стартовых припасах: дорога
        стоила один припас на двенадцать дней, и переход через уезд не стоил
        ничего. Теперь герой ест каждый день, и путь длиной в год честно стоит
        больше, чем помещается в мешок. Проверяется именно это: работа даёт
        деньги, разговор даёт направление, а смета говорит правду до выхода.
        """
        state = PrototypeState(CURATED_SEEDS[0], province_mode=True)
        work_job(state, "reed_job_nets", 4)
        self.assertTrue(state.stop_job().ok)
        finish_activity(state, "talk_reed_bay")

        rumor = next(row for row in state.rumor_views() if row["id"] == "rumor_bell")
        self.assertGreater(state.supplies, 0)
        self.assertEqual("rumored", state.opportunity_state["ruined_monastery"])

        plan = state.estimate_route(((rumor["areaX"], rumor["areaY"]),))
        self.assertGreater(plan["days"], 0)
        self.assertEqual(plan["supplies"],
                         state.estimate_supplies_to(rumor["areaX"], rumor["areaY"]))
        # Смета не скрывает, что одним переходом это не берётся.
        self.assertFalse(plan["suppliesEnough"])

    def test_a_stranded_hero_can_always_feed_himself(self):
        """Сбор у дороги — последняя опора, и она обязана кормить.

        За восемнадцать дней сбора герой съедает около пятнадцати припасов.
        Пока сбор давал четыре, единственный способ выжить в пути был
        медленной смертью.
        """
        state = PrototypeState("onboarding-forage")
        clear(state)
        state.supplies = 2
        finish_activity(state, "forage_roadside")

        self.assertGreater(state.supplies, 2)
        self.assertEqual(0, state.hungry_days_total)


class LocalMasteryTests(unittest.TestCase):
    def test_work_level_opens_the_next_work_of_the_place(self):
        """Уровень открывает следующую работу, а не прибавляет проценты."""
        state = PrototypeState(CURATED_SEEDS[0], province_mode=True)
        before = {row["id"]: row for row in state.jobs_view()["rows"]}
        need = jobs.job("reed_job_night").requires_level
        # Закрытая работа на доске не висит вовсе — только обещанием.
        self.assertEqual(["reed_job_nets"], list(before))
        self.assertIn(f"уровня {need}", before["reed_job_nets"]["opens"])
        self.assertEqual("job_locked",
                         state.start_job("reed_job_night").reason_code)

        work_job(state, "reed_job_nets", need)

        after = {row["id"]: row for row in state.jobs_view()["rows"]}
        self.assertTrue(after["reed_job_night"]["unlocked"])
        self.assertTrue(state.start_job("reed_job_night").ok)
        # Следующая работа платит больше — иначе переходить незачем.
        self.assertGreater(after["reed_job_night"]["income"],
                           before["reed_job_nets"]["income"])

    def test_working_the_place_is_what_teaches_its_craft(self):
        """Речное ремесло растёт от работы и открывает местные разговоры."""
        state = PrototypeState(CURATED_SEEDS[0], province_mode=True)
        closed = {row["id"]: row for row in state.current_activities()}
        self.assertFalse(closed["talk_reed_bay"]["available"])
        self.assertEqual("activity_mastery_required",
                         closed["talk_reed_bay"]["reasonCode"])

        work_job(state, "reed_job_nets", 4)

        self.assertGreaterEqual(state.activity_mastery_level("riverwork"), 1)
        after = {row["id"]: row for row in state.current_activities()}
        self.assertTrue(after["talk_reed_bay"]["available"])
        self.assertTrue(after["reed_upstream_word"]["available"])

    def test_working_for_the_place_is_noticed_by_its_people(self):
        """Подряда больше нет — счёт с артелью ведёт сама работа."""
        state = PrototypeState(CURATED_SEEDS[0], province_mode=True)
        self.assertEqual(0, state.faction_standing("river_guild"))

        work_job(state, "reed_job_nets", 1)

        self.assertGreater(state.faction_standing("river_guild"), 0)
        row = state.factions.get("river_guild")
        self.assertTrue(row.known)

    def test_activity_stage_gives_partial_mastery_and_cannot_be_claimed_twice(self):
        # Каменоломня по-прежнему живёт подрядами, и этапы проверяются на ней.
        state = PrototypeState(CURATED_SEEDS[1], province_mode=True)
        clear(state)
        self.assertTrue(state.start_activity("quarry_shift"))
        state.advance(11.0)  # 11 из 30 дней: пройден только первый этап
        partial = state.activity_mastery_xp["stonework"]
        self.assertGreater(partial, 0)
        self.assertLess(partial, 28)

        state.stop_activity()
        self.assertTrue(state.start_activity("quarry_shift"))
        state.advance(1.0)
        self.assertEqual(partial, state.activity_mastery_xp["stonework"])
        card = next(row for row in state.current_activities()
                    if row["id"] == "quarry_shift")
        self.assertIn("Следующий этап", card["stageHint"])

    def test_simple_repeat_rewards_diminish_but_never_create_a_softlock(self):
        # Дельта припасов больше не годится в мерку: герой ест, пока работает.
        # Спрашиваем саму плату — она и должна падать, не доходя до нуля.
        state = PrototypeState(CURATED_SEEDS[0], province_mode=True)
        state.supplies = 0
        rewards = []
        for _ in range(4):
            rewards.append(state.activity_supply_reward("mend_reed_nets"))
            finish_activity(state, "mend_reed_nets")

        self.assertGreater(rewards[0], rewards[-1])
        self.assertGreater(rewards[-1], 0)
        mastery_before = state.activity_mastery_xp["riverwork"]
        finish_activity(state, "mend_reed_nets")
        self.assertEqual(mastery_before, state.activity_mastery_xp["riverwork"])

    def test_each_origin_has_its_own_mastery_chain_and_real_perk(self):
        expected = {
            CURATED_SEEDS[0]: ("riverwork", "reed_upstream_word"),
            CURATED_SEEDS[1]: ("stonework", "quarry_road_stones"),
            CURATED_SEEDS[2]: ("fordcraft", "ford_guide_convoy"),
        }
        for seed, (mastery_id, advanced_id) in expected.items():
            state = PrototypeState(seed, province_mode=True)
            cards = {row["id"]: row for row in state.current_activities()}
            self.assertIn(advanced_id, cards, seed)
            self.assertEqual(mastery_id, cards[advanced_id]["masteryId"], seed)
            self.assertEqual(mastery_id,
                             state.presentation()["currentMasteries"][0]["id"], seed)

        ford = PrototypeState(CURATED_SEEDS[2], province_mode=True)
        plain = ford.road_upkeep_per_day()
        ford.activity_mastery_xp["fordcraft"] = 40
        self.assertEqual(1, ford.activity_mastery_level("fordcraft"))
        self.assertLess(ford.road_upkeep_per_day(), plain)

        quarry = PrototypeState(CURATED_SEEDS[1], province_mode=True)
        quarry.activity_mastery_xp["stonework"] = 40
        quarry.injury_days = 10
        self.assertGreater(quarry.speed_factor(), content.INJURY_SPEED_FACTOR)

    def test_second_local_rank_opens_a_capstone_instead_of_more_flat_grind(self):
        """Второй ранг ремесла открывает вывод, а не ещё один подряд."""
        state = PrototypeState(CURATED_SEEDS[0], province_mode=True)
        work_job(state, "reed_job_nets", jobs.job("reed_job_night").requires_level)
        self.assertTrue(state.stop_job().ok)
        finish_activity(state, "talk_reed_bay")
        finish_activity(state, "ask_city_reed")
        finish_activity(state, "reed_upstream_word")

        self.assertGreaterEqual(state.activity_mastery_level("riverwork"), 2)
        capstone = next(row for row in state.current_activities()
                        if row["id"] == "reed_channel_marks")
        self.assertTrue(capstone["available"])

    def test_city_has_a_work_to_contacts_to_caravan_loop(self):
        state = PrototypeState(CURATED_SEEDS[0], province_mode=True)
        city = next(row for row in state.map_places
                    if row.definition_id == "rivergate_city")
        state.known_places.add(city.definition_id)
        state.x, state.y = city.x, city.y

        cards = {row["id"]: row for row in state.current_activities()}
        self.assertTrue(cards["city_courier_rounds"]["available"])
        self.assertFalse(cards["city_caravan_contract"]["available"])
        self.assertFalse(cards["city_teahouse"]["available"])

        finish_activity(state, "city_physician")
        finish_activity(state, "city_courier_rounds")

        cards = {row["id"]: row for row in state.current_activities()}
        self.assertEqual(1, state.activity_mastery_level("city_contacts"))
        self.assertTrue(cards["city_caravan_contract"]["available"])
        self.assertTrue(cards["city_teahouse"]["available"])
        self.assertEqual(30, state.activity_supply_cost("city_buy_march_manual"))

    def test_activity_mastery_content_is_well_formed(self):
        mastery_ids = {row.definition_id for row in content.ACTIVITY_MASTERIES}
        self.assertEqual(len(mastery_ids), len(content.ACTIVITY_MASTERIES))
        for activity in content.ACTIVITIES:
            if activity.mastery_id:
                self.assertIn(activity.mastery_id, mastery_ids, activity.definition_id)
                self.assertGreater(activity.mastery_xp, 0, activity.definition_id)
            fractions = [row.fraction for row in activity.milestones]
            self.assertEqual(sorted(fractions), fractions, activity.definition_id)
            self.assertTrue(all(0 < fraction < 1 for fraction in fractions),
                            activity.definition_id)


class ActivitiesSurfaceTests(unittest.TestCase):
    def test_place_practice_and_path_are_separate_semantic_destinations(self):
        qml_root = Path(__file__).resolve().parents[1] / "ui" / "qml"
        window = (qml_root / "MeCultivatePrototypeWindow.qml").read_text(encoding="utf-8")
        activities = (qml_root / "mecultivate" / "ActivitiesPanel.qml").read_text(encoding="utf-8")
        path = (qml_root / "mecultivate" / "PathPanel.qml").read_text(encoding="utf-8")
        self.assertIn('objectName: "navPlace"', window)
        self.assertIn('objectName: "navPractice"', window)
        self.assertIn('objectName: "navPath"', window)
        self.assertIn('sequence: "A"', window)
        self.assertIn('sequence: "P"', window)
        self.assertIn("view.currentActivities", activities)
        self.assertIn("view.pathActivities", activities)
        self.assertIn('model: ["ОБЗОР", "ПРИЁМЫ", "СТУПЕНЬ"]', path)
        self.assertNotIn('label: "ТЕЛО"', window)
        self.assertNotIn('label: "ПРОРЫВ"', window)

    def test_route_tooltip_and_header_expose_the_supply_price(self):
        qml_root = Path(__file__).resolve().parents[1] / "ui" / "qml"
        window = (qml_root / "MeCultivatePrototypeWindow.qml").read_text(encoding="utf-8")
        map_qml = (qml_root / "mecultivate" / "PrototypeMap.qml").read_text(encoding="utf-8")
        self.assertIn('text: "ПРИПАСЫ"', window)
        self.assertIn("estimateSupplies", map_qml)
        self.assertIn('" прип."', map_qml)


if __name__ == "__main__":
    unittest.main()
