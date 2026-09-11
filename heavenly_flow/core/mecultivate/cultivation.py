"""Build runtime: the flaw this hero got, the vessel he chose, his principles.

Two rules shape this module.

First, every refusal is honest and machine-readable.  A command returns a stable
``reason_code`` plus the sentence the player should read; the code drives logic,
the text never does.  "Нельзя" without a reason is how a system stops being a
world and becomes a wall.

Second, a definition that exists in content but has no runtime yet says so.  The
vertical slice defines three flaws and three vessels; only part of them has a
working resource loop before B2b, and the matrix reports that plainly instead of
hiding the row.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from core.mecultivate.definitions import (
    FLAWS,
    RECIPES,
    TECHNIQUES,
    PRINCIPLE_CAP_DEFAULT,
    PRINCIPLES,
    VESSELS,
    combat_forms,
    flaw,
    principle,
    recipe,
    technique,
    vessel,
)
from core.mecultivate.flaw_rules import FlawRule, make_rule
from core.mecultivate import technique_progress as technique_training
from core.mecultivate.vessel_loops import (
    LoopContext, LoopEffect, VesselLoop, make_loop, preparation_limit,
)

OK = "ok"
UNKNOWN_DEFINITION = "unknown_definition"
BUILD_LOCKED = "build_locked"
VESSEL_BLOCKED_BY_FLAW = "vessel_blocked_by_flaw"
VESSEL_STRAINED_BY_FLAW = "vessel_strained_by_flaw"
VESSEL_ALREADY_CHOSEN = "vessel_already_chosen"
PRINCIPLE_VESSEL_MISMATCH = "principle_vessel_mismatch"
# Не отказ, а исход: раздел 4.6 плана — противоречие не запрещает билд, оно
# становится ценой прорыва.
PRINCIPLE_CONFLICT = "principle_conflict"
PRINCIPLE_CAP_REACHED = "principle_cap_reached"
PRINCIPLE_ALREADY_ACCEPTED = "principle_already_accepted"
VESSEL_NOT_CHOSEN = "vessel_not_chosen"
VESSEL_NOT_FOUND = "vessel_not_found"
TECHNIQUE_ALREADY_KNOWN = "technique_already_known"
TECHNIQUE_VESSEL_MISMATCH = "technique_vessel_mismatch"
RECIPE_NEEDS_PRINCIPLE = "recipe_needs_principle"
NOT_ENOUGH_INSIGHT = "not_enough_insight"

# Every code the player can meet has a sentence. Missing text is a content bug,
# not a fallback case, so the report checks this table against the codes.
REASON_TEXT = {
    OK: "",
    UNKNOWN_DEFINITION: "Такого варианта нет в текущем мире.",
    BUILD_LOCKED: "Изъян уже выбран для этой жизни и не может быть заменён.",
    VESSEL_BLOCKED_BY_FLAW: "Текущий изъян полностью блокирует работу этого вместилища.",
    VESSEL_STRAINED_BY_FLAW: "Вместилище доступно, но изъян увеличивает цену его использования.",
    VESSEL_ALREADY_CHOSEN: "Основание уже выбрано. Для смены потребуется отдельное преобразование.",
    PRINCIPLE_VESSEL_MISMATCH: "Этот принцип несовместим с выбранным основанием.",
    PRINCIPLE_CONFLICT: "Принцип принят с известным противоречием. Оно повысит риск следующего прорыва.",
    PRINCIPLE_CAP_REACHED: "Достигнут предел принятых принципов для этой жизни.",
    PRINCIPLE_ALREADY_ACCEPTED: "Этот принцип уже принят.",
    VESSEL_NOT_CHOSEN: "Сначала выбери основание, с которым будет работать принцип.",
    VESSEL_NOT_FOUND: "Герой ещё не встречал этот способ удержания силы.",
    TECHNIQUE_ALREADY_KNOWN: "Эта техника уже изучена.",
    TECHNIQUE_VESSEL_MISMATCH: "Техника требует другого основания.",
    RECIPE_NEEDS_PRINCIPLE: "Для самостоятельного вывода нужен указанный принцип.",
    NOT_ENOUGH_INSIGHT: "Недостаточно прозрения. Его дают новые места, наблюдения и бой.",
}


@dataclass(frozen=True)
class Verdict:
    """Answer to «можно ли», with the reason attached rather than implied."""

    ok: bool
    reason_code: str
    detail: str = ""

    @property
    def text(self) -> str:
        return self.detail or REASON_TEXT.get(self.reason_code, "")


@dataclass(frozen=True)
class CommandResult:
    ok: bool
    reason_code: str
    detail: str = ""
    events: tuple[str, ...] = ()

    @property
    def text(self) -> str:
        return self.detail or REASON_TEXT.get(self.reason_code, "")


@dataclass
class BuildRuntime:
    """What this hero actually carries. Definitions stay immutable elsewhere."""

    flaw_id: str
    vessel_id: str = ""
    principle_ids: list[str] = field(default_factory=list)
    principle_cap: int = PRINCIPLE_CAP_DEFAULT
    locked: bool = False
    loop: VesselLoop | None = None
    rule: FlawRule | None = None
    # Что мир уже показал герою. Пустой набор означает, что выбирать не из чего.
    found_vessels: list[str] = field(default_factory=list)
    technique_ids: list[str] = field(default_factory=list)
    flawed_techniques: list[str] = field(default_factory=list)
    insight: int = 0
    technique_progress: technique_training.TechniqueLedger = field(
        default_factory=technique_training.TechniqueLedger)

    def __post_init__(self) -> None:
        self.rule = self.rule or make_rule(self.flaw_id)
        if self.vessel_id and self.loop is None:
            self.loop = make_loop(self.vessel_id)
        for technique_id in self.technique_ids:
            self.technique_progress.learn(
                technique_id, flawed=technique_id in self.flawed_techniques)

    # --------------------------------------------------------------- циклы

    def advance_loops(self, context: LoopContext, days: float) -> LoopEffect:
        """Один день изъяна и вместилища. Порядок важен: сначала производство."""
        effect = LoopEffect()
        if self.loop is not None:
            effect = effect.merge(self.loop.advance(context, days))
        if self.rule is not None:
            effect = effect.merge(self.rule.advance(context, days, self.loop))
        return effect

    def on_wound_healed(self, stage_index: int = 0) -> LoopEffect:
        return (self.loop.on_wound_healed(stage_index)
                if self.loop is not None else LoopEffect())

    def on_action_changed(self) -> None:
        if self.rule is not None:
            self.rule.on_action_changed()

    def combat_bonus(self, stage_index: int = 0) -> dict:
        return self.loop.combat_bonus(stage_index) if self.loop is not None else {}

    def spend_for_combat(self, required_resource: float = 0.0) -> tuple[float, str]:
        if self.loop is None:
            return 0.0, ""
        spent, note = self.loop.spend_for_combat(required_resource)
        if spent and self.rule is not None:
            self.rule.on_resource_spent(spent)
        return spent, note

    def reveal_vessel(self, vessel_id: str) -> bool:
        """Мир показал основание. Только после этого его можно выбрать."""
        if vessel(vessel_id) is None or vessel_id in self.found_vessels:
            return False
        self.found_vessels.append(vessel_id)
        return True

    def vessel_candidates(self) -> list[dict]:
        """Найденные кандидаты — и ничего кроме них."""
        rows = []
        for vessel_id in self.found_vessels:
            definition = vessel(vessel_id)
            if definition is None:
                continue
            verdict = self.can_choose_vessel(vessel_id)
            rows.append({
                "id": definition.definition_id,
                "name": definition.name,
                "production": definition.production,
                "price": definition.price,
                "chosen": definition.definition_id == self.vessel_id,
                "available": verdict.ok,
                "reasonCode": verdict.reason_code,
                "reason": verdict.text,
            })
        return rows

    # ------------------------------------------------------------- техники

    def learn_technique(self, technique_id: str, flawed: bool = False,
                        source_id: str = "") -> CommandResult:
        definition = technique(technique_id)
        if definition is None:
            return CommandResult(False, UNKNOWN_DEFINITION)
        if technique_id in self.technique_ids:
            return CommandResult(False, TECHNIQUE_ALREADY_KNOWN)
        if self.vessel_id and definition.vessel_id and definition.vessel_id != self.vessel_id:
            return CommandResult(False, TECHNIQUE_VESSEL_MISMATCH)
        self.technique_ids.append(technique_id)
        if flawed:
            self.flawed_techniques.append(technique_id)
        self.technique_progress.learn(
            technique_id, source_id=source_id, flawed=flawed)
        self._sync_loop_techniques()
        return CommandResult(True, OK, events=("technique_learned",))

    def record_combat_practice(self, record: dict) -> tuple[dict, ...]:
        """Credit actual resolver uses once; replay speed never enters here."""
        return self.technique_progress.gain_from_record(
            record, set(self.technique_ids))

    def choose_technique_upgrade(self, technique_id: str,
                                 upgrade_id: str) -> CommandResult:
        if technique_id not in self.technique_ids:
            return CommandResult(False, UNKNOWN_DEFINITION)
        if not self.technique_progress.choose_upgrade(technique_id, upgrade_id):
            return CommandResult(
                False, "technique_upgrade_unavailable",
                "Новая развилка ещё не открыта или это улучшение уже выбрано.")
        return CommandResult(True, OK, events=("technique_upgraded",))

    def combat_form(self, technique_id: str):
        form = combat_forms.move(technique_id)
        return self.technique_progress.apply_form(form) if form is not None else None

    def can_derive(self, recipe_id: str) -> Verdict:
        definition = recipe(recipe_id)
        if definition is None:
            return Verdict(False, UNKNOWN_DEFINITION)
        if definition.technique_id in self.technique_ids:
            return Verdict(False, TECHNIQUE_ALREADY_KNOWN)
        if not self.vessel_id:
            return Verdict(False, VESSEL_NOT_CHOSEN)
        if definition.vessel_id != self.vessel_id:
            return Verdict(False, TECHNIQUE_VESSEL_MISMATCH)
        if definition.principle_id not in self.principle_ids:
            return Verdict(False, RECIPE_NEEDS_PRINCIPLE,
                           f"Нужен принцип «{principle(definition.principle_id).name}».")
        if self.insight < definition.insight_cost:
            return Verdict(False, NOT_ENOUGH_INSIGHT,
                           f"Нужно {definition.insight_cost} прозрения, есть {self.insight}.")
        return Verdict(True, OK)

    def recipe_offer(self) -> list[dict]:
        """Рецепты показываются только под выбранное основание.

        Без основания список пуст: рецепт под чужое вместилище — это подсказка
        о том, чего герой ещё не встретил.
        """
        if not self.vessel_id:
            return []
        rows = []
        for definition in RECIPES:
            if definition.vessel_id != self.vessel_id:
                continue
            verdict = self.can_derive(definition.definition_id)
            rows.append({
                "id": definition.definition_id,
                "techniqueId": definition.technique_id,
                "name": technique(definition.technique_id).name,
                "summary": definition.summary,
                "insightCost": definition.insight_cost,
                "days": definition.days,
                "available": verdict.ok,
                "reasonCode": verdict.reason_code,
                "reason": verdict.text,
            })
        return rows

    def technique_views(self) -> list[dict]:
        rows = []
        for technique_id in self.technique_ids:
            definition = technique(technique_id)
            if definition is None:
                continue
            progress = self.technique_progress.view(technique_id)
            rows.append({
                "id": definition.definition_id,
                "name": definition.name,
                "rule": definition.rule,
                "price": definition.price,
                "flawed": technique_id in self.flawed_techniques,
                "combat": self.combat_form(technique_id) is not None,
                **progress,
            })
        return rows

    def _sync_loop_techniques(self) -> None:
        if self.loop is not None:
            self.loop.techniques = frozenset(
                row for row in self.technique_ids if row not in self.flawed_techniques)

    def vessel_view(self, stage_index: int = 0) -> dict:
        if self.loop is None:
            return {}
        row = self.loop.view()
        row["capacity"] = int(preparation_limit(self.vessel_id, stage_index))
        row["stored"] = int(min(float(row.get("stored", 0)), row["capacity"]))
        return row

    def flaw_view(self) -> dict:
        return self.rule.view() if self.rule is not None else {}

    # ------------------------------------------------------------------ flaw

    def flaw_offer(self, order: list[str] | None = None) -> list[dict]:
        """The three flaws a run may start from, with honest availability.

        The offer is the hero's own body, so it is knowledge he has from the
        first minute — unlike places and people, it does not leak anything.
        """
        ids = order or [row.definition_id for row in FLAWS]
        rows = []
        for definition_id in ids:
            definition = flaw(definition_id)
            if definition is None:
                continue
            verdict = self.can_choose_flaw(definition_id)
            rows.append({
                "id": definition.definition_id,
                "name": definition.name,
                "line": definition.line,
                "closedPath": definition.closed_path,
                "answers": len(definition.answers),
                "chosen": definition.definition_id == self.flaw_id,
                "available": verdict.ok,
                "reasonCode": verdict.reason_code,
                "reason": verdict.text,
            })
        return rows

    def can_choose_flaw(self, flaw_id: str) -> Verdict:
        definition = flaw(flaw_id)
        if definition is None:
            return Verdict(False, UNKNOWN_DEFINITION)
        if self.locked and flaw_id != self.flaw_id:
            return Verdict(False, BUILD_LOCKED)
        return Verdict(True, OK)

    def choose_flaw(self, flaw_id: str) -> CommandResult:
        verdict = self.can_choose_flaw(flaw_id)
        if not verdict.ok:
            return CommandResult(False, verdict.reason_code, verdict.detail)
        if flaw_id == self.flaw_id:
            return CommandResult(True, OK, events=("flaw_unchanged",))
        self.flaw_id = flaw_id
        self.vessel_id = ""
        self.loop = None
        self.principle_ids.clear()
        self.rule = make_rule(flaw_id)
        return CommandResult(True, OK, events=("flaw_chosen",))

    # ---------------------------------------------------------------- vessel

    def can_choose_vessel(self, vessel_id: str) -> Verdict:
        definition = vessel(vessel_id)
        if definition is None:
            return Verdict(False, UNKNOWN_DEFINITION)
        current_flaw = flaw(self.flaw_id)
        if current_flaw is not None and vessel_id in current_flaw.blocked_vessels:
            return Verdict(False, VESSEL_BLOCKED_BY_FLAW,
                           f"{current_flaw.name}: {current_flaw.closed_path}")
        if self.vessel_id and self.vessel_id != vessel_id:
            return Verdict(False, VESSEL_ALREADY_CHOSEN)
        if vessel_id not in self.found_vessels:
            return Verdict(False, VESSEL_NOT_FOUND)
        return Verdict(True, OK)

    def vessel_matrix(self) -> list[dict]:
        """Full flaw × vessel table, including the pairs that are refused.

        A matrix that silently omits impossible pairs cannot be reviewed.
        """
        rows = []
        for flaw_definition in FLAWS:
            for vessel_definition in VESSELS:
                rows.append(self.describe_pair(flaw_definition.definition_id,
                                               vessel_definition.definition_id))
        return rows

    def describe_pair(self, flaw_id: str, vessel_id: str) -> dict:
        flaw_definition = flaw(flaw_id)
        vessel_definition = vessel(vessel_id)
        if flaw_definition is None or vessel_definition is None:
            return {"flaw": flaw_id, "vessel": vessel_id, "allowed": False,
                    "reasonCode": UNKNOWN_DEFINITION, "reason": REASON_TEXT[UNKNOWN_DEFINITION],
                    "strained": False, "answersFlaw": False}
        if vessel_id in flaw_definition.blocked_vessels:
            code, allowed = VESSEL_BLOCKED_BY_FLAW, False
        elif vessel_id in flaw_definition.strained_vessels:
            code, allowed = VESSEL_STRAINED_BY_FLAW, True
        else:
            code, allowed = OK, True
        return {
            "flaw": flaw_id,
            "vessel": vessel_id,
            "allowed": allowed,
            "strained": code == VESSEL_STRAINED_BY_FLAW,
            "reasonCode": code,
            "reason": REASON_TEXT[code],
            "answersFlaw": vessel_id in flaw_definition.answers_of_kind("vessel"),
            "runtimeReady": bool(flaw_definition.runtime_ready and vessel_definition.runtime_ready),
        }

    def choose_vessel(self, vessel_id: str) -> CommandResult:
        verdict = self.can_choose_vessel(vessel_id)
        if not verdict.ok:
            return CommandResult(False, verdict.reason_code, verdict.detail)
        self.vessel_id = vessel_id
        self.loop = make_loop(vessel_id)
        # Техники, понятые до выбора основания, могут не подойти новому.
        self.technique_ids = [row for row in self.technique_ids
                              if (technique(row) is not None and
                                  technique(row).vessel_id in ("", vessel_id))]
        self.flawed_techniques = [row for row in self.flawed_techniques
                                  if row in self.technique_ids]
        self.technique_progress.retain(set(self.technique_ids))
        self._sync_loop_techniques()
        return CommandResult(True, OK, events=("vessel_chosen",))

    # ------------------------------------------------------------- principles

    def can_accept_principle(self, principle_id: str) -> Verdict:
        definition = principle(principle_id)
        if definition is None:
            return Verdict(False, UNKNOWN_DEFINITION)
        if principle_id in self.principle_ids:
            return Verdict(False, PRINCIPLE_ALREADY_ACCEPTED)
        if not self.vessel_id:
            return Verdict(False, VESSEL_NOT_CHOSEN)
        if self.vessel_id not in definition.eligible_vessels:
            return Verdict(False, PRINCIPLE_VESSEL_MISMATCH,
                           f"Принцип «{definition.name}» несовместим с выбранным основанием.")
        # Противоречие сознательно не проверяется здесь: принять конфликтующий
        # принцип можно, и это решение игрока, а не ошибка ввода.
        if len(self.principle_ids) >= self.principle_cap:
            return Verdict(False, PRINCIPLE_CAP_REACHED,
                           f"Принято {len(self.principle_ids)} из {self.principle_cap}.")
        return Verdict(True, OK)

    def conflicts_with(self, principle_id: str) -> list[str]:
        """Принятые принципы, которым этот противоречит."""
        definition = principle(principle_id)
        if definition is None:
            return []
        found = []
        for accepted_id in self.principle_ids:
            accepted = principle(accepted_id)
            if accepted is None or accepted_id == principle_id:
                continue
            if principle_id in accepted.conflict_principles or accepted_id in definition.conflict_principles:
                found.append(accepted_id)
        return found

    def accept_principle(self, principle_id: str) -> CommandResult:
        """Принять принцип. Противоречие — цена, о которой игрок предупреждён."""
        verdict = self.can_accept_principle(principle_id)
        if not verdict.ok:
            return CommandResult(False, verdict.reason_code, verdict.detail)
        clashing = self.conflicts_with(principle_id)
        self.principle_ids.append(principle_id)
        if not clashing:
            return CommandResult(True, OK, events=("principle_accepted",))
        names = ", ".join(f"«{principle(row).name}»" for row in clashing)
        definition = principle(principle_id)
        return CommandResult(
            True, PRINCIPLE_CONFLICT,
            f"«{definition.name}» противоречит принятому: {names}. "
            "Оба принципа останутся активны, но противоречие повысит риск прорыва.",
            events=("principle_accepted", "conflict_created"))

    def principle_offer(self) -> list[dict]:
        """Every principle with the true reason it can or cannot be taken."""
        rows = []
        for definition in PRINCIPLES:
            verdict = self.can_accept_principle(definition.definition_id)
            clashing = self.conflicts_with(definition.definition_id)
            rows.append({
                "id": definition.definition_id,
                "name": definition.name,
                "changes": definition.changes,
                "systems": list(definition.affected_systems),
                "accepted": definition.definition_id in self.principle_ids,
                "available": verdict.ok,
                "reasonCode": verdict.reason_code,
                "reason": verdict.text,
                "conflictsWith": clashing,
                "warning": REASON_TEXT[PRINCIPLE_CONFLICT] if clashing else "",
            })
        return rows

    # -------------------------------------------------------------- reading

    def accepted_principle_views(self) -> list[dict]:
        """Only what the hero actually took: the projection shows nothing else."""
        rows = []
        for principle_id in self.principle_ids:
            definition = principle(principle_id)
            if definition is None:
                continue
            rows.append({"id": definition.definition_id, "name": definition.name,
                         "changes": definition.changes, "price": definition.price})
        return rows

    def conflicts(self) -> list[tuple[str, str]]:
        """Противоречия внутри принятого набора — цена, а не запрет.

        Пара возвращается один раз и в порядке принятия: она нужна испытанию
        прорыва и панели Пути, а не для того, чтобы что-то отменить.
        """
        found: list[tuple[str, str]] = []
        for index, first_id in enumerate(self.principle_ids):
            first = principle(first_id)
            if first is None:
                continue
            for second_id in self.principle_ids[index + 1:]:
                second = principle(second_id)
                if second is None:
                    continue
                if second_id in first.conflict_principles or first_id in second.conflict_principles:
                    found.append((first_id, second_id))
        return found

    def snapshot(self) -> dict:
        return {
            "flaw_id": self.flaw_id,
            "vessel_id": self.vessel_id,
            "principle_ids": list(self.principle_ids),
            "principle_cap": self.principle_cap,
            "locked": self.locked,
            "found_vessels": list(self.found_vessels),
            "technique_ids": list(self.technique_ids),
            "flawed_techniques": list(self.flawed_techniques),
            "insight": self.insight,
            "technique_progress": self.technique_progress.snapshot(),
            "loop": self.loop.snapshot() if self.loop is not None else {},
            "rule": self.rule.snapshot() if self.rule is not None else {},
        }
