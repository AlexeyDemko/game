"""Схема занятия: несколько выходов, цена, условия и устойчивая фаза.

Сейчас исход занятия собран из восьми отдельных таблиц содержания и цепочки
`elif activity_id == ...` в состоянии. Прочитать по одному занятию, что оно
на самом деле даёт, нельзя нигде: надо открыть восемь мест и одну функцию.
Поэтому занятия и ощущаются одинаковыми — разницу между ними негде увидеть.

Здесь у занятия появляется одна запись: что оно даёт, чего стоит, что требует,
что открывает, чьим ответом на изъян является, какая цель им приближается, что
остаётся при прерывании и какая фаза даёт устойчивый результат.

Форма взята из «Пути Вознесения» — продолжительное действие с несколькими
выходами сразу, — но каталог оттуда не копируется: MeCultivate держит свои дни,
карту, сохранения и правила прерывания.

Правила модуля:

* запись **описывает** уже существующее поведение, а не заводит второе. План,
  который обещает то, чего занятие не делает, ловится `validate`;
* новых ресурсов, мест и людей здесь нет — только те выходы, которые состояние
  уже умеет начислять;
* текст не является ключом; ключи — стабильные `definition_id`.

Модуль чистый: ни Qt, ни presentation.
"""

from __future__ import annotations

from dataclasses import dataclass, field

SCHEMA_VERSION = 2

# --------------------------------------------------------------------- выходы
# Каждый вид — это то, что состояние уже умеет менять. Новый вид добавляется
# только вместе с кодом, который его начисляет.
GAIN_SUPPLIES = "supplies"          # припасы
GAIN_INSIGHT = "insight"            # прозрение
GAIN_JOURNEY = "journey"            # опыт Пути странника
GAIN_MASTERY = "mastery"            # местное мастерство, ref — его id
GAIN_RUMOR = "rumor"                # слух, ref — его id
GAIN_KNOWLEDGE = "knowledge"        # понятый факт о себе или о мире
GAIN_STANDING = "standing"          # вес у хозяев места
GAIN_BODY = "body"                  # тело: отрицательное значение — цена
GAIN_PREPARATION = "preparation"    # запас вместилища, ref — его id
GAIN_CONDITIONING = "conditioning"  # уровень стойки: постоянное развитие тела
GAIN_VESSEL = "vessel"              # названное основание, ref — его id
GAIN_INJURY_RELIEF = "injury_relief"  # дни раны, которые снимает восстановление

GAIN_KINDS = frozenset({
    GAIN_SUPPLIES, GAIN_INSIGHT, GAIN_JOURNEY, GAIN_MASTERY, GAIN_RUMOR,
    GAIN_KNOWLEDGE, GAIN_STANDING, GAIN_BODY, GAIN_PREPARATION,
    GAIN_CONDITIONING, GAIN_INJURY_RELIEF, GAIN_VESSEL,
})

# ------------------------------------------------------------------ владелец
# Главное правило SB3: у каждого выхода ровно один тот, кто его начисляет.
# Двойная выплата — не «редкий случай», а следствие того, что владельца никто
# не назвал. Здесь он назван, и `validate` не пропускает выход без владельца.
OWNER_PLAN = "plan"      # исполнитель плана платит в конце цикла
OWNER_PHASE = "phase"    # устойчивая фаза платит на своей доле занятия
OWNER_SHARED = "shared"  # платит общий механизм всех занятий: мастерство,
                         # дневной цикл вместилища. План только объявляет.

OWNERS = frozenset({OWNER_PLAN, OWNER_PHASE, OWNER_SHARED})

# ----------------------------------------------------------------------- цена
COST_DAYS = "days"
COST_SUPPLIES = "supplies"
COST_BODY = "body"
COST_INJURY = "injury"

COST_KINDS = frozenset({COST_DAYS, COST_SUPPLIES, COST_BODY, COST_INJURY})

# ------------------------------------------------------------------- условия
REQUIRE_PLACE = "place"
REQUIRE_MASTERY = "mastery"
REQUIRE_VESSEL = "vessel"
REQUIRE_KNOWLEDGE = "knowledge"

REQUIRE_KINDS = frozenset({REQUIRE_PLACE, REQUIRE_MASTERY, REQUIRE_VESSEL,
                           REQUIRE_KNOWLEDGE})

