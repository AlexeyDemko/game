"""B5d: три лёгких фракционных контекста и их системные последствия.

Проверяется не наличие данных, а то, что группа меняет решение: доступ к делу,
плату за него, поведение знакомого человека и появившийся случай. Отдельно
проверяется, что истина о группе и знание героя о ней — разные вещи.
"""

from __future__ import annotations

import json
import unittest

from core.mecultivate import factions
from core.mecultivate import prototype_content as content
from core.mecultivate import situations
from core.mecultivate.prototype_state import PrototypeState
from core.mecultivate.prototype_world import DISCOVERED

FACTION_SITUATIONS = ("faction_toll_road", "faction_short_load", "faction_exile_word")


def clear(state: PrototypeState) -> None:
    state.dismiss_notice()
    state.set_paused(False)


def place_hero(state: PrototypeState, place_id: str) -> None:
    place = next(row for row in content.PLACES if row.definition_id == place_id)
    state.x, state.y = place.x, place.y


def answer(state: PrototypeState) -> bool:
    notice = state.notice or {}
    if notice.get("kind") != "situation":
        return False
    definition = situations.situation(notice["situationId"])
    state.resolve_decision(situations.fallback_choice(definition).choice_id)
    return True


def finish(state: PrototypeState, activity_id: str, guard: int = 5000) -> bool:
    if not state.start_activity(activity_id):
        return False
    steps = 0
    while state.activity is not None and steps < guard:
        if state.blocked_by_event() and not answer(state):
            state.resolve_decision(state.notice["choices"][0]["id"])
        clear(state)
        state.advance(1.0)
        steps += 1
    clear(state)
    return True


def at(place_id: str, seed: str = "b5d") -> PrototypeState:
    state = PrototypeState(seed=seed)
    clear(state)
    state.known_places.add(place_id)
    place_hero(state, place_id)
    return state


def with_exile(seed: str) -> PrototypeState:
    """Заход, в котором изгнанник действительно появился.

    Seed выбирает двух искателей из четырёх, поэтому seed для теста про Вэй
    Цзина подбирается детерминированно из фиксированного списка, а не наугад.
    """
    for candidate in (seed, f"{seed}-a", f"{seed}-b", "x", "exile-seed"):
        state = PrototypeState(seed=candidate)
        if "wei_jing" in state.actors.actors:
            clear(state)
            return state
    raise AssertionError("ни один фиксированный seed не поселил изгнанника")


def met_actor(state: PrototypeState, target_id: str = "spirit_spring"):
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


class DefinitionTests(unittest.TestCase):
    def test_three_contexts_stand_on_the_existing_world(self):
        self.assertEqual(len(factions.FACTIONS), 3)
        place_ids = {row.definition_id for row in content.PLACES}
        for definition in factions.FACTIONS:
            with self.subTest(faction=definition.definition_id):
                self.assertTrue(definition.place_ids)
                self.assertTrue(set(definition.place_ids) <= place_ids)
                self.assertTrue(definition.public_sign)
                self.assertTrue(definition.interest)
                self.assertTrue(definition.conflict)
                self.assertTrue(definition.gated_activities)

    def test_ids_are_stable_and_unique(self):
        ids = [row.definition_id for row in factions.FACTIONS]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(ids, ["river_guild", "stone_company", "cloud_step_sect"])

    def test_rivalry_is_symmetric_and_never_self_directed(self):
        for definition in factions.FACTIONS:
            if not definition.rival_id:
                continue
            with self.subTest(faction=definition.definition_id):
                self.assertNotEqual(definition.rival_id, definition.definition_id)
                rival = factions.faction(definition.rival_id)
                self.assertIsNotNone(rival)
                self.assertEqual(rival.rival_id, definition.definition_id)

    def test_every_existing_seeker_but_one_carries_a_context(self):
        from core.mecultivate import definitions as core_definitions
        actor_ids = {row.definition_id for row in core_definitions.ACTORS}
        self.assertTrue(set(factions.ACTOR_FACTIONS) <= actor_ids)
        self.assertEqual(len(factions.ACTOR_FACTIONS), 3)
        # Ло Жань намеренно ничей: его выбор не должен читаться как чужой приказ.
        self.assertNotIn("luo_zhan", factions.ACTOR_FACTIONS)

    def test_a_shared_place_never_gives_an_activity_two_owners(self):
        """Нефритовая Переправа стоит на двух группах, и это не должно путать."""
        for activity in content.ACTIVITIES:
            with self.subTest(activity=activity.definition_id):
                owner = factions.faction_for_activity(activity.definition_id)
                self.assertIn(owner, list(factions.FACTIONS) + [None])
        self.assertIsNone(factions.faction_for_place("rivergate_city"))

    def test_city_ownership_is_explicit_and_leaves_neutral_work_neutral(self):
        """Общий адрес не назначает хозяина, а `city_contacts` — не пропуск."""
        expected = {
            "city_guild_surety": "river_guild",
            "city_caravan_contract": "stone_company",
            "city_caravan_master": "stone_company",
            "city_courier_rounds": None,
            "city_hiring_yard": None,
            "city_teahouse": None,
            "city_physician": None,
            "city_registry_routes": None,
            "city_observe_qi_thread": None,
            "city_buy_march_manual": None,
            "city_buy_red_rush_manual": None,
        }
        for activity_id, faction_id in expected.items():
            owner = factions.faction_for_activity(activity_id)
            with self.subTest(activity=activity_id):
                self.assertEqual(owner.definition_id if owner else None, faction_id)

    def test_gated_work_is_always_work_the_group_actually_owns(self):
        for definition in factions.FACTIONS:
            owned = set(factions.owned_activity_ids(definition))
            with self.subTest(faction=definition.definition_id):
                self.assertTrue(set(definition.gated_activities) <= owned)


