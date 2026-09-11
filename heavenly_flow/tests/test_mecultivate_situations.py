"""B5c: свободные ситуации и причинные последствия.

Проверяется контракт, а не текст: ситуация возникает из настоящего состояния
мира, стоит ровно того, что обещала, не повторяется бесконечно, не спорит с
событиями B5b и не показывает игроку того, чего он не наблюдал.
"""

from __future__ import annotations

import json
import unittest

from core.mecultivate import prototype_content as content
from core.mecultivate import situations
from core.mecultivate.prototype_state import PrototypeState
from core.mecultivate.prototype_world import DISCOVERED


# Контексты и формы перечислены здесь, а не собраны из самого каталога:
# иначе проверка согласилась бы с любой опечаткой в контенте.
CONTEXTS = {
    situations.CONTEXT_ROAD, situations.CONTEXT_LOCAL, situations.CONTEXT_PEOPLE,
    situations.CONTEXT_BODY, situations.CONTEXT_TECHNIQUE,
    situations.CONTEXT_CULTIVATION, situations.CONTEXT_EXPLORE,
}
FORMS = {situations.FORM_RECORD, situations.FORM_OPPORTUNITY, situations.FORM_CHOICE}


def clear(state: PrototypeState) -> None:
    state.dismiss_notice()
    state.set_paused(False)


def place_hero(state: PrototypeState, place_id: str) -> None:
    place = next(row for row in content.PLACES if row.definition_id == place_id)
    state.x, state.y = place.x, place.y


def travelling(seed: str = "b5c", days: int = 26) -> PrototypeState:
    """Герой в дороге и уже не в первый день: это условие дорожных ситуаций.

    Содержание объявлено нулевым: расписание случаев меряется девятьюстами
    днями дороги, а столько еды в мешок не влезает. Этот файл проверяет, когда
    мир задаёт вопрос, а не на что герой живёт.
    """
    state = PrototypeState(seed=seed, upkeep_per_day=0.0)
    clear(state)
    state.set_destination(0.960, 0.060)
    for _ in range(days):
        if state.blocked_by_event():
            state.resolve_decision(state.notice["choices"][0]["id"])
        clear(state)
        state.advance(1.0)
    clear(state)
    if not state.moving:
        state.set_destination(0.040, 0.940)
    return state


def working(seed: str = "b5c-work", activity_id: str = "mend_reed_nets") -> PrototypeState:
    """Герой за местной работой в поселении."""
    state = PrototypeState(seed=seed)
    clear(state)
    place_hero(state, "reed_bay")
    assert state.start_activity(activity_id), activity_id
    return state


def force(state: PrototypeState) -> None:
    """Разрешить директору сработать прямо сейчас, не подделывая условия.

    Тихое начало жизни — правило про игрока, а не про директора: он молчит
    первые дни, пока человек разбирается, чем заняться. Проверке поведения
    самого директора это окно не нужно, поэтому она прожитыми днями из него
    выходит.
    """
    if state.day < situations.QUIET_START_DAYS:
        state.day = float(situations.QUIET_START_DAYS)
    state.situations.next_day = state.day
    state.situations.last_day = state.day - situations.GLOBAL_COOLDOWN_DAYS - 1


def drive(state: PrototypeState, days: int, choose: str = "fallback") -> list[dict]:
    """Прожить дни, отвечая на свободные случаи и закрывая прочие карточки."""
    seen = []
    for _ in range(days):
        notice = state.notice or {}
        if notice.get("kind") == "situation":
            definition = situations.situation(notice["situationId"])
            picked = (situations.fallback_choice(definition, state).choice_id
                      if choose == "fallback" else choose)
            seen.append({"id": definition.definition_id, "choice": picked,
                         "day": int(state.day)})
            state.resolve_decision(picked)
            state.set_paused(False)
        elif state.blocked_by_event():
            state.resolve_decision(notice["choices"][0]["id"])
            state.set_paused(False)
        elif state.paused:
            clear(state)
        state.advance(1.0)
        if state.expired:
            break
    return seen