# ------------------------------------------------------------------ открытия
UNLOCK_ACTIVITY = "activity"
UNLOCK_RUMOR = "rumor"
UNLOCK_TECHNIQUE = "technique"
UNLOCK_VESSEL = "vessel"
UNLOCK_RECIPE = "recipe"

UNLOCK_KINDS = frozenset({UNLOCK_ACTIVITY, UNLOCK_RUMOR, UNLOCK_TECHNIQUE,
                          UNLOCK_VESSEL, UNLOCK_RECIPE})

# ------------------------------------------------- что переживает прерывание
# Дни, уже прожитые в занятии, сохраняются всегда: они действительно прожиты.
# Политика говорит о другом — о результате.
INTERRUPT_KEEP_DAYS = "days"            # только потраченные дни
INTERRUPT_KEEP_MILESTONES = "milestones"  # плюс уже пройденные устойчивые фазы
INTERRUPT_POLICIES = frozenset({INTERRUPT_KEEP_DAYS, INTERRUPT_KEEP_MILESTONES})

# ------------------------------------------------------ повтор без бесконечности
# Повторяемая практика полезна ровно до объявленного предела. Дальше повтор —
# уже не выбор игрока, а забытая полоса. Поэтому предел объявляется в плане, а
# исполнитель обязан остановиться сам и назвать причину.
REPEAT_ONCE = "once"                    # один круг; так работает всё остальное
REPEAT_UNTIL_PHASE = "until_phase"      # пока не пройдена названная фаза
REPEAT_UNTIL_LIMIT = "until_limit"      # пока вместилище не набрало предел
REPEAT_UNTIL_MASTERY = "until_mastery"  # пока выучка не достигла уровня
REPEAT_UNTIL_CONDITIONING = "until_conditioning"  # пока стойка не упёрлась в предел ступени
REPEAT_UNTIL_WHOLE = "until_whole"      # пока тело не цело и рана не прошла

REPEAT_MODES = frozenset({REPEAT_ONCE, REPEAT_UNTIL_PHASE, REPEAT_UNTIL_LIMIT,
                          REPEAT_UNTIL_MASTERY, REPEAT_UNTIL_CONDITIONING,
                          REPEAT_UNTIL_WHOLE})

# Выучка бывает двух родов: местное мастерство со своим id и общий уровень
# Пути. Отдельная строка нужна, чтобы `until_mastery` умел говорить об обоих.
JOURNEY_TRACK = "journey"

# Причины остановки. Причина — часть контракта: игрок обязан узнать, почему
# повтор кончился, а не увидеть внезапно остановленную полосу.
STOP_LIMIT = "limit_reached"
STOP_CONDITIONING = "conditioning_capped"
STOP_WHOLE = "body_whole"
STOP_MASTERY = "mastery_reached"
STOP_PHASE = "phase_reached"
STOP_SUPPLIES = "not_enough_supplies"
STOP_BODY = "body_too_low"
STOP_NO_PROGRESS = "no_progress"
STOP_UNAVAILABLE = "activity_unavailable"
STOP_INTERRUPTED = "interrupted"

STOP_REASONS = frozenset({STOP_LIMIT, STOP_MASTERY, STOP_PHASE, STOP_SUPPLIES,
                          STOP_BODY, STOP_NO_PROGRESS, STOP_UNAVAILABLE,
                          STOP_INTERRUPTED, STOP_CONDITIONING, STOP_WHOLE})

STOP_NOTES: dict[str, str] = {
    STOP_LIMIT: "Повтор остановлен: вместилище больше не принимает запас.",
    STOP_CONDITIONING: "Повтор остановлен: стойка дошла до предела нынешней "
                       "ступени. Дальше её раздвинет только прорыв.",
    STOP_WHOLE: "Повтор остановлен: тело цело, рана прошла.",
    STOP_MASTERY: "Повтор остановлен: нужный уровень выучки набран.",
    STOP_PHASE: "Повтор остановлен: практика объяснила то, ради чего шла.",
    STOP_SUPPLIES: "Повтор остановлен: на следующий круг не хватает припасов.",
    STOP_BODY: "Повтор остановлен: тело больше не выдержит такой круг.",
    STOP_NO_PROGRESS: "Повтор остановлен: круг прошёл, а прибавки не случилось.",
    STOP_UNAVAILABLE: "Повтор остановлен: здесь это дело больше не доступно.",
    STOP_INTERRUPTED: "Повтор остановлен.",
}

