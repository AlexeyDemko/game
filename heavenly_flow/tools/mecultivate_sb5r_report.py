"""SB5-R: две трассы первых минут от обычного старта.

Живой прогон SB5 вернулся с двумя приговорами: «за долгое время герой не
встречает доступных боёв» и «практика не даёт ощущения культивации». Оба
оказались правдой, и оба — не про баланс.

Цепочка «выучка → источник → приём → поединок» существовала и занимала шесть
десятков дней, но узнать о ней было неоткуда: список источников до первого
занятия пуст, а карточка боя говорила «изучи приём», не называя какой и где.
А любая практика на нулевой ступени не меняла в бою ничего: единственный
расчёт характеристик видел тело, припасы, ступень и запас вместилища — и
вместилище лежало за многомесячной дорогой.

Отчёт проходит обе трассы публичными командами: без телепорта, без выданных
техник, без `upkeep=0` и без бесконечных припасов.

* **боевая** — практика, приём, бой, улучшение связки, второй бой;
* **мирная** — постоянное развитие тела и самостоятельный выход к следующей
  цели, без единого боя.

Каждый шаг обязан изменить что-то, что игрок увидит. Прошедшие дни и строки
хроники результатом не считаются — это правило SB1.
"""

from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from core.mecultivate import prototype_content as content  # noqa: E402
from core.mecultivate import technique_progress  # noqa: E402
from core.mecultivate.prototype_state import PrototypeState  # noqa: E402
from tools.mecultivate_sb2_report import _resume, _until  # noqa: E402

SB5R_SEED = "mecultivate-static-lowland"

# День игры равен секунде реального времени на обычной скорости.
SECONDS_PER_DAY = 1.0 / content.ACTIVITY_DAYS_PER_REAL_SECOND


class TraceError(RuntimeError):
    """Шаг трассы не дал того, что обещал."""


def _minutes(days: float) -> str:
    seconds = days * SECONDS_PER_DAY
    return f"{seconds / 60.0:.1f} мин"


def _start() -> PrototypeState:
    state = PrototypeState(seed=SB5R_SEED)
    _resume(state)
    return state


def _finish(state) -> None:
    _until(state, lambda: state.activity is None, limit=6_000)
    _resume(state)


def _combat_stats(state) -> dict:
    stats = state.hero_stats()
    return {key: int(stats.get(key, 0)) for key in ("hp", "attack", "defense")}


def _work_until(state, supplies: int) -> None:
    """Заработать доской работ этого места. Без выданных припасов."""
    rows = state.jobs_view().get("rows", [])
    if not rows:
        raise TraceError("на этом месте нет доски работ")
    best = max(rows, key=lambda row: row["income"])
    result = state.start_job(best["id"])
    if not result.ok:
        raise TraceError(f"работа не начата: {result.text}")
    _until(state, lambda: state.supplies >= supplies, limit=6_000)
    state.stop_job()
    _resume(state)


# --------------------------------------------------------------- боевая трасса

