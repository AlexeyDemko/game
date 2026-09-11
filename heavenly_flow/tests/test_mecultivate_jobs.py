"""JOBS-1: работа места как непрерывное занятие с уровнями.

Прежняя модель Заводи была не инкременталкой, а списком поручений: выбрал дело
на двадцать четыре дня, досмотрел полосу, получил строчку текста и начал заново
с меньшей платой. Здесь проверяется не наличие доски, а то, ради чего её
поставили:

* работа **не кончается** и не выбрасывает игрока обратно в меню;
* уровень **открывает следующую работу**, а не прибавляет проценты;
* плата **капает по дороге** и берётся из настоящего запаса ECON-1;
* уход с места — **пауза**, а не потеря набранного;
* доска **заменила** старые подряды, а не встала рядом с ними.
"""

from __future__ import annotations

import unittest

from core.mecultivate import economy, jobs
from core.mecultivate import prototype_content as content
from core.mecultivate.province import CURATED_SEEDS
from core.mecultivate.prototype_state import (EMPTY_STORE_PAY, SUPPLY_CAP,
                                              PrototypeState)

REED = "reed_bay"
NETS = "reed_job_nets"
NIGHT = "reed_job_night"
WHARF = "reed_job_wharf"
SALTING = "reed_job_salting"


def clear(state: PrototypeState) -> None:
    state.dismiss_notice()
    state.set_paused(False)


def at_reed() -> PrototypeState:
    state = PrototypeState(CURATED_SEEDS[0], province_mode=True)
    clear(state)
    return state


def here(state: PrototypeState, place_id: str) -> tuple[float, float]:
    """Где место лежит в этом мире. В провинции карта своя у каждого семени."""
    row = next(view for view in state.known_place_views()
               if view["id"] == place_id)
    return row["x"], row["y"]


def run(state: PrototypeState, seconds: float) -> None:
    """Прожить столько реального времени, сколько сказано."""
    spent = 0.0
    guard = 0
    while spent < seconds and guard < 20000:
        if state.paused:
            clear(state)
        else:
            state.advance(1.0)
            spent += 1.0
        guard += 1
    assert guard < 20000


def to_level(state: PrototypeState, job_id: str, level: int) -> float:
    """Отработать до уровня. Возвращает потраченные реальные секунды."""
    spent = 0.0
    guard = 0
    while state.jobs.level(job_id) < level and guard < 20000:
        if state.paused:
            clear(state)
        else:
            state.advance(1.0)
            spent += 1.0
        guard += 1
    assert guard < 20000, (job_id, state.jobs.level(job_id))
    return spent


def rows(state: PrototypeState) -> dict:
    return {row["id"]: row for row in state.jobs_view()["rows"]}