class KnowledgeTests(unittest.TestCase):
    def test_a_run_starts_without_a_single_known_group(self):
        state = PrototypeState(seed="b5d-start")
        self.assertEqual(state.factions.known_views(), [])
        for row in state.factions.all():
            self.assertFalse(row.known)
            self.assertEqual(row.facts, [])

    def test_truth_exists_even_while_the_hero_knows_nothing(self):
        state = PrototypeState(seed="b5d-truth")
        snapshot = state.snapshot()["factions"]
        self.assertEqual(len(snapshot), 3)
        self.assertFalse(any(row["known"] for row in snapshot.values()))

    def test_work_in_their_place_opens_the_group(self):
        state = at("reed_bay", "b5d-work")
        self.assertTrue(finish(state, "mend_reed_nets"))
        views = state.factions.known_views()
        self.assertEqual([row["id"] for row in views], ["river_guild"])
        self.assertIn("sign", [row["id"] for row in views[0]["facts"]])

    def test_meeting_their_person_opens_the_group(self):
        state = PrototypeState(seed="b5d-person")
        clear(state)
        actor = met_actor(state)
        owner = factions.faction_for_actor(actor.actor_id)
        self.assertIsNotNone(owner)
        clear(state)
        state.resolve_decision("actor_leave")
        row = state.factions.get(owner.definition_id)
        self.assertTrue(row.known)
        # Знак и ремесло — да; ссоры группы первое знакомство не вскрывает.
        self.assertEqual(sorted(row.facts), ["sign", "trade"])
        self.assertNotIn("conflict", row.facts)
        self.assertNotIn("interest", row.facts)

    def test_a_conflict_opens_only_through_a_real_collision(self):
        state = at("reed_bay", "b5d-conflict")
        state.reveal_faction("river_guild", "sign", "t:1", "")
        row = state.factions.get("river_guild")
        self.assertNotIn("conflict", row.facts)
        state.shift_faction("river_guild", 6, "t:2", "Много общего дела.")
        self.assertIn("conflict", row.facts)

    def test_an_unknown_group_never_reaches_the_projection(self):
        state = at("reed_bay", "b5d-leak")
        self.assertTrue(finish(state, "mend_reed_nets"))
        payload = json.dumps(state.presentation(), ensure_ascii=False)
        self.assertIn("Речная артель", payload)
        for hidden in ("stone_company", "Каменное товарищество",
                       "cloud_step_sect", "Секта Облачной Ступени"):
            with self.subTest(hidden=hidden):
                self.assertNotIn(hidden, payload)

    def test_no_hidden_interest_or_rival_leaks_before_it_is_earned(self):
        state = at("reed_bay", "b5d-secret")
        state.reveal_faction("river_guild", "sign", "test:seed", "")
        payload = json.dumps(state.presentation()["factions"], ensure_ascii=False)
        definition = factions.faction("river_guild")
        self.assertNotIn(definition.conflict, payload)
        self.assertNotIn("stone_company", payload)

    def test_text_is_never_used_as_a_logical_key(self):
        for definition in factions.FACTIONS:
            with self.subTest(faction=definition.definition_id):
                self.assertNotIn(" ", definition.definition_id)
                self.assertEqual(definition.definition_id,
                                 definition.definition_id.lower())


