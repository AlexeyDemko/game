"""Static audit of the Path of Ascension content graph.

Content bugs are cheap to make and expensive to find by playing: a bar that
points at a node that no longer exists, a counter nobody produces, a discovery
whose clue can never fire. This report catches all three before a save is ever
written.

    python -m tools.ascension_content_report
"""

from __future__ import annotations

import argparse

from core.ascension.activities import ACTIVITIES, CATEGORY_TABS
from core.ascension.discoveries import DISCOVERIES
from core.ascension.paths import PATHS
from core.ascension.resources import ATTRIBUTE_IDS, RESOURCE_IDS


# Counters whose sink is a system that has not shipped yet. Listed explicitly
# so a genuinely orphaned resource still fails the audit.
# Counters spent by systems rather than by another activity's cost line. They
# are listed here so a genuinely orphaned resource still fails the audit.
SYSTEM_SINKS = {
    "pills": "средство подготовки большого прорыва",
    "talismans": "средство подготовки большого прорыва",
    "fragments": "восстановление главной техники",
    "beast_blood": "средство подготовки большого прорыва",
}


def audit() -> list[str]:
    problems: list[str] = []
    activity_ids = {row.definition_id for row in ACTIVITIES}
    discovery_ids = {row.definition_id for row in DISCOVERIES}

    for definition in ACTIVITIES:
        if definition.category not in CATEGORY_TABS:
            problems.append(f"{definition.definition_id}: неизвестная категория {definition.category}")
        if not definition.effect:
            problems.append(f"{definition.definition_id}: нет описания эффекта")
        for target in definition.unlocks:
            if target not in activity_ids:
                problems.append(f"{definition.definition_id}: открывает несуществующий узел {target}")
        for path_id in definition.paths:
            if path_id not in PATHS:
                problems.append(f"{definition.definition_id}: ссылается на несуществующий путь {path_id}")
        for key in list(definition.gains) + list(definition.costs) + list(definition.requirements):
            if key not in RESOURCE_IDS and key not in ATTRIBUTE_IDS:
                problems.append(f"{definition.definition_id}: неизвестный ключ {key}")
        if definition.condition is not None:
            for referenced in definition.condition.referenced_ids():
                if referenced not in activity_ids | discovery_ids:
                    problems.append(f"{definition.definition_id}: условие ссылается на {referenced}")

    produced = {key for row in ACTIVITIES for key in row.gains if key in RESOURCE_IDS}
    consumed = {key for row in ACTIVITIES for key in row.costs if key in RESOURCE_IDS}
    consumed |= {"spirit_stones"}  # major breakthroughs always spend stones
    for key in produced - consumed:
        if key in SYSTEM_SINKS:
            continue
        problems.append(f"ресурс {key} производится, но нигде не расходуется")
    for key in consumed - produced - {"spirit_stones"}:
        problems.append(f"ресурс {key} расходуется, но не имеет источника")

    for definition in DISCOVERIES:
        for referenced in definition.rumor_condition.referenced_ids() | definition.understood_condition.referenced_ids():
            if referenced not in activity_ids | discovery_ids:
                problems.append(f"открытие {definition.definition_id}: условие ссылается на {referenced}")
        for target in definition.unlocks:
            if target not in activity_ids:
                problems.append(f"открытие {definition.definition_id}: открывает несуществующий узел {target}")
        if not definition.rumor_text or not definition.understood_text:
            problems.append(f"открытие {definition.definition_id}: нет текста слуха или объяснения")

    return problems


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--quiet", action="store_true")
    args = parser.parse_args()
    problems = audit()
    if not args.quiet:
        counts: dict[str, int] = {}
        for row in ACTIVITIES:
            counts[row.category] = counts.get(row.category, 0) + 1
        print("Путь Вознесения · аудит контента")
        print(f"  занятий: {len(ACTIVITIES)}  " + "  ".join(f"{key}={value}" for key, value in sorted(counts.items())))
        print(f"  открытий: {len(DISCOVERIES)}   путей: {len(PATHS)}")
        produced = sorted({key for row in ACTIVITIES for key in row.gains if key in RESOURCE_IDS})
        print(f"  ресурсы с источником: {', '.join(produced)}")
        pending = sorted(key for key in SYSTEM_SINKS if key in {row for r in ACTIVITIES for row in r.gains})
        if pending:
            print("  расходуются системами: " + ", ".join(f"{key} → {SYSTEM_SINKS[key]}" for key in pending))
    if problems:
        print("\nПроблемы:")
        for row in problems:
            print(f"  - {row}")
        return 1
    print("\nПроблем не найдено.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
