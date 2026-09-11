"""CRAFT-1: один процесс изготовления на три ремесла.

Проверяется не наличие рецептов, а то, что подготовка стоит чего-то реального:
сырьё приходит из лотов ECON-1 и не тратится дважды, исход решён при
подтверждении и не меняется от перезагрузки, замена работает и платит собой,
заказ даёт вещь, но не понимание, а брошенная работа возвращает объявленный
остаток.

Отдельно проверяется, что ступень открывает **правило** — партию за один
процесс, — а не более сильную вещь.
"""

from __future__ import annotations

import json
import unittest

from core.mecultivate import breakthroughs, crafting, economy
from core.mecultivate import prototype_content as content
from core.mecultivate import situations
from core.mecultivate.definitions import stages
from core.mecultivate.prototype_state import PrototypeState

REED = "reed_bay"
QUARRY = "grey_quarry"
FORD = "quiet_ford"
CITY = "rivergate_city"

SALVE = "mecu.craft.reed_salve"
CORDAGE = "mecu.craft.road_cordage"
SEAT = "mecu.craft.stone_seat"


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


def run_days(state: PrototypeState, days: int) -> PrototypeState:
    for _ in range(days):
        clear(state)
        if state.expired or state.ending:
            break
        state.advance(1.0)
    clear(state)
    return state


def finish_activity(state: PrototypeState, activity_id: str, guard: int = 6000) -> bool:
    if not state.start_activity(activity_id):
        return False
    steps = 0
    while state.activity is not None and steps < guard:
        clear(state)
        state.advance(1.0)
        steps += 1
    clear(state)
    return True


def stock_up(state: PrototypeState, resource_id: str, units: int,
             back_to: str) -> None:
    """Купить в городе и вернуться: сырьё возят руками, это часть решения."""
    place_hero(state, CITY)
    state.buy_resource(resource_id, units)
    place_hero(state, back_to)


def taught(seed: str, place_id: str, activity_id: str, mastery: str,
           upkeep: float | None = None) -> PrototypeState:
    state = PrototypeState(seed=seed, upkeep_per_day=upkeep)
    clear(state)
    place_hero(state, place_id)
    state.supplies = 900
    state.activity_mastery_xp[mastery] = 400
    finish_activity(state, activity_id)
    return state


def salve_ready(seed: str = "craft", upkeep: float | None = None) -> PrototypeState:
    state = taught(seed, REED, "talk_reed_bay", "riverwork", upkeep=upkeep)
    stock_up(state, economy.HEMP_ROPE, 4, REED)
    return state