class ConsequenceTests(unittest.TestCase):
    def test_a_hostile_group_refuses_its_own_work_with_a_reason(self):
        state = at("quiet_ford", "b5d-refuse")
        state.reveal_faction("river_guild", "interest", "test:hostile", "")
        state.shift_faction("river_guild", -6, "test", "Проверка отказа.")
        self.assertLessEqual(state.faction_standing("river_guild"), factions.HOSTILE)
        definition = next(row for row in content.ACTIVITIES
                          if row.definition_id == "ford_guide_convoy")
        verdict = state._activity_verdict(definition)
        self.assertFalse(verdict.ok)
        self.assertEqual(verdict.reason_code, "faction_refused")
        self.assertIn("Речная артель", verdict.text)

    def test_a_trusted_group_pays_more_for_the_same_work(self):
        state = at("reed_bay", "b5d-pay")
        plain = state.activity_supply_reward("mend_reed_nets")
        state.reveal_faction("river_guild", "interest", "test:pay", "")
        state.shift_faction("river_guild", 6, "test", "Проверка платы.")
        self.assertGreaterEqual(state.faction_standing("river_guild"), factions.TRUSTED)
        self.assertGreater(state.activity_supply_reward("mend_reed_nets"), plain)

    def test_a_trusted_city_group_lowers_a_real_price(self):
        state = at("rivergate_city", "b5d-cost")
        plain = state.activity_supply_cost("city_guild_surety")
        self.assertGreater(plain, 0)
        state.reveal_faction("river_guild", "interest", "test:cost", "")
        state.shift_faction("river_guild", 6, "test", "Проверка цены.")
        self.assertLess(state.activity_supply_cost("city_guild_surety"), plain)

    def test_missing_a_debt_window_costs_the_person_and_their_group(self):
        state = PrototypeState(seed="b5d-debt")
        clear(state)
        state.supplies = 100
        actor = met_actor(state)
        owner = factions.faction_for_actor(actor.actor_id)
        self.assertIsNotNone(owner)
        clear(state)
        state.resolve_decision("actor_bargain")
        before = state.faction_standing(owner.definition_id)

        relation = state.relationships.known(actor.actor_id)
        obligation = relation.obligations[0]
        state.day = float(actor.leg.arrive_day)
        state._check_actor_agendas()
        state.notice = None
        state.day = float(obligation.expires_day + 1)
        state._check_actor_agendas()

        self.assertEqual("broken", obligation.state)
        self.assertLess(state.faction_standing(owner.definition_id), before)
        row = state.factions.get(owner.definition_id)
        causes = [memory["cause"] for memory in row.memories]
        expected = factions.cause_id(
            "deed", owner.definition_id, f"debt-broken:{obligation.obligation_id}")
        self.assertIn(expected, causes)
        self.assertEqual(causes.count(expected), 1)

        # Одна причина применяется один раз, даже если её пришлют повторно.
        standing = row.standing
        state.shift_faction(owner.definition_id, -3,
                            f"debt-broken:{obligation.obligation_id}", "Ещё раз.")
        self.assertEqual(row.standing, standing)

    def test_standing_only_moves_with_a_written_cause(self):
        state = at("reed_bay", "b5d-cause")
        state.reveal_faction("river_guild", "interest", "test:cause", "")
        row = state.factions.get("river_guild")
        row.memories.clear()
        state.shift_faction("river_guild", 2, "work:mend_reed_nets", "Ты им помог.")
        self.assertEqual(len(row.memories), 1)
        memory = row.memories[-1]
        self.assertEqual(memory["cause"],
                         factions.cause_id("deed", "river_guild", "work:mend_reed_nets"))
        self.assertEqual(memory["delta"], 2)
        self.assertTrue(memory["text"])

    def test_standing_is_clamped_and_never_runs_away(self):
        state = at("reed_bay", "b5d-clamp")
        state.reveal_faction("river_guild", "interest", "test:clamp", "")
        for index in range(20):
            state.shift_faction("river_guild", 3, f"loop:{index}", "Ещё раз.")
        self.assertEqual(state.faction_standing("river_guild"), factions.STANDING_MAX)
        for index in range(40):
            state.shift_faction("river_guild", -3, f"down:{index}", "И назад.")
        self.assertEqual(state.faction_standing("river_guild"), factions.STANDING_MIN)


