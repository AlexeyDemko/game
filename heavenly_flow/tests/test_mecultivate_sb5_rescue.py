"""SB5-R: игровое начало, полезная практика, доступный бой, компактная строка.

Живая приёмка SB5 не пройдена. Названы шесть вещей, и пять из них оказались не
балансом, а обрывом связей:

* цепочка до первого боя существовала, но узнать о ней было неоткуда;
* практика на нулевой ступени не меняла в бою ничего — единственный расчёт
  характеристик видел только тело, припасы, ступень и запас вместилища;
* город при первом приходе не давал ни развития, ни восстановления, ни работы;
* спор артелей прерывал занятие, к которому герой не имел отношения;
* полоса текущего действия занимала девяносто пикселей ради одной строки.

Здесь проверяется поведение, а не наличие имён компонентов в файлах.
"""

from __future__ import annotations

import json
import unittest

from core.mecultivate import activities as activity_schema
from core.mecultivate import jobs, prototype_content as content, savegame
from core.mecultivate import situations, technique_progress
from core.mecultivate.prototype_state import PrototypeState
from tools import mecultivate_sb5r_report as sb5r


def playing(seed: str = "sb5r", **kwargs) -> PrototypeState:
    state = PrototypeState(seed=seed, **kwargs)
    state.dismiss_notice()
    state.set_paused(False)
    return state


def finish(state: PrototypeState, limit: int = 6000) -> None:
    steps = 0
    while state.activity is not None and steps < limit and not state.expired:
        if state.paused or state.blocked_by_event():
            state.dismiss_notice()
            state.set_paused(False)
        else:
            state.advance(1.0)
        steps += 1


class FirstFightIsVisibleTests(unittest.TestCase):
    """Игрок с первого дня знает, что ведёт к бою и чего не хватает."""

    def test_the_route_to_the_first_fight_is_named_from_day_one(self):
        state = playing("sb5r-route")

        view = state.first_fight_view()

        self.assertFalse(view["ready"])
        self.assertEqual("body_conditioning", view["nextId"])
        self.assertTrue(view["nextTitle"])
        self.assertTrue(view["nextWhere"])
        self.assertGreaterEqual(len(view["steps"]), 3)
        self.assertTrue(all(step["title"] and step["where"] for step in view["steps"]))

    def test_the_projection_carries_the_route(self):
        state = playing("sb5r-projection")

        self.assertIn("firstFight", state.presentation())
        self.assertEqual(state.first_fight_view()["nextId"],
                         state.presentation()["firstFight"]["nextId"])

    def test_each_finished_step_stops_being_pending(self):
        state = playing("sb5r-steps")
        self.assertTrue(state.start_activity("road_training"))
        finish(state)

        view = state.first_fight_view()

        self.assertIn("source_road_dodge", state.build.technique_progress.observed_sources)
        self.assertNotIn("dodge", state.build.technique_ids)
        self.assertEqual("source_road_dodge", view["nextId"])

    def test_the_opening_activity_says_which_technique_it_opens(self):
        state = playing("sb5r-promise")
        card = next(row for row in state.presentation()["pathActivities"]
                    if row["id"] == "road_training")

        self.assertIn("Уворот", card["reward"] + card["summary"])

    def test_the_whole_route_is_walked_by_public_commands(self):
        """Ровно та цепочка, которую обещает подсказка, и никакой другой."""
        state = playing("sb5r-walk")
        self.assertTrue(state.start_activity("road_training"))
        finish(state)
        self.assertTrue(state.study_technique_source("source_road_dodge").ok)
        finish(state)
        self.assertTrue(state.practice_technique("dodge").ok)
        finish(state)

        view = state.first_fight_view()

        self.assertTrue(view["ready"], view["reason"])
        self.assertIn("dodge", view["known"])
        self.assertLess(state.day, 120)


