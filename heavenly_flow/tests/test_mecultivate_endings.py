"""END-1: чем кончается жизнь и что переходит в следующую.

Проверяется не наличие текста, а то, что итог — следствие: он называет
пройденные ступени, принятые принципы, тех, кто запомнил героя, и то, что он
взял из уезда. Отдельно проверяется, что перенос ровно один, что он выбран из
фактов жизни, и что вторая жизнь идёт в том же мире, а не в пересобранном.
"""

from __future__ import annotations

import json
import unittest

from core.mecultivate import crafting, economy, endings, factions
from core.mecultivate import definitions
from core.mecultivate import prototype_content as content
from core.mecultivate import situations
from core.mecultivate.prototype_state import PrototypeState

REED = "reed_bay"
CITY = "rivergate_city"


def clear(state: PrototypeState) -> None:
    notice = state.notice or {}
    if notice.get("kind") == "ending":
        return
    if state.blocked_by_event():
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


def run_days(state: PrototypeState, days: int) -> PrototypeState:
    for _ in range(days):
        clear(state)
        if state.ending:
            break
        state.advance(1.0)
    return state


def finish_activity(state: PrototypeState, activity_id: str, guard: int = 5000) -> bool:
    if not state.start_activity(activity_id):
        return False
    steps = 0
    while state.activity is not None and steps < guard:
        clear(state)
        state.advance(1.0)
        steps += 1
    clear(state)
    return True


def lived(seed: str = "end") -> PrototypeState:
    """Жизнь, в которой что-то произошло: работа, группа, знакомый, ремесло."""
    state = PrototypeState(seed=seed)
    clear(state)
    place_hero(state, REED)
    state.supplies = 400
    state.activity_mastery_xp["riverwork"] = 400
    finish_activity(state, "talk_reed_bay")
    place_hero(state, CITY)
    state.buy_resource(economy.HEMP_ROPE, 2)
    place_hero(state, REED)
    state.begin_craft("mecu.craft.reed_salve", crafting.MODE_SAFE)
    run_days(state, 10)
    state.factions.get("river_guild").standing = factions.TRUSTED + 1
    actor = next(iter(state.actors.actors.values()))
    actor.met = True
    actor.reveal_meeting_facets()
    state.relationships.for_actor(actor.actor_id).remember(
        "test", 1.0, "он помог", 2, trust=endings.BOND_TRUST + 8)
    state.build.principle_ids = [definitions.PRINCIPLES[0].definition_id]
    return state


def only(seed: str, transfer_id: str) -> PrototypeState:
    """Жизнь ровно с одним заслуживающим переноса фактом.

    Тройка предложений зависит от вложенного, поэтому проверять правило
    переноса надо там, где он гарантированно предложен, а не на богатой жизни.
    """
    state = PrototypeState(seed=seed)
    clear(state)
    if transfer_id == "transfer_principle":
        state.build.principle_ids = [definitions.PRINCIPLES[0].definition_id]
    elif transfer_id == "transfer_bond":
        actor = next(iter(state.actors.actors.values()))
        actor.met = True
        actor.reveal_meeting_facets()
        state.relationships.for_actor(actor.actor_id).remember(
            "test", 1.0, "он помог", 2, trust=endings.BOND_TRUST + 8)
    elif transfer_id == "transfer_standing":
        row = state.factions.get("river_guild")
        row.known = True
        row.standing = factions.TRUSTED
    elif transfer_id == "transfer_hands":
        state.crafting.learn("mecu.craft.reed_salve")
        state.crafting.understanding["mecu.craft.reed_salve"] = 3
    elif transfer_id == "transfer_roads":
        for place_id in ("reed_bay", "grey_quarry", "quiet_ford"):
            state.known_places.add(place_id)
    return state


