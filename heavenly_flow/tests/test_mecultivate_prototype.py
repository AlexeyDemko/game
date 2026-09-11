"""Checks for the in-place MeCultivate playable build.

These exist so a session can end without launching the game by hand. Every case
corresponds to a line in the milestones of
docs/actual/MECULTIVATE_PROTOTYPE_PLAN_ACTUAL.md.
"""

from __future__ import annotations

import json
import unittest

from core.mecultivate import prototype_content as content
from core.mecultivate import prototype_rules as rules
from core.mecultivate import situations
from core.mecultivate.prototype_state import PrototypeState


def world(seed: str, **kwargs) -> PrototypeState:
    """Сценарий про мир, а не про еду.

    Эти проверки меряют смену времён года, срок чужого решения, длину дороги и
    границу знания. Кормить героя они не обязаны, поэтому содержание объявлено
    нулевым — это честнее, чем незаметно подкладывать ему припасы.
    """
    return PrototypeState(seed=seed, upkeep_per_day=0.0, **kwargs)


def run(state: PrototypeState, seconds: float, slice_seconds: float) -> None:
    """Raw time. Anything that pauses the world stops this on purpose."""
    steps = int(round(seconds / slice_seconds))
    for _ in range(steps):
        state.advance(slice_seconds)


def travel(state: PrototypeState, limit_days: float = 900.0) -> None:
    """Time as a player spends it: read the notice, close it, keep walking."""
    guard = 0
    while state.moving and state.day < limit_days and guard < 5000:
        if state.paused and not state.blocked_by_event():
            state.dismiss_notice()
            state.set_paused(False)
        elif answer_situation(state):
            state.set_paused(False)
        state.advance(1.0)
        guard += 1


def place_hero(state: PrototypeState, x: float, y: float) -> None:
    state.x, state.y = x, y


def answer_situation(state) -> bool:
    """Ответить на свободный случай исходом по умолчанию."""
    notice = state.notice or {}
    if notice.get("kind") != "situation":
        return False
    definition = situations.situation(notice.get("situationId", ""))
    if definition is None:
        return False
    state.resolve_decision(situations.fallback_choice(definition, state).choice_id)
    return True

def clear(state: PrototypeState) -> None:
    """Close whatever card is open and let time run again."""
    answer_situation(state)
    state.dismiss_notice()
    state.set_paused(False)


def with_rumors(seed: str) -> PrototypeState:
    """A state that already talked to people, for tests about what comes after."""
    state = world(seed)
    clear(state)
    for rumor in content.RUMORS:
        state.learn_rumor(rumor.definition_id)
    return state