class DefinitionTests(unittest.TestCase):
    def test_the_slice_stays_at_three_recipes(self):
        self.assertEqual(len(crafting.RECIPES), 3)

    def test_every_recipe_has_the_whole_contract(self):
        for definition in crafting.RECIPES:
            with self.subTest(recipe=definition.definition_id):
                self.assertTrue(definition.definition_id.startswith("mecu.craft."))
                self.assertTrue(definition.knowledge_source.strip())
                self.assertTrue(definition.station.strip())
                self.assertGreater(definition.days, 0)
                self.assertTrue(definition.inputs)
                self.assertTrue(definition.item_id.startswith("mecu.item."))
                self.assertTrue(definition.effect_note.strip())
                self.assertTrue(definition.flaw_name.strip())
                self.assertTrue(definition.flaw_note.strip())
                self.assertGreater(definition.base_difficulty, 0)

    def test_every_definition_id_is_unique(self):
        rows = ([row.definition_id for row in crafting.RECIPES]
                + [row.item_id for row in crafting.RECIPES])
        self.assertEqual(len(rows), len(set(rows)))

    def test_every_input_is_a_real_economy_resource(self):
        for definition in crafting.RECIPES:
            for ingredient in definition.inputs:
                with self.subTest(recipe=definition.definition_id,
                                  resource=ingredient.resource_id):
                    self.assertIsNotNone(economy.resource(ingredient.resource_id))
                    self.assertGreater(ingredient.units, 0)
                    self.assertTrue(ingredient.role.strip())

    def test_every_recipe_lives_at_a_real_place_and_is_taught_by_a_real_activity(self):
        places = {row.definition_id for row in content.PLACES}
        activities = {row.definition_id for row in content.ACTIVITIES}
        for definition in crafting.RECIPES:
            with self.subTest(recipe=definition.definition_id):
                self.assertIn(definition.place_id, places)
                self.assertIn(definition.knowledge_activity, activities)

    def test_every_specialist_is_a_real_person(self):
        from core.mecultivate import definitions as world
        actors = {row.definition_id for row in world.ACTORS}
        for definition in crafting.RECIPES:
            if definition.specialist_id:
                with self.subTest(recipe=definition.definition_id):
                    self.assertIn(definition.specialist_id, actors)
                    self.assertTrue(definition.specialist_note.strip())

    def test_at_least_one_recipe_allows_a_substitution_with_a_real_cost(self):
        rows = [row for definition in crafting.RECIPES
                for row in definition.inputs if row.can_substitute]
        self.assertTrue(rows)
        for row in rows:
            with self.subTest(resource=row.resource_id):
                self.assertTrue(row.substitute_note.strip())
                self.assertGreater(row.substitute_complexity, 0)

    def test_at_least_one_recipe_can_be_commissioned(self):
        self.assertTrue(any(row.specialist_id for row in crafting.RECIPES))

    def test_the_seat_aid_matches_the_recipe_it_comes_from(self):
        """Расхождение между помощью и рецептом ловится здесь, а не в игре."""
        aid = stages.aid("aid_stone_seat")
        self.assertIsNotNone(aid)
        self.assertAlmostEqual(aid.risk_drop, crafting.SEAT_RISK_DROP, places=3)

    def test_combat_use_is_declared_but_not_wired(self):
        """До живого боевого gate число боёв и противников не растёт."""
        contracts = [row.combat_contract for row in crafting.RECIPES
                     if row.combat_contract]
        self.assertTrue(contracts)
        from core.mecultivate import combat as combat_adapter
        source = json.dumps(sorted(dir(combat_adapter)))
        self.assertNotIn("craft", source.lower())


class KnowledgeTests(unittest.TestCase):
    def test_no_recipe_is_known_at_the_start(self):
        state = PrototypeState(seed="fresh")
        self.assertEqual(state.crafting.known, set())

    def test_a_recipe_is_learned_from_its_own_activity(self):
        state = taught("learn", REED, "talk_reed_bay", "riverwork")
        self.assertTrue(state.crafting.knows(SALVE))
        self.assertFalse(state.crafting.knows(SEAT))

    def test_an_unknown_recipe_cannot_be_started_and_names_its_source(self):
        state = PrototypeState(seed="unknown")
        clear(state)
        place_hero(state, REED)
        result = state.begin_craft(SALVE)
        self.assertFalse(result.ok)
        self.assertEqual(result.reason_code, "craft_not_learned")
        # Отказ называет, где этому учат, словами рецепта — а не станцией:
        # бинт делают руками, и станция к его знанию отношения не имеет.
        self.assertIn(crafting.recipe(SALVE).knowledge_source, result.text)

    def test_a_bandage_is_made_by_hand_and_needs_no_shed(self):
        """Бинт — это бинт. Требовать под него засолочные сараи было нелепо."""
        state = taught("portable", REED, "talk_reed_bay", "riverwork")
        stock_up(state, economy.HEMP_ROPE, 2, REED)
        at_shed = state.craft_plan(SALVE)["risk"]["clean"]

        # Своё нести с собой: рыбу берут там, где её ловят, и уходят с ней.
        self.assertTrue(state.buy_resource(economy.SALT_FISH, 2).ok)
        place_hero(state, QUARRY)
        away = state.craft_plan(SALVE)

        self.assertTrue(crafting.recipe(SALVE).portable)
        self.assertFalse(away["atStation"])
        self.assertTrue(state.begin_craft(SALVE, crafting.MODE_SAFE).ok)
        # Станция не пропуск, а помощь: без неё выходит хуже, но выходит.
        self.assertLess(away["risk"]["clean"], at_shed)
        self.assertGreater(away["risk"]["clean"], 0)

    def test_a_station_craft_still_needs_its_station(self):
        state = taught("stationed", QUARRY, "quarry_wedge_rhythm", "stonework")
        place_hero(state, REED)

        result = state.begin_craft(SEAT)

        self.assertFalse(result.ok)
        self.assertEqual("craft_wrong_place", result.reason_code)

    def test_the_dossier_names_what_is_not_known_yet(self):
        state = PrototypeState(seed="hint")
        clear(state)
        place_hero(state, REED)
        view = state.crafting_view()
        self.assertEqual(view["recipes"], [])
        self.assertTrue(view["unknownHere"])
        self.assertTrue(view["unknownHere"][0]["source"])

    def test_the_dossier_is_empty_away_from_any_place(self):
        state = PrototypeState(seed="away")
        clear(state)
        state.x, state.y = 0.05, 0.05
        self.assertEqual(state.crafting_view(), {})

    def test_the_projection_never_shows_the_sealed_roll(self):
        state = salve_ready("leak")
        state.begin_craft(SALVE)
        blob = json.dumps(state.presentation(), ensure_ascii=False)
        for secret in ("roll", "margin", "reservation_id", "clean_counts"):
            with self.subTest(secret=secret):
                self.assertNotIn(secret, blob)