class DefinitionTests(unittest.TestCase):
    def test_there_is_more_than_one_way_a_life_can_end(self):
        self.assertGreaterEqual(len(endings.ENDINGS), 2)
        kinds = {row.kind for row in endings.ENDINGS}
        self.assertIn(endings.WON, kinds)
        self.assertIn(endings.LOST, kinds)

    def test_every_ending_says_what_it_is_and_how_it_closes(self):
        for row in endings.ENDINGS:
            with self.subTest(ending=row.definition_id):
                self.assertTrue(row.title.strip())
                self.assertTrue(row.line.strip())
                self.assertTrue(row.closing.strip())
                self.assertIn(row.kind, (endings.WON, endings.LOST))

    def test_every_transfer_names_the_fact_it_comes_from(self):
        for row in endings.TRANSFERS:
            with self.subTest(transfer=row.definition_id):
                self.assertTrue(row.definition_id.startswith("transfer_"))
                self.assertTrue(row.name.strip())
                self.assertTrue(row.fact.strip())
                self.assertTrue(row.line.strip())
                self.assertGreater(row.weight, 0)

    def test_definition_ids_are_unique(self):
        rows = ([row.definition_id for row in endings.ENDINGS]
                + [row.definition_id for row in endings.TRANSFERS])
        self.assertEqual(len(rows), len(set(rows)))

    def test_a_transfer_carries_recognition_and_never_power(self):
        """Проверяется не текст, а тело: новая жизнь начинается с тех же чисел."""
        for transfer_id in ("transfer_roads", "transfer_principle", "transfer_bond",
                            "transfer_standing", "transfer_hands"):
            with self.subTest(transfer=transfer_id):
                state = only(f"power-{transfer_id}", transfer_id)
                state.breakthrough.stage_index = endings.PATH_STAGE
                state.release_life()
                chosen = next((row for row in endings.offers(state)
                               if row["id"] == transfer_id), None)
                self.assertIsNotNone(chosen, f"{transfer_id} не предложен")
                state.choose_transfer(chosen["id"])
                self.assertEqual(state.body, 100)
                self.assertEqual(state.supplies, content.STARTING_SUPPLIES)
                self.assertEqual(state.build.vessel_id, "")
                self.assertEqual(state.build.technique_ids, [])
                self.assertEqual(state.breakthrough.stage_index, 0)
                self.assertEqual(state.journey_experience_days, 0.0)


class EndingTests(unittest.TestCase):
    def test_a_life_that_runs_out_of_days_ends_and_says_so(self):
        state = run_days(PrototypeState(seed="expire"), 2400)
        self.assertEqual(state.ending, endings.EXPIRED)
        self.assertFalse(endings.won(state.ending))
        self.assertEqual((state.notice or {}).get("kind"), "ending")
        self.assertTrue(state.summary)

    def test_a_formed_path_changes_the_ending_of_the_same_death(self):
        state = PrototypeState(seed="formed")
        clear(state)
        state.breakthrough.stage_index = endings.PATH_STAGE
        run_days(state, 2400)
        self.assertEqual(state.ending, endings.PATH_FORMED)
        self.assertTrue(endings.won(state.ending))

    def test_the_summary_is_a_chain_of_causes_not_a_verdict(self):
        state = lived("summary")
        state.breakthrough.stage_index = endings.PATH_STAGE
        state.release_life()
        text = "\n".join(state.summary)
        self.assertIn("Основание", text)
        self.assertIn("Принято принципов", text)
        self.assertIn("Ступеней пройдено", text)
        self.assertIn("Речная артель", text)
        self.assertIn("Сделано вещей", text)

    def test_an_empty_life_still_gets_an_honest_summary(self):
        state = run_days(PrototypeState(seed="empty"), 2400)
        text = "\n".join(state.summary)
        self.assertIn("Основание так и не выбрано", text)
        self.assertIn("Ни один принцип не принят", text)
        self.assertIn("В здешнее хозяйство он не вмешивался", text)

    def test_the_ending_card_offers_the_transfers_as_choices(self):
        state = lived("card")
        state.breakthrough.stage_index = endings.PATH_STAGE
        state.release_life()
        choices = (state.notice or {}).get("choices", [])
        self.assertTrue(choices)
        self.assertLessEqual(len(choices), endings.OFFER_LIMIT)
        for row in choices:
            self.assertTrue(row["label"].strip())
            self.assertTrue(row["hint"].strip())


class ReleaseTests(unittest.TestCase):
    """Сложенный Путь можно отпустить: это решение о том, когда, а не о том, что."""

    def test_a_path_that_is_not_formed_cannot_be_released(self):
        state = PrototypeState(seed="early")
        clear(state)
        verdict = state.can_release_life()
        self.assertFalse(verdict.ok)
        self.assertIn("зарождение", verdict.text.lower())
        self.assertFalse(state.release_life().ok)
        self.assertEqual(state.ending, "")

    def test_a_formed_path_can_be_released_and_ends_the_life(self):
        state = PrototypeState(seed="release")
        clear(state)
        state.breakthrough.stage_index = endings.PATH_STAGE
        self.assertTrue(state.can_release_life().ok)
        self.assertTrue(state.release_life().ok)
        self.assertEqual(state.ending, endings.RELEASED)
        self.assertTrue(endings.won(state.ending))

    def test_a_running_trial_is_finished_before_anything_is_released(self):
        state = PrototypeState(seed="mid")
        clear(state)
        state.breakthrough.stage_index = endings.PATH_STAGE
        state.breakthrough.attempt = object()
        verdict = state.can_release_life()
        self.assertFalse(verdict.ok)
        self.assertEqual(verdict.reason_code, "trial_running")

    def test_releasing_is_never_forced(self):
        """Можно досидеть срок: отпустить — это выбор момента, а не требование."""
        state = PrototypeState(seed="stay")
        clear(state)
        state.breakthrough.stage_index = endings.PATH_STAGE
        run_days(state, 300)
        self.assertEqual(state.ending, "")
        self.assertTrue(state.lives_view()["canRelease"])


