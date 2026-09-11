"""Content of the MeCultivate prototype: map, terrain, waypoints, time knobs.

Data, not logic. Every number here is expected to be retuned in P3 after a live
run, so they sit in one file behind stable ids instead of being spread through
the rules.
"""

from __future__ import annotations

from dataclasses import dataclass

from core.mecultivate.definitions import flaw as _flaw

from core.mecultivate.prototype_world import WorldPressure

DAYS_PER_YEAR = 365

# One real second is one game day. There is no speed multiplier anywhere in the
# prototype: a multiplier turns the road into a loading screen, and then the
# test measures the interface instead of the world. The only way to move faster
# is to become faster inside the world.
DAYS_PER_REAL_SECOND = 1.0
# Множителя больше нет: работа идёт с той же скоростью, что и дорога. Двойной
# ход делал заход в восемнадцать минут, и лестница работ проходилась за
# полторы — уровень открывался раньше, чем игрок успевал прочитать, за что.
ACTIVITY_DAYS_PER_REAL_SECOND = 1.0
TICK_DAYS = 0.25

START_AGE_YEARS = 18

# THE knob for the price of time. A demo at the usual sixty-year lifespan costs
# about one percent of a life and proves nothing, so the flaw shortens the
# outlook to make days legible. Raising it after the first live run is this one
# line: nothing else hardcodes the number, and PrototypeState takes it as an
# argument.
EXPECTED_LIFESPAN_YEARS = 24

# What a found answer to the flaw is worth. Applied once, in P2.
# Save-schema v1 used this ceiling for the bell/grove trial.  New lives gain
# lifespan from an actual stage receipt; the value remains for migration only.
LIFESPAN_AFTER_BODY_ANSWER_YEARS = 34

STARTING_SUPPLIES = 45

# Содержание: герой ест каждый день, где бы он ни был.
#
# Раньше припасы уходили только в дороге, по одному на двенадцать дней. Из-за
# этого за жизнь можно было заработать вчетверо больше, чем в игре вообще было
# на что потратить, и работа была не решением, а формальностью. Теперь плата за
# день жизни — единственный постоянный расход, и он сравним с платой самой
# дешёвой работы: «Чинить сети» — это ровно выживание, а каждая следующая
# ступень лестницы покупает свободные дни.
UPKEEP_PER_DAY = 0.8

# Дорога дороже: своё несёшь с собой, местного стола нет.
ROAD_UPKEEP_FACTOR = 1.35

# Знание переправ и хорошая снасть удешевляют дорогу, а не жизнь вообще.
ROAD_RELIEF_PER_FORDCRAFT_LEVEL = 0.08
ROAD_RELIEF_FLOOR = 0.35

# Занятия, снятые с поверхности насовсем. Не заменены работой — просто
# перестали иметь роль. «Собрать дорожный запас» был двадцатью шестью днями
# ради пятидесяти пяти припасов и непонятно зачем; короба теперь покупают в
# лавке, и подработка осталась без смысла.
RETIRED_ACTIVITIES: frozenset[str] = frozenset({"reed_salt_stores"})

# Голодный день сгорает вдвое: припасов нет, а срок идёт всё равно.
HUNGER_LIFE_FACTOR = 1.0

# Занятия, которые кормят сами себя. Пока герой ищет пропитание, он его и ест:
# награда в конце — это то, что удалось унести сверх съеденного. Без этого
# правила последняя опора застрявшего не работала: сбор платит на восемнадцатый
# день, а голод начинается на третий.
FEEDING_ACTIVITIES: frozenset[str] = frozenset({"forage_roadside"})

# Две повторяемые практики развития SB3. Цифры держатся здесь, а план занятия
# их объявляет; расхождение между планом и этими числами роняет content gate.
#
# «Ровное дыхание» ничего не начисляет само: запас производит дневной цикл
# даньтяня, поэтому здесь только длина круга. Пятнадцать дней — это ровно
# половина предела нулевой ступени при двух единицах Ци в день.
STILL_BREATH_DAYS = 15
STILL_BREATH_QI_PER_CYCLE = 30

# «Носить камни» платит закалку сама: ни дорога, ни рубец её здесь не дают.
# Четыре единицы за двенадцать дней — втрое медленнее бездорожья, поэтому
# практика не отменяет трудный путь, а даёт способ расти, не уходя с места.
STONE_CARRY_DAYS = 12
STONE_CARRY_TEMPERING = 4
STONE_CARRY_BODY_COST = 3

# До какого уровня Пути имеет смысл повторять дорожную выучку. Выше него
# круги дают тот же опыт, а решение игрока не меняется.
ROAD_TRAINING_TARGET_LEVEL = 3

# --- постоянное развитие тела -------------------------------------------
# SB5-R: до этой правки у героя без вместилища не было ни одной практики,
# меняющей бой. Тело и припасы — единственное, что видел `effective_combat_stats`,
# поэтому «культивация» на нулевой ступени сводилась к ожиданию.
#
# Стойка — короткий круг с видимым уровнем. Уровень входит в тот же
# единственный расчёт характеристик, что и ступени с вместилищем, и упирается
# в предел текущей ступени: следующее развитие предел расширяет.
CONDITIONING_DAYS = 4
CONDITIONING_BASE_CAP = 5
CONDITIONING_CAP_PER_STAGE = 4
# Что один уровень стойки даёт в бою. Числа маленькие нарочно: пять уровней
# нулевой ступени — это заметная, но не решающая прибавка к тому, что даёт тело.
CONDITIONING_HP_PER_LEVEL = 4
CONDITIONING_ATTACK_PER_LEVEL = 1
CONDITIONING_DEFENSE_PER_LEVEL = 1
# Стойка стоит усилия, но не калечит: круг забирает немного тела, и его же
# возвращает отдых. Без этого практика упиралась бы в единственную мазь.
CONDITIONING_BODY_COST = 2

# --- восстановление ------------------------------------------------------
# Раньше тело возвращала только сваренная мазь. Практика с ценой телом от этого
# превращалась в тупик: заплатил — и жди ремесла. Отдых закрывает эту дыру.
REST_DAYS = 6
REST_BODY = 8
REST_INJURY_DAYS = 12

# Осмотр у городского лекаря. Это не вторая мазь: он дороже днями, зато
# называет основания и правит то, что отдых сам не выправит.
PHYSICIAN_BODY = 20
PHYSICIAN_INJURY_DAYS = 45

# Travelling and deliberate road practice grow one small persistent skill for
# the current life. Each rank is useful but never replaces a mount or a road.
JOURNEY_LEVEL_THRESHOLDS = (45, 140, 300, 540, 840)
JOURNEY_SPEED_PER_LEVEL = 0.04

# Local work has its own small incremental arc. Two thresholds are enough for
# the first-hour gate: the first says "people know you", the second says "you
# know the craft". More ranks would turn the opening into a grind before the
# rest of the world exists.
ACTIVITY_MASTERY_TIME_DISCOUNT_PER_LEVEL = 0.06

SEASON_LENGTH_DAYS = 90
SEASONS = ("Весна", "Лето", "Осень", "Зима")

# Normalized map units per day on a road, before terrain. Calibrated so that a
# road crossing of the whole map costs about a year of walking and the north
# rumour area sits ~170 days from home.
# Живой прогон 9 сентября: «никуда не зайти, ничего не найти». Замер объяснил
# почему — при 0.0035 ближайшее поселение лежало в 66 днях, город в 169, секта
# в 315. Карта была не миром, а расстоянием: любой щелчок по месту означал
# несколько месяцев, в которые игроку нечего делать, и запас припасов кончался
# раньше, чем дорога.
#
# Теперь соседнее место — полторы недели, город — месяц, дальний край уезда —
# два. Дорога осталась решением и ценой, но перестала быть основным занятием.
BASE_UNITS_PER_DAY = 0.018
TERRAIN_SPEED = {"road": 1.0, "land": 0.6, "hills": 0.35}
TERRAIN_LABEL = {"road": "дорога", "land": "открытая земля", "hills": "холмы"}

VISION_RADIUS = 0.03
# Поселение, о котором уже рассказали, узнаётся по дорогам и дыму издалека.
# Центр слуха о городе и секте смещён от истины на 0.031–0.033: без этого
# правила герой, дошедший ровно до середины сверенного слуха, города не видел.
RUMORED_SETTLEMENT_SIGHT = 0.045
ROAD_WIDTH = 0.020
ARRIVAL_EPSILON = 0.0015
MAX_ROUTE_WAYPOINTS = 4

