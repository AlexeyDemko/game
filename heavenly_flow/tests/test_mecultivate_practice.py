"""SB3: один исполнитель занятия и повторяемая практика с честным пределом.

H1 завёл план занятия, но исполнял из него только устойчивые фазы: выходы
по-прежнему начисляли восемь таблиц содержания и цепочка `elif`. Один и тот же
слух мог прийти из таблицы и из плана, а прозрение медитации — из ветки кода,
которой в плане не было. Отсюда и «занятия одинаковые»: прочитать, что занятие
делает, было негде, а обещанное и начисленное могли разойтись молча.

Проверяется четыре обещания SB3:

* у каждого выхода мигрированного занятия ровно один владелец начисления,
  и попытка оставить второго роняет проверку содержимого;
* повторяемая практика идёт кругами и останавливается сама на объявленном
  пределе, называя причину, а не крутится бесконечной полосой;
* круг, который ничего не дал, останавливает повтор — время не выдаётся за
  результат;
* сохранение на границе награды не платит второй раз, а разная скорость
  времени за одинаковые игровые дни даёт одинаковое состояние.
"""

from __future__ import annotations

import json
import unittest

from core.mecultivate import activities as activity_schema
from core.mecultivate import prototype_content as content
from core.mecultivate import savegame
from core.mecultivate.prototype_state import TIME_SCALES, PrototypeState
from core.mecultivate.prototype_world import DISCOVERED
from core.mecultivate.vessel_loops import preparation_limit
from tools import mecultivate_sb3_report as sb3


def clear(state: PrototypeState) -> None:
    state.dismiss_notice()
    state.set_paused(False)


def run(state: PrototypeState, days: int) -> None:
    for _ in range(days):
        if state.paused:
            clear(state)
        else:
            state.advance(1.0)


def with_vessel(seed: str, vessel_id: str) -> PrototypeState:
    """Настоящий герой с выбранным основанием: без него практике некуда класть."""
    state = PrototypeState(seed=seed, upkeep_per_day=0.0)
    if vessel_id == "dantian":
        # Пустое море Ци закрывает даньтянь целиком; для практики Ци нужен
        # герой с другим изъяном, а не отключённое правило.
        state.choose_flaw("torn_meridians")
    state.reveal_vessel(vessel_id)
    assert state.choose_vessel(vessel_id).ok
    clear(state)
    return state


def stop_notes(state: PrototypeState) -> list[str]:
    return [text for _, text in state.personal_log if "Повтор остановлен" in text]


class SingleOwnerTests(unittest.TestCase):
    """Мигрированный выход начисляется ровно один раз и ровно одним местом."""

    def test_every_declared_gain_names_its_owner(self):
        for row in activity_schema.PLANS:
            for gain in row.gains:
                with self.subTest(activity=row.definition_id, gain=gain.kind):
                    self.assertIn(gain.owner, activity_schema.OWNERS)

    def test_a_plan_owned_gain_may_not_stay_in_the_old_table(self):
        """Главная проверка сессии: второй владелец ловится до живого прогона."""
        problems = activity_schema.validate(
            content.ACTIVITIES, content.ACTIVITY_MASTERIES, content.RUMORS,
            side_tables={
                activity_schema.GAIN_INSIGHT: content.ACTIVITY_INSIGHT_REWARD,
                activity_schema.GAIN_JOURNEY: content.ACTIVITY_JOURNEY_XP_REWARD,
                activity_schema.GAIN_SUPPLIES: content.ACTIVITY_SUPPLY_REWARD,
                activity_schema.GAIN_RUMOR: content.ACTIVITY_RUMOR_GRANTS,
            },
            allowed_vessels=content.ACTIVITY_ALLOWED_VESSELS)

        self.assertEqual([], problems)

    def test_returning_a_migrated_gain_to_the_old_table_is_caught(self):
        broken = dict(content.ACTIVITY_JOURNEY_XP_REWARD)
        broken["reed_channel_marks"] = 70

        problems = activity_schema.validate(
            content.ACTIVITIES, content.ACTIVITY_MASTERIES, content.RUMORS,
            side_tables={activity_schema.GAIN_JOURNEY: broken})

        self.assertTrue(any("дважды" in row for row in problems), problems)

    def test_meditation_pays_its_declared_price_exactly_once(self):
        state = PrototypeState(seed="sb3-meditation", upkeep_per_day=0.0)
        clear(state)
        self.assertTrue(state.start_activity("qi_meditation"))

        run(state, 85)

        plan = activity_schema.plan("qi_meditation")
        self.assertTrue(state.flaw_understood)
        self.assertEqual(1, state.build.insight)
        self.assertEqual(1, state.meditation_attempts)
        self.assertEqual(100 - activity_schema.cost_amount(
            "qi_meditation", activity_schema.COST_BODY), state.body)
        self.assertEqual(plan.definition_id, "qi_meditation")

    def test_a_talk_hears_at_its_phase_and_verifies_at_the_end(self):
        """Раньше это были две таблицы; теперь — фаза и открытие одного плана."""
        state = PrototypeState(seed="mecultivate-static-lowland", upkeep_per_day=0.0)
        clear(state)
        self.assertTrue(state.start_activity("ask_city_reed"))

        run(state, 2)
        self.assertIn("rumor_rivergate_city", state.known_rumors)
        self.assertNotIn("rumor_rivergate_city", state.knowledge.verified_rumors)

        run(state, 2)
        self.assertIn("rumor_rivergate_city", state.knowledge.verified_rumors)
        self.assertEqual(20.0, state.activity_mastery_xp["riverwork"])

    def test_an_interrupted_talk_keeps_the_heard_rumour_unverified(self):
        state = PrototypeState(seed="mecultivate-static-lowland", upkeep_per_day=0.0)
        clear(state)
        state.start_activity("ask_city_reed")
        run(state, 2)

        state.stop_activity()

        self.assertIn("ask_city_reed.direction", state.activity_effects)
        self.assertIn("rumor_rivergate_city", state.known_rumors)
        self.assertNotIn("rumor_rivergate_city", state.knowledge.verified_rumors)


