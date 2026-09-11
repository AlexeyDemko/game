"""IR3 continuation: flaw diagnosis, honest practice cards, work and two routes.

Every trace here uses the public commands of the real game from the real
province start.  Fixtures would prove the rules, not that the route exists.
"""
import copy
import unittest

from core.mecultivate import breakthroughs
from core.mecultivate.savegame import decode_state, encode_state
from tools import mecultivate_ir3_report as ir3
from tools import mecultivate_ir3_routes_report as routes

FLAWS = ("empty_qi_sea", "torn_meridians", "devouring_blood")


def clone(state):
    return decode_state(copy.deepcopy(encode_state(state)))


def card(state, activity_id):
    return next(row for row in state.path_activities() if row["id"] == activity_id)


def diagnose(state):
    assert state.start_activity("study_body_limits")
    ir3.advance_until(state, lambda: state.activity is None)


class DiagnosisTests(unittest.TestCase):
    def test_diagnosis_names_vessels_that_answer_this_flaw(self):
        expected_named = {"empty_qi_sea": set(), "torn_meridians": {"dantian"},
                          "devouring_blood": {"dantian", "blood"}}
        for flaw in FLAWS:
            with self.subTest(flaw=flaw):
                state = ir3.start(flaw)
                self.assertNotIn("bones", state.build.found_vessels)
                diagnose(state)
                self.assertTrue(state.flaw_understood)
                self.assertEqual(1, state.build.insight)
                self.assertEqual(["bones"], state.build.found_vessels)
                guide = {row["vesselId"]: row for row in state.flaw_vessel_guide()}
                self.assertEqual("found", guide["bones"]["status"])
                named = {key for key, row in guide.items() if row["status"] == "named"}
                self.assertEqual(expected_named[flaw], named)
                for vessel_id in named:
                    # The pointer leads to the activity that really reveals it.
                    self.assertIn("Нефритовая Переправа", guide[vessel_id]["where"])
                if flaw == "empty_qi_sea":
                    self.assertEqual("closed", guide["dantian"]["status"])
                    self.assertNotIn("blood", guide)
                line = card(state, "study_body_limits")["currentResult"]
                self.assertIn("«Кости»", line)
                self.assertIn(state.flaw_guide_line(), line)
                self.assertIn(state.flaw_guide_line(), state.arrival_feedback["text"])

    def test_diagnosis_is_once_per_life_and_survives_load_without_duplicates(self):
        first = ir3.start("torn_meridians")
        self.assertTrue(first.start_activity("study_body_limits"))
        first.advance(5.0)
        second = clone(first)
        for state in (first, second):
            ir3.advance_until(state, lambda: state.activity is None)
        self.assertEqual(encode_state(first), encode_state(second))
        third = clone(second)
        before = (third.day, third.supplies, third.build.insight,
                  list(third.build.found_vessels))
        self.assertFalse(third.start_activity("study_body_limits"))
        self.assertEqual(before, (third.day, third.supplies, third.build.insight,
                                  list(third.build.found_vessels)))
        view = card(third, "study_body_limits")
        self.assertFalse(view["available"])
        self.assertEqual("activity_completed", view["reasonCode"])

    def test_chosen_vessel_changes_the_next_step_and_opens_its_practice(self):
        state = ir3.start("devouring_blood")
        self.assertFalse(state.choose_vessel("bones").ok)
        diagnose(state)
        self.assertTrue(state.choose_vessel("bones").ok)
        self.assertIn("дальше «Носить камни»", card(state, "study_body_limits")["currentResult"])
        stone = card(state, "stone_carry")
        self.assertTrue(stone["available"])
        self.assertIn("тело −3", stone["costLine"])
        self.assertIn("еда 9.6", stone["costLine"])
        self.assertIn("0/40", stone["currentResult"])