class TravelTests(unittest.TestCase):
    def setUp(self) -> None:
        self.state = world("test")
        self.state.set_paused(False)

    def test_travel_ends_exactly_at_destination(self):
        self.state.set_destination(0.500, 0.580)
        travel(self.state)
        self.assertFalse(self.state.moving)
        self.assertIsNone(self.state.destination)
        self.assertAlmostEqual(self.state.x, 0.500, places=6)
        self.assertAlmostEqual(self.state.y, 0.580, places=6)

    def test_new_destination_starts_from_current_position(self):
        self.state.set_destination(0.500, 0.580)
        run(self.state, 30.0, 1.0)
        moved_x, moved_y = self.state.x, self.state.y
        self.assertNotAlmostEqual(moved_x, content.START_POSITION[0], places=4)

        self.state.set_destination(0.300, 0.700)
        self.assertAlmostEqual(self.state.x, moved_x, places=9)
        self.assertAlmostEqual(self.state.y, moved_y, places=9)

    def test_stop_keeps_position_and_time(self):
        # Цель нарочно дальше дневного перехода: проверяется остановка на ходу,
        # а не поведение после прибытия.
        self.state.set_destination(0.720, 0.560)
        run(self.state, 4.0, 1.0)
        day, x, y = self.state.day, self.state.x, self.state.y
        self.state.stop_travel()
        self.assertAlmostEqual(self.state.x, x, places=9)
        self.assertAlmostEqual(self.state.y, y, places=9)

        run(self.state, 10.0, 1.0)
        self.assertAlmostEqual(self.state.x, x, places=9)
        self.assertAlmostEqual(self.state.y, y, places=9)
        self.assertAlmostEqual(self.state.day, day + 10.0, places=6)

    def test_terrain_slows_by_its_coefficient(self):
        distances = {}
        for kind, point in (("road", (0.446, 0.612)), ("land", (0.300, 0.480)), ("hills", (0.220, 0.180))):
            state = world("terrain")
            state.set_paused(False)
            place_hero(state, *point)
            self.assertEqual(rules.terrain_at(state.x, state.y), kind)
            start = (state.x, state.y)
            state.set_destination(min(0.999, point[0] + 0.12), point[1])
            state.advance(2.0)
            distances[kind] = rules.distance(start[0], start[1], state.x, state.y)

        self.assertAlmostEqual(distances["land"] / distances["road"],
                               content.TERRAIN_SPEED["land"], places=3)
        self.assertAlmostEqual(distances["hills"] / distances["road"],
                               content.TERRAIN_SPEED["hills"], places=3)

    def test_route_price_is_visible_before_paying(self):
        estimate = self.state.estimate_days_to(0.500, 0.580)
        self.state.set_destination(0.500, 0.580)
        travel(self.state)
        self.assertFalse(self.state.moving)
        self.assertAlmostEqual(self.state.day, estimate, delta=estimate * 0.05)

    def test_mount_speeds_the_road_and_the_land_but_never_the_hills(self):
        for kind, point in (("road", (0.446, 0.612)), ("land", (0.300, 0.480)), ("hills", (0.220, 0.180))):
            plain = rules.units_per_day(point[0], point[1], mount=False)
            mounted = rules.units_per_day(point[0], point[1], mount=True)
            if kind == "hills":
                self.assertAlmostEqual(plain, mounted, places=9)
            else:
                self.assertGreater(mounted, plain)


class TimeTests(unittest.TestCase):
    def test_pause_stops_the_day_and_keeps_no_debt(self):
        state = world("pause")
        state.set_destination(0.500, 0.580)
        state.set_paused(True)
        run(state, 50.0, 1.0)
        self.assertEqual(state.day, 0.0)

        state.set_paused(False)
        state.advance(1.0)
        self.assertAlmostEqual(state.day, 1.0, places=6)

    def test_same_seed_survives_a_different_advance_slicing(self):
        coarse = world("determinism")
        fine = world("determinism")
        for state, slice_seconds in ((coarse, 1.0), (fine, 0.25)):
            state.set_paused(False)
            state.set_destination(0.500, 0.580)
            run(state, 32.0, slice_seconds)
            state.set_destination(0.220, 0.320)
            run(state, 64.0, slice_seconds)
            state.stop_travel()
            run(state, 16.0, slice_seconds)
        self.assertEqual(coarse.snapshot(), fine.snapshot())

    def test_season_turns_every_ninety_days(self):
        state = world("season")
        state.set_paused(False)
        self.assertEqual(state.season, content.SEASONS[0])
        run(state, 91.0, 1.0)
        self.assertEqual(state.season, content.SEASONS[1])
        self.assertTrue(any(content.SEASONS[1] in text for _, text in state.personal_log))

    def test_expected_lifespan_is_one_knob(self):
        short = world("life")
        self.assertEqual(int(short.remaining_days()),
                         (content.EXPECTED_LIFESPAN_YEARS - content.START_AGE_YEARS) * content.DAYS_PER_YEAR)
        long_life = world("life", lifespan_years=45)
        self.assertEqual(int(long_life.remaining_days()),
                         (45 - content.START_AGE_YEARS) * content.DAYS_PER_YEAR)

    def test_time_has_no_player_controlled_multiplier(self):
        state = world("speed")
        self.assertFalse(hasattr(state, "set_speed"))
        self.assertNotIn("speed", state.presentation())

    def test_activity_uses_its_fixed_fast_rate_without_a_speed_control(self):
        state = world("activity-rate")
        clear(state)
        self.assertTrue(state.start_activity("qi_meditation"))
        state.advance(1.0)
        self.assertAlmostEqual(content.ACTIVITY_DAYS_PER_REAL_SECOND,
                               state.activity["days_done"], delta=content.TICK_DAYS)


