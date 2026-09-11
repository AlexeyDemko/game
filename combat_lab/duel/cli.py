"""Поединок без окна: журнал, серия, матрица направлений.

    python -m combat_lab.duel.cli --left body --right blood
    python -m combat_lab.duel.cli --matrix
    python -m combat_lab.duel.cli --preview duel_preview.html
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

if str(Path(__file__).resolve().parents[2]) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from heavenly_flow.core.mecultivate.definitions import combat_forms as schools  # noqa: E402
from heavenly_flow.core.mecultivate.combat_resolver import duel, make_fighter  # noqa: E402

# По два имени на направление: иначе в зеркальном бою журнал читать невозможно.
NAMES = {
    "body": ("Боец I", "Боец II"),
    "qi": ("Боец I", "Боец II"),
    "blood": ("Боец I", "Боец II"),
}


def _name(school_id: str, side: int) -> str:
    return NAMES.get(school_id, (school_id, school_id))[side]


def _table(rows, headers) -> str:
    widths = [max(len(str(row[i])) for row in [headers] + rows) for i in range(len(headers))]
    out = ["  ".join(str(headers[i]).ljust(widths[i]) for i in range(len(headers))),
           "  ".join("-" * widths[i] for i in range(len(headers)))]
    for row in rows:
        out.append("  ".join(str(row[i]).ljust(widths[i]) for i in range(len(headers))))
    return "\n".join(out)


def _fight(left_id: str, right_id: str, seed: str) -> dict:
    left = make_fighter("left", _name(left_id, 0), left_id)
    right = make_fighter("right", _name(right_id, 1), right_id)
    return duel(left, right, seed)


def _series(left_id: str, right_id: str, seed: str, runs: int) -> dict:
    wins = {"left": 0, "right": 0, "": 0}
    exchanges = 0
    for index in range(runs):
        record = _fight(left_id, right_id, f"{seed}-{index:03d}")
        wins[record["winner"]] += 1
        exchanges += record["exchanges"]
    return {"left": wins["left"], "right": wins["right"], "draw": wins[""],
            "avgExchanges": round(exchanges / max(1, runs), 2)}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--left", default="body")
    parser.add_argument("--right", default="blood")
    parser.add_argument("--seed", default="lab")
    parser.add_argument("--batch", type=int, default=0)
    parser.add_argument("--matrix", action="store_true")
    parser.add_argument("--schools", action="store_true")
    parser.add_argument("--export", default="")
    parser.add_argument("--preview", default="")
    args = parser.parse_args()

    if args.schools:
        for definition in schools.SCHOOLS:
            print(f"\n{definition.name}  ·  ресурс: {definition.resource_name}")
            print(f"  {definition.line}")
            print(f"  тело {definition.hp} · дыхание {definition.breath} · "
                  f"скорость {definition.speed} · защита {definition.guard}")
            rows = []
            for move in schools.moves_of(definition.definition_id):
                rows.append([move.name, str(move.breath), str(move.resource),
                             str(move.power) + ("×" + str(move.hits) if move.hits > 1 else ""),
                             str(move.speed), str(move.cooldown), move.animation])
            print(_table(rows, ["приём", "дых", "ресурс", "урон", "скор", "откат", "анимация"]))
        return 0

    if args.matrix:
        runs = args.batch or 60
        print(f"Направление против направления: по {runs} поединков с каждой стороны.\n"
              f"«Перевес стороны» — расхождение результата после смены сторон;\n"
              f"автоматический gate требует меньше 30 пунктов.\n")
        ids = [row.definition_id for row in schools.SCHOOLS]
        rows = []
        for index, first in enumerate(ids):
            for second in ids[index:]:
                pair_seed = f"{args.seed}-{first}-{second}"
                direct = _series(first, second, pair_seed, runs)
                mirror = _series(second, first, pair_seed, runs)
                decided = (direct["left"] + direct["right"]
                           + mirror["left"] + mirror["right"])
                wins = direct["left"] + mirror["right"]
                draws = direct["draw"] + mirror["draw"]
                share = 100 * wins / max(1, decided)
                bias = abs(100 * direct["left"] / max(1, direct["left"] + direct["right"])
                           - 100 * mirror["right"] / max(1, mirror["left"] + mirror["right"]))
                exchanges = round((direct["avgExchanges"] + mirror["avgExchanges"]) / 2, 1)
                rows.append([schools.school(first).name, schools.school(second).name,
                             f"{share:.0f}%", f"{100 - share:.0f}%",
                             str(draws), f"{bias:.0f}", str(exchanges)])
        print(_table(rows, ["направление", "против", "побед", "поражений",
                            "ничьих", "перевес стороны", "обменов"]))
        return 0

    if args.preview:
        from combat_lab.duel.preview import build
        target = build(Path(args.preview), args.seed)
        print(f"страница поединка: {target}")
        print("откройте её в браузере — это тот же журнал, только покадрово")
        return 0

    if args.export:
        pairs = [("body", "blood"), ("qi", "body"), ("blood", "qi")]
        logs = [_fight(left, right, f"{args.seed}-{left}-{right}") for left, right in pairs]
        Path(args.export).write_text(json.dumps(logs, ensure_ascii=False, indent=1),
                                     encoding="utf-8")
        print(f"записано боёв: {len(logs)} → {args.export}")
        return 0

    if args.batch:
        result = _series(args.left, args.right, args.seed, args.batch)
        print(f"{args.left} против {args.right}: {args.batch} поединков")
        print(f"  победы слева {result['left']} · справа {result['right']} · "
              f"ничьи {result['draw']} · обменов в среднем {result['avgExchanges']}")
        return 0

    record = _fight(args.left, args.right, args.seed)
    print(f"{record['left']['name']} ({record['left']['school']}) против "
          f"{record['right']['name']} ({record['right']['school']})  ·  посев {record['seed']}\n")
    for event in record["events"]:
        if event["type"] in {"enter"}:
            continue
        mark = f"[{event['exchange']:>2}]"
        damage = f"  −{event['damage']}" if event.get("damage") else ""
        print(f"  {mark} {event['type']:<12} {event.get('text', '')}{damage}")
    print(f"\n{record['title']}  ·  обменов {record['exchanges']}")
    print(f"  {record['left']['name']}: {record['left']['hp']}/{record['left']['maxHp']}")
    print(f"  {record['right']['name']}: {record['right']['hp']}/{record['right']['maxHp']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