class OfferTests(unittest.TestCase):
    def test_a_rich_life_offers_three_different_facts(self):
        state = lived("offers")
        rows = endings.offers(state)
        self.assertEqual(len(rows), endings.OFFER_LIMIT)
        self.assertEqual(len({row["id"] for row in rows}), len(rows))
        for row in rows:
            self.assertTrue(row["fact"].strip())

    def test_an_empty_life_still_offers_the_road(self):
        state = PrototypeState(seed="bare")
        clear(state)
        rows = endings.offers(state)
        self.assertTrue(rows)
        self.assertEqual(rows[0]["id"], "transfer_roads")

    def test_an_offer_only_appears_when_its_fact_happened(self):
        state = PrototypeState(seed="nofacts")
        clear(state)
        ids = {row["id"] for row in endings.offers(state)}
        self.assertNotIn("transfer_principle", ids)
        self.assertNotIn("transfer_bond", ids)
        self.assertNotIn("transfer_standing", ids)
        self.assertNotIn("transfer_hands", ids)

    def test_a_commission_alone_does_not_earn_the_hands(self):
        """Заказанное ремесло не переходит: переходит то, что делали руками."""
        state = PrototypeState(seed="ordered")
        clear(state)
        state.crafting.learn("mecu.craft.reed_salve")
        ids = {row["id"] for row in endings.offers(state)}
        self.assertNotIn("transfer_hands", ids)
        state.crafting.understanding["mecu.craft.reed_salve"] = 2
        ids = {row["id"] for row in endings.offers(state)}
        self.assertIn("transfer_hands", ids)

    def test_the_most_invested_fact_is_offered_first(self):
        """Вложенное перевешивает вид: доведённое ремесло обгоняет мимоходом принятый принцип."""
        plain = lived("weight-plain")
        self.assertEqual(endings.offers(plain)[0]["id"], "transfer_principle")
        deep = lived("weight-deep")
        deep.crafting.understanding["mecu.craft.reed_salve"] = 5
        self.assertEqual(endings.offers(deep)[0]["id"], "transfer_hands")

    def test_a_deep_craft_is_never_squeezed_out_of_the_offers(self):
        state = lived("squeeze")
        state.crafting.understanding["mecu.craft.reed_salve"] = 5
        ids = {row["id"] for row in endings.offers(state)}
        self.assertIn("transfer_hands", ids)


