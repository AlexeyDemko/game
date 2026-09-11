from __future__ import annotations

import json
from pathlib import Path
import unittest

from core.mecultivate.definitions import ACTORS, validate_actors
from core.mecultivate.province import CURATED_SEEDS
from core.mecultivate.prototype_state import PrototypeState
from core.mecultivate.prototype_world import DISCOVERED


def claimed_actor(state: PrototypeState, target_id: str):
    pressure = next(row for row in state.world_truth.pressures.values()
                    if row.target_id == target_id)
    state.opportunity_state[target_id] = DISCOVERED
    state.day = float(pressure.arrival_day)
    state._check_world_changes()
    actor = state.actors.actor_for_pressure(pressure.definition_id)
    assert actor is not None
    return actor


def meet_actor(state: PrototypeState, target_id: str):
    actor = claimed_actor(state, target_id)
    state.notice = None
    place = state._opportunity(target_id)
    state.x, state.y = place.x, place.y
    state._check_actor_meetings()
    return actor


class ActorDefinitionTests(unittest.TestCase):
    def test_first_pool_has_four_valid_distinct_archetypes(self):
        self.assertEqual(4, len(ACTORS))
        self.assertEqual(4, len({row.archetype for row in ACTORS}))
        self.assertEqual([], validate_actors())

    def test_seeded_assignments_repeat_and_curated_leads_differ(self):
        first = PrototypeState(CURATED_SEEDS[0], province_mode=True)
        repeated = PrototypeState(CURATED_SEEDS[0], province_mode=True)
        self.assertEqual(first.actors.snapshot(), repeated.actors.snapshot())

        spring_leads = []
        for seed in CURATED_SEEDS:
            state = PrototypeState(seed, province_mode=True)
            spring_leads.append(next(row.actor_id for row in state.actors.actors.values()
                                     if row.target_id == "spirit_spring"))
        self.assertEqual(len(CURATED_SEEDS), len(set(spring_leads)))


class ActorKnowledgeTests(unittest.TestCase):
    def test_unknown_people_do_not_leak_before_or_after_indirect_world_change(self):
        state = PrototypeState("b5-no-leak")
        initial = json.dumps(state.presentation(), ensure_ascii=False)
        for definition in ACTORS:
            self.assertNotIn(definition.name, initial)
            self.assertNotIn(definition.private_goal, initial)

        actor = claimed_actor(state, "spirit_spring")
        changed = json.dumps(state.presentation(), ensure_ascii=False)
        self.assertNotIn(actor.definition.name, changed)
        self.assertNotIn(actor.actor_id, changed)
        self.assertNotIn(actor.definition.private_goal, changed)
        self.assertEqual([], state.presentation()["people"])

    def test_meeting_reveals_observed_facets_but_not_agenda_or_coordinates(self):
        state = PrototypeState("b5-meeting")
        actor = meet_actor(state, "mirror_pond")

        self.assertEqual("actor_meeting", state.notice["kind"])
        person = state.presentation()["people"][0]
        self.assertEqual(actor.definition.name, person["name"])
        self.assertEqual(
            {"id", "name", "role", "impression", "relation", "obligation",
             "obligationState", "memory", "where", "agenda",
             "obligationDueDay", "obligationExpiresDay", "pursuit",
             "pursuitHeat"},
            set(person),
        )
        blob = json.dumps(state.presentation(), ensure_ascii=False)
        self.assertNotIn(actor.definition.private_goal, blob)
        self.assertNotIn("currentPlaceId", blob)
        self.assertNotIn("presentUntilDay", blob)

    def test_actor_is_not_waiting_forever_at_a_claimed_place(self):
        state = PrototypeState("b5-window")
        actor = claimed_actor(state, "mirror_pond")
        state.notice = None
        state.day = actor.present_until_day + 1
        place = state._opportunity("mirror_pond")
        state.x, state.y = place.x, place.y
        state._check_actor_meetings()

        self.assertIsNone(state.notice)
        self.assertEqual([], state.presentation()["people"])