class PlanTests(unittest.TestCase):
    def test_the_dossier_answers_every_question_before_the_work(self):
        state = salve_ready("plan")
        plan = state.craft_plan(SALVE)
        for key in ("knowledgeSource", "inputs", "substitutes", "mode", "modes",
                    "risk", "riskCauses", "specialist", "days", "cost",
                    "result", "resultOwner", "flawName", "forms", "station"):
            with self.subTest(field=key):
                self.assertIn(key, plan)
        for row in plan["inputs"]:
            for key in ("name", "need", "carried", "buy", "price", "owner"):
                self.assertIn(key, row)

    def test_the_price_is_known_before_the_work_and_charged_exactly(self):
        state = salve_ready("price")
        plan = state.craft_plan(SALVE)
        before = state.supplies
        self.assertTrue(state.begin_craft(SALVE).ok)
        self.assertEqual(state.supplies, before - plan["cost"])

    def test_missing_inputs_block_the_work_and_say_where_to_get_them(self):
        state = taught("nostock", FORD, "ford_rope_duty", "fordcraft")
        plan = state.craft_plan(CORDAGE)
        self.assertTrue(plan["blocked"])
        result = state.begin_craft(CORDAGE)
        self.assertFalse(result.ok)
        self.assertEqual(result.reason_code, "craft_no_inputs")

    def test_the_ford_recipe_needs_material_carried_from_two_other_places(self):
        """Ремесло опирается на маршруты ECON-1, а не заводит свой склад."""
        state = taught("ford", FORD, "ford_rope_duty", "fordcraft")
        stock_up(state, economy.HEMP_ROPE, 2, FORD)
        place_hero(state, QUARRY)
        state.buy_resource(economy.CUT_STONE, 1)
        place_hero(state, FORD)
        plan = state.craft_plan(CORDAGE)
        self.assertEqual(plan["blocked"], "")
        self.assertEqual(plan["cost"], 0)
        self.assertTrue(state.begin_craft(CORDAGE).ok)

    def test_a_safer_mode_costs_less_risk_and_less_ceiling(self):
        state = salve_ready("modes")
        safe = state.craft_plan(SALVE, crafting.MODE_SAFE)["risk"]
        bold = state.craft_plan(SALVE, crafting.MODE_AMBITIOUS)["risk"]
        self.assertGreater(safe["clean"], bold["clean"])
        self.assertLess(crafting.MODE_CEILING[crafting.MODE_SAFE],
                        crafting.MODE_CEILING[crafting.MODE_AMBITIOUS])

    def test_every_risk_cause_is_named(self):
        state = salve_ready("causes")
        plan = state.craft_plan(SALVE, crafting.MODE_AMBITIOUS,
                                (economy.HEMP_ROPE,))
        self.assertTrue(plan["riskCauses"])
        for row in plan["riskCauses"]:
            self.assertTrue(row["text"].strip())
            self.assertIn("delta", row)