# Ниже какого тела повтор не начинает новый круг. Практика вправе стоить тела,
# но не вправе доводить до смерти незаметно для игрока.
REPEAT_BODY_FLOOR = 25

# --------------------------------------------------- какую цель это приближает
GOAL_UNDERSTAND_FLAW = "understand_flaw"
GOAL_FIND_VESSEL = "find_vessel"
GOAL_PREPARE_ROAD = "prepare_road"
GOAL_LOCAL_STANDING = "local_standing"
GOAL_TEMPER_BODY = "temper_body"

GOALS: dict[str, str] = {
    GOAL_UNDERSTAND_FLAW: "Понять, как устроен изъян",
    GOAL_FIND_VESSEL: "Найти, где держать силу вне даньтяня",
    GOAL_PREPARE_ROAD: "Собраться в дорогу",
    GOAL_LOCAL_STANDING: "Стать в Заводи своим",
    GOAL_TEMPER_BODY: "Сделать тело пригодным для боя",
}


@dataclass(frozen=True)
class Gain:
    kind: str
    amount: int = 0
    ref: str = ""
    note: str = ""
    # Кто именно начисляет этот выход. По умолчанию — исполнитель плана.
    owner: str = OWNER_PLAN


@dataclass(frozen=True)
class Cost:
    kind: str
    amount: int = 0
    note: str = ""


@dataclass(frozen=True)
class Requirement:
    kind: str
    ref: str = ""
    amount: int = 0


@dataclass(frozen=True)
class Unlock:
    kind: str
    ref: str = ""
    note: str = ""


@dataclass(frozen=True)
class MilestoneEffect:
    """Устойчивый результат смысловой фазы.

    Он начисляется на своей доле занятия и переживает прерывание, если политика
    это объявляет. Именно это отличает фазу от деления на пустой полосе: игрок,
    остановившийся на середине, всё равно что-то унёс.
    """

    definition_id: str
    fraction: float
    effect: str
    ref: str = ""
    note: str = ""


@dataclass(frozen=True)
class Repeat:
    """До каких пор повторять и чем измеряется «до сих пор».

    ``ref`` — то, чем меряется предел: вместилище для ``until_limit``, выучка
    для ``until_mastery``, фаза для ``until_phase``.
    """

    mode: str = REPEAT_ONCE
    ref: str = ""
    amount: int = 0
    note: str = ""


@dataclass(frozen=True)
class ActivityPlan:
    definition_id: str
    goal_contribution: str
    gains: tuple[Gain, ...] = ()
    costs: tuple[Cost, ...] = ()
    requirements: tuple[Requirement, ...] = ()
    unlocks: tuple[Unlock, ...] = ()
    # Для какого изъяна или основания это занятие является ответом. Пусто —
    # занятие ничьё: оно поддерживает жизнь, а не Путь.
    path_roles: tuple[str, ...] = ()
    milestone_effects: tuple[MilestoneEffect, ...] = ()
    interrupt_policy: str = INTERRUPT_KEEP_DAYS
    repeat: Repeat = field(default_factory=Repeat)


# Устойчивые эффекты фаз. Пока их два вида, и оба состояние уже умеет.
EFFECT_KNOWLEDGE = "knowledge"   # понятый факт; ref — его имя
EFFECT_RUMOR = "rumor"           # услышанный слух; ref — его id

EFFECT_KINDS = frozenset({EFFECT_KNOWLEDGE, EFFECT_RUMOR})

# Понятые факты. Их немного и они уже есть в состоянии под своими полями.
KNOWLEDGE_FLAW = "flaw_understood"

KNOWLEDGE_NOTES: dict[str, str] = {
    KNOWLEDGE_FLAW: "Утечка подтверждена: даньтянь не держит запас до утра.",
}

# Вместилища, в которые практика вправе класть запас. Список короткий нарочно:
# новый вид запаса добавляется вместе с циклом, который его тратит.
PREPARED_VESSELS = ("dantian", "bones", "blood")