class KnowledgeTests(unittest.TestCase):
    def test_waypoint_fires_once_and_explores_the_map(self):
        state = world("knowledge")
        state.set_paused(False)
        explored_before = len(state.explored_cells)
        state.set_destination(0.500, 0.580)
        travel(state)
        self.assertIn("wp_milestone", state.seen_waypoints)
        self.assertGreater(len(state.explored_cells), explored_before)

        clear(state)
        state.set_destination(0.300, 0.700)
        travel(state)
        notes = [text for _, text in state.personal_log if text.startswith("Верстовой")]
        self.assertEqual(len(notes), 1)

    def test_rumor_gives_an_area_and_never_the_true_point(self):
        state = with_rumors("rumor")
        payload = state.presentation()
        self.assertEqual(len(payload["rumors"]), len(content.RUMORS))
        for view in payload["rumors"]:
            rumor = next(row for row in content.RUMORS if row.definition_id == view["id"])
            targets = content.PLACES if rumor.target_kind == "place" else content.OPPORTUNITIES
            truth = next(row for row in targets if row.definition_id == rumor.opportunity_id)
            offset = rules.distance(view["areaX"], view["areaY"], truth.x, truth.y)
            self.assertGreater(offset, 0.01, view["id"])
            self.assertGreaterEqual(view["areaRadius"], content.NARROWED_AREA_RADIUS)

    def test_unknown_place_is_absent_from_presentation(self):
        state = world("hidden")
        ids = {row["id"] for row in state.presentation()["places"]}
        self.assertNotIn("ruined_monastery", ids)
        self.assertNotIn("spirit_spring", ids)
        self.assertNotIn("road_cache", ids)
        blob = json.dumps(state.presentation(), ensure_ascii=False)
        self.assertNotIn("0.17", blob)  # истинная широта монастыря
        self.assertNotIn("pressure_eastern_spring", blob)
        self.assertNotIn("rival", blob.lower())
        self.assertNotIn("Ли Шэнь", blob)

    def test_truth_and_knowledge_are_separate_aggregates(self):
        state = world("layers")
        self.assertEqual("available", state.world_truth.opportunity_status["spirit_spring"])
        self.assertEqual("hidden", state.knowledge.opportunity_state["spirit_spring"])
        state.learn_rumor("rumor_spring")
        self.assertEqual("available", state.world_truth.opportunity_status["spirit_spring"])
        self.assertEqual("rumored", state.knowledge.opportunity_state["spirit_spring"])

    def test_direct_exploration_finds_the_place_without_a_clue(self):
        state = with_rumors("direct")
        monastery = next(row for row in content.OPPORTUNITIES if row.definition_id == "ruined_monastery")
        # С юго-запада, чтобы не задеть радиус второго следа: проверяется именно
        # прямое исследование, а не тропа.
        place_hero(state, monastery.x - 0.008, monastery.y - 0.008)
        state.advance(1.0)
        self.assertEqual(state.opportunity_state["ruined_monastery"], "discovered")
        self.assertEqual(state.discovery_source["ruined_monastery"], "прямым исследованием")
        self.assertFalse(state.found_clues)

    def test_clue_narrows_the_search_and_widens_the_discovery(self):
        state = with_rumors("clue")
        clue = content.CLUES[0]
        wide = state.presentation()["rumors"][0]["areaRadius"]

        place_hero(state, clue.x, clue.y)
        state.advance(1.0)
        self.assertIn(clue.definition_id, state.found_clues)

        narrowed = state.presentation()["rumors"][0]
        self.assertTrue(narrowed["narrowed"])
        self.assertLess(narrowed["areaRadius"], wide)

        monastery = next(row for row in content.OPPORTUNITIES if row.definition_id == "ruined_monastery")
        place_hero(state, monastery.x + 0.030, monastery.y)  # дальше прямого радиуса
        clear(state)
        state.advance(1.0)
        self.assertEqual(state.opportunity_state["ruined_monastery"], "discovered")
        self.assertEqual(state.discovery_source["ruined_monastery"], "по следу")


