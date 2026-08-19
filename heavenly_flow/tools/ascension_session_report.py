"""Read one local telemetry file and answer the only question that matters.

The design document promises the player a new possibility every 15–25 minutes.
That is a measurement, not an opinion, and this report is where it is taken.

    python -m tools.ascension_session_report
    python -m tools.ascension_session_report --path .artifacts/ascension-telemetry.jsonl

Nothing here touches the network. The file is written locally by the game and
can be deleted at any time.
"""

from __future__ import annotations

import argparse
import statistics
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from core.ascension.telemetry import DECISION_KINDS, read  # noqa: E402

STATE_TITLES = {
    "running": "выполнение",
    "blocked": "блокировка",
    "idle": "простой",
    "paused": "пауза",
    "dead": "ожидание перерождения",
}

DECISION_TITLES = {
    "activity": "занятие", "path": "путь основания", "breakthrough": "прорыв",
    "aid": "средство подготовки", "technique": "восстановление техники",
    "rebirth": "перерождение", "legacy": "наследие", "origin": "происхождение",
    "memory": "воспоминание", "devour": "пустая пилюля",
}


def default_path() -> Path:
    try:
        from PySide6.QtCore import QStandardPaths
        root = Path(QStandardPaths.writableLocation(QStandardPaths.AppDataLocation))
        return root / "ascension-telemetry.jsonl"
    except Exception:
        return PROJECT_ROOT / ".artifacts" / "ascension-telemetry.jsonl"


def duration(seconds: float) -> str:
    seconds = max(0, int(round(seconds)))
    hours, rest = divmod(seconds, 3600)
    minutes, secs = divmod(rest, 60)
    if hours:
        return f"{hours} ч {minutes:02d} мин"
    if minutes:
        return f"{minutes} мин {secs:02d} с"
    return f"{secs} с"


def summarise(rows: list[dict]) -> dict:
    spans: dict[str, float] = {}
    by_activity: dict[str, float] = {}
    decisions: list[dict] = []
    realms: list[dict] = []
    deaths: list[dict] = []
    technique: dict | None = None
    sessions = 0
    last = 0.0

    for row in rows:
        kind = row.get("kind", "")
        last = max(last, float(row.get("at", 0.0)))
        if kind == "session_start":
            sessions += 1
        elif kind == "spans":
            for span in row.get("spans", []):
                state = span.get("state", "")
                value = float(span.get("seconds", 0.0))
                spans[state] = spans.get(state, 0.0) + value
                if state in ("running", "blocked") and span.get("activity"):
                    by_activity[span["activity"]] = by_activity.get(span["activity"], 0.0) + value
        elif kind == "realm_reached":
            realms.append(row)
        elif kind == "death":
            deaths.append(row)
        elif kind == "technique" and technique is None:
            technique = row
        if row.get("decision") and kind in DECISION_KINDS:
            decisions.append(row)

    gaps = []
    for previous, current in zip(decisions, decisions[1:]):
        gaps.append((float(current["at"]) - float(previous["at"]), previous, current))
    return {
        "sessions": sessions, "total": last, "spans": spans, "by_activity": by_activity,
        "decisions": decisions, "gaps": gaps, "realms": realms, "deaths": deaths,
        "technique": technique,
    }


def report(path: Path) -> int:
    rows = read(path)
    if not rows:
        print(f"Телеметрия не найдена или пуста: {path}")
        print("Сыграйте сессию — файл создаётся рядом с сохранением автоматически.")
        return 1

    data = summarise(rows)
    total_spans = sum(data["spans"].values()) or 1.0
    print("Путь Вознесения · отчёт по сессии")
    print(f"  файл: {path}")
    print(f"  запусков в файле: {data['sessions']}   суммарно: {duration(data['total'])}")

    print("\nКуда ушло время")
    for state, value in sorted(data["spans"].items(), key=lambda row: -row[1]):
        share = value / total_spans * 100
        print(f"  {STATE_TITLES.get(state, state):<22} {duration(value):>12}   {share:4.1f}%")

    decisions = data["decisions"]
    print(f"\nРешения: {len(decisions)}")
    if data["gaps"]:
        values = [row[0] for row in data["gaps"]]
        longest = max(data["gaps"], key=lambda row: row[0])
        over = [row for row in data["gaps"] if row[0] > 15 * 60]
        print(f"  медианный интервал: {duration(statistics.median(values))}")
        print(f"  средний интервал:   {duration(statistics.fmean(values))}")
        print(f"  самый длинный:      {duration(longest[0])}"
              f"  ({DECISION_TITLES.get(longest[1]['kind'], longest[1]['kind'])}"
              f" → {DECISION_TITLES.get(longest[2]['kind'], longest[2]['kind'])})")
        print(f"  промежутков дольше 15 минут: {len(over)}")
        if over:
            print("  ← это и есть места, где игроку нечего было решать")

    if data["realms"]:
        print("\nЦарства")
        for row in data["realms"]:
            print(f"  {row.get('name', '?'):<24} на {duration(row.get('at', 0))} сессии"
                  f"   жизнь {row.get('life', '?')}, возраст {row.get('age', '?')}")

    if data["by_activity"]:
        print("\nЗанятия по времени")
        ranked = sorted(data["by_activity"].items(), key=lambda row: -row[1])[:6]
        for activity_id, value in ranked:
            print(f"  {activity_id:<26} {duration(value):>12}   {value / total_spans * 100:4.1f}%")

    if data["technique"]:
        row = data["technique"]
        print(f"\nГлавная техника впервые восстановлена: {row.get('id')}"
              f"   жизнь {row.get('life', '?')}, возраст {row.get('age', '?')},"
              f" на {duration(row.get('at', 0))} сессии")
    else:
        print("\nГлавная техника ни разу не восстановлена за эту сессию.")

    if data["deaths"]:
        print("\nСмерти")
        for row in data["deaths"]:
            print(f"  жизнь {row.get('life', '?')}: возраст {row.get('age', '?')},"
                  f" царство {row.get('realm', '?')} — {row.get('cause', '')}")

    blocked = data["spans"].get("blocked", 0.0)
    print("\nПроверка обещаний плана")
    print(f"  «новая возможность каждые 15–25 минут»: "
          f"{'нарушено ' + str(len([row for row in data['gaps'] if row[0] > 15 * 60])) + ' раз' if any(row[0] > 15 * 60 for row in data['gaps']) else 'держится'}")
    print(f"  доля времени в блокировке: {blocked / total_spans * 100:.1f}% "
          f"({'приемлемо' if blocked / total_spans < .12 else 'слишком много'})")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--path", help="путь к файлу телеметрии")
    args = parser.parse_args()
    return report(Path(args.path) if args.path else default_path())


if __name__ == "__main__":
    raise SystemExit(main())