START_POSITION = (0.300, 0.700)
GOAL_LINE = "Понять изъян. Сложить свой Путь."
# Изъян прототипа теперь берётся из определения, а не дублируется строкой:
# два источника одной правды разъезжаются на первой же правке.
_EMPTY_QI_SEA = _flaw("empty_qi_sea")
FLAW_ID = _EMPTY_QI_SEA.definition_id
FLAW_NAME = _EMPTY_QI_SEA.name
FLAW_LINE = _EMPTY_QI_SEA.line


@dataclass(frozen=True)
class Place:
    definition_id: str
    name: str
    x: float
    y: float
    known_at_start: bool
    note: str
    kind: str = "settlement"
    subtitle: str = "Мирское место"


@dataclass(frozen=True)
class Zone:
    definition_id: str
    name: str
    x: float
    y: float


@dataclass(frozen=True)
class TerrainArea:
    definition_id: str
    kind: str
    x: float
    y: float
    radius: float
    # B4 base maps use authored polygons.  The legacy prototype maps keep
    # their circular masks, so the field is optional and backward compatible.
    polygon: tuple[tuple[float, float], ...] = ()


@dataclass(frozen=True)
class Waypoint:
    definition_id: str
    x: float
    y: float
    radius: float
    text: str


PLACES: tuple[Place, ...] = (
    Place("reed_bay", "Тростниковая Заводь", 0.300, 0.700, True,
          "Деревня на болотистом берегу. Живут ловлей рыбы и резкой тростника. Мирское поселение, школ и наставников нет.",
          "village", "Рыбацкая деревня"),
    Place("grey_quarry", "Каменоломня Серых Плит", 0.500, 0.580, True,
          "Действующая каменоломня. Ломают плитняк, держат вьючный скот, торгуют с проезжими.",
          "worksite", "Посёлок каменотёсов"),
    Place("quiet_ford", "Переправа Тихого Брода", 0.610, 0.482, True,
          "Брод и перевоз через реку. Дорога расходится: на север к холмам, на восток к распадкам.",
          "crossing", "Дорожная переправа"),
    Place("rivergate_city", "Нефритовая Переправа", 0.560, 0.400, False,
          "Большой уездный город у каменного перехода. Здесь сходятся караваны, школы, рынки руководств и люди, которые продают не только товар, но и доступ.",
          "city", "Уездный город"),
    Place("cloud_step_sect", "Секта Облачной Ступени", 0.720, 0.140, False,
          "Горная школа над северной дугой. Внешний двор принимает просителей, но внутренние тропы открывают только тем, кто прошёл испытание ступеней.",
          "sect", "Горная секта"),
)

ZONES: tuple[Zone, ...] = (
    Zone("zone_bay", "Тростниковая Заводь", 0.300, 0.735),
    Zone("zone_quarry", "Каменоломня", 0.516, 0.612),
    Zone("zone_hills", "Северо-западные холмы", 0.215, 0.150),
    Zone("zone_ravines", "Восточные распадки", 0.770, 0.436),
)

# The original prototype terrain is authored as circles.  Production base maps
# may instead provide polygons through ``TerrainArea.polygon``; neither form is
# inferred from pixels in the painting.
TERRAIN_AREAS: tuple[TerrainArea, ...] = (
    TerrainArea("hills_north_west", "hills", 0.220, 0.180, 0.190),
    TerrainArea("hills_north_slope", "hills", 0.350, 0.265, 0.120),
    TerrainArea("hills_east_ravines", "hills", 0.780, 0.470, 0.115),
)

# The north branch forks at the quarry rather than at the ford: a road that is
# always slower than walking straight is dead content, and forking later made it
# exactly that.
ROADS: tuple[tuple[tuple[float, float], ...], ...] = (
    ((0.300, 0.700), (0.372, 0.660), (0.446, 0.612), (0.500, 0.580),
     (0.556, 0.534), (0.610, 0.482)),
    ((0.610, 0.482), (0.664, 0.486), (0.716, 0.482)),
    ((0.500, 0.580), (0.452, 0.500), (0.410, 0.408), (0.372, 0.320), (0.330, 0.252)),
)

# The rhythm of information. At one day per second an empty stretch longer than
# 45 days reads as dead air, so the authored route never runs that long without
# something to read.
WAYPOINTS: tuple[Waypoint, ...] = (
    Waypoint("wp_milestone", 0.395, 0.645, 0.035,
             "Верстовой камень. Имя уезда сбито, номер разобрать ещё можно."),
    Waypoint("wp_quarry_smoke", 0.468, 0.596, 0.035,
             "Со стороны каменоломни тянет каменной пылью. Слышно, как бьют клинья."),
    Waypoint("wp_ford", 0.596, 0.492, 0.035,
             "Брод обмелел: вода едва выше колена. Перевозчик сидит без дела."),
    Waypoint("wp_north_turn", 0.450, 0.496, 0.035,
             "Дорога поворачивает вверх. С поворота видны холмы до самого горизонта."),
    Waypoint("wp_burnt_camp", 0.412, 0.412, 0.040,
             "Брошенный лагерь. Кострище холодное, котелок остался на камнях."),
    Waypoint("wp_hill_edge", 0.352, 0.290, 0.040,
             "Колея кончилась. Дальше трава по колено и подъём."),
    Waypoint("wp_east_gully", 0.700, 0.470, 0.040,
             "Из распадка тянет холодом и мокрым камнем."),
    Waypoint("wp_east_ridge", 0.680, 0.405, 0.040,
             "За бродом дорога расходится на звериные тропы. С северо-востока ветер "
             "приносит короткий звон, будто ударили по железу."),
)

# Seasons are the cheapest possible pulse: one line, one tint, every 90 days.
SEASON_NOTES: dict[str, tuple[str, ...]] = {
    "Весна": ("Вода поднялась, тростник встал стеной.",
              "Дороги раскисли, зато ночи стали короче и теплее."),
    "Лето": ("Жара. Днём идти тяжело, вода уходит быстрее припасов.",
             "Пыль стоит над дорогой от рассвета до темноты."),
    "Осень": ("С холмов тянет гарью.",
              "Караваны спешат: скоро дороги закроются."),
    "Зима": ("Земля звенит под ногой. Идти легче, ночевать хуже.",
             "На холмах снег лёг до самого перевала."),
}


# ---------------------------------------------------------------- P1: знание

# Radii in normalized units. These are the first things P3 will retune, so they
# stay named and together: the stop gate for P1 is "shrink the rumour area".
RUMOR_AREA_RADIUS = 0.12
CLUE_RADIUS = 0.05
DISCOVERY_RADIUS_AFTER_CLUE = 0.04
DIRECT_DISCOVERY_RADIUS = 0.012
NARROWED_AREA_RADIUS = 0.05

# Bell trial length in P2. It lives here because P1 has to prove that taking the
# spring in time actually shortens it.
BELL_TRIAL_DAYS = 220
BELL_TRIAL_DAYS_WITH_SPRING = 160


@dataclass(frozen=True)
class Opportunity:
    definition_id: str
    name: str
    x: float
    y: float
    note: str
    direct_radius: float = DIRECT_DISCOVERY_RADIUS
    clue_radius: float = DISCOVERY_RADIUS_AFTER_CLUE
    deadline_day: int = 0
    change_title: str = ""
    changed_note: str = ""


@dataclass(frozen=True)
class Rumor:
    definition_id: str
    opportunity_id: str
    title: str
    text: str
    source: str
    area_x: float
    area_y: float
    area_radius: float = RUMOR_AREA_RADIUS
    # Rumours may point either to a transient opportunity or to a permanent
    # authored place. The old field name stays for save/debug compatibility.
    target_kind: str = "opportunity"


@dataclass(frozen=True)
class Clue:
    """A trail marker. ``narrows_to`` is how tight the search area becomes."""

    definition_id: str
    opportunity_id: str
    x: float
    y: float
    radius: float
    text: str
    narrows_to: float = NARROWED_AREA_RADIUS
    grants_discovery: float = DISCOVERY_RADIUS_AFTER_CLUE


@dataclass(frozen=True)
class ActivityMilestone:
    """A visible stage inside one activity rather than an empty progress bar."""

    fraction: float
    title: str
    note: str


@dataclass(frozen=True)
class ActivityMastery:
    """A tiny local progression track shared by related activities."""

    definition_id: str
    name: str
    summary: str
    perk: str
    thresholds: tuple[int, ...] = (40, 100)