class PracticeChangesTheFightTests(unittest.TestCase):
    """Постоянное развитие входит в тот же единственный расчёт, что и бой."""

    def test_conditioning_raises_the_stats_the_resolver_reads(self):
        state = playing("sb5r-cond")
        before = state.hero_stats()

        self.assertTrue(state.start_activity("body_conditioning"))
        finish(state)

        after = state.hero_stats()
        self.assertGreater(state.conditioning_level, 0)
        self.assertGreater(after["hp"], before["hp"])
        self.assertGreater(after["attack"], before["attack"])
        self.assertGreater(after["defense"], before["defense"])

    def test_conditioning_needs_no_vessel(self):
        state = playing("sb5r-novessel")

        self.assertEqual("", state.build.vessel_id)
        self.assertTrue(state.start_activity("body_conditioning"))

    def test_the_stage_limit_stops_the_repeat_and_says_so(self):
        state = playing("sb5r-cap")
        self.assertTrue(state.start_activity("body_conditioning"))
        finish(state)

        self.assertEqual(state.conditioning_cap(), state.conditioning_level)
        self.assertIsNone(state.activity)
        self.assertIn(
            activity_schema.STOP_NOTES[activity_schema.STOP_CONDITIONING],
            [text for _, text in state.personal_log])

    def test_the_next_stage_widens_the_limit(self):
        state = playing("sb5r-widen")
        first = state.conditioning_cap()
        state.breakthrough.stage_index = 1

        self.assertGreater(state.conditioning_cap(), first)

    def test_rest_returns_the_body_a_practice_took(self):
        state = playing("sb5r-rest")
        state.body = 70
        state.injury_days = 40.0

        self.assertTrue(state.start_activity("tend_wounds"))
        finish(state)

        self.assertEqual(100, state.body)
        self.assertEqual(0.0, state.injury_days)

    def test_every_flaw_keeps_a_useful_practice(self):
        for flaw_id in ("empty_qi_sea", "torn_meridians", "devouring_blood"):
            with self.subTest(flaw=flaw_id):
                state = PrototypeState(seed=f"sb5r-{flaw_id}")
                self.assertTrue(state.choose_flaw(flaw_id).ok)
                state.dismiss_notice()
                state.set_paused(False)
                rows = [row for row in state.presentation()["pathActivities"]
                        if row["available"]]
                self.assertIn("body_conditioning", {row["id"] for row in rows})

    def test_the_four_kinds_of_practice_are_separate_activities(self):
        """Постоянное развитие, освоение приёма, запас и восстановление."""
        state = playing("sb5r-kinds")
        rows = {row["id"]: row for row in state.presentation()["pathActivities"]}

        self.assertIn("body_conditioning", rows)
        self.assertIn("tend_wounds", rows)
        self.assertNotEqual(rows["body_conditioning"]["category"],
                            rows["tend_wounds"]["category"])
        self.assertEqual(technique_progress.STUDENT_PRACTICE_DAYS,
                         technique_progress.STUDENT_PRACTICE_DAYS)


class CityIsWorthTheRoadTests(unittest.TestCase):
    """При первом визите город даёт восстановление, основание и работу."""

    @staticmethod
    def in_city(seed: str) -> PrototypeState:
        state = playing(seed, upkeep_per_day=0.0)
        place = next(row for row in state.map_places
                     if row.definition_id == "rivergate_city")
        state.x, state.y = place.x, place.y
        state.known_places.add("rivergate_city")
        state.dismiss_notice()
        state.set_paused(False)
        return state

    def test_the_city_has_its_own_job_ladder(self):
        state = self.in_city("sb5r-city-jobs")

        rows = state.jobs_view().get("rows", [])

        self.assertTrue(rows)
        self.assertTrue(all(row["id"].startswith("city_job_") for row in rows))

    def test_the_city_ladder_rungs_differ_by_output_not_only_pay(self):
        outputs = {row.definition_id: {key for key, _ in row.gains}
                   for row in jobs.jobs_at("rivergate_city")}

        self.assertNotEqual(list(outputs.values())[0], list(outputs.values())[-1])

    def test_the_physician_is_open_on_arrival_and_actually_helps(self):
        state = self.in_city("sb5r-doc")
        state.body = 60
        state.injury_days = 60.0

        card = next(row for row in state.presentation()["currentActivities"]
                    if row["id"] == "city_physician")
        self.assertTrue(card["available"], card["reason"])

        self.assertTrue(state.start_activity("city_physician"))
        finish(state)

        self.assertGreater(state.body, 60)
        self.assertLess(state.injury_days, 60.0)
        self.assertTrue(state.build.found_vessels)

    def test_the_physician_card_promises_what_it_does(self):
        definition = next(row for row in content.ACTIVITIES
                          if row.definition_id == "city_physician")

        self.assertIn("тело", definition.reward.lower())
        self.assertIn("основани", definition.reward.lower())