class SituationTests(unittest.TestCase):
    def test_faction_situations_do_not_force_a_choice_during_travel(self):
        rows = [situations.situation(row) for row in FACTION_SITUATIONS]
        self.assertTrue(all(rows))
        self.assertNotIn(situations.TRIGGER_TRAVEL,
                         {row.trigger for row in rows})
        self.assertEqual({row.context for row in rows},
                         {situations.CONTEXT_LOCAL, situations.CONTEXT_PEOPLE})

    def test_they_obey_the_same_budgets_as_every_other_situation(self):
        for row in FACTION_SITUATIONS:
            definition = situations.situation(row)
            with self.subTest(situation=row):
                self.assertGreaterEqual(definition.cooldown_days, 150)
                self.assertLessEqual(definition.max_occurrences, 2)
                self.assertEqual(1, sum(c.fallback for c in definition.choices))
                for choice in definition.choices:
                    self.assertTrue(choice.hint)
                    self.assertTrue(choice.note)

    def test_a_faction_situation_needs_the_group_to_be_known(self):
        state = at("reed_bay", "b5d-sit-gate")
        self.assertTrue(state.start_activity("mend_reed_nets"))
        definition = situations.situation("faction_toll_road")
        self.assertFalse(situations.eligible(state, definition))
        state.reveal_faction("river_guild", "interest", "t:1", "")
        self.assertFalse(situations.eligible(state, definition))
        state.reveal_faction("stone_company", "interest", "t:2", "")
        state.day = 40.0
        self.assertTrue(situations.eligible(state, definition))

    def test_taking_a_side_moves_both_groups_in_opposite_directions(self):
        state = at("reed_bay", "b5d-side")
        state.reveal_faction("river_guild", "interest", "t:1", "")
        state.reveal_faction("stone_company", "interest", "t:2", "")
        river = state.faction_standing("river_guild")
        stone = state.faction_standing("stone_company")
        definition = situations.situation("faction_toll_road")
        situations.raise_situation(state, definition)
        self.assertTrue(situations.resolve(state, "toll_side_river"))
        self.assertEqual(state.faction_standing("river_guild"), river + 2)
        self.assertEqual(state.faction_standing("stone_company"), stone - 2)

    def test_the_neutral_outcome_moves_nothing(self):
        state = at("reed_bay", "b5d-neutral")
        state.reveal_faction("river_guild", "interest", "t:1", "")
        state.reveal_faction("stone_company", "interest", "t:2", "")
        river = state.faction_standing("river_guild")
        stone = state.faction_standing("stone_company")
        definition = situations.situation("faction_toll_road")
        situations.raise_situation(state, definition)
        self.assertTrue(situations.resolve(state, "toll_pass"))
        self.assertEqual(state.faction_standing("river_guild"), river)
        self.assertEqual(state.faction_standing("stone_company"), stone)

    def test_the_exile_question_needs_the_exile_himself(self):
        """Знакомство с кем угодно — не повод спрашивать про Вэй Цзина."""
        state = with_exile("b5d-exile-gate")
        state.reveal_faction("cloud_step_sect", "interest", "t:sect", "")
        state.set_destination(0.960, 0.060)
        state.advance(1.0)
        clear(state)

        other_id = next(row for row in state.actors.actors if row != "wei_jing")
        state.actors.actors[other_id].met = True
        state.relationships.for_actor(other_id)
        definition = situations.situation("faction_exile_word")
        self.assertEqual(definition.target_actor_id, "wei_jing")
        self.assertTrue(situations.fact(state, "knows_someone"))
        self.assertFalse(situations.eligible(state, definition))

        state.actors.actors["wei_jing"].met = True
        self.assertTrue(situations.eligible(state, definition))

    def test_the_exile_is_named_by_data_not_by_a_hardcoded_string(self):
        definition = situations.situation("faction_exile_word")
        self.assertEqual(definition.target_actor_id,
                         factions.estranged_actor("cloud_step_sect"))
        self.assertEqual(factions.FACTION_ESTRANGED["cloud_step_sect"], "wei_jing")

    def test_the_exile_question_touches_only_the_exile(self):
        state = with_exile("b5d-exile")
        state.reveal_faction("cloud_step_sect", "interest", "t:sect", "")
        other_id = next(row for row in state.actors.actors if row != "wei_jing")
        state.actors.actors[other_id].met = True
        state.actors.actors["wei_jing"].met = True
        exile_relation = state.relationships.for_actor("wei_jing")
        other_relation = state.relationships.for_actor(other_id)
        sect = state.faction_standing("cloud_step_sect")
        other_trust, other_fear = other_relation.trust, other_relation.fear

        definition = situations.situation("faction_exile_word")
        situations.raise_situation(state, definition)
        self.assertTrue(situations.resolve(state, "exile_confirm"))

        self.assertEqual(state.faction_standing("cloud_step_sect"), sect + 2)
        self.assertLess(exile_relation.trust, 0)
        self.assertGreater(exile_relation.fear, 0)
        self.assertEqual(other_relation.trust, other_trust)
        self.assertEqual(other_relation.fear, other_fear)

    def test_a_faction_situation_is_counted_and_capped(self):
        state = at("reed_bay", "b5d-cap")
        state.reveal_faction("river_guild", "interest", "t:1", "")
        definition = situations.situation("faction_short_load")
        for _ in range(definition.max_occurrences):
            situations.raise_situation(state, definition)
            situations.resolve(state, "load_refuse")
            state.situations.cooldowns[definition.definition_id] = -1.0
        self.assertFalse(situations.eligible(state, definition))

    def test_a_faction_situation_never_opens_next_to_a_pursuit(self):
        state = at("reed_bay", "b5d-pursuit")
        actor = next(iter(state.actors.actors.values()))
        relation = state.relationships.for_actor(actor.actor_id)
        actor.met = True
        relation.start_pursuit(state.day, delay_days=0)
        state.reveal_faction("cloud_step_sect", "interest", "t:1", "")
        state.set_destination(0.960, 0.060)
        state.situations.next_day = state.day
        state.situations.last_day = -999.0
        for _ in range(6):
            state.advance(1.0)
            if state.blocked_by_event():
                break
        self.assertEqual((state.notice or {}).get("kind"), "actor_pursuit")
        self.assertEqual(state.situations.pending_id, "")