@dataclass(frozen=True)
class Activity:
    """One long action. ``place_id`` is empty for what can be done anywhere.

    Talking, absorbing a spring and cultivating are the same mechanism on
    purpose: all three cost days that cannot be taken back, and the prototype is
    about the price of days.
    """

    definition_id: str
    place_id: str
    name: str
    days: int
    result_note: str
    kind: str = "work"
    # Где занятие показывается: "local" — в текущем физическом месте,
    # "path" — как личная практика во вкладке «Занятия».
    surface: str = "local"
    category: str = "Занятие"
    summary: str = ""
    reward: str = ""
    repeatable: bool = False
    mastery_id: str = ""
    mastery_xp: int = 0
    requires_mastery: int = 0
    milestones: tuple[ActivityMilestone, ...] = ()


ACTIVITY_MASTERIES: tuple[ActivityMastery, ...] = (
    ActivityMastery(
        "riverwork", "Речное ремесло",
        "Сети, груз и люди Заводи постепенно становятся знакомой системой.",
        "Каждый уровень ускоряет местные дела; речная работа приносит больше припасов.",
    ),
    ActivityMastery(
        "stonework", "Каменное дело",
        "Вес клина, направление пласта и тяжёлая дорога перестают быть догадкой.",
        "Каждый уровень ускоряет местные дела и смягчает дорожную слабость после ран.",
    ),
    ActivityMastery(
        "fordcraft", "Знание переправ",
        "Вода, канаты и движение обозов складываются в надёжное чувство пути.",
        "Каждый уровень ускоряет местные дела и продлевает один дорожный паёк на день.",
    ),
    ActivityMastery(
        "city_contacts", "Городские связи",
        "Кто нанимает, кто торгует и кто действительно знает дорогу.",
        "Каждый уровень ускоряет городские дела и снижает цену руководств на 5 припасов.",
    ),
)


OPPORTUNITIES: tuple[Opportunity, ...] = (
    Opportunity(
        "ruined_monastery", "Разрушенный монастырь", 0.200, 0.170,
        "Заброшенная обитель телесной школы. Стены обрушены, колокольная башня цела. Не заселена.",
        direct_radius=0.028,
    ),
    # A spring is loud and visible: stumbling onto it needs no clue, only luck
    # or a wide sweep of the ravines.
    Opportunity(
        "spirit_spring", "Духовный источник", 0.780, 0.470,
        "Родник в трещине скалы. Вода светится в темноте. Место открытое, охраны нет.",
        direct_radius=0.030, deadline_day=520,
        change_title="Источник занят",
        changed_note="Сосуды вынесены, у воды свежие следы и чужая печать без "
                     "имени. Источник выработан.",
    ),
    Opportunity(
        "road_cache", "Тайник у обгоревшего дерева", 0.648, 0.646,
        "Схрон под корнями обгоревшего дерева. Припасы оставлены и не забраны.",
        direct_radius=0.030,
    ),
    Opportunity(
        "quarry_mount", "Мул каменоломни", 0.500, 0.580,
        "Списанный вьючный мул. Ускоряет путь по дороге и открытой земле, но не помогает в холмах.",
        direct_radius=0.020,
    ),
    Opportunity(
        "iron_grove", "Роща железной коры", 0.820, 0.220,
        "Роща железной коры. Древесина звенит при ударе. Между корнями камни, "
        "стёртые чужими стойками.",
        direct_radius=0.025,
    ),
    Opportunity(
        "mirror_pond", "Пруд обратного отражения", 0.405, 0.335,
        "Стоячий пруд с камнями на дне. Отражение отстаёт от движения на один "
        "вдох.",
        direct_radius=0.024, deadline_day=430,
        change_title="Пруд уже исчерпан",
        changed_note="Кто-то пришёл раньше: берег истоптан, камни со дна "
                     "вынесены, и вода больше не обладает прежним свойством.",
    ),
    Opportunity(
        "abandoned_kiln", "Заброшенная печь красной глины", 0.890, 0.760,
        "Гончарная печь, погашена давно. Под золой запечатанные короба и сухое топливо.",
        direct_radius=0.030,
    ),
    Opportunity(
        "hermit_court", "Пустой двор отшельника", 0.115, 0.520,
        "Двор отшельника, покинут. На бамбуковых дощечках заметки о двух "
        "телесных способах удержания силы.",
        direct_radius=0.026,
    ),
)

RUMORS: tuple[Rumor, ...] = (
    Rumor(
        "rumor_bell", "ruined_monastery", "Колокол в холмах",
        "Углежоги несколько раз слышали ночной звон за верхней дорогой. В том районе стоит разрушенный монастырь; кто ударяет в колокол, они не знают.",
        "Старый лодочник Заводи пересказывает слова углежогов",
        0.220, 0.200,
    ),
    Rumor(
        "rumor_spring", "spirit_spring", "Источник в распадках",
        "В восточных распадках обнаружили духовный источник. Осенью неизвестный покупатель одновременно скупил в округе большие сосуды для воды.",
        "Торговец солью в каменоломне продал сосуды неизвестному покупателю",
        0.758, 0.492,
    ),
    Rumor(
        "rumor_iron_grove", "iron_grove", "Деревья, которые учат держать удар",
        "За восточным бродом растёт роща с очень твёрдой корой. В ней упражнялись люди, которые развивали тело без запаса Ци.",
        "Перевозчик Тихого Брода слышал звон деревьев во время грозы",
        0.790, 0.250,
    ),
    Rumor(
        "rumor_rivergate_city", "rivergate_city", "Город у каменного перехода",
        "На северном тракте есть большой город: туда везут камень, лекарственные травы и старые руководства. Из Заводи до него добираются не за один месяц.",
        "Лодочники и возчики называют одну и ту же дорогу",
        0.540, 0.420, target_kind="place",
    ),
    Rumor(
        "rumor_cloud_step_sect", "cloud_step_sect", "Ступени над облаками",
        "К северу от города действует горная школа. Дорогу к внешнему двору узнают по белым ступеням на северном склоне.",
        "Чайный дом Нефритовой Переправы",
        0.700, 0.170, target_kind="place",
    ),
)

# Two markers, not one: a trail has to get warmer, otherwise the search between
# the first clue and the place is 87 days of silence — measured, not guessed.
CLUES: tuple[Clue, ...] = (
    Clue("clue_ribbons", "ruined_monastery", 0.262, 0.244, CLUE_RADIUS,
         "На кустах висят старые молитвенные ленты. Узлы и высота соответствуют обычаю разрушенного монастыря."),
    Clue("clue_bell_sound", "ruined_monastery", 0.232, 0.206, CLUE_RADIUS,
         "Из-за склона слышен одиночный удар с длинными паузами. Источник звука находится рядом с разрушенным монастырём.",
         narrows_to=0.028, grants_discovery=0.055),
    Clue("clue_wet_stones", "spirit_spring", 0.720, 0.475, 0.045,
         "На сухой дороге лежат недавно намокшие камни. След воды ведёт в восточный распадок.", narrows_to=0.045, grants_discovery=0.050),
    Clue("clue_iron_bark", "iron_grove", 0.744, 0.330, 0.050,
         "В дорожном столбе застряла необычно тяжёлая щепа. Свежий скол обращён на северо-восток.",
         narrows_to=0.050, grants_discovery=0.050),
    Clue("clue_ringing_roots", "iron_grove", 0.790, 0.268, 0.045,
         "Корни под ногами звенят при ударе. Роща находится за ближайшей складкой земли.",
         narrows_to=0.030, grants_discovery=0.060),
)

