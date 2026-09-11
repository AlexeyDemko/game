"""Six principles of the vertical slice.

A principle is a rule, not a percentage.  The validator enforces that: every
principle must touch at least two systems and fit at least two vessels, or it is
a bare multiplier wearing a name.

Conflicts and synergies are declared on both sides and checked for symmetry, so
a build cannot be quietly one-way incompatible.
"""

from __future__ import annotations

from dataclasses import dataclass

PRINCIPLE_CAP_MIN = 3
PRINCIPLE_CAP_DEFAULT = 5


@dataclass(frozen=True)
class PrincipleDefinition:
    definition_id: str
    name: str
    changes: str
    gain: str
    price: str
    affected_systems: tuple[str, ...]
    eligible_vessels: tuple[str, ...]
    breakthrough_hook: str
    synergy_principles: tuple[str, ...] = ()
    conflict_principles: tuple[str, ...] = ()
    strained_vessels: tuple[str, ...] = ()


PRINCIPLES: tuple[PrincipleDefinition, ...] = (
    PrincipleDefinition(
        "broken_holds_better", "Что сломано — держит крепче",
        "После полного лечения рана оставляет рубец, увеличивающий запас закалки и защиту.",
        "Пережитые раны усиливают телесное основание.",
        "Для получения рубца нужно сначала получить и полностью вылечить рану; до лечения она замедляет героя.",
        ("combat", "healing", "activity"),
        ("bones", "blood"),
        "На прорыве учитываются полностью зажившие рубцы.",
        synergy_principles=("yield_to_force",),
        strained_vessels=("dantian",),
    ),
    PrincipleDefinition(
        "do_not_hoard", "Не копи",
        "Сила учитывается в занятии и бою только в день получения; остаток пропадает к утру.",
        "Позволяет проводить сильные действия без предварительного накопления.",
        "Запас для прорыва нельзя подготовить заранее.",
        ("activity", "combat", "breakthrough"),
        ("blood", "dantian"),
        "На прорыве проверяется расход силы в текущем цикле, а не величина запаса.",
        conflict_principles=("held_is_not_given",),
    ),
    PrincipleDefinition(
        "debt_is_a_thread", "Долг — это нить",
        "Полученная услуга создаёт обязательство с конкретным сроком и местом возврата.",
        "Сделки с людьми дают доступ к сведениям, ресурсам и защите.",
        "Человек сам назначает время возврата услуги; отказ ухудшает отношение и может начать преследование.",
        ("relations", "resources", "situations"),
        ("dantian", "blood"),
        "Во время прорыва одно действующее обязательство может быть предъявлено досрочно.",
    ),
    PrincipleDefinition(
        "held_is_not_given", "Занятое не отдают",
        "Разрешённое героем место силы учитывается как опора, даже когда герой находится в другом месте.",
        "Подготовка и прорыв могут использовать уже закреплённую возможность на расстоянии.",
        "Место могут занять другие; удержание требует времени, отношений или ресурсов.",
        ("world", "travel", "resources"),
        ("dantian", "bones"),
        "Во время прорыва проверяется, осталось ли выбранное место доступным.",
        conflict_principles=("do_not_hoard", "yield_to_force"),
    ),
    PrincipleDefinition(
        "witness", "Свидетель",
        "Техника, увиденная в бою, требует меньше прозрения для самостоятельного вывода.",
        "Встречи с противниками становятся источником новых техник.",
        "Чтобы получить наблюдение, нужно пережить применение техники и позволить противнику увидеть героя.",
        ("combat", "techniques", "relations"),
        ("bones", "blood", "dantian"),
        "На прорыве нужно применить технику, полученную из личного наблюдения.",
        synergy_principles=("yield_to_force",),
    ),
    PrincipleDefinition(
        "yield_to_force", "Уступи силе",
        "Отход из боя и прерывание занятия сохраняют уже полученное понимание.",
        "Можно получить знание, не доводя опасное действие до полного завершения.",
        "Отказ оставляет потраченные дни и лишает итоговой награды.",
        ("combat", "activity", "techniques"),
        ("bones", "dantian"),
        "На прорыве нужно отказаться от одной подготовленной опоры и продолжить попытку.",
        synergy_principles=("broken_holds_better", "witness"),
        conflict_principles=("held_is_not_given",),
    ),
)

_BY_ID = {row.definition_id: row for row in PRINCIPLES}


def principle(definition_id: str) -> PrincipleDefinition | None:
    return _BY_ID.get(definition_id)