PLANS: tuple[ActivityPlan, ...] = (
    ActivityPlan(
        "study_body_limits",
        goal_contribution=GOAL_UNDERSTAND_FLAW,
        gains=(
            Gain(GAIN_KNOWLEDGE, ref=KNOWLEDGE_FLAW, owner=OWNER_PLAN),
            Gain(GAIN_INSIGHT, 1, owner=OWNER_PLAN),
            Gain(GAIN_VESSEL, ref="bones", owner=OWNER_SHARED,
                 note="Телесная практика не требует накопления Ци."),
        ),
        costs=(Cost(COST_DAYS, 8),),
        path_roles=("empty_qi_sea", "torn_meridians", "devouring_blood"),
    ),
    # Диагностическая практика. Три настоящих выхода сразу: объяснённый изъян,
    # прозрение и цена телом. Ради этого схема и заводится — одной строкой
    # «награда» такое занятие не описывается.
    #
    # Повтор объявлен и ограничен: практика повторяется до понятой утечки и на
    # этом кончается. Раньше её можно было гонять бесконечно ради прозрения по
    # 20 единиц тела за круг — это был грайнд, а не решение.
    ActivityPlan(
        "qi_meditation",
        goal_contribution=GOAL_UNDERSTAND_FLAW,
        gains=(
            Gain(GAIN_KNOWLEDGE, ref=KNOWLEDGE_FLAW, owner=OWNER_PHASE,
                 note="Устройство изъяна становится понятным."),
            Gain(GAIN_INSIGHT, 1, owner=OWNER_PLAN,
                 note="Понимание собственного устройства."),
        ),
        costs=(
            Cost(COST_DAYS, 80),
            Cost(COST_BODY, 20, note="Ночная потеря запаса бьёт по телу."),
            Cost(COST_INJURY, 90, note="Повреждение мешает 90 дней."),
        ),
        path_roles=("empty_qi_sea",),
        # Половина практики уже доказывает утечку. Игрок, остановившийся здесь,
        # платит днями, но уходит со знанием, а не с пустыми руками.
        milestone_effects=(
            MilestoneEffect("qi_meditation.leak", 0.5, EFFECT_KNOWLEDGE,
                            ref=KNOWLEDGE_FLAW,
                            note="К середине практики утечка видна без слов."),
        ),
        interrupt_policy=INTERRUPT_KEEP_MILESTONES,
        repeat=Repeat(REPEAT_UNTIL_PHASE, ref="qi_meditation.leak",
                      note="Повторяется, пока утечка не станет понятной."),
    ),
    # Первый разговор Заводи. Два выхода: направление и местный опыт.
    #
    # Слух приходит на своей доле занятия и переживает прерывание; сверенным он
    # становится только к концу разговора. Раньше эти два шага жили в разных
    # таблицах и выглядели как одна награда.
    ActivityPlan(
        "ask_city_reed",
        goal_contribution=GOAL_PREPARE_ROAD,
        gains=(
            Gain(GAIN_RUMOR, ref="rumor_rivergate_city", owner=OWNER_PHASE,
                 note="Куда идут телеги и что за город на том конце."),
            Gain(GAIN_MASTERY, 20, ref="riverwork", owner=OWNER_SHARED,
                 note="Разгрузка и клейма — та же речная работа."),
        ),
        costs=(Cost(COST_DAYS, 3),),
        requirements=(Requirement(REQUIRE_PLACE, ref="reed_bay"),),
        unlocks=(Unlock(UNLOCK_RUMOR, ref="rumor_rivergate_city",
                        note="Рассказ сверен по нескольким обозам."),),
        milestone_effects=(
            MilestoneEffect("ask_city_reed.direction", 0.55, EFFECT_RUMOR,
                            ref="rumor_rivergate_city",
                            note="Первые сходящиеся сведения о городе."),
        ),
        interrupt_policy=INTERRUPT_KEEP_MILESTONES,
    ),
    # Разговор о звоне. Открывается работой: спрашивают у того, кого знают.
    ActivityPlan(
        "talk_reed_bay",
        goal_contribution=GOAL_FIND_VESSEL,
        gains=(
            Gain(GAIN_RUMOR, ref="rumor_bell", owner=OWNER_PHASE,
                 note="Ночной звон за верхней дорогой."),
            Gain(GAIN_MASTERY, 16, ref="riverwork", owner=OWNER_SHARED),
        ),
        costs=(Cost(COST_DAYS, 4),),
        requirements=(Requirement(REQUIRE_PLACE, ref="reed_bay"),
                      Requirement(REQUIRE_MASTERY, ref="riverwork", amount=1)),
        unlocks=(Unlock(UNLOCK_RUMOR, ref="rumor_bell",
                        note="Указания лодочников сходятся на одном районе."),),
        path_roles=("empty_qi_sea",),
        milestone_effects=(
            MilestoneEffect("talk_reed_bay.direction", 0.5, EFFECT_RUMOR,
                            ref="rumor_bell",
                            note="Первые сходящиеся сведения о звоне."),
        ),
        interrupt_policy=INTERRUPT_KEEP_MILESTONES,
    ),
    # Личный вывод из работы: собранный опыт места превращается в дорожное
    # умение. Два выхода — опыт Пути и местное мастерство.
    ActivityPlan(
        "reed_channel_marks",
        goal_contribution=GOAL_PREPARE_ROAD,
        gains=(
            Gain(GAIN_JOURNEY, 70, owner=OWNER_PLAN,
                 note="Свои приметы читаются и на чужой воде."),
            Gain(GAIN_MASTERY, 20, ref="riverwork", owner=OWNER_SHARED),
        ),
        costs=(Cost(COST_DAYS, 12),),
        requirements=(Requirement(REQUIRE_PLACE, ref="reed_bay"),
                      Requirement(REQUIRE_MASTERY, ref="riverwork", amount=2)),
    ),
    # ------------------------------------------------- повторяемые практики
    # Дорожная выучка. Повторяется, пока Путь не выйдет на объявленный уровень;
    # дальше круги дают то же самое, и повтор обязан кончиться сам.
    ActivityPlan(
        "road_training",
        goal_contribution=GOAL_PREPARE_ROAD,
        gains=(
            Gain(GAIN_JOURNEY, 60, owner=OWNER_PLAN,
                 note="Ровный шаг и быстрые сборы остаются с телом."),
        ),
        costs=(Cost(COST_DAYS, 40),),
        repeat=Repeat(REPEAT_UNTIL_MASTERY, ref=JOURNEY_TRACK, amount=3,
                      note="Повторяется, пока Путь не выйдет на третий уровень."),
    ),
    # Ци. Практика ничего не начисляет сама: запас производит дневной цикл
    # даньтяня, и только в месте силы. Поэтому владелец выхода — общий механизм,
    # а не план, и остановка «круг прошёл, прибавки нет» здесь настоящая:
    # с Пустым морем Ци запас утекает за ночь, и повтор кончится сам.
    ActivityPlan(
        "still_breath",
        goal_contribution=GOAL_FIND_VESSEL,
        gains=(
            Gain(GAIN_PREPARATION, 30, ref="dantian", owner=OWNER_SHARED,
                 note="Ровное дыхание в месте силы наполняет даньтянь."),
        ),
        costs=(Cost(COST_DAYS, 15),),
        requirements=(Requirement(REQUIRE_VESSEL, ref="dantian"),),
        path_roles=("empty_qi_sea",),
        repeat=Repeat(REPEAT_UNTIL_LIMIT, ref="dantian",
                      note="Повторяется, пока даньтянь принимает запас."),
    ),
    # Тело. Здесь платит план: закалка от груза — не дорога и не рубец, её
    # никто больше не начисляет. Предел тот же, что у дороги и рубцов, поэтому
    # второго бюджета силы не появляется.
    ActivityPlan(
        "stone_carry",
        goal_contribution=GOAL_FIND_VESSEL,
        gains=(
            Gain(GAIN_PREPARATION, 4, ref="bones", owner=OWNER_PLAN,
                 note="Груз на плечах закаляет медленнее дороги, но на месте."),
        ),
        costs=(
            Cost(COST_DAYS, 12),
            Cost(COST_BODY, 3, note="Плечи и спина платят за каждый круг."),
        ),
        requirements=(Requirement(REQUIRE_VESSEL, ref="bones"),),
        repeat=Repeat(REPEAT_UNTIL_LIMIT, ref="bones",
                      note="Повторяется, пока кости принимают закалку."),
    ),
    # Постоянное развитие, доступное с первого дня и без вместилища.
    #
    # До SB5-R практика на нулевой ступени ничего не меняла в бою: расчёт
    # характеристик видел только тело, припасы, ступень и запас вместилища, а
    # вместилище лежало за долгой дорогой. Стойка входит в тот же единственный
    # расчёт и упирается в предел ступени — не в терпение игрока.
    ActivityPlan(
        "body_conditioning",
        goal_contribution=GOAL_TEMPER_BODY,
        gains=(
            Gain(GAIN_CONDITIONING, 1, owner=OWNER_PLAN,
                 note="Уровень стойки входит в бой: тело, удар и защита."),
        ),
        costs=(
            Cost(COST_DAYS, 4),
            Cost(COST_BODY, 2, note="Круг забирает немного тела; отдых возвращает."),
        ),
        path_roles=("empty_qi_sea", "torn_meridians", "devouring_blood"),
        repeat=Repeat(REPEAT_UNTIL_CONDITIONING,
                      note="Повторяется, пока ступень принимает закалку."),
    ),
    # Осмотр у городского лекаря. Первое, ради чего в город стоит прийти:
    # он называет основания и приводит тело в порядок за один раз.
    ActivityPlan(
        "city_physician",
        goal_contribution=GOAL_TEMPER_BODY,
        gains=(
            Gain(GAIN_VESSEL, ref="dantian", owner=OWNER_SHARED,
                 note="Лекарь называет основания, которые тело удержит."),
            Gain(GAIN_BODY, 20, owner=OWNER_PLAN, note="Старые нагрузки выправлены."),
            Gain(GAIN_INJURY_RELIEF, 45, owner=OWNER_PLAN,
                 note="Криво затянувшееся раскрыто и залечено заново."),
            Gain(GAIN_MASTERY, 16, ref="city_contacts", owner=OWNER_SHARED),
        ),
        costs=(Cost(COST_DAYS, 12),),
        requirements=(Requirement(REQUIRE_PLACE, ref="rivergate_city"),),
        path_roles=("empty_qi_sea", "torn_meridians", "devouring_blood"),
    ),
    # Восстановление. Раньше тело возвращала только сваренная мазь, и любая
    # практика с ценой телом упиралась в ремесло.
    ActivityPlan(
        "tend_wounds",
        goal_contribution=GOAL_TEMPER_BODY,
        gains=(
            Gain(GAIN_BODY, 8, owner=OWNER_PLAN, note="Тело возвращается само."),
            Gain(GAIN_INJURY_RELIEF, 12, owner=OWNER_PLAN,
                 note="Рана заживает быстрее, чем при нагрузке."),
        ),
        costs=(Cost(COST_DAYS, 6),),
        path_roles=("empty_qi_sea", "torn_meridians", "devouring_blood"),
        repeat=Repeat(REPEAT_UNTIL_WHOLE,
                      note="Повторяется, пока тело не цело."),
    ),
)