ACTIVITIES: tuple[Activity, ...] = (
    # Knowledge is earned, not handed out at the start. A rumour that appears
    # from nowhere teaches the player that the world tells him things; a rumour
    # bought with eight days teaches him that the world has people in it.
    Activity("talk_reed_bay", "reed_bay", "Расспросить о ночном звоне", 4,
             "Несколько лодочников пересказывают слова углежогов о ночном звоне за верхней дорогой. К концу работы их указания сходятся на одном районе.", kind="talk", category="Люди",
             summary="Помогать у причала и сверять рассказы о северных холмах.",
             reward="Слух о звоне за верхней дорогой",
             mastery_id="riverwork", mastery_xp=16, requires_mastery=1),
    Activity("ask_city_reed", "reed_bay", "Спросить о городе", 3,
             "По клеймам и накладным удаётся установить, что большинство обозов идёт в Нефритовую Переправу по центральной дороге.",
             kind="talk", category="Дорога",
             summary="Помогать разгружать телеги и запоминать, откуда они приходят.",
             reward="Постепенно открывает направление большого города",
             # Спросить, куда идут телеги, может кто угодно: это не услуга, а
             # разговор. Всё прочее на причале открывается работой.
             mastery_id="riverwork", mastery_xp=20),
    Activity("mend_reed_nets", "reed_bay", "Чинить сети с рыбаками", 24,
             "За 24 дня герой осваивает основные узлы и сдаёт связку исправных сетей. Плата выдаётся сушёной рыбой и монетами.",
             kind="work", category="Работа",
             summary="Повторяемая безопасная работа на 24 дня. Требований нет.",
             reward="До 22 припасов · местный опыт · плата снижается при повторении", repeatable=True,
             mastery_id="riverwork", mastery_xp=28,
             milestones=(
                 ActivityMilestone(0.34, "Первые целые сети",
                                   "Основные узлы выполнены правильно; рыбаки исправляют только отдельные места."),
                 ActivityMilestone(0.68, "Работа без присмотра",
                                   "Рыбаки передают отдельную связку сетей без постоянной проверки."),
             )),
    Activity("reed_upper_wharf", "reed_bay", "Сопровождать лодку к верхней пристани", 32,
             "Герой проводит лодку к верхней пристани без повреждения борта и потери груза. Маршрут по верхнему рукаву изучен.",
             kind="work", category="Речное дело",
             summary="Более выгодная работа для тех, кого в Заводи уже считают своим.",
             reward="До 30 припасов · опыт Пути", repeatable=True,
             mastery_id="riverwork", mastery_xp=38, requires_mastery=1,
             milestones=(
                 ActivityMilestone(0.35, "Пройти нижние мели",
                                   "Нижние мели пройдены без подсказок лодочника."),
                 ActivityMilestone(0.72, "Удержать груз на пороге",
                                   "На быстрине груз перераспределён до столкновения лодки с камнями."),
             )),
    Activity("reed_channel_marks", "reed_bay", "Составить свои речные приметы", 12,
             "Герой записывает цвет воды, направление ветра и высоту камыша для разных участков. Эти приметы используются как собственная речная карта.",
             kind="study", category="Мастерство",
             summary="Собрать опыт Заводи в переносимое знание пути.",
             reward="+70 опыта Пути", mastery_id="riverwork", mastery_xp=20,
             requires_mastery=2),
    Activity("reed_night_catch", "reed_bay", "Ночная ловля с острогой", 20,
             "За 20 дней ночной ловли герой осваивает работу с острогой. Улов делят после каждой смены.",
             kind="work", category="Река",
             summary="Повторяемая ночная работа на 20 дней без дополнительных требований.",
             reward="До 20 припасов · местный опыт · плата снижается при повторении",
             repeatable=True, mastery_id="riverwork", mastery_xp=24,
             milestones=(
                 ActivityMilestone(0.35, "Видеть дно по ряби",
                                   "Герой отличает движение рыбы от тени камыша и реже бьёт наугад."),
                 ActivityMilestone(0.70, "Своя связка на берегу",
                                   "Долю улова откладывают заранее по установленной норме."),
             )),
    Activity("reed_salt_stores", "reed_bay", "Собрать дорожный запас", 26,
             "Рыбу засаливают, сушат и вяжут в короба, которые можно нести неделями.",
             kind="work", category="Река",
             summary="Один раз за жизнь: короба, с которыми в дорогу берут "
                     "втрое больше.",
             reward="Носить с собой на +180 припасов больше · выполняется один раз",
             mastery_id="riverwork", mastery_xp=30, requires_mastery=1,
             milestones=(
                 ActivityMilestone(0.40, "Соль легла ровно",
                                   "Пропорция соли для первой партии определена и записана."),
                 ActivityMilestone(0.75, "Погреб держит холод",
                                   "Погреб углублён и обложен камнем; температура подходит для хранения."),
             )),
    Activity("reed_upstream_word", "reed_bay", "Расспросить о верховьях", 5,
             "Лодочники подтверждают светящийся ночью источник в восточных распадках и недавнюю скупку больших сосудов.",
             kind="talk", category="Река",
             summary="Сверять рассказы лодочников, работающих в верховьях реки.",
             reward="Сначала широкий район в распадках, к концу — проверенный рассказ",
             mastery_id="riverwork", mastery_xp=22, requires_mastery=1,
             milestones=(
                 ActivityMilestone(0.55, "Рассказы сходятся",
                                   "Два независимых рассказа указывают на один участок распадков."),
             )),
    Activity("talk_quarry", "grey_quarry", "Работать рядом с торговыми рядами", 36,
             "Торговец солью сообщает, что осенью один покупатель приобрёл все большие сосуды и ушёл на восток, в сторону распадков.", kind="talk", category="Люди",
             summary="Работать у торговых рядов и сверять сведения о восточных распадках.",
             reward="Слух об источнике и наблюдение за телом каменотёсов",
             mastery_id="stonework", mastery_xp=16),
    Activity("ask_city_quarry", "grey_quarry", "Считать городские обозы", 24,
             "Накладные подтверждают постоянные поставки лучших плит в Нефритовую Переправу. Старший возчик показывает центральную дорогу.",
             kind="talk", category="Дорога",
             summary="Запоминать клейма и направления гружёных телег.",
             reward="Постепенно открывает направление большого города",
             mastery_id="stonework", mastery_xp=20, requires_mastery=1),
    Activity("quarry_shift", "grey_quarry", "Отработать смену на отколе", 30,
             "За 30 дней герой ставит клинья и отделяет плиты. Целый камень принимают по повышенной цене.",
             kind="work", category="Работа",
             summary="Повторяемая тяжёлая работа на 30 дней без требований к мастерству.",
             reward="До 32 припасов · местный опыт · плата снижается при повторении", repeatable=True,
             mastery_id="stonework", mastery_xp=28,
             milestones=(
                 ActivityMilestone(0.33, "Поставить клинья",
                                   "Первый пласт трескается неровно; старший показывает правильную расстановку клиньев."),
                 ActivityMilestone(0.67, "Снять целую плиту",
                                   "Первая целая плита отделена без поперечной трещины."),
             )),
    Activity("quarry_road_stones", "grey_quarry", "Отбирать камень для дорожных столбов", 34,
             "Все подготовленные столбы проходят приёмку. Герой узнаёт, какие пласты выдерживают воду и мороз.",
             kind="work", category="Каменное дело",
             summary="Точная работа и знакомство с дорогой вместо одной грубой смены.",
             reward="До 38 припасов · опыт Пути", repeatable=True,
             mastery_id="stonework", mastery_xp=38, requires_mastery=1,
             milestones=(
                 ActivityMilestone(0.36, "Услышать пустоту",
                                   "По звуку удара герой отличает блок со скрытой полостью."),
                 ActivityMilestone(0.70, "Выдержать дорожную меру",
                                   "Размер столба определяется на глаз и подтверждается мерной верёвкой."),
             )),
    Activity("quarry_resonance_drill", "grey_quarry", "Учиться держать отдачу клина", 30,
             "Герой учится передавать отдачу клина через плечи и спину, не перегружая запястья.",
             kind="training", category="Мастерство",
             summary="Превратить ремесленный навык в первое понимание телесного основания.",
             reward="Открывает основание «Кости» · прозрение +1", mastery_id="stonework",
             mastery_xp=20, requires_mastery=2),
    Activity("quarry_carry_yoke", "grey_quarry", "Носить коромысло с плитой", 18,
             "За 18 дней герой осваивает перенос плит на коромысле и сокращает число остановок между забоем и телегой.",
             kind="training", category="Тело",
             summary="Повторяемая переноска камня на 18 дней. Даёт больше опыта, чем платы.",
             reward="До 14 припасов · местный опыт · плата снижается при повторении",
             repeatable=True, mastery_id="stonework", mastery_xp=24,
             milestones=(
                 ActivityMilestone(0.35, "Спина держит вес",
                                   "Вес распределяется между плечами и ногами без перегрузки поясницы."),
                 ActivityMilestone(0.70, "Ход без остановок",
                                   "Путь от забоя до телеги пройден без остановки."),
             )),
    Activity("quarry_wedge_rhythm", "grey_quarry", "Поймать ритм клина", 26,
             "Герой согласует удар с дыханием и направляет трещину по выбранной линии пласта.",
             kind="training", category="Тело",
             summary="Отработать ритм удара и дыхания, пригодный для камня и долгого перехода.",
             reward="Опыт камня и Пути · осваивается один раз",
             mastery_id="stonework", mastery_xp=34, requires_mastery=1,
             milestones=(
                 ActivityMilestone(0.40, "Удар перестал отдавать",
                                   "Отдача передаётся через корпус и стопы; кисти не повреждены."),
                 ActivityMilestone(0.75, "Пласт идёт по линии",
                                   "Мастер принимает выбранное положение клина без исправлений."),
             )),
    Activity("quarry_night_stone", "grey_quarry", "Ночевать на остывающем камне", 34,
             "За 34 ночи тело привыкает к смене температуры остывающей плиты и меньше расходует силы на согревание.",
             kind="training", category="Тело",
             summary="Старая привычка каменотёсов: спать там, где работаешь, пока камень ещё тёплый.",
             reward="Много опыта камня · делается один раз",
             mastery_id="stonework", mastery_xp=44, requires_mastery=2,
             milestones=(
                 ActivityMilestone(0.45, "Первая ночь без костра",
                                   "Первая ночь завершена без костра и пробуждений от холода."),
                 ActivityMilestone(0.80, "Камень стал постелью",
                                   "После ночёвки на плите нет боли в спине и шее."),
             )),
    Activity("talk_ford", "quiet_ford", "Дежурить у переправы", 30,
             "Перевозчик предупреждает о вооружённых людях у поворота к холмам и сообщает о звенящих во время грозы деревьях за восточным бродом.", kind="talk",
             category="Люди", summary="Помогать с канатами и слушать людей между рейсами.",
             reward="Предупреждение о дороге и слух о железной роще",
             mastery_id="fordcraft", mastery_xp=16),
    Activity("ask_city_ford", "quiet_ford", "Наблюдать северный тракт", 24,
             "Перевозчик показывает соединение тропы с мощёным трактом и направление Нефритовой Переправы.",
             kind="talk", category="Дорога",
             summary="Отмечать, какие обозы возвращаются и с какой стороны.",
             reward="Постепенно открывает направление большого города",
             mastery_id="fordcraft", mastery_xp=20, requires_mastery=1),
    Activity("help_at_ford", "quiet_ford", "Помогать на перевозе", 24,
             "За 24 дня герой проводит несколько лодок и обозов через мелководье. Перевозчик делится платой.",
             kind="work", category="Работа",
             summary="Провести несколько обозов через мелководье.",
             reward="До 18 припасов · местный опыт · плата снижается при повторении", repeatable=True,
             mastery_id="fordcraft", mastery_xp=28,
             milestones=(
                 ActivityMilestone(0.34, "Поймать натяжение каната",
                                   "Натяжение каната удерживает лодку носом к течению."),
                 ActivityMilestone(0.68, "Провести тяжёлый воз",
                                   "Тяжёлый воз проведён через брод без разгрузки."),
             )),
    Activity("ford_guide_convoy", "quiet_ford", "Провести обоз через разлив", 30,
             "Герой проводит обоз через разлив к северному тракту без потери телег. Возчики выдают плату и дорожный запас.",
             kind="work", category="Проводник",
             summary="Работа, в которой знание воды напрямую становится знанием дороги.",
             reward="До 25 припасов · много опыта Пути", repeatable=True,
             mastery_id="fordcraft", mastery_xp=38, requires_mastery=1,
             milestones=(
                 ActivityMilestone(0.33, "Выбрать окно воды",
                                   "Обоз задержан до прогнозируемого спада воды."),
                 ActivityMilestone(0.72, "Обойти размытую колею",
                                   "Направление затопленной колеи определено по рельефу и верхушкам травы."),
             )),
    Activity("ford_read_flood", "quiet_ford", "Составить календарь разлива", 22,
             "Герой сопоставляет уровень воды, ветер и цвет пены с прошлыми разливами и составляет календарь безопасных переходов.",
             kind="study", category="Мастерство",
             summary="Закрепить знание переправ как постоянную дорожную привычку.",
             reward="+70 опыта Пути", mastery_id="fordcraft", mastery_xp=20,
             requires_mastery=2),
    Activity("ford_rope_duty", "quiet_ford", "Держать канат на переправе", 16,
             "За 16 дней герой помогает удерживать перевозной канат. Работа доступна повторно без дополнительных требований.",
             kind="work", category="Дорога",
             summary="Короткая повторяемая работа на переправе.",
             reward="До 16 припасов · местный опыт · плата снижается при повторении",
             repeatable=True, mastery_id="fordcraft", mastery_xp=22,
             milestones=(
                 ActivityMilestone(0.35, "Ладони перестали гореть",
                                   "Правильный захват уменьшает проскальзывание каната."),
                 ActivityMilestone(0.70, "Чувство натяжения",
                                   "По натяжению каната герой заранее замечает изменение положения лодки."),
             )),
    Activity("ford_guide_talk", "quiet_ford", "Слушать проводников на берегу", 26,
             "Проводники ходят северной дорогой к горам и обратно. Один "
             "уверяет, что ночью там слышен колокол; трое других не спорят.",
             kind="talk", category="Дорога",
             summary="Сверять рассказы проводников, регулярно ходящих по северной дороге.",
             reward="Сначала широкий район у северных гор, к концу — проверенный рассказ",
             mastery_id="fordcraft", mastery_xp=24, requires_mastery=1,
             milestones=(
                 ActivityMilestone(0.55, "Второй говорит то же",
                                   "Второй независимый рассказ подтверждает направление звона."),
             )),
    Activity("ford_safe_detour", "quiet_ford", "Проложить безопасный обход", 28,
             "Герой записывает безопасные броды, обход поворота к холмам и подходящее время выхода без ночёвки на открытом месте.",
             kind="study", category="Дорога",
             summary="Составить и проверить собственный маршрут в обход опасного поворота.",
             reward="+80 опыта Пути · составляется один раз",
             mastery_id="fordcraft", mastery_xp=28, requires_mastery=2,
             milestones=(
                 ActivityMilestone(0.45, "Броды сведены в порядок",
                                   "Три переправы расположены по допустимому уровню воды."),
                 ActivityMilestone(0.80, "Обход проверен ногами",
                                   "Обход пройден полностью; расчётное и фактическое место выхода совпали."),
             )),
    Activity("city_courier_rounds", "rivergate_city", "Разносить поручения между дворами", 22,
             "За 22 дня герой изучает расположение нанимателей и короткие проходы между городскими дворами.",
             kind="work", category="Городская работа",
             summary="Повторяемая городская работа без требований к мастерству.",
             reward="До 18 припасов · опыт Пути", repeatable=True,
             mastery_id="city_contacts", mastery_xp=28,
             milestones=(
                 ActivityMilestone(0.35, "Запомнить дворы",
                                   "Основные дворы и часы приёма запомнены."),
                 ActivityMilestone(0.70, "Найти короткий проход",
                                   "Найден короткий проход между аптекой и рынком."),
             )),
    Activity("city_teahouse", "rivergate_city", "Слушать разговоры в чайном доме", 35,
             "Три независимых собеседника подтверждают существование горной школы и белых ступеней на северном склоне.",
             kind="talk", category="Сведения",
             summary="Сверять разговоры купцов и младших учеников о северной школе.",
             reward="Слух о горной секте", mastery_id="city_contacts",
             mastery_xp=20, requires_mastery=1),
    Activity("city_physician", "rivergate_city", "Пройти осмотр у наставника лекарей", 12,
             "Лекарь выправляет старые нагрузки, залечивает то, что затянулось криво, "
             "и называет два основания, которые это тело способно удержать: накопление "
             "в даньтяне и краткий жар крови.",
             kind="study", category="Наставники",
             summary="Первое, зачем стоит идти в город: осмотр называет твои основания "
                     "и приводит тело в порядок.",
             reward=f"Основания «даньтянь» и «кровь» · тело +{PHYSICIAN_BODY} · рана короче",
             mastery_id="city_contacts", mastery_xp=16),
    Activity("city_caravan_contract", "rivergate_city", "Взять малый караванный подряд", 36,
             "Герой организует перевозку, оплачивает проводников и сдаёт груз по накладной. Старший приказчик добавляет его в список постоянных исполнителей.",
             kind="work", category="Караваны",
             summary="Выгодная городская работа, соединяющая связи, припасы и дорогу.",
             reward="До 42 припасов · много опыта Пути", repeatable=True,
             mastery_id="city_contacts", mastery_xp=38, requires_mastery=1,
             milestones=(
                 ActivityMilestone(0.35, "Собрать груз",
                                   "При сверке списка найден недостающий тюк."),
                 ActivityMilestone(0.72, "Удержать договор",
                                   "Дополнительное требование возчика закрыто частью сухого пайка без срыва договора."),
             )),
    Activity("city_registry_routes", "rivergate_city", "Сверить караванные книги", 24,
             "По датам отправления и прибытия герой определяет сезонные задержки на основных дорогах провинции.",
             kind="study", category="Мастерство",
             summary="Собрать городские связи в устойчивое знание маршрутов.",
             reward="+90 опыта Пути", mastery_id="city_contacts", mastery_xp=20,
             requires_mastery=2),
    Activity("city_observe_qi_thread", "rivergate_city", "Наблюдать урок «Нити Ци»", 24,
             "На уроке показан способ сокращать расход Ци в бою. Наблюдение доступно только герою с основанием «Даньтянь».",
             kind="study", category="Наставники",
             summary="Урок для тех, чьё основание — даньтянь.",
             reward="Техника «Нить Ци»"),
    Activity("city_buy_march_manual", "rivergate_city", "Купить записи о Долгом переходе", 6,
             "В путевом дневнике описан ритм закалки костей во время стоянки в трудной местности.",
             kind="study", category="Рынок руководств",
             summary="Редкая мирская копия телесной техники.",
             reward="Техника «Долгий переход»"),
    Activity("city_buy_red_rush_manual", "rivergate_city", "Купить листы «Красного рывка»", 6,
             "Неполные листы объясняют, как сохранять жар крови во время пути до следующего действия.",
             kind="study", category="Рынок руководств",
             summary="Запрещённая копия кровавого приёма.",
             reward="Техника «Красный рывок»"),
    Activity("city_hiring_yard", "rivergate_city", "Стоять на площади найма", 14,
             "За 14 дней герой выполняет разовые поручения на площади найма: разгружает телеги и переносит товары.",
             kind="work", category="Рынок труда",
             summary="Короткая повторяемая работа без требований к связям.",
             reward="До 14 припасов · местный опыт · плата снижается при повторении",
             repeatable=True, mastery_id="city_contacts", mastery_xp=20,
             milestones=(
                 ActivityMilestone(0.35, "Тебя запомнили в лицо",
                                   "Подрядчик узнаёт героя и сразу назначает рабочее место."),
                 ActivityMilestone(0.70, "Зовут по делу",
                                   "Следующий подряд предложен до общего набора работников."),
             )),
    Activity("city_guild_surety", "rivergate_city", "Взять поручительство артели", 24,
             "После взноса имя героя вносят в список артели. Возчики сообщают о Роще железной коры за восточным бродом.",
             kind="talk", category="Рынок труда",
             summary="Потратить 20 припасов на поручительство и получить доступ к внутренним сведениям артели.",
             reward="Городские связи · слух о Роще железной коры",
             mastery_id="city_contacts", mastery_xp=30, requires_mastery=1,
             milestones=(
                 ActivityMilestone(0.55, "Имя внесли в список",
                                   "Имя героя внесено в список исполнителей артели."),
             )),
    Activity("city_caravan_master", "rivergate_city", "Вести обоз своей рукой", 40,
             "Герой самостоятельно проводит обоз и сдаёт весь груз. Ответственность за результат записана на его имя.",
             kind="work", category="Рынок труда",
             summary="Однократный договор на самостоятельное ведение обоза. Требуется высокое городское мастерство.",
             reward="Припасы +60 · опыт Пути +70",
             mastery_id="city_contacts", mastery_xp=40, requires_mastery=2,
             milestones=(
                 ActivityMilestone(0.40, "Обоз слушается",
                                   "Возчики принимают решения героя о ночлеге без повторного согласования."),
                 ActivityMilestone(0.78, "Прошли опасный участок",
                                   "Опасный участок пройден обходом без потери телег."),
             )),
    Activity("sect_request_entry", "cloud_step_sect", "Просить место во внешнем дворе", 14,
             "За 14 дней герой выполняет требования привратников: подъём по ступеням, перенос воды и установленный режим молчания.",
             kind="trial", category="Вступление",
             summary="Пройти испытание ступеней без обещания личного наставника.",
             reward="Доступ во внешний двор"),
    Activity("sect_study_qi_steps", "cloud_step_sect", "Повторять круг Облачной нити", 32,
             "За 32 дня герой повторяет круг Облачной нити и осваивает сокращение расхода Ци в бою.",
             kind="cultivation", category="Внешний двор",
             summary="Ортодоксальная практика накопления Ци.",
             reward="Техника «Нить Ци»"),
    Activity("sect_temper_cloud_stairs", "cloud_step_sect", "Закаляться на облачных ступенях", 48,
             "За 48 дней подъём по холодным ступеням закрепляет рост закалки во время стоянки в трудной местности.",
             kind="cultivation", category="Внешний двор",
             summary="Телесная практика на горной дороге.",
             reward="Техника «Долгий переход»"),
    Activity("sect_contemplate_tablets", "cloud_step_sect", "Разбирать стёртые наставления", 28,
             "На плитах сохранились два противоречащих объяснения основания. Их сопоставление даёт материал для самостоятельного вывода.",
             kind="study", category="Каменные наставления",
             summary="Сопоставить противоречащие друг другу основы.",
             reward="+2 прозрения"),
    Activity("absorb_spring", "spirit_spring", "Впитывать источник", 120,
             "За четыре месяца тело привыкает к воде источника. Запас сохраняется до испытания остаточным звоном.",
             kind="cultivation", category="Практика",
             summary="Потратить 120 дней и сохранить силу источника для телесного испытания.",
             reward="Сокращает испытание остаточным звоном с 220 до 160 дней"),
    # Meditation needs no place: it is what everyone in the world does, and the
    # flaw has to be met head-on, not hidden behind a discovery.
    Activity("study_body_limits", "", "Изучить свой изъян", 8,
             "Наблюдения за дыханием и восстановлением под небольшой нагрузкой закончены. "
             "Теперь понятно, какое ограничение мешает практике и какие основания его выдерживают.",
             kind="study", surface="path", category="Диагностика",
             summary="За восемь дней проверить ограничения своего тела без опасного накопления силы.",
             reward="Объяснён текущий изъян · прозрение +1 · открыто основание «Кости» · "
                    "названы остальные основания, которые выдерживают этот изъян."),
    Activity("qi_meditation", "", "Обычная медитация", 80,
             "После 80 дней практики накопленная Ци уходит за одну ночь. Герой получает повреждение и подтверждает устройство изъяна.",
             surface="path", category="Практика", repeatable=True,
             summary="Проверить, способен ли даньтянь удерживать Ци. Известен риск потери накопленного запаса.",
             reward="Изъян будет объяснён · прозрение +1 · тело −20 · рана на 90 дней"),
    Activity("road_training", "", "Закалять ноги и дыхание", 40,
             "За 40 дней герой отрабатывает ровный шаг, выбор сухого места для отдыха и быстрые сборы. "
             "Из привычки уходить с линии удара складывается первый боевой приём.",
             kind="training", surface="path", category="Подготовка",
             summary="Отработать ровный шаг и уход с линии удара. После этого можно изучить «Уворот» "
                     "и проверить его в учебном поединке.",
             reward="Опыт Пути +60 · откроет приём «Уворот»",
             repeatable=True),
    Activity("forage_roadside", "", "Искать пропитание", 18,
             "За 18 дней герой собирает съедобные коренья, побеги и запас чистой воды.",
             kind="work", surface="path", category="Выживание",
             summary="Повторяемый способ добыть минимум припасов вне поселения. "
                     "Пока идёт сбор, герой кормится тем, что нашёл.",
             reward="Кормит сам себя · припасы +10", repeatable=True),
    # Две повторяемые практики развития. Обе идут в лагере и обе упираются в
    # предел вместилища, а не в терпение игрока: круг кончается, предел
    # достигается, повтор останавливается сам и называет причину.
    Activity("body_conditioning", "", "Держать стойку", CONDITIONING_DAYS,
             "Четыре дня низкой стойки, ровного дыхания и медленных переходов веса. "
             "Плечи и колени держат дольше, чем вчера.",
             kind="training", surface="path", category="Тело",
             summary="Короткий круг закалки. Каждый уровень стойки входит в бой: "
                     "больше тела, сильнее удар, крепче защита.",
             reward=f"Уровень стойки +1 · тело −{CONDITIONING_BODY_COST} за круг",
             repeatable=True),
    Activity("tend_wounds", "", "Отлежаться", REST_DAYS,
             "Шесть дней без нагрузки: повязки меняются вовремя, тело занимается собой.",
             kind="work", surface="path", category="Восстановление",
             summary="Вернуть телу то, что забрали практика и бой, не дожидаясь мази.",
             reward=f"Тело +{REST_BODY} · рана короче на {REST_INJURY_DAYS} дней",
             repeatable=True),
    Activity("still_breath", "", "Держать ровное дыхание", STILL_BREATH_DAYS,
             "Пятнадцать дней ровного дыхания в месте силы. Ци поступает в даньтянь ровно столько, "
             "сколько даёт само место.",
             kind="cultivation", surface="path", category="Практика",
             summary="Набирать запас Ци там, где его есть откуда брать. Вне места силы "
                     "круг проходит впустую, и это видно сразу.",
             reward="Запас даньтяня растёт, пока вместилище его принимает",
             repeatable=True),
    Activity("stone_carry", "", "Носить камни", STONE_CARRY_DAYS,
             "Двенадцать дней переноски камня от берега к насыпи. Плечи и спина держат груз "
             "дольше, чем вчера.",
             kind="training", surface="path", category="Тело",
             summary="Закалять кости грузом на месте — медленнее дороги, но без перехода.",
             reward=f"Закалка +{STONE_CARRY_TEMPERING} · тело −{STONE_CARRY_BODY_COST} за круг",
             repeatable=True),
    Activity("bell_trial", "ruined_monastery", "Испытание остаточным звоном", BELL_TRIAL_DAYS,
             "Повторные удары колокола постепенно закаляют кости. После полного срока тело удерживает нагрузку без запаса Ци.",
             kind="cultivation", category="Телесная практика",
             summary="Пройти длительное телесное испытание в разрушенном монастыре. Запас источника сокращает срок.",
             reward="Ответ на Пустое море Ци · найдено основание «Кости» · доказательство для Закалки"),
    Activity("iron_bark_trial", "iron_grove", "Стойка среди железных деревьев", 245,
             "За 245 дней стойка между корнями закрепляет передачу удара через кости в землю. Практика не требует запаса Ци.",
             kind="cultivation", category="Телесная практика",
             summary="Закалить тело повторными ударами деревьев железной коры.",
             reward="Независимый ответ на Пустое море Ци · найдено основание «Кости» · доказательство для Закалки"),
    Activity("study_mirror_pond", "mirror_pond", "Наблюдать обратное отражение", 60,
             "Отставание отражения позволяет проследить движение Ци через тело. Наблюдение подтверждает, что изъян мешает хранению, но не проведению силы.",
             kind="study", category="Исследование",
             summary="Наблюдать движение Ци в обратном отражении в течение 60 дней.",
             reward="Устройство Пустого моря Ци будет подтверждено"),
    Activity("search_kiln", "abandoned_kiln", "Разобрать остывшую печь", 35,
             "Под золой найдены три запечатанных короба с едой, солью и полотном.",
             kind="work", category="Поиск",
             summary="Потратить 35 дней на безопасный разбор старой печи.",
             reward="Припасы +60 · тайник будет исчерпан"),
    Activity("read_hermit_notes", "hermit_court", "Разобрать бамбуковые записи", 45,
             "Записи описывают остаточный звон в северных холмах и упражнения среди деревьев с железной корой.",
             kind="study", category="Исследование",
             summary="За 45 дней сопоставить разрозненные записи отшельника.",
             reward="Слухи о разрушенном монастыре и Роще железной коры"),
)

