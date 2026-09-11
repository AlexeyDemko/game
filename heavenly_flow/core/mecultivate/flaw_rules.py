"""Runtime rules of the three root flaws.

A flaw is not a debuff attached to a number: it is a rule that changes which
actions are sensible.  All three below are implemented since B2b.

* **Пустое море Ци** не даёт хранить Ци вообще: запас утекает за сутки, поэтому
  игрок вынужден искать основание вне даньтяня.
* **Разорванные меридианы** ломаются от непрерывности: слишком долгий переход
  или занятие без перерыва рвут канал. Лечится не числом, а привычкой
  прерываться.
* **Самопожирающая кровь** оставляет счёт после каждой траты жара: пока долг не
  прокормлен припасами, он ест тело.

Rules read a ``LoopContext`` and return a ``LoopEffect`` exactly like vessel
loops, so the call site applies every change in one place.
"""

from __future__ import annotations

from core.mecultivate.vessel_loops import LoopContext, LoopEffect

# Разорванные меридианы
CONTINUOUS_LIMIT_DAYS = 45.0
TEAR_BODY_COST = 10
TEAR_INJURY_DAYS = 60

# Самопожирающая кровь
DEBT_PER_HEAT = 0.1
FEED_SUPPLIES = 3
DEBT_BODY_BITE = 1


class FlawRule:
    definition_id = ""

    def advance(self, context: LoopContext, days: float, vessel=None) -> LoopEffect:
        return LoopEffect()

    def on_action_changed(self) -> None:
        """Игрок сменил род занятия — непрерывность прервана."""

    def on_resource_spent(self, amount: float) -> None:
        """Вместилище потратило ресурс."""

    def injury_days(self) -> int:
        """Сколько дней раны требует правило прямо сейчас (и обнуляет запрос)."""
        return 0

    def view(self) -> dict:
        # ``lines`` — готовые строки для панели. Панель не должна разбирать
        # состояние правила: у каждого изъяна оно своё.
        return {"flawId": self.definition_id, "lines": []}

    def snapshot(self) -> dict:
        return {"flaw": self.definition_id}


class EmptyQiSeaRule(FlawRule):
    definition_id = "empty_qi_sea"

    def __init__(self) -> None:
        self.leaked = 0.0

    def advance(self, context: LoopContext, days: float, vessel=None) -> LoopEffect:
        if vessel is None or vessel.definition_id != "dantian" or vessel.stored <= 0:
            return LoopEffect()
        self.leaked += vessel.stored
        vessel.stored = 0.0
        return LoopEffect(notes=["За ночь даньтянь потерял весь накопленный запас Ци."])

    def view(self) -> dict:
        return {"flawId": self.definition_id, "leaked": int(self.leaked),
                "lines": [f"Потеряно Ци: {int(self.leaked)}.",
                          "Запас в даньтяне обнуляется каждую ночь."]}

    def snapshot(self) -> dict:
        return {"flaw": self.definition_id, "leaked": round(self.leaked, 3)}


class TornMeridiansRule(FlawRule):
    definition_id = "torn_meridians"

    def __init__(self) -> None:
        self.continuous_days = 0.0
        self.tears = 0
        self._pending_injury = 0

    def advance(self, context: LoopContext, days: float, vessel=None) -> LoopEffect:
        sustained = context.moving or bool(context.activity_kind)
        if not sustained:
            self.continuous_days = 0.0
            return LoopEffect()
        self.continuous_days += days
        if self.continuous_days < CONTINUOUS_LIMIT_DAYS:
            return LoopEffect()
        self.continuous_days = 0.0
        self.tears += 1
        self._pending_injury = TEAR_INJURY_DAYS
        return LoopEffect(
            body_delta=-TEAR_BODY_COST,
            notes=[f"После {int(CONTINUOUS_LIMIT_DAYS)} дней без перерыва меридианы снова разорвались. "
                   f"Тело потеряло {TEAR_BODY_COST} единиц; рана продлится {TEAR_INJURY_DAYS} дней."],
        )

    def on_action_changed(self) -> None:
        self.continuous_days = 0.0

    def injury_days(self) -> int:
        pending, self._pending_injury = self._pending_injury, 0
        return pending

    def view(self) -> dict:
        return {"flawId": self.definition_id,
                "continuousDays": int(self.continuous_days),
                "limitDays": int(CONTINUOUS_LIMIT_DAYS),
                "tears": self.tears,
                "lines": [f"Непрерывная нагрузка: {int(self.continuous_days)} из "
                          f"{int(CONTINUOUS_LIMIT_DAYS)} дней.",
                          f"Пережито разрывов: {self.tears}."]}

    def snapshot(self) -> dict:
        return {"flaw": self.definition_id,
                "continuous_days": round(self.continuous_days, 3),
                "tears": self.tears}


class DevouringBloodRule(FlawRule):
    definition_id = "devouring_blood"

    def __init__(self) -> None:
        self.debt = 0.0
        # Дробные дни: тик — четверть суток.
        self.fed_days = 0.0
        self.bitten_days = 0.0

    def on_resource_spent(self, amount: float) -> None:
        self.debt += amount * DEBT_PER_HEAT

    def advance(self, context: LoopContext, days: float, vessel=None) -> LoopEffect:
        if self.debt <= 0:
            return LoopEffect()
        if context.supplies >= FEED_SUPPLIES:
            self.debt = max(0.0, self.debt - days)
            self.fed_days += days
            return LoopEffect(supplies_delta=-FEED_SUPPLIES,
                              notes=["Долг крови полностью погашен припасами."] if self.debt <= 0 else [])
        self.debt = max(0.0, self.debt - days)
        self.bitten_days += days
        return LoopEffect(body_delta=-DEBT_BODY_BITE,
                          notes=["Для долга крови не хватило припасов: тело потеряло 1 единицу."])

    def view(self) -> dict:
        return {"flawId": self.definition_id, "debt": round(self.debt, 2),
                "fedDays": int(self.fed_days), "bittenDays": int(self.bitten_days),
                "lines": [f"Остаток долга крови: {round(self.debt, 1)}.",
                          f"Дней оплачено припасами: {int(self.fed_days)}.",
                          f"Дней оплачено телом: {int(self.bitten_days)}."]}

    def snapshot(self) -> dict:
        return {"flaw": self.definition_id, "debt": round(self.debt, 3),
                "fed_days": round(self.fed_days, 3), "bitten_days": round(self.bitten_days, 3)}


RULES = {
    EmptyQiSeaRule.definition_id: EmptyQiSeaRule,
    TornMeridiansRule.definition_id: TornMeridiansRule,
    DevouringBloodRule.definition_id: DevouringBloodRule,
}


def make_rule(flaw_id: str) -> FlawRule:
    factory = RULES.get(flaw_id)
    return factory() if factory is not None else FlawRule()
