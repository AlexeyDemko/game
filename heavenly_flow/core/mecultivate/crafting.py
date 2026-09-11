"""Изготовление: один процесс на три разных ремесла.

Ремесло здесь не отдельная инкременталка и не проверка реакции. Это способ
превратить запас с известным происхождением в подготовку к задаче, которая уже
стоит перед героем: рана, дорога, ступень. Поэтому рецептов три, интерфейс
один, а решений в каждом заходе ровно столько, сколько игрок может объяснить:

* **что делать** — рецепт, известный из настоящего источника;
* **из чего** — лоты ECON-1, свои или купленные здесь же по видимой цене;
* **чем заменить** — если нужного нет, замена работает, но платит собой;
* **насколько дерзко** — осторожно, обычно или на пределе;
* **сам или заказать** — руки дают понимание, заказ даёт вещь.

Исход решается **один раз**, при подтверждении плана, броском из потока
``mecultivate.crafting``. Перезагрузка, повторное открытие карточки и пропуск
показа его не меняют: бросок лежит в процессе, а не в интерфейсе.

Модуль чистый: ни Qt, ни presentation. Состояние принимается duck-typed — тот
же приём, что в ``situations.py``, ``breakthroughs.py`` и ``economy.py``.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from core.mecultivate import economy

RNG_STREAM = "mecultivate.crafting"
SCHEMA_VERSION = 1

MODE_SAFE = "safe"
MODE_STANDARD = "standard"
MODE_AMBITIOUS = "ambitious"
MODES = (MODE_SAFE, MODE_STANDARD, MODE_AMBITIOUS)

# Цель качества стоит сложности. Осторожная работа почти не срывается, но и
# потолок у неё низкий: на пределе делают не ради надёжности.
# Предел стоит дорого намеренно: иначе набитая рука делает выбор режима
# бессмысленным — всё выходит чисто, и решать становится нечего.
MODE_COMPLEXITY = {MODE_SAFE: 0.0, MODE_STANDARD: 0.10, MODE_AMBITIOUS: 0.35}
MODE_CEILING = {MODE_SAFE: 0.62, MODE_STANDARD: 0.80, MODE_AMBITIOUS: 0.98}
MODE_NAME = {MODE_SAFE: "осторожно", MODE_STANDARD: "как обычно",
             MODE_AMBITIOUS: "на пределе"}
MODE_LINE = {
    MODE_SAFE: "Не превзойдёшь, зато почти не испортишь.",
    MODE_STANDARD: "Обычная работа: и цена, и риск посередине.",
    MODE_AMBITIOUS: "Лучшее, что выйдет из этих рук — или ничего.",
}

# Полосы исхода. Между «вышло» и «пропало» есть две середины, и обе
# отличаются тем, что именно остаётся у героя на руках.
CLEAN = "clean"
FLAWED = "flawed"
SPOILED = "spoiled"          # сорвалось, часть сырья цела
LOST = "lost"                # сырьё ушло целиком

BAND_CLEAN = 0.18
BAND_FLAWED = 0.02
BAND_SPOILED = -0.16
OUTCOME_SPREAD = 0.30        # насколько бросок двигает край полосы

# Что герой умеет руками до всякого опыта и насколько быстро прибавляет.
BASE_CONTROL = 0.35
UNDERSTANDING_STEP = 0.06
UNDERSTANDING_CAP = 5
STATION_CONTROL = 0.18
SPECIALIST_CONTROL = 0.22
INPUT_QUALITY_WEIGHT = 0.10

# Прерывание. Половина сырья цела, остальное испорчено — это явный остаток,
# а не «ничего не случилось».
INTERRUPT_RETURN = 0.5

# Формы работы, которые открывает ступень. Каждая — новое правило, а не
# более сильная вещь: заказ на расстоянии и партия за один процесс.
FORM_HAND = "hand"
FORM_COMMISSION = "commission"
FORM_REMOTE = "remote"
FORM_BATCH = "batch"

REMOTE_STAGE = 1
REMOTE_PROOF = 2
BATCH_STAGE = 2
BATCH_PROOF = 3
BATCH_UNITS = 3
BATCH_DAY_FACTOR = 1.6       # партия дешевле по времени, но не по сырью

COMMISSION_TRUST = 12        # доверие, с которого мастер берётся за чужое дело
COMMISSION_FEE = 24          # припасов сверх сырья


@dataclass(frozen=True)
class Ingredient:
    """Одна составляющая. Замена — это правило, а не отсутствие правила."""

    resource_id: str
    units: int
    role: str
    substitute_name: str = ""
    substitute_note: str = ""
    substitute_days: int = 0
    substitute_complexity: float = 0.0

    @property
    def can_substitute(self) -> bool:
        return bool(self.substitute_name)


@dataclass(frozen=True)
class RecipeDefinition:
    definition_id: str
    name: str
    line: str
    knowledge_source: str
    knowledge_activity: str
    place_id: str
    station: str
    days: int
    inputs: tuple[Ingredient, ...]
    item_id: str
    item_name: str
    effect_note: str
    flaw_name: str
    flaw_note: str
    base_difficulty: float
    specialist_id: str = ""
    specialist_name: str = ""
    specialist_note: str = ""
    # Вещь, которую делают руками где угодно. Станция такой вещи не нужна —
    # она только помогает. Бинт не требует засолочных сараев.
    portable: bool = False
    # Боевое применение объявлено, но не подключено: до живого боевого gate
    # число боёв и противников не растёт.
    combat_contract: str = ""


RECIPES: tuple[RecipeDefinition, ...] = (
    RecipeDefinition(
        "mecu.craft.reed_salve", "Бинт с мазью",
        "Рыбий жир с золой на чистой полосе ткани.",
        knowledge_source="В Заводи это умеет каждый: спроси на причале.",
        knowledge_activity="talk_reed_bay",
        place_id="reed_bay", station="Засолочные сараи",
        days=8,
        inputs=(
            Ingredient(economy.SALT_FISH, 2, "жир",
                       substitute_name="", substitute_note=""),
            Ingredient(economy.HEMP_ROPE, 1, "ткань",
                       substitute_name="полоса тростника",
                       substitute_note="Тростник вместо ткани держит хуже: "
                                       "повязку придётся перевязывать.",
                       substitute_days=1, substitute_complexity=0.14),
        ),
        item_id="mecu.item.reed_salve", item_name="Бинт с мазью",
        effect_note="Закрывает рану быстрее и возвращает часть тела.",
        flaw_name="плохо держится",
        flaw_note="Повязка сползает: рана закрывается, но медленнее.",
        portable=True,
        # Бинт — простая вещь. Он должен получаться у любого, кто не спешит,
        # хоть у костра: станция здесь помогает, а не пропускает.
        base_difficulty=0.18,
        specialist_id="he_qiu", specialist_name="Хэ Цю",
        specialist_note="Она разбирает травы каждый день и знает, что с чем не смешивают.",
        combat_contract="Раненому в бою пригодится, но бой её пока не спрашивает.",
    ),
    RecipeDefinition(
        "mecu.craft.road_cordage", "Переправная снасть",
        "Канат, узел и плита-груз. Тем же способом держат паром на быстрой воде.",
        knowledge_source="Канатная повинность на Тихом Броде: там вяжут это каждый день.",
        knowledge_activity="ford_rope_duty",
        place_id="quiet_ford", station="Канатный настил",
        days=10,
        inputs=(
            Ingredient(economy.HEMP_ROPE, 2, "снасть"),
            Ingredient(economy.CUT_STONE, 1, "груз"),
        ),
        item_id="mecu.item.road_cordage", item_name="Переправная снасть",
        effect_note="Груз растягивается дольше, а переходы даются легче.",
        flaw_name="узел слабый",
        flaw_note="Узел приходится перевязывать: помощь короче обещанной.",
        base_difficulty=0.34,
        combat_contract="",
    ),
    RecipeDefinition(
        "mecu.craft.stone_seat", "Каменный помост",
        "Три плиты, стянутые пенькой. Настил, который не ходит под весом: "
        "на таком держат долгую нагрузку, не заваливаясь.",
        knowledge_source="Ритм клина в Каменоломне: там показывают, как класть плиту "
                         "без раствора.",
        knowledge_activity="quarry_wedge_rhythm",
        place_id="grey_quarry", station="Тёсаный ряд",
        days=12,
        inputs=(
            Ingredient(economy.CUT_STONE, 2, "плиты"),
            Ingredient(economy.HEMP_ROPE, 1, "стяжка"),
        ),
        item_id="mecu.item.stone_seat", item_name="Каменный помост",
        effect_note="Ровная опора под испытание: известный риск ступени ниже.",
        flaw_name="плита просела",
        flaw_note="Одна плита ходит под весом: помогает, но заметно меньше.",
        base_difficulty=0.38,
        specialist_id="sun_lei", specialist_name="Сунь Лэй",
        specialist_note="Он всю жизнь ставит тело под нагрузку и знает, где оно ломается.",
        combat_contract="",
    ),
)

_RECIPE_BY_ID = {row.definition_id: row for row in RECIPES}

# Насколько вещь помогает. Числа живут здесь, а не в состоянии: это контент.
SALVE_INJURY_DAYS = 34
SALVE_BODY = 5
CORDAGE_DAYS = 70
# Снасть удешевляет дорогу на четверть при полном качестве. Раньше это были
# «+6 дней на паёк» — прибавка к числу, которого больше нет.
CORDAGE_ROAD_RELIEF = 0.25
CORDAGE_SPEED = 0.05
SEAT_RISK_DROP = 0.16
FLAW_FACTOR = 0.5            # изъян режет пользу ровно вдвое


def recipe(recipe_id: str) -> RecipeDefinition | None:
    return _RECIPE_BY_ID.get(recipe_id)


def recipes_at(place_id: str) -> list[RecipeDefinition]:
    return [row for row in RECIPES if row.place_id == place_id]


def recipe_for_activity(activity_id: str) -> RecipeDefinition | None:
    return next((row for row in RECIPES if row.knowledge_activity == activity_id), None)


def recipe_for_item(item_id: str) -> RecipeDefinition | None:
    return next((row for row in RECIPES if row.item_id == item_id), None)


def cause_id(kind: str, key: str) -> str:
    return f"craft:{kind}:{key}"


@dataclass
class CraftedItem:
    """Готовая вещь. Она помнит, из чего и чьими руками сделана."""

    item_uid: str
    item_id: str
    recipe_id: str
    quality: float
    flawed: bool
    made_day: float
    station: str
    maker: str
    owner_id: str
    origin: list[dict] = field(default_factory=list)

    def snapshot(self) -> dict:
        return {
            "item_uid": self.item_uid,
            "item_id": self.item_id,
            "recipe_id": self.recipe_id,
            "quality": round(float(self.quality), 3),
            "flawed": bool(self.flawed),
            "made_day": round(float(self.made_day), 3),
            "station": self.station,
            "maker": self.maker,
            "owner_id": self.owner_id,
            "origin": [dict(row) for row in self.origin],
        }


@dataclass
class CraftProcess:
    """Начатая работа. Исход уже решён, но ещё не наступил."""

    recipe_id: str
    mode: str
    form: str
    days_done: float = 0.0
    days_needed: float = 0.0
    units: int = 1
    substituted: list[str] = field(default_factory=list)
    reservation_id: str = ""
    reserved: list[dict] = field(default_factory=list)
    origin: list[dict] = field(default_factory=list)
    roll: float = 0.0
    margin: float = 0.0
    maker: str = ""
    station_place_id: str = ""
    paid_supplies: int = 0

    @property
    def progress(self) -> float:
        if self.days_needed <= 0:
            return 1.0
        return max(0.0, min(1.0, self.days_done / self.days_needed))

    @property
    def personal(self) -> bool:
        return self.form in (FORM_HAND, FORM_BATCH)

    def snapshot(self) -> dict:
        return {
            "recipe_id": self.recipe_id,
            "mode": self.mode,
            "form": self.form,
            "days_done": round(float(self.days_done), 3),
            "days_needed": round(float(self.days_needed), 3),
            "units": int(self.units),
            "substituted": list(self.substituted),
            "reservation_id": self.reservation_id,
            "reserved": [dict(row) for row in self.reserved],
            "origin": [dict(row) for row in self.origin],
            "roll": round(float(self.roll), 6),
            "margin": round(float(self.margin), 6),
            "maker": self.maker,
            "station_place_id": self.station_place_id,
            "paid_supplies": int(self.paid_supplies),
        }


class CraftLedger:
    """Что заход знает и умеет в ремесле."""

    def __init__(self) -> None:
        self.known: set[str] = set()
        self.understanding: dict[str, int] = {}
        self.clean_counts: dict[str, int] = {}
        self.items: list[CraftedItem] = []
        self.process: CraftProcess | None = None
        self.serial = 0
        self.started = 0
        self.finished = 0
        self.flawed = 0
        self.spoiled = 0
        self.commissions = 0
        self.batches = 0
        self.interruptions = 0
        self.used = 0

    # ------------------------------------------------------------------ знание

    def learn(self, recipe_id: str) -> bool:
        if recipe_id in self.known or recipe(recipe_id) is None:
            return False
        self.known.add(recipe_id)
        return True

    def knows(self, recipe_id: str) -> bool:
        return recipe_id in self.known

    def level(self, recipe_id: str) -> int:
        return int(self.understanding.get(recipe_id, 0))

    def clean(self, recipe_id: str) -> int:
        return int(self.clean_counts.get(recipe_id, 0))

    # ------------------------------------------------------------------- вещи

    def add_item(self, definition: RecipeDefinition, quality: float, flawed: bool,
                 day: float, maker: str, origin: list[dict]) -> CraftedItem:
        self.serial += 1
        item = CraftedItem(
            item_uid=f"item:{definition.item_id}:{self.serial:04d}",
            item_id=definition.item_id,
            recipe_id=definition.definition_id,
            quality=round(float(quality), 3),
            flawed=bool(flawed),
            made_day=float(day),
            station=definition.station,
            maker=maker,
            owner_id="hero",
            origin=[dict(row) for row in origin],
        )
        self.items.append(item)
        return item

    def items_of(self, item_id: str) -> list[CraftedItem]:
        rows = [row for row in self.items if row.item_id == item_id]
        # Хорошее держат на потом: тратится сперва то, что похуже.
        rows.sort(key=lambda row: (row.flawed is False, row.quality))
        return rows

    def has_item(self, item_id: str) -> bool:
        return bool(self.items_of(item_id))

    def take_item(self, item_id: str) -> CraftedItem | None:
        rows = self.items_of(item_id)
        if not rows:
            return None
        item = rows[0]
        self.items.remove(item)
        self.used += 1
        return item

    # ----------------------------------------------------------------- снимок

    def snapshot(self) -> dict:
        return {
            "schemaVersion": SCHEMA_VERSION,
            "known": sorted(self.known),
            "understanding": {key: int(value)
                              for key, value in sorted(self.understanding.items())},
            "clean_counts": {key: int(value)
                             for key, value in sorted(self.clean_counts.items())},
            "items": [row.snapshot() for row in self.items],
            "process": None if self.process is None else self.process.snapshot(),
            "serial": self.serial,
            "telemetry": {
                "started": self.started, "finished": self.finished,
                "flawed": self.flawed, "spoiled": self.spoiled,
                "commissions": self.commissions, "batches": self.batches,
                "interruptions": self.interruptions, "used": self.used,
            },
        }


# ------------------------------------------------------------------- формулы

def control_of(definition: RecipeDefinition, *, understanding: int,
               at_station: bool, specialist: bool, input_quality: float) -> float:
    """Насколько работа под контролем. Складывается из того, что видно."""
    value = BASE_CONTROL
    value += UNDERSTANDING_STEP * min(UNDERSTANDING_CAP, max(0, understanding))
    if at_station:
        value += STATION_CONTROL
    if specialist:
        value += SPECIALIST_CONTROL
    value += INPUT_QUALITY_WEIGHT * max(0.0, min(1.0, input_quality))
    return value


def complexity_of(definition: RecipeDefinition, mode: str,
                  substituted: list[str]) -> float:
    value = definition.base_difficulty + MODE_COMPLEXITY.get(mode, 0.10)
    for resource_id in substituted:
        row = next((item for item in definition.inputs
                    if item.resource_id == resource_id), None)
        if row is not None:
            value += row.substitute_complexity
    return value


def band_of(margin: float, roll: float) -> str:
    """Полоса исхода. Бросок двигает край, но не отменяет подготовку."""
    shifted = margin + (roll - 0.5) * OUTCOME_SPREAD
    if shifted >= BAND_CLEAN:
        return CLEAN
    if shifted >= BAND_FLAWED:
        return FLAWED
    if shifted >= BAND_SPOILED:
        return SPOILED
    return LOST


def quality_of(margin: float, mode: str, roll: float) -> float:
    base = 0.42 + margin + (roll - 0.5) * 0.12
    return round(max(0.30, min(MODE_CEILING.get(mode, 0.80), base)), 3)


def risk_view(margin: float, mode: str) -> dict:
    """Что показывать до подтверждения: полосы, а не одно число."""
    def share(low: float, high: float) -> int:
        # Бросок равномерен, поэтому доля полосы — это доля отрезка.
        span = OUTCOME_SPREAD
        left = (low - margin) / span + 0.5
        right = (high - margin) / span + 0.5
        left = max(0.0, min(1.0, left))
        right = max(0.0, min(1.0, right))
        return int(round(max(0.0, right - left) * 100))

    # Запас (margin) наружу не отдаётся: игроку он ничего не говорит, а
    # показывать внутреннее число вместо полос — это отчёт, а не подготовка.
    return {
        "mode": mode,
        "modeName": MODE_NAME.get(mode, mode),
        "modeLine": MODE_LINE.get(mode, ""),
        "clean": share(BAND_CLEAN, 9.0),
        "flawed": share(BAND_FLAWED, BAND_CLEAN),
        "spoiled": share(BAND_SPOILED, BAND_FLAWED),
        "lost": share(-9.0, BAND_SPOILED),
    }


def remote_ready(stage_index: int, clean: int) -> bool:
    return stage_index >= REMOTE_STAGE and clean >= REMOTE_PROOF


def batch_ready(stage_index: int, clean: int) -> bool:
    return stage_index >= BATCH_STAGE and clean >= BATCH_PROOF
