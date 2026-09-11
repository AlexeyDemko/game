"""Production-каталог трёх направлений боя и их приёмов.

Сейчас направление задаёт базовую механику бойца. Позже внутри направления
появятся стили: например, буддийская школа внутри развития тела. Стили не
добавляются заранее: сначала лаборатория должна доказать, что четыре приёма,
усталость и порядок связки уже дают понятный бой.
"""

from __future__ import annotations

from dataclasses import dataclass, field

BODY = "body"
QI = "qi"
BLOOD = "blood"
MAX_ACTIVE_MOVES = 4
VFX_KINDS = frozenset({
    "palm_wave", "ward", "binding", "mountain", "sword", "sword_volley",
    "spirit_gate", "blood_claw", "blood_dash", "blood_lash",
    "blood_verdict", "breath", "triple_fist", "sword_fan", "bell", "block", "dodge",
})


@dataclass(frozen=True)
class SchoolDefinition:
    definition_id: str
    name: str
    resource_name: str
    line: str
    wins_when: str
    loses_when: str
    hp: int
    breath: int
    speed: int
    guard: int
    start_resource: int
    # Сколько дыхания возвращается за обмен. Это третья ось различий: тело
    # дышит ровно, Ци экономно, кровь — как получится.
    breath_regen: int
    # Сколько ресурса приходит само каждый обмен и откуда.
    resource_per_exchange: int
    resource_from_damage: float
    # Демоническая кровь платит телом за собственный жар.
    burn_per_exchange: float
    # Три ответа на чужую защиту — это и есть весь треугольник.
    # Ци бьёт в точку и защиту не замечает; кровь её ломает силой; тело
    # само и есть защита, зато его можно остановить захватом.
    guard_pierce: float = 0.0
    stun_immune: bool = False


SCHOOLS: tuple[SchoolDefinition, ...] = (
    SchoolDefinition(
        BODY, "Закалённое тело", "Стойкость",
        "Получает стойкость, когда пропускает урон.",
        "в затяжном бою",
        "против быстрого натиска",
        hp=128, breath=104, speed=8, guard=5,
        start_resource=0, breath_regen=9, resource_per_exchange=0,
        resource_from_damage=0.8, burn_per_exchange=0.0,
    ),
    SchoolDefinition(
        QI, "Внутренняя Ци", "Ци",
        "Тратит запас Ци и игнорирует часть защиты.",
        "пока хватает Ци",
        "после расхода запаса Ци",
        hp=122, breath=118, speed=12, guard=3,
        start_resource=60, breath_regen=6, resource_per_exchange=0,
        resource_from_damage=0.0, burn_per_exchange=0.0,
        guard_pierce=0.6,
    ),
    SchoolDefinition(
        BLOOD, "Демоническая кровь", "Жар",
        "Получает жар каждый обмен; жар отнимает тело.",
        "в начале боя",
        "в затяжном бою",
        hp=106, breath=74, speed=14, guard=2,
        start_resource=30, breath_regen=4, resource_per_exchange=10,
        resource_from_damage=0.0, burn_per_exchange=0.85,
        stun_immune=True,
    ),
)

_SCHOOL_BY_ID = {row.definition_id: row for row in SCHOOLS}


@dataclass(frozen=True)
class MoveDefinition:
    definition_id: str
    school_id: str
    name: str
    line: str
    # Цена
    breath: int
    resource: int
    cooldown: int
    # Действие
    power: int
    speed: int
    hits: int = 1
    guard_gain: int = 0
    guard_break: int = 0
    breath_damage: int = 0
    stun: int = 0
    self_damage: int = 0
    heal_breath: int = 0
    heal_hp: int = 0
    # Условие, при котором приём вообще годится
    needs_resource: int = 0
    needs_hp_below: float = 0.0
    needs_target_hp_below: float = 0.0
    # Анимация: имя ключевой позы, цвет вспышки, экранный эффект
    animation: str = "strike"
    vfx: str = "palm_wave"
    tint: str = "#c8d5e8"
    shake: float = 0.4
    basic: bool = False
    tags: tuple[str, ...] = ()
    defense: str = ""
    breath_damage_per_hit: int = 0
    unavoidable: bool = False
    bell_power: int = 0
    max_uses: int = 0