class PracticeCardTests(unittest.TestCase):
    def test_every_path_practice_shows_price_and_current_state(self):
        state = ir3.start("torn_meridians")
        before = encode_state(state)
        rows = {row["id"]: row for row in state.path_activities()}
        self.assertEqual(before, encode_state(state))
        for activity_id, row in rows.items():
            with self.subTest(activity=activity_id):
                self.assertTrue(row["costLine"].endswith("."), row["costLine"])
                self.assertIn(f"{row['days']} д", row["costLine"])
        self.assertIn("кормит сам себя", rows["forage_roadside"]["costLine"])
        self.assertIn("+10 за 18 д", rows["forage_roadside"]["currentResult"])
        self.assertIn("рана на 90 д", rows["qi_meditation"]["costLine"])
        self.assertIn("один раз за жизнь", rows["study_body_limits"]["costLine"])
        self.assertIn("«Уворот»", rows["road_training"]["currentResult"])
        self.assertIn("Тело 100/100", rows["tend_wounds"]["currentResult"])

    def test_stone_carry_limit_is_shown_and_refuses_without_payment(self):
        state = ir3.start("empty_qi_sea")
        diagnose(state)
        self.assertTrue(state.choose_vessel("bones").ok)
        state.build.loop.stored = 40.0  # limit fixture; the route tests reach it by commands
        view = card(state, "stone_carry")
        self.assertIn("Предел ступени", view["currentResult"])
        self.assertIn("тело +50", view["currentResult"])
        before = (state.day, state.body, state.supplies)
        self.assertFalse(state.start_activity("stone_carry"))
        self.assertEqual(before, (state.day, state.body, state.supplies))
        self.assertFalse(card(state, "stone_carry")["available"])


def city_hero(flaw="devouring_blood"):
    route = routes.Route(flaw)
    route.go_to_city()
    return route


class CityWorkTests(unittest.TestCase):
    def test_walking_to_the_rumour_centre_reveals_the_settlement(self):
        state = ir3.start()
        rumor = next(row for row in state.map_rumors if row.definition_id == "rumor_rivergate_city")
        city = next(row for row in state.map_places if row.definition_id == "rivergate_city")
        # The authored offset is larger than ordinary sight: this was a dead end.
        from core.mecultivate.prototype_rules import distance
        from core.mecultivate import prototype_content as content
        gap = distance(rumor.area_x, rumor.area_y, city.x, city.y)
        self.assertGreater(gap, content.VISION_RADIUS)
        self.assertLess(gap, content.RUMORED_SETTLEMENT_SIGHT)
        state.x, state.y = rumor.area_x, rumor.area_y  # geometry fixture, no rumour known
        state._check_discoveries()
        self.assertNotIn("rivergate_city", state.known_places)
        route = city_hero()
        self.assertIn("rivergate_city", route.state.known_places)
        self.assertEqual(0, route.state.hungry_days_total)

    def test_job_board_shows_net_income_and_the_way_into_development(self):
        route = city_hero()
        state = route.state
        porter = next(row for row in state.jobs_view()["rows"] if row["id"] == "city_job_porter")
        self.assertEqual(1.6, porter["net"])
        self.assertIn("чистыми +1.6 после еды", porter["incomeLine"])
        self.assertTrue(porter["opens"].startswith("способ изучить «Уворот» · с уровня 2"))
        self.assertIn("Переписывать накладные · с уровня 4", porter["opens"])
        self.assertEqual(2, porter["opensAt"])
        self.assertTrue(state.start_job("city_job_porter").ok)
        self.assertIn("чистыми", state.presentation()["activeAction"]["costLine"])
        route.run(lambda: state.jobs.level("city_job_porter") == 1)
        self.assertIn("«Уворот»", state.presentation()["activeAction"]["nextResult"])
        supplies = state.supplies
        route.run(lambda: route.state.jobs.level("city_job_porter") == 2)
        state = route.state
        self.assertGreater(state.supplies, supplies)
        self.assertIn("source_porter_dodge", state.build.technique_progress.observed_sources)
        porter = next(row for row in state.jobs_view()["rows"] if row["id"] == "city_job_porter")
        self.assertNotIn("Уворот", porter["opens"])
        source = next(row for row in state.technique_source_views()
                      if row["id"] == "source_porter_dodge")
        self.assertEqual((10, 0), (source["days"], source["insight"]))

    def test_job_level_boundary_restore_does_not_repeat_the_opening(self):
        route = city_hero()
        state = route.state
        self.assertTrue(state.start_job("city_job_porter").ok)
        route.run(lambda: state.jobs.experience_of("city_job_porter") > 0
                  and state.jobs.level("city_job_porter") == 1
                  and state.jobs.progress("city_job_porter") > 0.95)
        first, second = state, clone(state)
        for hero in (first, second):
            for _ in range(40):
                hero.set_paused(False)
                hero.advance(.25)
        self.assertEqual(2, first.jobs.level("city_job_porter"))
        self.assertEqual(encode_state(first), encode_state(second))
        notes = [text for _, text in second.personal_log if "«Шаг между коробами»" in text]
        self.assertEqual(1, len(notes))

    def test_physician_card_says_what_each_named_vessel_means_for_the_flaw(self):
        expected = {"empty_qi_sea": ("даньтянь — закрыт изъяном", "кровь — совместим"),
                    "torn_meridians": ("даньтянь — ответ на изъян, с оговоркой",
                                       "кровь — совместим, с оговоркой"),
                    "devouring_blood": ("даньтянь — ответ на изъян",
                                        "кровь — ответ на изъян, с оговоркой")}
        for flaw, lines in expected.items():
            with self.subTest(flaw=flaw):
                state = city_hero(flaw).state
                card_ = next(row for row in state.current_activities()
                             if row["id"] == "city_physician")
                for line in lines:
                    self.assertIn(line, card_["currentResult"])

    def test_trial_food_requirement_is_the_real_consumption(self):
        state = ir3.start()
        need = breakthroughs.trial_food(state)
        self.assertEqual(72, need)
        state.supplies = need - 1
        met = {row["id"]: (row["met"], row["evidence"])
               for group in breakthroughs.readiness(state) for row in group["requirements"]}
        self.assertEqual((False, f"припасов {need - 1} из {need}"), met["supplies_for_trial"])
        # The double-food aid is extra food, not the trial's own.
        aid = next(row for row in breakthroughs.available_aids(state) if row["id"] == "aid_supplies")
        self.assertFalse(aid["available"])
        self.assertIn(f"Нужно {need + breakthroughs.AID_SUPPLIES_COST} припасов", aid["reason"])
        state.supplies = need + breakthroughs.AID_SUPPLIES_COST
        aid = next(row for row in breakthroughs.available_aids(state) if row["id"] == "aid_supplies")
        self.assertTrue(aid["available"])
        self.assertEqual("", aid["reason"])