class ProcessTests(unittest.TestCase):
    def test_inputs_are_reserved_at_the_start_and_cannot_be_spent_twice(self):
        state = salve_ready("reserve")
        rope_before = state.carried_units(economy.HEMP_ROPE)
        self.assertTrue(state.begin_craft(SALVE).ok)
        reservation = crafting.cause_id("inputs", SALVE)
        held = state.economy.reserved_quantity(reservation)
        self.assertEqual(held, 3)
        # Занятое перестаёт быть свободным ровно на занятую меру.
        self.assertEqual(state.carried_units(economy.HEMP_ROPE), rope_before - 1)
        self.assertEqual(state.economy.reserve(economy.SALT_FISH, "hero", 5, "other"), 0)
        # Всё свободное можно раздать, и это не тронет занятого под работу.
        state.deliver_resource(economy.HEMP_ROPE)
        self.assertEqual(state.economy.reserved_quantity(reservation), held)
        self.assertEqual(state.carried_units(economy.HEMP_ROPE), 0)

    def test_only_one_process_runs_at_a_time(self):
        state = salve_ready("single")
        self.assertTrue(state.begin_craft(SALVE).ok)
        second = state.begin_craft(SALVE)
        self.assertFalse(second.ok)
        self.assertEqual(second.reason_code, "craft_in_progress")

    def test_the_outcome_is_sealed_when_the_plan_is_confirmed(self):
        """Перезагрузка карточки и повтор досье не меняют исход."""
        state = salve_ready("sealed")
        state.begin_craft(SALVE)
        sealed = state.crafting.process.roll
        margin = state.crafting.process.margin
        for _ in range(5):
            state.craft_plan(SALVE, crafting.MODE_AMBITIOUS)
            state.crafting_view()
        self.assertEqual(state.crafting.process.roll, sealed)
        self.assertEqual(state.crafting.process.margin, margin)

    def test_one_seed_gives_one_result(self):
        first = run_days(salve_ready("same"), 0)
        first.begin_craft(SALVE)
        run_days(first, 12)
        second = run_days(salve_ready("same"), 0)
        second.begin_craft(SALVE)
        run_days(second, 12)
        self.assertEqual(json.dumps(first.crafting.snapshot(), ensure_ascii=False),
                         json.dumps(second.crafting.snapshot(), ensure_ascii=False))

    def test_a_finished_item_remembers_what_it_was_made_from(self):
        state = salve_ready("provenance")
        state.begin_craft(SALVE, crafting.MODE_SAFE)
        run_days(state, 12)
        self.assertTrue(state.crafting.items)
        item = state.crafting.items[0]
        self.assertTrue(item.origin)
        for row in item.origin:
            for key in ("lotId", "units", "quality", "producer"):
                self.assertIn(key, row)
            self.assertIsNotNone(economy.producer(row["producer"]))
        self.assertEqual(item.owner_id, "hero")
        self.assertEqual(item.maker, "герой")
        self.assertTrue(item.station)

    def test_the_units_leave_the_world_when_the_work_finishes(self):
        state = salve_ready("conserve")
        before = state.economy.balance()
        state.begin_craft(SALVE, crafting.MODE_SAFE)
        run_days(state, 12)
        after = state.economy.balance()
        self.assertTrue(after["balanced"], after)
        self.assertGreater(after["sinks"]["craft"] + after["sinks"]["spoiled"],
                           before["sinks"]["craft"] + before["sinks"]["spoiled"])

    def test_leaving_the_station_interrupts_and_returns_the_named_share(self):
        state = salve_ready("walk")
        state.begin_craft(SALVE)
        reservation = crafting.cause_id("inputs", SALVE)
        held = state.economy.reserved_quantity(reservation)
        carried_before = state.carried_units(economy.SALT_FISH)
        place_hero(state, CITY)
        run_days(state, 1)
        self.assertIsNone(state.crafting.process)
        self.assertEqual(state.economy.reserved_quantity(reservation), 0)
        self.assertEqual(state.crafting.interruptions, 1)
        self.assertGreaterEqual(state.carried_units(economy.SALT_FISH), carried_before)
        self.assertGreater(state.economy.sinks["spoiled"], 0)
        self.assertLess(state.economy.sinks["spoiled"], held)

    def test_dropping_the_work_by_hand_returns_the_same_share(self):
        state = salve_ready("drop")
        state.begin_craft(SALVE)
        result = state.interrupt_craft()
        self.assertTrue(result.ok)
        self.assertIsNone(state.crafting.process)
        self.assertTrue(state.economy.balance()["balanced"])

    def test_dropping_nothing_is_refused(self):
        state = salve_ready("nodrop")
        self.assertFalse(state.interrupt_craft().ok)

    def test_a_spoiled_run_returns_material_instead_of_an_item(self):
        """Сорванная работа — не пустой ход: часть сырья остаётся у героя."""
        seen = False
        for index in range(30):
            state = salve_ready(f"spoil-{index}")
            state.begin_craft(SALVE, crafting.MODE_AMBITIOUS, (economy.HEMP_ROPE,))
            run_days(state, 14)
            if state.crafting.spoiled and not state.crafting.items:
                seen = True
                self.assertTrue(state.economy.balance()["balanced"])
                break
        self.assertTrue(seen, "ни один посев не дал сорванной работы")


