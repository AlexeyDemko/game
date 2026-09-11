"""SB3: приёмочная трасса практики от обычного старта.

SB2 доказала, что ступень действительно усиливает героя. SB3 отвечает на
другой вопрос: можно ли самому выбрать развитие, повторять полезное действие и
остановиться на понятном результате — не выставляя `build` в fixture, не
отключая содержание и не подставляя себе припасы.

Трасса идёт публичными командами и показывает четыре вещи:

* практику можно прервать на понятой фазе и не платить остаток цены;
* основание находится в мире, а не назначается отчётом;
* повторяемая практика идёт кругами и останавливается сама на объявленном
  пределе, называя причину;
* сохранение на границе награды после загрузки не платит второй раз.

Отчёт падает, если хотя бы один шаг не изменил ничего, что игрок мог бы
увидеть. Само увеличение дня результатом не считается — это правило SB1.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from core.mecultivate import activities as activity_schema  # noqa: E402
from core.mecultivate import prototype_content as content  # noqa: E402
from core.mecultivate import savegame  # noqa: E402
from core.mecultivate.prototype_state import PrototypeState  # noqa: E402
from core.mecultivate.vessel_loops import preparation_limit  # noqa: E402
from tools.mecultivate_sb2_report import (  # noqa: E402
    _reach_place, _resume, _until, _work_for_supplies,
)

# Посев опорной трассы часа. Тот же, что у H1 и SB2: разные отчёты об одной
# игре не должны спорить о том, какой мир считается обычным.
SB3_SEED = "mecultivate-static-lowland"

# Дело каменоломни, после которого мир называет кости основанием. Это обычная
# работа места, а не выданный отчётом бонус.
BONES_SOURCE = "quarry_resonance_drill"


class TraceError(RuntimeError):
    """Шаг трассы не дал того, что обещал."""


def _start() -> PrototypeState:
    state = PrototypeState(seed=SB3_SEED)
    _resume(state)
    return state


def _practise_until_understood(state) -> dict:
    """Диагностика: остановиться на понятой утечке, не доплачивая телом."""
    body_before = int(state.body)
    day_before = int(state.day)
    _resume(state)
    if not state.start_activity("qi_meditation"):
        raise TraceError("обычная медитация недоступна на старте")
    _until(state, lambda: state.flaw_understood)
    days_spent = int(state.day) - day_before
    state.stop_activity()
    if not state.flaw_understood:
        raise TraceError("практика не объяснила изъян")
    if int(state.body) != body_before:
        raise TraceError("прерванная на фазе практика всё же взяла цену телом")
    plan = activity_schema.plan("qi_meditation")
    full = activity_schema.cost_amount("qi_meditation", activity_schema.COST_DAYS)
    return {
        "days": days_spent,
        "fullDays": full,
        "saved": full - days_spent,
        "bodySaved": activity_schema.cost_amount(
            "qi_meditation", activity_schema.COST_BODY),
        "phase": plan.milestone_effects[0].definition_id,
    }


def _learn_local_craft(state, mastery_id: str, level: int) -> None:
    """Дорасти до уровня местного дела теми же карточками, что видит игрок.

    Дело, открывающее основание, требует выучки. Трасса набирает её работой
    места и каждый раз берёт карточку с наибольшей ещё не выбранной прибавкой:
    повторный подряд платит опытом всё меньше, и держаться одной карточки
    означало бы стоять на месте лишние сотни дней.
    """
    for _ in range(24):
        if state.activity_mastery_level(mastery_id) >= level:
            return
        _resume(state)
        rows = [row for row in state.current_activities()
                if row["available"] and row["masteryId"] == mastery_id]
        best = max(rows, key=_xp_of, default=None)
        if best is None or _xp_of(best) <= 0:
            raise TraceError(
                f"на месте не осталось дел, поднимающих {mastery_id}; "
                f"уровень {state.activity_mastery_level(mastery_id)}")
        if not state.start_activity(best["id"]):
            raise TraceError(f"дело {best['id']} отказало после проверки доступа")
        _until(state, lambda: state.activity is None)
    raise TraceError(f"выучка {mastery_id} не дошла до уровня {level}")


def _xp_of(row: dict) -> int:
    """Сколько местного опыта карточка обещает прямо сейчас."""
    preview = row.get("rewardPreview", "")
    for part in preview.split(" · "):
        if part.endswith("местного опыта"):
            return int(part.split()[0].lstrip("+"))
    return 0


def _find_bones(state) -> dict:
    """Найти основание в мире: дойти до каменоломни и отработать её дело."""
    day_before = int(state.day)
    _reach_place(state, "grey_quarry")
    _work_for_supplies(state, 60)
    _resume(state)
    state.select_place("grey_quarry")
    _learn_local_craft(state, "stonework", 2)
    _resume(state)
    if not state.start_activity(BONES_SOURCE):
        raise TraceError("дело каменоломни недоступно после выучки")
    _until(state, lambda: state.activity is None)
    if "bones" not in state.build.found_vessels:
        raise TraceError("работа каменоломни не показала костей")
    result = state.choose_vessel("bones")
    if not result.ok:
        raise TraceError(f"кости не выбраны: {result.text}")
    return {"days": int(state.day) - day_before, "source": BONES_SOURCE}


def _carry_stones(state) -> dict:
    """Повторяемая практика: круги до объявленного предела и честный стоп.

    На середине практики трасса записывает мир и ведёт копию теми же днями.
    Это и есть граница награды: если бы круг платил дважды, живой мир и мир из
    файла разошлись бы закалкой уже к следующему кругу.
    """
    # Практика идёт на своих припасах. Свободный случай на месте вправе
    # взять с героя часть платы, и это его право: трасса поэтому сначала
    # зарабатывает запас работой места, а не начинает круги впритык и не
    # выдаёт нехватку еды за «объявленный предел».
    _work_for_supplies(state, 120)
    _resume(state)
    day_before = int(state.day)
    body_before = int(state.body)
    stored_before = float(state.build.loop.stored)
    if not state.start_activity("stone_carry"):
        raise TraceError("носить камни недоступно после выбора костей")

    limit = preparation_limit("bones", state.breakthrough.stage_index)
    half = stored_before + (limit - stored_before) / 2.0
    _until(state, lambda: state.build.loop.stored >= half or state.activity is None,
           limit=4_000)
    twin = savegame.decode_state(json.loads(json.dumps(
        savegame.encode_state(state), ensure_ascii=False)))
    _resume(twin)
    _resume(state)

    _until(state, lambda: state.activity is None, limit=4_000)
    _until(twin, lambda: twin.activity is None, limit=4_000)
    if state.build.loop.stored != twin.build.loop.stored:
        raise TraceError("после загрузки запас разошёлся с живым миром")
    if state.activity_receipts != twin.activity_receipts:
        raise TraceError("после загрузки квитанции кругов разошлись")

    stored = float(state.build.loop.stored)
    if stored <= stored_before:
        raise TraceError("круги практики не дали закалки")
    if state.hungry_days_total > 0:
        raise TraceError("повтор довёл героя до голода вместо остановки")
    # Личная хроника ограничена по длине, поэтому причина ищется по всему
    # журналу, а не по срезу от запомненного индекса.
    stops = [text for _, text in state.personal_log if "Повтор остановлен" in text]
    if not stops:
        raise TraceError("повтор кончился, но причина не названа")
    cycles = int(round((stored - stored_before) / content.STONE_CARRY_TEMPERING))
    return {
        "days": int(state.day) - day_before,
        "cycles": cycles,
        "stored": int(stored),
        "limit": int(limit),
        "bodyPaid": body_before - int(state.body),
        "stop": stops[-1],
        "receipts": len(state.activity_receipts),
        "suppliesLeft": int(state.supplies),
    }


def run() -> tuple[PrototypeState, dict]:
    state = _start()
    diagnosis = _practise_until_understood(state)
    bones = _find_bones(state)
    carry = _carry_stones(state)
    if state.expired:
        raise TraceError("трасса не уложилась в срок жизни")
    return state, {
        "diagnosis": diagnosis,
        "bones": bones,
        "carry": carry,
    }


def main() -> int:
    try:
        state, row = run()
    except (TraceError, RuntimeError) as exc:
        print(f"SB3 TRACE FAILED: {exc}")
        return 1

    diagnosis, bones, carry = row["diagnosis"], row["bones"], row["carry"]
    print("MeCultivate · SB3 · практика от обычного старта")
    print(f"посев: {state.seed} · завершение: день {int(state.day)} "
          f"из {int(state.lifespan_expectation_days)}")
    print()
    print("Диагностика")
    print(f"  изъян понят за {diagnosis['days']} дней вместо "
          f"{diagnosis['fullDays']}; фаза {diagnosis['phase']}")
    print(f"  сэкономлено {diagnosis['saved']} дней и {diagnosis['bodySaved']} "
          "единиц тела: остановка на фазе — настоящее решение")
    print()
    print("Основание")
    print(f"  кости найдены делом «{bones['source']}» за {bones['days']} дней")
    print()
    print("Повторяемая практика")
    print(f"  кругов: {carry['cycles']} · дней: {carry['days']} · "
          f"закалка {carry['stored']} из {carry['limit']}")
    print(f"  заплачено телом: {carry['bodyPaid']}")
    print(f"  {carry['stop']}")
    print()
    print("Граница награды")
    print("  запись на середине практики и продолжение из файла дали ту же "
          f"закалку ({carry['stored']}) и {carry['receipts']} квитанций кругов")
    print(f"  припасов на руках после практики: {carry['suppliesLeft']} · "
          "голодных дней нет")
    print()
    print("Готово: развитие выбирается и останавливается самим игроком.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
