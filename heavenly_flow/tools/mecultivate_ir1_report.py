"""IR1: запись движения полосы, а не один снимок.

План требует передать «короткую запись движения». Пикселей эта среда не даёт —
Qt здесь не запускается, — но всё, что рисовальщик получает и обязан показать
буквально, есть в проекции: доля круга, ключ фазы и пауза. Отчёт печатает эти
кадры подряд на трёх скоростях и на границах круга, паузы и загрузки.

Читать так: `progress` обязана расти внутри одной фазы и падать только вместе
со сменой ключа. Падение доли без смены ключа — это и есть тот откат с полного
до нуля, из-за которого казалось, что сделанное отняли.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from core.mecultivate import savegame  # noqa: E402
from core.mecultivate.prototype_state import PrototypeState  # noqa: E402

SEED = "mecultivate-static-lowland"
PRACTICE = "body_conditioning"
BAR_WIDTH = 28


def _clear(state) -> None:
    state.dismiss_notice()
    state.set_paused(False)


def _start(scale: float = 1.0) -> PrototypeState:
    state = PrototypeState(seed=SEED, upkeep_per_day=0.0)
    _clear(state)
    state.set_time_scale(scale)
    if not state.start_activity(PRACTICE):
        raise RuntimeError("практика недоступна на старте")
    return state


def _bar(progress: float) -> str:
    filled = int(round(max(0.0, min(1.0, progress)) * BAR_WIDTH))
    return "█" * filled + "·" * (BAR_WIDTH - filled)


def _frame(state) -> dict:
    action = state.active_action_view()
    return {
        "day": round(float(state.day), 3),
        "progress": round(float(action.get("progress", 0.0)), 4),
        "phase": action.get("phaseKey", ""),
        "paused": bool(action.get("paused", False)),
        "name": action.get("name", "—"),
    }


def _record(state, steps: int, seconds: float = 1.0,
            resume: bool = True) -> list[dict]:
    """Кадры подряд. ``resume=False`` — не снимать паузу: так и проверяется,
    что на паузе полоса действительно стоит."""
    rows = [_frame(state)]
    for _ in range(steps):
        if resume and (state.paused or state.blocked_by_event()):
            _clear(state)
        state.advance(seconds)
        rows.append(_frame(state))
    return rows


def _print(title: str, rows: list[dict]) -> None:
    print(title)
    previous = ""
    for row in rows:
        mark = " " if row["phase"] == previous or not previous else "·круг"
        pause = " пауза" if row["paused"] else ""
        print(f"  день {row['day']:6.2f}  {_bar(row['progress'])} "
              f"{row['progress']:5.2f} {mark:5}{pause}")
        previous = row["phase"]
    print()


def _violations(rows: list[dict]) -> list[str]:
    """Единственное настоящее правило: доля не падает внутри одной фазы."""
    problems = []
    for before, after in zip(rows, rows[1:]):
        if after["phase"] == before["phase"] and after["progress"] < before["progress"] - 1e-9:
            problems.append(
                f"день {after['day']}: {before['progress']} → {after['progress']} "
                f"внутри одной фазы {after['phase']}")
        if after["progress"] > 1.0 + 1e-9 or after["progress"] < -1e-9:
            problems.append(f"день {after['day']}: доля вне полосы")
    return problems


def main() -> int:
    problems: list[str] = []

    plain = _start(1.0)
    rows = _record(plain, 13)
    _print("×1 · три круга подряд: заливка растёт, круг меняет фазу", rows)
    problems += _violations(rows)

    paused = _start(1.0)
    _record(paused, 2)
    paused.set_paused(True)
    frozen = _record(paused, 4, resume=False)
    _print("×1 · пауза: движение прекращается полностью", frozen)
    problems += _violations(frozen)
    if len({row["progress"] for row in frozen}) != 1:
        problems.append("на паузе доля изменилась")

    fast = _start(10.0)
    quick = _record(fast, 3)
    _print("×10 · промежуточный круг можно не показать, но не выдумать", quick)
    problems += _violations(quick)

    live = _start(1.0)
    _record(live, 2)
    payload = json.loads(json.dumps(savegame.encode_state(live),
                                    ensure_ascii=False))
    restored = savegame.decode_state(payload)
    before, after = _frame(live), _frame(restored)
    print("сохранение и загрузка на середине круга")
    print(f"  живой мир : {_bar(before['progress'])} {before['progress']:.2f} "
          f"{before['phase']}")
    print(f"  из файла  : {_bar(after['progress'])} {after['progress']:.2f} "
          f"{after['phase']}")
    print(f"  пауза после загрузки: {after['paused']}")
    print()
    if before["phase"] != after["phase"] or before["progress"] != after["progress"]:
        problems.append("после загрузки полоса встала в другое место")
    if not after["paused"]:
        problems.append("загруженный мир не на паузе")

    if problems:
        print("НАРУШЕНИЯ:")
        for row in problems:
            print(f"  · {row}")
        return 1
    print("Движение честное: доля растёт внутри фазы, падает только со сменой "
          "круга, стоит на паузе и переживает загрузку.")
    print("Толщина трека этой средой не измеряется: Qt не запускается. "
          "Пиксельная проверка — на живом прогоне.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
