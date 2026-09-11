"""Inventory and mechanical checks for player-facing MeCultivate text.

Run from ``heavenly_flow``::

    python -m tools.mecultivate_text_report

This gate deliberately checks facts that code can prove.  Tone and rhythm stay
an editorial responsibility described in ``MECULTIVATE_TEXT_STYLE.md``.
"""

from __future__ import annotations

import ast
import re
import sys
from dataclasses import dataclass
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from core.mecultivate import definitions  # noqa: E402
from core.mecultivate import factions  # noqa: E402
from core.mecultivate import prototype_content as content  # noqa: E402
from core.mecultivate import situations  # noqa: E402
from core.mecultivate.cultivation import REASON_TEXT  # noqa: E402


@dataclass(frozen=True)
class TextEntry:
    path: str
    text: str


def _entry(rows: list[TextEntry], path: str, value: object) -> None:
    if isinstance(value, str) and value:
        rows.append(TextEntry(path, value))


def collect_entries() -> list[TextEntry]:
    """Return the authored text inventory addressed by stable content paths."""
    rows: list[TextEntry] = []

    for place in content.PLACES:
        for field in ("name", "note", "subtitle"):
            _entry(rows, f"places.{place.definition_id}.{field}", getattr(place, field))
    for waypoint in content.WAYPOINTS:
        _entry(rows, f"waypoints.{waypoint.definition_id}.text", waypoint.text)
    for season, notes in content.SEASON_NOTES.items():
        for index, note in enumerate(notes):
            _entry(rows, f"seasons.{season}.{index}", note)
    for opportunity in content.OPPORTUNITIES:
        for field in ("name", "note", "change_title", "changed_note"):
            value = getattr(opportunity, field)
            if value:
                _entry(rows, f"opportunities.{opportunity.definition_id}.{field}", value)
    for rumor in content.RUMORS:
        for field in ("title", "text", "source"):
            _entry(rows, f"rumors.{rumor.definition_id}.{field}", getattr(rumor, field))
    for clue in content.CLUES:
        _entry(rows, f"clues.{clue.definition_id}.text", clue.text)
    for mastery in content.ACTIVITY_MASTERIES:
        for field in ("name", "summary", "perk"):
            _entry(rows, f"masteries.{mastery.definition_id}.{field}", getattr(mastery, field))
    for activity in content.ACTIVITIES:
        for field in ("name", "result_note", "category", "summary", "reward"):
            _entry(rows, f"activities.{activity.definition_id}.{field}", getattr(activity, field))
        for index, milestone in enumerate(activity.milestones):
            _entry(rows, f"activities.{activity.definition_id}.milestones.{index}.title", milestone.title)
            _entry(rows, f"activities.{activity.definition_id}.milestones.{index}.note", milestone.note)
    for activity_id, beats in content.ACTIVITY_BEATS.items():
        for index, beat in enumerate(beats):
            _entry(rows, f"activity_beats.{activity_id}.{index}", beat)
    for name in ("INTRO_TITLE", "INTRO_TEXT", "INTRO_HINT", "FLAW_FAILURE_NOTE",
                 "FLAW_HINT_NOTE", "BODY_TEMPERING_NOTE", "ENCOUNTER_WARNING",
                 "ENCOUNTER_TITLE", "ENCOUNTER_TEXT"):
        _entry(rows, f"prototype.{name.lower()}", getattr(content, name))
    for vessel_id, note in content.VESSEL_HINT_NOTE.items():
        _entry(rows, f"vessel_hints.{vessel_id}", note)
    for choice in content.ENCOUNTER_CHOICES:
        _entry(rows, f"encounter.{choice['id']}.label", choice["label"])
        _entry(rows, f"encounter.{choice['id']}.hint", choice["hint"])

    for flaw in definitions.FLAWS:
        for field in ("name", "line", "closed_path", "standing_problem",
                      "unique_interaction", "transformation"):
            _entry(rows, f"flaws.{flaw.definition_id}.{field}", getattr(flaw, field))
        for answer in flaw.answers:
            _entry(rows, f"flaws.{flaw.definition_id}.answers.{answer.answer_id}.summary",
                   answer.summary)
    for vessel in definitions.VESSELS:
        for field in ("name", "production", "strength", "price"):
            _entry(rows, f"vessels.{vessel.definition_id}.{field}", getattr(vessel, field))
    for principle in definitions.PRINCIPLES:
        for field in ("name", "changes", "gain", "price", "breakthrough_hook"):
            _entry(rows, f"principles.{principle.definition_id}.{field}",
                   getattr(principle, field))
    for technique in definitions.TECHNIQUES:
        for field in ("name", "rule", "price"):
            _entry(rows, f"techniques.{technique.definition_id}.{field}",
                   getattr(technique, field))
    for recipe in definitions.RECIPES:
        _entry(rows, f"recipes.{recipe.definition_id}.summary", recipe.summary)
    for stage in definitions.PLAYER_STAGES:
        for field in ("name", "question", "failure_note"):
            _entry(rows, f"stages.{stage.definition_id}.{field}", getattr(stage, field))
        for index, phase in enumerate(stage.phases):
            _entry(rows, f"stages.{stage.definition_id}.phases.{index}", phase)
        for group in stage.groups:
            for index, requirement in enumerate(group.requirements):
                _entry(rows, f"stages.{stage.definition_id}.requirements.{group.group_id}.{index}.title",
                       requirement.title)
                _entry(rows, f"stages.{stage.definition_id}.requirements.{group.group_id}.{index}.detail",
                       requirement.detail)
    for aid in definitions.AIDS:
        for field in ("name", "detail"):
            _entry(rows, f"aids.{aid.definition_id}.{field}", getattr(aid, field))
    for actor in definitions.ACTORS:
        for field in ("name", "role", "first_impression", "private_goal",
                      "voice", "competition_line"):
            _entry(rows, f"actors.{actor.definition_id}.{field}", getattr(actor, field))
    for faction in factions.FACTIONS:
        for field in ("name", "public_sign", "summary", "interest", "conflict"):
            _entry(rows, f"factions.{faction.definition_id}.{field}", getattr(faction, field))
    for definition in situations.SITUATIONS:
        _entry(rows, f"situations.{definition.definition_id}.title", definition.title)
        _entry(rows, f"situations.{definition.definition_id}.text", definition.text)
        for choice in definition.choices:
            for field in ("label", "hint", "note"):
                _entry(rows, f"situations.{definition.definition_id}.{choice.choice_id}.{field}",
                       getattr(choice, field))
    for code, text in REASON_TEXT.items():
        if text:
            _entry(rows, f"reasons.{code}", text)

    # Dynamic notices and QML labels cannot be reached through immutable
    # definitions.  Read their literal strings while excluding Python
    # docstrings, which are developer documentation rather than UI copy.
    runtime_root = PROJECT_ROOT / "core" / "mecultivate"
    runtime_paths = tuple(runtime_root / filename for filename in (
        "prototype_state.py", "prototype_rules.py", "breakthroughs.py", "codex.py",
        "cultivation.py", "flaw_rules.py", "vessel_loops.py", "relationships.py",
        "actors.py", "factions.py", "situations.py",
        "economy.py", "crafting.py", "jobs.py", "endings.py", "buildings.py",
        "shops.py", "activities.py",
    )) + (PROJECT_ROOT / "ui" / "mecultivate_prototype_bridge.py",)
    for path in runtime_paths:
        filename = path.name
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        docstrings: set[int] = set()
        for node in ast.walk(tree):
            if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
                if (node.body and isinstance(node.body[0], ast.Expr)
                        and isinstance(node.body[0].value, ast.Constant)
                        and isinstance(node.body[0].value.value, str)):
                    docstrings.add(id(node.body[0].value))
        index = 0
        for node in ast.walk(tree):
            if (isinstance(node, ast.Constant) and isinstance(node.value, str)
                    and id(node) not in docstrings and re.search(r"[А-Яа-яЁё]", node.value)):
                index += 1
                _entry(rows, f"runtime.{filename}.{node.lineno}.{index}", node.value)

    qml_paths = [PROJECT_ROOT / "ui" / "qml" / "MeCultivatePrototypeWindow.qml"]
    qml_paths.extend(sorted((PROJECT_ROOT / "ui" / "qml" / "mecultivate").glob("*.qml")))
    qml_literal = re.compile(r'"((?:[^"\\]|\\.)*[А-Яа-яЁё](?:[^"\\]|\\.)*)"')
    for path in qml_paths:
        for line_no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if line.lstrip().startswith("//"):
                continue
            for index, match in enumerate(qml_literal.finditer(line), 1):
                _entry(rows, f"qml.{path.name}.{line_no}.{index}", match.group(1))
    return rows


