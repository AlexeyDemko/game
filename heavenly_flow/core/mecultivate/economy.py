"""Маленькое живое хозяйство трёх мест: кто производит, кто ест, кто везёт.

Хозяйство здесь не симуляция уезда, а короткий замкнутый круг из уже
существующих мест. Смысл в том, чтобы у припасов появился источник: когда герой
получает долю за ночную ловлю, эта доля физически уходит из засолочных сараев
Заводи, а не появляется из воздуха. Если сараи пусты — доли не будет, и карточка
места скажет почему.

Круг замкнут намеренно:

    канат (город) → засолка (Заводь) → котёл каменоломни и рыбный ряд
    плитняк (Каменоломня) → городская стройка

Канат нужен Заводи, чтобы вязать снасти. Значит, перебои в городе через
несколько недель отзываются пустым прилавком в Заводи — и это единственная
петля, которую стоит держать в голове.

Правила, которые нельзя нарушать:

* количество сохраняется: единица либо лежит в лоте, либо съедена, либо у
  героя. Производство создаёт лот с объявленным производителем;
* запас не бывает отрицательным;
* резервирование не отдаёт занятое дважды;
* у каждого лота есть происхождение и записанная история передачи;
* случайность идёт только через поток ``mecultivate.economy``;
* хозяйство считается крупными дневными шагами: тик мира в четверть дня, а
  циклы производства — 9–12 дней. Ни один житель отдельно не моделируется.

Модуль чистый: ни Qt, ни presentation. Состояние принимается duck-typed — тот же
приём, что в ``situations.py`` и ``breakthroughs.py``.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from core.mecultivate import factions

RNG_STREAM = "mecultivate.economy"

SCHEMA_VERSION = 1

# Насколько дефицит двигает цену. Взято из проверенной формулы §10.7
# SYSTEMS_DESIGN: цена растёт быстрее, чем падает, и зажата с обеих сторон.
SCARCITY_WEIGHT = 0.55
SCARCITY_MIN = -0.5
SCARCITY_MAX = 2.0
PRICE_MIN_FACTOR = 0.4
PRICE_MAX_FACTOR = 4.0

# Отношение решает не только доступ, но и цену — то же решение, что у занятий.
TRUSTED_PRICE_FACTOR = 0.85
HOSTILE_PRICE_FACTOR = 1.0          # враждебные просто не продают

# Качество лота двигает цену слабее, чем дефицит: это надбавка, а не рынок.
QUALITY_WEIGHT = 0.4
QUALITY_MIN = 0.35
QUALITY_MAX = 0.95

# Сколько мер запаса герой получает за одно завершённое дело и сколько —
# за один цикл по подряду. Подряд платит меньше: он не стоит дней.
HAND_SHARE_UNITS = 2
TRUSTED_EXTRA_UNIT = 1
STANDING_ORDER_UNITS = 1
STANDING_ORDER_CAP = 6
# Подряд открывается только после первой пройденной ступени и только для той
# работы, которую герой уже доказал руками. Это новый способ обращаться с
# местом, а не надбавка к прежнему.
STANDING_ORDER_STAGE = 1
STANDING_ORDER_PROOF = 2

# Сколько мер одного запаса герой уносит на себе. Это не инвентарь, а телега
# на один рейс: больше — уже другая система.
CARRY_CAP = 6

# Сколько дней вперёд производитель считает нужным иметь запас.
RESTOCK_HORIZON_CYCLES = 2


@dataclass(frozen=True)
class ResourceDefinition:
    definition_id: str
    name: str
    unit: str            # одна: связка
    unit_few: str        # две-четыре: связки
    unit_many: str       # пять и больше: связок
    unit_acc: str        # за что платят: за связку
    summary: str
    base_value: int          # припасов за меру при нулевом дефиците
    supplies_per_unit: int   # во что мера превращается в руках героя
    shortage_note: str       # что говорят, когда пусто
    alternative: str         # чем заменить, пока пусто


RESOURCES: tuple[ResourceDefinition, ...] = (
    ResourceDefinition(
        "mecu.res.salt_fish", "Солёная рыба", "связка", "связки", "связок", "связку",
        "Заводь солит улов в сараях у верхней пристани. Этим кормятся артели "
        "на камне и рыбный ряд в городе.",
        base_value=9, supplies_per_unit=8,
        shortage_note="Сараи пусты: солить нечем и не из чего.",
        alternative="Ночная ловля даёт свежую рыбу сразу, но её нельзя отложить.",
    ),
    ResourceDefinition(
        "mecu.res.cut_stone", "Тёсаный плитняк", "плита", "плиты", "плит", "плиту",
        "Каменоломня ровняет плиты под городскую мостовую. Плита тяжела, "
        "поэтому уходит обозом и только в город.",
        base_value=12, supplies_per_unit=10,
        shortage_note="Тёсаный ряд пуст: всё, что вышло, увезли обозом.",
        alternative="Необтёсанный бут отдают дешевле, но за него платят меньше.",
    ),
    ResourceDefinition(
        "mecu.res.hemp_rope", "Пеньковый канат", "моток", "мотка", "мотков", "моток",
        "Канатный двор города вьёт пеньку. Без каната Заводь не вяжет снастей, "
        "а каменоломня не поднимает плиту.",
        base_value=7, supplies_per_unit=5,
        shortage_note="Канатный двор разобрали до последнего мотка.",
        alternative="Лыко держит меньше и рвётся на второй воде.",
    ),
)

_RESOURCE_BY_ID = {row.definition_id: row for row in RESOURCES}

SALT_FISH = "mecu.res.salt_fish"
CUT_STONE = "mecu.res.cut_stone"
HEMP_ROPE = "mecu.res.hemp_rope"

# Сезон — единственный внешний рычаг производства, и он уже виден игроку.
# Зимой Заводь почти не ловит, весной каменоломня тонет в грязи.
SEASON_FACTORS: dict[str, dict[str, float]] = {
    SALT_FISH: {"Весна": 1.1, "Лето": 1.0, "Осень": 1.2, "Зима": 0.4},
    CUT_STONE: {"Весна": 0.5, "Лето": 1.2, "Осень": 1.1, "Зима": 0.9},
    HEMP_ROPE: {"Весна": 1.0, "Лето": 1.0, "Осень": 1.0, "Зима": 1.0},
}


@dataclass(frozen=True)
class ProducerDefinition:
    definition_id: str
    name: str
    place_id: str
    resource_id: str
    owner_id: str            # id фракции или "" — городские мастерские
    owner_name: str
    capacity: int
    cycle_days: int
    start_stock: int
    # Сколько двор оставляет себе на руках. Обоз забирает только сверх этого:
    # место, пустое сразу после отправки, читается как закрытая лавка, а не
    # как работающее хозяйство.
    shelf: int = 0
    needs_id: str = ""       # что нужно, чтобы вообще работать
    needs_per_cycle: int = 0


PRODUCERS: tuple[ProducerDefinition, ...] = (
    ProducerDefinition(
        "mecu.prod.reed_salting", "Засолочные сараи", "reed_bay",
        SALT_FISH, "river_guild", "Речная артель",
        capacity=6, cycle_days=10, start_stock=8, shelf=4,
        needs_id=HEMP_ROPE, needs_per_cycle=1,
    ),
    ProducerDefinition(
        "mecu.prod.quarry_cutting", "Тёсаный ряд", "grey_quarry",
        CUT_STONE, "stone_company", "Каменное товарищество",
        capacity=5, cycle_days=12, start_stock=6, shelf=3,
    ),
    ProducerDefinition(
        "mecu.prod.city_ropewalk", "Канатный двор", "rivergate_city",
        HEMP_ROPE, "", "Городские мастерские",
        capacity=4, cycle_days=9, start_stock=5, shelf=3,
    ),
)

_PRODUCER_BY_ID = {row.definition_id: row for row in PRODUCERS}


@dataclass(frozen=True)
class ConsumerDefinition:
    definition_id: str
    name: str
    place_id: str
    resource_id: str
    per_cycle: int
    cycle_days: int


CONSUMERS: tuple[ConsumerDefinition, ...] = (
    ConsumerDefinition("mecu.cons.quarry_mess", "Артельный котёл", "grey_quarry",
                       SALT_FISH, per_cycle=3, cycle_days=10),
    ConsumerDefinition("mecu.cons.city_fishrow", "Рыбный ряд", "rivergate_city",
                       SALT_FISH, per_cycle=2, cycle_days=10),
    ConsumerDefinition("mecu.cons.city_paving", "Городская стройка", "rivergate_city",
                       CUT_STONE, per_cycle=4, cycle_days=12),
)


@dataclass(frozen=True)
class RouteDefinition:
    definition_id: str
    name: str
    resource_id: str
    from_place_id: str
    to_place_id: str
    per_trip: int
    cycle_days: int
    risk: float              # надбавка к цене на дальнем конце


ROUTES: tuple[RouteDefinition, ...] = (
    RouteDefinition("mecu.route.reed_downriver", "Лодки вниз по реке",
                    SALT_FISH, "reed_bay", "rivergate_city",
                    per_trip=4, cycle_days=10, risk=0.05),
    RouteDefinition("mecu.route.quarry_convoy", "Обоз с плитняком",
                    CUT_STONE, "grey_quarry", "rivergate_city",
                    per_trip=4, cycle_days=12, risk=0.08),
    RouteDefinition("mecu.route.reed_to_quarry", "Возы с солёной рыбой",
                    SALT_FISH, "reed_bay", "grey_quarry",
                    per_trip=3, cycle_days=10, risk=0.06),
    RouteDefinition("mecu.route.rope_upriver", "Развоз каната",
                    HEMP_ROPE, "rivergate_city", "reed_bay",
                    per_trip=2, cycle_days=9, risk=0.05),
)

# Какое дело платит долей настоящего запаса. Ровно одно: доказательство того,
# что награда бывает не из воздуха, не требует переписывать все сорок восемь.
ACTIVITY_SHARE: dict[str, str] = {
    "reed_night_catch": "mecu.prod.reed_salting",
}

# Что можно купить и где. Канат ничей, поэтому он и продаётся: у него нет
# группы, которая решала бы, кому отказать.
MARKET_PLACES: dict[str, tuple[str, ...]] = {
    "rivergate_city": (HEMP_ROPE, SALT_FISH),
    "reed_bay": (SALT_FISH,),
    "grey_quarry": (CUT_STONE,),
}


def unit_word(row: ResourceDefinition, count: int) -> str:
    """Форма меры по числу. Русский счёт — часть текста, а не украшение."""
    count = abs(int(count))
    if count % 10 == 1 and count % 100 != 11:
        return row.unit
    if count % 10 in (2, 3, 4) and count % 100 not in (12, 13, 14):
        return row.unit_few
    return row.unit_many


def resource(resource_id: str) -> ResourceDefinition | None:
    return _RESOURCE_BY_ID.get(resource_id)


def producer(producer_id: str) -> ProducerDefinition | None:
    return _PRODUCER_BY_ID.get(producer_id)


def producers_at(place_id: str) -> list[ProducerDefinition]:
    return [row for row in PRODUCERS if row.place_id == place_id]


def routes_into(place_id: str) -> list[RouteDefinition]:
    return [row for row in ROUTES if row.to_place_id == place_id]


def cause_id(kind: str, key: str) -> str:
    """Причина в экономике записывается так же, как во фракциях."""
    return f"economy:{kind}:{key}"


@dataclass
class StockLot:
    """Одна партия. Всё, что о ней можно спросить, лежит в полях.

    Лот не сливается с соседним автоматически: партия хорошей осенней рыбы и
    партия зимней — разные вещи, и цена у них разная.
    """

    lot_id: str
    resource_id: str
    quantity: int
    quality: float
    origin_place_id: str
    producer_id: str
    owner_id: str
    created_day: float
    reservations: dict[str, int] = field(default_factory=dict)
    history: list[dict] = field(default_factory=list)

    @property
    def reserved(self) -> int:
        return sum(max(0, int(value)) for value in self.reservations.values())

    @property
    def free(self) -> int:
        return max(0, int(self.quantity) - self.reserved)

    def record(self, kind: str, day: float, quantity: int,
               owner_id: str, note: str = "") -> None:
        self.history.append({
            "kind": kind, "day": round(float(day), 2),
            "quantity": int(quantity), "owner": owner_id, "note": note,
        })

    def snapshot(self) -> dict:
        return {
            "lot_id": self.lot_id,
            "resource_id": self.resource_id,
            "quantity": int(self.quantity),
            "quality": round(float(self.quality), 3),
            "origin_place_id": self.origin_place_id,
            "producer_id": self.producer_id,
            "owner_id": self.owner_id,
            "created_day": round(float(self.created_day), 3),
            "reservations": {key: int(value) for key, value in sorted(self.reservations.items())},
            "history": [dict(row) for row in self.history],
        }


@dataclass
class StandingOrder:
    """Подряд: доказанная простая работа, отданная на сторону.

    Подряд не быстрее ручной работы и не выгоднее её за одну меру. Он другой:
    он не стоит дней. За это герой получает меньше и только то, что осталось
    после собственных едоков производителя.
    """

    producer_id: str
    units_per_cycle: int
    accrued: int = 0
    placed_day: float = 0.0
    last_cycle_day: float = 0.0

    @property
    def reservation_id(self) -> str:
        return f"order:{self.producer_id}"

    def snapshot(self) -> dict:
        return {
            "producer_id": self.producer_id,
            "units_per_cycle": int(self.units_per_cycle),
            "accrued": int(self.accrued),
            "placed_day": round(float(self.placed_day), 3),
            "last_cycle_day": round(float(self.last_cycle_day), 3),
        }


class EconomyLedger:
    """Все лоты, сроки и подряды одного захода."""

    def __init__(self) -> None:
        self.lots: list[StockLot] = []
        self.serial = 0
        self.next_production: dict[str, float] = {}
        self.next_consumption: dict[str, float] = {}
        self.next_shipment: dict[str, float] = {}
        self.order: StandingOrder | None = None
        self.shortage_days: dict[str, float] = {}
        self.produced_units = 0
        self.start_units = 0
        self.shipped_units = 0
        self.retired_lots = 0
        self.shortages = 0
        self.recoveries = 0
        # Куда девается мера, когда она уходит из лота. Без явного разделения
        # стоков сохранение количества нечем проверить: пропажу видно только
        # тогда, когда известно, кто именно съел.
        self.sinks: dict[str, int] = {"consumer": 0, "input": 0, "hero": 0,
                                     "craft": 0, "spoiled": 0}

    # ------------------------------------------------------------------ старт

    def initialize(self, day: float = 0.0) -> None:
        """Мир начинается не с нуля: сараи и дворы уже работали до героя."""
        self.lots.clear()
        self.serial = 0
        for definition in PRODUCERS:
            if definition.start_stock > 0:
                self._create_lot(definition, definition.start_stock, 0.62, day,
                                 note="работали до прихода героя")
                self.start_units += definition.start_stock
            self.next_production[definition.definition_id] = day + definition.cycle_days
        for definition in CONSUMERS:
            self.next_consumption[definition.definition_id] = day + definition.cycle_days
        for definition in ROUTES:
            self.next_shipment[definition.definition_id] = day + definition.cycle_days

    # ------------------------------------------------------------------ лоты

    def _create_lot(self, definition: ProducerDefinition, quantity: int,
                    quality: float, day: float, note: str = "") -> StockLot:
        self.serial += 1
        lot = StockLot(
            lot_id=f"lot:{definition.resource_id}:{self.serial:04d}",
            resource_id=definition.resource_id,
            quantity=int(quantity),
            quality=round(float(quality), 3),
            origin_place_id=definition.place_id,
            producer_id=definition.definition_id,
            owner_id=definition.owner_id or f"town:{definition.place_id}",
            created_day=float(day),
        )
        lot.record("produced", day, quantity, lot.owner_id, note or definition.name)
        self.lots.append(lot)
        return lot

    def lots_of(self, resource_id: str, place_id: str = "") -> list[StockLot]:
        rows = [row for row in self.lots
                if row.resource_id == resource_id and row.quantity > 0]
        if place_id:
            rows = [row for row in rows if row.origin_place_id == place_id]
        # Старое уходит первым: иначе хорошая партия лежит вечно, а рядом гниёт
        # плохая, и дефицит выглядит как чужая ошибка.
        rows.sort(key=lambda row: (row.created_day, row.lot_id))
        return rows

    def stock_at(self, place_id: str, resource_id: str) -> tuple[int, int]:
        """Сколько лежит в этом месте: свободно и занято."""
        free = reserved = 0
        for lot in self.lots_of(resource_id, place_id):
            free += lot.free
            reserved += lot.reserved
        return free, reserved

    def total_quantity(self, resource_id: str) -> int:
        return sum(int(row.quantity) for row in self.lots
                   if row.resource_id == resource_id)

    def free_quantity(self, resource_id: str) -> int:
        return sum(row.free for row in self.lots if row.resource_id == resource_id)

    # ---------------------------------------------------------- резервирование

    def reserve(self, resource_id: str, place_id: str, quantity: int,
                reservation_id: str) -> int:
        """Занять запас. Возвращает, сколько удалось занять на самом деле."""
        left = max(0, int(quantity))
        taken = 0
        for lot in self.lots_of(resource_id, place_id):
            if left <= 0:
                break
            share = min(lot.free, left)
            if share <= 0:
                continue
            lot.reservations[reservation_id] = lot.reservations.get(reservation_id, 0) + share
            left -= share
            taken += share
        return taken

    def reserved_quantity(self, reservation_id: str) -> int:
        return sum(int(row.reservations.get(reservation_id, 0)) for row in self.lots)

    def release(self, reservation_id: str) -> int:
        released = 0
        for lot in self.lots:
            released += int(lot.reservations.pop(reservation_id, 0))
        return released

    def claim(self, reservation_id: str, owner_id: str, day: float,
              quantity: int | None = None, sink: str = "hero") -> int:
        """Забрать занятое. Количество уходит из лота: это перенос, не копия."""
        left = self.reserved_quantity(reservation_id) if quantity is None else max(0, int(quantity))
        taken = 0
        for lot in self.lots:
            if left <= 0:
                break
            held = int(lot.reservations.get(reservation_id, 0))
            if held <= 0:
                continue
            share = min(held, left, lot.quantity)
            if share <= 0:
                continue
            lot.reservations[reservation_id] = held - share
            if lot.reservations[reservation_id] <= 0:
                del lot.reservations[reservation_id]
            lot.quantity -= share
            lot.record("transferred", day, share, owner_id, reservation_id)
            left -= share
            taken += share
        if taken:
            # Забранное уходит из мира: в припасы по подряду или в вещь по
            # рецепту. Сток называется явно, иначе баланс не с чем сверить.
            self.sinks[sink] = self.sinks.get(sink, 0) + taken
        return taken

    def carry(self, resource_id: str, quantity: int, quality: float,
              from_place_id: str, producer_id: str, day: float) -> StockLot:
        """Купленное переходит герою и едет с ним. Владелец меняется, мера — нет."""
        self.serial += 1
        lot = StockLot(
            lot_id=f"lot:{resource_id}:{self.serial:04d}",
            resource_id=resource_id,
            quantity=int(quantity),
            quality=round(float(quality), 3),
            origin_place_id="hero",
            producer_id=producer_id,
            owner_id="hero",
            created_day=float(day),
        )
        lot.record("bought", day, quantity, "hero", f"куплено в {from_place_id}")
        self.lots.append(lot)
        return lot

    def hand_over(self, resource_id: str, quantity: int, place_id: str,
                  target: ProducerDefinition, day: float) -> int:
        """Отдать привезённое на месте. Тот же лот, новый владелец и новое место."""
        left = max(0, int(quantity))
        moved = 0
        owner = target.owner_id or f"town:{target.place_id}"
        for lot in self.lots_of(resource_id, "hero"):
            if left <= 0:
                break
            share = min(lot.free, left)
            if share <= 0:
                continue
            lot.quantity -= share
            lot.record("handed_over", day, share, owner, target.definition_id)
            self.serial += 1
            arrived = StockLot(
                lot_id=f"lot:{resource_id}:{self.serial:04d}",
                resource_id=resource_id,
                quantity=share,
                quality=lot.quality,
                origin_place_id=place_id,
                producer_id=lot.producer_id,
                owner_id=owner,
                created_day=float(day),
            )
            arrived.record("received", day, share, owner, "привёз герой")
            self.lots.append(arrived)
            left -= share
            moved += share
        return moved

    def take_free(self, resource_id: str, place_id: str, quantity: int,
                  owner_id: str, day: float, note: str,
                  sink: str = "hero") -> tuple[int, float]:
        """Взять свободный запас напрямую. Возвращает меры и среднее качество."""
        left = max(0, int(quantity))
        taken = 0
        weighted = 0.0
        for lot in self.lots_of(resource_id, place_id):
            if left <= 0:
                break
            share = min(lot.free, left)
            if share <= 0:
                continue
            lot.quantity -= share
            lot.record("transferred", day, share, owner_id, note)
            weighted += lot.quality * share
            left -= share
            taken += share
        if taken and sink:
            self.sinks[sink] = self.sinks.get(sink, 0) + taken
        quality = (weighted / taken) if taken else 0.0
        return taken, quality

    # ------------------------------------------------------------- дневной тик

    def advance_day(self, day: float, season: str, rng) -> list[dict]:
        """Один крупный шаг. Вызывается на смене целого дня, не каждый тик."""
        events: list[dict] = []
        self._produce(day, season, rng, events)
        self._ship(day, events)
        self._consume(day, events)
        self._accrue_order(day, events)
        self._retire_empty()
        return events

    def _retire_empty(self) -> None:
        alive = [row for row in self.lots if row.quantity > 0 or row.reserved > 0]
        self.retired_lots += len(self.lots) - len(alive)
        self.lots = alive

    def balance(self) -> dict:
        """Сколько мер вошло в мир и куда они делись. Должно сходиться всегда."""
        held = sum(int(row.quantity) for row in self.lots)
        spent = sum(int(value) for value in self.sinks.values())
        return {
            "produced": self.produced_units,
            "start": self.start_units,
            "held": held,
            "spent": spent,
            "sinks": dict(self.sinks),
            "balanced": self.produced_units + self.start_units == held + spent,
        }

    def _produce(self, day: float, season: str, rng, events: list[dict]) -> None:
        for definition in PRODUCERS:
            due = self.next_production.get(definition.definition_id)
            if due is None or day < due:
                continue
            self.next_production[definition.definition_id] = day + definition.cycle_days
            season_factor = SEASON_FACTORS[definition.resource_id].get(season, 1.0)
            have, reserved = self.stock_at(definition.place_id, definition.resource_id)
            room = max(0, self.desired_stock(definition) + reserved - have)
            if room <= 0:
                events.append({"kind": "full", "producer": definition.definition_id,
                               "resource": definition.resource_id})
                continue
            availability = 1.0
            if definition.needs_id and definition.needs_per_cycle:
                free, _ = self.stock_at(definition.place_id, definition.needs_id)
                if free < definition.needs_per_cycle:
                    availability = 0.0
                else:
                    self.take_free(definition.needs_id, definition.place_id,
                                   definition.needs_per_cycle,
                                   definition.owner_id or f"town:{definition.place_id}",
                                   day, f"расход на {definition.name.lower()}",
                                   sink="input")
            output = min(room, int(round(definition.capacity * season_factor * availability)))
            if output <= 0:
                events.append({"kind": "idle", "producer": definition.definition_id,
                               "resource": definition.resource_id,
                               "reason": "no_input" if availability == 0.0 else "season"})
                continue
            quality = _clamp(rng.uniform(QUALITY_MIN, QUALITY_MAX)
                             + (season_factor - 1.0) * 0.1, QUALITY_MIN, QUALITY_MAX)
            self._create_lot(definition, output, quality, day)
            self.produced_units += output
            events.append({"kind": "produced", "producer": definition.definition_id,
                           "resource": definition.resource_id, "quantity": output})

    def _ship(self, day: float, events: list[dict]) -> None:
        for definition in ROUTES:
            due = self.next_shipment.get(definition.definition_id)
            if due is None or day < due:
                continue
            self.next_shipment[definition.definition_id] = day + definition.cycle_days
            room = self.route_room(definition)
            if room <= 0:
                events.append({"kind": "no_room", "route": definition.definition_id,
                               "resource": definition.resource_id})
                continue
            shelf = sum(row.shelf for row in PRODUCERS
                        if row.place_id == definition.from_place_id
                        and row.resource_id == definition.resource_id)
            spare = max(0, self.stock_at(definition.from_place_id,
                                         definition.resource_id)[0] - shelf)
            if spare <= 0:
                events.append({"kind": "nothing_spare", "route": definition.definition_id,
                               "resource": definition.resource_id})
                continue
            source = self.lots_of(definition.resource_id, definition.from_place_id)
            left = min(definition.per_trip, room, spare)
            moved = 0
            for lot in source:
                if left <= 0:
                    break
                share = min(lot.free, left)
                if share <= 0:
                    continue
                lot.quantity -= share
                lot.record("shipped", day, share, lot.owner_id, definition.name)
                self.serial += 1
                arrived = StockLot(
                    lot_id=f"lot:{definition.resource_id}:{self.serial:04d}",
                    resource_id=definition.resource_id,
                    quantity=share,
                    quality=lot.quality,
                    origin_place_id=definition.to_place_id,
                    producer_id=lot.producer_id,
                    owner_id=lot.owner_id,
                    created_day=float(day),
                )
                arrived.record("arrived", day, share, lot.owner_id,
                               f"{definition.name}: из {definition.from_place_id}")
                self.lots.append(arrived)
                left -= share
                moved += share
            if moved:
                self.shipped_units += moved
                events.append({"kind": "shipped", "route": definition.definition_id,
                               "resource": definition.resource_id, "quantity": moved})

    def _consume(self, day: float, events: list[dict]) -> None:
        for definition in CONSUMERS:
            due = self.next_consumption.get(definition.definition_id)
            if due is None or day < due:
                continue
            self.next_consumption[definition.definition_id] = day + definition.cycle_days
            taken, _ = self.take_free(definition.resource_id, definition.place_id,
                                      definition.per_cycle, definition.definition_id,
                                      day, f"съедено: {definition.name.lower()}",
                                      sink="consumer")
            key = definition.definition_id
            was_short = key in self.shortage_days
            if taken < definition.per_cycle:
                if not was_short:
                    self.shortage_days[key] = day
                    self.shortages += 1
                    events.append({"kind": "shortage", "consumer": key,
                                   "place": definition.place_id,
                                   "resource": definition.resource_id,
                                   "short": definition.per_cycle - taken})
                else:
                    events.append({"kind": "hungry", "consumer": key,
                                   "place": definition.place_id,
                                   "resource": definition.resource_id,
                                   "short": definition.per_cycle - taken})
            elif was_short:
                since = self.shortage_days.pop(key)
                self.recoveries += 1
                events.append({"kind": "recovered", "consumer": key,
                               "place": definition.place_id,
                               "resource": definition.resource_id,
                               "days": round(day - since, 1)})

    def _accrue_order(self, day: float, events: list[dict]) -> None:
        order = self.order
        if order is None:
            return
        definition = producer(order.producer_id)
        if definition is None:
            return
        if day < order.last_cycle_day + definition.cycle_days:
            return
        order.last_cycle_day = day
        if order.accrued >= STANDING_ORDER_CAP:
            events.append({"kind": "order_full", "producer": order.producer_id})
            return
        want = min(order.units_per_cycle, STANDING_ORDER_CAP - order.accrued)
        taken = self.reserve(definition.resource_id, definition.place_id,
                             want, order.reservation_id)
        if taken:
            order.accrued += taken
            events.append({"kind": "order_set_aside", "producer": order.producer_id,
                           "quantity": taken})
        else:
            events.append({"kind": "order_empty", "producer": order.producer_id})

    def in_shortage(self, key: str) -> bool:
        return key in self.shortage_days

    def place_in_shortage(self, place_id: str) -> list[str]:
        """Какие ресурсы здесь сейчас не сходятся. Это и видит карточка места."""
        rows = []
        for definition in CONSUMERS:
            if definition.place_id != place_id:
                continue
            if definition.definition_id in self.shortage_days:
                rows.append(definition.resource_id)
        return rows

    # ------------------------------------------------------------------- цена

    def place_demand(self, place_id: str, resource_id: str) -> int:
        """Сколько мер это место съедает за цикл — своими едоками и работой."""
        demand = sum(row.per_cycle for row in CONSUMERS
                     if row.resource_id == resource_id and row.place_id == place_id)
        demand += sum(row.needs_per_cycle for row in PRODUCERS
                      if row.needs_id == resource_id and row.place_id == place_id)
        return demand

    def desired_stock(self, definition: ProducerDefinition) -> int:
        """Запас держат под свой спрос и под то, что увозят. Не больше.

        Чужие едоки на другом конце уезда сюда не считаются: их кормит
        маршрут, и это его дело, а не повод копить вдвое.
        """
        demand = self.place_demand(definition.place_id, definition.resource_id)
        demand += sum(row.per_trip for row in ROUTES
                      if row.resource_id == definition.resource_id
                      and row.from_place_id == definition.place_id)
        return max(1, demand * RESTOCK_HORIZON_CYCLES + definition.shelf)

    def route_room(self, definition: RouteDefinition) -> int:
        """Сколько ещё примет дальний конец. В полный двор камень не возят."""
        free, reserved = self.stock_at(definition.to_place_id, definition.resource_id)
        want = self.place_demand(definition.to_place_id,
                                 definition.resource_id) * RESTOCK_HORIZON_CYCLES
        return max(0, want + reserved - free)

    def scarcity(self, definition: ProducerDefinition) -> float:
        free, reserved = self.stock_at(definition.place_id, definition.resource_id)
        desired = self.desired_stock(definition) + reserved
        return _clamp((desired - free) / float(desired), SCARCITY_MIN, SCARCITY_MAX)

    def average_quality(self, resource_id: str, place_id: str) -> float:
        rows = self.lots_of(resource_id, place_id)
        total = sum(row.quantity for row in rows)
        if not total:
            return 0.0
        return sum(row.quality * row.quantity for row in rows) / float(total)

    # ------------------------------------------------------------------ снимок

    def snapshot(self) -> dict:
        return {
            "schemaVersion": SCHEMA_VERSION,
            "serial": self.serial,
            "lots": [row.snapshot() for row in self.lots],
            "next_production": {key: round(value, 3)
                                for key, value in sorted(self.next_production.items())},
            "next_consumption": {key: round(value, 3)
                                 for key, value in sorted(self.next_consumption.items())},
            "next_shipment": {key: round(value, 3)
                              for key, value in sorted(self.next_shipment.items())},
            "order": None if self.order is None else self.order.snapshot(),
            "shortage_days": {key: round(value, 3)
                              for key, value in sorted(self.shortage_days.items())},
            "telemetry": {
                "produced": self.produced_units,
                "start": self.start_units,
                "shipped": self.shipped_units,
                "retired": self.retired_lots,
                "shortages": self.shortages,
                "recoveries": self.recoveries,
                "sinks": dict(self.sinks),
            },
        }


def _clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, float(value)))


def standing_price_factor(standing: int) -> float:
    """Своим дешевле. Враждебным не продают вовсе — это решает вызывающий."""
    return TRUSTED_PRICE_FACTOR if standing >= factions.TRUSTED else 1.0


def quote(ledger: EconomyLedger, definition: ProducerDefinition,
          place_id: str, standing: int) -> dict:
    """Цена одной меры и все причины, по которым она такая.

    Причины возвращаются списком, потому что в карточке места игрок должен
    видеть не число, а из чего оно сложилось.
    """
    row = resource(definition.resource_id)
    scarcity = ledger.scarcity(definition)
    quality = ledger.average_quality(definition.resource_id, place_id)
    risk = 0.0
    reasons: list[dict] = []

    if place_id != definition.place_id:
        for route in routes_into(place_id):
            if route.resource_id == definition.resource_id:
                risk = route.risk
                reasons.append({"key": "route", "text": "дальняя дорога",
                                "delta": round(risk * 100)})
                break

    factor = 1.0 + SCARCITY_WEIGHT * scarcity + risk
    if scarcity > 0.05:
        reasons.append({"key": "scarcity", "text": "мало осталось",
                        "delta": round(SCARCITY_WEIGHT * scarcity * 100)})
    elif scarcity < -0.05:
        reasons.append({"key": "surplus", "text": "лежит без спроса",
                        "delta": round(SCARCITY_WEIGHT * scarcity * 100)})

    if quality:
        bonus = (quality - 0.5) * QUALITY_WEIGHT
        factor += bonus
        if abs(bonus) > 0.02:
            reasons.append({"key": "quality",
                            "text": "товар хороший" if bonus > 0 else "товар так себе",
                            "delta": round(bonus * 100)})

    standing_factor = standing_price_factor(standing)
    if standing_factor != 1.0:
        reasons.append({"key": "standing", "text": "тебя считают своим",
                        "delta": round((standing_factor - 1.0) * 100)})

    factor = _clamp(factor * standing_factor, PRICE_MIN_FACTOR, PRICE_MAX_FACTOR)
    price = max(1, int(round(row.base_value * factor)))
    return {
        "resourceId": definition.resource_id,
        "price": price,
        "basePrice": row.base_value,
        "scarcity": round(scarcity, 3),
        "quality": round(quality, 3),
        "reasons": reasons,
    }