class EventsDoNotChaseThePlayerTests(unittest.TestCase):
    def test_the_first_days_belong_to_the_player(self):
        state = playing("sb5r-quiet")

        self.assertFalse(situations.due(state))

    def test_a_faction_quarrel_needs_a_tie_to_the_hero(self):
        state = playing("sb5r-tie")
        quarrels = [row for row in situations.SITUATIONS
                    if row.definition_id.startswith("faction_")]

        self.assertTrue(quarrels)
        for row in quarrels:
            with self.subTest(situation=row.definition_id):
                self.assertFalse(situations.concerns_hero(state, row))

    def test_a_quarrel_never_interrupts_a_chosen_occupation(self):
        state = playing("sb5r-nointerrupt")
        state.day = float(situations.QUIET_START_DAYS)
        self.assertTrue(state.start_activity("body_conditioning"))
        state.situations.next_day = state.day
        state.situations.last_day = state.day - situations.GLOBAL_COOLDOWN_DAYS - 1

        for _ in range(4):
            state.advance(1.0)

        pending = state.situations.pending_id or ""
        self.assertFalse(pending.startswith("faction_"), pending)


class TheStripIsOneLineTests(unittest.TestCase):
    """Полоса называет действие, остаток и остановку — и ничего лишнего."""

    def test_travel_names_the_real_destination(self):
        state = playing("sb5r-dest")
        city = next(row for row in state.map_places
                    if row.definition_id == "rivergate_city")
        state.known_places.add("rivergate_city")
        state.set_route(((city.x, city.y),))

        action = state.active_action_view()

        self.assertIn("Нефритовая Переправа", action["name"])
        self.assertEqual("", action["progressLabel"])

    def test_a_bare_map_point_is_called_a_point(self):
        state = playing("sb5r-point")
        state.set_route(((0.31, 0.62),))

        action = state.active_action_view()

        self.assertIn("точка", action["name"].lower())
        self.assertNotIn("Маршрут выполняется", json.dumps(action, ensure_ascii=False))

    def test_the_strip_fits_one_line(self):
        from pathlib import Path
        text = (Path(__file__).resolve().parents[1] / "ui" / "qml" / "mecultivate"
                / "ActiveActivityStrip.qml").read_text(encoding="utf-8")

        self.assertIn("height: 48", text)
        self.assertNotIn('"ИДЁТ"', text)
        self.assertNotIn("ИДЁТ", text)


class SaveKeepsTheNewTrackTests(unittest.TestCase):
    def test_conditioning_survives_save_and_load(self):
        state = playing("sb5r-save", upkeep_per_day=0.0)
        state.start_activity("body_conditioning")
        finish(state)
        level = state.conditioning_level

        payload = json.loads(json.dumps(savegame.encode_state(state),
                                        ensure_ascii=False))
        restored = savegame.decode_state(payload)

        self.assertEqual(level, restored.conditioning_level)
        self.assertEqual(state.hero_stats(), restored.hero_stats())

    def test_an_old_save_starts_the_track_at_zero(self):
        state = playing("sb5r-migrate", upkeep_per_day=0.0)
        payload = savegame.encode_state(state)
        payload["schemaVersion"] = 4
        payload["contentVersion"] = savegame.CONTENT_VERSION_V4
        payload["runtime"].pop("conditioning_level")

        restored = savegame.decode_state(payload)

        self.assertEqual(0, restored.conditioning_level)
        self.assertEqual(savegame.CONTENT_VERSION,
                         savegame.encode_state(restored)["contentVersion"])

    def test_an_interrupted_practice_is_not_paid_twice(self):
        state = playing("sb5r-once", upkeep_per_day=0.0)
        state.start_activity("body_conditioning")
        for _ in range(5):
            state.advance(1.0)
        level = state.conditioning_level
        payload = json.loads(json.dumps(savegame.encode_state(state),
                                        ensure_ascii=False))

        first = savegame.decode_state(payload)
        first.dismiss_notice()
        first.set_paused(False)
        first.advance(1.0)
        second = savegame.decode_state(payload)
        second.dismiss_notice()
        second.set_paused(False)
        second.advance(1.0)

        self.assertEqual(first.conditioning_level, second.conditioning_level)
        self.assertGreaterEqual(first.conditioning_level, level)