def hunted(seed: str = "b5c-hunt") -> tuple[PrototypeState, object, object]:
    """Знакомый искатель, чьё преследование уже активно."""
    state = PrototypeState(seed=seed)
    clear(state)
    pressure = next(row for row in state.world_truth.pressures.values()
                    if row.target_id == "spirit_spring")
    state.opportunity_state["spirit_spring"] = DISCOVERED
    state.day = float(pressure.arrival_day)
    state._check_world_changes()
    actor = state.actors.actor_for_pressure(pressure.definition_id)
    state.notice = None
    place = state._world_location("spirit_spring")
    state.x, state.y = place.x, place.y
    state._check_actor_meetings()
    state.resolve_decision("actor_leave")
    clear(state)
    relation = state.relationships.for_actor(actor.actor_id)
    relation.start_pursuit(state.day, delay_days=0)
    return state, actor, relation


class DefinitionTests(unittest.TestCase):
    def test_every_situation_is_stable_and_complete(self):
        seen = set()
        for definition in situations.SITUATIONS:
            with self.subTest(situation=definition.definition_id):
                self.assertNotIn(definition.definition_id, seen)
                seen.add(definition.definition_id)
                self.assertTrue(definition.title)
                self.assertTrue(definition.text)
                self.assertIn(definition.context, CONTEXTS)
                self.assertIn(definition.trigger,
                              {situations.TRIGGER_TRAVEL, situations.TRIGGER_ACTIVITY,
                               situations.TRIGGER_ANY})
                self.assertIn(definition.form, FORMS)
                if definition.form == situations.FORM_CHOICE:
                    # Настоящий выбор без второго исхода — это остановка мира
                    # без причины её устраивать.
                    self.assertGreaterEqual(len(definition.choices), 2)
                    self.assertLessEqual(len(definition.choices), 3)
                else:
                    # Запись и возможность — одна строка и одно предложение.
                    self.assertEqual(1, len(definition.choices))
                self.assertGreaterEqual(definition.max_occurrences, 1)
                self.assertGreater(definition.cooldown_days, 0)
                for choice in definition.choices:
                    self.assertTrue(choice.label)
                    self.assertTrue(choice.hint, "цена обязана быть написана на кнопке")
                    self.assertTrue(choice.note, "исход обязан оставить запись")

    def test_every_situation_has_exactly_one_default_outcome(self):
        """У всего, что мир решает сам, есть ровно один исход по умолчанию.

        Открытая возможность — исключение и единственное: мир за игрока её не
        берёт, а невзятая возможность просто истекает. Поэтому исхода по
        умолчанию у неё нет и быть не должно.
        """
        for definition in situations.SITUATIONS:
            with self.subTest(situation=definition.definition_id):
                if definition.form == situations.FORM_OPPORTUNITY:
                    self.assertEqual(0, sum(row.fallback for row in definition.choices))
                    self.assertGreater(definition.offer_days, 0)
                    continue
                self.assertEqual(1, sum(row.fallback for row in definition.choices))

    def test_choice_ids_are_globally_unique_for_telemetry(self):
        choice_ids = [choice.choice_id for definition in situations.SITUATIONS
                      for choice in definition.choices]
        self.assertEqual(len(choice_ids), len(set(choice_ids)))

    def test_all_three_contexts_are_covered(self):
        contexts = {row.context for row in situations.SITUATIONS}
        self.assertLessEqual({situations.CONTEXT_ROAD, situations.CONTEXT_LOCAL,
                              situations.CONTEXT_PEOPLE}, contexts)
        self.assertLessEqual(contexts, CONTEXTS)

    def test_every_requirement_names_a_real_fact(self):
        for definition in situations.SITUATIONS:
            for name in definition.requires + definition.forbids:
                with self.subTest(situation=definition.definition_id, fact=name):
                    self.assertIn(name, situations.FACTS)


