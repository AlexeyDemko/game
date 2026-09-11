"""Three resource loops: dantian, bones, blood.

The point of B2b is that a vessel changes *what the player does*, not how big a
number grows.  Each loop below produces power from a different activity, and the
three cannot be played the same way:

* **Даньтянь** производит только во время культивации в месте силы. Ци хранится
  и тратится осознанно, поэтому игра за даньтянь — это возвращаться к местам и
  сидеть в них подолгу.
* **Кости** производят от нагрузки: бездорожье и зажившие раны. Дорога не даёт
  ничего. Игра за кости — идти трудным путём и принимать удары.
* **Кровь** не производит пассивно вообще. Жар зажигается разом из припасов и
  здоровья и держится считанные дни, поэтому игра за кровь — копить не силу, а
  припасы, и тратить жар в тот же переход.

Loops never touch game state directly: they read a ``LoopContext`` and return a
``LoopEffect``.  That keeps the rules testable without a world and makes the
call site the only place where days, тело and припасы actually change.
"""

from __future__ import annotations

from dataclasses import dataclass, field

# --- даньтянь -------------------------------------------------------------
QI_PER_CULTIVATION_DAY = 2.0
QI_CAPACITY = 100.0
QI_CHANNEL_COST = 20.0
QI_CHANNEL_DAYS = 15.0
QI_COMBAT_COST = 20.0
QI_COMBAT_ATTACK = 18
QI_COMBAT_DEFENSE = 10

# --- кости ----------------------------------------------------------------
TEMPERING_PER_OFFROAD_DAY = 1.0
TEMPERING_PER_SCAR = 3.0
SCAR_HP = 8
TEMPERING_HP = 6

# --- кровь ----------------------------------------------------------------
STOKE_SUPPLIES = 12
STOKE_BODY = 5
STOKE_HEAT = 30.0
HEAT_WINDOW_DAYS = 5
HEAT_TRAVEL_COST = 4.0
HEAT_TRAVEL_SPEED = 1.5

# A stage limits preparation, not the number of days the player is allowed to
# walk.  Values describe three different budgets with comparable horizons:
# stored Qi, permanent body training and one short blood window.
PREPARATION_LIMITS = {
    0: {"dantian": 60.0, "bones": 40.0, "blood": 30.0},
    1: {"dantian": 100.0, "bones": 70.0, "blood": 40.0},
    2: {"dantian": 140.0, "bones": 100.0, "blood": 50.0},
    3: {"dantian": 180.0, "bones": 130.0, "blood": 60.0},
}


def preparation_limit(vessel_id: str, stage_index: int) -> float:
    """Maximum useful preparation at the current completed stage."""
    row = PREPARATION_LIMITS[max(0, min(3, int(stage_index)))]
    return float(row.get(vessel_id, 0.0))


@dataclass(frozen=True)
class LoopContext:
    """Everything a loop is allowed to know about the current day."""

    terrain: str = "road"
    moving: bool = False
    activity_kind: str = ""
    at_power_site: bool = False
    injured: bool = False
    supplies: int = 0
    body: int = 100
    stage_index: int = 0


@dataclass
class LoopEffect:
    """Everything a loop may ask the world to change."""

    body_delta: int = 0
    supplies_delta: int = 0
    speed_factor: float = 1.0
    notes: list[str] = field(default_factory=list)

    def merge(self, other: "LoopEffect") -> "LoopEffect":
        return LoopEffect(
            self.body_delta + other.body_delta,
            self.supplies_delta + other.supplies_delta,
            self.speed_factor * other.speed_factor,
            self.notes + other.notes,
        )


