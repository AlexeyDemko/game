"""Rumours, clues and discoveries.

Three levels of knowledge, one definition each:

* **unknown**   — the entry does not exist for the player;
* **rumour**    — a one-sentence hint with no numbers;
* **understood**— exact conditions and consequences are visible in the codex.

Every discovery is deterministic. A player who assembled the right life must
never be denied the result by a dice roll, so there is no randomness here at
all — only conditions the codex can eventually spell out.

The twelve entries below are the first twelve from the design document, in the
order they are meant to be met. Three of them open a bar that does not otherwise
exist; the rest change what the player can aim at.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from core.ascension.conditions import (
    ActivityCycles,
    ActivityLevel,
    All,
    Any,
    AttributeAtLeast,
    Condition,
    ResourceAtLeast,
)


@dataclass(frozen=True)
class DiscoveryDefinition:
    definition_id: str
    name: str
    category: str
    # Shown the moment the first clue lands. One sentence, never a number.
    rumor_text: str
    # Shown once the exact conditions are met.
    understood_text: str
    rumor_condition: Condition
    understood_condition: Condition
    # Activities this discovery makes visible.
    unlocks: tuple[str, ...] = ()
    # Small, permanent bonuses for the rest of the life. Never a new bar.
    bonuses: dict[str, float] = field(default_factory=dict)
    # Codex grouping: "craft", "technique", "origin", "hybrid".
    codex_group: str = "craft"


DISCOVERIES = (
    # 1
    DiscoveryDefinition(
        "herb_apprentice", "Ученичество лекаря", "craft",
        "Старый лекарь второй раз оставляет дверь открытой, когда ты проходишь мимо.",
        "Двор лекаря принимает тебя: горькие корни теперь узнаются на ощупь, "
        "и с той же охапки тростника выходит больше годного сырья.",
        Any(ActivityCycles("gather_herbs", 40), ActivityCycles("sweep_clinic", 25)),
        # Двор лекаря обещает ученичество не меньше, чем сбор тростника, — значит
        # и приводить к нему должен. Раньше слух приходил от метлы, а понимание
        # выдавалось только за траву, и ветвь молча упиралась в стену.
        Any(All(ActivityLevel("gather_herbs", 4), AttributeAtLeast("insight", 10)),
            All(ActivityLevel("sweep_clinic", 6), AttributeAtLeast("insight", 10))),
        unlocks=("herb_lore",), bonuses={"herbs_yield": .18},
    ),
    # 2
    DiscoveryDefinition(
        "spirit_ink", "Духовная тушь", "craft",
        "Тушь в лавке серая, а в свитках старых мастеров до сих пор живая.",
        "Дело не в саже: в состав шла капля звериной эссенции — добытая на охоте или "
        "купленная на ночном рынке. Знак, написанный такой тушью, держится не на бумаге, "
        "а на том, что под ней.",
        ActivityCycles("collate_chapters", 30),
        # Эссенцию можно добыть самому или купить у тех, кто не спрашивает имени.
        # Без второго пути письмена были заперты за телесной ветвью, а писцу с
        # телом ×0.7 туда дороги нет.
        All(ActivityLevel("collate_chapters", 4),
            Any(ResourceAtLeast("beast_blood", 1), ActivityLevel("night_market", 2))),
        unlocks=("grind_ink",), bonuses={"insight_gain": .06},
    ),
    # 3
    DiscoveryDefinition(
        "grave_lamp_rite", "Погребальная лампа", "craft",
        "На седьмую ночь кто-то оставляет у ворот незажжённую лампу и уходит не оглядываясь.",
        "Лампу зажигают не для мёртвых, а для того, кто остался сторожить. "
        "Пока она горит, тишина становится плотной и различимой.",
        ActivityCycles("graveyard_watch", 50),
        All(ActivityLevel("read_names", 3), AttributeAtLeast("spirit", 12)),
        unlocks=("grave_lamp",), bonuses={"spirit_gain": .10},
    ),
    # 4
    DiscoveryDefinition(
        "beast_blood_trade", "Кровь зверя", "craft",
        "Караванщики сцеживают кровь убитого зверя в глиняный кувшин — и не продают её никому.",
        "Кровь идёт не на продажу, а в закалку: охранники растирают ею плечи перед дорогой. "
        "Тело принимает нагрузку заметно охотнее, а за самой кровью придётся идти в лес.",
        ActivityCycles("caravan_guard", 30),
        All(ActivityLevel("caravan_guard", 5), AttributeAtLeast("body", 60)),
        unlocks=("beast_hunt",), bonuses={"body_gain": .10},
    ),
    # 5
    DiscoveryDefinition(
        "thunder_talisman", "Талисман грома", "technique",
        "Один из знаков в старом списке не ложится на бумагу — рука уходит выше строки.",
        "Знак пишется по воздуху над листом, а тушь лишь удерживает след. "
        "Такой талисман отзывается на движение Ци и годится не только для прорыва.",
        ActivityCycles("draw_talismans", 20),
        All(ActivityLevel("draw_talismans", 5), AttributeAtLeast("insight", 200)),
        unlocks=("thunder_talisman_drawing",), codex_group="technique",
    ),
    # 6
    DiscoveryDefinition(
        "hidden_line", "Скрытая строка Оборванного трактата", "technique",
        "В третьей строке знак грома всякий раз написан другой рукой.",
        "Знак отзывается на движение Ци: строка была не ошибкой переписчика, а указанием. "
        "Оборванный трактат отдаёт спрятанный в нём круг дыхания.",
        ActivityCycles("copy_scriptures", 120),
        All(ActivityLevel("meridian_cycle", 5), AttributeAtLeast("insight", 45)),
        bonuses={"cultivation_speed": .07}, codex_group="technique",
    ),
    # 7
    DiscoveryDefinition(
        "alchemy_current", "Алхимический вариант Нефритового потока", "technique",
        "Пламя в печи ложится кольцом, а не столбом, если не трогать заслонку до утра.",
        "Кольцо повторяет ход меридианов: Ци можно вести по тому же кругу, что и жар. "
        "Нефритовый поток, пройденный через печь, даёт иное Ядро.",
        ActivityCycles("tend_furnace", 25),
        All(ActivityLevel("tend_furnace", 5), ResourceAtLeast("pills", 3)),
        codex_group="technique",
    ),
    # 8
    DiscoveryDefinition(
        "star_seal_body", "Звёздные печати Алмазного тела", "technique",
        "Колышки формации оставляют на земле рисунок, который повторяется и на коже ладони.",
        "Печать держит не землю, а то, что на ней стоит. Тело, размеченное такими знаками, "
        "растёт медленнее, зато удерживает Душу лучше любой плоти.",
        ActivityCycles("array_stakes", 20),
        All(ActivityLevel("array_stakes", 4), AttributeAtLeast("body", 300)),
        codex_group="technique",
    ),
    # 9
    DiscoveryDefinition(
        "moon_mirror", "Лунная ветвь Безмолвного зеркала", "technique",
        "Сон под этим дымом не прерывается — он просто продолжает то, что делал днём.",
        "Работа во сне идёт сама и не требует бодрствования. Зеркало, найденное во сне, "
        "отражает больше, чем зеркало, найденное в тишине.",
        ActivityCycles("incense_burning", 20),
        All(ActivityLevel("incense_burning", 4), AttributeAtLeast("spirit", 60)),
        codex_group="technique",
    ),
    # 10
    DiscoveryDefinition(
        "swamp_cache", "Болотный тайник", "craft",
        "В тростнике у старой протоки стоит гнилой шест, вбитый чьей-то рукой.",
        "Под шестом, в иле, лежит промасленный свёрток. Кто-то прятал его надолго и не вернулся.",
        ActivityCycles("gather_herbs", 200),
        All(ActivityLevel("gather_herbs", 8), ActivityLevel("herb_lore", 3)),
        unlocks=("swamp_cache",),
    ),
    # 13
    DiscoveryDefinition(
        "storm_stance", "Стойка под грозой", "technique",
        "В грозу стойка держится легче, чем в ясный день. Так не должно быть.",
        "Удар грома идёт не по телу, а сквозь него, если меридианы открыты вовремя. "
        "Стойка держит, меридиан ведёт — не хватает только знака, который свяжет одно с другим.",
        ActivityCycles("horse_stance", 60),
        All(ActivityLevel("horse_stance", 5), ActivityLevel("meridian_cycle", 4)),
        bonuses={"body_gain": .06}, codex_group="technique",
    ),
    # 11
    DiscoveryDefinition(
        "reed_song", "Полый стебель", "hybrid",
        "Полый стебель поёт сам, если поднести его к воде до света.",
        "Тростник ведёт воздух так же, как меридиан ведёт Ци: без узлов и без усилия. "
        "Нищая техника, на которой не подняться высоко — но и не надорваться.",
        ActivityCycles("gather_herbs", 400),
        All(ActivityLevel("gather_herbs", 10), ActivityLevel("dawn_breath", 6)),
        unlocks=("reed_meridian_breathing",), codex_group="hybrid",
    ),
    # 12
    DiscoveryDefinition(
        "empty_pill", "Пустая пилюля", "hybrid",
        "Печь остывает быстрее, если в ней ничего нет. Это не должно иметь значения — но имеет.",
        "Пустота внутри печи ведёт себя как вещество и поддаётся очистке. "
        "Достигнутое можно однажды съесть и обратить в понимание.",
        ActivityCycles("tend_furnace", 40),
        All(ActivityLevel("tend_furnace", 5), ActivityLevel("silent_sitting", 6)),
        codex_group="hybrid",
    ),
)


def discovery_by_id(discoveries=DISCOVERIES) -> dict[str, DiscoveryDefinition]:
    return {row.definition_id: row for row in discoveries}


BONUS_LABELS = {
    "herbs_yield": "выход трав",
    "body_gain": "прирост Тела",
    "qi_gain": "прирост Ци",
    "insight_gain": "прирост Постижения",
    "spirit_gain": "прирост Духа",
    "cultivation_speed": "скорость культивации",
    "livelihood_yield": "доход от труда",
    "copper_yield": "доход медью",
}
