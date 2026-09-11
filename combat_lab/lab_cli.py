"""Стенд боя без Qt: один бой, серия и матрица.

    python -m combat_lab.lab_cli --vessel bones --stance aggressive
    python -m combat_lab.lab_cli --batch 60
    python -m combat_lab.lab_cli --matrix

Нужен, чтобы боевые числа можно было смотреть там, где PySide6 нет, и чтобы
у стенда была проверяемая головная часть до всякого интерфейса.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

if str(Path(__file__).resolve().parents[1]) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from combat_lab.lab_core import (  # noqa: E402
    EnemySetup, HeroSetup, Plan, batch, enemies, fight, known_techniques,
    objectives, preparation, stances,
)

RESULT_TITLES = {"victory": "победа", "retreat": "отход",
                 "defeat": "поражение", "draw": "ничья"}


def _table(rows: list[list[str]], headers: list[str]) -> str:
    widths = [max(len(str(row[i])) for row in [headers] + rows) for i in range(len(headers))]
    out = ["  ".join(str(headers[i]).ljust(widths[i]) for i in range(len(headers))),
           "  ".join("-" * widths[i] for i in range(len(headers)))]
    for row in rows:
        out.append("  ".join(str(row[i]).ljust(widths[i]) for i in range(len(headers))))
    return "\n".join(out)


def _setup(args) -> HeroSetup:
    return HeroSetup(
        vessel_id=args.vessel, body=args.body, body_tempering=args.tempering,
        supplies=args.supplies, injured=args.injured, stored=args.stored,
        scars=args.scars, technique_ids=tuple(args.technique or ()),
    )


def _print_replay(record: dict) -> None:
    print(f"\n{record['objectiveName']} · {record['stanceName']} · посев {record['seed']}")
    print(f"против: {record['enemyName']} — {record['enemyNote']}")
    if record["preparedTechniqueIds"]:
        print("подготовлено: " + ", ".join(record["preparedTechniqueIds"]))
    if record["spendNote"]:
        print(f"расход основания: {record['spendNote']}")
    print()
    for event in record["events"]:
        mark = f"[{event['exchange']:>2}]" if event["exchange"] else "[ 0]"
        damage = f"  −{event['damage']}" if event["damage"] else ""
        print(f"  {mark} {event['type']:<18} {event['text']}{damage}")
    print(f"\nисход: {RESULT_TITLES.get(record['result'], record['result'])} "
          f"· {record['resultTitle']} · обменов {record['turns']}")
    print(f"тело: {record['heroHp']}/{record['heroMaxHp']}  "
          f"противник: {record['enemyHp']}/{record['enemyMaxHp']}")


def _print_batch(summary, title: str) -> None:
    data = summary.as_dict()
    parts = " · ".join(f"{RESULT_TITLES.get(key, key)} {value}"
                       for key, value in data["results"].items())
    print(f"{title}: {data['runs']} боёв → {parts}")
    print(f"    обменов в среднем {data['avgTurns']} · "
          f"твоего тела осталось {int(data['avgHeroHpShare'] * 100)}% · "
          f"чужого {int(data['avgEnemyHpShare'] * 100)}%")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--vessel", default="bones", choices=("dantian", "bones", "blood"))
    parser.add_argument("--body", type=int, default=70)
    parser.add_argument("--tempering", type=int, default=0)
    parser.add_argument("--supplies", type=int, default=40)
    parser.add_argument("--injured", action="store_true")
    parser.add_argument("--stored", type=float, default=0.0)
    parser.add_argument("--scars", type=int, default=0)
    parser.add_argument("--technique", action="append")
    parser.add_argument("--enemy", default="road_bandits")
    parser.add_argument("--stance", default="balanced")
    parser.add_argument("--objective", default="defeat")
    parser.add_argument("--seed", default="lab")
    parser.add_argument("--batch", type=int, default=0)
    parser.add_argument("--matrix", action="store_true")
    parser.add_argument("--list", action="store_true")
    args = parser.parse_args()

    if args.list:
        print("Основания и их техники\n")
        for vessel_id in ("dantian", "bones", "blood"):
            print(f"  {vessel_id}")
            for row in known_techniques(vessel_id):
                mark = "бой" if row["combat"] else "—"
                print(f"    {row['id']:<16} {row['name']:<20} {mark:<4} {row['condition']}")
        print("\nСтойки")
        print(_table([[r["id"], r["name"], f"{r['attack']:+d}", f"{r['defense']:+d}",
                       f"{r['speed']:+d}", f"{r['retreatBelow']:.2f}"]
                      for r in stances()],
                     ["id", "название", "удар", "защита", "скорость", "отход ниже"]))
        print("\nЦели")
        print(_table([[r["id"], r["name"], f"{r['enemyYieldsBelow']:.2f}", str(r["supplies"])]
                      for r in objectives()],
                     ["id", "название", "противник уступает ниже", "припасов"]))
        print("\nПротивники")
        print(_table([[r["id"], r["name"], str(r["stage"]), str(r["stats"]["hp"]),
                       str(r["stats"]["attack"]), str(r["stats"]["defense"]),
                       str(r["stats"]["speed"])]
                      for r in enemies()],
                     ["id", "имя", "ступень", "тело", "удар", "защита", "скорость"]))
        return 0

    setup = _setup(args)
    enemy = EnemySetup(preset_id=args.enemy)

    if args.matrix:
        print("Матрица: основание × стойка, по 40 боёв на клетку\n")
        rows = []
        for vessel_id in ("dantian", "bones", "blood"):
            base = HeroSetup(vessel_id=vessel_id, body=args.body,
                             body_tempering=args.tempering, supplies=args.supplies,
                             stored=60.0 if vessel_id != "bones" else 40.0,
                             scars=2 if vessel_id == "bones" else 0)
            for stance_id in ("cautious", "balanced", "aggressive"):
                summary = batch(base, enemy, Plan(stance_id, "defeat", ()),
                                f"{args.seed}-{vessel_id}-{stance_id}", 40)
                data = summary.as_dict()
                rows.append([
                    vessel_id, stance_id,
                    str(data["results"].get("victory", 0)),
                    str(data["results"].get("retreat", 0)),
                    str(data["results"].get("defeat", 0)),
                    str(data["avgTurns"]),
                    f"{int(data['avgHeroHpShare'] * 100)}%",
                ])
        print(_table(rows, ["основание", "стойка", "победы", "отходы", "поражения",
                            "обменов", "тела осталось"]))
        return 0

    view = preparation(setup)
    print("Подготовка")
    print(f"  {view['vesselResource']}: {view['stored']} · рубцов {view['scars']}")
    print(f"  {view['resourceCommitment']}")
    for row in view["techniques"]:
        mark = "готова" if row["available"] else f"нельзя: {row['reason']}"
        print(f"  {row['id']:<16} {row['name']:<18} {row['role']:<12} {mark}")

    if args.batch:
        print()
        summary = batch(setup, enemy, Plan(args.stance, args.objective,
                                           tuple(args.technique or ())),
                        args.seed, args.batch)
        _print_batch(summary, f"{args.vessel} · {args.stance} · {args.objective}")
        return 0

    record = fight(setup, enemy, Plan(args.stance, args.objective,
                                      tuple(args.technique or ())), args.seed)
    _print_replay(record)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
