"""IR4: жизнь во время занятий, а не только дорожные остановки.

Пакет IR4 — двенадцать штучных событий: шесть коротких записей, четыре
открытых возможности и два настоящих выбора. Здесь проверяется не текст, а то,
чем формы отличаются друг от друга:

* запись ничего не спрашивает, ничего не останавливает и ничего не обещает
  сверх того, что начислила;
* возможность не отменяет начатого, ждёт объявленное число дней и берёт цену
  в день согласия, а не в день появления;
* настоящий выбор останавливает мир — и только он.

Подача в интерфейсе (спокойное поле последних записей на странице занятия,
одно короткое уведомление на карте) остаётся за IR2/IR4 UI и здесь не
проверяется: этот файл отвечает за содержание и за директора.
"""

from __future__ import annotations

import json
import unittest

from pathlib import Path

from core.mecultivate import prototype_content as content
from core.mecultivate import savegame, situations, technique_progress
from core.mecultivate.prototype_state import PrototypeState

# Пакет перечислен поимённо: бюджет, о котором договаривались, должен ломаться
# заметно, а не растворяться в каталоге.
RECORDS = (
    "record_stance_held", "record_wedge_rhythm", "record_breath_count",
    "record_technique_grip", "record_road_wind", "record_kiln_soot",
)
OPPORTUNITIES = (
    "offer_old_cutter", "offer_river_word_spring", "offer_physician_teaching",
    "offer_yard_sparring",
)
CHOICES = ("choice_teacher_regime", "choice_kiln_guide")
PACKAGE = RECORDS + OPPORTUNITIES + CHOICES


def definitions():
    return [situations.situation(row) for row in PACKAGE]


def clear(state: PrototypeState) -> None:
    """Закрыть карточку находки и снять паузу: мир в этих проверках не спрашивают."""
    state.dismiss_notice()
    state.set_paused(False)


def working(seed: str, activity_id: str = "quarry_shift",
            place_id: str = "grey_quarry") -> PrototypeState:
    """Герой за настоящим занятием в настоящем месте, без подделки условий."""
    state = PrototypeState(seed=seed)
    clear(state)
    place = next(row for row in content.PLACES if row.definition_id == place_id)
    state.x, state.y = place.x, place.y
    state.known_places.add(place_id)
    state.select_place(place_id)
    assert state.start_activity(activity_id), (
        activity_id, state.start_refusal if hasattr(state, "start_refusal") else "")
    return state


def at_city(seed: str) -> PrototypeState:
    """Герой за городской работой: только там есть наставник лекарей."""
    return working(seed, "city_courier_rounds", "rivergate_city")