# What each talk yields. Kept as data so a fourth conversation is one line.
#
# Мигрированные разговоры (`talk_reed_bay`, `ask_city_reed`) отсюда убраны: их
# слух объявлен и начисляется планом занятия. Пока запись жила и здесь, и в
# плане, один и тот же слух имел двух владельцев.
ACTIVITY_RUMOR_GRANTS: dict[str, tuple[str, ...]] = {
    "reed_upstream_word": ("rumor_spring",),
    "ford_guide_talk": ("rumor_bell",),
    "city_guild_surety": ("rumor_iron_grove",),
    "talk_quarry": ("rumor_spring",),
    "talk_ford": ("rumor_iron_grove",),
    "ask_city_quarry": ("rumor_rivergate_city",),
    "ask_city_ford": ("rumor_rivergate_city",),
    "city_teahouse": ("rumor_cloud_step_sect",),
    "read_hermit_notes": ("rumor_bell", "rumor_iron_grove"),
}

# Information appears while the bar is moving, then becomes more precise when
# the whole activity is completed. This is the small but important difference
# between overhearing a lead and checking it against several people.
#
# У мигрированных разговоров это теперь устойчивая фаза плана: она объявлена
# вместе с политикой прерывания, а не только здесь.
ACTIVITY_RUMOR_PROGRESS: dict[str, tuple[float, str]] = {
    "reed_upstream_word": (0.55, "rumor_spring"),
    "ford_guide_talk": (0.55, "rumor_bell"),
    "city_guild_surety": (0.55, "rumor_iron_grove"),
    "talk_quarry": (0.50, "rumor_spring"),
    "ask_city_quarry": (0.55, "rumor_rivergate_city"),
    "talk_ford": (0.50, "rumor_iron_grove"),
    "ask_city_ford": (0.55, "rumor_rivergate_city"),
    "city_teahouse": (0.55, "rumor_cloud_step_sect"),
}
VERIFIED_RUMOR_RADIUS = 0.085