class VesselLoop:
    """Common shape. ``stored`` means a different thing in every subclass."""

    definition_id = ""
    resource_name = ""

    def __init__(self) -> None:
        self.stored = 0.0
        self.scars = 0
        # Дни считаются дробно: тик равен четверти дня, и int() съедал бы всё.
        self.produced_days = 0.0
        # Понятые техники меняют правило цикла, а не множитель к нему.
        self.techniques: frozenset[str] = frozenset()

    # ------------------------------------------------------------- ежедневно

    def advance(self, context: LoopContext, days: float) -> LoopEffect:
        return LoopEffect()

    def on_wound_healed(self, stage_index: int = 0) -> LoopEffect:
        del stage_index
        return LoopEffect()

    # ---------------------------------------------------------------- бой

    def combat_bonus(self, stage_index: int = 0) -> dict:
        del stage_index
        return {}

    def spend_for_combat(self, required_resource: float = 0.0) -> tuple[float, str]:
        """Возвращает потраченный ресурс и строку для журнала."""
        del required_resource
        return 0.0, ""

    # -------------------------------------------------------------- чтение

    def view(self) -> dict:
        return {
            "vesselId": self.definition_id,
            "resource": self.resource_name,
            "techniques": sorted(self.techniques),
            "stored": int(self.stored),
            "scars": int(self.scars),
            "producedDays": int(self.produced_days),
            "ready": self.stored > 0,
            "capacity": int(preparation_limit(self.definition_id, 0)),
        }

    def snapshot(self) -> dict:
        return {"vessel": self.definition_id, "stored": round(self.stored, 3),
                "scars": self.scars, "produced_days": self.produced_days}


class DantianLoop(VesselLoop):
    """Копит устойчивую Ци — но только там, где её есть откуда брать."""

    definition_id = "dantian"
    resource_name = "Ци"

    def __init__(self) -> None:
        super().__init__()
        self._warned_full = False

    def advance(self, context: LoopContext, days: float) -> LoopEffect:
        cultivating = context.activity_kind == "cultivation"
        # «Тихая заводь»: достаточно не уходить из места силы.
        if "still_pool" in self.techniques and context.at_power_site and not context.moving:
            cultivating = True
        if not cultivating or not context.at_power_site:
            return LoopEffect()
        capacity = preparation_limit(self.definition_id, context.stage_index)
        if self.stored >= capacity:
            if self._warned_full:
                return LoopEffect()
            self._warned_full = True
            return LoopEffect(notes=["Даньтянь заполнен. Дальнейшая практика здесь не увеличит запас Ци."])
        before = self.stored
        self.stored = min(capacity, self.stored + QI_PER_CULTIVATION_DAY * days)
        self.produced_days += days
        notes = []
        if before < capacity <= self.stored:
            notes.append(f"Даньтянь достиг предельного запаса в {int(capacity)} единиц Ци.")
        return LoopEffect(notes=notes)

    def channel(self) -> tuple[float, str]:
        """Пустить Ци в работу: занятие идёт быстрее, запас тает."""
        if self.stored < QI_CHANNEL_COST:
            return 0.0, ""
        self.stored -= QI_CHANNEL_COST
        self._warned_full = False
        return QI_CHANNEL_DAYS, (
            f"Потрачено {int(QI_CHANNEL_COST)} единиц Ци: занятие продвинулось на {int(QI_CHANNEL_DAYS)} дней.")

    def combat_bonus(self, stage_index: int = 0) -> dict:
        del stage_index
        if self.stored < QI_COMBAT_COST:
            return {}
        return {"attack": QI_COMBAT_ATTACK, "defense": QI_COMBAT_DEFENSE}

    def spend_for_combat(self, required_resource: float = 0.0) -> tuple[float, str]:
        base_cost = QI_COMBAT_COST / 2 if "thread_of_qi" in self.techniques else QI_COMBAT_COST
        cost = max(base_cost, float(required_resource))
        if self.stored < cost:
            return 0.0, "Для усиления боя не хватило Ци; герой сражался без запаса даньтяня."
        self.stored -= cost
        note = f"На бой потрачено {int(cost)} единиц Ци."
        if cost < QI_COMBAT_COST:
            note = f"«Нить Ци» снизила расход в бою до {int(cost)} единиц Ци."
        elif cost > base_cost:
            note = (f"На бой выделено {int(cost)} единиц Ци: "
                    "запас увеличен для выбранной связки.")
        return cost, note