class EligibilityTests(unittest.TestCase):
    def test_a_road_situation_never_appears_while_standing_still(self):
        state = PrototypeState(seed="b5c-still")
        clear(state)
        definition = situations.situation("road_washed_ford")
        self.assertFalse(situations.eligible(state, definition))

    def test_a_settlement_situation_does_not_reach_a_hermit_court(self):
        state = PrototypeState(seed="b5c-hermit")
        clear(state)
        court = next(row for row in content.OPPORTUNITIES
                     if row.definition_id == "hermit_court")
        state.x, state.y = court.x, court.y
        state.advance(1.0)
        clear(state)
        self.assertTrue(state.start_activity("read_hermit_notes"))
        definition = situations.situation("local_short_pay")
        self.assertFalse(situations.eligible(state, definition))

    def test_a_trial_is_never_interrupted_by_a_free_situation(self):
        state = PrototypeState(seed="b5c-trial")
        clear(state)
        grove = next(row for row in content.OPPORTUNITIES
                     if row.definition_id == "iron_grove")
        state.opportunity_state["iron_grove"] = DISCOVERED
        state.x, state.y = grove.x, grove.y
        self.assertTrue(state.start_activity("iron_bark_trial"))
        force(state)
        state.advance(1.0)
        self.assertNotEqual((state.notice or {}).get("kind"), "situation")
        self.assertEqual(state.situations.pending_id, "")

    def test_a_lead_situation_needs_an_unverified_lead(self):
        state = travelling("b5c-lead")
        definition = situations.situation("road_others_trail")
        self.assertFalse(situations.eligible(state, definition))
        state.learn_rumor("rumor_bell")
        self.assertTrue(situations.eligible(state, definition))
        state.knowledge.verified_rumors.add("rumor_bell")
        self.assertFalse(situations.eligible(state, definition))

    def test_local_skill_must_belong_to_the_current_job(self):
        state = working("b5c-current-skill")
        state.activity_mastery_xp["stonework"] = 100
        definition = situations.situation("local_water_rises")
        self.assertFalse(situations.eligible(state, definition))
        state.activity_mastery_xp["riverwork"] = 40
        self.assertTrue(situations.eligible(state, definition))


class SchedulingTests(unittest.TestCase):
    def test_one_seed_produces_one_sequence(self):
        first = drive(travelling("b5c-same"), 900)
        second = drive(travelling("b5c-same"), 900)
        self.assertEqual(first, second)
        self.assertTrue(first, "за 900 дней дороги ни одного случая — расписание мертво")

    def test_different_seeds_are_not_forced_to_agree(self):
        runs = {seed: drive(travelling(seed), 900) for seed in
                ("b5c-a", "b5c-b", "b5c-c", "b5c-d", "b5c-e")}
        starts = {tuple(rows[0].items()) if rows else () for rows in runs.values()}
        self.assertGreater(len(starts), 1)

    def test_only_one_situation_is_pending_at_a_time(self):
        state = travelling("b5c-single")
        force(state)
        state.advance(1.0)
        self.assertTrue(state.situations.pending_id)
        pending = state.situations.pending_id
        raised = state.situations.triggered
        force(state)
        state.advance(1.0)
        self.assertEqual(state.situations.pending_id, pending)
        # Пока карточка открыта, директор не поднимает вообще ничего — ни
        # второй карточки, ни тихой записи.
        self.assertEqual(state.situations.triggered, raised)

    def test_a_repeated_situation_is_blocked_by_its_budget(self):
        state = travelling("b5c-budget")
        definition = situations.situation("road_washed_ford")
        for _ in range(definition.max_occurrences):
            situations.raise_situation(state, definition)
            situations.resolve(state, "ford_wait")
            state.situations.cooldowns[definition.definition_id] = -1.0
        self.assertFalse(situations.eligible(state, definition))
        self.assertIn(definition, situations.blocked_by_budget(state))
        self.assertEqual(state.telemetry()["repeatedSituationsBlocked"],
                         len(state.situations.blocked_ids))

    def test_a_cooldown_silences_a_situation_without_spending_its_budget(self):
        state = travelling("b5c-cooldown")
        definition = situations.situation("road_washed_ford")
        situations.raise_situation(state, definition)
        situations.resolve(state, "ford_wait")
        self.assertEqual(state.situations.occurrences[definition.definition_id], 1)
        self.assertFalse(situations.eligible(state, definition))
        state.day += definition.cooldown_days + 1
        self.assertTrue(situations.eligible(state, definition))

    def test_the_interruption_budget_protects_a_chosen_occupation(self):
        """Исчерпанный бюджет закрывает карточку, а не жизнь вокруг занятия.

        Останавливает мир только настоящий выбор, и защищать занятие нужно
        именно от него. Короткая запись и открытая возможность ничего не
        отменяют: запрещать их этим бюджетом значило бы выключить IR4 ровно
        там, где он и задуман.
        """
        state = working("b5c-interrupt")
        state.situations.interruptions = situations.INTERRUPTION_BUDGET
        force(state)
        state.advance(1.0)
        self.assertEqual(state.situations.pending_id, "")
        self.assertIsNone(state.notice)
        self.assertIsNotNone(state.activity)
        for definition in situations.SITUATIONS:
            if definition.form == situations.FORM_CHOICE:
                self.assertFalse(situations.eligible(state, definition),
                                 definition.definition_id)


