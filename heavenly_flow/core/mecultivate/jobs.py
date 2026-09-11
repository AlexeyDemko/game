"""Работа как непрерывное занятие с уровнями.

Прежняя модель была не инкременталкой, а списком поручений: выбрал дело на
двадцать четыре дня, досмотрел полосу, получил награду и строчку текста,
начал заново с меньшей платой. Смотреть на это нечего, решать нечего, и уровня
не набирается.

Здесь работа устроена как в Progress Knight и в Пути Вознесения:

* она **не кончается** — идёт, пока герой не сменит занятие или не уйдёт;
* у каждой работы **свой уровень** и своя полоса опыта;
* уровень поднимает и плату, и скорость набора — работа сама себя разгоняет;
* уровень **открывает следующую работу** этого места, а не просто прибавляет
  проценты;
* припасы капают каждый день, а не выдаются в конце одной строкой.

Дни по-прежнему единственная валюта: работа не бесплатна, она стоит остатка
жизни. Поэтому выбор «на чём стоять» и «когда перейти дальше» — это и есть
решение, ради которого всё остальное существует.

Модуль чистый: ни Qt, ни presentation.
"""

from __future__ import annotations

from dataclasses import dataclass, field

SCHEMA_VERSION = 1

# Кривая уровня. Первый уровень стоит десяти дней, а вся лестница Заводи —
# около тридцати процентов жизни: разгон должен быть заметен на первой минуте и
# не кончаться на второй. Ровно поэтому основание низкое, а рост крутой.
XP_BASE = 90.0
XP_GROWTH = 1.40

# Что даёт уровень. Плата растёт быстрее скорости: иначе высокий уровень
# ускоряет сам себя и обесценивает переход на следующую работу.
INCOME_PER_LEVEL = 0.12
SPEED_PER_LEVEL = 0.08

MAX_LEVEL = 30

# Насколько следующая работа должна быть выгоднее предыдущей в тот день, когда
# она открылась. Без этого правила лестница ломается на третьей ступени:
# уровень разгоняет старую работу быстрее, чем новая начинает платить, и
# переходить становится невыгодно — а переход и есть решение, ради которого
# лестница существует.
STEP_UP = 0.20


@dataclass(frozen=True)
class JobDefinition:
    definition_id: str
    place_id: str
    name: str
    line: str
    supplies_per_day: float
    xp_per_day: float
    mastery_id: str = ""
    # Что должно быть прокачано, чтобы сюда пустили.
    requires_job: str = ""
    requires_level: int = 0
    # Чем эта работа отличается от предыдущей, кроме чисел.
    perk: str = ""
    # Что работа даёт сверх припасов, в день. Ключи: "insight" — прозрение,
    # "standing" — вес у хозяев места.
    #
    # Это и есть ответ на «занятия одинаковые»: работа, которая отличается
    # только платой, — это одна работа с разными числами. Отличаться должны
    # выходы, тогда выбор «на чём стоять» зависит от того, чего не хватает,
    # а не от того, где больше цифра.
    gains: tuple[tuple[str, float], ...] = ()


