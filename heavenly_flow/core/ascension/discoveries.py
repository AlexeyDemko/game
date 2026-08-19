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
        "«Не ходи к нему, — говорит соседка, не поднимая глаз. — Он смотрит на руки, а берёт "
        "вместе с жизнью».",
        "Двор лекаря принимает тебя. Горькие корни узнаются теперь на ощупь, ещё до запаха, и с "
        "той же охапки тростника выходит заметно больше годного сырья.",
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
        "Писец в лавке смеётся: «Сажа и клей, парень. То, что ты видел в старых свитках, тебе "
        "показалось».",
        "Ему показалось, а тебе — нет: в состав шла капля звериной эссенции, добытая на охоте "
        "или купленная у тех, кто не спрашивает имени. Знак такой тушью держится не на бумаге, "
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
        "Могильщик роняет через плечо: «Лампу оставили не покойнику. Сообрази кому — и бери».",
        "Её оставили тому, кто остался сторожить. Пока фитиль горит, тишина за оградой "
        "перестаёт быть пустотой и становится тем, что можно слушать.",
        ActivityCycles("graveyard_watch", 50),
        All(ActivityLevel("read_names", 3), AttributeAtLeast("spirit", 12)),
        unlocks=("grave_lamp",), bonuses={"spirit_gain": .10},
    ),
    # 4
    DiscoveryDefinition(
        "beast_blood_trade", "Кровь зверя", "craft",
        "Караванщик отбирает у тебя кувшин: «Это не на продажу. Подрастёшь — покажут».",
        "Показывать нечего: кровью растирают плечи перед дорогой, и тело принимает нагрузку "
        "охотнее, чем должно бы. За самой кровью придётся идти в лес — её и правда никто не "
        "продаёт.",
        ActivityCycles("caravan_guard", 30),
        All(ActivityLevel("caravan_guard", 5), AttributeAtLeast("body", 60)),
        unlocks=("beast_hunt",), bonuses={"body_gain": .10},
    ),
    # 5
    DiscoveryDefinition(
        "thunder_talisman", "Талисман грома", "technique",
        "Старший переписчик ворчит: «Этот знак у всех выходит криво. Пиши как есть и не "
        "умничай».",
        "Криво он выходит потому, что его не пишут на бумаге вовсе: рука ведёт его по воздуху "
        "над листом, а тушь лишь удерживает след. Такой талисман отзывается на движение Ци и "
        "годится не только для прорыва.",
        ActivityCycles("draw_talismans", 20),
        All(ActivityLevel("draw_talismans", 5), AttributeAtLeast("insight", 200)),
        unlocks=("thunder_talisman_drawing",), codex_group="technique",
    ),
    # 6
    DiscoveryDefinition(
        "hidden_line", "Скрытая строка Оборванного трактата", "technique",
        "Нищий с той же книгой бормочет своё: «В третьей строке рука другая. Другая рука, "
        "слышишь?»",
        "Рука и правда другая — это не описка переписчика, а указание: знак грома отзывается на "
        "движение Ци. Оборванный трактат отдаёт спрятанный в нём круг дыхания.",
        ActivityCycles("copy_scriptures", 120),
        All(ActivityLevel("meridian_cycle", 5), AttributeAtLeast("insight", 45)),
        bonuses={"cultivation_speed": .07}, codex_group="technique",
    ),
    # 7
    DiscoveryDefinition(
        "alchemy_current", "Алхимический вариант Нефритового потока", "technique",
        "Аптекарь машет рукой: «Заслонку до утра не трогать. Почему — не спрашивай, так "
        "делают».",
        "Так делают, потому что нетронутое пламя ложится кольцом, а кольцо повторяет ход "
        "меридианов. Ци можно вести по тому же кругу, что и жар: Нефритовый поток, прошедший "
        "через печь, даёт иное Ядро.",
        ActivityCycles("tend_furnace", 25),
        All(ActivityLevel("tend_furnace", 5), ResourceAtLeast("pills", 3)),
        codex_group="technique",
    ),
    # 8
    DiscoveryDefinition(
        "star_seal_body", "Звёздные печати Алмазного тела", "technique",
        "Мастер формаций бросает, не оборачиваясь: «Смотри под ноги, а не на ладонь. Совпало — "
        "и совпало».",
        "Совпало не случайно: колышки размечают то же, что линии на коже. Печать держит не "
        "землю, а то, что на ней стоит, и размеченное такими знаками тело растёт медленнее, "
        "зато удерживает Душу лучше плоти.",
        ActivityCycles("array_stakes", 20),
        All(ActivityLevel("array_stakes", 4), AttributeAtLeast("body", 300)),
        codex_group="technique",
    ),
    # 9
    DiscoveryDefinition(
        "moon_mirror", "Лунная ветвь Безмолвного зеркала", "technique",
        "Послушник шепчет, оглядываясь на настоятеля: «После этих благовоний сон не кончается. "
        "Он продолжается».",
        "Продолжается именно работа: начатое днём идёт само и не требует бодрствования. "
        "Зеркало, найденное во сне, отражает больше зеркала, найденного в тишине.",
        ActivityCycles("incense_burning", 20),
        All(ActivityLevel("incense_burning", 4), AttributeAtLeast("spirit", 60)),
        codex_group="technique",
    ),
    # 10
    DiscoveryDefinition(
        "swamp_cache", "Болотный тайник", "craft",
        "Двое у костра спорят вполголоса: «Он вбил его сам». — «И сам не вернулся».",
        "Правы оба. Под гнилым шестом, в иле, лежит промасленный свёрток: кто-то прятал его "
        "надолго — и не вернулся.",
        ActivityCycles("gather_herbs", 200),
        All(ActivityLevel("gather_herbs", 8), ActivityLevel("herb_lore", 3)),
        unlocks=("swamp_cache",),
    ),
    # 13
    DiscoveryDefinition(
        "storm_stance", "Стойка под грозой", "technique",
        "Отставной охранник сплёвывает: «В грозу стоять легче. Врут все, кто говорит наоборот».",
        "Не врут — объясняют неверно: удар идёт не по телу, а сквозь него, если меридианы "
        "открыты вовремя. Стойка держит, меридиан ведёт; не хватает знака, который свяжет одно "
        "с другим.",
        ActivityCycles("horse_stance", 60),
        All(ActivityLevel("horse_stance", 5), ActivityLevel("meridian_cycle", 4)),
        bonuses={"body_gain": .06}, codex_group="technique",
    ),
    # 11
    DiscoveryDefinition(
        "reed_song", "Полый стебель", "hybrid",
        "Ребёнок у воды дует в срезанный стебель и уверяет, что тот поёт сам.",
        "Он и поёт: полый тростник ведёт воздух так же, как меридиан ведёт Ци — без узлов и без "
        "усилия. Нищая техника, на которой не подняться высоко, но и не надорваться.",
        ActivityCycles("gather_herbs", 400),
        All(ActivityLevel("gather_herbs", 10), ActivityLevel("dawn_breath", 6)),
        unlocks=("reed_meridian_breathing",), codex_group="hybrid",
    ),
    # 12
    DiscoveryDefinition(
        "empty_pill", "Пустая пилюля", "hybrid",
        "Подмастерье жалуется: «Пустая печь остывает быстрее полной. Не смейся, я мёрз рядом "
        "всю зиму».",
        "Смеяться не над чем: пустота внутри печи ведёт себя как вещество и поддаётся очистке. "
        "Достигнутое однажды можно съесть и обратить в понимание.",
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