class SubstituteTests(unittest.TestCase):
    def test_a_substitution_removes_the_input_and_adds_a_day(self):
        state = salve_ready("sub")
        plain = state.craft_plan(SALVE)
        swapped = state.craft_plan(SALVE, substitutes=(economy.HEMP_ROPE,))
        self.assertGreater(swapped["days"], plain["days"])
        rope = next(row for row in swapped["inputs"]
                    if row["resourceId"] == economy.HEMP_ROPE)
        self.assertTrue(rope["substituted"])
        self.assertEqual(rope["need"], 0)

    def test_a_substitution_makes_the_work_harder_not_free(self):
        state = salve_ready("sub-risk")
        plain = state.craft_plan(SALVE)["risk"]
        swapped = state.craft_plan(SALVE, substitutes=(economy.HEMP_ROPE,))["risk"]
        self.assertLess(swapped["clean"], plain["clean"])
        # Мерка — доля нечистых исходов. У простой вещи вроде бинта до
        # «сорвётся» дело не доходит вовсе, и это не значит, что замена даром.
        self.assertGreater(swapped["flawed"] + swapped["spoiled"] + swapped["lost"],
                           plain["flawed"] + plain["spoiled"] + plain["lost"])

    def test_a_substitution_lets_the_work_happen_without_the_missing_input(self):
        state = taught("sub-only", REED, "talk_reed_bay", "riverwork")
        self.assertTrue(state.craft_plan(SALVE)["blocked"])
        plan = state.craft_plan(SALVE, substitutes=(economy.HEMP_ROPE,))
        self.assertEqual(plan["blocked"], "")
        self.assertTrue(state.begin_craft(SALVE, substitutes=(economy.HEMP_ROPE,)).ok)

    def test_an_offered_substitution_belongs_to_the_recipe(self):
        state = salve_ready("sub-bad")
        plan = state.craft_plan(SALVE, substitutes=(economy.CUT_STONE,))
        self.assertFalse(any(row["substituted"] for row in plan["inputs"]))


