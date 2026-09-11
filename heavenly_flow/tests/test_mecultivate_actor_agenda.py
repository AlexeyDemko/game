from __future__ import annotations

import json
import unittest

from core.mecultivate.prototype_state import PrototypeState
from core.mecultivate.prototype_world import DISCOVERED, TRUTH_AVAILABLE


def meet_first_actor(state: PrototypeState, target_id: str):
    pressure = next(row for row in state.world_truth.pressures.values()
                    if row.target_id == target_id)
    state.opportunity_state[target_id] = DISCOVERED
    state.day = float(pressure.arrival_day)
    state._check_world_changes()
    actor = state.actors.actor_for_pressure(pressure.definition_id)
    state.notice = None
    place = state._world_location(target_id)
    state.x, state.y = place.x, place.y
    state._check_actor_meetings()
    return actor


def send_actor_to_competition(state: PrototypeState, target_id: str = "mirror_pond"):
    actor = meet_first_actor(state, target_id)
    state.resolve_decision("actor_leave")
    competition_id = actor.leg.destination_id
    state.opportunity_state[competition_id] = DISCOVERED
    state.notice = None
    state.day = float(actor.leg.arrive_day)
    state._check_actor_agendas()
    return actor, competition_id


def create_debt(state: PrototypeState, target_id: str = "spirit_spring"):
    state.supplies = 100
    actor = meet_first_actor(state, target_id)
    state.resolve_decision("actor_bargain")
    relation = state.relationships.known(actor.actor_id)
    return actor, relation, relation.obligations[0]


class ActorAgendaTests(unittest.TestCase):
    def test_initial_pressure_is_a_real_seeded_map_leg(self):
        state = PrototypeState("b5b-real-leg")
        self.assertEqual(2, state.telemetry()["actorTravelLegs"])
        for actor in state.actors.actors.values():
            self.assertIsNotNone(state._world_location(actor.home_place_id))
            for target_id in actor.definition.agenda_targets:
                self.assertIsNotNone(state._world_location(target_id))
            self.assertEqual("first_claim", actor.leg.purpose)
            self.assertEqual(actor.home_place_id, actor.leg.from_place_id)
            self.assertEqual(actor.target_id, actor.leg.destination_id)
            self.assertEqual(actor.arrival_day, actor.leg.arrive_day)
            self.assertEqual(
                state._actor_travel_days(actor.home_place_id, actor.target_id),
                actor.leg.arrive_day - actor.leg.depart_day,
            )

    def test_known_actor_announces_one_secondary_competition_route(self):
        state = PrototypeState("b5b-secondary")
        actor = meet_first_actor(state, "mirror_pond")

        self.assertTrue(state.resolve_decision("actor_leave"))

        self.assertEqual("competition", actor.leg.purpose)
        self.assertEqual(1, actor.competition_count)
        self.assertIn("ожидаемое прибытие", actor.known_agenda)
        self.assertIn(state._place_name(actor.leg.destination_id), actor.known_agenda)

    def test_competition_claims_a_second_place_and_can_be_contested(self):
        state = PrototypeState("b5b-contest")
        state.supplies = 50
        actor, target_id = send_actor_to_competition(state)
        place = state._world_location(target_id)

        self.assertEqual("claimed", state.world_truth.opportunity_status[target_id])
        self.assertEqual("changed", state.opportunity_state[target_id])
        self.assertEqual("competition", actor.meeting_phase)
        state.x, state.y = place.x, place.y
        state._check_actor_meetings()
        self.assertEqual("competition", state.notice["meetingPhase"])
        self.assertTrue(state.resolve_decision("actor_contest"))
        self.assertEqual(TRUTH_AVAILABLE, state.world_truth.opportunity_status[target_id])
        self.assertEqual(DISCOVERED, state.opportunity_state[target_id])
        self.assertEqual(1, state.telemetry()["actorCompetitionsWon"])

    def test_cooperation_and_yield_close_the_same_race_with_different_prices(self):
        for choice_id, expected_cost, expected_state in (
                ("actor_cooperate", 15, "resolved"),
                ("actor_yield", 0, "changed")):
            with self.subTest(choice=choice_id):
                state = PrototypeState(f"b5b-{choice_id}")
                state.supplies = 60
                actor, target_id = send_actor_to_competition(state)
                place = state._world_location(target_id)
                state.x, state.y = place.x, place.y
                state._check_actor_meetings()
                before = state.supplies

                self.assertTrue(state.resolve_decision(choice_id))

                self.assertEqual("resolved", state.world_truth.opportunity_status[target_id])
                self.assertEqual(expected_state, state.opportunity_state[target_id])
                self.assertEqual(before - expected_cost, state.supplies)

    def test_missed_secondary_target_does_not_resurrect_it(self):
        state = PrototypeState("b5b-missed-target")
        actor = meet_first_actor(state, "mirror_pond")
        state.resolve_decision("actor_leave")
        target_id = actor.leg.destination_id
        state.world_truth.resolve(target_id)
        state.day = float(actor.leg.arrive_day)

        state._check_actor_agendas()

        self.assertEqual("missed", actor.leg.status)
        self.assertEqual("", actor.current_place_id)
        self.assertEqual("resolved", state.world_truth.opportunity_status[target_id])
        self.assertEqual(0, state.telemetry()["actorCompetitions"])


