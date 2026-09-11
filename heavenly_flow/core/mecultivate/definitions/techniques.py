"""World and combat techniques of the MeCultivate vertical slice.

A technique is not a passive percentage: it changes a vessel rule or adds one
specific combat action.  Stable IDs are shared by discovery, progression,
preparation and the resolver.  Three older world techniques remain derivable;
the first combat package is found through authored sources instead of appearing
in a catalogue at birth.
"""

from __future__ import annotations

from dataclasses import dataclass

LEARN_OBSERVED = "observed"
LEARN_PLACE = "place"
LEARN_DERIVED = "derived"
LEARN_TEACHER = "teacher"
LEARN_TROPHY = "trophy"
LEARN_LEGACY = "legacy"


@dataclass(frozen=True)
class TechniqueDefinition:
    definition_id: str
    name: str
    vessel_id: str
    rule: str
    price: str
    systems: tuple[str, ...]
    learned_from: tuple[str, ...]


@dataclass(frozen=True)
class CombatTechniqueDefinition:
    """How an existing technique is prepared and replayed in an automatic fight."""

    technique_id: str
    role: str
    condition: str
    priority: int
    qi_cost: int
    cooldown: int
    uses: int
    base_power: int
    roles: tuple[str, ...]
    effect_modules: tuple[str, ...]
    produces_tags: tuple[str, ...]
    consumes_tags: tuple[str, ...]
    animation_cue: str
    vfx_cue: str
    sfx_cue: str


@dataclass(frozen=True)
class DerivationRecipe:
    """Собрать технику самому из принципа и основания."""

    definition_id: str
    technique_id: str
    principle_id: str
    vessel_id: str
    insight_cost: int
    days: int
    flawed_chance: float
    summary: str


TECHNIQUES: tuple[TechniqueDefinition, ...] = (
    TechniqueDefinition(
        "still_pool", "Тихая заводь", "dantian",
        "В известном месте силы даньтянь накапливает Ци, пока герой остаётся на месте, даже без отдельного занятия.",
        "Накопление прекращается сразу после начала пути.",
        ("activity", "travel"), (LEARN_PLACE, LEARN_DERIVED),
    ),
    TechniqueDefinition(
        "thread_of_qi", "Нить Ци", "dantian",
        "В бою расход Ци из даньтяня уменьшается с 20 до 10 единиц.",
        "Техника работает только при достаточном запасе Ци.",
        ("combat",), (LEARN_OBSERVED,),
    ),
    TechniqueDefinition(
        "iron_stance", "Железная стойка", "bones",
        "Каждый полностью заживший рубец даёт в бою двойную прибавку к выносливости.",
        "Без заживших ран техника не даёт дополнительной защиты.",
        ("combat", "healing"), (LEARN_PLACE, LEARN_DERIVED),
    ),
    TechniqueDefinition(
        "long_march", "Долгий переход", "bones",
        "Закалка костей растёт в трудной местности даже во время стоянки.",
        "На дороге техника не создаёт закалку.",
        ("travel", "activity"), (LEARN_OBSERVED, LEARN_DERIVED),
    ),
    TechniqueDefinition(
        "first_spark", "Первая искра", "blood",
        "Разжигание крови расходует 6 припасов вместо 12.",
        "Расход тела при разжигании не уменьшается.",
        ("activity", "resources"), (LEARN_PLACE, LEARN_DERIVED),
    ),
    TechniqueDefinition(
        "red_rush", "Красный рывок", "blood",
        "Во время пути жар крови не расходуется и сохраняется до следующего действия.",
        "Срок действия жара по-прежнему ограничен пятью днями.",
        ("travel", "combat"), (LEARN_OBSERVED, LEARN_DERIVED),
    ),
    TechniqueDefinition(
        "stone_root", "Каменный корень", "bones",
        "Даёт 9 защиты и восстанавливает 14 дыхания.",
        "10 дыхания · откат 2.", ("combat",), (LEARN_OBSERVED,),
    ),
    TechniqueDefinition(
        "bone_lock", "Костяной захват", "bones",
        "18 урона, снимает 14 дыхания и сбивает следующий ход.",
        "16 дыхания · 22 стойкости · откат 3.", ("combat",), (LEARN_OBSERVED,),
    ),
    TechniqueDefinition(
        "still_barrier", "Тихий заслон", "dantian",
        "Даёт 14 защиты.",
        "9 дыхания · 9 Ци · откат 2.", ("combat",), (LEARN_TEACHER,),
    ),
    TechniqueDefinition(
        "five_step_wind", "Пять касаний", "dantian",
        "Пять отдельных ударов по 6 урона.",
        "14 дыхания · 18 Ци · откат 3.", ("combat",), (LEARN_OBSERVED,),
    ),
    TechniqueDefinition(
        "boiling_step", "Кипящий шаг", "blood",
        "21 урон и 10 урона защите цели; своё тело −2.",
        "6 дыхания · 10 жара · откат 2.", ("combat",), (LEARN_OBSERVED,),
    ),
    TechniqueDefinition(
        "blood_lash", "Кровавый хлыст", "blood",
        "Три отдельных удара по 12; своё тело −3.",
        "9 дыхания · 18 жара · откат 2.", ("combat",), (LEARN_TEACHER,),
    ),
    TechniqueDefinition(
        "block", "Блок", "",
        "Два попадания получают на 70% меньше урона.",
        "6 дыхания при подготовке · 6 за реакцию · откат 3.",
        ("combat",), (LEARN_TROPHY,),
    ),
    TechniqueDefinition(
        "dodge", "Уворот", "",
        "Полностью отменяет одно попадание.",
        "8 дыхания при подготовке · 6 за реакцию · откат 2.",
        ("combat",), (LEARN_OBSERVED,),
    ),
    TechniqueDefinition(
        "spirit_bell", "Духовный колокол", "bones",
        "Даёт 14 защиты и один ответный удар на 8 урона.",
        "14 дыхания · 16 стойкости · откат 4.", ("combat",), (LEARN_LEGACY,),
    ),
)