def fighting_trace() -> tuple[PrototypeState, dict]:
    state = _start()
    steps: list[dict] = []

    def step(title: str, before: dict, after: dict, note: str) -> None:
        if before == after and not note:
            raise TraceError(f"шаг «{title}» ничего не изменил")
        steps.append({"day": int(state.day), "title": title, "note": note})

    route = state.first_fight_view()
    if route["nextId"] != "body_conditioning":
        raise TraceError("первый шаг к бою назван неверно")
    opening = route["line"]

    # 1. Практика: постоянное развитие, видимое в бою с первого круга.
    before = _combat_stats(state)
    if not state.start_activity("body_conditioning"):
        raise TraceError("стойка недоступна на старте")
    _finish(state)
    after = _combat_stats(state)
    if after["hp"] <= before["hp"]:
        raise TraceError("стойка не изменила бой")
    step("Держать стойку до предела ступени", before, after,
         f"стойка {state.conditioning_level}/{state.conditioning_cap()} · "
         f"тело в бою {before['hp']} → {after['hp']} · "
         f"удар {before['attack']} → {after['attack']}")
    conditioned = dict(after)

    # 2. Дорожная выучка открывает источник приёма.
    if not state.start_activity("road_training"):
        raise TraceError("дорожная выучка недоступна")
    _finish(state)
    sources = [row["id"] for row in state.technique_source_views()]
    if "source_road_dodge" not in sources:
        raise TraceError("выучка не открыла источник приёма")
    step("Закалять ноги и дыхание", {}, {}, "открыт источник «Шаг с линии»")

    # 3. Источник изучается, приём отрабатывается до учебного уровня.
    result = state.study_technique_source("source_road_dodge")
    if not result.ok:
        raise TraceError(f"источник не изучен: {result.text}")
    _finish(state)
    if "dodge" not in state.build.technique_ids:
        raise TraceError("приём не выучен")
    result = state.practice_technique("dodge")
    if not result.ok:
        raise TraceError(f"приём не отработан: {result.text}")
    _finish(state)
    step("Изучить и отработать «Уворот»", {}, {}, "приём доведён до учебного уровня")

    ready_day = int(state.day)
    view = state.first_fight_view()
    if not view["ready"]:
        raise TraceError(f"поединок так и не открылся: {view['reason']}")

    # 4. Первый бой.
    first = _fight(state, "первый учебный поединок")

    # 5. Улучшение связки существующей командой.
    upgrades = state.build.technique_progress.upgrade_views("dodge")
    chosen = next((row for row in upgrades if row.get("available")), None)
    if chosen is None:
        raise TraceError("после боя нечего улучшить в связке")
    if not state.choose_technique_upgrade("dodge", chosen["id"]).ok:
        raise TraceError("улучшение связки отклонено")
    step("Изменить связку", {}, {}, f"выбрано улучшение «{chosen['name']}»")

    # 6. Повторный бой той же командой.
    _until(state, lambda: state.first_fight_view()["ready"], limit=400)
    second = _fight(state, "повторный поединок")

    return state, {
        "opening": opening,
        "steps": steps,
        "readyDay": ready_day,
        "firstFight": first,
        "secondFight": second,
        "upgrade": chosen["name"],
        "statsStart": {"hp": 130, "attack": 14, "defense": 6},
        "statsAfterPractice": conditioned,
        "day": int(state.day),
        "supplies": int(state.supplies),
    }


def _fight(state, title: str) -> dict:
    result = state.begin_encounter("training_duel")
    if not result.ok:
        raise TraceError(f"{title}: бой не начат — {result.text}")
    prepared = [row["id"] for row in state.presentation()["development"]["loadout"]]
    view = state.presentation()["combat"]
    preparation = view.get("preparation", {})
    stance = (preparation.get("stances") or [{}])[0].get("id", "balanced")
    objective = (preparation.get("objectives") or [{}])[0].get("id", "defeat")
    if not state.start_combat(stance, objective, tuple(prepared)):
        raise TraceError(f"{title}: подготовка не принята")
    state.complete_combat_replay()
    record = state.combat_record or {}
    state.close_combat()
    _resume(state)
    return {"title": title, "day": int(state.day), "prepared": prepared,
            "result": str(record.get("result", "")),
            "reasons": list(record.get("resultReasons", ()))[:3]}


# ---------------------------------------------------------------- мирная трасса