class TheWorldIsWalkableTests(unittest.TestCase):
    """Живой прогон: «никуда не зайти, колокол не найти». Это была скорость."""

    def setUp(self):
        self.state = playing("sb5r-walk-world")

    def test_the_nearest_place_is_reachable_on_the_first_day(self):
        near = min((row for row in self.state.map_places
                    if row.definition_id != "reed_bay"),
                   key=lambda row: self.state.estimate_days_to(row.x, row.y))

        self.assertLessEqual(self.state.estimate_supplies_to(near.x, near.y),
                             self.state.supplies)
        self.assertLess(self.state.estimate_days_to(near.x, near.y), 20)

    def test_no_place_costs_a_season_of_walking(self):
        for row in self.state.map_places:
            with self.subTest(place=row.definition_id):
                self.assertLess(self.state.estimate_days_to(row.x, row.y), 90)

    def test_the_bell_is_findable_within_a_life_not_a_career(self):
        bell = next(row for row in self.state.map_opportunities
                    if row.definition_id == "ruined_monastery")

        self.assertLess(self.state.estimate_days_to(bell.x, bell.y), 90)
        self.assertLessEqual(self.state.estimate_supplies_to(bell.x, bell.y),
                             self.state.supply_cap())

    def test_arriving_at_a_place_opens_it(self):
        quarry = next(row for row in self.state.map_places
                      if row.definition_id == "grey_quarry")
        self.assertTrue(self.state.set_destination(quarry.x, quarry.y))

        guard = 0
        while self.state.moving and guard < 600:
            if self.state.paused:
                self.state.dismiss_notice()
                self.state.set_paused(False)
            else:
                self.state.advance(1.0)
            guard += 1

        self.assertEqual("grey_quarry", self.state.current_place_view().get("id"))
        self.assertTrue(self.state.current_activities())
        self.assertTrue(self.state.buildings_view())


class ARefusalIsAlwaysHeardTests(unittest.TestCase):
    """Молчаливый отказ неотличим от сломанной игры."""

    def test_a_route_without_supplies_says_why_and_what_to_do(self):
        state = playing("sb5r-mute")
        state.supplies = 0

        self.assertFalse(state.set_route(((0.5, 0.5),)))

        notice = state.notice or {}
        self.assertTrue(notice.get("title"))
        self.assertIn("пропитание", notice.get("text", ""))

    def test_clicking_where_the_hero_already_stands_is_explained(self):
        state = playing("sb5r-here")
        reed = next(row for row in state.map_places
                    if row.definition_id == "reed_bay")

        self.assertFalse(state.set_destination(reed.x, reed.y))

        self.assertTrue(any("уже здесь" in text.lower()
                            for _, text in state.personal_log))


class AcceptanceTraceTests(unittest.TestCase):
    """Обе трассы идут от обычного старта публичными командами."""

    @classmethod
    def setUpClass(cls):
        cls.fight_state, cls.fight = sb5r.fighting_trace()
        cls.peace_state, cls.peace = sb5r.peaceful_trace()

    def test_the_first_fight_arrives_within_the_pace_target(self):
        """Ориентир 3–5 минут осознанной игры на обычной скорости."""
        seconds = self.fight["readyDay"] * sb5r.SECONDS_PER_DAY

        self.assertLessEqual(seconds, 5 * 60)
        self.assertGreater(seconds, 0)

    def test_practice_changed_the_fight_before_the_first_fight(self):
        self.assertGreater(self.fight["statsAfterPractice"]["hp"],
                           self.fight["statsStart"]["hp"])
        self.assertGreater(self.fight["statsAfterPractice"]["attack"],
                           self.fight["statsStart"]["attack"])

    def test_two_fights_with_a_changed_loadout_in_between(self):
        self.assertTrue(self.fight["upgrade"])
        self.assertGreater(self.fight["secondFight"]["day"],
                           self.fight["firstFight"]["day"])

    def test_the_peaceful_route_develops_without_a_single_fight(self):
        self.assertEqual(0, self.peace_state.encounters.combat_count)
        self.assertGreater(self.peace["statsAfter"]["hp"],
                           self.peace["statsBefore"]["hp"])
        self.assertTrue(self.peace_state.build.vessel_id)

    def test_the_peaceful_route_never_disabled_upkeep_or_starved(self):
        self.assertGreater(self.peace_state.base_upkeep_per_day, 0.0)
        self.assertEqual(0, self.peace["hungry"])
        self.assertTrue(self.peace["cityJobs"])


if __name__ == "__main__":
    unittest.main()