class BudgetTests(unittest.TestCase):
    def test_the_package_is_six_records_four_offers_and_two_choices(self):
        forms = [row.form for row in definitions()]
        self.assertEqual(6, forms.count(situations.FORM_RECORD))
        self.assertEqual(4, forms.count(situations.FORM_OPPORTUNITY))
        self.assertEqual(2, forms.count(situations.FORM_CHOICE))
        self.assertEqual(12, len(PACKAGE))
        self.assertEqual(len(PACKAGE), len(set(PACKAGE)))

    def test_the_road_holds_no_more_than_a_quarter_of_the_catalogue(self):
        road = [row for row in situations.SITUATIONS
                if row.context == situations.CONTEXT_ROAD]
        self.assertLessEqual(len(road) * 4, len(situations.SITUATIONS))

    def test_the_package_covers_the_contexts_it_was_written_for(self):
        contexts = {row.context for row in definitions()}
        for required in (situations.CONTEXT_BODY, situations.CONTEXT_TECHNIQUE,
                         situations.CONTEXT_CULTIVATION, situations.CONTEXT_LOCAL,
                         situations.CONTEXT_PEOPLE, situations.CONTEXT_EXPLORE):
            self.assertIn(required, contexts)

    def test_every_text_stays_inside_the_authored_budget(self):
        for definition in definitions():
            with self.subTest(situation=definition.definition_id):
                words = len(definition.text.split())
                self.assertGreaterEqual(words, 20)
                self.assertLessEqual(words, 50)

    def test_at_least_two_offers_open_access_outside_the_tutorial_chain(self):
        """Обучающая цепочка ведёт к первому бою. Не всё должно вести туда же."""
        chain = {row[1] for row in PrototypeState.FIRST_FIGHT_ROUTE}
        outside = []
        for definition in definitions():
            if definition.form != situations.FORM_OPPORTUNITY:
                continue
            for choice in definition.choices:
                if choice.reveals_source and choice.reveals_source not in chain:
                    outside.append(definition.definition_id)
                elif choice.grants_rumor:
                    outside.append(definition.definition_id)
        self.assertGreaterEqual(len(set(outside)), 2)

    def test_every_named_id_exists_in_the_world(self):
        activity_ids = {row.definition_id for row in content.ACTIVITIES}
        rumor_ids = {row.definition_id for row in content.RUMORS}
        self.assertLessEqual(situations.BODY_TRAINING_ACTIVITIES, activity_ids)
        self.assertLessEqual(situations.SEARCH_ACTIVITIES, activity_ids)
        for definition in definitions():
            for choice in definition.choices:
                with self.subTest(choice=choice.choice_id):
                    if choice.reveals_source:
                        self.assertIsNotNone(
                            technique_progress.source(choice.reveals_source))
                    if choice.grants_rumor:
                        self.assertIn(choice.grants_rumor, rumor_ids)

    def test_a_record_never_costs_days_and_never_ends_the_occupation(self):
        for definition in definitions():
            if definition.form != situations.FORM_RECORD:
                continue
            with self.subTest(situation=definition.definition_id):
                choice = definition.choices[0]
                self.assertEqual(0, choice.days)
                self.assertFalse(choice.ends_activity)

    def test_a_real_choice_is_a_choice_by_price_not_by_tone(self):
        for definition in definitions():
            if definition.form != situations.FORM_CHOICE:
                continue
            with self.subTest(situation=definition.definition_id):
                prices = {(row.days, row.supplies, row.body, row.journey_xp)
                          for row in definition.choices}
                self.assertEqual(len(definition.choices), len(prices))


class RecordTests(unittest.TestCase):
    def test_a_record_leaves_a_line_and_lets_the_occupation_run(self):
        state = working("ir4-record")
        state.advance(3.0)
        clear(state)
        definition = situations.situation("record_wedge_rhythm")
        before = float(state.activity_mastery_xp.get("stonework", 0.0))
        lines = len(state.personal_log)
        day = state.day

        situations.raise_situation(state, definition)

        self.assertIsNone(state.notice)
        self.assertFalse(state.paused)
        self.assertIsNotNone(state.activity)
        self.assertEqual(day, state.day)
        self.assertGreater(len(state.personal_log), lines)
        self.assertEqual(before + 10, state.activity_mastery_xp["stonework"])

    def test_a_record_without_a_gain_promises_nothing(self):
        state = working("ir4-quiet", "body_conditioning", "grey_quarry")
        definition = situations.situation("record_stance_held")
        supplies, body = state.supplies, state.body

        situations.raise_situation(state, definition)

        self.assertEqual(supplies, state.supplies)
        self.assertEqual(body, state.body)
        note = state.personal_log[-1][1]
        self.assertIn("Начислений нет", note)

    def test_a_record_spends_its_repeat_and_then_stays_silent(self):
        state = working("ir4-repeat")
        definition = situations.situation("record_stance_held")
        for _ in range(definition.max_occurrences):
            situations.raise_situation(state, definition)
            state.situations.cooldowns[definition.definition_id] = -1.0
        self.assertFalse(situations.eligible(state, definition))

    def test_a_record_may_happen_during_cultivation_because_it_interrupts_nothing(self):
        """Модальная карточка в практику не лезет. Наблюдение — не карточка."""
        state = PrototypeState(seed="ir4-cultivation")
        state.dismiss_notice()
        state.set_paused(False)
        self.assertTrue(state.start_activity("qi_meditation"))
        state.day = float(situations.LIGHT_QUIET_START_DAYS + 5)
        record = situations.situation("record_breath_count")
        modal = situations.situation("local_short_pay")
        self.assertTrue(situations.matches_trigger(state, record))
        self.assertFalse(situations.matches_trigger(state, modal))