_PLACEHOLDER = re.compile(r"(?:TODO|TBD|FIXME|Lorem|\?\?\?|\.\.\.)", re.IGNORECASE)
_SERVICE_ID = re.compile(r"(?<![\w.])[a-z][a-z0-9]+(?:_[a-z0-9]+)+(?![\w.])")
_LOWER_QI = re.compile(r"(?<![А-Яа-яЁё])ци(?![А-Яа-яЁё])", re.IGNORECASE)
_BAD_DANTIAN = re.compile(r"дань[-‐‑‒–— ]тян", re.IGNORECASE)
_SPACE_BEFORE_PUNCTUATION = re.compile(r"\s+[,.:%]")
_VAGUE_RESULTS = (
    "мир запомнил", "тело ответило само", "дорога научила",
    "держатся на честном слове", "не возник из воздуха",
)


def validate_text(entries: list[TextEntry] | None = None) -> list[str]:
    """Check omissions, leaked IDs, terminology and mechanically declared prices."""
    problems: list[str] = []
    entries = collect_entries() if entries is None else entries
    for row in entries:
        text = row.text.strip()
        if not text:
            problems.append(f"{row.path}: empty text")
            continue
        if _PLACEHOLDER.search(text):
            problems.append(f"{row.path}: placeholder or three-dot ellipsis")
        if _SERVICE_ID.search(text):
            problems.append(f"{row.path}: service id is visible")
        if _LOWER_QI.search(text) and "Ци" not in text and "ЦИ" not in text:
            problems.append(f"{row.path}: write Ци with a capital letter")
        if _BAD_DANTIAN.search(text):
            problems.append(f"{row.path}: write даньтянь without a separator")
        if _SPACE_BEFORE_PUNCTUATION.search(text):
            problems.append(f"{row.path}: whitespace before punctuation")
        if "!!" in text or "??" in text:
            problems.append(f"{row.path}: repeated punctuation")
        lowered = text.lower()
        if any(phrase in lowered for phrase in _VAGUE_RESULTS):
            problems.append(f"{row.path}: vague result without a concrete consequence")

    for activity in content.ACTIVITIES:
        if not activity.summary.strip():
            problems.append(f"activities.{activity.definition_id}.summary: required")
        if not activity.reward.strip():
            problems.append(f"activities.{activity.definition_id}.reward: required")

    for definition in situations.SITUATIONS:
        for choice in definition.choices:
            path = f"situations.{definition.definition_id}.{choice.choice_id}.hint"
            hint = choice.hint
            for field, value in (("days", choice.days), ("supplies", choice.supplies),
                                 ("body", choice.body)):
                if value and str(abs(value)) not in hint:
                    problems.append(f"{path}: {field} cost {value} is not stated")

    encounter = {row["id"]: row["hint"] for row in content.ENCOUNTER_CHOICES}
    for choice_id, numbers in {
        "avoid": (content.ENCOUNTER_AVOID_DAYS,),
        "push": (content.ENCOUNTER_PUSH_DAYS, 15),
        "fight": (content.ENCOUNTER_FIGHT_DAYS,),
    }.items():
        for number in numbers:
            if str(number) not in encounter.get(choice_id, ""):
                problems.append(f"encounter.{choice_id}.hint: cost {number} is not stated")
    return problems


def inventory_counts(entries: list[TextEntry]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for row in entries:
        section = row.path.split(".", 1)[0]
        counts[section] = counts.get(section, 0) + 1
    return counts


def main() -> int:
    entries = collect_entries()
    problems = validate_text(entries)
    print("MeCultivate · редакционный отчёт TEXT-1\n")
    print(f"Строк в реестре: {len(entries)}")
    print("Разделы: " + " · ".join(
        f"{name} {count}" for name, count in sorted(inventory_counts(entries).items())))
    if problems:
        print("\nПРОБЛЕМЫ ТЕКСТА:")
        for problem in problems:
            print(f"  - {problem}")
        return 1
    print("\nПроверка: пропусков, служебных ID и противоречий цены не найдено.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