JOBS: tuple[JobDefinition, ...] = (
    JobDefinition(
        "reed_job_nets", "reed_bay", "Чинить сети",
        "Сети рвутся каждый день, чинить их умеет любой. Платят мало и сразу.",
        supplies_per_day=0.9, xp_per_day=9.0, mastery_id="riverwork",
        perk="Руки привыкают к узлу, и работа идёт быстрее.",
    ),
    JobDefinition(
        "reed_job_night", "reed_bay", "Ночная ловля",
        "Бить рыбу острогой с лодки. Ночь длиннее, зато улов делят на меньшее "
        "число рук.",
        supplies_per_day=2.1, xp_per_day=11.0, mastery_id="riverwork",
        requires_job="reed_job_nets", requires_level=6,
        perk="Видишь дно по ряби и бьёшь без промаха.",
        gains=(("insight", 1.0 / 90.0),),
    ),
    JobDefinition(
        "reed_job_wharf", "reed_bay", "Водить лодку",
        "Ходить с лодкой к верхней пристани. Мели, чужие люди и груз, за "
        "который отвечаешь.",
        supplies_per_day=5.2, xp_per_day=13.0, mastery_id="riverwork",
        requires_job="reed_job_night", requires_level=8,
        perk="Тебя начинают считать своим на воде.",
        gains=(("standing", 1.0 / 120.0),),
    ),
    JobDefinition(
        "reed_job_salting", "reed_bay", "Держать засол",
        "Соль, холод и счёт. Зимний запас деревни доверяют одному человеку, "
        "и это годы, а не смена.",
        supplies_per_day=14.0, xp_per_day=16.0, mastery_id="riverwork",
        requires_job="reed_job_wharf", requires_level=10,
        perk="Через твои руки проходит всё, что Заводь отправляет вниз по реке.",
        gains=(("insight", 1.0 / 70.0), ("standing", 1.0 / 100.0)),
    ),
    # SB5-R: у города не было ни одной непрерывной работы. Дошедший до
    # Переправы герой видел пять домов, три доступных поручения на двадцать
    # дней каждое — и ни одного способа стоять и зарабатывать. Отсюда и
    # «город пустой»: в нём нельзя было ни жить, ни готовиться.
    #
    # Лестница короткая и отличается выходами, а не только платой: носильщик
    # кормит, писарь даёт прозрение, а поручитель — вес у городских.
    JobDefinition(
        "city_job_porter", "rivergate_city", "Таскать короба на переправе",
        "Груз идёт весь день, руки нужны всегда. Платят вечером и не спрашивают "
        "имени.",
        supplies_per_day=2.4, xp_per_day=10.0, mastery_id="city_contacts",
        perk="Тебя запоминают в лицо на всех трёх дворах.",
    ),
    JobDefinition(
        "city_job_scribe", "rivergate_city", "Переписывать накладные",
        "Считать и переписывать чужой товар. Скучно, сухо и близко к тем, кто "
        "решает.",
        supplies_per_day=4.6, xp_per_day=13.0, mastery_id="city_contacts",
        requires_job="city_job_porter", requires_level=4,
        perk="Через твои руки проходят все имена уезда.",
        gains=(("insight", 1.0 / 60.0),),
    ),
    JobDefinition(
        "city_job_surety", "rivergate_city", "Стоять поручителем артели",
        "За чужой груз отвечаешь ты. Платят как за риск, и слово твоё чего-то "
        "стоит.",
        supplies_per_day=9.5, xp_per_day=15.0, mastery_id="city_contacts",
        requires_job="city_job_scribe", requires_level=6,
        perk="Городские говорят с тобой как со своим.",
        gains=(("insight", 1.0 / 80.0), ("standing", 1.0 / 90.0)),
    ),
)

_JOB_BY_ID = {row.definition_id: row for row in JOBS}

# Подряды, которые доска работ заменила собой. Это те же самые сети, та же
# ночная ловля и та же верхняя пристань — только теперь они не кончаются через
# двадцать четыре дня и не начинаются заново с меньшей платой.
#
# Определения занятий остаются в содержании: на них держатся связи с артелью,
# с запасом солильни и с речным ремеслом, и другие места провинции по-прежнему
# работают по этой модели. Но в Заводи их больше не предлагают — иначе у одного
# места было бы две разные работы об одном и том же.
SUPERSEDED: dict[str, str] = {
    "mend_reed_nets": "reed_job_nets",
    "reed_night_catch": "reed_job_night",
    "reed_upper_wharf": "reed_job_wharf",
}


def superseded_by(activity_id: str) -> str:
    """Какая работа заменила это занятие. Пусто — занятие живо."""
    return SUPERSEDED.get(activity_id, "")


def job(job_id: str) -> JobDefinition | None:
    return _JOB_BY_ID.get(job_id)


def jobs_at(place_id: str) -> list[JobDefinition]:
    return [row for row in JOBS if row.place_id == place_id]


def has_jobs(place_id: str) -> bool:
    return any(row.place_id == place_id for row in JOBS)


def xp_for_level(level: int) -> float:
    """Сколько опыта нужно, чтобы взять следующий уровень."""
    return XP_BASE * (XP_GROWTH ** max(0, int(level)))