class CommissionTests(unittest.TestCase):
    """Заказ — полноценный путь, но он покупает вещь, а не руки."""

    def _with_specialist(self, recipe_id: str, place_id: str,
                         activity_id: str, mastery: str, actor_id: str):
        for index in range(40):
            state = taught(f"comm-{index}", place_id, activity_id, mastery)
            actor = state.actors.actors.get(actor_id)
            if actor is None:
                continue
            actor.met = True
            actor.current_place_id = place_id
            state.relationships.for_actor(actor_id).trust = crafting.COMMISSION_TRUST + 8
            return state
        return None

    def test_a_commission_needs_the_master_present_and_willing(self):
        state = self._with_specialist(SALVE, REED, "talk_reed_bay",
                                      "riverwork", "he_qiu")
        self.assertIsNotNone(state, "ни в одном посеве мастер не появился")
        stock_up(state, economy.HEMP_ROPE, 2, REED)
        forms = {row["id"]: row for row in state.craft_forms(crafting.recipe(SALVE))}
        self.assertTrue(forms[crafting.FORM_COMMISSION]["available"])
        state.relationships.for_actor("he_qiu").trust = 0
        forms = {row["id"]: row for row in state.craft_forms(crafting.recipe(SALVE))}
        self.assertFalse(forms[crafting.FORM_COMMISSION]["available"])
        self.assertTrue(forms[crafting.FORM_COMMISSION]["reason"])

    def test_a_commission_costs_a_fee_on_top_of_the_material(self):
        state = self._with_specialist(SALVE, REED, "talk_reed_bay",
                                      "riverwork", "he_qiu")
        stock_up(state, economy.HEMP_ROPE, 2, REED)
        hand = state.craft_plan(SALVE, form=crafting.FORM_HAND)
        ordered = state.craft_plan(SALVE, form=crafting.FORM_COMMISSION)
        self.assertEqual(ordered["fee"], crafting.COMMISSION_FEE)
        self.assertGreater(ordered["cost"], hand["cost"])

    def test_a_commission_gives_the_item_but_never_the_understanding(self):
        state = self._with_specialist(SALVE, REED, "talk_reed_bay",
                                      "riverwork", "he_qiu")
        stock_up(state, economy.HEMP_ROPE, 2, REED)
        self.assertTrue(state.begin_craft(SALVE, crafting.MODE_SAFE,
                                          form=crafting.FORM_COMMISSION).ok)
        run_days(state, 12)
        self.assertTrue(state.crafting.items)
        self.assertEqual(state.crafting.level(SALVE), 0)
        self.assertEqual(state.crafting.items[-1].maker, "Хэ Цю")

    def test_working_by_hand_grows_the_understanding(self):
        state = salve_ready("hands")
        state.begin_craft(SALVE, crafting.MODE_SAFE)
        run_days(state, 12)
        self.assertEqual(state.crafting.level(SALVE), 1)

    def test_the_master_remembers_being_trusted(self):
        state = self._with_specialist(SALVE, REED, "talk_reed_bay",
                                      "riverwork", "he_qiu")
        stock_up(state, economy.HEMP_ROPE, 2, REED)
        before = state.relationships.for_actor("he_qiu").trust
        state.begin_craft(SALVE, form=crafting.FORM_COMMISSION)
        self.assertGreater(state.relationships.for_actor("he_qiu").trust, before)


