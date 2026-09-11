"""Пять ступеней и то, что на каждой проверяется.

Схема рассчитана на пять ступеней сразу, но игровым контентом наполнены только
первые три: `player_content=False` означает, что ступень существует в данных и
не показывается игроку. Ложный контент в списке хуже отсутствующего.

Требование — не число, а вопрос к состоянию. Резолверы в `breakthroughs.py`
отвечают на него и объясняют ответ словами, поэтому здесь лежат только id
проверок и тексты.
"""

from __future__ import annotations

from dataclasses import dataclass

GROUP_BODY = "body"
GROUP_RESOURCE = "resource"
GROUP_BUILD = "build"

GROUP_TITLE = {
    GROUP_BODY: "Тело",
    GROUP_RESOURCE: "Ресурс и материалы",
    GROUP_BUILD: "Целостность Пути",
}


@dataclass(frozen=True)
class Requirement:
    check_id: str
    title: str
    detail: str


@dataclass(frozen=True)
class RequirementGroup:
    group_id: str
    requirements: tuple[Requirement, ...]


@dataclass(frozen=True)
class StageBenefits:
    """Permanent, reviewable consequences of completing one stage.

    Tuples keep authored definitions immutable and make it impossible for the
    UI to quietly invent another set of combat numbers.
    """

    lifespan_years: int = 0
    stat_bonuses: tuple[tuple[str, float], ...] = ()
    practice_time_factor: float = 1.0

    def stat_bonus(self) -> dict[str, float]:
        return dict(self.stat_bonuses)


@dataclass(frozen=True)
class StageDefinition:
    definition_id: str
    index: int
    name: str
    question: str
    phases: tuple[str, ...]
    days: int
    groups: tuple[RequirementGroup, ...]
    failure_note: str
    benefits: StageBenefits = StageBenefits()
    player_content: bool = True


STAGES: tuple[StageDefinition, ...] = (
    StageDefinition(
        "tempering", 1, "Закалка",
        "Готово ли тело выдержать нагрузку выбранного основания.",
        ("Начальная нагрузка", "Привыкание тела", "Предельная проверка"),
        90,
        (
            RequirementGroup(GROUP_BODY, (
                Requirement("body_whole", "Тело цело",
                            "Для безопасного начала требуется не менее 70 единиц тела; зажившие рубцы могут заменить это требование."),
                Requirement("no_injury", "Нет открытой раны",
                            "Открытая рана во время испытания может перейти в постоянное увечье."),
            )),
            RequirementGroup(GROUP_RESOURCE, (
                Requirement("supplies_for_trial", "Есть чем питаться",
                            "Припасов должно хватить на все дни испытания при обычном дневном расходе."),
            )),
            RequirementGroup(GROUP_BUILD, (
                Requirement("vessel_chosen", "Основание выбрано",
                            "Испытание проверяет конкретное основание; без выбора начать нельзя."),
                Requirement("vessel_not_blocked", "Изъян не закрывает основание",
                            "Выбранное вместилище должно работать с текущим изъяном."),
            )),
        ),
        "Тело не выдержало предельную нагрузку. Герой получил рану и потерял часть срока жизни.",
        benefits=StageBenefits(
            lifespan_years=20,
            stat_bonuses=(("hp", 44), ("attack", 9), ("defense", 7),
                          ("speed", 2), ("crit_chance", 0.04)),
            practice_time_factor=0.85,
        ),
    ),
    StageDefinition(
        "foundation", 2, "Основание",
        "Способно ли вместилище производить, хранить и расходовать силу в течение долгого испытания.",
        ("Наполнение", "Удержание", "Расход силы"),
        150,
        (
            RequirementGroup(GROUP_BODY, (
                Requirement("body_steady", "Тело держит нагрузку",
                            "Для начала требуется не менее 60 единиц тела."),
            )),
            RequirementGroup(GROUP_RESOURCE, (
                Requirement("vessel_charged", "Основание наполнено",
                            "Нужен требуемый запас силы или подтверждённый расход в текущем цикле."),
            )),
            RequirementGroup(GROUP_BUILD, (
                Requirement("two_principles", "Приняты хотя бы два принципа",
                            "Два принципа должны определять, как герой производит и расходует силу."),
            )),
        ),
        "Вместилище не выдержало длительный цикл. Накопленный запас потерян, а повторная попытка потребует восстановления.",
    ),
    StageDefinition(
        "birth", 3, "Зарождение",
        "Может ли собранный Путь выполнить действие без постоянного контроля героя.",
        ("Отказ от контроля", "Самостоятельное действие", "Ответ мира"),
        220,
        (
            RequirementGroup(GROUP_BODY, (
                Requirement("body_rested", "Тело отдохнуло",
                            "Для начала требуется не менее 65 единиц тела и отсутствие открытых ран."),
            )),
            RequirementGroup(GROUP_RESOURCE, (
                Requirement("working_technique", "Есть работающая техника",
                            "Нужна хотя бы одна полностью освоенная техника."),
            )),
            RequirementGroup(GROUP_BUILD, (
                Requirement("world_evidence", "Место силы под рукой",
                            "Герой должен находиться в месте силы или иметь закреплённую возможность."),
                Requirement("world_mark", "Есть подтверждённое действие в мире",
                            "Подходит разрешённая возможность или завершённый бой."),
            )),
        ),
        "Самостоятельное действие сорвалось. Вместилище опустело, герой потерял припасы, а последствия стали известны окружающим.",
    ),
    StageDefinition(
        "reflection", 4, "Отражение",
        "Заметит ли мир того, кто перестал быть мелким.",
        (), 0, (), "", player_content=False,
    ),
    StageDefinition(
        "ascension", 5, "Вознесение",
        "Выдержит ли собранный Путь проверку на противоречия.",
        (), 0, (), "", player_content=False,
    ),
)

PLAYER_STAGES = tuple(row for row in STAGES if row.player_content)


@dataclass(frozen=True)
class AidDefinition:
    """Подготовка, которую можно потратить один раз."""

    definition_id: str
    name: str
    group_id: str
    detail: str
    risk_drop: float


AIDS: tuple[AidDefinition, ...] = (
    AidDefinition("aid_supplies", "Двойной запас еды", GROUP_BODY,
                  "Расход: 30 припасов. Снижает известный риск на 12%.", 0.12),
    AidDefinition("aid_spring", "Запас источника", GROUP_RESOURCE,
                  "Расходует весь запас духовного источника и снижает известный риск на 18%.", 0.18),
    AidDefinition("aid_rest", "Долгий отдых перед началом", GROUP_BODY,
                  "Расход: 30 дней. Снижает известный риск на 10%.", 0.10),
    AidDefinition("aid_insight", "Продуманный план", GROUP_BUILD,
                  "Расход: 1 прозрение. Снижает известный риск на 15%.", 0.15),
    # Единственная помощь, которую нельзя найти или накопить: её делают руками
    # из тёсаного плитняка и пеньки. Значение обязано совпадать с
    # crafting.SEAT_RISK_DROP; расхождение ловит тест.
    AidDefinition("aid_stone_seat", "Каменный помост", GROUP_BODY,
                  "Расходует сделанный помост. Снижает известный риск на 16%.", 0.16),
)

_STAGES = {row.definition_id: row for row in STAGES}
_AIDS = {row.definition_id: row for row in AIDS}


def stage(definition_id: str) -> StageDefinition | None:
    return _STAGES.get(definition_id)


def stage_by_index(index: int) -> StageDefinition | None:
    return next((row for row in STAGES if row.index == index), None)


def aid(definition_id: str) -> AidDefinition | None:
    return _AIDS.get(definition_id)