class WorldTests(unittest.TestCase):
    def test_encounter_stops_the_world_until_it_is_answered(self):
        state = world("encounter")
        state.set_paused(False)
        place_hero(state, *content.ENCOUNTER_POSITION)
        state.advance(1.0)

        self.assertTrue(state.blocked_by_event())
        self.assertTrue(state.paused)
        day = state.day
        run(state, 30.0, 1.0)
        self.assertEqual(state.day, day)

        self.assertTrue(state.resolve_encounter("avoid"))
        self.assertFalse(state.blocked_by_event())
        self.assertEqual(int(state.day - day), content.ENCOUNTER_AVOID_DAYS)

    def test_anonymous_pressure_changes_known_spring_on_its_deadline(self):
        state = with_rumors("pressure")
        deadline = next(row.arrival_day for row in content.WORLD_PRESSURES
                        if row.target_id == "spirit_spring")
        run(state, deadline - 1, 1.0)
        self.assertEqual(state.world_truth.opportunity_status["spirit_spring"], "available")
        self.assertEqual(state.opportunity_state["spirit_spring"], "rumored")  # услышан, но не найден

        run(state, 2.0, 1.0)
        self.assertEqual(state.world_truth.opportunity_status["spirit_spring"], "claimed")
        # The consequence becomes known, but a rumor never turns into exact map
        # coordinates merely because somebody else got there first.
        self.assertEqual(state.opportunity_state["spirit_spring"], "rumored")
        self.assertIn("spirit_spring", state.knowledge.known_world_changes)
        self.assertFalse(state.paused)
        self.assertIn("Место изменилось",
                      state.presentation()["travelFeedback"]["title"])
        payload = state.presentation()
        self.assertNotIn("spirit_spring", {row["id"] for row in payload["places"]})
        self.assertEqual(1, len(payload["worldChanges"]))
        self.assertNotIn("pressure_eastern_spring", json.dumps(payload, ensure_ascii=False))

    def test_finding_a_claimed_place_reveals_the_place_but_not_the_actor(self):
        state = world("late-discovery")
        clear(state)
        deadline = next(row.arrival_day for row in content.WORLD_PRESSURES
                        if row.target_id == "mirror_pond")
        run(state, deadline + 1, 1.0)
        pond = next(row for row in content.OPPORTUNITIES if row.definition_id == "mirror_pond")
        place_hero(state, pond.x, pond.y)
        state.advance(1.0)

        self.assertEqual("changed", state.opportunity_state["mirror_pond"])
        view = next(row for row in state.presentation()["places"] if row["id"] == "mirror_pond")
        self.assertEqual("changed", view["state"])
        blob = json.dumps(state.presentation(), ensure_ascii=False)
        self.assertNotIn("pressure_mirror_stones", blob)

    def test_two_anonymous_pressures_contest_different_places(self):
        self.assertGreaterEqual(len(content.WORLD_PRESSURES), 2)
        self.assertEqual(len(content.WORLD_PRESSURES),
                         len({row.definition_id for row in content.WORLD_PRESSURES}))
        self.assertGreaterEqual(len({row.target_id for row in content.WORLD_PRESSURES}), 2)
        state = world("pressure-truth")
        clear(state)
        run(state, max(row.arrival_day for row in content.WORLD_PRESSURES) + 1, 1.0)
        self.assertTrue(all(row.result == "claimed" for row in state.world_truth.pressures.values()))
        self.assertEqual([], state.presentation()["worldChanges"])

    def test_spring_taken_in_time_shortens_the_bell_trial_and_blocks_pressure(self):
        state = with_rumors("spring")
        spring = next(row for row in content.OPPORTUNITIES if row.definition_id == "spirit_spring")
        place_hero(state, spring.x, spring.y)
        state.advance(1.0)
        self.assertEqual(state.opportunity_state["spirit_spring"], "discovered")

        clear(state)
        self.assertEqual(state.bell_trial_days(), content.BELL_TRIAL_DAYS)
        self.assertTrue(state.start_activity("absorb_spring"))
        run(state, 121.0, 1.0)

        self.assertTrue(state.spring_reserve)
        self.assertEqual(state.bell_trial_days(), content.BELL_TRIAL_DAYS_WITH_SPRING)
        self.assertEqual(state.opportunity_state["spirit_spring"], "resolved")

        clear(state)
        deadline = next(row.arrival_day for row in content.WORLD_PRESSURES
                        if row.target_id == "spirit_spring")
        run(state, deadline, 1.0)
        pressure = next(row for row in state.world_truth.pressures.values()
                        if row.target_id == "spirit_spring")
        self.assertEqual(pressure.result, "missed")

    def test_interrupted_activity_keeps_the_days_it_cost(self):
        state = with_rumors("interrupt")
        spring = next(row for row in content.OPPORTUNITIES if row.definition_id == "spirit_spring")
        place_hero(state, spring.x, spring.y)
        state.advance(1.0)
        clear(state)

        state.start_activity("absorb_spring")
        run(state, 10.0, 1.0)
        age = state.age_days
        state.stop_activity()

        self.assertIsNone(state.activity)
        self.assertGreaterEqual(state.activity_progress["absorb_spring"], 9.0)
        self.assertEqual(state.age_days, age)
        self.assertFalse(state.spring_reserve)

        state.start_activity("absorb_spring")
        self.assertGreaterEqual(state.activity["days_done"], 9.0)

    def test_mount_is_found_at_the_quarry_and_the_cache_feeds(self):
        state = world("finds")
        state.set_paused(False)
        place_hero(state, 0.500, 0.580)
        state.advance(1.0)
        self.assertTrue(state.mount)
        self.assertEqual(state.opportunity_state["quarry_mount"], "resolved")

        supplies = state.supplies
        cache = next(row for row in content.OPPORTUNITIES if row.definition_id == "road_cache")
        place_hero(state, cache.x, cache.y)
        clear(state)
        state.advance(1.0)
        self.assertGreater(state.supplies, supplies)
        self.assertEqual(state.discovery_source["road_cache"], "без всякого слуха")

    def test_hidden_hermit_notes_create_leads_without_a_quest_chain(self):
        state = world("hermit")
        clear(state)
        court = next(row for row in content.OPPORTUNITIES if row.definition_id == "hermit_court")
        place_hero(state, court.x, court.y)
        state.advance(1.0)
        clear(state)
        self.assertTrue(state.start_activity("read_hermit_notes"))
        run(state, 46.0, 1.0)

        self.assertIn("rumor_bell", state.known_rumors)
        self.assertIn("rumor_iron_grove", state.known_rumors)
        self.assertEqual("resolved", state.opportunity_state["hermit_court"])