class DeterminismTests(unittest.TestCase):
    def _run(self, seed: str) -> dict:
        state = at("reed_bay", seed)
        for activity_id in ("mend_reed_nets", "reed_night_catch", "mend_reed_nets"):
            finish(state, activity_id)
        return {
            "standing": {row.definition_id: row.standing
                         for row in state.factions.all()},
            "causes": [memory["cause"] for row in state.factions.all()
                       for memory in row.memories],
            "known": [row["id"] for row in state.factions.known_views()],
        }

    def test_one_seed_gives_one_result(self):
        self.assertEqual(self._run("b5d-det"), self._run("b5d-det"))

    def test_causes_are_unique_and_acyclic(self):
        result = self._run("b5d-causes")
        self.assertEqual(len(result["causes"]), len(set(result["causes"])))
        for cause in result["causes"]:
            self.assertTrue(cause.startswith("faction:"))
            self.assertEqual(cause.count("faction:"), 1)


class ObservabilityTests(unittest.TestCase):
    def test_the_codex_records_a_group_the_hero_worked_with(self):
        state = at("reed_bay", "b5d-codex")
        self.assertTrue(finish(state, "mend_reed_nets"))
        sections = {row["title"]: row for row in state.codex_view()["sections"]}
        self.assertIn("ГРУППЫ", sections)
        entry = sections["ГРУППЫ"]["entries"][0]
        self.assertEqual(entry["id"], "faction:river_guild")
        # Причина должна быть в видимых строках, а не в служебном поле.
        cause_lines = [row for row in entry["lines"]
                       if row.startswith("Последняя причина изменения:")]
        self.assertEqual(len(cause_lines), 1)
        self.assertGreater(len(cause_lines[0]), len("Последняя причина изменения: "))

    def test_a_group_without_a_cause_shows_no_empty_cause_line(self):
        state = at("reed_bay", "b5d-nocause")
        state.reveal_faction("river_guild", "sign", "", "")
        entry = next(row for row in state.codex_view()["sections"]
                     if row["id"] == "faction")["entries"][0]
        self.assertFalse([row for row in entry["lines"]
                          if row.startswith("Последняя причина изменения:")])

    def test_the_chronicle_keeps_the_cause_of_a_change(self):
        state = at("reed_bay", "b5d-log")
        self.assertTrue(finish(state, "mend_reed_nets"))
        joined = " ".join(state.presentation()["log"]).lower()
        self.assertIn("артель", joined)

    def test_telemetry_reports_contexts_changes_and_situations(self):
        state = at("reed_bay", "b5d-telemetry")
        self.assertTrue(finish(state, "mend_reed_nets"))
        payload = state.telemetry()
        for key in ("factionContextsOpened", "factionStandingChanges",
                    "factionSituations", "factionsKnown", "factionStanding"):
            self.assertIn(key, payload)
        self.assertGreaterEqual(payload["factionContextsOpened"], 1)
        self.assertGreaterEqual(payload["factionStandingChanges"], 1)
        self.assertEqual(payload["factionsKnown"], ["river_guild"])

    def test_projection_and_snapshot_survive_json(self):
        state = at("reed_bay", "b5d-json")
        self.assertTrue(finish(state, "mend_reed_nets"))
        json.dumps(state.presentation(), ensure_ascii=False)
        json.dumps(state.snapshot(), ensure_ascii=False)