# Local activity rules stay data-driven so city/sect content can grow without
# turning PrototypeState into a chain of UI-specific conditionals.
ACTIVITY_SUPPLY_REWARD: dict[str, int] = {
    "reed_night_catch": 20,
    "reed_salt_stores": 12,
    "quarry_carry_yoke": 14,
    "ford_rope_duty": 16,
    "city_hiring_yard": 14,
    "city_caravan_master": 60,
    "mend_reed_nets": 22,
    "reed_upper_wharf": 30,
    "quarry_shift": 32,
    "quarry_road_stones": 38,
    "help_at_ford": 18,
    "ford_guide_convoy": 25,
    "city_courier_rounds": 18,
    "city_caravan_contract": 42,
    # Сверх съеденного. Само содержание на эти дни снимается: см. FEEDING_ACTIVITIES.
    "forage_roadside": 10,
}
# Mundane work is a safety net, not an infinite optimal build. The last value is
# reused on later completions; advanced contracts retain a better floor than
# the first trivial job. Foraging is deliberately excluded so a stranded hero
# can always recover.
ACTIVITY_SUPPLY_REWARD_SEQUENCE: dict[str, tuple[int, ...]] = {
    "reed_night_catch": (20, 16, 12, 9),
    "quarry_carry_yoke": (14, 11, 8, 6),
    "ford_rope_duty": (16, 13, 10, 7),
    "city_hiring_yard": (14, 11, 9, 7),
    "mend_reed_nets": (22, 17, 12, 8),
    "reed_upper_wharf": (30, 24, 18, 14),
    "quarry_shift": (32, 24, 17, 10),
    "quarry_road_stones": (38, 31, 24, 18),
    "help_at_ford": (18, 15, 11, 8),
    "ford_guide_convoy": (25, 21, 17, 13),
    "city_courier_rounds": (18, 14, 11, 8),
    "city_caravan_contract": (42, 34, 27, 20),
}
ACTIVITY_MASTERY_REPEAT_FACTORS = (1.0, 1.0, 0.5, 0.0)
ACTIVITY_SUPPLY_COST: dict[str, int] = {
    "reed_salt_stores": 12,
    "city_guild_surety": 20,
    "city_buy_march_manual": 35,
    "city_buy_red_rush_manual": 40,
}
ACTIVITY_ALLOWED_VESSELS: dict[str, tuple[str, ...]] = {
    "city_observe_qi_thread": ("dantian",),
    "city_buy_march_manual": ("bones",),
    "city_buy_red_rush_manual": ("blood",),
    "sect_study_qi_steps": ("dantian",),
    "sect_temper_cloud_stairs": ("bones",),
    # Практика развития принадлежит своему основанию. Без выбранного
    # вместилища круг некуда класть, и занятие отказывает честно.
    "still_breath": ("dantian",),
    "stone_carry": ("bones",),
}
ACTIVITY_TECHNIQUE_GRANTS: dict[str, str] = {
    "city_observe_qi_thread": "thread_of_qi",
    "city_buy_march_manual": "long_march",
    "city_buy_red_rush_manual": "red_rush",
    "sect_study_qi_steps": "thread_of_qi",
    "sect_temper_cloud_stairs": "long_march",
}
ACTIVITY_VESSEL_REVEALS: dict[str, tuple[str, ...]] = {
    "study_body_limits": ("bones",),
    "city_physician": ("dantian", "blood"),
    "quarry_resonance_drill": ("bones",),
    "sect_request_entry": ("dantian",),
}
ACTIVITY_INSIGHT_REWARD: dict[str, int] = {
    "quarry_resonance_drill": 1,
    "sect_contemplate_tablets": 2,
}
# Мигрированные занятия (`road_training`, `reed_channel_marks`) отсюда убраны:
# их опыт Пути объявлен и начисляется планом занятия.
ACTIVITY_JOURNEY_XP_REWARD: dict[str, int] = {
    "reed_salt_stores": 25,
    "quarry_wedge_rhythm": 30,
    "ford_safe_detour": 80,
    "city_caravan_master": 70,
    "reed_upper_wharf": 35,
    "quarry_road_stones": 20,
    "ford_guide_convoy": 45,
    "ford_read_flood": 70,
    "city_courier_rounds": 20,
    "city_caravan_contract": 55,
    "city_registry_routes": 90,
}
ACTIVITY_REQUIRES_SECT_ENTRY = frozenset({
    "sect_study_qi_steps", "sect_temper_cloud_stairs",
    "sect_contemplate_tablets",
})