MOVES: tuple[MoveDefinition, ...] = (
    # ------------------------------------------------------- закалённое тело
    MoveDefinition(
        "iron_palm", BODY, "Железная ладонь",
        "15 урона. Базовый удар.",
        breath=8, resource=0, cooldown=0, power=15, speed=6,
        animation="palm", vfx="palm_wave", tint="#d9c58a", shake=0.35, basic=True,
    ),
    MoveDefinition(
        "stone_root", BODY, "Каменный корень",
        "Защита +9, дыхание +14.",
        breath=10, resource=0, cooldown=2, power=0, speed=3,
        guard_gain=9, heal_breath=14,
        animation="root", vfx="ward", tint="#8fa39b", shake=0.15, tags=("guard",),
    ),
    MoveDefinition(
        "bone_lock", BODY, "Костяной захват",
        "18 урона, снимает 14 дыхания и сбивает ход.",
        breath=16, resource=22, cooldown=3, power=18, speed=4,
        breath_damage=14, stun=1, needs_resource=22,
        animation="lock", vfx="binding", tint="#b98a5a", shake=0.5, tags=("control",),
    ),
    MoveDefinition(
        "mountain_fall", BODY, "Обвал",
        "42 урона, ломает 12 защиты. Цель ниже 55% тела.",
        breath=22, resource=60, cooldown=4, power=42, speed=2,
        guard_break=12, needs_resource=60, needs_target_hp_below=0.55,
        animation="fall", vfx="mountain", tint="#e7a05a", shake=1.0, tags=("finisher",),
    ),

    # -------------------------------------------------------- внутренняя Ци
    MoveDefinition(
        "jade_needle", QI, "Нефритовая игла",
        "12 урона. Базовый быстрый удар.",
        breath=6, resource=0, cooldown=0, power=12, speed=11,
        animation="needle", vfx="sword", tint="#7ec0b4", shake=0.3, basic=True,
    ),
    MoveDefinition(
        "still_barrier", QI, "Тихий заслон",
        "Защита +14. Требует 9 Ци.",
        breath=9, resource=9, cooldown=2, power=0, speed=13,
        guard_gain=14, needs_resource=9,
        animation="barrier", vfx="ward", tint="#9fd8cd", shake=0.1, tags=("guard",),
    ),
    MoveDefinition(
        "five_step_wind", QI, "Пять касаний",
        "Пять ударов по 6 урона.",
        breath=14, resource=18, cooldown=3, power=6, speed=14, hits=5,
        needs_resource=18,
        animation="wind", vfx="sword_volley", tint="#cfeaff", shake=0.55, tags=("burst",),
    ),
    MoveDefinition(
        "empty_gate", QI, "Пустые врата",
        "34 урона, ломает 18 защиты. Цель ниже 50% тела.",
        breath=20, resource=40, cooldown=5, power=34, speed=9,
        guard_break=18, needs_resource=40, needs_target_hp_below=0.5,
        animation="gate", vfx="spirit_gate", tint="#dff3ff", shake=0.95, tags=("finisher",),
    ),

    # --------------------------------------------------- демоническая кровь
    MoveDefinition(
        "red_claw", BLOOD, "Красный коготь",
        "17 урона. Базовый быстрый удар.",
        breath=5, resource=0, cooldown=0, power=17, speed=13,
        animation="claw", vfx="blood_claw", tint="#c96a5a", shake=0.4, basic=True,
    ),
    MoveDefinition(
        "boiling_step", BLOOD, "Кипящий шаг",
        "21 урон, ломает 10 защиты. Своё тело −2.",
        breath=6, resource=10, cooldown=2, power=21, speed=18,
        self_damage=2, guard_break=10, needs_resource=10,
        animation="dash", vfx="blood_dash", tint="#e0705a", shake=0.5, tags=("opener",),
    ),
    MoveDefinition(
        "blood_lash", BLOOD, "Кровавый хлыст",
        "Три удара по 12 урона. Своё тело −3.",
        breath=9, resource=18, cooldown=2, power=12, speed=12, hits=3,
        self_damage=3, needs_resource=18,
        animation="lash", vfx="blood_lash", tint="#d0453c", shake=0.7, tags=("burst",),
    ),
    MoveDefinition(
        "crimson_verdict", BLOOD, "Багровый приговор",
        "52 урона, ломает 14 защиты. Своё тело −10.",
        breath=16, resource=52, cooldown=5, power=52, speed=16,
        self_damage=10, guard_break=14, needs_resource=52,
        needs_target_hp_below=0.5,
        animation="verdict", vfx="blood_verdict", tint="#ff5b46", shake=1.2, tags=("finisher",),
    ),
)

_MOVE_BY_ID = {row.definition_id: row for row in MOVES}
MOVES += (
    MoveDefinition(
        "triple_fist", BODY, "Три кулака", "Три удара по 9. Каждое попадание снимает 4 дыхания.",
        breath=18, resource=18, cooldown=3, power=9, speed=5, hits=3,
        needs_resource=18, breath_damage_per_hit=4, animation="palm", vfx="triple_fist",
        tint="#f2ce88", shake=0.35, tags=("pressure",),
    ),
    MoveDefinition(
        "spirit_bell", BODY, "Духовный колокол", "Щит +14. Пока он держится: одна ответная волна на 8 урона. Два обмена.",
        breath=14, resource=16, cooldown=4, power=0, speed=28,
        needs_resource=16, guard_gain=14, bell_power=8, animation="barrier", vfx="bell",
        tint="#f2ce88", shake=0.1, tags=("guard", "counter"),
    ),
    MoveDefinition(
        "sword_fan", QI, "Веер мечей", "Три удара по 10. Наведённые мечи нельзя избежать уворотом.",
        breath=18, resource=24, cooldown=3, power=10, speed=10, hits=3,
        needs_resource=24, unavoidable=True, animation="wind", vfx="sword_fan",
        tint="#b2fff1", shake=0.3, tags=("burst", "homing"),
    ),
)
_MOVE_BY_ID.update({row.definition_id: row for row in MOVES})