class CurveTests(unittest.TestCase):
    """Числа кривой, без мира: они должны быть проверяемы отдельно."""

    def test_a_level_raises_both_pay_and_learning(self):
        nets = jobs.job(NETS)
        self.assertGreater(jobs.income_of(nets, 5), jobs.income_of(nets, 0))
        self.assertGreater(jobs.speed_of(nets, 5), jobs.speed_of(nets, 0))
        # Плата растёт быстрее скорости: иначе высокий уровень разгоняет сам
        # себя и переходить на следующую работу становится незачем.
        self.assertGreater(jobs.INCOME_PER_LEVEL, jobs.SPEED_PER_LEVEL)

    def test_each_level_costs_more_than_the_one_before(self):
        costs = [jobs.xp_for_level(level) for level in range(10)]
        self.assertEqual(costs, sorted(costs))
        self.assertGreater(costs[9], costs[0] * 4)

    def test_the_chain_of_a_place_is_a_chain_and_not_a_heap(self):
        chain = jobs.jobs_at(REED)
        self.assertEqual(4, len(chain))
        self.assertEqual("", chain[0].requires_job)
        for previous, row in zip(chain, chain[1:]):
            self.assertEqual(previous.definition_id, row.requires_job)
            self.assertGreater(row.requires_level, 0)
            # Каждая следующая работа платит и учит больше предыдущей.
            self.assertGreater(row.supplies_per_day, previous.supplies_per_day)
            self.assertGreater(row.xp_per_day, previous.xp_per_day)
            self.assertTrue(row.perk)

    def test_the_ladder_pays_to_climb_it(self):
        """Балансный гейт: переход выгоден в тот день, когда он открылся.

        Без этого правила лестница ломается на третьей ступени. Уровень
        разгоняет старую работу быстрее, чем новая начинает платить, «Верхняя
        пристань» на восьмом уровне даёт больше «Засолочных сараев» — и
        единственное решение, ради которого доска существует, отвечается
        «оставайся где стоишь».
        """
        for place_id in {row.place_id for row in jobs.JOBS}:
            chain = jobs.jobs_at(place_id)
            for previous, row in zip(chain, chain[1:]):
                at_unlock = jobs.income_of(previous, row.requires_level)
                self.assertGreater(
                    row.supplies_per_day, at_unlock * (1.0 + jobs.STEP_UP),
                    f"{row.definition_id}: {row.supplies_per_day} против "
                    f"{at_unlock:.2f} у {previous.definition_id}")

    def test_work_is_told_apart_by_what_it_gives_not_by_how_much(self):
        """Работа, отличающаяся только платой, — это одна работа.

        Пока все четыре ступени давали ровно припасы, выбор «на чём стоять»
        сводился к «где цифра больше», то есть не был выбором вовсе.
        """
        chain = jobs.jobs_at(REED)
        shapes = {tuple(sorted(key for key, _ in row.gains)) for row in chain}

        self.assertGreaterEqual(len(shapes), 3)
        # Самая дешёвая работа не даёт ничего сверх платы: она и есть просто
        # работа, и в этом её роль.
        self.assertEqual((), chain[0].gains)
        for row in chain[1:]:
            self.assertTrue(row.gains, row.definition_id)

    def test_the_extras_accumulate_by_days_and_never_round_up(self):
        ledger = jobs.JobLedger()
        night = jobs.job(NIGHT)
        rate = dict(night.gains)["insight"]

        self.assertEqual({}, ledger.take_gains(night, 1.0))
        self.assertEqual({"insight": 1}, ledger.take_gains(night, 1.0 / rate))

    def test_the_ledger_pays_whole_supplies_and_keeps_the_remainder(self):
        ledger = jobs.JobLedger()
        ledger.pending_supplies = 2.6
        self.assertEqual(2, ledger.take_supplies())
        self.assertAlmostEqual(0.6, ledger.pending_supplies, places=6)
        self.assertEqual(2, ledger.earned)

    def test_a_measure_of_store_leaves_only_when_it_is_paid_for(self):
        """Восемь припасов — это одна связка рыбы, а не восемь связок."""
        ledger = jobs.JobLedger()
        taken = sum(ledger.units_owed(8, 1) for _ in range(8))
        self.assertEqual(1, taken)
        self.assertEqual(1, ledger.units_owed(8, 8))


