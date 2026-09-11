"""Authored people available to B5 seeker spawning.

Definitions contain the complete person, including motives the hero must not
see. Runtime and presentation decide which facets have actually been observed.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable


@dataclass(frozen=True)
class ActorDefinition:
    definition_id: str
    name: str
    archetype: str
    role: str
    first_impression: str
    private_goal: str
    voice: str
    home_place_id: str
    agenda_targets: tuple[str, ...]
    competition_line: str


ACTORS: tuple[ActorDefinition, ...] = (
    ActorDefinition(
        "he_qiu", "Хэ Цю", "resource_seeker", "собирательница духовных трав",
        "На рукавах засохла речная глина. Сосуды для трав промаркированы и перевязаны для дальней дороги.",
        "Собрать запас для лечения младшего брата и не сообщать посторонним о его болезни.",
        "Перед любой сделкой называет, сколько дней и припасов уже потратила.",
        "reed_bay", ("abandoned_kiln", "mirror_pond", "spirit_spring"),
        "Предлагает разделить находку пропорционально потраченным дням и припасам.",
    ),
    ActorDefinition(
        "luo_zhan", "Ло Жань", "wounded_heir", "наследник разорившегося дома",
        "На старой одежде сохранилась дорогая застёжка с родовым знаком. Остальные вещи многократно чинены.",
        "Вернуть семейный метод прежде, чем кредиторы найдут последний след.",
        "Формулирует отказ вежливо и ссылается на прежние права семьи.",
        "rivergate_city", ("hermit_court", "mirror_pond", "ruined_monastery"),
        "Требует учесть прежние права своей семьи при разделе находки.",
    ),
    ActorDefinition(
        "wei_jing", "Вэй Цзин", "sect_exile", "бывший ученик внешнего двора",
        "Движения выдают обучение в секте, но знак школы срезан с пояса.",
        "Доказать, что изгнание было ошибкой, и вынудить старшего признать это.",
        "Отвечает коротко и не называет школу, пока собеседник не спросит прямо.",
        "quiet_ford", ("hermit_court", "ruined_monastery", "iron_grove"),
        "Предупреждает, что запомнит отказ и вернётся к спору позднее.",
    ),
    ActorDefinition(
        "sun_lei", "Сунь Лэй", "body_temperer", "странствующий закалитель",
        "На кистях видны старые переломы. После долгого перехода дыхание остаётся ровным.",
        "Найти испытание, после которого тело наконец перестанет казаться пределом.",
        "На угрозу отвечает насмешкой, а условия сделки обсуждает коротко и без торга.",
        "grey_quarry", ("iron_grove", "ruined_monastery", "abandoned_kiln"),
        "Предлагает сравнить телесную подготовку и оставить находку тому, кто выдержит испытание.",
    ),
)


def actor(definition_id: str) -> ActorDefinition | None:
    return next((row for row in ACTORS if row.definition_id == definition_id), None)


def validate_actors(rows: Iterable[ActorDefinition] = ACTORS) -> list[str]:
    rows = tuple(rows)
    problems: list[str] = []
    ids = [row.definition_id for row in rows]
    archetypes = [row.archetype for row in rows]
    if len(ids) != len(set(ids)):
        problems.append("actor: повторяющийся definition_id")
    if len(archetypes) != len(set(archetypes)):
        problems.append("actor: первый пул должен представлять разные архетипы")
    for row in rows:
        if not row.definition_id or row.definition_id.strip() != row.definition_id:
            problems.append(f"actor: нестабильный id '{row.definition_id}'")
        if not all(value.strip() for value in (
                row.name, row.archetype, row.role, row.first_impression,
                row.private_goal, row.voice, row.home_place_id,
                row.competition_line)):
            problems.append(f"actor {row.definition_id}: пустая обязательная грань")
        if not row.agenda_targets or len(set(row.agenda_targets)) != len(row.agenda_targets):
            problems.append(f"actor {row.definition_id}: неверная coarse agenda")
    return problems
