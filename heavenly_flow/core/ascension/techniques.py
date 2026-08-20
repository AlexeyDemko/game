"""Layer D — the main cultivation technique, and the Path × Craft matrix.

Two ideas live here.

**The technique is a ceiling, not a bonus.** Everyone starts with the Torn
Treatise of Three Breaths: it gathers Qi honestly and can carry a Golden Core,
but it physically cannot hold a Nascent Soul. To go further a life has to
*recover* a real technique out of meaning fragments — which means spending a
life on scribe work, swamp caches or a merchant's rarities instead of on the
attribute the next breakthrough is asking for. That is the whole decision.

**The matrix is a contract.** The chosen path and the craft actually practised
together decide the attainment: its name, its strength and its named weakness.
A new craft therefore always adds variants to existing paths instead of growing
a menu of its own. All twelve cells exist; none of them is strictly best.
"""

from __future__ import annotations

from dataclasses import dataclass, field


# --------------------------------------------------------------- techniques

@dataclass(frozen=True)
class TechniqueDefinition:
    definition_id: str
    name: str
    description: str
    # Highest realm index this technique can carry (4 = Nascent Soul).
    realm_cap: int
    # Highest attainment quality it can produce.
    quality_cap: int
    strength: str
    weakness: str
    family: str = ""
    modifiers: dict[str, float] = field(default_factory=dict)
    # Fragments burned to recover it.
    fragments: int = 5


BROKEN_TREATISE = TechniqueDefinition(
    "broken_treatise", "Оборванный трактат трёх выдохов",
    "Три страницы без начала и конца. Дыхание собирает Ци честно, но нести "
    "Зарождающуюся Душу этой техникой нельзя — её просто не на чём держать.",
    realm_cap=3, quality_cap=2,
    strength="Работает с первого дня и ничего не требует.",
    weakness="Потолок — Золотое ядро. Качество достижений не выше второго.",
    fragments=0,
)

TECHNIQUES = (
    BROKEN_TREATISE,
    TechniqueDefinition(
        "adamant_scripture", "Сутра Нерушимого костяка",
        "Восстановленная телесная техника: кости учатся держать не нагрузку, а само Дао.",
        realm_cap=4, quality_cap=3, family="adamant_body",
        strength="Снимает потолок и открывает третье качество любого телесного результата.",
        weakness="Требует пяти фрагментов смысла — жизни, потраченной на чужие свитки.",
    ),
    TechniqueDefinition(
        "jade_scripture", "Трактат Нефритового обращения",
        "Восстановленная техника Ци: поток идёт по кругу без единого разрыва.",
        realm_cap=4, quality_cap=3, family="jade_current",
        strength="Снимает потолок и удешевляет прорывы Ци.",
        weakness="Пять фрагментов смысла и зависимость от камней.",
        modifiers={"qi_gain": .08},
    ),
    TechniqueDefinition(
        "mirror_scripture", "Свиток Безмолвного отражения",
        "Восстановленная духовная техника: отражение перестаёт быть отражением.",
        realm_cap=4, quality_cap=3, family="silent_mirror",
        strength="Снимает потолок и ускоряет Постижение.",
        weakness="Пять фрагментов смысла и по-прежнему хрупкое тело.",
        modifiers={"insight_gain": .08},
    ),
    # ------------------------------------------------------------- гибриды
    TechniqueDefinition(
        "thunder_sacred_body", "Грозовое священное тело",
        "Стойка держит удар, меридианы ведут его дальше, а знак грома соединяет одно с другим.",
        realm_cap=4, quality_cap=3, family="hybrid",
        strength="Тело и Ци растут вместе: обе практики +18%.",
        weakness="Две дорогие подготовки, и безопасное окно прорыва вдвое уже.",
        modifiers={"body_gain": .18, "qi_gain": .18, "lifespan": -8},
        fragments=6,
    ),
    TechniqueDefinition(
        "reed_meridian", "Меридиан из тростника",
        "Полый стебель ведёт воздух так же, как меридиан ведёт Ци: без узлов и без усилия.",
        realm_cap=3, quality_cap=3, family="hybrid",
        strength="Ци дешевле на 45%, срок жизни +22 года.",
        weakness="Потолок навсегда — Золотое ядро. Зарождающейся Души этой техникой не будет.",
        modifiers={"qi_gain": .45, "lifespan": 22},
        fragments=3,
    ),
    TechniqueDefinition(
        "empty_pill", "Пустая пилюля",
        "Пустоту внутри печи можно очистить так же, как вещество, — и однажды съесть достигнутое.",
        realm_cap=4, quality_cap=3, family="hybrid",
        strength="Достижение можно обратить в Постижение и очки Дао — один раз за жизнь.",
        weakness="Ядро навсегда получает качество на ступень ниже.",
        modifiers={"core_quality": -1, "insight_gain": .12},
        fragments=4,
    ),
)