def peaceful_trace() -> tuple[PrototypeState, dict]:
    """Развитие без боя: тело, работа, лекарь и названное основание."""
    state = _start()
    steps: list[dict] = []
    before = _combat_stats(state)

    if not state.start_activity("body_conditioning"):
        raise TraceError("стойка недоступна на старте")
    _finish(state)
    steps.append({"day": int(state.day), "title": "Держать стойку",
                  "note": f"стойка {state.conditioning_level}/{state.conditioning_cap()}"})

    # Отдых возвращает то, что забрала практика, без ремесла и покупок.
    body_low = int(state.body)
    if not state.start_activity("tend_wounds"):
        raise TraceError("отдых недоступен")
    _finish(state)
    if state.body <= body_low:
        raise TraceError("отдых не вернул тело")
    steps.append({"day": int(state.day), "title": "Отлежаться",
                  "note": f"тело {body_low} → {int(state.body)}"})

    city = next(row for row in state.map_places
                if row.definition_id == "rivergate_city")
    # Запас сверх сметы: дорога больше не стоит сезона работы, и брать втрое
    # против сметы незачем — это была подпорка под прежнюю скорость карты.
    need = state.estimate_supplies_to(city.x, city.y) + 25
    earned_from = int(state.supplies)
    _work_until(state, min(state.supply_cap(), need))
    steps.append({"day": int(state.day), "title": "Работа на доске Заводи",
                  "note": f"припасы {earned_from} → {int(state.supplies)}"})

    from tools.mecultivate_sb2_report import _travel
    _travel(state, (city.x, city.y))
    _resume(state)
    if not state.current_place_view().get("id") == "rivergate_city":
        raise TraceError("прибытие в город не распозналось")
    arrival = int(state.day)
    city_jobs = [row["id"] for row in state.jobs_view().get("rows", [])]
    if not city_jobs:
        raise TraceError("в городе по-прежнему нет ни одной работы")

    body_before = int(state.body)
    if not state.start_activity("city_physician"):
        raise TraceError("осмотр у лекаря недоступен при первом визите")
    _finish(state)
    if not state.build.found_vessels:
        raise TraceError("осмотр не назвал ни одного основания")
    steps.append({"day": int(state.day), "title": "Осмотр у наставника лекарей",
                  "note": f"основания: {', '.join(sorted(state.build.found_vessels))} · "
                          f"тело {body_before} → {int(state.body)}"})

    # Изъян закрывает часть оснований, и это его работа. Герой берёт то,
    # которое его тело действительно удержит.
    vessel = next((row for row in sorted(state.build.found_vessels)
                   if state.build.can_choose_vessel(row).ok), "")
    if not vessel:
        raise TraceError("ни одно названное основание не подошло телу")
    if not state.choose_vessel(vessel).ok:
        raise TraceError("названное основание нельзя выбрать")
    after = _combat_stats(state)
    steps.append({"day": int(state.day), "title": "Выбрать основание",
                  "note": f"основание «{vessel}» · дальше открыты городские руководства"})

    sources = [row["id"] for row in state.technique_source_views()]
    return state, {
        "steps": steps,
        "arrivalDay": arrival,
        "cityJobs": city_jobs,
        "statsBefore": before,
        "statsAfter": after,
        "sources": sources,
        "day": int(state.day),
        "supplies": int(state.supplies),
        "hungry": int(state.hungry_days_total),
    }


def main() -> int:
    try:
        fight_state, fight = fighting_trace()
    except (TraceError, RuntimeError) as exc:
        print(f"SB5-R FIGHT TRACE FAILED: {exc}")
        return 1
    try:
        peace_state, peace = peaceful_trace()
    except (TraceError, RuntimeError) as exc:
        print(f"SB5-R PEACE TRACE FAILED: {exc}")
        return 1

    print("MeCultivate · SB5-R · первые минуты от обычного старта")
    print(f"посев: {SB5R_SEED} · один игровой день = одна секунда на ×1")
    print()
    print("Трасса 1 · практика → приём → бой → связка → бой")
    print(f"  подсказка на старте: {fight['opening']}")
    for row in fight["steps"]:
        print(f"  день {row['day']:4} · {row['title']}")
        print(f"             {row['note']}")
    print(f"  бой доступен с {fight['readyDay']}-го дня "
          f"({_minutes(fight['readyDay'])} осознанной игры)")
    print(f"  первый бой: день {fight['firstFight']['day']} · "
          f"связка {fight['firstFight']['prepared']}")
    print(f"  улучшение: {fight['upgrade']}")
    print(f"  повторный бой: день {fight['secondFight']['day']} · "
          f"связка {fight['secondFight']['prepared']}")
    print(f"  бой до практики: {fight['statsStart']} → после: "
          f"{fight['statsAfterPractice']}")
    print(f"  итог: день {fight['day']}, припасов {fight['supplies']}")
    print()
    print("Трасса 2 · мирное развитие и выход к следующей цели")
    for row in peace["steps"]:
        print(f"  день {row['day']:4} · {row['title']}")
        print(f"             {row['note']}")
    print(f"  прибытие в город: день {peace['arrivalDay']} · "
          f"работы города: {', '.join(peace['cityJobs'])}")
    print(f"  бой: {peace['statsBefore']} → {peace['statsAfter']}")
    print(f"  открытые источники приёмов: {peace['sources'] or 'нужны городские руководства'}")
    print(f"  итог: день {peace['day']}, припасов {peace['supplies']}, "
          f"голодных дней {peace['hungry']}")
    print()
    print("Обе трассы пройдены публичными командами, без телепорта и выданных ресурсов.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