PLACE_TALK_RADIUS = 0.02

# Занятия, которые являются культивацией: только они кормят вместилище.
# Разговор и дорожное дело стоят дней, но силы не дают.
# Какое место на что намекает: вместилище нельзя выбрать, пока мир его не
# показал. Кровь узнаётся не в месте, а в бою — см. FIGHT_REVEALS_VESSEL.
VESSEL_HINTS: dict[str, str] = {
    "ruined_monastery": "bones",
    "iron_grove": "bones",
    "spirit_spring": "dantian",
    "mirror_pond": "dantian",
    "abandoned_kiln": "blood",
}
FIGHT_REVEALS_VESSEL = "blood"
# Разговор тоже показывает основание: каменотёсы живут телом.
TALK_REVEALS_VESSEL: dict[str, str] = {"talk_quarry": "bones"}
VESSEL_HINT_NOTE = {
    "bones": "Здесь держатся телом, а не запасом. Кости могут стать основанием.",
    "dantian": "Сила стоит в воздухе ровно. Так копят в даньтяне.",
    "blood": "Жар поднимается из тела сам. Так живут на крови.",
}

# Прозрение — валюта понимания. Копится редко и тратится на вывод техник.
INSIGHT_FOR_DISCOVERY = 1
INSIGHT_FOR_FIGHT = 1
INSIGHT_FOR_FLAW_LESSON = 1