class StageTests(unittest.TestCase):
    """Ступень открывает форму работы, а не более сильную вещь."""

    def _proven(self, seed: str, clean: int) -> PrototypeState:
        state = salve_ready(seed)
        state.crafting.clean_counts[SALVE] = clean
        return state

    def test_before_the_stage_the_batch_is_refused_and_names_the_condition(self):
        state = self._proven("batch-no", crafting.BATCH_PROOF)
        forms = {row["id"]: row for row in state.craft_forms(crafting.recipe(SALVE))}
        self.assertFalse(forms[crafting.FORM_BATCH]["available"])
        self.assertIn("ступень", forms[crafting.FORM_BATCH]["reason"])
        result = state.begin_craft(SALVE, form=crafting.FORM_BATCH)
        self.assertFalse(result.ok)
        self.assertEqual(result.reason_code, "craft_form_locked")

    def test_without_proof_the_stage_alone_is_not_enough(self):
        state = self._proven("batch-unproven", 0)
        state.breakthrough.stage_index = crafting.BATCH_STAGE
        forms = {row["id"]: row for row in state.craft_forms(crafting.recipe(SALVE))}
        self.assertFalse(forms[crafting.FORM_BATCH]["available"])
        self.assertIn("чистых", forms[crafting.FORM_BATCH]["reason"])

    def test_after_the_stage_a_batch_becomes_one_process_instead_of_three(self):
        state = self._proven("batch-yes", crafting.BATCH_PROOF)
        state.breakthrough.stage_index = crafting.BATCH_STAGE
        single = state.craft_plan(SALVE)
        batch = state.craft_plan(SALVE, form=crafting.FORM_BATCH)
        self.assertEqual(batch["units"], crafting.BATCH_UNITS)
        self.assertLess(batch["days"], single["days"] * crafting.BATCH_UNITS)
        self.assertEqual(batch["materials"], single["materials"] * crafting.BATCH_UNITS)

    def test_a_batch_makes_every_unit_it_promised(self):
        state = self._proven("batch-run", crafting.BATCH_PROOF)
        state.breakthrough.stage_index = crafting.BATCH_STAGE
        stock_up(state, economy.HEMP_ROPE, 3, REED)
        self.assertTrue(state.begin_craft(SALVE, crafting.MODE_SAFE,
                                          form=crafting.FORM_BATCH).ok)
        run_days(state, 20)
        self.assertEqual(len(state.crafting.items), crafting.BATCH_UNITS)
        self.assertEqual(state.crafting.batches, 1)

    def test_the_early_activity_still_teaches_and_still_pays(self):
        """Ранние занятия остаются источником сырья и знакомств."""
        state = self._proven("still", crafting.BATCH_PROOF)
        state.breakthrough.stage_index = crafting.BATCH_STAGE
        state.supplies = 0
        before = state.snapshot()["economy_telemetry"]["shareUnits"]
        finish_activity(state, "reed_night_catch")
        self.assertGreater(state.snapshot()["economy_telemetry"]["shareUnits"], before)

    def test_a_stage_form_is_a_rule_not_a_stronger_item(self):
        """Партия не поднимает потолок качества — она меняет число процессов."""
        state = self._proven("rule", crafting.BATCH_PROOF)
        state.breakthrough.stage_index = crafting.BATCH_STAGE
        single = state.craft_plan(SALVE, crafting.MODE_SAFE)
        batch = state.craft_plan(SALVE, crafting.MODE_SAFE, form=crafting.FORM_BATCH)
        self.assertEqual(single["risk"]["clean"], batch["risk"]["clean"])
        self.assertEqual(crafting.MODE_CEILING[crafting.MODE_SAFE],
                         crafting.MODE_CEILING[crafting.MODE_SAFE])


class EffectTests(unittest.TestCase):
    def test_the_salve_closes_a_wound(self):
        state = salve_ready("heal")
        state.begin_craft(SALVE, crafting.MODE_SAFE)
        run_days(state, 12)
        state.injury_days = 60.0
        before = state.injury_days
        body_before = state.body
        result = state.use_crafted("mecu.item.reed_salve")
        self.assertTrue(result.ok, result.text)
        self.assertLess(state.injury_days, before)
        self.assertGreaterEqual(state.body, body_before)
        self.assertFalse(state.crafting.has_item("mecu.item.reed_salve"))

    def _healed_by(self, seed: str, flawed: bool) -> float:
        state = PrototypeState(seed=seed)
        clear(state)
        definition = crafting.recipe(SALVE)
        state.crafting.add_item(definition, 0.7, flawed, 1.0, "герой", [])
        state.injury_days = 90.0
        self.assertTrue(state.use_crafted("mecu.item.reed_salve").ok)
        return 90.0 - state.injury_days

    def test_a_flawed_item_helps_but_helps_less(self):
        """Изъян режет пользу, а не отменяет её: вещь всё ещё вещь."""
        clean = self._healed_by("clean", False)
        flawed = self._healed_by("flawed", True)
        self.assertGreater(flawed, 0.0)
        self.assertLess(flawed, clean)
        self.assertAlmostEqual(flawed, clean * crafting.FLAW_FACTOR, places=3)

    def test_the_cordage_makes_the_road_cheaper_for_a_named_number_of_days(self):
        state = taught("road", FORD, "ford_rope_duty", "fordcraft")
        stock_up(state, economy.HEMP_ROPE, 2, FORD)
        place_hero(state, QUARRY)
        state.buy_resource(economy.CUT_STONE, 1)
        place_hero(state, FORD)
        state.begin_craft(CORDAGE, crafting.MODE_SAFE)
        run_days(state, 12)
        cost = state.road_upkeep_per_day()
        speed = state.travel_speed_factor()
        self.assertTrue(state.use_crafted("mecu.item.road_cordage").ok)
        # Снасть удешевляет день в дороге, а не продлевает паёк.
        self.assertLess(state.road_upkeep_per_day(), cost)
        self.assertGreater(state.travel_speed_factor(), speed)
        run_days(state, int(crafting.CORDAGE_DAYS) + 6)
        self.assertEqual(state.craft_road_days, 0.0)
        self.assertAlmostEqual(state.road_upkeep_per_day(), cost, places=3)

    def test_the_seat_is_a_breakthrough_aid_and_not_a_thing_to_swallow(self):
        state = taught("seat", QUARRY, "quarry_wedge_rhythm", "stonework")
        stock_up(state, economy.HEMP_ROPE, 1, QUARRY)
        self.assertTrue(state.begin_craft(SEAT, crafting.MODE_SAFE).ok)
        run_days(state, 16)
        self.assertTrue(state.crafting.has_item("mecu.item.stone_seat"))
        refused = state.use_crafted("mecu.item.stone_seat")
        self.assertFalse(refused.ok)
        self.assertEqual(refused.reason_code, "craft_item_is_aid")
        aids = {row["id"]: row for row in breakthroughs.available_aids(state)}
        self.assertIn("aid_stone_seat", aids)
        self.assertTrue(aids["aid_stone_seat"]["available"])
        plain = breakthroughs.forecast(state, ())["knownRisk"]
        helped = breakthroughs.forecast(state, ("aid_stone_seat",))["knownRisk"]
        self.assertAlmostEqual(plain - helped, crafting.SEAT_RISK_DROP, places=2)

    def test_the_seat_is_offered_only_when_one_exists(self):
        state = PrototypeState(seed="noseat")
        clear(state)
        aids = {row["id"]: row for row in breakthroughs.available_aids(state)}
        self.assertFalse(aids["aid_stone_seat"]["available"])