class SerializationTests(unittest.TestCase):
    def test_presentation_is_serializable_and_has_no_objects(self):
        state = world("presentation")
        state.set_paused(False)
        state.set_destination(0.500, 0.580)
        run(state, 40.0, 1.0)
        payload = state.presentation()
        json.dumps(payload)  # QVariantMap conversion fails silently on anything else
        for key, value in payload.items():
            self.assertIsInstance(key, str)
            self.assertIsInstance(value, (str, int, float, bool, list, dict), key)


class ContentTests(unittest.TestCase):
    def test_waypoints_break_every_long_stretch_of_the_authored_route(self):
        """At one day per second an empty stretch over 45 days reads as dead air."""
        legs = (
            ((0.300, 0.700), (0.500, 0.580)),
            ((0.500, 0.580), (0.330, 0.252)),
            ((0.500, 0.580), (0.610, 0.482)),
            ((0.610, 0.482), (0.716, 0.482)),
        )
        for start, end in legs:
            marks = [0.0]
            for waypoint in content.WAYPOINTS:
                t = _projection(start, end, (waypoint.x, waypoint.y))
                if 0.0 <= t <= 1.0 and _distance_to_line(start, end, (waypoint.x, waypoint.y)) <= waypoint.radius:
                    marks.append(t)
            marks.append(1.0)
            marks.sort()
            total = rules.estimate_travel_days(start[0], start[1], end[0], end[1])
            for index in range(len(marks) - 1):
                gap = (marks[index + 1] - marks[index]) * total
                self.assertLessEqual(round(gap), 45, f"{start} → {end}: пустой участок {gap:.0f} дн.")

    def test_every_definition_has_a_stable_unique_id(self):
        ids = ([row.definition_id for row in content.PLACES]
               + [row.definition_id for row in content.WAYPOINTS]
               + [row.definition_id for row in content.OPPORTUNITIES]
               + [row.definition_id for row in content.WORLD_PRESSURES]
               + [row.definition_id for row in content.RUMORS]
               + [row.definition_id for row in content.CLUES]
               + [row.definition_id for row in content.ACTIVITIES])
        self.assertEqual(len(ids), len(set(ids)))
        self.assertTrue(all(row and row.strip() == row for row in ids))

    def test_the_spring_pressure_leaves_room_to_contest_it(self):
        """A deadline the player cannot reach in time is a cutscene, not a race."""
        spring = next(row for row in content.OPPORTUNITIES if row.definition_id == "spirit_spring")
        by_road = (rules.estimate_travel_days(*content.START_POSITION, 0.610, 0.482)
                   + rules.estimate_travel_days(0.610, 0.482, spring.x, spring.y))
        activity = next(row for row in content.ACTIVITIES if row.definition_id == "absorb_spring")
        deadline = next(row.arrival_day for row in content.WORLD_PRESSURES
                        if row.target_id == "spirit_spring")
        self.assertLess(by_road + activity.days, deadline)

    def test_content_has_multiple_independent_opportunities_and_answers(self):
        self.assertGreaterEqual(len(content.OPPORTUNITIES), 8)
        answer_places = {row.place_id for row in content.ACTIVITIES
                         if row.definition_id in {"bell_trial", "iron_bark_trial"}}
        self.assertEqual({"ruined_monastery", "iron_grove"}, answer_places)
        rumored = {row.opportunity_id for row in content.RUMORS}
        self.assertGreaterEqual(len(rumored), 3)
        self.assertGreaterEqual(len({row.definition_id for row in content.OPPORTUNITIES} - rumored), 3)
        opportunities = {row.definition_id: row for row in content.OPPORTUNITIES}
        for pressure in content.WORLD_PRESSURES:
            self.assertIn(pressure.target_id, opportunities)
            self.assertEqual(opportunities[pressure.target_id].deadline_day, pressure.arrival_day)