# Что даёт место, когда его нашли: техника, которую там показывают.
PLACE_TEACHES: dict[str, str] = {
    "ruined_monastery": "iron_stance",
    "spirit_spring": "still_pool",
    "abandoned_kiln": "first_spark",
}

CULTIVATION_ACTIVITIES = frozenset({
    "qi_meditation", "bell_trial", "absorb_spring", "iron_bark_trial",
    "study_mirror_pond", "still_breath",
})

# A long activity without a word is the same dead air as an empty road. One line
# per 45 days of progress keeps the rhythm rule true for занятия too.
ACTIVITY_BEAT_DAYS = 45
ACTIVITY_BEATS: dict[str, tuple[str, ...]] = {
    "qi_meditation": (
        "Дыхание выровнено; Ци поступает в даньтянь без помех.",
        "Запас Ци вырос, но часть накопленного уже уходит через меридианы.",
    ),
    "bell_trial": (
        "После первого месяца звон сохраняется в костях даже во время сна.",
        "Удар колокола больше не сбивает дыхание.",
        "Ладони и предплечья привыкли к повторной нагрузке.",
        "Нагрузка от удара проходит через всё тело без потери стойки.",
    ),
    "absorb_spring": (
        "Холод источника вызывает боль и мешает удерживать дыхание.",
        "К середине занятия ладони перестают неметь после выхода из воды.",
    ),
    "iron_bark_trial": (
        "В первый месяц удары деревьев регулярно сбивают стойку.",
        "Герой научился ставить стопы между корнями.",
        "Кости начали принимать нагрузку раньше мышц.",
        "Удар проходит через корпус в землю без потери дыхания.",
        "Герой удерживает стойку при полной силе удара.",
    ),
    "study_mirror_pond": (
        "В задержке отражения стало видно движение Ци через даньтянь и меридианы.",
    ),
}

INTRO_TITLE = "Тростниковая Заводь · 18 лет"
INTRO_TEXT = (
    "Ты вырос в Тростниковой Заводи, небольшой рыбацкой деревне на болотистом берегу. "
    "Здесь чинят сети, режут тростник и нанимаются на сезонные перевозы. Школы культивации и постоянного лекаря в деревне нет.\n\n"
    "В четырнадцать лет странствующий даос осмотрел твой даньтянь и обнаружил Пустое море Ци. "
    "Позднее уездный лекарь подтвердил диагноз: даньтянь принимает Ци, но весь запас уходит за одну ночь. "
    "Без другого основания ожидаемый срок жизни составляет около двадцати четырёх лет.\n\n"
    "Сейчас тебе восемнадцать. У тебя 18 припасов, нет наставника и нет доступа к секте. "
    "Можно заработать на дорогу, собрать сведения у местных жителей или отправиться в известное место сразу."
)
INTRO_HINT = (
    "Открой «Занятия». Работа даёт припасы, разговоры открывают направления, а повторение местных дел повышает мастерство. "
    "В путь можно выйти сразу, но каждые 12 дней дороги расходуют 1 припас."
)

# ------------------------------------------------------- P2: изъян и культивация

FLAW_BLOCKS_ACTIVITY = "qi_meditation"
FLAW_FAILURE_NOTE = (
    "За ночь даньтянь потерял весь запас Ци. Тело уменьшилось на 20 единиц; повреждение будет мешать 90 дней. "
    "Повторная обычная медитация закончится тем же результатом."
)
FLAW_HINT_NOTE = (
    "Наблюдение подтверждено: Ци проходит через тело без потерь, но не сохраняется в даньтяне после окончания практики."
)
MEDITATION_INJURY_DAYS = 90
MEDITATION_BODY_COST = 20

BODY_TEMPERING_NOTE = (
    "Телесный ответ проверен. Испытание показало, что кости могут удерживать "
    "нагрузку без запаса Ци. Срок жизни и сила возрастут после настоящей Закалки."
)

DEMO_ENDINGS = {
    "expired": "Срок вышел",
}

# ----------------------------------------------------------------- P2: бой

BANDIT_NAME = "Разбойники северной дороги"
BANDIT_STATS = {"hp": 90, "qi": 0, "attack": 22, "defense": 8, "speed": 14,
                "crit_chance": 0.08, "crit_damage": 1.6}
BANDIT_STAGE = 1
BANDIT_PATH = "body"
HERO_PATH = "body"


# ------------------------------------------------------------- P1: мир и путь

# These are facts of the world, not UI actors.  No name or position is exposed;
# the hero may only notice their consequences at a known opportunity.
WORLD_PRESSURES: tuple[WorldPressure, ...] = (
    WorldPressure("pressure_eastern_spring", "spirit_spring", 520),
    WorldPressure("pressure_mirror_stones", "mirror_pond", 430),
)

ENCOUNTER_ID = "road_bandits"
ENCOUNTER_POSITION = (0.432, 0.455)
ENCOUNTER_RADIUS = 0.028
ENCOUNTER_WARNING_RADIUS = 0.075
ENCOUNTER_WARNING = "Впереди у дороги горит костёр; слышны несколько голосов. Следов торгового лагеря нет."
ENCOUNTER_TITLE = "Засада на северной дороге"
ENCOUNTER_TEXT = ("Дорогу перекрыли трое вооружённых людей. Признаков культивации нет, "
                  "но они заранее выбрали узкий участок и подготовили засаду.")
ENCOUNTER_CHOICES: tuple[dict, ...] = (
    {"id": "avoid", "label": "Обойти холмами", "hint": "70 дней · без риска боя"},
    {"id": "push", "label": "Прорваться мимо", "hint": "8 дней · 15 припасов · вероятность раны 45%"},
    {"id": "fight", "label": "Принять бой", "hint": "3 дня · исход зависит от силы сторон"},
)
ENCOUNTER_AVOID_DAYS = 70
ENCOUNTER_PUSH_DAYS = 8
ENCOUNTER_FIGHT_DAYS = 3
INJURY_DAYS = 90
INJURY_SPEED_FACTOR = 0.75