def technique_by_id(techniques=TECHNIQUES) -> dict[str, TechniqueDefinition]:
    return {row.definition_id: row for row in techniques}


FAMILY_TECHNIQUE = {
    "adamant_body": "adamant_scripture",
    "jade_current": "jade_scripture",
    "silent_mirror": "mirror_scripture",
}

# A hybrid is preferred over the plain family scripture when its clue has been
# understood. Order matters: the first match wins.
HYBRID_ORDER = ("thunder_sacred_body", "reed_meridian", "empty_pill")

# Гибрид не выдаётся за одну улику: игрок собирает вывод сам из нескольких
# независимых наблюдений, каждое из которых в отдельности выглядит мелочью.
# У Грозового священного тела их три — по числу вещей, которые оно соединяет:
# стойка держит удар, меридиан ведёт его дальше, знак грома связывает одно с
# другим. Остальным двум хватает двух.
HYBRID_DISCOVERY = {
    "thunder_sacred_body": ("thunder_talisman", "hidden_line", "storm_stance"),
    "reed_meridian": ("reed_song", "swamp_cache"),
    "empty_pill": ("empty_pill", "alchemy_current"),
}


# ------------------------------------------------------------------ matrix

# Support arts collapse into four doctrinal columns. Trade changes nothing about
# the doctrine — that is exactly its documented weakness — and beast essence
# feeds the same furnace alchemy does.
ART_COLUMNS = {
    "pure": "pure", "trade": "pure",
    "alchemy": "alchemy", "beast": "alchemy",
    "scripts": "scripts",
    "yin": "yin",
}

COLUMN_TITLES = {
    "pure": "Чистая практика",
    "alchemy": "Алхимия",
    "scripts": "Письмена и формации",
    "yin": "Инь",
}


@dataclass(frozen=True)
class MatrixCell:
    definition_id: str
    name: str
    foundation: tuple[str, str, str]
    core: tuple[str, str, str]
    soul: tuple[str, str, str]
    strength: str
    weakness: str
    modifiers: dict[str, float] = field(default_factory=dict)

    def names(self, kind: str) -> tuple[str, str, str]:
        return {"foundation": self.foundation, "core": self.core, "soul": self.soul}[kind]