class RouteTests(unittest.TestCase):
    def test_two_different_routes_reach_tempering_for_every_flaw(self):
        for flaw in FLAWS:
            with self.subTest(flaw=flaw):
                body_route, body = routes.route_body(flaw)
                mentor_route, mentor = routes.route_mentor(flaw)
                for route, row in ((body_route, body), (mentor_route, mentor)):
                    state = route.state
                    self.assertEqual(1, state.breakthrough.stage_index)
                    self.assertEqual(0, row["hungryDays"])
                    self.assertNotIn("bell_trial", state.activity_completion_counts)
                    self.assertLess(row["forageShare"], 1 / 3)
                    self.assertEqual(1, sum(1 for key in state.breakthrough.benefit_receipts
                                            if "tempering" in key))
                    after, before = row["tempering"]["after"], row["tempering"]["before"]
                    self.assertGreater(after["hp"], before["hp"])
                    self.assertGreater(after["attack"], before["attack"])
                    self.assertEqual(7300, row["tempering"]["extraLifeDays"])
                self.assertEqual("bones", body["vessel"])
                self.assertNotEqual(body["vessel"], mentor["vessel"])
                self.assertIn("study_body_limits", body_route.state.activity_completion_counts)
                self.assertIn("city_physician", mentor_route.state.activity_completion_counts)
                self.assertEqual(["block"], body["techniques"])
                self.assertEqual(["dodge"], mentor["techniques"])
                self.assertEqual(int(mentor["tempering"]["after"]["hp"]),
                                 mentor["tempering"]["fightHeroMaxHp"])

    def test_tempering_changes_the_same_seed_matrix(self):
        _, body = routes.route_body("empty_qi_sea")
        _, mentor = routes.route_mentor("empty_qi_sea")
        for row in (body, mentor):
            before, after = routes.same_seed_matrix(row["tempering"]["before"],
                                                    row["tempering"]["after"])
            self.assertGreaterEqual(after["wins"], before["wins"])
            self.assertGreater(after["remainingHp"], before["remainingHp"])
        before, after = routes.same_seed_matrix(mentor["tempering"]["before"],
                                                mentor["tempering"]["after"])
        self.assertLess(before["wins"], after["wins"])

    def test_routes_continue_identically_after_load_at_every_kind_of_step(self):
        cases = ((routes.route_body, "torn_meridians", (50.0, 200.0, 280.0, 320.0)),
                 (routes.route_mentor, "devouring_blood", (60.0, 100.0, 114.0, 125.0, 200.0)))
        for builder, flaw, days in cases:
            reference, _ = builder(flaw)
            for day in days:
                with self.subTest(route=builder.__name__, day=day):
                    restored, _ = builder(flaw, clone_at_day=day)
                    self.assertTrue(restored.cloned)
                    self.assertEqual(encode_state(reference.state), encode_state(restored.state))


if __name__ == "__main__":
    unittest.main()