_BY_ID = {row.definition_id: row for row in PLANS}


def plan(activity_id: str) -> ActivityPlan | None:
    """План занятия. Пусто — занятие ещё живёт по старой схеме."""
    return _BY_ID.get(activity_id)


def migrated() -> tuple[str, ...]:
    return tuple(row.definition_id for row in PLANS)


def milestone_effects(activity_id: str) -> tuple[MilestoneEffect, ...]:
    row = _BY_ID.get(activity_id)
    return row.milestone_effects if row is not None else ()


def keeps_milestones(activity_id: str) -> bool:
    row = _BY_ID.get(activity_id)
    return row is not None and row.interrupt_policy == INTERRUPT_KEEP_MILESTONES


def real_outputs(activity_id: str) -> int:
    """Сколько разных выходов у занятия. Один выход — это не выбор."""
    row = _BY_ID.get(activity_id)
    return len({gain.kind for gain in row.gains}) if row is not None else 0


def real_terms(activity_id: str) -> int:
    """Сколько разных вещей игрок взвешивает, решаясь на это занятие.

    H1 требовал от занятия нескольких выходов: одна награда — это не выбор.
    У повторяемой практики выбор устроен иначе: выход бывает один, но к нему
    прилагаются объявленная цена и объявленный предел, и решение игрока — не
    «что я получу», а «докуда я иду и чем плачу». Считается именно это.
    """
    row = _BY_ID.get(activity_id)
    if row is None:
        return 0
    terms = {gain.kind for gain in row.gains}
    terms |= {f"цена:{cost.kind}" for cost in row.costs if cost.kind != COST_DAYS}
    if row.repeat.mode != REPEAT_ONCE:
        terms.add("предел повтора")
    return len(terms)


