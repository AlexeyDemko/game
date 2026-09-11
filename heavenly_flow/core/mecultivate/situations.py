"""Свободные ситуации: короткие истории из уже случившегося состояния мира.

Ситуация — не звено квеста. У неё нет предшественника и нет продолжения: она
возникает, когда мир уже пришёл в определённое состояние, предлагает два-три
решения с честной ценой и оставляет причинную запись. Ни одна ситуация не
обязательна, ни одна не повторяется бесконечно, и ни одна не создаёт
постоянного противника.

Три бюджета держат систему в рамках:

* **repetition** — сколько раз ситуация вообще может случиться за заход;
* **cooldown** — сколько дней она молчит после себя;
* **interruption** — сколько раз ситуации имеют право прервать занятие.

Выбор ситуации детерминирован: он идёт через отдельный именованный поток
``mecultivate.situations``, поэтому один seed даёт одну и ту же
последовательность, а разные seed не обязаны совпадать даже в первом исходе.

Модуль чистый: ни Qt, ни presentation. Состояние принимается как duck-typed
объект — тот же приём, что в ``breakthroughs.py``.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from core.mecultivate import factions
from core.mecultivate import prototype_content as content

RNG_STREAM = "mecultivate.situations"

INACTIVE = "inactive"
ELIGIBLE = "eligible"
PENDING = "pending"
RESOLVED = "resolved"
CANCELLED = "cancelled"

CONTEXT_ROAD = "road"
CONTEXT_LOCAL = "local"
CONTEXT_PEOPLE = "people"
# IR4: жизнь идёт и во время занятия, а не только на дороге и на работе.
# Эти контексты существуют только у тихих форм и в модальную карточку не
# попадают: оверлей знает три первых и о них ничего не спрашивает.
CONTEXT_BODY = "body"
CONTEXT_TECHNIQUE = "technique"
CONTEXT_CULTIVATION = "cultivation"
CONTEXT_EXPLORE = "explore"

# Три формы подачи. Форма — это не украшение: она решает, останавливается ли
# мир и когда берётся цена.
#
# * ``FORM_RECORD`` — короткая запись. Ничего не спрашивает, ничего не
#   останавливает, применяется сразу. Если начисления нет, запись о нём и не
#   говорит.
# * ``FORM_OPPORTUNITY`` — открытая возможность. Тоже не останавливает мир, но
#   ничего не применяет: она лежит открытой заявленное число дней, и цена
#   берётся только когда игрок её возьмёт.
# * ``FORM_CHOICE`` — настоящий выбор. Только он имеет право остановить время,
#   и только когда решения различаются ценой, риском или доступом.
FORM_RECORD = "record"
FORM_OPPORTUNITY = "opportunity"
FORM_CHOICE = "choice"

QUIET_FORMS = frozenset({FORM_RECORD, FORM_OPPORTUNITY})

OFFERED = "offered"
EXPIRED = "expired"

TRIGGER_TRAVEL = "travel"
TRIGGER_ACTIVITY = "activity"
TRIGGER_ANY = "any"

# Пауза между любыми двумя ситуациями и разброс первой. Числа подобраны так,
# чтобы за трёхчасовой заход ситуация была событием, а не погодой.
SCHEDULE_MIN_DAYS = 26
SCHEDULE_MAX_DAYS = 74
RETRY_DELAY_DAYS = 9
GLOBAL_COOLDOWN_DAYS = 40

# Сколько раз ситуации имеют право прервать занятие за весь заход. Занятие —
# это уже принятое решение игрока; отменять его чаще значит наказывать за него.
#
# Живой прогон SB5: «события мешают выбранному действию». Бюджет уменьшен, а
# спор двух артелей вообще потерял право прерывать практику — он не о том, что
# герой сейчас делает.
INTERRUPTION_BUDGET = 2

# Первые дни жизни принадлежат игроку, а не миру: пока он разбирается, чем
# заняться, свободный случай молчит.
QUIET_START_DAYS = 60

# Тихие формы идут своим, более частым расписанием. Оно отдельное по простой
# причине: запись без остановки — это не то же самое, что модальная карточка,
# и держать их на одном сорокадневном молчании значит либо заглушить записи,
# либо сделать модальные карточки частыми.
#
# Ключ живёт в общем словаре остываний: у директора нет отдельного поля под
# него, а добавлять поле в save-контракт ради счётчика расписания незачем.
LIGHT_KEY = "@quiet"
LIGHT_COOLDOWN_DAYS = 15
# Первые три недели новичок разбирается с самим занятием. Наблюдение о том,
# что он делает не так, до этого срока сказать не о чем.
LIGHT_QUIET_START_DAYS = 21


@dataclass(frozen=True)
class SituationChoice:
    """Одно решение. Цена записана в полях, а не только в тексте кнопки."""

    choice_id: str
    label: str
    hint: str
    days: int = 0
    supplies: int = 0
    body: int = 0
    injury_days: int = 0
    journey_xp: int = 0
    mastery_xp: int = 0
    trust: int = 0
    respect: int = 0
    fear: int = 0
    pursuit: str = ""
    grants_rumor: str = ""
    verifies_rumor: bool = False
    ends_activity: bool = False
    # Фракционная цена. Отношение двигается только через именованную причину,
    # поэтому исход называет группу, а не «репутацию вообще».
    faction_id: str = ""
    faction_delta: int = 0
    rival_delta: int = 0
    reveals_faction: str = ""
    # Открытый способ изучения приёма. Сам приём этим не выучивается: игрок
    # получает доступ к источнику и платит за учёбу обычной командой.
    reveals_source: str = ""
    # То, что произойдёт, если игрок ничего не решит: у каждой ситуации ровно
    # один такой исход. Это не «правильный ответ», а поведение мира по умолчанию.
    fallback: bool = False
    note: str = ""


@dataclass(frozen=True)
class SituationDefinition:
    definition_id: str
    title: str
    context: str
    trigger: str
    text: str
    choices: tuple[SituationChoice, ...]
    requires: tuple[str, ...] = ()
    forbids: tuple[str, ...] = ()
    cooldown_days: int = 240
    max_occurrences: int = 1
    weight: int = 10
    form: str = FORM_CHOICE
    # Сколько дней открытая возможность ждёт ответа. Ноль — форма не
    # ``FORM_OPPORTUNITY``, ждать нечему.
    offer_days: int = 0
    # Человек, о котором идёт речь. Если он назван, ситуация невозможна до
    # знакомства с ним и последствия ложатся именно на него.
    target_actor_id: str = ""


# --------------------------------------------------------------------- факты

def _known_relations(state) -> list:
    rows = []
    for actor in sorted(state.actors.actors.values(), key=lambda row: row.actor_id):
        if not actor.met:
            continue
        relation = state.relationships.known(actor.actor_id)
        if relation is not None:
            rows.append((actor, relation))
    return rows


def _pursuing(state) -> list:
    return [(actor, relation) for actor, relation in _known_relations(state)
            if relation.pursuit_state == "active"]


SETTLEMENTS = frozenset(row.definition_id for row in content.PLACES)


def _working_at_settlement(state) -> bool:
    """Подрядчики, соседи и плата бывают в поселении, а не у пустого двора."""
    if state.activity is None:
        return False
    return state.activity.get("place_id", "") in SETTLEMENTS


def _current_mastery(state) -> str:
    """Опыт случая идёт в тот навык, за которым герой и был застигнут."""
    if state.activity is None:
        return ""
    definition = next((row for row in content.ACTIVITIES
                       if row.definition_id == state.activity["id"]), None)
    return definition.mastery_id if definition is not None else ""


def _has_current_local_skill(state) -> bool:
    mastery_id = _current_mastery(state)
    return bool(mastery_id and state.activity_mastery_level(mastery_id) > 0)


def _working_for(state, faction_id: str) -> bool:
    """Занятие принадлежит именно этой группе — не «где-то в поселении»."""
    if state.activity is None:
        return False
    owner = factions.faction_for_activity(state.activity["id"])
    return owner is not None and owner.definition_id == faction_id


def _known_actor(state, actor_id: str) -> bool:
    actor = state.actors.actors.get(actor_id)
    return actor is not None and actor.met


def _faction_known(state, faction_id: str) -> bool:
    row = state.factions.get(faction_id)
    return row is not None and row.known


def _unverified_rumors(state) -> list[str]:
    return [row for row in state.known_rumors
            if row not in state.knowledge.verified_rumors]


# --------------------------------------------------- чем герой занят сейчас

# Занятия, в которых герой работает телом. Испытания сюда не входят: они
# считаются практикой культивации и живут по своим правилам.
BODY_TRAINING_ACTIVITIES = frozenset({
    "body_conditioning", "road_training", "stone_carry", "sect_temper_cloud_stairs",
})

# Занятия, в которых герой разбирает место, а не работает на него.
SEARCH_ACTIVITIES = frozenset({"search_kiln", "read_hermit_notes"})


def _activity_id(state) -> str:
    return state.activity["id"] if state.activity is not None else ""


def _activity_place(state) -> str:
    return state.activity.get("place_id", "") if state.activity is not None else ""


def _knows_combat_form(state) -> bool:
    """Есть ли у героя приём, которым он действительно может драться."""
    build = getattr(state, "build", None)
    if build is None:
        return False
    return any(build.combat_form(row) is not None for row in build.technique_ids)


def _source_unknown(state, source_id: str, technique_id: str) -> bool:
    ledger = state.build.technique_progress
    return (source_id not in ledger.observed_sources
            and technique_id not in state.build.technique_ids)


def _rumor_unknown(state, rumor_id: str) -> bool:
    """Слух ещё не известен, но в этом мире он вообще есть."""
    if rumor_id in state.known_rumors:
        return False
    return any(row.definition_id == rumor_id for row in state.map_rumors)


FACTS = {
    "travelling": lambda state: bool(state.moving),
    "working": lambda state: state.activity is not None,
    "settled_in": lambda state: state.day >= 20,
    "has_supplies": lambda state: state.supplies >= 10,
    "low_supplies": lambda state: state.supplies < 10,
    "healthy": lambda state: state.body >= 45 and state.injury_days <= 0,
    "has_unverified_lead": lambda state: bool(_unverified_rumors(state)),
    "knows_someone": lambda state: bool(_known_relations(state)),
    "owes_someone": lambda state: any(
        relation.owed_obligation() is not None or relation.called_obligation() is not None
        for _, relation in _known_relations(state)),
    "hunted": lambda state: bool(_pursuing(state)),
    "at_settlement": lambda state: _working_at_settlement(state),
    "local_skill": _has_current_local_skill,
    "knows_river_guild": lambda state: _faction_known(state, "river_guild"),
    "knows_stone_company": lambda state: _faction_known(state, "stone_company"),
    "knows_sect": lambda state: _faction_known(state, "cloud_step_sect"),
    "knows_both_trades": lambda state: (_faction_known(state, "river_guild")
                                        and _faction_known(state, "stone_company")),
    "working_for_river_guild": lambda state: _working_for(state, "river_guild"),
    "working_for_stone_company": lambda state: _working_for(state, "stone_company"),
    # IR4: условия тихих форм. Каждое отвечает на вопрос «чем герой занят и
    # чего он уже добился», а не «сколько прошло дней».
    "training_body": lambda state: _activity_id(state) in BODY_TRAINING_ACTIVITIES,
    "practising_cultivation": lambda state: (
        _activity_id(state) in content.CULTIVATION_ACTIVITIES),
    "searching_place": lambda state: _activity_id(state) in SEARCH_ACTIVITIES,
    "knows_combat_form": _knows_combat_form,
    "working_stonework": lambda state: _current_mastery(state) == "stonework",
    "stonework_hand": lambda state: state.activity_mastery_level("stonework") >= 2,
    "at_city": lambda state: _activity_place(state) == "rivergate_city",
    "worn_body": lambda state: state.injury_days > 0 or state.body < 60,
    "conditioned": lambda state: state.conditioning_level >= 3,
    "bone_lock_unknown": lambda state: _source_unknown(
        state, "source_bone_lock", "bone_lock"),
    "spring_rumor_unknown": lambda state: _rumor_unknown(state, "rumor_spring"),
}


def fact(state, name: str) -> bool:
    resolver = FACTS.get(name)
    return bool(resolver(state)) if resolver is not None else False


# ------------------------------------------------------------------- контент

SITUATIONS: tuple[SituationDefinition, ...] = (
    SituationDefinition(
        "faction_toll_road", "Спор о поставке", CONTEXT_LOCAL, TRIGGER_ACTIVITY,
        "Во время работы представители речной артели и каменного товарищества "
        "не могут поделить расходы на перевоз. Обе стороны требуют записать "
        "груз на своих условиях.",
        (
            SituationChoice(
                "toll_side_river", "Поддержать расчёт артели",
                "6 дней · речная артель +2 · каменное товарищество −2",
                days=6, faction_id="river_guild", faction_delta=2, rival_delta=-2,
                note="Герой поддержал расчёт артели. Речная артель +2, каменное товарищество −2."),
            SituationChoice(
                "toll_side_stone", "Поддержать расчёт товарищества",
                "8 припасов · каменное товарищество +2 · речная артель −2",
                supplies=-8, faction_id="stone_company", faction_delta=2, rival_delta=-2,
                note="Герой поддержал расчёт товарищества. Каменное товарищество +2, речная артель −2."),
            SituationChoice(
                "toll_pass", "Не участвовать", "без расхода · отношения не изменятся",
                fallback=True,
                note="Герой отказался участвовать в расчёте. Отношения с обеими группами не изменились."),
        ),
        requires=("working", "at_settlement", "knows_both_trades"),
        cooldown_days=210, max_occurrences=2, weight=14,
    ),
    SituationDefinition(
        "faction_short_load", "Артель просит недовесить обоз", CONTEXT_LOCAL,
        TRIGGER_ACTIVITY,
        "Старший речной артели предлагает недовесить короба и разделить "
        "остаток. Представители каменного товарищества принимают груз по "
        "количеству коробов и обнаружат недостачу после отправки.",
        (
            SituationChoice(
                "load_comply", "Недовесить и взять разницу",
                "+10 припасов · речная артель +1 · каменное товарищество −2",
                supplies=10, faction_id="river_guild", faction_delta=1, rival_delta=-2,
                note="Герой принял долю от недовеса. Речная артель +1, каменное товарищество −2."),
            SituationChoice(
                "load_refuse", "Отказаться и довесить",
                "без награды · речная артель −1",
                faction_id="river_guild", faction_delta=-1,
                fallback=True,
                note="Герой отказался участвовать в недовесе. Речная артель −1."),
            SituationChoice(
                "load_tell", "Сказать возчикам", "2 дня · каменное товарищество +2 · речная артель −2",
                days=2, faction_id="stone_company", faction_delta=2, rival_delta=-2,
                note="Герой предупредил товарищество о недовесе. Каменное товарищество +2, речная артель −2."),
        ),
        requires=("working_for_river_guild", "knows_river_guild"),
        cooldown_days=190, max_occurrences=2, weight=12,
    ),
    SituationDefinition(
        "faction_exile_word", "О изгнаннике спрашивают", CONTEXT_PEOPLE, TRIGGER_ANY,
        "Посланник школы Облачной Ступени разыскивает изгнанника со срезанным "
        "знаком. Он спрашивает, где героя видели в последний раз, и записывает ответ.",
        (
            SituationChoice(
                "exile_deny", "Сказать, что не встречал",
                "школа Облачной Ступени −2 · доверие изгнанника +8",
                faction_id="cloud_step_sect", faction_delta=-2, trust=8,
                note="Герой скрыл встречу с изгнанником. Школа −2, доверие изгнанника +8."),
            SituationChoice(
                "exile_confirm", "Рассказать, где видел",
                "школа Облачной Ступени +2 · доверие изгнанника −14 · страх +6",
                faction_id="cloud_step_sect", faction_delta=2, trust=-14, fear=6,
                note="Герой выдал местонахождение изгнанника. Школа +2, доверие изгнанника −14, страх +6."),
            SituationChoice(
                "exile_silent", "Промолчать", "без расхода · отношения не изменятся",
                fallback=True,
                note="Герой не ответил посланнику школы. Отношения не изменились."),
        ),
        requires=("knows_sect",),
        target_actor_id=factions.estranged_actor("cloud_step_sect"),
        cooldown_days=280, max_occurrences=1, weight=16,
    ),
    SituationDefinition(
        "road_washed_ford", "Брод ушёл под воду", CONTEXT_ROAD, TRIGGER_TRAVEL,
        "Ночной дождь поднял воду выше безопасного уровня. Брод закрыт; "
        "перейти реку можно после спада воды, на лодке или вброд.",
        (
            SituationChoice(
                "ford_wait", "Переждать воду", "6 дней · без повреждений",
                days=6, fallback=True, note="Герой дождался спада воды. Потрачено 6 дней."),
            SituationChoice(
                "ford_pay", "Заплатить за лодку", "1 день · 8 припасов",
                days=1, supplies=-8,
                note="Герой переправился на лодке. Потрачены 1 день и 8 припасов."),
            SituationChoice(
                "ford_wade", "Идти вброд", "тело −6 · опыт Пути +30",
                body=-6, journey_xp=30,
                note="Герой перешёл разлив вброд. Тело −6, опыт Пути +30."),
        ),
        requires=("travelling", "settled_in"),
        cooldown_days=180, max_occurrences=2, weight=12,
    ),
    SituationDefinition(
        "road_others_trail", "Чужой обоз свернул с дороги", CONTEXT_ROAD, TRIGGER_TRAVEL,
        "Свежая колея уходит к району, указанному в неподтверждённом слухе. "
        "У распадка оставлены две корзины; след продолжается дальше от дороги.",
        (
            SituationChoice(
                "trail_follow", "Пойти по следу", "9 дней · слух будет проверен · опыт Пути +20",
                days=9, verifies_rumor=True, journey_xp=20,
                note="Герой проверил след и уточнил район поиска. Потрачено 9 дней, опыт Пути +20."),
            SituationChoice(
                "trail_take", "Забрать брошенное", "2 дня · припасы +12",
                days=2, supplies=12,
                note="Герой собрал оставленное у распадка. Потрачено 2 дня, припасы +12."),
            SituationChoice(
                "trail_ignore", "Идти своей дорогой", "без расхода · слух останется неподтверждённым", fallback=True,
                note="Герой не стал проверять след. Слух остался неподтверждённым."),
        ),
        requires=("travelling", "has_unverified_lead"),
        cooldown_days=200, max_occurrences=2, weight=14,
    ),
    SituationDefinition(
        "local_water_rises", "Вода поднялась посреди смены", CONTEXT_LOCAL, TRIGGER_ACTIVITY,
        "Во время смены вода выходит из русла. Подрядчик требует продолжать "
        "работу, а жители переносят имущество на насыпь. Полную плату получат "
        "только оставшиеся на рабочем месте.",
        (
            SituationChoice(
                "water_keep_wage", "Продолжить работу", "припасы +8 · помощь жителям не оказана",
                supplies=8, fallback=True,
                note="Герой продолжил смену и получил полный расчёт. Припасы +8."),
            SituationChoice(
                "water_help", "Помочь жителям", "4 дня · опыт занятия +14 · опыт Пути +10",
                days=4, mastery_xp=14, journey_xp=10,
                note="Герой помог перенести имущество на насыпь. Потрачено 4 дня, опыт занятия +14, опыт Пути +10."),
            SituationChoice(
                "water_lead", "Организовать перенос", "6 припасов · опыт занятия +22",
                supplies=-6, mastery_xp=22,
                note="Герой организовал перенос и выдал свои верёвки. Припасы −6, опыт занятия +22."),
        ),
        requires=("working", "at_settlement", "local_skill"),
        cooldown_days=160, max_occurrences=2, weight=12,
    ),
    SituationDefinition(
        "local_short_pay", "Подрядчик срезает плату", CONTEXT_LOCAL, TRIGGER_ACTIVITY,
        "После смены подрядчик выплачивает меньше оговорённой суммы. Остальные "
        "работники подтверждают первоначальные условия и готовы выступить свидетелями.",
        (
            SituationChoice(
                "pay_accept", "Принять меньшую плату", "припасы −5 · занятие продолжится",
                supplies=-5, fallback=True,
                note="Герой принял меньшую плату. Припасы −5, занятие продолжено."),
            SituationChoice(
                "pay_argue", "Потребовать полный расчёт", "2 дня · припасы +10 · опыт занятия +8",
                days=2, supplies=10, mastery_xp=8,
                note="Свидетели подтвердили условия. Потрачено 2 дня, припасы +10, опыт занятия +8."),
            SituationChoice(
                "pay_walk", "Уйти с работы", "занятие завершится · пройденные дни сохранятся",
                ends_activity=True,
                note="Герой прекратил занятие. Пройденные дни сохранены, плата не получена."),
        ),
        requires=("working", "at_settlement"),
        cooldown_days=150, max_occurrences=2, weight=10,
    ),
    SituationDefinition(
        "people_second_trail", "След знакомого искателя", CONTEXT_PEOPLE, TRIGGER_TRAVEL,
        "На развилке герой узнаёт след знакомого искателя. Искатель недавно "
        "свернул с объявленного маршрута и направился в сторону распадка.",
        (
            SituationChoice(
                "second_follow", "Пойти следом", "7 дней · уважение +6 · страх +3 · опыт Пути +15",
                days=7, respect=6, fear=3, journey_xp=15,
                note="Герой проследил за искателем. Потрачено 7 дней, уважение +6, страх +3, опыт Пути +15."),
            SituationChoice(
                "second_send_word", "Послать весточку вперёд", "6 припасов · доверие +10",
                supplies=-6, trust=10,
                note="Герой предупредил искателя об опасности впереди. Припасы −6, доверие +10."),
            SituationChoice(
                "second_leave", "Не вмешиваться", "без расхода · отношения не изменятся", fallback=True,
                note="Герой не стал следовать за искателем. Отношения не изменились."),
        ),
        requires=("travelling", "knows_someone"),
        forbids=("hunted",),
        cooldown_days=220, max_occurrences=2, weight=11,
    ),
    SituationDefinition(
        "people_call_favour", "Заслон можно обойти через людей", CONTEXT_PEOPLE, TRIGGER_ANY,
        "Знакомый искатель заплатил людям за перекрытие дороги. Заслон можно "
        "снять, потребовав ответную услугу за прежнее общее дело, либо заплатив напрямую.",
        (
            SituationChoice(
                "favour_ask", "Потребовать ответную услугу", "доверие −12 · преследование прекращено",
                trust=-12, pursuit="settle",
                note="Искатель отозвал людей в счёт прежнего дела. Доверие −12, преследование прекращено."),
            SituationChoice(
                "favour_buy", "Заплатить за проход", "25 припасов · преследование прекращено",
                supplies=-25, pursuit="settle",
                note="Герой заплатил за проход. Припасы −25, преследование прекращено."),
            SituationChoice(
                "favour_endure", "Не вмешиваться", "без расхода · преследование продолжится", fallback=True,
                note="Герой не стал снимать заслон. Преследование продолжается."),
        ),
        requires=("hunted", "knows_someone"),
        cooldown_days=300, max_occurrences=1, weight=20,
    ),

    # ------------------------------------------------ IR4: короткие записи
    #
    # Запись ничего не спрашивает и ничего не останавливает. Половина записей
    # не даёт вообще ничего и об этом прямо говорит: наблюдение — не награда.

    SituationDefinition(
        "record_stance_held", "Стойка выдержана", CONTEXT_BODY, TRIGGER_ACTIVITY,
        "На последнем круге стойка держалась до конца упражнения. Плечо больше "
        "не уходило вперёд, дыхание не сбилось на последних счётах. Тело "
        "запомнило положение само, без отдельного усилия.",
        (
            SituationChoice(
                "stance_noted", "Принять к сведению",
                "без расхода · без начисления",
                fallback=True,
                note="Стойка выдержана до конца круга. Начислений нет."),
        ),
        requires=("training_body",),
        cooldown_days=90, max_occurrences=2, weight=14, form=FORM_RECORD,
    ),
    SituationDefinition(
        "record_wedge_rhythm", "Причина ошибки названа", CONTEXT_LOCAL,
        TRIGGER_ACTIVITY,
        "Утренний скол ушёл криво не от силы удара: клин ставился в трещину, а "
        "не рядом с ней. Вторую половину смены руки шли ровнее, и напарник "
        "перестал переставлять камень после тебя.",
        (
            SituationChoice(
                "wedge_noted", "Запомнить постановку клина",
                "без расхода · опыт занятия +10",
                mastery_xp=10, fallback=True,
                note="Причина утреннего скола названа. Опыт занятия +10."),
        ),
        requires=("working", "at_settlement", "working_stonework"),
        cooldown_days=120, max_occurrences=2, weight=12, form=FORM_RECORD,
    ),
    SituationDefinition(
        "record_breath_count", "Круг дыхания без сбоя", CONTEXT_CULTIVATION,
        TRIGGER_ACTIVITY,
        "Счёт дыхания дошёл до конца круга без сбоя. Ци прошла тем же путём, "
        "что и вчера, и к концу выдоха не рассеялась. Быстрее от этого не "
        "стало: ровнее — да.",
        (
            SituationChoice(
                "breath_noted", "Держать тот же счёт",
                "без расхода · без начисления",
                fallback=True,
                note="Круг дыхания прошёл без сбоя. Начислений нет."),
        ),
        requires=("practising_cultivation",),
        cooldown_days=110, max_occurrences=2, weight=12, form=FORM_RECORD,
    ),
    SituationDefinition(
        "record_technique_grip", "Где теряется движение", CONTEXT_TECHNIQUE,
        TRIGGER_ACTIVITY,
        "Медленный повтор приёма показал место потери: кисть разворачивается "
        "раньше корпуса. На малой скорости проход выходит чисто, на полной — "
        "пока нет.",
        (
            SituationChoice(
                "grip_noted", "Отметить место потери",
                "без расхода · без начисления",
                fallback=True,
                note="Место потери движения найдено. Начислений нет."),
        ),
        requires=("working", "knows_combat_form"),
        cooldown_days=100, max_occurrences=2, weight=11, form=FORM_RECORD,
    ),
    SituationDefinition(
        "record_road_wind", "Переход дался легче", CONTEXT_ROAD, TRIGGER_TRAVEL,
        "Дневной переход прошёл ровнее прежнего: шаг сам подстроился под "
        "подъём, а привал понадобился на час позже обычного. Ноги держат "
        "нагрузку, которую месяц назад приходилось делить надвое.",
        (
            SituationChoice(
                "road_wind_noted", "Идти дальше тем же шагом",
                "без расхода · опыт Пути +12",
                journey_xp=12, fallback=True,
                note="Переход дался легче прежнего. Опыт Пути +12."),
        ),
        requires=("travelling", "settled_in"),
        cooldown_days=120, max_occurrences=2, weight=11, form=FORM_RECORD,
    ),
    SituationDefinition(
        "record_kiln_soot", "Короб под сажей", CONTEXT_EXPLORE, TRIGGER_ACTIVITY,
        "Под слоем сажи нашёлся целый короб с припасом: прежние работники "
        "оставили его при спешном уходе. Больше в этом углу ничего не лежит, "
        "разбор можно продолжать дальше.",
        (
            SituationChoice(
                "kiln_soot_taken", "Забрать короб",
                "без расхода · припасы +6",
                supplies=6, fallback=True,
                note="Найден оставленный короб. Припасы +6."),
        ),
        requires=("searching_place",),
        cooldown_days=140, max_occurrences=1, weight=12, form=FORM_RECORD,
    ),

    # ------------------------------------------- IR4: открытые возможности
    #
    # Возможность лежит открытой заявленное число дней и ничего не отменяет.
    # Цена берётся в тот момент, когда игрок её берёт, а не когда она пришла.

    SituationDefinition(
        "offer_old_cutter", "Показ старого каменотёса", CONTEXT_LOCAL,
        TRIGGER_ACTIVITY,
        "Старый каменотёс видел, как ты держишь клин. Он предлагает показать "
        "работу плечом и локтем, чтобы отдача не уходила в кисть. Занятие "
        "прерывать не нужно: показ подождёт.",
        (
            SituationChoice(
                "cutter_learn", "Взять показ",
                "3 дня · открывает способ изучения «Работа плечом и локтем»",
                days=3, reveals_source="source_bone_lock",
                note="Каменотёс показал работу плечом и локтем. "
                     "Открыт способ изучения приёма."),
        ),
        requires=("working", "working_stonework", "stonework_hand", "bone_lock_unknown"),
        cooldown_days=300, max_occurrences=1, weight=16,
        form=FORM_OPPORTUNITY, offer_days=60,
    ),
    SituationDefinition(
        "offer_river_word_spring", "Слово лодочника об источнике", CONTEXT_PEOPLE,
        TRIGGER_ACTIVITY,
        "Знакомый лодочник говорит про источник выше по руслу: вода там стоит "
        "ровно и зимой. Дорогу он опишет, если помочь ему вытащить снасть. "
        "Помощь займёт полдня и подождёт до конца занятия.",
        (
            SituationChoice(
                "spring_word_take", "Помочь и выслушать",
                "2 дня · слух об источнике",
                days=2, grants_rumor="rumor_spring",
                note="Лодочник описал дорогу к источнику. Слух записан."),
        ),
        requires=("working", "at_settlement", "knows_someone", "spring_rumor_unknown"),
        cooldown_days=260, max_occurrences=1, weight=15,
        form=FORM_OPPORTUNITY, offer_days=45,
    ),
    SituationDefinition(
        "offer_physician_teaching", "Наставник лекарей просит подержать шину",
        CONTEXT_LOCAL, TRIGGER_ACTIVITY,
        "Наставник лекарей правит возчику перелом и просит подержать шину. За "
        "помощь он берётся посмотреть твои старые ушибы и показать, как их "
        "разминать самому.",
        (
            SituationChoice(
                "physician_take", "Помочь и остаться на осмотр",
                "5 дней · 8 припасов · тело +10 · увечье короче на 20 дней",
                days=5, supplies=-8, body=10, injury_days=-20,
                note="Лекарь осмотрел героя после помощи. Тело +10, "
                     "увечье короче на 20 дней."),
        ),
        requires=("working", "at_city", "worn_body"),
        cooldown_days=200, max_occurrences=2, weight=14,
        form=FORM_OPPORTUNITY, offer_days=40,
    ),
    SituationDefinition(
        "offer_yard_sparring", "Разбор приёма во дворе", CONTEXT_PEOPLE,
        TRIGGER_ACTIVITY,
        "Сосед по двору предлагает разобрать твой приём медленно, без ударов в "
        "полную силу. Поединок во дворе от этого не закрывается: он остаётся "
        "доступен в месте на обычных условиях.",
        (
            SituationChoice(
                "sparring_take", "Разобрать приём во дворе",
                "3 дня · опыт Пути +25",
                days=3, journey_xp=25,
                note="Приём разобран медленным проходом. Опыт Пути +25."),
        ),
        requires=("working", "at_settlement", "knows_combat_form"),
        cooldown_days=120, max_occurrences=2, weight=13,
        form=FORM_OPPORTUNITY, offer_days=30,
    ),

    # ---------------------------------------------- IR4: настоящие выборы
    #
    # Пауза берётся только здесь и только потому, что решения расходятся
    # ценой и дальнейшим доступом, а не тоном.

    SituationDefinition(
        "choice_teacher_regime", "Наставник предлагает другой режим",
        CONTEXT_LOCAL, TRIGGER_ACTIVITY,
        "Наставник видел твой последний результат и предлагает другой режим: "
        "короткие круги с полной отдачей вместо длинных ровных. Тело устанет "
        "сильнее, зато разбор будет подробнее.",
        (
            SituationChoice(
                "regime_hard", "Взять жёсткий режим",
                "6 дней · тело −8 · опыт Пути +40",
                days=6, body=-8, journey_xp=40,
                note="Герой перешёл на короткие круги с полной отдачей. "
                     "Тело −8, опыт Пути +40."),
            SituationChoice(
                "regime_measured", "Просить размеренный разбор",
                "10 дней · 6 припасов · опыт Пути +20",
                days=10, supplies=-6, journey_xp=20,
                note="Наставник разобрал движение медленно. Потрачено 10 дней "
                     "и 6 припасов, опыт Пути +20."),
            SituationChoice(
                "regime_keep", "Оставить прежний",
                "без расхода · режим не изменится",
                fallback=True,
                note="Герой оставил прежний режим практики."),
        ),
        requires=("working", "conditioned"),
        cooldown_days=200, max_occurrences=1, weight=12,
    ),
    SituationDefinition(
        "choice_kiln_guide", "Проводник знает место из слуха", CONTEXT_ROAD,
        TRIGGER_TRAVEL,
        "Встречный проводник знает, о каком месте идёт слух, и берётся довести "
        "до него. Дорога займёт неделю с лишним. На словах он объяснит короче, "
        "но за верность описания не отвечает.",
        (
            SituationChoice(
                "guide_hire", "Нанять проводника",
                "8 дней · 12 припасов · слух будет проверен · опыт Пути +15",
                days=8, supplies=-12, verifies_rumor=True, journey_xp=15,
                note="Проводник довёл до места из слуха. Потрачено 8 дней и "
                     "12 припасов, слух проверен, опыт Пути +15."),
            SituationChoice(
                "guide_words", "Взять только описание дороги",
                "2 дня · 4 припаса · опыт Пути +20",
                days=2, supplies=-4, journey_xp=20,
                note="Проводник описал дорогу на словах. Потрачено 2 дня и "
                     "4 припаса, опыт Пути +20. Слух остался неподтверждённым."),
            SituationChoice(
                "guide_decline", "Идти своей дорогой",
                "без расхода · слух останется неподтверждённым",
                fallback=True,
                note="Герой отказался от проводника. Слух остался "
                     "неподтверждённым."),
        ),
        requires=("travelling", "has_unverified_lead"),
        cooldown_days=220, max_occurrences=1, weight=12,
    ),
)

_BY_ID = {row.definition_id: row for row in SITUATIONS}


def situation(definition_id: str) -> SituationDefinition | None:
    return _BY_ID.get(definition_id)


def choice(definition: SituationDefinition, choice_id: str) -> SituationChoice | None:
    return next((row for row in definition.choices if row.choice_id == choice_id), None)


def choice_availability(state, picked: SituationChoice) -> tuple[bool, str]:
    """A written price must be payable; clipping would turn it into a free choice."""
    supply_cost = max(0, -picked.supplies)
    if supply_cost > state.supplies:
        return False, f"нужно {supply_cost} припасов, у тебя {state.supplies}"
    body_cost = max(0, -picked.body)
    if body_cost and state.body - body_cost < 1:
        return False, f"нужно хотя бы {body_cost + 1} тела, у тебя {state.body}"
    return True, ""


def fallback_choice(definition: SituationDefinition, state=None) -> SituationChoice:
    """Safe automation outcome; a poor hero receives another executable choice."""
    authored = next((row for row in definition.choices if row.fallback),
                    definition.choices[0])
    if state is None or choice_availability(state, authored)[0]:
        return authored
    return next((row for row in definition.choices
                 if choice_availability(state, row)[0]), authored)


# ------------------------------------------------------------------ директор

@dataclass
class SituationDirector:
    """Счётчики и бюджеты одного захода. Ничего не знает про Qt и про UI."""

    next_day: float = -1.0
    pending_id: str = ""
    pending_cause: str = ""
    last_day: float = -1.0
    occurrences: dict[str, int] = field(default_factory=dict)
    cooldowns: dict[str, float] = field(default_factory=dict)
    interruptions: int = 0
    triggered: int = 0
    resolved: int = 0
    cancelled: int = 0
    # Считается по разным ситуациям, а не по попыткам: иначе счётчик меряет
    # частоту тиков, а не то, сколько содержания упёрлось в бюджет.
    blocked_ids: set = field(default_factory=set)
    outcomes: dict[str, int] = field(default_factory=dict)
    history: list[dict] = field(default_factory=list)

    def state_of(self, definition_id: str) -> str:
        if self.pending_id == definition_id:
            return PENDING
        record = next((row for row in reversed(self.history)
                       if row["situation"] == definition_id), None)
        if record is not None and record.get("result") == CANCELLED:
            return CANCELLED
        if self.occurrences.get(definition_id, 0):
            return RESOLVED
        return INACTIVE

    def snapshot(self) -> dict:
        return {
            "nextDay": round(self.next_day, 3),
            "pending": self.pending_id,
            "pendingCause": self.pending_cause,
            "lastDay": round(self.last_day, 3),
            "occurrences": dict(sorted(self.occurrences.items())),
            "cooldowns": {key: round(value, 3) for key, value in sorted(self.cooldowns.items())},
            "interruptions": self.interruptions,
            "triggered": self.triggered,
            "resolved": self.resolved,
            "cancelled": self.cancelled,
            "blockedRepeats": sorted(self.blocked_ids),
            "outcomes": dict(sorted(self.outcomes.items())),
            "history": [dict(row) for row in self.history],
        }


def _rng(state):
    return state.rng.stream(RNG_STREAM)


def arm(state) -> None:
    """Назначить день, когда мир в следующий раз что-то предложит."""
    director = state.situations
    span = SCHEDULE_MAX_DAYS - SCHEDULE_MIN_DAYS
    director.next_day = state.day + SCHEDULE_MIN_DAYS + _rng(state).random() * span


def cause_id(state, definition: SituationDefinition) -> str:
    """Стабильный причинный идентификатор: что, когда и в который раз."""
    # Trigger count, unlike resolved occurrences, also advances after a
    # cancellation. Two distinct events must never share one causal identity.
    index = state.situations.triggered + 1
    return f"situation:{definition.definition_id}:{index}"


def _open_to_interruption(state) -> bool:
    """Культивационное испытание случаем не прерывается.

    Спор о плате не имеет права разрушить то, ради чего герой отдал годы:
    длинная практика — это уже принятое решение, а не фон для событий.
    """
    if state.activity is None:
        return False
    return state.activity["id"] not in content.CULTIVATION_ACTIVITIES


def _busy(state, definition: SituationDefinition) -> bool:
    """Идёт ли занятие, к которому эта форма имеет право обратиться.

    Модальная карточка останавливает мир, поэтому длинная практика для неё
    закрыта. Запись и открытая возможность ничего не останавливают, и запрет
    им не нужен: наблюдение во время медитации — это как раз то, ради чего
    IR4 и делается.
    """
    if definition.form in QUIET_FORMS:
        return state.activity is not None
    return _open_to_interruption(state)


def matches_trigger(state, definition: SituationDefinition) -> bool:
    if definition.trigger == TRIGGER_TRAVEL:
        return bool(state.moving)
    if definition.trigger == TRIGGER_ACTIVITY:
        return _busy(state, definition)
    return bool(state.moving) or _busy(state, definition)


def concerns_hero(state, definition: SituationDefinition) -> bool:
    """Есть ли у героя связь, из-за которой этот спор его касается.

    Спор артелей, к которым герой не имеет отношения, — это не событие его
    жизни, а шум. Пока он не работал на группу, не должен ей и не поссорился
    с ней, её дела остаются её делами.
    """
    if not definition.definition_id.startswith("faction_"):
        return True
    ledger = getattr(state, "factions", None)
    if ledger is None:
        return True
    for row in ledger.known_views():
        if row.get("standing", 0) or row.get("obligation") or row.get("stance"):
            return True
    return False


def eligible(state, definition: SituationDefinition) -> bool:
    """Годится ли ситуация прямо сейчас. Только по настоящему состоянию мира."""
    director = state.situations
    if director.occurrences.get(definition.definition_id, 0) >= definition.max_occurrences:
        return False
    if not concerns_hero(state, definition):
        return False
    if state.day < director.cooldowns.get(definition.definition_id, -1.0):
        return False
    if not matches_trigger(state, definition):
        return False
    if (definition.form == FORM_CHOICE and state.activity is not None
            and director.interruptions >= INTERRUPTION_BUDGET):
        # Бюджет защищает выбранное занятие от карточек, останавливающих мир.
        # Короткая запись и открытая возможность ничего не останавливают, и
        # запрещать их этим бюджетом значит выключить жизнь во время занятия
        # ровно там, где она и должна быть.
        return False
    if any(not fact(state, name) for name in definition.requires):
        return False
    if any(fact(state, name) for name in definition.forbids):
        return False
    if definition.target_actor_id and not _known_actor(state, definition.target_actor_id):
        return False
    return True


def eligible_situations(state) -> list[SituationDefinition]:
    return [row for row in SITUATIONS if eligible(state, row)]


def blocked_by_budget(state) -> list[SituationDefinition]:
    """Подошли бы по состоянию мира, но исчерпали повторения или ждут cooldown.

    Считается отдельно от отказов по условиям: разница между «сейчас не к
    месту» и «уже было столько раз, сколько задумано» — это разные сигналы для
    балансировки.
    """
    rows = []
    for definition in SITUATIONS:
        used = state.situations.occurrences.get(definition.definition_id, 0)
        waiting = state.day < state.situations.cooldowns.get(definition.definition_id, -1.0)
        if used < definition.max_occurrences and not waiting:
            continue
        if not matches_trigger(state, definition):
            continue
        if any(not fact(state, name) for name in definition.requires):
            continue
        if any(fact(state, name) for name in definition.forbids):
            continue
        rows.append(definition)
    return rows


def pick(state) -> SituationDefinition | None:
    """Взвешенный детерминированный выбор из подходящих.

    Расписаний два. Модальная карточка идёт по редкому, тихая форма — по
    частому. Когда открыты оба, первой берётся модальная: она ждала дольше и
    случается на порядок реже, а запись подождёт пятнадцать дней.
    """
    rows = eligible_situations(state)
    heavy = [row for row in rows if row.form == FORM_CHOICE] if _heavy_due(state) else []
    light = [row for row in rows if row.form in QUIET_FORMS] if _light_due(state) else []
    rows = heavy or light
    if not rows:
        return None
    total = sum(max(1, row.weight) for row in rows)
    roll = _rng(state).random() * total
    upto = 0.0
    for row in rows:
        upto += max(1, row.weight)
        if roll < upto:
            return row
    return rows[-1]


def _heavy_due(state) -> bool:
    """Пора ли модальной карточке: редкое расписание и общее молчание."""
    director = state.situations
    if state.day < QUIET_START_DAYS:
        return False
    if director.next_day < 0:
        return False
    if state.day < director.next_day:
        return False
    return state.day >= director.last_day + GLOBAL_COOLDOWN_DAYS


def _light_due(state) -> bool:
    """Пора ли тихой форме: своё частое расписание, свой ранний старт."""
    if state.day < LIGHT_QUIET_START_DAYS:
        return False
    return state.day >= state.situations.cooldowns.get(LIGHT_KEY, -1.0)


def due(state) -> bool:
    """Есть ли вообще что предлагать. Пустой подъём директора — не событие.

    Открытое тихое расписание само по себе директора не будит: пока по
    состоянию мира не подходит ни одна запись и ни одна возможность, ответ
    «нет». Иначе исполнитель на каждый пустой подъём отодвигал бы редкое
    расписание — и модальная карточка не случилась бы никогда.

    Проверка ничего не записывает. Отметка о пустом подъёме была бы днём с
    точностью до четверти, а один и тот же мир на разной скорости
    останавливается на разных четвертях: такая отметка сделала бы сохранение
    зависимым от скорости показа.
    """
    director = state.situations
    if director.pending_id:
        return False
    if _heavy_due(state):
        return True
    if not _light_due(state):
        return False
    return any(row.form in QUIET_FORMS and eligible(state, row) for row in SITUATIONS)


def _spend_budget(state, definition: SituationDefinition) -> str:
    """Общая бухгалтерия появления: повтор, остывание, причинная личность."""
    director = state.situations
    cause = cause_id(state, definition)
    director.triggered += 1
    director.occurrences[definition.definition_id] = (
        director.occurrences.get(definition.definition_id, 0) + 1)
    director.cooldowns[definition.definition_id] = state.day + definition.cooldown_days
    if definition.form in QUIET_FORMS:
        director.cooldowns[LIGHT_KEY] = state.day + LIGHT_COOLDOWN_DAYS
    return cause


def _write_record(state, definition: SituationDefinition) -> dict:
    """Короткая запись: применяется сразу, мир не останавливается.

    Повтор тратится здесь же. Записи нечего ждать: у неё один исход, и он
    уже случился к тому времени, как игрок её прочитает.
    """
    director = state.situations
    cause = _spend_budget(state, definition)
    picked = definition.choices[0]
    director.resolved += 1
    director.outcomes[picked.choice_id] = director.outcomes.get(picked.choice_id, 0) + 1
    director.history.append({
        "situation": definition.definition_id,
        "choice": picked.choice_id,
        "cause": cause,
        "day": int(state.day),
        "result": RESOLVED,
        "form": FORM_RECORD,
    })
    _apply(state, definition, picked, cause)
    return {"form": FORM_RECORD, "situation": definition.definition_id,
            "title": definition.title, "text": definition.text,
            "context": definition.context, "cause": cause}


def _open_offer(state, definition: SituationDefinition) -> dict:
    """Открытая возможность: ничего не применяет и никого не торопит.

    Цена и результат берутся в ``take_offer`` — в тот день, когда игрок
    согласился, а не в тот, когда мир предложил. Поэтому возможность и не
    отменяет занятие: отменять пока нечего.
    """
    director = state.situations
    cause = _spend_budget(state, definition)
    until = float(state.day) + max(1, definition.offer_days)
    picked = definition.choices[0]
    director.history.append({
        "situation": definition.definition_id,
        "choice": "",
        "cause": cause,
        "day": int(state.day),
        "result": OFFERED,
        "form": FORM_OPPORTUNITY,
        "until": int(until),
    })
    state._note(f"Возможность: {definition.title.lower()}. {picked.label} — "
                f"{picked.hint}. Открыта до {int(until)}-го дня.")
    return {"form": FORM_OPPORTUNITY, "situation": definition.definition_id,
            "title": definition.title, "text": definition.text,
            "context": definition.context, "cause": cause, "until": int(until)}


def raise_situation(state, definition: SituationDefinition) -> dict:
    """Подать событие в его форме. Останавливает время только настоящий выбор."""
    if definition.form == FORM_RECORD:
        return _write_record(state, definition)
    if definition.form == FORM_OPPORTUNITY:
        return _open_offer(state, definition)
    director = state.situations
    interrupting = state.activity is not None
    if interrupting:
        director.interruptions += 1
    director.pending_id = definition.definition_id
    director.pending_cause = cause_id(state, definition)
    director.triggered += 1
    director.last_day = state.day
    # Маршрут и занятие сохраняются: карточка останавливает время, а не решение
    # игрока. После ответа дорога продолжается сама, если исход её не оборвал.
    choices = []
    for row in definition.choices:
        enabled, reason = choice_availability(state, row)
        choices.append({
            "id": row.choice_id,
            "label": row.label,
            "hint": row.hint if enabled else reason,
            "enabled": enabled,
        })
    state._raise_notice("situation", definition.title, definition.text, choices)
    state.notice["situationId"] = definition.definition_id
    state.notice["context"] = definition.context
    return state.notice


def resolve(state, choice_id: str) -> bool:
    """Применить решение один раз и снять карточку."""
    director = state.situations
    definition = situation(director.pending_id)
    if definition is None:
        return False
    notice = state.notice or {}
    if (notice.get("kind") != "situation" or
            notice.get("situationId") != definition.definition_id):
        return False
    picked = choice(definition, choice_id)
    if picked is None or not choice_availability(state, picked)[0]:
        return False

    cause = director.pending_cause
    director.pending_id = ""
    director.pending_cause = ""
    director.occurrences[definition.definition_id] = (
        director.occurrences.get(definition.definition_id, 0) + 1)
    director.cooldowns[definition.definition_id] = state.day + definition.cooldown_days
    director.resolved += 1
    director.outcomes[picked.choice_id] = director.outcomes.get(picked.choice_id, 0) + 1
    director.history.append({
        "situation": definition.definition_id,
        "choice": picked.choice_id,
        "cause": cause,
        "day": int(state.day),
        "result": RESOLVED,
    })

    state.notice = None
    _apply(state, definition, picked, cause)
    arm(state)
    return True


def cancel(state, reason: str) -> bool:
    """Ситуация снята миром, а не игроком: цена не берётся, повтор не тратится."""
    director = state.situations
    if not director.pending_id:
        return False
    director.history.append({
        "situation": director.pending_id,
        "choice": "",
        "cause": director.pending_cause,
        "day": int(state.day),
        "result": CANCELLED,
        "reason": reason,
    })
    director.cancelled += 1
    director.pending_id = ""
    director.pending_cause = ""
    state.notice = None
    arm(state)
    return True


# ------------------------------------------------------ открытые возможности

def _offer_rows(state) -> list[dict]:
    """Все появления возможностей в порядке появления."""
    return [row for row in state.situations.history
            if row.get("result") == OFFERED]


def _offer_taken(state, definition_id: str, opened_day: int) -> bool:
    return any(row.get("situation") == definition_id
               and row.get("result") == RESOLVED
               and row.get("day", 0) >= opened_day
               for row in state.situations.history)


def open_offers(state) -> list[dict]:
    """Возможности, которые ещё ждут ответа. Просроченные сюда не попадают."""
    rows = []
    for row in _offer_rows(state):
        definition = situation(row["situation"])
        if definition is None:
            continue
        if _offer_taken(state, definition.definition_id, int(row.get("day", 0))):
            continue
        if state.day > float(row.get("until", 0)):
            continue
        picked = definition.choices[0]
        enabled, reason = choice_availability(state, picked)
        rows.append({
            "id": definition.definition_id,
            "title": definition.title,
            "text": definition.text,
            "context": definition.context,
            "choiceId": picked.choice_id,
            "label": picked.label,
            "hint": picked.hint if enabled else reason,
            "available": enabled,
            "day": int(row.get("day", 0)),
            "until": int(row.get("until", 0)),
            "cause": row.get("cause", ""),
        })
    return rows


def missed_offers(state) -> list[str]:
    """Возможности, которые истекли без ответа. Нужны для честной телеметрии."""
    rows = []
    for row in _offer_rows(state):
        if _offer_taken(state, row["situation"], int(row.get("day", 0))):
            continue
        if state.day > float(row.get("until", 0)):
            rows.append(row["situation"])
    return sorted(set(rows))


def take_offer(state, definition_id: str, choice_id: str = "") -> bool:
    """Взять открытую возможность. Цена берётся здесь, а не при появлении."""
    row = next((item for item in open_offers(state)
                if item["id"] == definition_id), None)
    if row is None or not row["available"]:
        return False
    definition = situation(definition_id)
    picked = (choice(definition, choice_id) if choice_id
              else definition.choices[0])
    if picked is None or not choice_availability(state, picked)[0]:
        return False
    director = state.situations
    director.resolved += 1
    director.outcomes[picked.choice_id] = director.outcomes.get(picked.choice_id, 0) + 1
    director.history.append({
        "situation": definition_id,
        "choice": picked.choice_id,
        "cause": row["cause"],
        "day": int(state.day),
        "result": RESOLVED,
        "form": FORM_OPPORTUNITY,
    })
    _apply(state, definition, picked, row["cause"])
    return True


def _apply(state, definition: SituationDefinition, picked: SituationChoice,
           cause: str) -> None:
    if picked.days:
        state._spend_days(picked.days)
    if picked.supplies:
        state.supplies = max(0, min(220, state.supplies + picked.supplies))
    if picked.body:
        state.body = max(1, min(100, state.body + picked.body))
    if picked.injury_days > 0:
        state.injury_days = max(state.injury_days, float(picked.injury_days))
    elif picked.injury_days < 0:
        # Лечение укорачивает увечье, но не выдумывает здоровья: ниже нуля
        # счётчик не уходит, и здоровому герою скидывать нечего.
        state.injury_days = max(0.0, state.injury_days + float(picked.injury_days))
    if picked.journey_xp:
        reason = ("случай в дороге" if definition.context == CONTEXT_ROAD
                  else "случай на месте")
        state._gain_journey_experience(picked.journey_xp, reason)
    if picked.mastery_xp:
        mastery_id = _current_mastery(state)
        if mastery_id:
            state._gain_activity_mastery(mastery_id, picked.mastery_xp, "случай на работе")
    if picked.verifies_rumor:
        _verify_one_rumor(state)
    if picked.grants_rumor:
        state.learn_rumor(picked.grants_rumor)
    if picked.reveals_source:
        ledger = state.build.technique_progress
        # Открывается способ изучения, а не сам приём: учёба остаётся обычной
        # командой с обычной ценой.
        ledger.observed_sources.add(picked.reveals_source)
    if picked.ends_activity and state.activity is not None:
        state.stop_activity()

    if picked.reveals_faction:
        state.reveal_faction(picked.reveals_faction, "conflict",
                             cause, "Случай показал, чьи это люди.")
    if picked.faction_id and (picked.faction_delta or picked.rival_delta):
        # `cause` уже содержит номер появления, поэтому второй такой же случай
        # не получит ту же причинную личность.
        state.shift_faction(picked.faction_id, picked.faction_delta,
                            f"{cause}:{picked.choice_id}", picked.note)
        rival_id = factions.faction(picked.faction_id).rival_id
        if picked.rival_delta and rival_id:
            state.shift_faction(rival_id, picked.rival_delta,
                                f"{cause}:{picked.choice_id}", picked.note)
    _apply_people(state, picked, cause, definition)
    if picked.note:
        state._note(picked.note)


def _verify_one_rumor(state) -> None:
    pending = _unverified_rumors(state)
    if not pending:
        return
    state.knowledge.verified_rumors.add(pending[0])


def _apply_people(state, picked: SituationChoice, cause: str,
                  definition: SituationDefinition) -> None:
    if not (picked.trust or picked.respect or picked.fear or picked.pursuit):
        return
    if definition.target_actor_id:
        actor = state.actors.actors.get(definition.target_actor_id)
        if actor is None or not actor.met:
            return
        candidates = [(actor, state.relationships.for_actor(actor.actor_id))]
    elif picked.pursuit:
        candidates = _pursuing(state)
    else:
        candidates = _known_relations(state)
    if not candidates:
        return
    actor, relation = candidates[0]
    if picked.trust or picked.respect or picked.fear:
        relation.remember(cause, state.day, picked.note or definition.title, 1,
                          trust=picked.trust, respect=picked.respect, fear=picked.fear)
    if picked.pursuit == "settle":
        relation.settle_pursuit()
        state._note(f"Заслон {actor.definition.name} снят.")
    elif picked.pursuit == "postpone":
        relation.postpone_pursuit(state.day)


def view(state) -> dict:
    """Снимок для панелей. Ненаступившие ситуации сюда не попадают никогда."""
    director = state.situations
    return {
        "pending": director.pending_id,
        "context": (situation(director.pending_id).context
                    if situation(director.pending_id) is not None else ""),
        "resolved": director.resolved,
        "history": [
            {
                "title": (situation(row["situation"]).title
                          if situation(row["situation"]) is not None else ""),
                "day": row["day"],
                "result": row["result"],
                "form": row.get("form", FORM_CHOICE),
            }
            for row in director.history if row["result"] == RESOLVED
        ],
        # Последние записи и открытые возможности подаются отдельно от
        # модальной истории: их место на странице занятия, а не в карточке,
        # останавливающей мир. Как именно их показать — дело интерфейса.
        "records": _recent_records(state),
        "offers": open_offers(state),
    }


def _recent_records(state, limit: int = 3) -> list[dict]:
    """Последние короткие записи. Ровно то, что игрок мог прочитать сам."""
    rows = []
    for row in reversed(state.situations.history):
        if row.get("form") != FORM_RECORD or row.get("result") != RESOLVED:
            continue
        definition = situation(row["situation"])
        if definition is None:
            continue
        picked = choice(definition, row.get("choice", ""))
        rows.append({
            "id": definition.definition_id,
            "title": definition.title,
            "text": definition.text,
            "note": picked.note if picked is not None else "",
            "context": definition.context,
            "day": row["day"],
        })
        if len(rows) >= limit:
            break
    return rows


def telemetry(state) -> dict:
    director = state.situations
    return {
        "situationsTriggered": director.triggered,
        "situationsResolved": director.resolved,
        "situationsCancelled": director.cancelled,
        "situationInterruptions": director.interruptions,
        "repeatedSituationsBlocked": len(director.blocked_ids),
        "situationOutcomes": dict(sorted(director.outcomes.items())),
        "situationsSeen": sorted(director.occurrences),
        "situationRecords": sum(1 for row in director.history
                                if row.get("form") == FORM_RECORD),
        "situationOffersOpened": len(_offer_rows(state)),
        "situationOffersTaken": sum(
            1 for row in director.history
            if row.get("form") == FORM_OPPORTUNITY and row.get("result") == RESOLVED),
        "situationOffersMissed": len(missed_offers(state)),
    }