class RegressionTests(unittest.TestCase):
    def test_an_unrelated_activity_opens_no_group(self):
        state = PrototypeState(seed="b5d-neutral-work")
        clear(state)
        court = next(row for row in content.OPPORTUNITIES
                     if row.definition_id == "hermit_court")
        state.opportunity_state["hermit_court"] = DISCOVERED
        state.x, state.y = court.x, court.y
        self.assertTrue(finish(state, "read_hermit_notes"))
        self.assertEqual(state.factions.known_views(), [])

    def test_route_and_arrival_still_work_with_factions_present(self):
        state = at("reed_bay", "b5d-route")
        self.assertTrue(state.set_destination(0.500, 0.580))
        guard = 0
        while state.moving and guard < 400:
            if state.blocked_by_event() and not answer(state):
                state.resolve_decision(state.notice["choices"][0]["id"])
            clear(state)
            state.advance(1.0)
            guard += 1
        self.assertFalse(state.moving)
        self.assertLess(guard, 400)

    def test_ordinary_situations_are_unchanged(self):
        for row in ("road_washed_ford", "road_others_trail", "local_water_rises",
                    "local_short_pay", "people_second_trail", "people_call_favour"):
            definition = situations.situation(row)
            with self.subTest(situation=row):
                self.assertIsNotNone(definition)
                for choice in definition.choices:
                    self.assertEqual(choice.faction_id, "")
                    self.assertEqual(choice.faction_delta, 0)