def goal_title(goal_id: str) -> str:
    return GOALS.get(goal_id, "")


def owned_gains(activity_id: str, owner: str) -> tuple[Gain, ...]:
    """Выходы этого занятия, которые начисляет названный владелец."""
    row = _BY_ID.get(activity_id)
    if row is None:
        return ()
    return tuple(gain for gain in row.gains if gain.owner == owner)


def costs(activity_id: str) -> tuple[Cost, ...]:
    row = _BY_ID.get(activity_id)
    return row.costs if row is not None else ()


def cost_amount(activity_id: str, kind: str) -> int:
    for row in costs(activity_id):
        if row.kind == kind:
            return int(row.amount)
    return 0


def unlocks(activity_id: str) -> tuple[Unlock, ...]:
    row = _BY_ID.get(activity_id)
    return row.unlocks if row is not None else ()


def repeat_policy(activity_id: str) -> Repeat:
    """Как долго занятие повторяется само. По умолчанию — не повторяется."""
    row = _BY_ID.get(activity_id)
    return row.repeat if row is not None else Repeat()


def repeats(activity_id: str) -> bool:
    return repeat_policy(activity_id).mode != REPEAT_ONCE


def stop_note(reason: str) -> str:
    return STOP_NOTES.get(reason, STOP_NOTES[STOP_INTERRUPTED])


