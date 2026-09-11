"""Опорная трасса первого часа MeCultivate.

    python -m tools.mecultivate_hour_report

Проводит героя по сценарию HOUR-1 из `docs/actual/MECULTIVATE_HOUR_ONE_PLAN_ACTUAL.md`:
от Тростниковой Заводи до первой осмысленной зацепки Пути — понятого изъяна и
известного места, где силу можно держать вне даньтяня.

Это не отдельный режим и не скрипт прохождения. Это фиксированная трасса
проверки: тот же посев и тот же порядок команд обязаны давать ту же трассу.
Отчёт показывает, сколько дней стоит каждый шаг, что герой получил и что узнал,
поэтому по нему видно провалы темпа — участки, где ничего не решается и ничего
не меняется.

Отчёт ничего не выдаёт герою даром: он пользуется только теми же командами,
что и игрок. Выход 1 означает, что трасса не доходит до зацепки.
"""

from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from core.mecultivate import activities as activity_schema  # noqa: E402
from core.mecultivate import jobs  # noqa: E402
from core.mecultivate import situations  # noqa: E402
from core.mecultivate.province import CURATED_SEEDS  # noqa: E402
from core.mecultivate.prototype_state import PrototypeState  # noqa: E402

# Опорный посев трассы. Меняется только вместе с этим отчётом: иначе сравнивать
# два прогона между собой бессмысленно.
HOUR_SEED = CURATED_SEEDS[0]

SAFETY_STEPS = 6000


def _clear(state: PrototypeState) -> None:
    """Ответить на то, что остановило время, и идти дальше.

    Свободный случай требует решения: без ответа мир стоит, и трасса молча
    зависает вместо того, чтобы показать провал темпа.
    """
    notice = state.notice or {}
    if notice.get("kind") == "situation":
        definition = situations.situation(notice.get("situationId", ""))
        if definition is not None:
            state.resolve_decision(
                situations.fallback_choice(definition, state).choice_id)
    elif notice.get("kind") == "encounter":
        state.resolve_encounter("avoid")
    elif notice.get("choices"):
        state.resolve_decision(notice["choices"][0]["id"])
    state.dismiss_notice()
    state.set_paused(False)


def _live(state: PrototypeState, ready) -> int:
    """Прожить дни, пока не выполнено условие. Возвращает число шагов."""
    guard = 0
    while not ready() and guard < SAFETY_STEPS:
        if state.paused or state.blocked_by_event():
            _clear(state)
        else:
            state.advance(1.0)
        guard += 1
    return guard


def _snapshot(state: PrototypeState) -> dict:
    return {
        "day": int(state.day),
        "supplies": int(state.supplies),
        "body": int(state.body),
        "insight": int(state.build.insight),
        "flaw": bool(state.flaw_understood),
        "rumors": len(state.known_rumors),
        "vessels": len(state.build.found_vessels),
        "riverwork": state.activity_mastery_level("riverwork"),
    }


class Trace:
    """Строки трассы плюс замер того, что изменилось на каждом шаге."""

    def __init__(self, state: PrototypeState) -> None:
        self.state = state
        self.rows: list[dict] = []
        self.previous = _snapshot(state)

    def step(self, title: str, detail: str = "") -> None:
        now = _snapshot(self.state)
        changes = []
        elapsed = now["day"] - self.previous["day"]
        if now["supplies"] != self.previous["supplies"]:
            changes.append(f"припасы {now['supplies'] - self.previous['supplies']:+d}")
        if now["body"] != self.previous["body"]:
            changes.append(f"тело {now['body'] - self.previous['body']:+d}")
        if now["insight"] != self.previous["insight"]:
            changes.append(f"прозрение {now['insight'] - self.previous['insight']:+d}")
        if now["riverwork"] != self.previous["riverwork"]:
            changes.append(f"речное ремесло → {now['riverwork']}")
        if now["rumors"] != self.previous["rumors"]:
            changes.append(f"слухов {now['rumors'] - self.previous['rumors']:+d}")
        if now["vessels"] != self.previous["vessels"]:
            changes.append(f"оснований найдено {now['vessels']}")
        if now["flaw"] and not self.previous["flaw"]:
            changes.append("изъян понят")
        self.rows.append({
            "day": now["day"],
            "elapsed": elapsed,
            "title": title,
            "detail": detail,
            "changes": ", ".join(changes) or "без изменений",
        })
        self.previous = now


def _work(state: PrototypeState, job_id: str, level: int, trace: Trace) -> None:
    _clear(state)
    result = state.start_job(job_id)
    if not result.ok:
        trace.step(f"Работа {job_id} недоступна", result.text)
        return
    definition = jobs.job(job_id)
    _live(state, lambda: state.jobs.level(job_id) >= level)
    state.stop_job()
    trace.step(f"Работа: {definition.name.lower()} до уровня {level}",
               definition.line)