MATRIX = {
    # ----------------------------------------------------------------- Тело
    ("adamant_body", "pure"): MatrixCell(
        "adamant_pure", "Алмазное основание",
        ("Основание Железных костей", "Основание Нефритового костяка", "Безупречное Алмазное основание"),
        ("Багровое ядро плоти", "Ядро Нефритовой крови", "Алмазное Золотое ядро"),
        ("Зародыш Истинной плоти", "Душа Вечного тела", "Алмазная Зарождающаяся Душа"),
        "Самый длинный срок жизни из всех результатов.",
        "Постижение ×0.82: сложные письмена даются с трудом.",
        {"lifespan": 10, "insight_gain": -.18},
    ),
    ("adamant_body", "alchemy"): MatrixCell(
        "adamant_blood", "Кровавая печь зверя",
        ("Основание Кровавой печи", "Печь Золотой крови", "Совершенная Кровавая печь"),
        ("Ядро Кипящей крови", "Ядро Золотой крови", "Нерушимое Ядро Печи"),
        ("Зародыш Звериной воли", "Душа Кровавого зверя", "Зарождающаяся Душа Печи"),
        "Тело растёт вдвое быстрее любого другого результата.",
        "Ядро выходит на ступень грязнее, и каждый прорыв просит крови.",
        {"body_gain": .5, "core_quality": -1},
    ),
    ("adamant_body", "scripts"): MatrixCell(
        "adamant_star", "Тело звёздных печатей",
        ("Основание Звёздных печатей", "Тело Звёздных печатей", "Печатное тело Небесной карты"),
        ("Ядро Печатной плоти", "Ядро Звёздной карты", "Совершенное Ядро Печатей"),
        ("Зародыш Печатей", "Душа Звёздной карты", "Зарождающаяся Душа Небесных печатей"),
        "Лучшая Душа среди телесных результатов: печати держат её вместо плоти.",
        "Тело растёт на 20% медленнее — знаки режут по живому.",
        {"soul_quality": 1, "body_gain": -.20},
    ),
    ("adamant_body", "yin"): MatrixCell(
        "adamant_ghost", "Путь Голодного призрака",
        ("Основание Голодного призрака", "Основание Ненасытности", "Совершенное Основание Голода"),
        ("Ядро Ненасытности", "Ядро Голодной плоти", "Совершенное Ядро Голода"),
        ("Зародыш Призрака", "Призрачная душа Голода", "Зарождающаяся Душа Голодного призрака"),
        "Старт вдвое быстрее: голод не знает усталости.",
        "Срок жизни −25 лет, и Ядро всегда нестабильно.",
        {"activity_speed": .4, "lifespan": -25, "core_quality": -1},
    ),
    # ------------------------------------------------------------------- Ци
    ("jade_current", "pure"): MatrixCell(
        "jade_pure", "Пять кругов Нефрита",
        ("Основание Текучей Ци", "Нефритовое основание", "Безупречное основание Пяти фаз"),
        ("Бледное внутреннее ядро", "Нефритовое Золотое ядро", "Совершенное Ядро Пяти фаз"),
        ("Зародыш Дыхания", "Нефритовая младенческая душа", "Зарождающаяся Душа Пяти фаз"),
        "Эталон: ничего выдающегося и ничего сломанного.",
        "И ровно поэтому — ни одного преимущества над специалистом.",
        {},
    ),
    ("jade_current", "alchemy"): MatrixCell(
        "jade_cauldron", "Котёл Дерева и Огня",
        ("Основание Котла", "Основание Дерева и Огня", "Совершенное Основание Котла"),
        ("Ядро Древесного пламени", "Ядро Дерева и Огня", "Совершенное Ядро Котла"),
        ("Зародыш Пламени", "Душа Древесного огня", "Зарождающаяся Душа Котла"),
        "Пилюли действуют вдвое сильнее: подготовка окупается дважды.",
        "Риск примеси — качество Ядра на ступень ниже без чистой пилюли.",
        {"pill_power": 1.0, "core_quality": -1},
    ),
    ("jade_current", "scripts"): MatrixCell(
        "jade_thunder", "Грозовой меридиан",
        ("Основание Грозового меридиана", "Грозовое основание", "Совершенное Грозовое основание"),
        ("Ядро Грозового круга", "Грозовое Золотое ядро", "Совершенное Ядро Грозы"),
        ("Зародыш Грома", "Грозовая младенческая душа", "Зарождающаяся Душа Грозы"),
        "Культивация +30%: гроза не ждёт.",
        "Безопасное окно прорыва вдвое уже — срок жизни короче на 12 лет.",
        {"cultivation_speed": .30, "lifespan": -12},
    ),
    ("jade_current", "yin"): MatrixCell(
        "jade_cold_moon", "Холодный лунный поток",
        ("Основание Холодной луны", "Лунное основание", "Совершенное Основание Холодной луны"),
        ("Ядро Холодной луны", "Лунное Золотое ядро", "Совершенное Ядро Луны"),
        ("Зародыш Луны", "Лунная младенческая душа", "Зарождающаяся Душа Холодной луны"),
        "Закрытый прогресс ×1.6: поток идёт и без хозяина.",
        "Эмоции стираются — награда Дао за первые свершения вдвое меньше.",
        {"offline_power": .6, "firsts_penalty": .5},
    ),
    # ------------------------------------------------------------------ Дух
    ("silent_mirror", "pure"): MatrixCell(
        "mirror_pure", "Пустое сердце",
        ("Основание Тихой мысли", "Зеркальное основание", "Безупречное основание Пустого сердца"),
        ("Призрачное ядро", "Ядро Лунного зеркала", "Совершенное Ядро Пустоты"),
        ("Зародыш Сознания", "Зеркальная младенческая душа", "Безмолвная Зарождающаяся Душа"),
        "Самое дешёвое Постижение в игре.",
        "Тело ×0.7: охота и охрана закрыты навсегда.",
        {"insight_gain": .2, "body_gain": -.3},
    ),
    ("silent_mirror", "alchemy"): MatrixCell(
        "mirror_moon_dream", "Лунное зеркало снов",
        ("Основание Лунного сна", "Сновидческое основание", "Совершенное Основание Лунного сна"),
        ("Ядро Лунного сна", "Сновидческое ядро", "Совершенное Ядро Снов"),
        ("Зародыш Сна", "Душа Лунного сна", "Зарождающаяся Душа Снов"),
        "Лучший закрытый прогресс: работа продолжается во сне.",
        "Активная игра идёт ×0.85 — путь для того, кто закрывает окно.",
        {"offline_power": .9, "cultivation_speed": -.15},
    ),
    ("silent_mirror", "scripts"): MatrixCell(
        "mirror_heaven_script", "Небесное зеркало письмен",
        ("Основание Небесных письмен", "Письменное зеркало", "Совершенное Основание Небесных письмен"),
        ("Ядро Небесных письмен", "Зеркальное ядро письмен", "Совершенное Ядро Письмен"),
        ("Зародыш Письмен", "Душа Небесного зеркала", "Зарождающаяся Душа Небесных письмен"),
        "Видит точные условия любой услышанной тайны — слухи сразу становятся понятыми.",
        "Жёсткий предел тела: выше 400 практика ломается.",
        {"reveal_rumors": 1.0, "body_gain": -.35},
    ),
    ("silent_mirror", "yin"): MatrixCell(
        "mirror_lamp", "Лампа десяти тысяч имён",
        ("Основание Десяти тысяч имён", "Ламповое основание", "Совершенное Основание Имён"),
        ("Ядро Десяти тысяч имён", "Ламповое ядро", "Совершенное Ядро Имён"),
        ("Зародыш Имени", "Душа Десяти тысяч имён", "Зарождающаяся Душа Лампы"),
        "Живёт как душа ещё 30 лет после того, как тело кончилось.",
        "Несовместима с чистой Ци: дыхание на рассвете даёт ×0.4.",
        {"lifespan": 30, "qi_gain": -.4},
    ),
}


# Обратный ключ: по клетке — её ремесленный столбец. Нужен слою картинки,
# который рисует печать: форму задаёт путь, а всё остальное — ремесло.
CELL_COLUMN = {cell.definition_id: column for (_, column), cell in MATRIX.items()}


def matrix_cell(path_id: str, art_id: str) -> MatrixCell | None:
    column = ART_COLUMNS.get(art_id, "pure")
    return MATRIX.get((path_id, column))