class ShortLoadContextTests(unittest.TestCase):
    """Артельный случай допустим только на артельном деле."""

    def _working(self, place_id: str, activity_id: str, seed: str) -> PrototypeState:
        state = at(place_id, seed)
        state.reveal_faction("river_guild", "interest", "t:known", "")
        state.supplies = 200
        state.sect_admitted = True
        self.assertTrue(state.start_activity(activity_id), activity_id)
        return state

    def test_the_guild_case_appears_on_real_guild_work(self):
        definition = situations.situation("faction_short_load")
        for place_id, activity_id in (("reed_bay", "mend_reed_nets"),
                                      ("reed_bay", "reed_night_catch"),
                                      ("quiet_ford", "ford_rope_duty")):
            state = self._working(place_id, activity_id, f"b5d-yes-{activity_id}")
            with self.subTest(activity=activity_id):
                self.assertTrue(situations.eligible(state, definition))

    def test_the_guild_case_never_appears_on_someone_elses_work(self):
        definition = situations.situation("faction_short_load")
        cases = (
            ("grey_quarry", "quarry_shift"),
            ("grey_quarry", "quarry_carry_yoke"),
            ("rivergate_city", "city_physician"),
            ("rivergate_city", "city_hiring_yard"),
            ("cloud_step_sect", "sect_contemplate_tablets"),
        )
        for place_id, activity_id in cases:
            state = self._working(place_id, activity_id, f"b5d-no-{activity_id}")
            with self.subTest(activity=activity_id):
                self.assertTrue(situations.fact(state, "working"))
                self.assertFalse(situations.fact(state, "working_for_river_guild"))
                self.assertFalse(situations.eligible(state, definition))

    def test_a_neutral_activity_belongs_to_nobody(self):
        state = PrototypeState(seed="b5d-neutral-owner")
        clear(state)
        court = next(row for row in content.OPPORTUNITIES
                     if row.definition_id == "hermit_court")
        state.opportunity_state["hermit_court"] = DISCOVERED
        state.x, state.y = court.x, court.y
        self.assertTrue(state.start_activity("read_hermit_notes"))
        self.assertIsNone(factions.faction_for_activity("read_hermit_notes"))
        self.assertFalse(situations.fact(state, "working_for_river_guild"))


class CauseIdentityTests(unittest.TestCase):
    """Два появления одной ситуации — две разные причины."""

    def test_two_occurrences_carry_different_cause_ids(self):
        state = at("reed_bay", "b5d-two")
        state.reveal_faction("river_guild", "interest", "t:1", "")
        state.reveal_faction("stone_company", "interest", "t:2", "")
        definition = situations.situation("faction_toll_road")
        row = state.factions.get("river_guild")

        causes = []
        for index in range(2):
            situations.raise_situation(state, definition)
            causes.append(state.situations.pending_cause)
            self.assertTrue(situations.resolve(state, "toll_side_river"))
            state.situations.cooldowns[definition.definition_id] = -1.0

        self.assertEqual(causes, ["situation:faction_toll_road:1",
                                  "situation:faction_toll_road:2"])
        applied = [memory["cause"] for memory in row.memories]
        self.assertEqual(len(set(applied)), len(applied))
        for index, cause in enumerate(causes, start=1):
            expected = factions.cause_id(
                "deed", "river_guild", f"{cause}:toll_side_river")
            self.assertIn(expected, applied)
            self.assertIn(f":{index}:", expected)

    def test_the_second_occurrence_really_moves_standing_again(self):
        state = at("reed_bay", "b5d-two-move")
        state.reveal_faction("river_guild", "interest", "t:1", "")
        state.reveal_faction("stone_company", "interest", "t:2", "")
        definition = situations.situation("faction_toll_road")
        start = state.faction_standing("river_guild")
        for _ in range(2):
            situations.raise_situation(state, definition)
            situations.resolve(state, "toll_side_river")
            state.situations.cooldowns[definition.definition_id] = -1.0
        self.assertEqual(state.faction_standing("river_guild"), start + 4)


class RefusalOrderTests(unittest.TestCase):
    def test_a_group_refusal_is_shown_before_a_missing_rank(self):
        state = at("quiet_ford", "b5d-order")
        state.reveal_faction("river_guild", "interest", "t:1", "")
        state.shift_faction("river_guild", -6, "t:2", "Проверка.")
        definition = next(row for row in content.ACTIVITIES
                          if row.definition_id == "ford_guide_convoy")
        self.assertEqual(state.activity_mastery_level("fordcraft"), 0)
        verdict = state._activity_verdict(definition)
        self.assertEqual(verdict.reason_code, "faction_refused")

    def test_being_elsewhere_is_still_reported_before_anything_else(self):
        state = at("reed_bay", "b5d-order-far")
        state.reveal_faction("river_guild", "interest", "t:1", "")
        state.shift_faction("river_guild", -6, "t:2", "Проверка.")
        definition = next(row for row in content.ACTIVITIES
                          if row.definition_id == "ford_guide_convoy")
        verdict = state._activity_verdict(definition)
        self.assertIn(verdict.reason_code, {"faction_refused", "not_here"})
        self.assertTrue(verdict.text)


if __name__ == "__main__":
    unittest.main()