class BoardTests(unittest.TestCase):
    def test_the_work_does_not_end_by_itself(self):
        state = at_reed()
        self.assertTrue(state.start_job(NETS).ok)

        run(state, 60.0)

        self.assertEqual(NETS, state.jobs.current)
        self.assertTrue(state.jobs_view()["working"])
        self.assertGreaterEqual(state.jobs.level(NETS), 3)
        self.assertIsNone(state.activity)

    def test_the_first_level_is_quick_and_the_tenth_is_not(self):
        """Разгон должен быть виден на первой минуте и не кончаться на второй."""
        state = at_reed()
        state.start_job(NETS)

        first = to_level(state, NETS, 1)
        fourth = to_level(state, NETS, 4)
        tenth = to_level(state, NETS, 10)

        self.assertLessEqual(first, 12.0)
        self.assertLess(first, fourth)
        self.assertGreater(tenth, fourth * 2)

    def test_the_next_work_is_refused_by_level_and_says_which(self):
        state = at_reed()
        refusal = state.start_job(NIGHT)

        self.assertFalse(refusal.ok)
        self.assertEqual("job_locked", refusal.reason_code)
        self.assertIn("Чинить сети", refusal.detail)
        self.assertIn(str(jobs.job(NIGHT).requires_level), refusal.detail)

    def test_the_board_says_what_each_work_gives_beyond_pay(self):
        state = at_reed()
        state.jobs.levels[NETS] = jobs.job(NIGHT).requires_level
        state.jobs.levels[NIGHT] = jobs.job(WHARF).requires_level
        board = rows(state)

        self.assertEqual("", board[NETS]["gives"])
        self.assertIn("прозрение", board[NIGHT]["gives"])
        self.assertIn("вес", board[WHARF]["gives"])
        self.assertNotIn("0.0", board[NIGHT]["gives"])

    def test_the_extras_actually_arrive_from_standing_there(self):
        state = at_reed()
        state.jobs.levels[NETS] = jobs.job(NIGHT).requires_level
        self.assertTrue(state.start_job(NIGHT).ok)
        before = state.build.insight

        run(state, 200.0)

        self.assertGreater(state.build.insight, before)

    def test_the_board_shows_only_work_that_can_be_taken(self):
        """Перечень будущих ступеней с ценниками — это список чужого добра.

        Доска показывает то, на что можно встать сегодня, и одной строкой
        обещает следующую. Ни одной закрытой строки на ней нет.
        """
        state = at_reed()
        board = rows(state)

        self.assertEqual([NETS], list(board))
        self.assertTrue(board[NETS]["unlocked"])
        # Первая работа сразу говорит, что откроет: это и есть обещание доски.
        self.assertIn("Ночная ловля", board[NETS]["opens"])
        self.assertEqual(jobs.job(NIGHT).requires_level, board[NETS]["opensAt"])

        state.jobs.levels[NETS] = jobs.job(NIGHT).requires_level
        self.assertEqual([NETS, NIGHT], list(rows(state)))

    def test_the_board_carries_no_hidden_numbers(self):
        state = at_reed()
        state.start_job(NETS)
        run(state, 12.0)

        text = repr(state.jobs_view()).lower()
        for secret in ("xp", "experience", "rng", "seed", "truth", "margin"):
            self.assertNotIn(secret, text)

    def test_leaving_the_work_keeps_the_level(self):
        state = at_reed()
        state.start_job(NETS)
        to_level(state, NETS, 3)
        level = state.jobs.level(NETS)

        self.assertTrue(state.stop_job().ok)
        run(state, 10.0)

        self.assertEqual("", state.jobs.current)
        self.assertEqual(level, state.jobs.level(NETS))
        self.assertFalse(state.jobs_view()["working"])
        self.assertTrue(state.start_job(NETS).ok)
        self.assertEqual(level, state.jobs.level(NETS))