def _opportunity_of(rumor_id: str) -> str:
    return next(row.opportunity_id for row in content.RUMORS if row.definition_id == rumor_id)


def _projection(start, end, point) -> float:
    dx, dy = end[0] - start[0], end[1] - start[1]
    length_sq = dx * dx + dy * dy
    if length_sq <= 0:
        return 0.0
    return ((point[0] - start[0]) * dx + (point[1] - start[1]) * dy) / length_sq


def _distance_to_line(start, end, point) -> float:
    t = max(0.0, min(1.0, _projection(start, end, point)))
    x = start[0] + (end[0] - start[0]) * t
    y = start[1] + (end[1] - start[1]) * t
    return rules.distance(x, y, point[0], point[1])


if __name__ == "__main__":
    unittest.main()


class FlawTests(unittest.TestCase):
    """P2: изъян как правило, а не как штраф."""

    def test_ordinary_meditation_fails_the_same_way_every_time(self):
        for seed in ("flaw-a", "flaw-b", "flaw-c"):
            state = world(seed)
            clear(state)
            self.assertTrue(state.start_activity("qi_meditation"))
            run(state, 81.0, 1.0)

            self.assertEqual(state.meditation_attempts, 1)
            self.assertTrue(state.flaw_understood)
            self.assertGreater(state.injury_days, 0)
            self.assertNotIn("qi_meditation", state.activity_progress)
            self.assertTrue(any(content.FLAW_FAILURE_NOTE in text for _, text in state.personal_log))

    def test_meditation_needs_no_place_but_the_body_path_does(self):
        state = world("where")
        offered = {row["id"] for row in state.available_activities()}
        self.assertIn("qi_meditation", offered)
        self.assertNotIn("bell_trial", offered)
        self.assertFalse(state.start_activity("bell_trial"))

    def test_bell_trial_answers_the_flaw_and_life_continues(self):
        state = with_rumors("bell")
        monastery = next(row for row in content.OPPORTUNITIES if row.definition_id == "ruined_monastery")
        place_hero(state, monastery.x, monastery.y)
        state.advance(1.0)
        clear(state)

        before_limit = state.lifespan_expectation_days
        self.assertTrue(state.start_activity("bell_trial"))
        run(state, content.BELL_TRIAL_DAYS + 1.0, 1.0)

        self.assertEqual(state.body_tempering, 1)
        self.assertTrue(state.body_answer_found)
        self.assertEqual(state.lifespan_expectation_days, before_limit)
        self.assertEqual(state.breakthrough.stage_index, 0)
        self.assertEqual(state.ending, "")
        self.assertFalse(state.expired)

    def test_spring_reserve_actually_shortens_the_trial_in_days(self):
        state = with_rumors("shorter")
        monastery = next(row for row in content.OPPORTUNITIES if row.definition_id == "ruined_monastery")
        place_hero(state, monastery.x, monastery.y)
        state.advance(1.0)
        clear(state)
        state.spring_reserve = True

        state.start_activity("bell_trial")
        run(state, content.BELL_TRIAL_DAYS_WITH_SPRING + 1.0, 1.0)
        self.assertTrue(state.body_answer_found)
        self.assertLess(state.day, content.BELL_TRIAL_DAYS)

    def test_iron_grove_is_a_second_independent_answer(self):
        state = with_rumors("grove-answer")
        grove = next(row for row in content.OPPORTUNITIES if row.definition_id == "iron_grove")
        place_hero(state, grove.x, grove.y)
        state.advance(1.0)
        clear(state)

        self.assertTrue(state.start_activity("iron_bark_trial"))
        run(state, 250.0, 1.0)

        self.assertTrue(state.body_answer_found)
        self.assertEqual(state.opportunity_state["iron_grove"], "resolved")
        self.assertNotEqual(state.opportunity_state["ruined_monastery"], "resolved")
        self.assertEqual(state.ending, "")