COMBAT_TECHNIQUES: tuple[CombatTechniqueDefinition, ...] = (
    CombatTechniqueDefinition(
        "thread_of_qi", "подготовка", "Нужен запас Ци в даньтяне.", 80,
        4, 99, 1, 1, ("setup", "guard"),
        ("effect.barrier", "effect.method_draw"), ("qi_thread",), (),
        "qi_thread", "vfx.qi_thread", "sfx.technique_soft",
    ),
    CombatTechniqueDefinition(
        "iron_stance", "защита", "Нужен хотя бы один полностью заживший рубец.", 70,
        0, 4, 3, 1, ("reaction", "guard"),
        ("effect.guard", "effect.resist_displacement"), ("rooted_guard",), (),
        "iron_guard", "vfx.iron_guard", "sfx.guard_low",
    ),
    CombatTechniqueDefinition(
        "red_rush", "натиск", "Нужен действующий жар крови.", 90,
        0, 99, 1, 18, ("opener", "movement", "attack"),
        ("effect.damage", "effect.evade"), ("rushing",), (),
        "red_rush", "vfx.blood_rush", "sfx.rush_low",
    ),
    CombatTechniqueDefinition(
        "stone_root", "защита", "Доступен, пока хватает дыхания.", 62,
        0, 2, 99, 0, ("guard", "recovery"),
        ("effect.guard", "effect.breath"), ("rooted_guard",), (),
        "root", "vfx.ward", "sfx.guard_low"),
    CombatTechniqueDefinition(
        "bone_lock", "контроль", "Нужно 22 стойкости.", 78,
        22, 3, 99, 18, ("attack", "control"),
        ("effect.damage", "effect.stun"), ("stagger",), (),
        "lock", "vfx.binding", "sfx.hit_low"),
    CombatTechniqueDefinition(
        "still_barrier", "защита", "Нужно 9 Ци.", 70,
        9, 2, 99, 0, ("guard",),
        ("effect.barrier",), ("guarded",), (),
        "barrier", "vfx.ward", "sfx.technique_soft"),
    CombatTechniqueDefinition(
        "five_step_wind", "серия", "Нужно 18 Ци.", 82,
        18, 3, 99, 6, ("attack", "burst"),
        ("effect.multihit",), ("pressure",), (),
        "wind", "vfx.sword_volley", "sfx.technique_soft"),
    CombatTechniqueDefinition(
        "boiling_step", "натиск", "Нужно 10 жара.", 88,
        10, 2, 99, 21, ("attack", "opener"),
        ("effect.damage", "effect.guard_break"), ("rushing",), (),
        "dash", "vfx.blood_dash", "sfx.rush_low"),
    CombatTechniqueDefinition(
        "blood_lash", "серия", "Нужно 18 жара.", 80,
        18, 2, 99, 12, ("attack", "burst"),
        ("effect.multihit", "effect.self_damage"), ("bleeding",), (),
        "lash", "vfx.blood_lash", "sfx.hit_low"),
    CombatTechniqueDefinition(
        "block", "реакция", "Требует дыхания на каждое принятое попадание.", 74,
        0, 3, 99, 0, ("reaction", "guard"),
        ("effect.block",), ("blocking",), (),
        "block", "vfx.block", "sfx.guard_low"),
    CombatTechniqueDefinition(
        "dodge", "реакция", "Не действует против неизбежных попаданий.", 76,
        0, 2, 99, 0, ("reaction", "movement"),
        ("effect.dodge",), ("evading",), (),
        "dodge", "vfx.dodge", "sfx.rush_low"),
    CombatTechniqueDefinition(
        "spirit_bell", "контрудар", "Нужно 16 стойкости.", 86,
        16, 4, 99, 8, ("guard", "counter"),
        ("effect.barrier", "effect.counter"), ("bell_guard",), (),
        "barrier", "vfx.bell", "sfx.technique_soft"),
)

RECIPES: tuple[DerivationRecipe, ...] = (
    DerivationRecipe(
        "derive_still_pool", "still_pool", "held_is_not_given", "dantian", 2, 30, 0.35,
        "Соединить принцип удержанного места с накоплением Ци в даньтяне."),
    DerivationRecipe(
        "derive_iron_stance", "iron_stance", "broken_holds_better", "bones", 2, 25, 0.30,
        "Использовать полностью зажившие рубцы как опоры защитной стойки."),
    DerivationRecipe(
        "derive_red_rush", "red_rush", "do_not_hoard", "blood", 2, 20, 0.40,
        "Сохранить краткий жар крови во время движения и потратить его в следующем действии."),
)

_TECHNIQUES = {row.definition_id: row for row in TECHNIQUES}
_COMBAT_TECHNIQUES = {row.technique_id: row for row in COMBAT_TECHNIQUES}
_RECIPES = {row.definition_id: row for row in RECIPES}


def technique(definition_id: str) -> TechniqueDefinition | None:
    return _TECHNIQUES.get(definition_id)


def combat_technique(definition_id: str) -> CombatTechniqueDefinition | None:
    return _COMBAT_TECHNIQUES.get(definition_id)


def recipe(definition_id: str) -> DerivationRecipe | None:
    return _RECIPES.get(definition_id)