class OfferTests(unittest.TestCase):
    def _offered(self, seed: str = "ir4-offer") -> PrototypeState:
        state = working(seed)
        state.activity_mastery_xp["stonework"] = 400.0
        state.day = float(situations.LIGHT_QUIET_START_DAYS + 5)
        definition = situations.situation("offer_old_cutter")
        situations.raise_situation(state, definition)
        return state

    def test_an_offer_stops_nothing_and_charges_nothing_when_it_appears(self):
        state = self._offered()
        self.assertIsNone(state.notice)
        self.assertFalse(state.paused)
        self.assertIsNotNone(state.activity)
        self.assertEqual(1, len(situations.open_offers(state)))
        self.assertNotIn("source_bone_lock",
                         state.build.technique_progress.observed_sources)

    def test_taking_an_offer_charges_it_once_and_opens_the_access(self):
        state = self._offered()
        day = state.day

        self.assertTrue(situations.take_offer(state, "offer_old_cutter"))

        self.assertEqual(3, int(state.day - day))
        self.assertIn("source_bone_lock",
                      state.build.technique_progress.observed_sources)
        self.assertEqual([], situations.open_offers(state))
        # Второй раз та же возможность не платит: она уже не открыта.
        self.assertFalse(situations.take_offer(state, "offer_old_cutter"))

    def test_an_offer_that_was_never_taken_simply_expires(self):
        state = self._offered("ir4-expire")
        definition = situations.situation("offer_old_cutter")
        state.day += definition.offer_days + 1
        self.assertEqual([], situations.open_offers(state))
        self.assertIn("offer_old_cutter", situations.missed_offers(state))
        self.assertFalse(situations.take_offer(state, "offer_old_cutter"))
        self.assertNotIn("source_bone_lock",
                         state.build.technique_progress.observed_sources)

    def test_an_open_offer_survives_a_save_and_is_still_payable(self):
        state = self._offered("ir4-save")
        twin = savegame.decode_state(json.loads(json.dumps(
            savegame.encode_state(state), ensure_ascii=False)))

        self.assertEqual([row["id"] for row in situations.open_offers(state)],
                         [row["id"] for row in situations.open_offers(twin)])
        self.assertTrue(situations.take_offer(twin, "offer_old_cutter"))
        self.assertIn("source_bone_lock",
                      twin.build.technique_progress.observed_sources)

    def test_a_poor_hero_sees_the_reason_instead_of_the_price(self):
        state = at_city("ir4-poor")
        state.body = 40
        state.supplies = 2
        state.day = float(situations.LIGHT_QUIET_START_DAYS + 5)
        situations.raise_situation(
            state, situations.situation("offer_physician_teaching"))
        row = situations.open_offers(state)[0]
        self.assertFalse(row["available"])
        self.assertIn("припас", row["hint"])
        self.assertFalse(situations.take_offer(state, "offer_physician_teaching"))

    def test_treatment_shortens_an_injury_without_inventing_health(self):
        state = at_city("ir4-heal")
        state.supplies = 60
        state.body = 50
        state.injury_days = 8.0
        state.day = float(situations.LIGHT_QUIET_START_DAYS + 5)
        situations.raise_situation(
            state, situations.situation("offer_physician_teaching"))
        self.assertTrue(situations.take_offer(state, "offer_physician_teaching"))
        self.assertEqual(0.0, state.injury_days)
        self.assertEqual(60, state.body)


class AccessTests(unittest.TestCase):
    """Возможность обязана запускать доступное действие, а не только запись."""

    def test_the_cutter_show_puts_a_real_study_command_within_reach(self):
        state = working("ir4-access-source")
        state.activity_mastery_xp["stonework"] = 400.0
        state.day = float(situations.LIGHT_QUIET_START_DAYS + 5)
        state.build.vessel_id = "bones"
        state.build.insight = 4
        situations.raise_situation(state, situations.situation("offer_old_cutter"))
        self.assertTrue(situations.take_offer(state, "offer_old_cutter"))
        state.stop_activity()

        row = next(item for item in state.technique_source_views()
                   if item["id"] == "source_bone_lock")
        self.assertTrue(row["available"], row["reason"])
        self.assertTrue(state.study_technique_source("source_bone_lock").ok)

    def test_the_boatman_word_puts_a_real_place_on_the_map(self):
        state = working("ir4-access-rumor", "mend_reed_nets", "reed_bay")
        state.day = float(situations.LIGHT_QUIET_START_DAYS + 5)
        situations.raise_situation(
            state, situations.situation("offer_river_word_spring"))
        self.assertTrue(situations.take_offer(state, "offer_river_word_spring"))

        self.assertIn("rumor_spring", state.known_rumors)
        self.assertIn("rumor_spring", [row["id"] for row in state.rumor_views()])
        self.assertTrue(state.inspect_rumor("rumor_spring"))


