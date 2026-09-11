"""Три прорыва без Qt: безопасный, рискованный и заведомо сорванный.

    python -m tools.mecultivate_stage_report

Печатает подготовку, известный и фактический риск, исход и его цену. Отвечает
на вопрос DoD B3: может ли игрок объяснить подготовку до нажатия и причину —
после исхода. Код возврата 1, если после срыва заход оказался обнулён.
"""

from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from core.mecultivate import breakthroughs  # noqa: E402
from core.mecultivate.prototype_state import PrototypeState  # noqa: E402

SAFE = "safe"
RISKY = "risky"
DOOMED = "doomed"


def _clear(state: PrototypeState) -> None:
    state.dismiss_notice()
    state.set_paused(False)


def _hero(seed: str, flaw: str, vessel: str) -> PrototypeState:
    state = PrototypeState(seed=seed)
    _clear(state)
    state.choose_flaw(flaw)
    state.reveal_vessel(vessel)
    state.choose_vessel(vessel)
    return state


def _run(state: PrototypeState) -> None:
    guard = 0
    while state.breakthrough.attempt is not None and guard < 4000:
        if state.blocked_by_event():
            state.resolve_decision(breakthroughs.PHASE_CONTINUE)
        if state.paused:
            _clear(state)
        state.advance(1.0)
        guard += 1


def scenario(kind: str) -> tuple[PrototypeState, dict]:
    if kind == SAFE:
        state = _hero("b3-safe", "empty_qi_sea", "bones")
        state.supplies = 90
        state.build.loop.stored = 60.0
        aids = ("aid_supplies", "aid_rest")
    elif kind == RISKY:
        state = _hero("b3-risky", "devouring_blood", "blood")
        state.supplies = 60
        state.stoke_blood()
        aids = ("aid_rest",)
    else:
        state = _hero("b3-doomed", "empty_qi_sea", "bones")
        state.supplies = 5
        state.body = 55
        state.injury_days = 40.0
        aids = ()

    plan = breakthroughs.forecast(state, aids)
    unmet = [row["title"] for group in breakthroughs.readiness(state)
             for row in group["requirements"] if not row["met"]]
    day_before = state.day
    body_before = state.body
    state.begin_breakthrough(aids)
    _run(state)

    entry = state.breakthrough.history[-1] if state.breakthrough.history else {}
    return state, {
        "kind": kind,
        "stage": plan.get("stageName", ""),
        "aids": list(aids),
        "unmet": unmet,
        "knownRisk": plan.get("knownRisk", 0),
        "actualRisk": entry.get("actualRisk", 0),
        "result": entry.get("result", "—"),
        "daysSpent": int(state.day - day_before),
        "bodyLost": body_before - state.body,
        "retryAfter": int(max(0, state.breakthrough.ready_after_day - state.day)),
        "stageIndex": state.breakthrough.stage_index,
        "vessel": state.build.vessel_id,
    }


def main() -> int:
    print("MeCultivate · три прорыва (B3)\n")
    broken = False
    for kind in (SAFE, RISKY, DOOMED):
        state, row = scenario(kind)
        print(f"{kind}: ступень «{row['stage']}» на основании {row['vessel']}")
        print(f"  подготовка: {', '.join(row['aids']) or '—'}")
        print(f"  невыполненные требования: {', '.join(row['unmet']) or 'нет'}")
        print(f"  известный риск {int(row['knownRisk'] * 100)}%"
              f"  ·  фактический {int(row['actualRisk'] * 100)}%"
              f"  ·  исход: {row['result']}")
        print(f"  потрачено дней {row['daysSpent']}, тела {row['bodyLost']},"
              f" повтор через {row['retryAfter']} дн., ступень {row['stageIndex']}")
        print(f"  заход продолжается: {'да' if not state.expired else 'НЕТ'}"
              f"  ·  билд цел: {'да' if state.build.vessel_id else 'НЕТ'}")
        print()
        if state.expired or not state.build.vessel_id:
            broken = True
    return 1 if broken else 0


if __name__ == "__main__":
    raise SystemExit(main())
