"""Three root flaws of the vertical slice.

A flaw is the condition of the task, not a debuff: it closes the obvious path,
creates a standing practical problem and must have at least two independent
answers.  The validator refuses a flaw with a single answer, because that is a
scripted plot with extra steps.

``runtime_ready`` marks a flaw whose rules exist in the running game.  All three
flaws of the vertical slice are implemented since B2b; the flag stays for the
five families that arrive after the gate.
"""

from __future__ import annotations

from dataclasses import dataclass

ANSWER_VESSEL = "vessel"
ANSWER_PRINCIPLE = "principle"
ANSWER_AUTHORED = "authored"


@dataclass(frozen=True)
class FlawAnswer:
    """One independent way to live with the flaw.

    ``ref_id`` points at a vessel or principle definition; an authored answer
    names a place or a person instead and carries an empty ref.
    """

    answer_id: str
    kind: str
    ref_id: str
    summary: str


@dataclass(frozen=True)
class FlawDefinition:
    definition_id: str
    name: str
    line: str
    closed_path: str
    standing_problem: str
    answers: tuple[FlawAnswer, ...]
    unique_interaction: str
    transformation: str
    blocked_vessels: tuple[str, ...] = ()
    strained_vessels: tuple[str, ...] = ()
    affected_systems: tuple[str, ...] = ()
    runtime_ready: bool = True

    def answers_of_kind(self, kind: str) -> tuple[str, ...]:
        """Referenced definition ids for one kind of answer, authored ones aside."""
        return tuple(answer.ref_id for answer in self.answers
                     if answer.kind == kind and answer.ref_id)


FLAWS: tuple[FlawDefinition, ...] = (
    FlawDefinition(
        "empty_qi_sea", "Пустое море Ци",
        "Даньтянь не удерживает Ци дольше суток: весь накопленный запас уходит за ночь.",
        "Обычное накопление Ци не создаёт резерва для техник и прорыва.",
        "Герою нужно другое вместилище или способ тратить силу до ночной утечки.",
        (
            FlawAnswer("empty_sea_bones", ANSWER_VESSEL, "bones",
                       "Выбрать кости: закалка хранится в теле и не зависит от даньтяня."),
            FlawAnswer("empty_sea_spend", ANSWER_PRINCIPLE, "do_not_hoard",
                       "Принять принцип «Не копи» и расходовать силу в день получения."),
            FlawAnswer("empty_sea_iron_grove", ANSWER_AUTHORED, "",
                       "Освоить телесную стойку в Роще железной коры без посещения монастыря."),
        ),
        "Герой раньше замечает места, где Ци рассеивается или уходит из вместилища.",
        "После преобразования тело проводит чужую силу, но по-прежнему не хранит её.",
        blocked_vessels=("dantian",),
        affected_systems=("activity", "breakthrough", "body"),
    ),
    FlawDefinition(
        "torn_meridians", "Разорванные меридианы",
        "После 45 дней непрерывного движения или занятия меридианы рвутся: тело теряет 10 единиц и получает рану на 60 дней.",
        "Длинные переходы и занятия нельзя выполнять одним непрерывным отрезком.",
        "Нужно менять действие, отдыхать или использовать способ, который не зависит от меридианов.",
        (
            FlawAnswer("torn_bones", ANSWER_VESSEL, "bones",
                       "Выбрать кости: закалка тела не требует непрерывного движения Ци по меридианам."),
            FlawAnswer("torn_pulse", ANSWER_VESSEL, "dantian",
                       "Использовать даньтянь короткими циклами и прерывать практику до нового разрыва."),
            FlawAnswer("torn_weave", ANSWER_AUTHORED, "",
                       "Найти лекаря и материалы для восстановления повреждённых каналов."),
        ),
        "Повреждённые каналы позволяют герою замечать места, где поток Ци меняет направление.",
        "После преобразования Ци может менять маршрут внутри тела, обходя новый разрыв.",
        strained_vessels=("dantian", "blood"),
        affected_systems=("activity", "travel", "combat"),
    ),
    FlawDefinition(
        "devouring_blood", "Самопожирающая кровь",
        "Расход жара создаёт долг крови. Пока он не погашен, каждый день требует припасов или отнимает здоровье.",
        "Сильное действие продолжает расходовать ресурсы после завершения приёма.",
        "Перед применением жара нужно подготовить припасы или принять последующий урон телу.",
        (
            FlawAnswer("blood_cold_cycle", ANSWER_VESSEL, "dantian",
                       "Выбрать даньтянь и заменить жар устойчивым запасом Ци."),
            FlawAnswer("blood_accept", ANSWER_VESSEL, "blood",
                       "Выбрать кровь и заранее оплачивать долг припасами."),
            FlawAnswer("blood_to_bones", ANSWER_VESSEL, "bones",
                       "Выбрать кости и отказаться от жара как основного источника силы."),
        ),
        "Герой замечает раненых людей и духовных зверей на большем расстоянии.",
        "После преобразования долг крови становится периодическим и заранее рассчитываемым.",
        strained_vessels=("blood",),
        affected_systems=("body", "combat", "resources"),
    ),
)

_BY_ID = {row.definition_id: row for row in FLAWS}


def flaw(definition_id: str) -> FlawDefinition | None:
    return _BY_ID.get(definition_id)