class BonesLoop(VesselLoop):
    """Производит от нагрузки: бездорожье и зажившие раны. Дорога не растит."""

    definition_id = "bones"
    resource_name = "закалка"

    def advance(self, context: LoopContext, days: float) -> LoopEffect:
        if context.terrain == "road":
            return LoopEffect()
        # «Долгий переход»: трудная земля закаляет и на стоянке.
        if not context.moving and "long_march" not in self.techniques:
            return LoopEffect()
        capacity = preparation_limit(self.definition_id, context.stage_index)
        self.stored = min(capacity, self.stored + TEMPERING_PER_OFFROAD_DAY * days)
        self.produced_days += days
        return LoopEffect()

    def on_wound_healed(self, stage_index: int = 0) -> LoopEffect:
        self.scars += 1
        capacity = preparation_limit(self.definition_id, stage_index)
        self.stored = min(capacity, self.stored + TEMPERING_PER_SCAR)
        return LoopEffect(notes=[
            f"Рана полностью зажила. Новый рубец добавил {int(TEMPERING_PER_SCAR)} единицы закалки."])

    def combat_bonus(self, stage_index: int = 0) -> dict:
        # Stored training and scars remain in the history, but their combat
        # contribution saturates.  Repeated self-injury therefore cannot make
        # an immortal novice before the first breakthrough.
        capacity = preparation_limit(self.definition_id, stage_index)
        training = min(capacity, max(0.0, self.stored))
        scar_cap = 2 + max(0, min(3, int(stage_index))) * 2
        useful_scars = min(max(0, self.scars), scar_cap)
        scar_weight = 2 if "iron_stance" in self.techniques else 1
        return {
            "hp": int(training * 1.25) + useful_scars * 4 * scar_weight,
            "defense": int(training // 8) + useful_scars * scar_weight,
        }

    def spend_for_combat(self, required_resource: float = 0.0) -> tuple[float, str]:
        # Закалка не тратится: она и есть тело.
        del required_resource
        return 0.0, ""


class BloodLoop(VesselLoop):
    """Ничего не копит. Жар зажигается разом и остывает через несколько дней."""

    definition_id = "blood"
    resource_name = "жар"

    def __init__(self) -> None:
        super().__init__()
        self.window_days = 0.0
        self.spent_total = 0.0

    def advance(self, context: LoopContext, days: float) -> LoopEffect:
        if self.stored <= 0:
            return LoopEffect()
        self.window_days -= days
        if self.window_days > 0:
            if context.moving:
                if "red_rush" not in self.techniques:
                    burn = min(self.stored, HEAT_TRAVEL_COST * days)
                    self.stored -= burn
                    self.spent_total += burn
                return LoopEffect(speed_factor=HEAT_TRAVEL_SPEED)
            return LoopEffect()
        self.stored = 0.0
        self.window_days = 0.0
        return LoopEffect(notes=["Срок жара крови истёк. Неиспользованный остаток потерян."])

    def stoke_cost(self) -> int:
        return STOKE_SUPPLIES // 2 if "first_spark" in self.techniques else STOKE_SUPPLIES

    def stoke(self, supplies: int, body: int) -> tuple[LoopEffect, bool]:
        """Разжечь кровь: припасы и здоровье превращаются в короткий жар."""
        if supplies < self.stoke_cost() or body <= STOKE_BODY:
            return LoopEffect(notes=[
                f"Для разжигания нужно {self.stoke_cost()} припасов и больше {STOKE_BODY} единиц тела."
            ]), False
        self.stored = STOKE_HEAT
        self.window_days = float(HEAT_WINDOW_DAYS)
        self.produced_days += 1.0
        return LoopEffect(
            body_delta=-STOKE_BODY, supplies_delta=-self.stoke_cost(),
            notes=[f"Кровь разожжена на {HEAT_WINDOW_DAYS} дней. Потрачено "
                   f"{self.stoke_cost()} припасов и {STOKE_BODY} единиц тела."],
        ), True

    def combat_bonus(self, stage_index: int = 0) -> dict:
        del stage_index
        if self.stored <= 0:
            return {}
        return {"attack": int(self.stored / 2), "speed": 4}

    def spend_for_combat(self, required_resource: float = 0.0) -> tuple[float, str]:
        del required_resource
        if self.stored <= 0:
            return 0.0, "Запаса жара нет; герой сражался без усиления крови."
        spent = self.stored
        self.stored = 0.0
        self.window_days = 0.0
        self.spent_total += spent
        return spent, f"На бой потрачен весь запас жара: {int(spent)} единиц."

    def view(self) -> dict:
        row = super().view()
        row["windowDays"] = int(max(0.0, self.window_days))
        return row

    def snapshot(self) -> dict:
        row = super().snapshot()
        row["window_days"] = round(self.window_days, 3)
        row["spent_total"] = round(self.spent_total, 3)
        return row


LOOPS = {
    DantianLoop.definition_id: DantianLoop,
    BonesLoop.definition_id: BonesLoop,
    BloodLoop.definition_id: BloodLoop,
}


def make_loop(vessel_id: str) -> VesselLoop | None:
    factory = LOOPS.get(vessel_id)
    return factory() if factory is not None else None