class RepeatTests(unittest.TestCase):
    """Повтор кончается на объявленном пределе и говорит, почему."""

    def test_one_finished_circle_does_not_open_a_modal_or_pause_the_repeat(self):
        state = with_vessel("sb3-continuous", "bones")
        definition = next(row for row in content.ACTIVITIES
                          if row.definition_id == "stone_carry")
        self.assertTrue(state.start_activity(definition.definition_id))

        state.advance(state.activity_days(definition))

        self.assertFalse(state.paused)
        self.assertIsNone(state.notice)
        self.assertIsNotNone(state.activity)
        self.assertEqual(1, state.activity["cycle"])

    def test_carrying_stones_fills_the_body_to_the_stage_limit_and_stops(self):
        state = with_vessel("sb3-carry", "bones")
        self.assertTrue(state.start_activity("stone_carry"))

        run(state, 200)

        limit = preparation_limit("bones", state.breakthrough.stage_index)
        self.assertEqual(limit, state.build.loop.stored)
        self.assertIsNone(state.activity)
        self.assertIn(activity_schema.STOP_NOTES[activity_schema.STOP_LIMIT],
                      stop_notes(state))

    def test_each_circle_costs_the_body_it_declared(self):
        state = with_vessel("sb3-price", "bones")
        state.start_activity("stone_carry")

        run(state, 40)

        cycles = int(state.build.loop.stored // content.STONE_CARRY_TEMPERING)
        self.assertGreaterEqual(cycles, 3)
        self.assertEqual(100 - cycles * content.STONE_CARRY_BODY_COST, state.body)

    def test_the_repeat_stops_before_the_body_runs_out(self):
        state = with_vessel("sb3-floor", "bones")
        state.body = 30
        state.start_activity("stone_carry")

        run(state, 60)

        self.assertIsNone(state.activity)
        self.assertGreater(state.body, 0)
        self.assertIn(activity_schema.STOP_NOTES[activity_schema.STOP_BODY],
                      stop_notes(state))

    def test_a_circle_without_a_gain_ends_the_repeat(self):
        """Вне места силы дыхание не даёт ничего — и повтор это признаёт."""
        state = with_vessel("sb3-empty", "dantian")
        self.assertFalse(state.at_power_site())
        self.assertTrue(state.start_activity("still_breath"))

        run(state, 40)

        self.assertIsNone(state.activity)
        self.assertEqual(0.0, state.build.loop.stored)
        self.assertIn(activity_schema.STOP_NOTES[activity_schema.STOP_NO_PROGRESS],
                      stop_notes(state))

    def test_breathing_at_a_power_site_fills_the_dantian_and_stops(self):
        state = with_vessel("sb3-spring", "dantian")
        site = next(row for row in state.map_opportunities
                    if row.definition_id == "spirit_spring")
        state.opportunity_state[site.definition_id] = DISCOVERED
        state.x, state.y = site.x, site.y
        self.assertTrue(state.at_power_site())
        state.start_activity("still_breath")

        run(state, 90)

        limit = preparation_limit("dantian", state.breakthrough.stage_index)
        self.assertEqual(limit, state.build.loop.stored)
        self.assertIn(activity_schema.STOP_NOTES[activity_schema.STOP_LIMIT],
                      stop_notes(state))

    def test_repeating_without_a_break_tears_the_torn_meridians(self):
        """Цена повтора берётся существующим правилом изъяна, а не новым числом."""
        state = PrototypeState(seed="sb3-tear", upkeep_per_day=0.0)
        self.assertTrue(state.choose_flaw("torn_meridians").ok)
        state.reveal_vessel("bones")
        self.assertTrue(state.choose_vessel("bones").ok)
        clear(state)
        state.start_activity("stone_carry")

        run(state, 130)

        self.assertGreaterEqual(state.build.rule.tears, 1)

    def test_road_training_stops_at_the_declared_level_of_the_path(self):
        state = PrototypeState(seed="sb3-road", upkeep_per_day=0.0)
        clear(state)
        state.start_activity("road_training")

        run(state, 400)

        self.assertIsNone(state.activity)
        self.assertGreaterEqual(state.journey_level(),
                                content.ROAD_TRAINING_TARGET_LEVEL)
        self.assertIn(activity_schema.STOP_NOTES[activity_schema.STOP_MASTERY],
                      stop_notes(state))

    def test_stopping_by_hand_ends_the_repeat_and_keeps_the_days(self):
        state = with_vessel("sb3-hand", "bones")
        state.start_activity("stone_carry")
        run(state, 20)

        state.stop_activity()
        run(state, 30)

        # Один круг оплачен, второй прерван: прожитые дни остались в прогрессе,
        # но незаконченный круг не платит.
        self.assertIsNone(state.activity)
        self.assertEqual(content.STONE_CARRY_TEMPERING, state.build.loop.stored)
        self.assertGreater(state.activity_progress["stone_carry"], 0.0)

    def test_an_unrepeatable_activity_still_runs_once(self):
        state = PrototypeState(seed="mecultivate-static-lowland", upkeep_per_day=0.0)
        clear(state)
        state.start_activity("ask_city_reed")

        run(state, 12)

        self.assertIsNone(state.activity)
        self.assertIn("ask_city_reed", state.completed_activities)
        self.assertEqual([], stop_notes(state))


class ReceiptTests(unittest.TestCase):
    """Загрузка на границе награды не выплачивает круг во второй раз."""

    @staticmethod
    def at_the_boundary(seed: str) -> PrototypeState:
        state = with_vessel(seed, "bones")
        state.start_activity("stone_carry")
        run(state, 11)
        for _ in range(3):
            if state.paused:
                clear(state)
            else:
                state.advance(0.25)
        return state

    def test_a_load_at_the_reward_boundary_pays_once(self):
        live = self.at_the_boundary("sb3-receipt")
        payload = json.loads(json.dumps(savegame.encode_state(live),
                                        ensure_ascii=False))
        loaded = savegame.decode_state(payload)
        clear(loaded)
        clear(live)

        live.advance(0.25)
        loaded.advance(0.25)

        self.assertEqual(live.build.loop.stored, loaded.build.loop.stored)
        self.assertEqual(live.body, loaded.body)
        self.assertEqual(live.activity_receipts, loaded.activity_receipts)
        self.assertEqual(1, len(loaded.activity_receipts))

    def test_loading_the_same_save_twice_does_not_double_the_reward(self):
        live = self.at_the_boundary("sb3-receipt-twice")
        payload = json.loads(json.dumps(savegame.encode_state(live),
                                        ensure_ascii=False))

        first = savegame.decode_state(payload)
        clear(first)
        first.advance(0.25)
        second = savegame.decode_state(payload)
        clear(second)
        second.advance(0.25)

        self.assertEqual(first.build.loop.stored, second.build.loop.stored)
        self.assertEqual(content.STONE_CARRY_TEMPERING, second.build.loop.stored)

    def test_a_receipt_belongs_to_one_run_and_one_circle(self):
        state = with_vessel("sb3-receipt-keys", "bones")
        state.start_activity("stone_carry")
        run(state, 40)

        self.assertEqual(len(state.activity_receipts),
                         len({row for row in state.activity_receipts}))
        for row in state.activity_receipts:
            self.assertIn("stone_carry", row)
            self.assertIn("#", row)

    def test_the_narrow_snapshot_carries_the_run(self):
        state = with_vessel("sb3-snapshot", "bones")
        state.start_activity("stone_carry")
        run(state, 20)

        payload = json.loads(json.dumps(state.activity_state_snapshot(),
                                        ensure_ascii=False))
        restored = PrototypeState(seed="sb3-snapshot", upkeep_per_day=0.0)
        self.assertTrue(restored.restore_activity_state(payload))

        self.assertEqual(state.activity["run_id"], restored.activity["run_id"])
        self.assertEqual(state.activity["cycle"], restored.activity["cycle"])


class TimeScaleTests(unittest.TestCase):
    def test_the_same_game_days_give_the_same_state_at_any_speed(self):
        def practised(scale: float) -> PrototypeState:
            state = with_vessel("sb3-scale", "bones")
            state.set_time_scale(scale)
            state.start_activity("stone_carry")
            left = 60.0 / (content.ACTIVITY_DAYS_PER_REAL_SECOND * scale)
            while left > 1e-9:
                if state.paused:
                    clear(state)
                step = min(0.5, left)
                state.advance(step)
                left -= step
            return state

        plain = practised(1.0)
        for scale in TIME_SCALES[1:]:
            with self.subTest(scale=scale):
                fast = practised(scale)
                self.assertAlmostEqual(plain.day, fast.day, places=6)
                self.assertEqual(plain.build.loop.stored, fast.build.loop.stored)
                self.assertEqual(plain.body, fast.body)
                self.assertEqual(plain.activity_receipts, fast.activity_receipts)


class PreparationSurfaceTests(unittest.TestCase):
    """Тело, выучка и оперативный запас — три разные вещи, а не один столбец."""

    def test_the_three_are_named_separately(self):
        state = with_vessel("sb3-surface", "bones")
        state.start_activity("stone_carry")
        run(state, 40)

        view = state.presentation()["preparation"]

        self.assertEqual(int(state.body), view["body"]["value"])
        self.assertEqual(int(state.build.loop.stored), view["reserve"]["value"])
        self.assertEqual(int(preparation_limit("bones", 0)), view["reserve"]["max"])
        self.assertEqual(state.journey_level(), view["training"]["journeyLevel"])

    def test_without_a_vessel_the_reserve_says_so(self):
        state = PrototypeState(seed="sb3-surface-empty", upkeep_per_day=0.0)

        view = state.preparation_view()

        self.assertEqual("", view["reserve"]["vesselId"])
        self.assertEqual(0, view["reserve"]["max"])
        self.assertIn("не выбрано", view["reserve"]["line"])

    def test_a_running_repeat_is_visible_to_the_player(self):
        state = with_vessel("sb3-surface-repeat", "bones")
        state.start_activity("stone_carry")
        run(state, 20)

        activity = state.presentation()["activity"]

        self.assertTrue(activity["repeats"])
        self.assertGreaterEqual(activity["cycle"], 2)
        self.assertTrue(activity["repeatNote"])


class AcceptanceTraceTests(unittest.TestCase):
    """Приёмочная трасса SB3 идёт от обычного старта, а не от fixture."""

    @classmethod
    def setUpClass(cls):
        cls.state, cls.row = sb3.run()

    def test_the_phase_lets_the_player_stop_at_half_the_price(self):
        diagnosis = self.row["diagnosis"]

        self.assertTrue(self.state.flaw_understood)
        self.assertLess(diagnosis["days"], diagnosis["fullDays"])
        self.assertGreater(diagnosis["saved"], 0)

    def test_the_vessel_is_found_in_the_world(self):
        self.assertIn("bones", self.state.build.found_vessels)
        self.assertEqual("bones", self.state.build.vessel_id)
        self.assertEqual(sb3.BONES_SOURCE, self.row["bones"]["source"])

    def test_the_repeat_reaches_the_declared_limit_and_says_why(self):
        carry = self.row["carry"]

        self.assertEqual(carry["limit"], carry["stored"])
        self.assertGreaterEqual(carry["cycles"], 2)
        self.assertGreater(carry["bodyPaid"], 0)
        self.assertIn("Повтор остановлен", carry["stop"])

    def test_the_trace_costs_a_small_part_of_the_life(self):
        self.assertLess(self.state.day, 1500)
        self.assertFalse(self.state.expired)
        self.assertGreater(self.state.supplies, 0)
        self.assertEqual(0.0, self.state.hungry_days_total)

    def test_a_save_in_the_middle_of_the_practice_pays_once(self):
        """Трасса сама роняет себя, если копия из файла разошлась с миром.

        Здесь остаётся проверить учёт: каждый оплаченный круг оставил ровно
        одну квитанцию, и кругов практики среди них не меньше, чем прошло.
        """
        carry = self.row["carry"]

        self.assertGreaterEqual(carry["receipts"], carry["cycles"])
        self.assertEqual(len(self.state.activity_receipts), carry["receipts"])
        self.assertEqual(carry["stored"], carry["limit"])

    def test_the_trace_never_disabled_upkeep(self):
        """Трасса обязана кормить героя, а не выключать содержание."""
        self.assertGreater(self.state.base_upkeep_per_day, 0.0)


if __name__ == "__main__":
    unittest.main()