class PriorityTests(unittest.TestCase):
    def test_pursuit_and_a_free_situation_never_open_together(self):
        state, _actor, _relation = hunted("b5c-priority")
        state.set_destination(0.500, 0.580)
        state.advance(1.0)
        clear(state)
        force(state)
        for _ in range(6):
            state.advance(1.0)
            if state.blocked_by_event():
                break
        self.assertEqual((state.notice or {}).get("kind"), "actor_pursuit")
        self.assertEqual(state.situations.pending_id, "")

    def test_a_free_situation_waits_for_an_already_open_card(self):
        state = travelling("b5c-wait")
        state._raise_notice("clue", "След", "Что-то на обочине.")
        force(state)
        state.advance(1.0)
        self.assertEqual(state.situations.pending_id, "")
        self.assertEqual((state.notice or {}).get("kind"), "clue")


class ProgressTests(unittest.TestCase):
    def test_an_interruption_keeps_the_days_already_worked(self):
        state = working("b5c-progress")
        for _ in range(6):
            state.advance(1.0)
        done = state.activity["days_done"]
        self.assertGreater(done, 0.0)
        force(state)
        state.advance(1.0)
        self.assertEqual((state.notice or {}).get("kind"), "situation")
        self.assertIsNotNone(state.activity)
        # Прерывание не отбрасывает занятие к нулю: карточка застала его на ходу.
        self.assertGreaterEqual(state.activity["days_done"], done)
        held = state.activity["days_done"]

        state.resolve_decision("water_keep_wage"
                               if state.situations.pending_id == "local_water_rises"
                               else situations.fallback_choice(
                                   situations.situation(state.situations.pending_id), state).choice_id)
        state.set_paused(False)
        self.assertIsNotNone(state.activity)
        self.assertGreaterEqual(state.activity["days_done"], done)

    def test_a_paused_card_creates_no_time_debt(self):
        state = travelling("b5c-debt")
        force(state)
        state.advance(1.0)
        self.assertTrue(state.blocked_by_event())
        day = state.day
        for _ in range(20):
            state.advance(1.0)
        self.assertEqual(state.day, day)

    def test_a_route_continues_after_the_card_is_answered(self):
        state = travelling("b5c-resume")
        force(state)
        state.advance(1.0)
        self.assertEqual((state.notice or {}).get("kind"), "situation")
        self.assertTrue(state.moving, "карточка не имеет права стирать маршрут")
        definition = situations.situation(state.situations.pending_id)
        state.resolve_decision(situations.fallback_choice(definition, state).choice_id)
        state.set_paused(False)
        state.advance(1.0)
        self.assertTrue(state.moving)

    def test_an_outcome_is_paid_exactly_once(self):
        state = travelling("b5c-once")
        definition = situations.situation("road_washed_ford")
        situations.raise_situation(state, definition)
        supplies = state.supplies
        self.assertTrue(situations.resolve(state, "ford_pay"))
        self.assertEqual(state.supplies, supplies - 8)
        self.assertFalse(situations.resolve(state, "ford_pay"))
        self.assertEqual(state.supplies, supplies - 8)

    def test_unaffordable_prices_are_disabled_and_cannot_be_clipped_to_free(self):
        state = travelling("b5c-poor")
        state.supplies = 0
        state.body = 5
        definition = situations.situation("road_washed_ford")
        situations.raise_situation(state, definition)
        choices = {row["id"]: row for row in state.notice["choices"]}
        self.assertFalse(choices["ford_pay"]["enabled"])
        self.assertFalse(choices["ford_wade"]["enabled"])
        self.assertFalse(situations.resolve(state, "ford_pay"))
        self.assertFalse(situations.resolve(state, "ford_wade"))
        self.assertEqual(0, state.supplies)
        self.assertEqual(5, state.body)
        self.assertEqual("road_washed_ford", state.situations.pending_id)

    def test_resolution_requires_the_matching_live_card(self):
        state = travelling("b5c-card-match")
        definition = situations.situation("road_washed_ford")
        situations.raise_situation(state, definition)
        state.notice = {"kind": "world", "title": "Другая история", "choices": []}
        resolved = state.situations.resolved
        self.assertFalse(situations.resolve(state, "ford_wait"))
        self.assertEqual(resolved, state.situations.resolved)


