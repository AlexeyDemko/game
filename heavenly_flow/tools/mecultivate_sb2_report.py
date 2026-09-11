"""SB2 acceptance trace from the ordinary MeCultivate start.

    python -m tools.mecultivate_sb2_report

The trace uses only public gameplay commands.  It earns travel supplies, walks
to the area described by the bell rumour, searches within that public area,
completes the old body trial, chooses the revealed vessel and passes Tempering.
No stage, position, resource or hidden opportunity is injected.
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from core.mecultivate import breakthroughs, combat, prototype_content as content  # noqa: E402
from core.mecultivate import jobs, shops, situations  # noqa: E402
from core.mecultivate import prototype_rules as rules  # noqa: E402
from tools.mecultivate_hour_report import run_trace  # noqa: E402

MAX_STEPS = 12_000

# Сколько раз трасса заново отдаёт приказ идти после остановки в дороге.
ARRIVAL_RETRIES = 40


def _resume(state) -> None:
    notice = state.notice or {}
    if notice.get("kind") == "situation":
        definition = situations.situation(notice.get("situationId", ""))
        if definition is not None:
            choice = situations.fallback_choice(definition, state)
            state.resolve_decision(choice.choice_id)
    elif notice.get("kind") == "encounter":
        state.resolve_encounter("avoid")
    elif notice.get("kind") == "breakthrough":
        state.resolve_decision(breakthroughs.PHASE_CONTINUE)
    elif notice.get("choices"):
        enabled = [row for row in notice["choices"] if row.get("enabled", True)]
        if enabled:
            state.resolve_decision(enabled[0]["id"])
    state.dismiss_notice()
    state.set_paused(False)


def _until(state, condition, *, limit: int = MAX_STEPS) -> None:
    steps = 0
    while not condition() and steps < limit and not state.expired:
        if state.paused or state.blocked_by_event():
            _resume(state)
        else:
            state.advance(1.0)
        steps += 1
    if not condition():
        raise RuntimeError("SB2 trace did not reach its next public condition")


def _best_job(state) -> str:
    """Лучшая из уже открытых работ места.

    Трасса не обязана стоять на первой ступени лестницы: доска показывает
    открытые работы, и игрок выбирает ту, что кормит. Держаться сетей, когда
    ночная ловля уже открыта, — это не честная трасса, а лишние сотни дней.
    """
    rows = state.jobs_view().get("rows", [])
    if not rows:
        raise RuntimeError("на этом месте нет доступной работы")
    return max(rows, key=lambda row: row["income"])["id"]


def _work_for_supplies(state, target: int) -> None:
    """Набрать припасы тем способом, который есть в этом месте.

    Доска работ бывает только в поселении. В дороге и там, где её нет,
    единственный честный источник — сбор у дороги, и он медленнее: трасса это
    не скрывает, а просто платит днями.
    """
    target = min(int(target), state.supply_cap())
    if state.supplies >= target:
        return
    _resume(state)
    if not state.jobs_view().get("rows"):
        for _ in range(40):
            if state.supplies >= target:
                return
            _forage(state, 1)
        raise RuntimeError(
            f"сбор у дороги не набрал {target} припасов; есть {state.supplies}")
    result = state.start_job(_best_job(state))
    if not result.ok:
        raise RuntimeError(result.text)
    _until(state, lambda: state.supplies >= target)
    state.stop_job()


def _buy_travel_pack(state) -> None:
    """Купить короба в лавке. Дальний край уезда без них не берётся.

    Это обычная покупка на полке, а не выданный отчётом бонус: переход к
    Колоколу стоит больше, чем помещается в руки, и лавка — единственный
    публичный ответ на это.
    """
    row = next((good for good in state.shop_view().get("goods", ())
                if good["id"] == shops.PACK_SMALL), None)
    if row is None or row["bought"]:
        return
    _work_for_supplies(state, row["price"])
    _resume(state)
    result = state.buy_good(shops.PACK_SMALL)
    if not result.ok:
        raise RuntimeError(f"короба не куплены: {result.text}")


def _forage(state, cycles: int) -> None:
    for _ in range(cycles):
        _resume(state)
        if not state.start_activity("forage_roadside"):
            raise RuntimeError("roadside forage is unavailable during the SB2 trace")
        _until(state, lambda: state.activity is None)


def _travel(state, point: tuple[float, float]) -> None:
    """Дойти до точки, а не просто перестать идти.

    Встреча, прибытие и свободный случай останавливают движение на полпути.
    Прежняя версия считала остановку прибытием, и трасса «доходила» до района
    слуха, стоя за треть карты от него: поиск после этого искал в пустом поле.
    """
    for _ in range(ARRIVAL_RETRIES):
        if rules.distance(state.x, state.y, *point) <= content.ARRIVAL_EPSILON:
            return
        _resume(state)
        if not state.set_route((point,)):
            raise RuntimeError(
                f"public route command rejected {point}; day={int(state.day)}, "
                f"supplies={state.supplies}, expired={state.expired}, "
                f"notice={(state.notice or {}).get('kind', '')}")
        _until(state, lambda: not state.moving)
    raise RuntimeError(
        f"route to {point} kept being interrupted; day={int(state.day)}, "
        f"position=({state.x:.3f}, {state.y:.3f})")


# Запас сверх сметы маршрута: поиск внутри района слуха — это ещё несколько
# переходов, и выходить в дорогу впритык означает голодать на месте.
SEARCH_MARGIN = 90

# Неснижаемый остаток на дороге. Выходить в переход впритык — значит встать
# посреди пустого места без работы и без запаса.
ROAD_RESERVE = 30


def _reach_place(state, place_id: str) -> None:
    """Дойти до поселения, о котором мир уже сказал."""
    place = next(row for row in state.map_places if row.definition_id == place_id)
    _work_for_supplies(state, state.estimate_supplies_to(place.x, place.y)
                       + SEARCH_MARGIN)
    _travel(state, (place.x, place.y))


def _learn_grove_rumour(state) -> None:
    """Узнать о Роще железной коры на переправе, а не из кода.

    Слух о Роще не выдаётся в Заводи. Публичный способ один: дойти до Тихого
    Брода и отдежурить у переправы — разговор проводников и называет место.
    """
    if "rumor_iron_grove" in state.known_rumors:
        return
    _reach_place(state, "quiet_ford")
    _resume(state)
    if not state.start_activity("talk_ford"):
        raise RuntimeError("дежурство у переправы недоступно на Тихом Броду")
    _until(state, lambda: state.activity is None)
    if "rumor_iron_grove" not in state.known_rumors:
        raise RuntimeError("разговор на переправе не назвал Рощу железной коры")


def _find_body_answer(state) -> str:
    """Найти достижимый телесный ответ на изъян.

    Ответов у изъяна два. Трасса идёт к Роще железной коры, потому что Колокол
    из настоящего старта не берётся: дорога туда стоит около четырёхсот
    припасов, заработок их даёт примерно к пятисотому дню, переход занимает
    ещё четыреста с лишним, а соперник занимает монастырь около
    девятисотого. Это измеренный провал баланса, а не выбор трассы; он
    записан в baseline SB2 как известный разрыв.
    """
    _learn_grove_rumour(state)
    grove = next(row for row in state.rumor_views() if row["id"] == "rumor_iron_grove")
    _find_from_rumour(state, "iron_grove", float(grove["areaX"]),
                      float(grove["areaY"]), float(grove["areaRadius"]))
    return "iron_bark_trial"


def _find_from_rumour(state, opportunity_id: str, cx: float, cy: float,
                      radius: float) -> None:
    # Сначала короб, потом припасы под объявленную самим миром смету. Ровно
    # под смету плюс запас на поиск: лишняя сотня дней работы — это
    # проигранная гонка, места силы героя не ждут.
    _buy_travel_pack(state)
    _work_for_supplies(state, state.estimate_supplies_to(cx, cy) + SEARCH_MARGIN)
    _travel(state, (cx, cy))
    # Search points are offsets inside the disclosed rumour circle.  The trace
    # deliberately does not read the authored monastery coordinates.
    for point in _sweep(cx, cy, radius):
        # Вдали от поселения работы нет, и единственный честный ответ на пустой
        # мешок — сбор у дороги. Он кормит сам себя, поэтому поиск не голодает.
        found = state.opportunity_state.get(opportunity_id)
        if found == "discovered":
            return
        if found not in ("rumored", "hidden"):
            break
        _ensure_road_supplies(state, point)
        _travel(state, point)
        if state.opportunity_state.get(opportunity_id) == "discovered":
            return
    raise RuntimeError(
        f"поиск по слуху не открыл {opportunity_id}: "
        f"состояние {state.opportunity_state.get(opportunity_id)}")


def _sweep(cx: float, cy: float, radius: float) -> tuple[tuple[float, float], ...]:
    """Прочесать объявленный слухом район змейкой.

    Слух даёт круг, а не точку, поэтому герой ищет так, как искал бы человек:
    проходит район полосами и смотрит по сторонам на ходу. Трасса не читает
    авторские координаты монастыря — она пользуется только тем кругом, который
    мир показал сам.
    """
    points: list[tuple[float, float]] = [(cx, cy)]
    for ring in (radius / 3.0, radius * 2.0 / 3.0):
        for index in range(8):
            angle = math.pi * index / 4.0
            points.append((cx + ring * math.cos(angle), cy + ring * math.sin(angle)))
    return tuple(points)


def _ensure_road_supplies(state, point: tuple[float, float]) -> None:
    """Набрать сбором столько, чтобы хватило на объявленный переход."""
    for _ in range(12):
        need = state.estimate_supplies_to(*point) + ROAD_RESERVE
        if state.supplies >= need:
            return
        _forage(state, 1)
    raise RuntimeError("сбор у дороги не покрывает переход внутри района слуха")


def _complete_body_trial(state, activity_id: str) -> None:
    _resume(state)
    if not state.start_activity(activity_id):
        raise RuntimeError(f"{activity_id} was not available after the search")
    _until(state, lambda: state.activity is None)
    if not state.body_answer_found or "bones" not in state.build.found_vessels:
        raise RuntimeError("bell trial did not leave its declared evidence")
    result = state.choose_vessel("bones")
    if not result.ok:
        raise RuntimeError(result.text)


def _pass_tempering(state) -> tuple[dict, dict]:
    attempts = 0
    while state.breakthrough.stage_index < 1 and attempts < 4:
        if state.supplies < 70:
            _forage(state, 8)
        _resume(state)
        aids = tuple(row for row in ("aid_supplies", "aid_insight", "aid_rest")
                     if any(item["id"] == row and item["available"]
                            for item in breakthroughs.available_aids(state)))
        before = state.hero_stats()
        result = state.begin_breakthrough(aids)
        if not result.ok:
            raise RuntimeError(result.text)
        _until(state, lambda: state.breakthrough.attempt is None)
        attempts += 1
        if state.breakthrough.stage_index >= 1:
            return before, state.hero_stats()
        _until(state, lambda: state.day >= state.breakthrough.ready_after_day)
    raise RuntimeError("Tempering did not pass within four honest attempts")


def _win_matrix(state, before: dict, after: dict, seeds: int = 30) -> tuple[int, int]:
    wins = []
    for stats in (before, after):
        count = 0
        for index in range(seeds):
            _record, resolution, _spent, _note = combat.resolve_bandit_fight(
                seed=f"sb2-old-enemy-{index}", build=state.build, hero_stats=stats,
                enemy_name=content.BANDIT_NAME, enemy_stage=content.BANDIT_STAGE,
                enemy_path=content.BANDIT_PATH, enemy_stats=dict(content.BANDIT_STATS),
                stance_id="balanced", objective_id="defeat", prepared_ids=())
            count += int(resolution.success)
        wins.append(count)
    return wins[0], wins[1]


def run():
    opening = run_trace()
    state = opening.state
    start_day = int(state.day)
    trial_id = _find_body_answer(state)
    limit_before_trial = int(state.lifespan_expectation_days)
    _complete_body_trial(state, trial_id)
    limit_after_trial = int(state.lifespan_expectation_days)
    before, after = _pass_tempering(state)
    wins = _win_matrix(state, before, after)
    return state, {
        "trial": trial_id,
        "startDay": start_day,
        "finishDay": int(state.day),
        "limitBeforeTrial": limit_before_trial,
        "limitAfterTrial": limit_after_trial,
        "limitAfterStage": int(state.lifespan_expectation_days),
        "statsBefore": before,
        "statsAfter": after,
        "winsBefore": wins[0],
        "winsAfter": wins[1],
        "attempts": len([row for row in state.breakthrough.history
                         if row.get("stage") == 1]),
    }


def main() -> int:
    try:
        state, row = run()
    except RuntimeError as exc:
        print(f"SB2 TRACE FAILED: {exc}")
        return 1
    print("MeCultivate · SB2 · настоящий путь к Закалке")
    print(f"посев: {state.seed}")
    print(f"старт проверки: день {row['startDay']} · завершение: день {row['finishDay']}")
    print(f"команды: работа → путь по области слуха → поиск → {row['trial']} → "
          "выбор костей → прорыв")
    print(f"предел после старой пробы: {row['limitBeforeTrial']} → "
          f"{row['limitAfterTrial']} дней (награды ступени нет)")
    print(f"предел после Закалки: {row['limitAfterStage']} дней")
    print(f"тело в бою: {int(row['statsBefore']['hp'])} → {int(row['statsAfter']['hp'])}")
    print(f"сила удара: {int(row['statsBefore']['attack'])} → "
          f"{int(row['statsAfter']['attack'])}")
    print(f"тот же старый враг, 30 seed: побед {row['winsBefore']} → "
          f"{row['winsAfter']}")
    print(f"попыток Закалки: {row['attempts']} · остаток жизни: "
          f"{int(state.remaining_days())} дней")
    passed = (state.breakthrough.stage_index == 1
              and row["limitAfterTrial"] == row["limitBeforeTrial"]
              and row["limitAfterStage"] > row["limitAfterTrial"]
              and row["winsAfter"] > row["winsBefore"])
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
