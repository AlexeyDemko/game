"""Headless report for the MeCultivate prototype.

Two jobs, both aimed at deciding whether the loop works:

    python -m tools.mecultivate_prototype_report --play     # прогнать сценарий и записать прогон
    python -m tools.mecultivate_prototype_report            # прочитать записанные прогоны

`--play` walks one of two valid routes without Qt. There is deliberately no
single intended chain: the report compares a bell route with an iron-grove
route through the same free map.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from core.mecultivate import prototype_content as content  # noqa: E402
from core.mecultivate.prototype_state import PrototypeState  # noqa: E402

DEFAULT_DIR = PROJECT_ROOT / ".artifacts" / "mecultivate"
STEP_SECONDS = 1.0
SAFETY_DAYS = 1200


def _run_until(state: PrototypeState, predicate, limit_days: float = SAFETY_DAYS) -> None:
    """Time passes the way a player spends it: read the card, close it, continue."""
    while not predicate() and state.day < limit_days and not state.ending:
        if state.blocked_by_event():
            return
        if state.paused:
            state.dismiss_notice()
            state.set_paused(False)
        state.advance(STEP_SECONDS)


def _travel(state: PrototypeState, x: float, y: float) -> None:
    state.dismiss_notice()
    state.set_paused(False)
    state.set_destination(x, y)
    _run_until(state, lambda: not state.moving)


def _do(state: PrototypeState, activity_id: str) -> None:
    state.dismiss_notice()
    state.set_paused(False)
    if not state.start_activity(activity_id):
        print(f"  ! занятие {activity_id} недоступно на {int(state.day)}-й день")
        return
    _run_until(state, lambda: state.activity is None)


def play(seed: str, encounter_choice: str = "fight", route: str = "bell") -> PrototypeState:
    """One valid route, start to finish."""
    state = PrototypeState(seed=seed)
    state.dismiss_notice()
    state.set_paused(False)

    if route == "bell":
        _do(state, "talk_reed_bay")
        _travel(state, 0.500, 0.580)
        _travel(state, 0.432, 0.455)
        if state.blocked_by_event():
            state.resolve_encounter(encounter_choice)
        _travel(state, 0.330, 0.252)
        _travel(state, 0.262, 0.244)
        _travel(state, 0.212, 0.186)
        _do(state, "qi_meditation")
        _do(state, "bell_trial")
    elif route == "grove":
        _travel(state, 0.500, 0.580)
        _travel(state, 0.610, 0.482)
        _do(state, "talk_ford")
        _travel(state, 0.744, 0.330)
        _travel(state, 0.790, 0.268)
        _travel(state, 0.812, 0.228)
        _do(state, "qi_meditation")
        _do(state, "iron_bark_trial")
    else:
        raise ValueError(f"Unknown route: {route}")
    if not state.ending:
        _run_until(state, lambda: bool(state.ending))
    return state


def report(payload: dict) -> str:
    lines = [
        f"seed {payload['seed']}  ·  {payload['endingLabel'] or payload['ending'] or 'не закончено'}",
        f"игровых дней: {payload['gameDays']}  ·  реальных секунд: {payload['realSeconds']}"
        f"  ·  осталось срока: {payload['remainingDays']} д.",
        f"доли времени — путь {payload['shareMoving']}  занятие {payload['shareActivity']}"
        f"  пауза {payload['sharePaused']}",
        f"маршрутов задано {payload['routesSet']}, изменено на ходу {payload['routesChanged']}",
        f"самый длинный участок без новой информации: {payload['longestQuietDays']} дн."
        + ("  ← больше 45" if payload["longestQuietDays"] > 45 else ""),
        f"первый слух: {payload['firstRumor'] or '—'} (день {payload['firstRumorDay']})",
        f"разговоры: {', '.join(payload['talks']) or '—'}",
        f"монастырь: {payload['monasterySource'] or 'не найден'}"
        f"  ·  след: {'найден' if payload['clueFound'] else 'нет'}",
        f"встреча: {payload['encounterChoice'] or '—'}  ·  бой: {payload['combatResult'] or '—'}",
        f"обычная медитация: {payload['meditationAttempts']} попыт.  ·  телесный ответ: "
        f"{'да' if payload['bodyAnswer'] else 'нет'}",
        f"источник: {'взят' if payload['springReserve'] else 'нет'}"
        f"  ·  изменений мира известно: {len(payload['worldChanges'])}"
        f"  ·  мул: {'да' if payload['mount'] else 'нет'}",
        f"возможностей найдено: {payload['discoveredOpportunities']}"
        f"  ·  исчерпано: {payload['resolvedOpportunities']}",
        "",
        "личный итог:",
    ]
    lines += [f"  {row}" for row in payload["summary"]]
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--play", action="store_true", help="прогнать сценарий и записать прогон")
    parser.add_argument("--seed", default="mecultivate-report")
    parser.add_argument("--choice", default="fight", choices=[row["id"] for row in content.ENCOUNTER_CHOICES])
    parser.add_argument("--route", default="bell", choices=("bell", "grove"))
    parser.add_argument("--path", default=str(DEFAULT_DIR), help="папка с прогонами")
    args = parser.parse_args()

    target = Path(args.path)
    if not target.is_absolute():
        target = PROJECT_ROOT / target

    print("MeCultivate · отчёт прототипа")
    if args.play:
        state = play(args.seed, args.choice, args.route)
        payload = state.telemetry()
        target.mkdir(parents=True, exist_ok=True)
        path = target / f"{args.seed}-{payload['gameDays']}.json"
        path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"\n{report(payload)}\n\nзаписано: {path.relative_to(PROJECT_ROOT)}")
        return 0 if payload["ending"] else 1

    runs = sorted(target.glob("*.json"), key=lambda row: row.stat().st_mtime, reverse=True)
    if not runs:
        print(f"  прогонов нет в {target}. Запусти с --play или пройди демо в игре.")
        return 1
    for path in runs[:5]:
        payload = json.loads(path.read_text(encoding="utf-8"))
        print(f"\n— {path.name}\n{report(payload)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