def validate(activities, masteries=(), rumors=(), *, side_tables=None,
             allowed_vessels=None) -> list[str]:
    """План обязан ссылаться на существующее и не обещать лишнего.

    ``side_tables`` — старые таблицы содержания, из которых прежний обработчик
    начислял тот же выход: ``{вид выхода: {activity_id: значение}}``. Если
    план объявил выход своим, а таблица всё ещё содержит это занятие, выход
    начислялся бы дважды — и проверка обязана это поймать до живого прогона.

    ``allowed_vessels`` — таблица ограничений по основанию: практика, кладущая
    запас в вместилище, обязана требовать именно его.
    """
    problems: list[str] = []
    known_activities = {row.definition_id: row for row in activities}
    known_masteries = {row.definition_id for row in masteries}
    known_rumors = {row.definition_id for row in rumors}
    side_tables = dict(side_tables or {})
    allowed_vessels = dict(allowed_vessels or {})

    for row in PLANS:
        where = row.definition_id
        definition = known_activities.get(where)
        if definition is None:
            problems.append(f"{where}: плана без занятия не бывает")
            continue
        if row.goal_contribution not in GOALS:
            problems.append(f"{where}: неизвестная цель {row.goal_contribution}")
        if row.interrupt_policy not in INTERRUPT_POLICIES:
            problems.append(f"{where}: неизвестная политика прерывания")
        if not row.gains:
            problems.append(f"{where}: занятие без выхода не нужно")

        for gain in row.gains:
            if gain.kind not in GAIN_KINDS:
                problems.append(f"{where}: неизвестный выход {gain.kind}")
            if gain.owner not in OWNERS:
                problems.append(
                    f"{where}: у выхода {gain.kind} нет владельца начисления")
            elif gain.owner == OWNER_PLAN and where in side_tables.get(gain.kind, {}):
                problems.append(
                    f"{where}: выход {gain.kind} объявлен планом, но остался и "
                    f"в старой таблице — он начислялся бы дважды")
            if gain.owner == OWNER_PHASE and not any(
                    effect.ref == gain.ref for effect in row.milestone_effects):
                problems.append(
                    f"{where}: выход {gain.kind} обещан фазой, но такой фазы нет")
            if gain.kind == GAIN_PREPARATION:
                if gain.ref not in PREPARED_VESSELS:
                    problems.append(
                        f"{where}: запас кладётся в неизвестное вместилище {gain.ref}")
                elif allowed_vessels and gain.ref not in allowed_vessels.get(where, ()):
                    problems.append(
                        f"{where}: практика готовит {gain.ref}, но занятие не "
                        f"требует этого основания")
            if gain.kind == GAIN_MASTERY:
                if gain.ref not in known_masteries:
                    problems.append(f"{where}: мастерство {gain.ref} не существует")
                if gain.ref != definition.mastery_id:
                    problems.append(
                        f"{where}: план обещает мастерство {gain.ref}, "
                        f"занятие даёт {definition.mastery_id or 'ничего'}")
                if gain.amount != definition.mastery_xp:
                    problems.append(
                        f"{where}: план обещает {gain.amount} опыта мастерства, "
                        f"занятие даёт {definition.mastery_xp}")
            if gain.kind == GAIN_RUMOR and known_rumors and gain.ref not in known_rumors:
                problems.append(f"{where}: слуха {gain.ref} нет в мире")

        for cost in row.costs:
            if cost.kind not in COST_KINDS:
                problems.append(f"{where}: неизвестная цена {cost.kind}")
            if cost.kind == COST_DAYS and cost.amount != definition.days:
                problems.append(
                    f"{where}: план объявляет {cost.amount} дней, "
                    f"занятие идёт {definition.days}")

        for need in row.requirements:
            if need.kind not in REQUIRE_KINDS:
                problems.append(f"{where}: неизвестное условие {need.kind}")
            if need.kind == REQUIRE_PLACE and need.ref != definition.place_id:
                problems.append(
                    f"{where}: план ставит место {need.ref}, "
                    f"занятие принадлежит {definition.place_id or 'лагерю'}")
            if need.kind == REQUIRE_MASTERY and need.amount != definition.requires_mastery:
                problems.append(
                    f"{where}: план требует мастерство {need.amount}, "
                    f"занятие требует {definition.requires_mastery}")

        for unlock in row.unlocks:
            if unlock.kind not in UNLOCK_KINDS:
                problems.append(f"{where}: неизвестное открытие {unlock.kind}")

        seen_effects = set()
        for effect in row.milestone_effects:
            if effect.effect not in EFFECT_KINDS:
                problems.append(f"{where}: неизвестный эффект фазы {effect.effect}")
            if not 0.0 < effect.fraction < 1.0:
                problems.append(
                    f"{where}: фаза {effect.definition_id} стоит вне занятия")
            if effect.definition_id in seen_effects:
                problems.append(f"{where}: фаза {effect.definition_id} объявлена дважды")
            seen_effects.add(effect.definition_id)
            if (effect.effect == EFFECT_KNOWLEDGE
                    and effect.ref not in KNOWLEDGE_NOTES):
                problems.append(f"{where}: неизвестный факт {effect.ref}")
            if effect.effect == EFFECT_RUMOR and known_rumors and effect.ref not in known_rumors:
                problems.append(f"{where}: фаза обещает слух {effect.ref}, которого нет")
        if row.milestone_effects and row.interrupt_policy != INTERRUPT_KEEP_MILESTONES:
            problems.append(
                f"{where}: фаза объявлена, но прерывание её не сохраняет")

        problems.extend(_repeat_problems(row, definition, known_masteries,
                                         seen_effects))
    return problems


