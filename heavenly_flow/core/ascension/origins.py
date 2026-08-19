"""Layer A — where the next life begins, and layer C — the craft it leans on.

An origin is never a strong class. It is a different *slow* start: one or two
early doors already open, paid for with a real weakness that lasts the whole
life. Origins are earned by living, not bought with Dao — the condition is
always something a previous life actually did.

The support art is not a fourth menu. It is read off the crafts the player
actually practised, and in part 3 it decides which cell of the Path × Craft
matrix this life lands in.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from core.ascension.conditions import (
    ActivityLevel,
    All,
    Any,
    Condition,
    HasDiscovery,
)


@dataclass(frozen=True)
class OriginDefinition:
    definition_id: str
    name: str
    description: str
    benefit: str
    price: str
    # Satisfied at any moment of any life; once true the origin stays unlocked.
    unlock: Condition | None = None
    start_attributes: dict[str, float] = field(default_factory=dict)
    start_resources: dict[str, float] = field(default_factory=dict)
    start_levels: dict[str, int] = field(default_factory=dict)
    # Multipliers applied for the whole life. Same keys as discovery bonuses.
    modifiers: dict[str, float] = field(default_factory=dict)


ORIGINS = (
    OriginDefinition(
        "pauper", "Безродный бедняк",
        "Ни имени, ни двора, ни ремесла. Всё, что есть, — шестнадцать лет и пустые руки.",
        "Ничего не мешает и ничто не тянет вниз.",
        "И ничто не помогает.",
        unlock=None,
    ),
    OriginDefinition(
        "village_hand", "Деревенский батрак",
        "Полжизни на чужом поле. Спина уже знает, что такое день без остановки.",
        "Тело +8, вода и пристань привычны с первого дня.",
        "Буквы даются тяжело: Постижение растёт на 12% медленнее.",
        unlock=ActivityLevel("carry_water", 6),
        start_attributes={"body": 8},
        start_levels={"carry_water": 2},
        modifiers={"insight_gain": -.12},
    ),
    OriginDefinition(
        "temple_scribe", "Храмовый переписчик",
        "Вырос среди чужих свитков и чужого молчания.",
        "Сутры и сверка глав открыты сразу.",
        "Тело растёт на 15% медленнее — детство прошло сидя.",
        unlock=ActivityLevel("copy_scriptures", 6),
        start_levels={"copy_scriptures": 2},
        modifiers={"body_gain": -.15},
    ),
    OriginDefinition(
        "healer_boy", "Помощник лекаря",
        "Знает запах десятка корней и умеет не мешать, когда режут.",
        "Начинает с травами в руках и знанием их свойств.",
        "Лекарю не платят: медь идёт на 12% хуже.",
        unlock=HasDiscovery("herb_apprentice"),
        start_resources={"herbs": 6},
        start_levels={"gather_herbs": 2, "sweep_clinic": 2},
        modifiers={"copper_yield": -.12},
    ),
    OriginDefinition(
        "caravan_stray", "Беспризорник караванного двора",
        "Вырос между колёс. Знает, кто платит, кто врёт и куда смотреть при погрузке.",
        "Разгрузка и счёт товара идут с ходу, медь на 10% лучше.",
        "Ни одной прочитанной книги: Постижение −8%.",
        unlock=ActivityLevel("unload_caravans", 5),
        start_levels={"unload_caravans": 3},
        modifiers={"copper_yield": .10, "insight_gain": -.08},
    ),
    OriginDefinition(
        "gravedigger_son", "Сын могильщика",
        "Ночной труд не пугает, а тишина за оградой кажется домашней.",
        "Кладбище и чтение имён привычны, Дух +3.",
        "Ци идёт неохотно: −10% на всю жизнь.",
        unlock=ActivityLevel("graveyard_watch", 5),
        start_attributes={"spirit": 3},
        start_levels={"graveyard_watch": 3},
        modifiers={"qi_gain": -.10},
    ),
    OriginDefinition(
        "boatman_child", "Дитя лодочника",
        "Плавать научился раньше, чем ходить. Задержку дыхания считает игрой.",
        "Пристань открыта сразу, Тело +6 и Ци +4.",
        "Читать не учили: Постижение −15%.",
        unlock=ActivityLevel("deep_dive", 5),
        start_attributes={"body": 6, "qi": 4},
        start_levels={"dock_work": 2},
        modifiers={"insight_gain": -.15},
    ),
    OriginDefinition(
        "ruined_sect_novice", "Послушник разорённой секты",
        "Секту сожгли, когда ему было девять. Уцелели два обрывка свитка.",
        "Начинает с двумя фрагментами смысла и Ци +10.",
        "Шрам меридианов: Ци растёт на 10% медленнее.",
        unlock=HasDiscovery("hidden_line"),
        start_attributes={"qi": 10},
        start_resources={"fragments": 2},
        modifiers={"qi_gain": -.10},
    ),
    OriginDefinition(
        "night_market_foundling", "Подкидыш ночного рынка",
        "Его вырастили те, кто не называет своих имён вслух.",
        "Начинает с полным кошелём меди.",
        "Дух глух к обрядам: −10%. Подворье секты закрыто на всю жизнь.",
        unlock=ActivityLevel("night_market", 3),
        start_resources={"copper": 140},
        modifiers={"spirit_gain": -.10},
    ),
    OriginDefinition(
        "herbalist_grandchild", "Внук травницы",
        "Различал корни на ощупь раньше, чем научился считать.",
        "Свойства трав известны сразу, ремесло лекаря идёт с разгона.",
        "Тело слабое от рождения: −18%.",
        unlock=ActivityLevel("herb_lore", 6),
        start_levels={"herb_lore": 3, "gather_herbs": 2},
        modifiers={"body_gain": -.18},
    ),
)


def origin_by_id(origins=ORIGINS) -> dict[str, OriginDefinition]:
    return {row.definition_id: row for row in origins}


# ---------------------------------------------------------------- layer C

@dataclass(frozen=True)
class SupportArtDefinition:
    definition_id: str
    name: str
    description: str
    activities: tuple[str, ...]


SUPPORT_ARTS = (
    SupportArtDefinition(
        "alchemy", "Лекарское искусство и алхимия",
        "Печь, пилюли и терпение. Меняет будущее Ядро на алхимический вариант.",
        ("gather_herbs", "sweep_clinic", "herb_lore", "brew_decoction", "refine_pill",
         "tend_furnace", "moonlight_herbs"),
    ),
    SupportArtDefinition(
        "scripts", "Талисманы и формации",
        "Тушь, знаки и разметка. Ведёт к печатям и грозовым ветвям.",
        ("copy_scriptures", "collate_chapters", "seal_reading", "grind_ink", "draw_talismans",
         "array_stakes"),
    ),
    SupportArtDefinition(
        "yin", "Погребальные обряды и Инь",
        "Лампа, имена и тишина. Открывает лунные и призрачные ветви.",
        ("graveyard_watch", "read_names", "grave_lamp", "listen_silence", "bone_washing",
         "incense_burning"),
    ),
    SupportArtDefinition(
        "trade", "Торговля и поиск редкостей",
        "Почти не растит героя, зато делает всё остальное дешевле.",
        ("count_goods", "courier_routes", "seek_rarities", "trade_herbs", "night_market"),
    ),
    SupportArtDefinition(
        "beast", "Звериная эссенция и закалка",
        "Кровь, дорога и риск. Питает телесные ветви.",
        ("caravan_guard", "beast_hunt", "dock_work", "deep_dive"),
    ),
)

PURE_ART = SupportArtDefinition(
    "pure", "Чистая практика",
    "Никакого ремесла — только сама культивация. Ровно и без вариантов.",
    (),
)

# Below this many combined levels the life has not really learned a craft.
#
# Counted over the whole profession, entry labour included: the boy who sweeps
# the physician's yard and gathers reeds for him is learning medicine, and the
# family that decides the doctrine is the one his hands know. Leaving the entry
# links out made the crafts unreachable — their deeper bars are gated behind
# levels in exactly those links, so a life paid for the whole chain and the
# doctrine still read "pure practice". The threshold rises with the wider count
# so that pure practice stays a real outcome: a life that gathers herbs in
# passing keeps it, a life that takes the trade loses it.
SUPPORT_ART_THRESHOLD = 8


def leading_support_art(levels: dict[str, int]) -> tuple[str, int]:
    """Which craft this life actually practised, and how deeply."""
    best_id, best_total = PURE_ART.definition_id, 0
    for art in SUPPORT_ARTS:
        total = sum(int(levels.get(row, 0)) for row in art.activities)
        if total > best_total:
            best_id, best_total = art.definition_id, total
    if best_total < SUPPORT_ART_THRESHOLD:
        return PURE_ART.definition_id, best_total
    return best_id, best_total


def support_art_by_id(art_id: str) -> SupportArtDefinition:
    return next((row for row in SUPPORT_ARTS if row.definition_id == art_id), PURE_ART)
