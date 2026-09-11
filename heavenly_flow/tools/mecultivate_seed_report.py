"""Readable B4 report for the two curated assembled provinces."""

from __future__ import annotations

import argparse
import math

from core.mecultivate import prototype_rules as rules
from core.mecultivate.province import CURATED_SEEDS, assemble, validate_province


def _distance_profile(province) -> dict[str, int]:
    rows: dict[str, int] = {}
    for opportunity_id in ("ruined_monastery", "spirit_spring", "abandoned_kiln"):
        place = province.opportunity(opportunity_id)
        if place is None:
            continue
        rows[opportunity_id] = int(round(rules.estimate_travel_days(
            *province.start_position, place.x, place.y,
            roads=province.roads, terrain_areas=province.terrain_areas)))
    return rows


def route_similarity(first, second) -> float:
    a, b = _distance_profile(first), _distance_profile(second)
    common = sorted(set(a) & set(b))
    if not common:
        return 0.0
    differences = [abs(a[key] - b[key]) / max(1, a[key], b[key]) for key in common]
    return max(0.0, 1.0 - sum(differences) / len(differences))


def render(seed: str) -> tuple[str, bool]:
    province = assemble(seed)
    problems = validate_province(province)
    lines = [
        f"{seed} · layout {province.layout_id}",
        f"  chunks {len(province.chunks)} · roads {len(province.roads)} · "
        f"legacy plate refs {province.view()['textureBudgetKib']} KiB (runtime disabled)",
        "  " + " → ".join(row.definition.name for row in province.chunks),
        f"  start {province.start_position[0]:.3f}, {province.start_position[1]:.3f}",
        "  answer routes " + ", ".join(
            f"{key}≈{days}d" for key, days in _distance_profile(province).items()),
        f"  opportunities/chunk {len(province.opportunities) / len(province.chunks):.2f}",
        "  validation " + ("OK" if not problems else "; ".join(problems)),
    ]
    finite = all(math.isfinite(value) for value in _distance_profile(province).values())
    return "\n".join(lines), not problems and finite


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--seed", action="append", default=[])
    args = parser.parse_args(argv)
    seeds = tuple(args.seed) or CURATED_SEEDS
    print("MeCultivate · сборка провинции B4\n")
    ok = True
    provinces = []
    for seed in seeds:
        text, valid = render(seed)
        print(text + "\n")
        ok = ok and valid
        provinces.append(assemble(seed))
    if len(provinces) >= 2:
        similarity = route_similarity(provinces[0], provinces[1])
        print(f"сходство цен трёх ответов: {similarity:.2f} (1.00 = одинаково)")
        ok = ok and similarity < 0.95
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