class ActorDebtJourneyTests(unittest.TestCase):
    def test_debt_stays_owed_while_carrier_is_on_the_road(self):
        state = PrototypeState("b5b-debt-road")
        actor, _, obligation = create_debt(state)
        self.assertEqual("debt_call", actor.leg.purpose)
        state.day = float(actor.leg.depart_day)

        state._check_actor_agendas()

        self.assertEqual("owed", obligation.state)
        self.assertEqual("travelling", actor.leg.status)
        self.assertEqual("", actor.current_place_id)
        self.assertIn("в дороге", state.presentation()["people"][0]["where"])

    def test_arrival_opens_a_finite_personal_debt_window(self):
        state = PrototypeState("b5b-debt-window")
        actor, _, obligation = create_debt(state)
        state.day = float(actor.leg.arrive_day)

        state._check_actor_agendas()

        self.assertEqual("called", obligation.state)
        self.assertEqual(int(state.day), obligation.called_day)
        self.assertEqual(actor.present_until_day, obligation.expires_day)
        self.assertGreater(obligation.expires_day, obligation.called_day)
        self.assertEqual("world", state.notice["kind"])

    def test_missing_the_window_breaks_debt_and_starts_pursuit(self):
        state = PrototypeState("b5b-debt-missed")
        actor, relation, obligation = create_debt(state)
        state.day = float(actor.leg.arrive_day)
        state._check_actor_agendas()
        state.notice = None
        state.day = float(obligation.expires_day + 1)

        state._check_actor_agendas()

        self.assertEqual("broken", obligation.state)
        self.assertEqual("active", relation.pursuit_state)
        self.assertEqual(1, state.telemetry()["actorDebtsBroken"])

    def test_missing_carrier_releases_debt_instead_of_leaving_it_stuck(self):
        state = PrototypeState("b5b-debt-release")
        actor, _, obligation = create_debt(state)
        actor.active = False

        state._check_actor_callbacks()

        self.assertEqual("released", obligation.state)
        self.assertEqual(1, state.telemetry()["actorDebtsReleased"])


class ActorPursuitTests(unittest.TestCase):
    def _armed_pursuit(self):
        state = PrototypeState("b5b-pursuit")
        actor = meet_first_actor(state, "mirror_pond")
        state.resolve_decision("actor_leave")
        relation = state.relationships.for_actor(actor.actor_id)
        relation.start_pursuit(state.day, delay_days=0)
        return state, actor, relation

    def test_pursuit_waits_for_a_real_route_or_activity(self):
        state, _, _ = self._armed_pursuit()
        state.notice = None
        state._check_actor_pursuit()
        self.assertIsNone(state.notice)

        state.destination = (0.9, 0.9)
        state.moving = True
        state._check_actor_pursuit()
        self.assertEqual("actor_pursuit", state.notice["kind"])

        activity_state, _, _ = self._armed_pursuit()
        activity_state.notice = None
        start = next(row for row in activity_state.map_places if row.known_at_start)
        activity_state.x, activity_state.y = start.x, start.y
        activity_id = next(row["id"] for row in activity_state.current_activities()
                           if row["available"])
        self.assertTrue(activity_state.start_activity(activity_id))
        activity_state._check_actor_pursuit()
        self.assertEqual("actor_pursuit", activity_state.notice["kind"])

    def test_paying_settles_pursuit(self):
        state, _, relation = self._armed_pursuit()
        state.supplies = 50
        state.notice = None
        state.destination = (0.9, 0.9)
        state.moving = True
        state._check_actor_pursuit()

        self.assertTrue(state.resolve_decision("pursuit_pay"))

        self.assertEqual(15, state.supplies)
        self.assertEqual("settled", relation.pursuit_state)
        self.assertEqual(0, relation.pursuit_heat)

    def test_hostile_chain_is_capped_at_two_obstacles(self):
        state, _, relation = self._armed_pursuit()
        state.notice = None
        state.destination = (0.9, 0.9)
        state.moving = True
        state._check_actor_pursuit()
        self.assertTrue(state.resolve_decision("pursuit_defy"))
        state.day = float(relation.pursuit_due_day)
        state.moving = True
        state._check_actor_pursuit()
        self.assertTrue(state.resolve_decision("pursuit_defy"))

        self.assertEqual(2, relation.pursuit_events)
        self.assertEqual("exhausted", relation.pursuit_state)
        state.notice = None
        state.moving = True
        state.day += 500
        state._check_actor_pursuit()
        self.assertIsNone(state.notice)
        self.assertEqual(2, state.telemetry()["actorPursuitEvents"])

    def test_projection_shows_known_intent_but_never_truth_coordinates(self):
        state, actor, relation = self._armed_pursuit()
        person = state.presentation()["people"][0]
        blob = json.dumps(state.presentation(), ensure_ascii=False)

        self.assertNotEqual("", person["agenda"])
        self.assertNotEqual("", person["pursuit"])
        self.assertNotIn(actor.definition.private_goal, blob)
        self.assertNotIn("currentPlaceId", blob)
        self.assertNotIn("from_place_id", blob)
        self.assertNotIn("leg_id", blob)
        self.assertEqual(1, relation.pursuit_heat)


if __name__ == "__main__":
    unittest.main()