def income_of(definition: JobDefinition, level: int) -> float:
    return definition.supplies_per_day * (1.0 + INCOME_PER_LEVEL * max(0, level))


def speed_of(definition: JobDefinition, level: int) -> float:
    return definition.xp_per_day * (1.0 + SPEED_PER_LEVEL * max(0, level))


@dataclass
class JobLedger:
    """Уровни работ и накопленный за них остаток платы."""

    levels: dict[str, int] = field(default_factory=dict)
    experience: dict[str, float] = field(default_factory=dict)
    current: str = ""
    pending_supplies: float = 0.0
    # Сколько припасов выплачено с последней взятой из запаса меры. Без счёта
    # работа съедала связку рыбы за день вместо восьми.
    paid_toward_unit: float = 0.0
    days_worked: float = 0.0
    earned: int = 0
    levels_taken: int = 0
    # Дробный остаток прочих выходов: прозрение и вес копятся днями.
    extra: dict[str, float] = field(default_factory=dict)

    def level(self, job_id: str) -> int:
        return int(self.levels.get(job_id, 0))

    def experience_of(self, job_id: str) -> float:
        return float(self.experience.get(job_id, 0.0))

    def progress(self, job_id: str) -> float:
        need = xp_for_level(self.level(job_id))
        return max(0.0, min(1.0, self.experience_of(job_id) / need)) if need else 0.0

    def unlocked(self, definition: JobDefinition) -> bool:
        if not definition.requires_job:
            return True
        return self.level(definition.requires_job) >= definition.requires_level

    def advance(self, definition: JobDefinition, days: float,
                factor: float = 1.0) -> list[dict]:
        """Один шаг работы. Возвращает взятые уровни, а не строчки текста."""
        job_id = definition.definition_id
        events: list[dict] = []
        level = self.level(job_id)
        self.pending_supplies += income_of(definition, level) * days * max(0.0, factor)
        self.experience[job_id] = self.experience_of(job_id) + speed_of(definition, level) * days
        self.days_worked += days
        while level < MAX_LEVEL and self.experience_of(job_id) >= xp_for_level(level):
            self.experience[job_id] = self.experience_of(job_id) - xp_for_level(level)
            level += 1
            self.levels[job_id] = level
            self.levels_taken += 1
            events.append({"job": job_id, "level": level})
        return events

    def take_gains(self, definition: JobDefinition, days: float) -> dict[str, int]:
        """Прочие выходы работы. Целое уходит герою, дробь копится дальше."""
        taken: dict[str, int] = {}
        for key, rate in definition.gains:
            value = self.extra.get(key, 0.0) + rate * days
            whole = int(value)
            if whole > 0:
                taken[key] = whole
                value -= whole
            self.extra[key] = value
        return taken

    def take_supplies(self) -> int:
        """Целые припасы уходят герою, дробный остаток продолжает копиться."""
        whole = int(self.pending_supplies)
        if whole > 0:
            self.pending_supplies -= whole
            self.earned += whole
        return whole

    def units_owed(self, supplies_per_unit: int, paid: int) -> int:
        """Сколько мер запаса ушло на эту выплату. Счёт, а не округление вверх."""
        self.paid_toward_unit += paid
        step = max(1, int(supplies_per_unit))
        units = int(self.paid_toward_unit // step)
        if units:
            self.paid_toward_unit -= units * step
        return units

    def snapshot(self) -> dict:
        return {
            "schemaVersion": SCHEMA_VERSION,
            "levels": {key: int(value) for key, value in sorted(self.levels.items())},
            "experience": {key: round(value, 3)
                           for key, value in sorted(self.experience.items())},
            "current": self.current,
            "pending_supplies": round(self.pending_supplies, 3),
            "paid_toward_unit": round(self.paid_toward_unit, 3),
            "days_worked": round(self.days_worked, 3),
            "earned": int(self.earned),
            "levels_taken": int(self.levels_taken),
            "extra": {key: round(value, 3)
                      for key, value in sorted(self.extra.items())},
        }