class ActorDecisionTests(unittest.TestCase):
    def test_bargain_changes_bell_preparation_and_creates_visible_debt(self):
        state = PrototypeState("b5-bargain")
        state.supplies = 60
        actor = meet_actor(state, "spirit_spring")
        before_days = state.bell_trial_days()
        before_supplies = state.supplies

        self.assertTrue(state.resolve_decision("actor_bargain"))

        self.assertEqual(before_supplies - 30, state.supplies)
        self.assertTrue(state.spring_reserve)
        self.assertLess(state.bell_trial_days(), before_days)
        relation = state.relationships.known(actor.actor_id)
        self.assertIsNotNone(relation)
        self.assertEqual(1, len(relation.obligations))
        person = state.presentation()["people"][0]
        self.assertIn("ответную услугу", person["obligation"])
        self.assertIn(actor.actor_id, state.telemetry()["knownPeople"])

    def test_asking_costs_days_and_changes_the_route_information(self):
        state = PrototypeState("b5-ask")
        meet_actor(state, "mirror_pond")
        before_day = state.day
        before_rumors = set(state.known_rumors)

        self.assertTrue(state.resolve_decision("actor_ask"))

        self.assertEqual(6, int(state.day - before_day))
        self.assertGreater(len(set(state.known_rumors) - before_rumors), 0)

    def test_unaffordable_bargain_is_disabled_and_cannot_resolve(self):
        state = PrototypeState("b5-poor")
        state.supplies = 10
        meet_actor(state, "spirit_spring")
        bargain = next(row for row in state.notice["choices"]
                       if row["id"] == "actor_bargain")
        self.assertFalse(bargain["enabled"])
        self.assertFalse(state.resolve_decision("actor_bargain"))
        self.assertEqual("actor_meeting", state.notice["kind"])

    def test_bargain_returns_as_a_local_debt_call_and_can_be_honored(self):
        state = PrototypeState("b5-callback")
        state.supplies = 60
        actor = meet_actor(state, "spirit_spring")
        self.assertTrue(state.resolve_decision("actor_bargain"))
        relation = state.relationships.known(actor.actor_id)
        obligation = relation.obligations[0]

        self.assertEqual("debt_call", actor.leg.purpose)
        self.assertEqual("owed", obligation.state)
        state.day = actor.leg.depart_day
        state._check_actor_agendas()
        self.assertEqual("travelling", actor.leg.status)
        state.day = actor.leg.arrive_day
        state._check_actor_agendas()

        self.assertEqual("called", obligation.state)
        self.assertEqual("world", state.notice["kind"])
        self.assertIn(actor.definition.name, state.notice["title"])
        self.assertIn("ждёт у места", state.presentation()["people"][0]["where"])

        state.dismiss_notice()
        call_place = state._world_location(obligation.call_place_id)
        state.x, state.y = call_place.x, call_place.y
        state._check_actor_meetings()
        self.assertEqual("debt_call", state.notice["meetingPhase"])
        before_supplies = state.supplies
        self.assertTrue(state.resolve_decision("actor_honor_debt"))
        self.assertEqual("honored", obligation.state)
        self.assertEqual(before_supplies - 20, state.supplies)
        self.assertEqual(2, state.actor_encounter_count)

    def test_breaking_a_called_debt_creates_pursuit_heat(self):
        state = PrototypeState("b5-broken-debt")
        state.supplies = 60
        actor = meet_actor(state, "mirror_pond")
        self.assertTrue(state.resolve_decision("actor_bargain"))
        relation = state.relationships.known(actor.actor_id)
        obligation = relation.obligations[0]
        state.day = actor.leg.arrive_day
        state._check_actor_agendas()
        state.dismiss_notice()
        call_place = state._world_location(obligation.call_place_id)
        state.x, state.y = call_place.x, call_place.y
        state._check_actor_meetings()

        self.assertTrue(state.resolve_decision("actor_break_debt"))
        self.assertEqual("broken", obligation.state)
        self.assertEqual(1, relation.pursuit_heat)
        self.assertEqual("считает тебя помехой", state.presentation()["people"][0]["relation"])

    def test_chronicle_panel_has_a_known_people_surface(self):
        qml = (Path(__file__).resolve().parents[1] / "ui" / "qml" / "mecultivate"
               / "ChroniclePanel.qml").read_text(encoding="utf-8")
        event_qml = (Path(__file__).resolve().parents[1] / "ui" / "qml" / "mecultivate"
                     / "PrototypeEventOverlay.qml").read_text(encoding="utf-8")
        self.assertIn("root.view.people || []", qml)
        self.assertIn("ЗНАКОМЫЕ", qml)
        self.assertIn('root.kind === "actor_meeting"', event_qml)
        self.assertIn("modelData.enabled", event_qml)


if __name__ == "__main__":
    unittest.main()