class CostTests(unittest.TestCase):
    def test_every_choice_charges_what_its_hint_promises(self):
        """Цена написана на кнопке и берётся ровно одна — какой бы ни была форма.

        Момент оплаты у форм разный, и это часть контракта: запись платит в
        миг появления, возможность — в миг согласия, выбор — при ответе.
        Проверяется каждый из трёх, а не только тот, что удобнее.
        """
        for definition in situations.SITUATIONS:
            for choice in definition.choices:
                with self.subTest(situation=definition.definition_id,
                                  choice=choice.choice_id):
                    state = travelling(f"b5c-cost-{choice.choice_id}")
                    state.supplies = 120
                    state.body = 80
                    day, supplies, body = state.day, state.supplies, state.body
                    if definition.form == situations.FORM_RECORD:
                        situations.raise_situation(state, definition)
                    elif definition.form == situations.FORM_OPPORTUNITY:
                        situations.raise_situation(state, definition)
                        day, supplies, body = state.day, state.supplies, state.body
                        self.assertTrue(situations.take_offer(
                            state, definition.definition_id, choice.choice_id))
                    else:
                        situations.raise_situation(state, definition)
                        day, supplies, body = state.day, state.supplies, state.body
                        self.assertTrue(situations.resolve(state, choice.choice_id))
                    self.assertEqual(int(state.day - day), choice.days)
                    self.assertEqual(state.supplies - supplies, choice.supplies)
                    self.assertEqual(state.body - body, choice.body)

    def test_walking_away_ends_the_shift_without_losing_its_days(self):
        state = working("b5c-walk")
        for _ in range(5):
            state.advance(1.0)
        done = state.activity["days_done"]
        definition = situations.situation("local_short_pay")
        situations.raise_situation(state, definition)
        self.assertTrue(situations.resolve(state, "pay_walk"))
        self.assertIsNone(state.activity)
        self.assertAlmostEqual(state.activity_progress["mend_reed_nets"], done, places=6)

    def test_following_a_trail_sharpens_one_unverified_lead(self):
        state = travelling("b5c-verify")
        state.learn_rumor("rumor_bell")
        self.assertNotIn("rumor_bell", state.knowledge.verified_rumors)
        definition = situations.situation("road_others_trail")
        situations.raise_situation(state, definition)
        self.assertTrue(situations.resolve(state, "trail_follow"))
        self.assertIn("rumor_bell", state.knowledge.verified_rumors)

    def test_a_favour_settles_the_blockade_and_costs_trust(self):
        state, actor, relation = hunted("b5c-favour")
        relation.trust = 30
        definition = situations.situation("people_call_favour")
        self.assertTrue(situations.eligible(state, definition)
                        or not situations.matches_trigger(state, definition))
        situations.raise_situation(state, definition)
        self.assertTrue(situations.resolve(state, "favour_ask"))
        self.assertEqual(relation.trust, 18)
        self.assertEqual(relation.pursuit_state, "settled")


