"""Seeded build comparison, with both table sides; no Qt or game state."""

import argparse
from collections import Counter
from itertools import combinations
import json
from pathlib import Path

from heavenly_flow.core.mecultivate.combat_resolver import duel, make_fighter
from combat_lab.duel.setup import Side


def compare(runs: int = 40) -> dict:
    if runs < 1:
        raise ValueError("runs must be positive")
    builds = {}
    for school in ("body", "qi", "blood"):
        for preset in ("original", "pressure", "defense"):
            side = Side.fresh(school)
            side.preset(preset)
            builds[f"{school}/{preset}"] = side
    pairs = []
    events, moves = Counter(), Counter()
    for first, second in combinations(builds, 2):
        result = dict(first=first, second=second, wins=0, losses=0, draws=0,
                      firstOnLeft=0, firstOnRight=0, exchanges=0)
        for reverse in (False, True):
            for index in range(runs):
                # The same seed in reversed orientation isolates table-side bias.
                a, b = (builds[second], builds[first]) if reverse else (builds[first], builds[second])
                record = duel(make_fighter("left", "Л", a.school_id, a.loadout()),
                              make_fighter("right", "П", b.school_id, b.loadout()),
                              f"combos-{first}-{second}-{index:03d}")
                mine = "right" if reverse else "left"
                outcome = "draws" if not record["winner"] else "wins" if record["winner"] == mine else "losses"
                result[outcome] += 1
                if outcome == "wins":
                    result["firstOnRight" if reverse else "firstOnLeft"] += 1
                result["exchanges"] += record["exchanges"]
                for event in record["events"]:
                    events[event["type"]] += 1
                    if event["type"] == "move_start":
                        moves[event["moveId"]] += 1
                    for side in ("left", "right"):
                        if event[side + "Breath"] < 0 or event[side + "Resource"] < 0:
                            raise AssertionError("negative combat resource")
                if record["exchanges"] > 20:
                    raise AssertionError("unbounded fight")
        result["winPercent"] = round(100 * result["wins"] / (2 * runs), 1)
        result["meanExchanges"] = round(result.pop("exchanges") / (2 * runs), 1)
        pairs.append(result)
    return dict(schemaVersion=1, runsPerSide=runs, fights=len(pairs) * 2 * runs,
                builds={key: list(side.loadout()) for key, side in builds.items()},
                pairs=pairs, events=dict(sorted(events.items())), moves=dict(sorted(moves.items())))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--runs", type=int, default=40)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    report = compare(args.runs)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Fights: {report['fights']}; wins are for the first build, both sides combined")
    for pair in report["pairs"]:
        print(f"{pair['first']:16} / {pair['second']:16}  {pair['winPercent']:5.1f}%  "
              f"draws {pair['draws']}  exchanges {pair['meanExchanges']}")
    print("New moves:", {key: report["moves"].get(key, 0) for key in
                         ("triple_fist", "sword_fan", "spirit_bell", "block", "dodge")})


if __name__ == "__main__":
    main()
