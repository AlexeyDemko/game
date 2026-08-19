"""Activity definitions.

Every bar must justify itself: it either opens a later node, produces a counter
another branch needs, changes a breakthrough requirement, reveals a technique,
or grants a legacy. A bar that only adds a number does not belong here.

Two rules shape the tree:

* every profession forks at least once, because a straight chain is a queue and
  not a decision — the fork always trades one kind of value for another
  (blood versus stones, strength now versus time later, statistics versus clues);
* nothing here is strictly better than a sibling. If a later node has a bigger
  number, it also costs a counter somebody else wanted.

Roughly fifty definitions exist; a single life sees eighteen to twenty-eight of
them. The invisible remainder is what makes the next life a different game.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from core.ascension.conditions import ActivityLevel, All, Condition, HasDiscovery, LifeWithout

# Which tab an activity belongs to. The interface splits by intent, not by the
# internal category, so crafts and shady work sit next to honest labour.
CATEGORY_TABS = {
    "livelihood": "worldly",
    "craft": "worldly",
    "trade": "worldly",
    "shady": "worldly",
    "cultivation": "cultivation",
    "body_path": "cultivation",
    "qi_path": "cultivation",
    "soul_path": "cultivation",
    "hidden": "cultivation",
}

CATEGORY_TITLES = {
    "livelihood": "МИРСКОЙ ТРУД",
    "craft": "РЕМЁСЛА И ОБРЯДЫ",
    "trade": "ТОРГОВЛЯ",
    "shady": "ТЁМНЫЕ ДЕЛА",
    "cultivation": "ОБЩИЕ ПРАКТИКИ",
    "body_path": "ПРАКТИКИ АЛМАЗНОГО ТЕЛА",
    "qi_path": "ПРАКТИКИ НЕФРИТОВОГО ПОТОКА",
    "soul_path": "ПРАКТИКИ БЕЗМОЛВНОГО ЗЕРКАЛА",
    "hidden": "СКРЫТЫЕ ПРАКТИКИ",
}

CATEGORY_ORDER = ("livelihood", "craft", "trade", "shady", "cultivation", "hidden", "body_path", "qi_path", "soul_path")


@dataclass(frozen=True)
class ActivityDefinition:
    definition_id: str
    category: str
    name: str
    description: str
    base_seconds: float
    gains: dict[str, float]
    unlock_realm: int = 0
    requirements: dict[str, float] = field(default_factory=dict)
    costs: dict[str, float] = field(default_factory=dict)
    effect: str = ""
    paths: tuple[str, ...] = ()
    # Graph metadata: what practising this bar eventually makes possible.
    unlocks: tuple[str, ...] = ()
    # Extra declarative gate on top of realm/requirements.
    condition: Condition | None = None
    # A bar that does not exist until its clue is found. Until the discovery is
    # understood the player sees only the silhouette line below.
    revealed_by: str = ""
    rumor: str = ""
    # Free-text price of walking this branch, shown under the bar.
    price: str = ""
    # Some work burns life faster than the calendar does.
    ageing: float = 1.0
    # A door that closes behind you: the flag is raised on the first cycle.
    sets_flag: str = ""

    @property
    def tab(self) -> str:
        return CATEGORY_TABS.get(self.category, "cultivation")


def _needs(*conditions: Condition) -> Condition:
    return All(*conditions)


ACTIVITIES = (
    # ------------------------------------------------------ шесть начал бедняка
    ActivityDefinition(
        "carry_water", "livelihood", "Носить воду",
        "Тяжёлое коромысло кормит тело и даёт медяки.", 6,
        {"copper": 4, "body": .24}, effect="Уровни усиливают доход от труда.",
        unlocks=("gather_herbs", "dock_work"),
    ),
    ActivityDefinition(
        "copy_scriptures", "livelihood", "Переписывать сутры",
        "Заработок приучает ум удерживать длинные формулы.", 10,
        {"copper": 5, "insight": .48, "spirit": .035}, effect="Уровни ускоряют постижение.",
        unlocks=("collate_chapters", "scripture_recitation", "seal_reading"),
    ),
    ActivityDefinition(
        "gather_herbs", "livelihood", "Собирать горький тростник",
        "Искать травы на сырых берегах и продавать лекарю.", 13,
        {"copper": 11, "herbs": 2, "body": .14}, requirements={"body": 3},
        effect="Единственный ранний источник трав.",
        unlocks=("brew_decoction", "trade_herbs"),
    ),
    ActivityDefinition(
        "sweep_clinic", "livelihood", "Подметать двор лекаря",
        "Работа за гроши, зато руки сами запоминают, что где сушится.", 8,
        {"copper": 5, "herbs": .35, "insight": .18},
        effect="Ведёт к ученичеству лекаря.",
        unlocks=("herb_lore",),
    ),
    ActivityDefinition(
        "unload_caravans", "livelihood", "Разгружать караваны",
        "Чужие тюки тяжелы, но у костров говорят о дальних местах.", 9,
        {"copper": 8, "body": .3},
        effect="Открывает охрану, торговлю и слухи.",
        unlocks=("count_goods", "caravan_guard"),
    ),
    ActivityDefinition(
        "graveyard_watch", "livelihood", "Сторожить кладбище",
        "Ночь длинная, платят мало, зато никто не мешает слушать.", 11,
        # Сторож не только слушает: ночь целиком принадлежит ему, и мысль в ней
        # успевает пройти до конца. Без этой крохи Постижения ветвь Инь не
        # платит вообще ничего до Основания — Дух в первых двух царствах не
        # спрашивают, и жизнь, выбравшая обряды, теряет её впустую.
        {"copper": 6, "spirit": .22, "insight": .18},
        effect="Даёт Дух и ведёт к погребальным обрядам.",
        unlocks=("read_names",),
        price="Ветвь Инь портит совместимость с чистыми техниками Ци.",
    ),

    # --------------------------------------------------------- тяжёлый труд
    ActivityDefinition(
        "dock_work", "livelihood", "Работать на пристани",
        "Мокрые доски, чужие лодки и постоянный счёт мешкам.", 12,
        {"copper": 18, "body": .5}, requirements={"body": 12},
        effect="Повышает доход физического труда, открывает ныряние.",
        unlocks=("deep_dive", "sect_labour"),
    ),
    ActivityDefinition(
        "caravan_guard", "livelihood", "Охранять караван",
        "Опасный, но прибыльный труд для доказавших силу.", 18,
        {"copper": 28, "body": .4}, requirements={"body": 18},
        effect="Уровни усиливают телесные практики; ведёт к охоте.",
        unlocks=("beast_hunt",),
    ),
    ActivityDefinition(
        "sect_labour", "livelihood", "Работать на подворье секты",
        "Таскать камень для чужих формаций. Платят обломками, а не медью.", 16,
        {"copper": 7, "spirit_stones": .28, "body": .3},
        unlock_realm=1, requirements={"body": 25},
        condition=LifeWithout("night_market_known"),
        effect="Духовные камни без торговли — но лицо запоминают.",
        price="Секта запоминает лицо: ночной рынок закроется навсегда.",
        sets_flag="sect_known",
    ),
    ActivityDefinition(
        "beast_hunt", "livelihood", "Охотиться на слабых зверей",
        "Выследить, загнать и не дать себя убить. Кровь сцеживают на месте.", 22,
        {"copper": 34, "beast_blood": 1, "body": .9},
        requirements={"body": 70}, costs={"herbs": 2, "copper": 15},
        condition=HasDiscovery("beast_blood_trade"),
        effect="Единственный источник звериной крови.",
        unlocks=("blood_furnace",),
        price="Каждая охота съедает травы и может стоить лет жизни.",
    ),

    # -------------------------------------------------------------- письмена
    ActivityDefinition(
        "collate_chapters", "craft", "Сверять повреждённые главы",
        "Два списка одной сутры расходятся в одном знаке. Который верен?", 14,
        {"copper": 7, "insight": .9, "fragments": .35},
        requirements={"insight": 22}, condition=_needs(ActivityLevel("copy_scriptures", 3)),
        effect="Главный источник фрагментов смысла — того, чем восстанавливают технику.",
        unlocks=("grind_ink",),
    ),
    ActivityDefinition(
        "seal_reading", "craft", "Читать печати на воротах",
        "Старые печати ставили не для красоты — они держат что-то на месте.", 12,
        {"insight": 1.05, "spirit": .05}, requirements={"insight": 30},
        condition=_needs(ActivityLevel("copy_scriptures", 3)),
        effect="Открывает малые формации.",
        unlocks=("array_stakes",),
    ),
    ActivityDefinition(
        "grind_ink", "craft", "Растирать духовную тушь",
        "Сажа, травяной сок и капля звериной эссенции — иначе знак не держится.", 18,
        {"spirit_ink": 1, "insight": .5}, costs={"herbs": 2, "copper": 14, "beast_blood": .15},
        condition=HasDiscovery("spirit_ink"),
        effect="Тушь нужна для талисманов и печатей.",
        unlocks=("draw_talismans",),
        price="Требует хотя бы каплю звериной крови.",
    ),
    ActivityDefinition(
        "draw_talismans", "craft", "Чертить талисманы",
        "Один знак, одно дыхание. Дрогнула рука — бумага мертва.", 22,
        {"talismans": 1, "insight": 1.1}, unlock_realm=1, requirements={"insight": 90},
        costs={"spirit_ink": 2, "copper": 25},
        condition=_needs(ActivityLevel("grind_ink", 1)),
        effect="Талисман снимает одно требование большого прорыва.",
        unlocks=("thunder_talisman_drawing",),
    ),
    ActivityDefinition(
        "array_stakes", "craft", "Ставить малые формации",
        "Четыре колышка и верный отсчёт шагов удерживают Ци на месте.", 20,
        {"insight": 1.7, "spirit": .35}, unlock_realm=1,
        costs={"spirit_stones": .35, "copper": 18},
        condition=_needs(ActivityLevel("seal_reading", 4)),
        effect="Формация замедляет старение во время подготовки прорыва.",
        price="Ест духовные камни, которых и так мало.",
    ),

    # ------------------------------------------------------ лекарское искусство
    ActivityDefinition(
        "herb_lore", "craft", "Различать свойства трав",
        "Один и тот же корень лечит и убивает — вопрос в том, когда его срезали.", 12,
        {"herbs": 1.3, "copper": 3, "insight": .25},
        condition=HasDiscovery("herb_apprentice"),
        effect="Больше трав с той же охапки; ведёт к пилюлям и ночным травам.",
        unlocks=("refine_pill", "moonlight_herbs"),
    ),
    ActivityDefinition(
        "brew_decoction", "craft", "Варить отвар укрепления",
        "Превратить смертную медь и травы в несколько капель полезной эссенции.", 16,
        {"body": 1.2, "qi": 5.2}, unlock_realm=1, requirements={"insight": 15},
        costs={"copper": 18, "herbs": 1},
        effect="Дешёвая конвертация мирского труда в раннюю культивацию.",
    ),
    ActivityDefinition(
        "refine_pill", "craft", "Очищать пилюлю",
        "Отвар выпаривают до одного тёмного шарика, который не портится.", 22,
        {"pills": 1, "insight": .6}, unlock_realm=1,
        costs={"herbs": 4, "copper": 30},
        condition=_needs(ActivityLevel("herb_lore", 3)),
        effect="Пилюля даёт запас ошибки на большом прорыве.",
        unlocks=("tend_furnace",),
    ),
    ActivityDefinition(
        "tend_furnace", "craft", "Наблюдать за печью",
        "Ничего не делать шесть часов подряд и не отвести глаз от пламени.", 20,
        {"insight": 2.0, "qi": 1.4, "spirit": .18},
        condition=_needs(ActivityLevel("refine_pill", 3)),
        effect="Даёт Постижение Огня и открывает алхимический вариант Ядра.",
    ),
    ActivityDefinition(
        "moonlight_herbs", "craft", "Собирать травы при луне",
        "Те же берега, но срезанное до рассвета пахнет иначе.", 17,
        {"herbs": 2.6, "spirit": .14},
        condition=_needs(ActivityLevel("herb_lore", 2)),
        effect="Сырьё для благовоний и лунной ветви.",
        unlocks=("incense_burning",),
        price="Ночная работа: цикл дольше, меди не приносит.",
    ),
    ActivityDefinition(
        "incense_burning", "craft", "Возжигать сонные благовония",
        "Дым стелется по полу, и сон становится продолжением работы.", 19,
        {"spirit": 1.5, "insight": .75}, costs={"herbs": 3},
        condition=_needs(ActivityLevel("moonlight_herbs", 4)),
        effect="Ключ к Лунному зеркалу снов.",
        price="Тело слабеет: сон вместо движения.",
    ),

    # -------------------------------------------------------------- торговля
    ActivityDefinition(
        "count_goods", "trade", "Считать товар",
        "Чужие ошибки в счёте — это твоя доля, если заметить их первым.", 13,
        {"copper": 17, "insight": .22},
        condition=_needs(ActivityLevel("unload_caravans", 3)),
        effect="Снижает потери при любом обмене.",
        unlocks=("trade_herbs", "seek_rarities", "courier_routes"),
    ),
    ActivityDefinition(
        "trade_herbs", "trade", "Менять травы на камни",
        "Секта платит обломками духовных камней за лекарства.", 20,
        {"spirit_stones": 2, "insight": .3}, unlock_realm=1, requirements={"insight": 12},
        costs={"herbs": 3}, effect="Уровни повышают ценность заработков.",
    ),
    ActivityDefinition(
        "courier_routes", "trade", "Возить письма между лавками",
        "Ничего не зарабатывает, кроме того, что слышит по дороге.", 15,
        {"copper": 15, "insight": .38},
        condition=_needs(ActivityLevel("count_goods", 2)),
        effect="Слухи приходят заметно раньше срока.",
        unlocks=("night_market",),
    ),
    ActivityDefinition(
        "seek_rarities", "trade", "Искать редкости",
        "У третьего прилавка сегодня лежит то, чего вчера не было.", 26,
        {"spirit_stones": 1.3, "herbs": 3, "insight": .45, "fragments": .2},
        unlock_realm=1, costs={"copper": 130},
        condition=_needs(ActivityLevel("count_goods", 4)),
        effect="Превращает медь в редкое сырьё — но по недешёвой цене.",
    ),

    # ------------------------------------------------------------ тёмные дела
    ActivityDefinition(
        "night_market", "shady", "Ночной рынок",
        "Здесь не спрашивают имени и не удивляются тому, что ты принёс.", 24,
        {"copper": 42, "spirit_stones": .32, "spirit": .12}, unlock_realm=1,
        condition=_needs(ActivityLevel("courier_routes", 4), LifeWithout("sect_known")),
        effect="Дешёвые редкости и запретные сведения.",
        price="Подворье секты закроется навсегда, а ортодоксальные техники потеряют часть качества.",
        sets_flag="night_market_known",
    ),

    # ---------------------------------------------------- погребальные обряды
    ActivityDefinition(
        "read_names", "craft", "Читать имена умерших",
        "Вслух, по одному в ночь. К третьему десятку они начинают отвечать.", 13,
        {"spirit": .6, "insight": .5, "copper": 4},
        condition=_needs(ActivityLevel("graveyard_watch", 3)),
        effect="Ведёт к лампе и к омовению костей.",
        unlocks=("grave_lamp", "bone_washing"),
    ),
    ActivityDefinition(
        "grave_lamp", "craft", "Зажигать погребальную лампу",
        "Огонь горит ровно там, где живому стоять не следует.", 18,
        # Лампа горит на масле, а не на травах. Прежняя цена требовала от
        # сторожа кладбища сырья, которое родится только в лекарской ветви, —
        # и вся ветвь Инь молча упиралась в стену за первым же обрядом.
        {"spirit": 1.5, "insight": .25}, costs={"copper": 22},
        condition=HasDiscovery("grave_lamp_rite"),
        effect="Открывает Безмолвное зеркало раньше обычного.",
        unlocks=("listen_silence",),
        price="Следы Инь мешают чистой Ци.",
    ),
    ActivityDefinition(
        "listen_silence", "craft", "Слушать тишину могил",
        "Не молитва и не медитация. Просто перестать быть громче места.", 21,
        {"spirit": 2.7, "insight": 1.0},
        condition=_needs(ActivityLevel("grave_lamp", 4)),
        effect="Самый сильный ранний источник Духа.",
        price="Чистые практики Ци теряют ступень качества.",
    ),
    ActivityDefinition(
        "bone_washing", "craft", "Омывать кости",
        "Родня платит, чтобы это делал кто-то другой. Руки помнят каждую.", 20,
        # Порог стоял выше, чем может дать сама ветвь: обряды растят Дух, а
        # вход в единственный узел, где растёт и Тело, требовал Тела со стороны.
        {"body": 1.5, "spirit": 1.0}, requirements={"body": 25},
        condition=_needs(ActivityLevel("read_names", 3)),
        effect="Единственный узел, где Тело и Инь растут вместе.",
        price="Вход в запретную ветвь: путь обратно дороже.",
    ),

    # ------------------------------------------------------- общие практики
    ActivityDefinition(
        "horse_stance", "cultivation", "Стойка каменного моста",
        "Ноги дрожат, но кости учатся держать нагрузку.", 7,
        {"body": .86}, effect="Ключ к пути тела; ускоряет закалку.",
        unlocks=("caravan_guard", "meridian_cycle"),
    ),
    ActivityDefinition(
        "tendon_pulling", "cultivation", "Растягивать сухожилия",
        "Скучно, больно и совершенно незрелищно. Без этого стойка ломает колени.", 6,
        {"body": .34},
        effect="Каждый уровень ускоряет все телесные практики.",
        unlocks=("horse_stance",),
    ),
    ActivityDefinition(
        "dawn_breath", "cultivation", "Дыхание на рассвете",
        "Ловить крохи свободной Ци, пока мир не проснулся.", 8,
        {"qi": 1.0}, effect="Ключ к пути Ци; ускоряет культивацию.",
        unlocks=("meridian_cycle",),
    ),
    ActivityDefinition(
        "meridian_cycle", "cultivation", "Малый круг меридианов",
        "Провести Ци через открытые заставы и вернуть в даньтянь.", 13,
        {"qi": 2.2, "body": .13}, requirements={"qi": 12, "body": 7},
        effect="Уровни ускоряют циркуляцию Ци.",
        unlocks=("five_phase_contemplation",),
    ),
    ActivityDefinition(
        "water_gazing", "cultivation", "Смотреть на воду до сумерек",
        "Ничего не приносит и ничего не стоит. Мысль оседает сама.", 16,
        {"insight": .55, "spirit": .1},
        effect="Самый ранний источник Духа, доступный без кладбища.",
        unlocks=("silent_sitting",),
    ),
    ActivityDefinition(
        "silent_sitting", "cultivation", "Безмолвное сидение",
        "Отличать собственную мысль от чужого шума ещё до того, как сядешь у зеркала.", 12,
        {"spirit": .75, "insight": .35}, requirements={"insight": 18},
        effect="Основа духовного пути и обеих зеркальных ветвей.",
        unlocks=("mirror_meditation",),
    ),
    ActivityDefinition(
        "scripture_recitation", "cultivation", "Повторять сутру вслух",
        "Тот же текст, но голосом. Смысл держится иначе, чем на бумаге.", 14,
        {"insight": .9, "spirit": .35},
        condition=_needs(ActivityLevel("copy_scriptures", 4)),
        effect="Мост между писцовым делом и духовной практикой.",
    ),
    ActivityDefinition(
        "deep_dive", "cultivation", "Ныряние на задержке",
        "Под водой воздуха нет, а Ци есть. Тело узнаёт это быстрее ума.", 15,
        {"body": .95, "qi": 1.5}, requirements={"body": 30},
        condition=_needs(ActivityLevel("dock_work", 3)),
        effect="Редкая практика, растящая Тело и Ци одновременно.",
        price="Каждый цикл стоит здоровья: старение ускоряется на 8%.",
        ageing=1.08,
    ),
    ActivityDefinition(
        "five_phase_contemplation", "cultivation", "Созерцание пяти фаз",
        "Наблюдать круг рождения и преодоления стихий.", 17,
        {"insight": 1.3, "qi": .46, "spirit": .09}, requirements={"insight": 8, "qi": 20},
        effect="Ключ к пути души; усиливает опыт занятий.",
        unlocks=("foundation_weaving",),
    ),
    ActivityDefinition(
        "foundation_weaving", "cultivation", "Ткать духовное основание",
        "Связывать тело, Ци и мысль в несущую платформу.", 18,
        {"qi": 8.0, "insight": 2.0, "spirit": .6}, unlock_realm=2,
        effect="Общая подготовка качества основания.",
    ),

    # ----------------------------------------------------------- скрытые дела
    ActivityDefinition(
        "swamp_cache", "hidden", "Болотный тайник",
        "Гнилой шест воткнут не ветром. Под ним, в иле, чужой свёрток.", 24,
        {"herbs": 6, "copper": 30, "spirit_stones": .2, "fragments": .5},
        revealed_by="swamp_cache",
        rumor="В тростнике у старой протоки стоит шест, вбитый чьей-то рукой.",
        effect="Тайник отдаёт больше, чем стоит день сбора.",
        price="Однажды за свёртком придёт тот, кто его прятал.",
    ),
    ActivityDefinition(
        "reed_meridian_breathing", "hidden", "Дышать через полый стебель",
        "Свирель из тростника поёт, если дуть в неё на рассвете у воды.", 20,
        {"qi": 3.4, "body": .2},
        revealed_by="reed_song",
        rumor="Полый стебель поёт сам, если поднести его к воде до света.",
        effect="Самая дешёвая Ци в игре — для того, кто не бросил тростник.",
        price="Нищая техника: далеко на ней не уйти.",
    ),
    ActivityDefinition(
        "thunder_talisman_drawing", "hidden", "Чертить талисман грома",
        "Знак не держится на бумаге. Он держится на воздухе над ней.", 26,
        {"talismans": 2, "insight": 1.4}, costs={"spirit_ink": 3, "copper": 40},
        revealed_by="thunder_talisman",
        rumor="Один из знаков в старом списке не ложится на бумагу.",
        effect="Талисман грома — первая улика скрытого гибрида.",
        price="Три части туши за один лист.",
    ),

    # ------------------------------------------------------- практики путей
    ActivityDefinition(
        "marrow_tempering", "body_path", "Омывать костный мозг",
        "Гнать жар сквозь кости, пока грязь смертного тела не выгорит.", 18,
        {"body": 8.2, "spirit": .3, "spirit_stones": .04}, unlock_realm=2,
        paths=("adamant_body",), effect="Сильно ускоряет путь тела и продлевает жизнь.",
        unlocks=("blood_furnace",),
    ),
    ActivityDefinition(
        "blood_furnace", "body_path", "Разжигать печь крови",
        "Сердце становится горном для плоти и золотой крови.", 24,
        {"body": 18, "qi": 4.0, "spirit": 1.0, "spirit_stones": .05}, unlock_realm=3,
        paths=("adamant_body",), effect="Создаёт Алмазное ядро тела.",
        unlocks=("undying_embryo",),
    ),
    ActivityDefinition(
        "undying_embryo", "body_path", "Взращивать бессмертный зародыш",
        "Собрать волю каждой клетки в едином духовном теле.", 30,
        {"body": 30, "qi": 8.0, "spirit": 6.0}, unlock_realm=4,
        paths=("adamant_body",), effect="Укрепляет телесную Зарождающуюся Душу.",
    ),
    ActivityDefinition(
        "five_phase_circuit", "qi_path", "Большой круг пяти фаз",
        "Уравновесить пять потоков в едином обращении.", 18,
        {"qi": 12, "insight": 2.2, "spirit_stones": .04}, unlock_realm=2,
        paths=("jade_current",), effect="Сильно ускоряет путь чистой Ци.",
        unlocks=("core_refining",),
    ),
    ActivityDefinition(
        "core_refining", "qi_path", "Огранять Золотое ядро",
        "Сжимать примеси прочь, грань за гранью.", 24,
        {"qi": 30, "spirit": 3.0, "insight": 3.0, "spirit_stones": .05}, unlock_realm=3,
        paths=("jade_current",), effect="Повышает качество Нефритового ядра.",
        unlocks=("nascent_breath",),
    ),
    ActivityDefinition(
        "nascent_breath", "qi_path", "Дыхание младенческой души",
        "Научить внутренний образ дышать отдельно от тела.", 30,
        {"qi": 40, "spirit": 10, "insight": 4.0}, unlock_realm=4,
        paths=("jade_current",), effect="Взращивает Душу Пяти фаз.",
    ),
    ActivityDefinition(
        "mirror_meditation", "soul_path", "Медитация пустого зеркала",
        "Отличать собственную мысль от отражённого шума мира.", 18,
        {"insight": 7.0, "spirit": 3.0, "spirit_stones": .04}, unlock_realm=2,
        paths=("silent_mirror",), effect="Сильно ускоряет духовный путь.",
        unlocks=("dream_soul_forge",),
    ),
    ActivityDefinition(
        "dream_soul_forge", "soul_path", "Ковать душу во сне",
        "Сохранять ясность, пока тело погружено в сон.", 24,
        {"spirit": 11, "insight": 10, "qi": 3.0, "spirit_stones": .05}, unlock_realm=3,
        paths=("silent_mirror",), effect="Создаёт Зеркальное ядро сознания.",
        unlocks=("soul_awakening",),
    ),
    ActivityDefinition(
        "soul_awakening", "soul_path", "Пробуждать истинный образ",
        "Отражение поднимается из моря сознания и открывает глаза.", 30,
        {"spirit": 25, "insight": 18}, unlock_realm=4,
        paths=("silent_mirror",), effect="Взращивает Безмолвную Душу.",
    ),
)


def activity_by_id(activities=ACTIVITIES) -> dict[str, ActivityDefinition]:
    return {row.definition_id: row for row in activities}