class CausalityTests(unittest.TestCase):
    def test_the_cause_id_is_stable_and_reaches_the_record(self):
        state = travelling("b5c-cause")
        definition = situations.situation("road_washed_ford")
        index = state.situations.triggered + 1
        situations.raise_situation(state, definition)
        cause = state.situations.pending_cause
        self.assertEqual(cause, f"situation:road_washed_ford:{index}")
        situations.resolve(state, "ford_wait")
        record = state.situations.history[-1]
        self.assertEqual(record["cause"], cause)
        self.assertEqual(record["result"], situations.RESOLVED)
        self.assertNotIn("cause", situations.view(state)["history"][-1])

    def test_a_people_outcome_is_remembered_with_its_cause(self):
        state, actor, relation = hunted("b5c-memory")
        definition = situations.situation("people_call_favour")
        situations.raise_situation(state, definition)
        cause = state.situations.pending_cause
        situations.resolve(state, "favour_ask")
        self.assertEqual(relation.memories[-1].cause_id, cause)

    def test_the_chronicle_keeps_the_line_the_outcome_wrote(self):
        state = travelling("b5c-chronicle")
        definition = situations.situation("road_washed_ford")
        situations.raise_situation(state, definition)
        situations.resolve(state, "ford_wade")
        joined = " ".join(state.presentation()["log"])
        self.assertIn("вброд", joined.lower())

    def test_a_cancelled_situation_spends_no_budget(self):
        state = travelling("b5c-cancel")
        definition = situations.situation("road_washed_ford")
        situations.raise_situation(state, definition)
        self.assertTrue(situations.cancel(state, "мир передумал"))
        self.assertEqual(state.situations.occurrences.get(definition.definition_id, 0), 0)
        self.assertEqual(state.situations.cancelled, 1)
        self.assertEqual(state.situations.state_of(definition.definition_id),
                         situations.CANCELLED)

    def test_a_cancelled_event_does_not_reuse_its_cause_id(self):
        state = travelling("b5c-cancel-cause")
        definition = situations.situation("road_washed_ford")
        index = state.situations.triggered + 1
        situations.raise_situation(state, definition)
        first = state.situations.pending_cause
        situations.cancel(state, "путь изменился")
        situations.raise_situation(state, definition)
        second = state.situations.pending_cause
        self.assertEqual(f"situation:road_washed_ford:{index}", first)
        self.assertEqual(f"situation:road_washed_ford:{index + 1}", second)