def _repeat_problems(row: ActivityPlan, definition, known_masteries,
                     phase_ids) -> list[str]:
    """Повтор обязан иметь измеримый предел и относиться к повторяемому делу."""
    problems: list[str] = []
    where = row.definition_id
    policy = row.repeat
    if policy.mode not in REPEAT_MODES:
        problems.append(f"{where}: неизвестный режим повтора {policy.mode}")
        return problems
    if policy.mode == REPEAT_ONCE:
        if policy.ref or policy.amount:
            problems.append(f"{where}: у одиночного занятия объявлен предел повтора")
        return problems
    if not definition.repeatable:
        problems.append(f"{where}: повтор объявлен у неповторяемого занятия")
    if policy.mode == REPEAT_UNTIL_PHASE and policy.ref not in phase_ids:
        problems.append(f"{where}: повтор ждёт фазу {policy.ref}, которой нет")
    if policy.mode == REPEAT_UNTIL_LIMIT:
        if policy.ref not in PREPARED_VESSELS:
            problems.append(f"{where}: повтор ждёт предел неизвестного вместилища")
        elif not any(gain.kind == GAIN_PREPARATION and gain.ref == policy.ref
                     for gain in row.gains):
            problems.append(
                f"{where}: повтор ждёт предел {policy.ref}, но занятие туда "
                f"ничего не кладёт")
    if policy.mode == REPEAT_UNTIL_MASTERY:
        if policy.amount <= 0:
            problems.append(f"{where}: повтор до выучки без уровня")
        if policy.ref != JOURNEY_TRACK and policy.ref not in known_masteries:
            problems.append(f"{where}: повтор ждёт неизвестную выучку {policy.ref}")
    if policy.mode == REPEAT_UNTIL_CONDITIONING and not any(
            gain.kind == GAIN_CONDITIONING for gain in row.gains):
        problems.append(
            f"{where}: повтор ждёт предел стойки, но занятие её не поднимает")
    if policy.mode == REPEAT_UNTIL_WHOLE and not any(
            gain.kind in (GAIN_BODY, GAIN_INJURY_RELIEF) for gain in row.gains):
        problems.append(
            f"{where}: повтор ждёт целого тела, но занятие его не лечит")
    return problems