class SchedulingTests(unittest.TestCase):
    def test_the_quiet_track_keeps_its_own_silence(self):
        state = working("ir4-schedule")
        state.day = float(situations.LIGHT_QUIET_START_DAYS - 1)
        self.assertFalse(situations.due(state))
        state.day = float(situations.LIGHT_QUIET_START_DAYS + 1)
        self.assertTrue(situations.due(state))

    def test_an_open_quiet_track_with_nothing_to_say_does_not_wake_the_director(self):
        """Пустой подъём отодвигал бы редкое расписание и глушил карточки."""
        state = PrototypeState(seed="ir4-idle")
        state.dismiss_notice()
        state.day = 200.0
        state.situations.next_day = 10_000.0
        before = dict(state.situations.cooldowns)
        self.assertFalse(situations.due(state))
        self.assertEqual(before, state.situations.cooldowns)

    def test_a_modal_card_goes_first_when_both_tracks_are_open(self):
        state = working("ir4-priority")
        state.day = 300.0
        state.situations.next_day = state.day
        state.situations.last_day = -999.0
        state.situations.cooldowns[situations.LIGHT_KEY] = -1.0
        picked = situations.pick(state)
        if picked is not None and any(
                row.form == situations.FORM_CHOICE
                for row in situations.eligible_situations(state)):
            self.assertEqual(situations.FORM_CHOICE, picked.form)

    def test_the_same_seed_gives_the_same_events(self):
        def run(seed: str) -> list:
            state = working(seed)
            for _ in range(120):
                if state.blocked_by_event():
                    definition = situations.situation(
                        (state.notice or {}).get("situationId", ""))
                    if definition is None:
                        break
                    situations.resolve(
                        state, situations.fallback_choice(definition, state).choice_id)
                clear(state)
                state.advance(1.0)
            return [(row["situation"], row["day"], row["result"])
                    for row in state.situations.history]

        self.assertEqual(run("ir4-determinism"), run("ir4-determinism"))


QML = Path(__file__).resolve().parents[1] / "ui" / "qml" / "mecultivate"
BRIDGE = Path(__file__).resolve().parents[1] / "ui" / "mecultivate_prototype_bridge.py"


class CommandTests(unittest.TestCase):
    """Публичная команда «взять возможность»: отказ называет причину."""

    def _offered(self, seed: str) -> PrototypeState:
        state = working(seed)
        state.activity_mastery_xp["stonework"] = 400.0
        state.day = float(situations.LIGHT_QUIET_START_DAYS + 5)
        situations.raise_situation(state, situations.situation("offer_old_cutter"))
        return state

    def test_taking_an_offer_keeps_the_occupation_running(self):
        state = self._offered("ir4-cmd")
        running = state.activity["id"]
        result = state.take_situation_offer("offer_old_cutter")

        self.assertTrue(result.ok, result.text)
        self.assertIsNotNone(state.activity)
        self.assertEqual(running, state.activity["id"])
        self.assertIsNone(state.notice)
        self.assertFalse(state.paused)

    def test_an_unknown_or_closed_offer_is_refused_by_name(self):
        state = self._offered("ir4-cmd-closed")
        self.assertTrue(state.take_situation_offer("offer_old_cutter").ok)

        again = state.take_situation_offer("offer_old_cutter")
        self.assertFalse(again.ok)
        self.assertEqual("offer_closed", again.reason_code)
        self.assertTrue(again.text)
        self.assertFalse(state.take_situation_offer("нет такого").ok)

    def test_a_price_the_hero_cannot_pay_is_refused_with_its_reason(self):
        state = at_city("ir4-cmd-poor")
        state.supplies = 1
        state.day = float(situations.LIGHT_QUIET_START_DAYS + 5)
        state.body = 40
        situations.raise_situation(
            state, situations.situation("offer_physician_teaching"))

        result = state.take_situation_offer("offer_physician_teaching")
        self.assertFalse(result.ok)
        self.assertEqual("offer_unaffordable", result.reason_code)
        self.assertIn("припас", result.text)