class ProjectionTests(unittest.TestCase):
    def _strings(self, payload) -> list[str]:
        rows = []
        if isinstance(payload, dict):
            for key, value in payload.items():
                rows.append(str(key))
                rows.extend(self._strings(value))
        elif isinstance(payload, (list, tuple)):
            for value in payload:
                rows.extend(self._strings(value))
        elif isinstance(payload, str):
            rows.append(payload)
        return rows

    def test_the_catalogue_of_possible_situations_never_reaches_the_player(self):
        """Игрок видит только то, что с ним случилось.

        Случившееся событие называет себя: открытую возможность нужно чем-то
        взять, и без её имени интерфейс этого не сделает. Проверяется поэтому
        именно каталог непроисшедшего — и отдельно нетронутый мир, в котором
        не случилось ещё ничего.
        """
        state = travelling("b5c-leak")
        values = self._strings(state.presentation())
        happened = set(state.situations.occurrences)
        for definition in situations.SITUATIONS:
            if definition.definition_id in happened:
                continue
            with self.subTest(situation=definition.definition_id):
                self.assertNotIn(definition.definition_id, values)
        for name in situations.FACTS:
            self.assertNotIn(name, values)

        fresh = self._strings(PrototypeState(seed="b5c-leak-fresh").presentation())
        for definition in situations.SITUATIONS:
            with self.subTest(situation=definition.definition_id, world="fresh"):
                self.assertNotIn(definition.definition_id, fresh)

    def test_only_the_open_card_names_its_situation(self):
        state = travelling("b5c-open")
        force(state)
        state.advance(1.0)
        payload = state.presentation()
        self.assertEqual(payload["notice"]["situationId"], state.situations.pending_id)
        self.assertEqual(payload["situations"]["pending"], state.situations.pending_id)
        others = [row.definition_id for row in situations.SITUATIONS
                  if row.definition_id != state.situations.pending_id
                  and row.definition_id not in state.situations.occurrences]
        values = self._strings(payload["situations"])
        for row in others:
            self.assertNotIn(row, values)

    def test_no_private_goal_or_hidden_leg_leaks_through_a_situation(self):
        state, actor, _relation = hunted("b5c-private")
        values = self._strings(state.presentation())
        self.assertNotIn(actor.definition.private_goal, values)
        self.assertNotIn(actor.leg.destination_id, values)

    def test_the_snapshot_and_projection_survive_json(self):
        state = travelling("b5c-json")
        force(state)
        state.advance(1.0)
        json.dumps(state.presentation(), ensure_ascii=False)
        json.dumps(state.snapshot(), ensure_ascii=False)
        self.assertIn("situations", state.snapshot())

    def test_resolved_causal_ids_stay_in_debug_state_not_player_projection(self):
        state = travelling("b5c-hidden-cause")
        definition = situations.situation("road_washed_ford")
        situations.raise_situation(state, definition)
        cause = state.situations.pending_cause
        situations.resolve(state, "ford_wait")
        self.assertIn(cause, json.dumps(state.snapshot(), ensure_ascii=False))
        self.assertNotIn(cause, json.dumps(state.presentation(), ensure_ascii=False))


class TelemetryTests(unittest.TestCase):
    def test_telemetry_counts_every_required_field(self):
        state = travelling("b5c-telemetry")
        force(state)
        state.advance(1.0)
        before = state.telemetry()
        definition = situations.situation(state.situations.pending_id)
        choice = situations.fallback_choice(definition, state)
        state.resolve_decision(choice.choice_id)
        payload = state.telemetry()
        for key in ("situationsTriggered", "situationsResolved", "situationsCancelled",
                    "situationInterruptions", "repeatedSituationsBlocked",
                    "situationOutcomes", "situationsSeen", "situationRecords",
                    "situationOffersOpened", "situationOffersTaken",
                    "situationOffersMissed"):
            self.assertIn(key, payload)
        self.assertEqual(payload["situationsTriggered"],
                         before["situationsTriggered"])
        self.assertEqual(payload["situationsResolved"],
                         before["situationsResolved"] + 1)
        self.assertEqual(payload["situationOutcomes"][choice.choice_id], 1)
        self.assertIn(definition.definition_id, payload["situationsSeen"])

    def test_interruptions_are_counted_separately_from_road_events(self):
        state = working("b5c-count")
        force(state)
        state.advance(1.0)
        self.assertEqual(state.telemetry()["situationInterruptions"], 1)


if __name__ == "__main__":
    unittest.main()