class TalkTests(unittest.TestCase):
    """P2: знание приходит от людей, а не из воздуха."""

    def test_nothing_is_known_at_the_start_except_the_flaw(self):
        state = world("silent")
        payload = state.presentation()
        self.assertEqual(payload["rumors"], [])
        self.assertEqual(payload["notice"]["kind"], "intro")
        self.assertTrue(all(row == "hidden" for row in state.opportunity_state.values()))

    def test_a_conversation_costs_days_and_yields_one_rumor(self):
        """Расспрос стоит дней и кончается одним слухом, а не месяцем.

        Раньше это были тридцать шесть дней ради одной строки. Теперь разговор
        короткий, но открывает его работа: спрашивают у того, кого уже знают.
        """
        state = world("talk")
        clear(state)
        state.activity_mastery_xp["riverwork"] = 400
        self.assertTrue(state.start_activity("talk_reed_bay"))
        days = next(row.days for row in content.ACTIVITIES
                    if row.definition_id == "talk_reed_bay")
        run(state, days + 1.0, 1.0)

        self.assertIn("rumor_bell", state.known_rumors)
        self.assertEqual(state.opportunity_state["ruined_monastery"], "rumored")
        self.assertLessEqual(state.day, 10.0)
        self.assertNotIn("talk_reed_bay", {row["id"] for row in state.available_activities()})

    def test_the_ford_conversation_warns_about_the_ambush(self):
        state = world("ford")
        clear(state)
        place_hero(state, 0.610, 0.482)
        self.assertTrue(state.start_activity("talk_ford"))
        run(state, 32.0, 1.0)
        self.assertTrue(state.encounter_warned)
        self.assertIn("rumor_iron_grove", state.known_rumors)


