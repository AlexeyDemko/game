"""Content validation for MeCultivate definitions.

Runs without Qt and without a game state.  It answers one question: can this
content set be trusted by the runtime?  Every rule here exists because breaking
it produces a bug that is invisible in play — a dangling reference that silently
drops an answer, a principle that is really a multiplier with a name, a flaw
with one allowed ending.

The function takes the three pools as arguments so a test can validate a
deliberately broken set without touching module state.

`python -m tools.mecultivate_content_report` prints the result.
"""

from __future__ import annotations

from typing import Iterable

from core.mecultivate.definitions import ACTORS, FLAWS, PRINCIPLES, VESSELS
from core.mecultivate.definitions.actors import validate_actors
from core.mecultivate.definitions.flaws import ANSWER_AUTHORED, ANSWER_PRINCIPLE, ANSWER_VESSEL

MIN_AFFECTED_SYSTEMS = 2
MIN_ELIGIBLE_VESSELS = 2
MIN_FLAW_ANSWERS = 2


def _duplicates(ids: Iterable[str]) -> list[str]:
    seen: set[str] = set()
    twice: list[str] = []
    for row in ids:
        if row in seen and row not in twice:
            twice.append(row)
        seen.add(row)
    return twice


def validate_definitions(flaws=None, vessels=None, principles=None, actors=None) -> list[str]:
    """Return a list of problems; an empty list means the content is usable."""
    flaws = tuple(FLAWS if flaws is None else flaws)
    vessels = tuple(VESSELS if vessels is None else vessels)
    principles = tuple(PRINCIPLES if principles is None else principles)
    actors = tuple(ACTORS if actors is None else actors)

    problems: list[str] = list(validate_actors(actors))
    vessel_ids = {row.definition_id for row in vessels}
    principle_by_id = {row.definition_id: row for row in principles}

    for label, ids in (("vessel", [row.definition_id for row in vessels]),
                       ("principle", [row.definition_id for row in principles]),
                       ("flaw", [row.definition_id for row in flaws])):
        for row in _duplicates(ids):
            problems.append(f"{label}: повторяющийся id '{row}'")
        for row in ids:
            if not row or row.strip() != row or row.lower() != row:
                problems.append(f"{label}: нестабильный id '{row}'")

    for row in vessels:
        if len(set(row.affected_systems)) < MIN_AFFECTED_SYSTEMS:
            problems.append(f"vessel {row.definition_id}: меньше {MIN_AFFECTED_SYSTEMS} затронутых систем")
        if not all(field.strip() for field in (row.name, row.production, row.strength, row.price)):
            problems.append(f"vessel {row.definition_id}: пустое описание")

    for row in principles:
        if len(set(row.affected_systems)) < MIN_AFFECTED_SYSTEMS:
            problems.append(
                f"principle {row.definition_id}: затрагивает меньше {MIN_AFFECTED_SYSTEMS} систем — "
                "это множитель, а не правило")
        if len(set(row.eligible_vessels)) < MIN_ELIGIBLE_VESSELS:
            problems.append(
                f"principle {row.definition_id}: подходит меньше чем {MIN_ELIGIBLE_VESSELS} вместилищам")
        if not row.breakthrough_hook.strip():
            problems.append(f"principle {row.definition_id}: нет breakthrough_hook")
        for ref in tuple(row.eligible_vessels) + tuple(row.strained_vessels):
            if ref not in vessel_ids:
                problems.append(f"principle {row.definition_id}: неизвестное вместилище '{ref}'")
        for ref in tuple(row.synergy_principles) + tuple(row.conflict_principles):
            if ref not in principle_by_id:
                problems.append(f"principle {row.definition_id}: неизвестный принцип '{ref}'")
        for ref in sorted(set(row.synergy_principles) & set(row.conflict_principles)):
            problems.append(f"principle {row.definition_id}: '{ref}' одновременно синергия и конфликт")
        for ref in row.conflict_principles:
            other = principle_by_id.get(ref)
            if other is not None and row.definition_id not in other.conflict_principles:
                problems.append(
                    f"principle {row.definition_id}: конфликт с '{ref}' объявлен только с одной стороны")
        for ref in row.synergy_principles:
            other = principle_by_id.get(ref)
            if other is not None and row.definition_id not in other.synergy_principles:
                problems.append(
                    f"principle {row.definition_id}: синергия с '{ref}' объявлена только с одной стороны")

    for row in flaws:
        if len(row.answers) < MIN_FLAW_ANSWERS:
            problems.append(
                f"flaw {row.definition_id}: меньше {MIN_FLAW_ANSWERS} ответов — "
                "это единственная правильная концовка")
        for duplicate in _duplicates([answer.answer_id for answer in row.answers]):
            problems.append(f"flaw {row.definition_id}: повторяющийся ответ '{duplicate}'")
        for answer in row.answers:
            if answer.kind == ANSWER_VESSEL:
                if answer.ref_id not in vessel_ids:
                    problems.append(
                        f"flaw {row.definition_id}: ответ '{answer.answer_id}' ссылается на неизвестное вместилище")
                elif answer.ref_id in row.blocked_vessels:
                    problems.append(
                        f"flaw {row.definition_id}: ответ '{answer.answer_id}' предлагает вместилище, "
                        "которое сам же изъян запрещает")
            elif answer.kind == ANSWER_PRINCIPLE:
                if answer.ref_id not in principle_by_id:
                    problems.append(
                        f"flaw {row.definition_id}: ответ '{answer.answer_id}' ссылается на неизвестный принцип")
            elif answer.kind == ANSWER_AUTHORED:
                if answer.ref_id:
                    problems.append(
                        f"flaw {row.definition_id}: авторский ответ '{answer.answer_id}' не должен ссылаться на id")
            else:
                problems.append(f"flaw {row.definition_id}: неизвестный вид ответа '{answer.kind}'")
            if not answer.summary.strip():
                problems.append(f"flaw {row.definition_id}: ответ '{answer.answer_id}' без описания")
        for ref in tuple(row.blocked_vessels) + tuple(row.strained_vessels):
            if ref not in vessel_ids:
                problems.append(f"flaw {row.definition_id}: неизвестное вместилище '{ref}'")
        if vessel_ids and set(row.blocked_vessels) >= vessel_ids:
            problems.append(f"flaw {row.definition_id}: запрещает все вместилища — заход непроходим")
        if not (row.answers_of_kind(ANSWER_VESSEL) or row.answers_of_kind(ANSWER_PRINCIPLE)):
            problems.append(f"flaw {row.definition_id}: ни один ответ не опирается на определения")

    if flaws and not any(row.runtime_ready for row in flaws):
        problems.append("ни один изъян не реализован в runtime — играть нечем")
    return problems