# Связка по умолчанию: порядок, в котором боец пробует приёмы. Это и есть вся
# тактика — ни стоек, ни целей.
DEFAULT_LOADOUT = {
    BODY: ("mountain_fall", "bone_lock", "stone_root", "iron_palm"),
    QI: ("empty_gate", "five_step_wind", "still_barrier", "jade_needle"),
    BLOOD: ("crimson_verdict", "blood_lash", "boiling_step", "red_claw"),
}

# Передышка не принадлежит школе. Её можно поставить в связку явно — тогда
# боец отступит на полшага сам, не дожидаясь, пока приёмы кончатся. Против
# того, кто заканчивает бой за пять вдохов, это подарок противнику; против
# того, кто тянет, — единственный способ бить в полную силу.
REST = MoveDefinition(
    "catch_breath", "", "Передышка",
    "Дыхание +30. Урона нет.",
    breath=0, resource=0, cooldown=1, power=0, speed=1,
    heal_breath=30, animation="rest", vfx="breath", tint="#7d8f9c", shake=0.05,
)
_MOVE_BY_ID[REST.definition_id] = REST
BLOCK = MoveDefinition(
    "block", "", "Блок", "Два попадания слабее на 70%. По 6 дыхания за блок. Держится два обмена.",
    breath=6, resource=0, cooldown=3, power=0, speed=40,
    defense="block", animation="block", vfx="block", tags=("defense",),
)
DODGE = MoveDefinition(
    "dodge", "", "Уворот", "Избегает одного попадания за 6 дыхания. Держится два обмена.",
    breath=8, resource=0, cooldown=2, power=0, speed=40,
    defense="dodge", animation="dodge", vfx="dodge", tags=("defense",),
)
COMMON_MOVES = (REST, BLOCK, DODGE)
_MOVE_BY_ID.update({row.definition_id: row for row in COMMON_MOVES})

# Existing world techniques keep their save-stable IDs.  They are production
# forms, but are not added to MOVES: the Lab's fifteen-form catalogue must not
# silently grant techniques that the hero has to find in the world.
WORLD_MOVES = (
    MoveDefinition(
        "thread_of_qi", QI, "Нить Ци",
        "Защита +12. Один раз за бой.",
        breath=4, resource=0, cooldown=99, power=0, speed=15,
        guard_gain=12, animation="barrier", vfx="ward", tint="#9fd8cd",
        shake=0.1, tags=("setup", "guard"), max_uses=1,
    ),
    MoveDefinition(
        "iron_stance", BODY, "Железная стойка",
        "Защита +9. До трёх раз за бой.",
        breath=0, resource=0, cooldown=4, power=0, speed=18,
        guard_gain=9, animation="root", vfx="ward", tint="#d9c58a",
        shake=0.1, tags=("reaction", "guard"), max_uses=3,
    ),
    MoveDefinition(
        "red_rush", BLOOD, "Красный рывок",
        "18 урона. Один раз за бой.",
        breath=0, resource=0, cooldown=99, power=18, speed=20,
        animation="dash", vfx="blood_dash", tint="#e0705a", shake=0.5,
        tags=("opener", "movement", "attack"), max_uses=1,
    ),
)

ENCOUNTER_MOVES = (
    MoveDefinition(
        "bandit_road_press", BODY, "Зажим на дороге",
        "18 урона. Повторяется после короткой передышки.",
        breath=7, resource=0, cooldown=2, power=18, speed=8,
        animation="palm", vfx="triple_fist", tint="#b98a5a", shake=0.4,
        tags=("attack", "control"),
    ),
)
_MOVE_BY_ID.update({row.definition_id: row for row in WORLD_MOVES + ENCOUNTER_MOVES})

# Reference builds make the new mechanics reachable without changing the old baseline.
BUILD_PRESETS = {
    BODY: {"pressure": ("triple_fist", "bone_lock", "stone_root", "iron_palm"),
           "defense": ("spirit_bell", "bone_lock", "block", "iron_palm")},
    QI: {"pressure": ("sword_fan", "still_barrier", "five_step_wind", "jade_needle"),
         "defense": ("dodge", "still_barrier", "sword_fan", "jade_needle")},
    BLOOD: {"pressure": DEFAULT_LOADOUT[BLOOD],
            "defense": ("blood_lash", "boiling_step", "dodge", "red_claw")},
}


def school(school_id: str) -> SchoolDefinition | None:
    return _SCHOOL_BY_ID.get(school_id)


def move(move_id: str) -> MoveDefinition | None:
    return _MOVE_BY_ID.get(move_id)


def moves_of(school_id: str) -> list[MoveDefinition]:
    return [row for row in MOVES if row.school_id == school_id]


def basic_move(school_id: str) -> MoveDefinition:
    return next(row for row in moves_of(school_id) if row.basic)