class PayTests(unittest.TestCase):
    def test_pay_arrives_along_the_way_and_not_in_one_line_at_the_end(self):
        state = at_reed()
        state.supplies = 0
        state.start_job(NETS)

        run(state, 6.0)
        early = state.supplies
        run(state, 6.0)

        self.assertGreater(early, 0)
        self.assertGreater(state.supplies, early)
        # Дробный остаток продолжает копиться, а не теряется на каждом шаге.
        self.assertLess(state.jobs.pending_supplies, 1.0)

    def test_pay_comes_out_of_a_real_store(self):
        state = at_reed()
        state.supplies = 0
        state.start_job(NETS)

        run(state, 40.0)

        balance = state.economy.balance()
        self.assertTrue(balance["balanced"], balance)
        self.assertGreater(balance["sinks"]["hero"], 0)
        # Мера уходит, когда она набрана платой, а не за каждую выплату.
        fish = economy.resource(economy.SALT_FISH)
        self.assertLessEqual(balance["sinks"]["hero"],
                             state.jobs.earned // fish.supplies_per_unit + 1)

    def test_an_empty_store_halves_the_pay_and_says_so(self):
        state = at_reed()
        state.start_job(NETS)
        free, _ = state.economy.stock_at(REED, economy.SALT_FISH)
        state.economy.take_free(economy.SALT_FISH, REED, free, "test",
                                state.day, "опустошить сараи", sink="consumer")

        view = state.jobs_view()
        self.assertTrue(view["short"])
        self.assertTrue(view["shortNote"])
        self.assertAlmostEqual(EMPTY_STORE_PAY,
                               state._job_income_factor(jobs.job(NETS)), places=6)

    def test_a_full_pack_is_named_because_it_is_the_day_to_leave(self):
        state = at_reed()
        state.start_job(NETS)
        self.assertFalse(state.jobs_view()["full"])

        state.supplies = SUPPLY_CAP
        view = state.jobs_view()

        self.assertTrue(view["full"])
        self.assertTrue(view["fullNote"])

    def test_the_pay_of_a_level_is_the_pay_the_board_promised(self):
        state = at_reed()
        state.start_job(NETS)
        to_level(state, NETS, 3)

        row = rows(state)[NETS]
        self.assertEqual(row["income"],
                         round(jobs.income_of(jobs.job(NETS), row["level"]), 1))
        self.assertGreater(row["income"], jobs.job(NETS).supplies_per_day)


class PauseTests(unittest.TestCase):
    """«Прервать» больше нет: есть пауза, и она ничего не отнимает."""

    def test_stepping_off_the_place_pauses_the_pay_and_keeps_the_bar(self):
        state = at_reed()
        state.start_job(NETS)
        to_level(state, NETS, 2)
        progress = state.jobs.progress(NETS)
        earned = state.jobs.earned

        x, y = here(state, REED)
        state.x, state.y = x + 0.25, y + 0.25
        run(state, 10.0)

        self.assertEqual(NETS, state.jobs.current)
        self.assertEqual(earned, state.jobs.earned)
        self.assertAlmostEqual(progress, state.jobs.progress(NETS), places=6)
        self.assertFalse(state.jobs_view())  # доски чужого места здесь нет

        state.x, state.y = x, y
        run(state, 6.0)
        self.assertGreater(state.jobs.earned, earned)

    def test_a_one_off_deed_pauses_the_work_instead_of_ending_it(self):
        state = at_reed()
        state.start_job(NETS)
        to_level(state, NETS, 2)
        earned = state.jobs.earned

        state.activity_mastery_xp["riverwork"] = 400
        self.assertTrue(state.start_activity("talk_reed_bay"))
        run(state, 3.0)

        self.assertEqual(NETS, state.jobs.current)
        self.assertEqual(earned, state.jobs.earned)
        self.assertFalse(state.jobs_view()["working"])

    def test_starting_a_work_puts_down_whatever_was_in_hand(self):
        state = at_reed()
        state.activity_mastery_xp["riverwork"] = 400
        self.assertTrue(state.start_activity("talk_reed_bay"))
        run(state, 2.0)

        self.assertTrue(state.start_job(NETS).ok)
        self.assertIsNone(state.activity)


class SupersessionTests(unittest.TestCase):
    def test_the_board_replaced_the_old_errands_everywhere_the_player_looks(self):
        state = at_reed()
        state.selected_place_id = REED
        payload = state.presentation()
        surfaces = (
            {row["id"] for row in payload["currentActivities"]},
            {row["id"] for row in payload["pathActivities"]},
            {row["id"] for row in payload["activities"]},
            {row["id"] for row in state.available_activities()},
        )
        for retired in jobs.SUPERSEDED:
            for surface in surfaces:
                self.assertNotIn(retired, surface)

    def test_every_retired_errand_has_a_named_replacement(self):
        for activity_id, job_id in jobs.SUPERSEDED.items():
            definition = next((row for row in content.ACTIVITIES
                               if row.definition_id == activity_id), None)
            replacement = jobs.job(job_id)
            self.assertIsNotNone(definition, activity_id)
            self.assertIsNotNone(replacement, job_id)
            self.assertEqual(definition.place_id, replacement.place_id)
            self.assertTrue(definition.repeatable, activity_id)

    def test_the_place_still_has_deeds_that_end(self):
        """Доска — не всё место. Разовое дело должно остаться разовым."""
        state = at_reed()
        offered = state.current_activities()

        self.assertTrue(offered)
        self.assertTrue(all(not row["repeatable"] or row["kind"] != "work"
                            for row in offered))
        self.assertIn("reed_channel_marks", {row["id"] for row in offered})

    def test_a_place_without_a_board_keeps_its_errands(self):
        quarry = PrototypeState(CURATED_SEEDS[1], province_mode=True)
        clear(quarry)

        self.assertFalse(quarry.jobs_view())
        ids = {row["id"] for row in quarry.current_activities()}
        self.assertIn("quarry_shift", ids)


class DeterminismTests(unittest.TestCase):
    def test_the_same_days_give_the_same_bars(self):
        def play() -> dict:
            state = at_reed()
            state.start_job(NETS)
            run(state, 30.0)
            return state.snapshot()["jobs"]

        self.assertEqual(play(), play())

    def test_the_snapshot_says_what_the_life_was_spent_on(self):
        state = at_reed()
        state.start_job(NETS)
        run(state, 20.0)

        row = state.snapshot()["jobs"]
        self.assertEqual(jobs.SCHEMA_VERSION, row["schemaVersion"])
        self.assertEqual(NETS, row["current"])
        self.assertGreater(row["days_worked"], 0)
        self.assertGreater(row["earned"], 0)
        self.assertGreater(row["levels_taken"], 0)


if __name__ == "__main__":
    unittest.main()