class SecondLifeTests(unittest.TestCase):
    def _second(self, seed: str, transfer_id: str) -> PrototypeState:
        state = lived(seed)
        state.breakthrough.stage_index = endings.PATH_STAGE
        state.release_life()
        chosen = next(row for row in endings.offers(state) if row["id"] == transfer_id)
        self.assertTrue(state.choose_transfer(chosen["id"]))
        return state

    def test_choosing_a_transfer_starts_the_next_life(self):
        state = self._second("second", "transfer_principle")
        self.assertEqual(state.lives.index, 2)
        self.assertEqual(state.ending, "")
        self.assertEqual(len(state.lives.history), 1)
        self.assertEqual(state.lives.history[0].transfer_id, "transfer_principle")

    def test_exactly_one_transfer_is_taken(self):
        state = lived("one")
        state.breakthrough.stage_index = endings.PATH_STAGE
        state.release_life()
        rows = endings.offers(state)
        self.assertTrue(state.choose_transfer(rows[0]["id"]))
        self.assertFalse(state.choose_transfer(rows[-1]["id"]))
        self.assertEqual(state.lives.carried, rows[0]["id"])

    def test_an_offer_that_was_not_made_is_refused(self):
        state = PrototypeState(seed="fake")
        clear(state)
        state.breakthrough.stage_index = endings.PATH_STAGE
        state.release_life()
        self.assertFalse(state.choose_transfer("transfer_principle"))

    def test_the_world_is_not_rebuilt_and_keeps_ageing(self):
        state = lived("world")
        state.breakthrough.stage_index = endings.PATH_STAGE
        produced = state.economy.snapshot()["telemetry"]["produced"]
        day = state.day
        state.release_life()
        state.choose_transfer(endings.offers(state)[0]["id"])
        self.assertEqual(state.day, day)
        self.assertEqual(state.economy.snapshot()["telemetry"]["produced"], produced)
        run_days(state, 60)
        self.assertGreater(state.economy.snapshot()["telemetry"]["produced"], produced)

    def test_the_new_body_starts_young_and_empty(self):
        state = self._second("young", "transfer_principle")
        self.assertAlmostEqual(state.age_days,
                               endings.SECOND_LIFE_AGE_YEARS * content.DAYS_PER_YEAR)
        self.assertEqual(state.breakthrough.stage_index, 0)
        self.assertEqual(state.build.vessel_id, "")
        self.assertEqual(state.body, 100)
        self.assertEqual(state.supplies, content.STARTING_SUPPLIES)
        self.assertEqual(state.completed_activities, set())
        self.assertEqual(state.activity_mastery_xp, {})

    def test_nobody_remembers_the_previous_person(self):
        state = self._second("forgot", "transfer_principle")
        self.assertEqual(sum(1 for row in state.actors.actors.values() if row.met), 0)
        for row in state.factions.all():
            self.assertFalse(row.known)

    def test_a_carried_principle_is_already_accepted(self):
        state = self._second("principle", "transfer_principle")
        self.assertEqual(len(state.build.principle_ids), 1)

    def test_a_carried_bond_is_the_only_person_who_knows_the_new_body(self):
        state = self._second("bond", "transfer_bond")
        known = [row for row in state.actors.actors.values() if row.met]
        self.assertEqual(len(known), 1)
        relation = state.relationships.known(known[0].actor_id)
        self.assertGreaterEqual(relation.trust, endings.BOND_TRUST)

    def test_a_carried_standing_keeps_the_name_and_its_cause(self):
        state = self._second("standing", "transfer_standing")
        kept = [row for row in state.factions.all() if row.known]
        self.assertEqual(len(kept), 1)
        self.assertGreaterEqual(kept[0].standing, endings.STANDING_KEPT)
        self.assertTrue(kept[0].memories)

    def test_carried_hands_keep_the_recipe_and_half_the_understanding(self):
        state = lived("hands")
        state.crafting.understanding["mecu.craft.reed_salve"] = 5
        state.breakthrough.stage_index = endings.PATH_STAGE
        state.release_life()
        chosen = next(row for row in endings.offers(state)
                      if row["id"] == "transfer_hands")
        state.choose_transfer(chosen["id"])
        self.assertTrue(state.crafting.knows("mecu.craft.reed_salve"))
        self.assertEqual(state.crafting.level("mecu.craft.reed_salve"), 2)

    def test_carried_roads_keep_the_places_and_nothing_else(self):
        state = PrototypeState(seed="roads")
        clear(state)
        for place_id in ("reed_bay", "grey_quarry", "quiet_ford", "rivergate_city"):
            state.known_places.add(place_id)
        state.breakthrough.stage_index = endings.PATH_STAGE
        state.release_life()
        chosen = next(row for row in endings.offers(state)
                      if row["id"] == "transfer_roads")
        before = set(state.known_places)
        state.choose_transfer(chosen["id"])
        self.assertEqual(state.known_places, before)
        self.assertEqual(state.build.principle_ids, [])

    def test_two_full_lives_run_in_one_world(self):
        state = lived("two")
        run_days(state, 2400)
        self.assertTrue(state.ending)
        first_day = state.day
        state.choose_transfer(endings.offers(state)[0]["id"])
        run_days(state, 2400)
        self.assertTrue(state.ending)
        self.assertGreater(state.day, first_day)
        self.assertEqual(len(state.lives.history), 1)
        self.assertTrue(state.economy.balance()["balanced"])


class ProjectionTests(unittest.TestCase):
    def test_the_projection_carries_the_life_without_the_world_truth(self):
        state = lived("proj")
        view = state.presentation()["lives"]
        for key in ("index", "carried", "pathFormed", "canRelease", "history", "offers"):
            self.assertIn(key, view)
        blob = json.dumps(state.presentation(), ensure_ascii=False)
        for secret in ("pending_ending", "hidden_risk", "world_truth"):
            self.assertNotIn(secret, blob)

    def test_everything_survives_json_across_a_transfer(self):
        state = lived("json")
        state.breakthrough.stage_index = endings.PATH_STAGE
        state.release_life()
        json.dumps(state.presentation(), ensure_ascii=False)
        json.dumps(state.snapshot(), ensure_ascii=False)
        state.choose_transfer(endings.offers(state)[0]["id"])
        json.dumps(state.presentation(), ensure_ascii=False)
        json.dumps(state.snapshot(), ensure_ascii=False)

    def test_the_snapshot_declares_its_schema(self):
        state = PrototypeState(seed="schema")
        self.assertEqual(state.lives.snapshot()["schemaVersion"], endings.SCHEMA_VERSION)

    def test_one_seed_gives_one_life(self):
        first = run_days(PrototypeState(seed="same"), 2400)
        second = run_days(PrototypeState(seed="same"), 2400)
        self.assertEqual(first.ending, second.ending)
        self.assertEqual(first.summary, second.summary)


if __name__ == "__main__":
    unittest.main()
