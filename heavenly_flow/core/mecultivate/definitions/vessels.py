"""Three vessels of the vertical slice: where power is produced and kept.

The vessel is the first large build decision and the reason two heroes travel
differently.  ``runtime_ready`` says whether its resource loop exists in code
yet — B2a defines all three, B2b implements the loops.  The flag exists so the
game can refuse honestly instead of pretending a build works.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class VesselDefinition:
    definition_id: str
    name: str
    production: str
    strength: str
    price: str
    affected_systems: tuple[str, ...]
    # Для вертикального среза все три вместилища реализованы (B2b). Флаг
    # остаётся ради меридианов и внешнего сосуда, которые придут после gate.
    runtime_ready: bool = True


VESSELS: tuple[VesselDefinition, ...] = (
    VesselDefinition(
        "dantian", "Даньтянь",
        "Медленно накапливает устойчивую Ци и хранит её между занятиями.",
        "Даёт доступ к обычным техникам Ци и позволяет заранее готовить запас для прорыва.",
        "Для накопления нужны места силы и длительная практика; Пустое море Ци полностью закрывает этот путь.",
        ("activity", "breakthrough", "combat"),
    ),
    VesselDefinition(
        "bones", "Кости",
        "Закалка растёт в трудной местности и после полного заживления ран.",
        "Увеличивает выносливость в бою и работает без запаса Ци.",
        "Развивается медленно; раны снижают скорость, а лечение расходует дни жизни.",
        ("activity", "travel", "combat", "healing"),
    ),
    VesselDefinition(
        "blood", "Кровь",
        "Превращает здоровье и припасы в короткий запас жара.",
        "Ускоряет дорогу и усиливает бой в течение нескольких дней.",
        "Жар нельзя хранить долго; разжигание расходует тело и припасы.",
        ("activity", "combat", "body"),
    ),
)

_BY_ID = {row.definition_id: row for row in VESSELS}


def vessel(definition_id: str) -> VesselDefinition | None:
    return _BY_ID.get(definition_id)