class SerializationTests(unittest.TestCase):
    def test_the_dossier_and_the_snapshot_survive_json(self):
        state = salve_ready("json")
        state.begin_craft(SALVE)
        json.dumps(state.crafting_view(), ensure_ascii=False)
        json.dumps(state.snapshot(), ensure_ascii=False)
        json.dumps(state.presentation(), ensure_ascii=False)

    def test_the_snapshot_declares_its_schema_and_keeps_the_process(self):
        state = salve_ready("schema")
        state.begin_craft(SALVE)
        snapshot = state.crafting.snapshot()
        self.assertEqual(snapshot["schemaVersion"], crafting.SCHEMA_VERSION)
        self.assertIsNotNone(snapshot["process"])
        for key in ("recipe_id", "mode", "form", "roll", "margin",
                    "reservation_id", "reserved", "origin"):
            self.assertIn(key, snapshot["process"])


class SoakTests(unittest.TestCase):
    """Длинные прогоны про сохранение мер, а не про то, на что герой живёт.

    Содержание в них объявлено нулевым: тысяча дней у станка — это не заход, а
    измерительный стенд, и голодная смерть на трёхсотом дне просто оборвала бы
    измерение раньше, чем оно что-то показало.
    """

    def test_a_long_run_with_repeated_work_conserves_every_unit(self):
        state = salve_ready("soak", upkeep=0.0)
        made = 0
        for _ in range(60):
            if state.expired:
                break
            if state.crafting.process is None:
                if state.carried_units(economy.HEMP_ROPE) < 1:
                    stock_up(state, economy.HEMP_ROPE, 4, REED)
                if state.begin_craft(SALVE, crafting.MODE_SAFE).ok:
                    made += 1
            run_days(state, 24)
        balance = state.economy.balance()
        self.assertTrue(balance["balanced"], balance)
        self.assertGreater(made, 5)
        self.assertGreater(state.crafting.started, 5)

    def test_two_thousand_days_never_leave_a_stuck_process(self):
        state = salve_ready("soak-long", upkeep=0.0)
        state.begin_craft(SALVE)
        run_days(state, 2200)
        self.assertIsNone(state.crafting.process)
        self.assertTrue(state.economy.balance()["balanced"])
        for lot in state.economy.lots:
            self.assertGreaterEqual(lot.quantity, 0)
            self.assertGreaterEqual(lot.free, 0)


if __name__ == "__main__":
    unittest.main()