class EndingTests(unittest.TestCase):
    def test_the_old_day_limit_no_longer_ends_a_living_character(self):
        state = world("idle")
        clear(state)
        run(state, 902.0, 1.0)
        self.assertEqual(state.ending, "")
        self.assertFalse(state.expired)
        self.assertGreater(state.remaining_days(), 0)

    def test_summary_names_the_chain_of_causes(self):
        state = with_rumors("summary")
        monastery = next(row for row in content.OPPORTUNITIES if row.definition_id == "ruined_monastery")
        place_hero(state, monastery.x, monastery.y)
        state.advance(1.0)
        clear(state)
        state.start_activity("bell_trial")
        run(state, content.BELL_TRIAL_DAYS + 1.0, 1.0)

        # Хроника проверяется по звеньям цепи, а не по формулировкам: текст
        # переписывается, а причины остаются те же.
        text = " ".join(state.build_summary()).lower()
        self.assertIn("прожито", text)
        self.assertIn("монастырь найден", text)
        self.assertIn("медитаци", text)
        self.assertIn("даньтянь", text)

    def test_telemetry_is_complete_and_serializable(self):
        state = world("telemetry")
        clear(state)
        run(state, 120.0, 1.0)
        payload = state.telemetry()
        json.dumps(payload, ensure_ascii=False)
        for key in ("seed", "ending", "gameDays", "realSeconds", "shareMoving", "shareActivity",
                    "sharePaused", "routesSet", "longestQuietDays", "monasterySource",
                    "encounterChoice", "meditationAttempts", "bodyAnswer", "mount", "summary",
                    "worldChanges", "truthChanges", "discoveredOpportunities",
                    "resolvedOpportunities"):
            self.assertIn(key, payload)
        self.assertGreater(payload["realSeconds"], 0)


class CombatTests(unittest.TestCase):
    def test_the_fight_runs_through_the_campaign_combat_system(self):
        state = world("fight")
        clear(state)
        place_hero(state, *content.ENCOUNTER_POSITION)
        state.advance(1.0)
        self.assertTrue(state.blocked_by_event())

        self.assertTrue(state.resolve_encounter("fight"))
        self.assertEqual("prepare", state.combat_phase)
        self.assertTrue(state.start_combat("balanced", "defeat", ()))
        self.assertIn(state.combat_result, ("победа", "поражение", "отступление"))
        self.assertTrue(any("обменов" in text for _, text in state.personal_log))

    def test_force_comparison_matches_measured_outcomes(self):
        """Метки калиброваны по реальным исходам, а не по ощущению."""
        fresh = world("cmp")
        self.assertEqual(fresh.force_comparison(), "силы примерно равны")

        injured = world("cmp")
        injured.injury_days = 30
        self.assertEqual(injured.force_comparison(), "против тебя нет шансов")

        tempered = world("cmp")
        tempered.breakthrough.stage_index = 1
        self.assertEqual(tempered.force_comparison(), "ты явно сильнее")