class PresentationTests(unittest.TestCase):
    """Подача немодальная. Qt здесь не запускается — проверяется текст QML."""

    def board(self) -> str:
        return (QML / "QuietEventsBoard.qml").read_text(encoding="utf-8")

    def test_the_board_reads_the_projection_and_never_opens_a_window(self):
        text = self.board()
        self.assertIn("situations.offers", text)
        self.assertIn("situations.records", text)
        for forbidden in ("Dialog", "Popup", "togglePaused", "setPaused"):
            self.assertNotIn(forbidden, text)

    def test_the_offer_card_shows_its_price_and_its_deadline(self):
        text = self.board()
        self.assertIn("modelData.hint", text)
        self.assertIn("Открыто до", text)
        self.assertIn("Занятие не прервётся", text)
        self.assertIn("mecultivateBridge.takeOffer(modelData.id)", text)
        self.assertIn("enabled: modelData.available === true", text)

    def test_a_record_carries_no_button_because_there_is_nothing_to_answer(self):
        text = self.board()
        records = text[text.index("ПОСЛЕДНЕЕ"):]
        self.assertNotIn("NavButton", records)
        self.assertNotIn("Button", records)

    def test_the_place_page_mounts_the_board(self):
        panel = (QML / "ActivitiesPanel.qml").read_text(encoding="utf-8")
        self.assertIn("QuietEventsBoard", panel)
        self.assertIn('objectName: "quietEvents"', panel)

    def test_the_map_shows_one_short_notice_and_only_the_newest(self):
        map_text = (QML / "PrototypeMap.qml").read_text(encoding="utf-8")
        self.assertEqual(1, map_text.count("QuietEventToast {"))
        toast = (QML / "QuietEventToast.qml").read_text(encoding="utf-8")
        self.assertIn("records[0]", toast)
        self.assertIn("Timer", toast)
        for forbidden in ("Dialog", "Popup", "togglePaused"):
            self.assertNotIn(forbidden, toast)

    def test_the_bridge_exposes_taking_an_offer_and_nothing_else_new(self):
        bridge = BRIDGE.read_text(encoding="utf-8")
        self.assertIn("def takeOffer(self, offer_id: str) -> bool:", bridge)
        self.assertIn("self.model.take_situation_offer(offer_id)", bridge)
        self.assertIn("self._checkpoint()", bridge)


class LiveTests(unittest.TestCase):
    def test_ordinary_work_meets_the_package_without_being_pushed(self):
        """Событие должно случаться само, из обычной игры, а не из fixture."""
        state = working("ir4-live")
        seen = []
        for _ in range(400):
            if state.blocked_by_event():
                definition = situations.situation(
                    (state.notice or {}).get("situationId", ""))
                if definition is None:
                    break
                situations.resolve(
                    state, situations.fallback_choice(definition, state).choice_id)
            clear(state)
            if state.activity is None:
                state.start_activity("quarry_shift")
            state.advance(1.0)
            if state.expired:
                break
        seen = set(state.situations.occurrences)
        self.assertTrue(seen & set(PACKAGE),
                        "за 400 дней обычной работы не случилось ни одного события IR4")

    def test_the_projection_shows_the_last_records_and_the_open_offers(self):
        state = working("ir4-view")
        state.day = float(situations.LIGHT_QUIET_START_DAYS + 5)
        situations.raise_situation(state, situations.situation("record_wedge_rhythm"))
        state.activity_mastery_xp["stonework"] = 400.0
        situations.raise_situation(state, situations.situation("offer_old_cutter"))

        view = state.situation_view()
        self.assertEqual(["record_wedge_rhythm"], [row["id"] for row in view["records"]])
        self.assertEqual(["offer_old_cutter"], [row["id"] for row in view["offers"]])
        self.assertEqual("", view["pending"])
        json.dumps(state.presentation(), ensure_ascii=False)


if __name__ == "__main__":
    unittest.main()