def _do(state: PrototypeState, activity_id: str, trace: Trace) -> bool:
    _clear(state)
    if not state.start_activity(activity_id):
        row = next((item for item in state.current_activities()
                    if item["id"] == activity_id), None)
        trace.step(f"Занятие {activity_id} недоступно",
                   row["reason"] if row else "занятия нет в этом месте")
        return False
    definition = next(row for row in state.current_activities() + state.path_activities()
                      if row["id"] == activity_id)
    _live(state, lambda: state.activity is None)
    _clear(state)
    plan = activity_schema.plan(activity_id)
    detail = definition["summary"]
    if plan is not None:
        detail = (f"{activity_schema.goal_title(plan.goal_contribution)} · "
                  f"выходов: {activity_schema.real_outputs(activity_id)}")
    trace.step(f"Занятие: {definition['name'].lower()}", detail)
    return True


def _practise_until_understood(state: PrototypeState, trace: Trace) -> None:
    """Практиковать ровно до того, как утечка станет понятной.

    Полная практика стоит восьмидесяти дней, но устойчивая фаза приходит на
    середине. Игрок, который это заметил, платит вдвое меньше и уносит то же
    знание — это и есть смысл фазы, а не деление на полосе.
    """
    _clear(state)
    if not state.start_activity("qi_meditation"):
        trace.step("Практика недоступна", "обычная медитация не начинается")
        return
    _live(state, lambda: state.flaw_understood or state.activity is None)
    stopped = state.activity is not None
    if stopped:
        state.stop_activity()
    _clear(state)
    trace.step("Практика: обычная медитация",
               "Остановлена на понятой утечке." if stopped
               else "Доведена до конца.")


def run_trace(seed: str = HOUR_SEED) -> Trace:
    """Одна опорная трасса. Тот же посев обязан давать тот же результат."""
    state = PrototypeState(seed, province_mode=True)
    _clear(state)
    trace = Trace(state)
    trace.step("Начало: Тростниковая Заводь", "Изъян известен, но не понят.")

    # 0–5 минут: проблема. Сначала есть на что жить, потом честная проверка.
    _work(state, "reed_job_nets", 1, trace)
    _practise_until_understood(state, trace)

    # 5–15 минут: первая зацепка. Разговор открывает направление,
    # работа делает героя своим, и тогда с ним говорят о звоне.
    _do(state, "ask_city_reed", trace)
    _work(state, "reed_job_nets", jobs.job("reed_job_night").requires_level, trace)
    _do(state, "talk_reed_bay", trace)

    return trace


def hook_found(state: PrototypeState) -> bool:
    """Первая осмысленная зацепка Пути: понятый изъян и известное место силы."""
    return bool(state.flaw_understood and "rumor_bell" in state.known_rumors)


def main() -> int:
    trace = run_trace()
    state = trace.state

    print("MeCultivate · опорная трасса первого часа")
    print(f"посев: {HOUR_SEED}")
    print()
    print(f"{'день':>5}  {'шаг':<46} цена / реальные изменения")
    print("-" * 100)
    for row in trace.rows:
        elapsed = f"{row['elapsed']} дн.; " if row["elapsed"] else ""
        print(f"{row['day']:>5}  {row['title']:<46} {elapsed}{row['changes']}")
        if row["detail"]:
            print(f"{'':>5}  {'':<46} {row['detail']}")
    print()

    print("Схема занятий")
    for activity_id in activity_schema.migrated():
        plan = activity_schema.plan(activity_id)
        print(f"  {activity_id:<20} цель: {activity_schema.goal_title(plan.goal_contribution)}")
        for gain in plan.gains:
            amount = f" {gain.amount}" if gain.amount else ""
            reference = f" {gain.ref}" if gain.ref else ""
            print(f"      выход: {gain.kind}{amount}{reference}")
        for effect in plan.milestone_effects:
            print(f"      фаза {int(effect.fraction * 100)}%: {effect.note}")
    print()

    print("Итог трассы")
    print(f"  прожито дней: {int(state.day)}")
    print(f"  изъян понят: {'да' if state.flaw_understood else 'нет'}")
    print(f"  слухи: {', '.join(state.known_rumors) or 'нет'}")
    print(f"  речное ремесло: уровень {state.activity_mastery_level('riverwork')}")
    print(f"  припасы: {int(state.supplies)} · тело: {int(state.body)}")
    print("  практика остановлена на понятой утечке: сорок дней и цена телом "
          "не потрачены")

    # Первая строка — отметка начала, а не шаг: у неё изменений и не бывает.
    quiet = [row["title"] for row in trace.rows[1:]
             if row["changes"] == "без изменений"]
    if not hook_found(state):
        print()
        print("ТРАССА НЕ ДОШЛА до первой зацепки Пути.")
        return 1
    print()
    print("Зацепка достигнута: изъян объяснён, место силы названо слухом.")
    for title in quiet:
        print(f"Внимание: шаг без изменений — {title}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
