"""Прорыв как подготовленное испытание, а не как заполнение полосы.

Три вещи делают его испытанием.

Во-первых, готовность — это ответы на вопросы к состоянию, а не одно число:
три группы требований, каждая со своей причиной и своим доказательством.

Во-вторых, часть риска остаётся неизвестной. Прогноз показывает то, что герой
может знать; остаточный риск существует в истине и вскрывается фазами.

В-третьих, провал не обнуляет заход. Он оставляет увечье, потерянные годы или
повреждённое вместилище — и позволяет попробовать снова, но не сразу.

Каждый принцип вертикального среза имеет здесь свой крючок: принятое правило
меняет само испытание, а не коэффициент к нему.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

from core.mecultivate.definitions import principle
from core.mecultivate.definitions.stages import (
    AIDS,
    GROUP_BODY,
    GROUP_BUILD,
    GROUP_RESOURCE,
    GROUP_TITLE,
    PLAYER_STAGES,
    aid,
    stage_by_index,
)

PREPARING = "preparing"
ATTEMPTING = "attempting"
PASSED = "passed"
FAILED = "failed"

RETRY_DELAY_DAYS = 120
BASE_RISK = 0.20
RISK_PER_UNMET = 0.22
RISK_PER_CONFLICT = 0.12
HIDDEN_RISK_MAX = 0.18

AID_SUPPLIES_COST = 30
AID_REST_DAYS = 30
AID_INSIGHT_COST = 1

VESSEL_CHARGE = {"dantian": 60.0, "bones": 40.0, "blood": 1.0}
STAGE_BENEFIT_VERSION = 1
LEGACY_BODY_TEMPERING_RECEIPT = "legacy:body-tempering:v1"
LEGACY_BODY_LIFESPAN_RECEIPT = "legacy:body-lifespan-10y:v1"


def stage_benefit_receipt(stage_id: str) -> str:
    return f"stage:{stage_id}:benefits:v{STAGE_BENEFIT_VERSION}"


@dataclass
class Attempt:
    """Одна попытка. Живёт до исхода и хранит то, чем за неё заплатили."""

    stage_index: int
    aids: tuple[str, ...]
    known_risk: float
    hidden_risk: float
    days_needed: int
    days_done: float = 0.0
    phase: int = 0
    retreated: bool = False

    def progress(self) -> float:
        return min(1.0, self.days_done / max(1.0, float(self.days_needed)))


@dataclass
class BreakthroughState:
    """Всё, что заход помнит о ступенях."""

    stage_index: int = 0
    attempt: Attempt | None = None
    history: list[dict] = field(default_factory=list)
    ready_after_day: float = 0.0
    used_aids: list[str] = field(default_factory=list)
    benefit_receipts: list[str] = field(default_factory=list)

    def snapshot(self) -> dict:
        return {
            "stage_index": self.stage_index,
            "attempt": None if self.attempt is None else {
                "stage": self.attempt.stage_index,
                "aids": list(self.attempt.aids),
                "days_done": round(self.attempt.days_done, 3),
                "phase": self.attempt.phase,
            },
            "history": [dict(row) for row in self.history],
            "ready_after_day": round(self.ready_after_day, 3),
            "used_aids": list(self.used_aids),
            "benefit_receipts": list(self.benefit_receipts),
        }


def benefits_view(definition) -> dict:
    """Player-facing promise derived from the authored stage definition."""
    benefits = definition.benefits
    labels = {
        "hp": "тело в бою", "attack": "сила удара", "defense": "защита",
        "speed": "скорость", "crit_chance": "шанс точного удара",
    }
    stats = []
    for key, value in benefits.stat_bonuses:
        shown = f"+{int(round(value * 100))}%" if key == "crit_chance" else f"+{int(value)}"
        stats.append({"id": key, "name": labels.get(key, key), "value": value,
                      "line": f"{labels.get(key, key)} {shown}"})
    return {
        "lifespanYears": int(benefits.lifespan_years),
        "practiceTimePercent": int(round((1.0 - benefits.practice_time_factor) * 100)),
        "stats": stats,
        "receipt": stage_benefit_receipt(definition.definition_id),
    }


def apply_stage_benefits(state, definition) -> dict:
    """Apply one stage reward exactly once and return an auditable receipt."""
    receipt = stage_benefit_receipt(definition.definition_id)
    if receipt in state.breakthrough.benefit_receipts:
        return {"receipt": receipt, "applied": False, "lifespanDays": 0}

    # Prototype saves may already contain ten years from the old bell/grove
    # trial.  That gain is retained and counts toward Tempering's twenty-year
    # award; it is not paid a second time.
    legacy_years = 0
    if (definition.index == 1 and
            LEGACY_BODY_LIFESPAN_RECEIPT in state.breakthrough.benefit_receipts):
        legacy_years = 10
    awarded_years = max(0, int(definition.benefits.lifespan_years) - legacy_years)
    lifespan_days = awarded_years * 365
    state.lifespan_expectation_days += lifespan_days
    state.breakthrough.benefit_receipts.append(receipt)
    return {
        "receipt": receipt,
        "applied": True,
        "lifespanDays": lifespan_days,
        "lifespanYears": awarded_years,
        "legacyCreditYears": legacy_years,
    }


def next_stage(state) -> object | None:
    """Следующая ступень или None, если игровой контент кончился."""
    index = state.breakthrough.stage_index + 1
    definition = stage_by_index(index)
    if definition is None or not definition.player_content:
        return None
    return definition


def _principle_hooks(state) -> set[str]:
    return set(state.build.principle_ids)


TRIAL_FOOD_FLOOR = 30


def trial_food(state) -> int:
    """Сколько припасов съест всё испытание следующей ступени.

    Прежнее требование «не менее 30» было неправдой: девяносто дней Закалки
    съедают больше семидесяти, и герой, поверивший подсказке, голодал посреди
    испытания. Число считается тем же содержанием, что и настоящий расход.
    """
    definition = next_stage(state)
    days = definition.days if definition is not None else 0
    return max(TRIAL_FOOD_FLOOR, int(math.ceil(days * state.base_upkeep_per_day)))


def check(state, check_id: str) -> tuple[bool, str]:
    """Одна проверка: выполнено ли и чем это доказано."""
    build = state.build
    loop = build.loop
    hooks = _principle_hooks(state)

    if check_id == "body_whole":
        # «Что сломано — держит крепче»: рубцы сами по себе доказательство.
        if "broken_holds_better" in hooks and loop is not None and loop.scars:
            return True, f"рубцов {loop.scars}: требование выполнено"
        return state.body >= 70, f"тело {state.body} из 100"
    if check_id == "no_injury":
        return state.injury_days <= 0, (
            "ран нет" if state.injury_days <= 0 else f"рана ещё {int(state.injury_days)} дн.")
    if check_id == "supplies_for_trial":
        need = trial_food(state)
        return state.supplies >= need, f"припасов {state.supplies} из {need}"
    if check_id == "vessel_chosen":
        return bool(build.vessel_id), (
            "основание выбрано" if build.vessel_id else "основания нет")
    if check_id == "vessel_not_blocked":
        verdict = build.can_choose_vessel(build.vessel_id) if build.vessel_id else None
        blocked = verdict is not None and verdict.reason_code == "vessel_blocked_by_flaw"
        return not blocked, ("изъян и вместилище уживаются" if not blocked
                             else "изъян закрывает это вместилище")
    if check_id == "body_steady":
        return state.body >= 60, f"тело {state.body} из 100"
    if check_id == "vessel_charged":
        if loop is None:
            return False, "вместилища нет"
        needed = VESSEL_CHARGE.get(loop.definition_id, 50.0)
        # «Не копи»: у крови проверяется не запас, а горящий жар прямо сейчас.
        if loop.definition_id == "blood":
            hot = loop.stored > 0
            return hot, ("жар крови активен" if hot else "жар крови не активен")
        if "do_not_hoard" in hooks:
            spent = getattr(loop, "spent_total", 0.0)
            return loop.stored > 0 or spent > 0, "учитывается накопленный жар и его расход в текущем цикле"
        return loop.stored >= needed, f"{loop.resource_name}: {int(loop.stored)} из {int(needed)}"
    if check_id == "two_principles":
        return len(build.principle_ids) >= 2, f"принципов {len(build.principle_ids)}"
    if check_id == "body_rested":
        return state.injury_days <= 0 and state.body >= 65, f"тело {state.body}, ран нет" \
            if state.injury_days <= 0 else "мешает рана"
    if check_id == "working_technique":
        working = [row for row in build.technique_ids if row not in build.flawed_techniques]
        return bool(working), (f"техник в работе {len(working)}" if working
                               else "ни одной работающей техники")
    if check_id == "world_evidence":
        # «Занятое не отдают»: удержанное место годится и на расстоянии.
        if "held_is_not_given" in hooks and state.resolved_opportunities():
            return True, "место силы находится под контролем героя"
        here = state.at_power_site()
        return here, ("стоишь в месте силы" if here else "рядом нет места силы")
    if check_id == "world_mark":
        # «Свидетель»: пережитый бой засчитывается как отклик мира.
        if "witness" in hooks and state.combat_result:
            return True, "герой наблюдал чужую технику в действии"
        resolved = state.resolved_opportunities()
        return bool(resolved) or bool(state.combat_result), (
            f"завершённых мировых возможностей: {len(resolved)}"
            if resolved else "ни одна мировая возможность не завершена")
    return False, "проверка не описана"


def readiness(state) -> list[dict]:
    """Три группы требований со словами, а не одним числом готовности."""
    definition = next_stage(state)
    if definition is None:
        return []
    groups = []
    for group in definition.groups:
        rows = []
        for requirement in group.requirements:
            met, evidence = check(state, requirement.check_id)
            rows.append({
                "id": requirement.check_id,
                "title": requirement.title,
                "detail": requirement.detail,
                "met": bool(met),
                "evidence": evidence,
            })
        groups.append({
            "id": group.group_id,
            "title": GROUP_TITLE[group.group_id],
            "met": all(row["met"] for row in rows),
            "requirements": rows,
        })
    return groups


def unmet_count(state) -> int:
    return sum(1 for group in readiness(state) for row in group["requirements"] if not row["met"])


def available_aids(state) -> list[dict]:
    """Подготовка, которую можно потратить. Каждая — один раз за заход."""
    rows = []
    for definition in AIDS:
        used = definition.definition_id in state.breakthrough.used_aids
        reason = ""
        if definition.definition_id == "aid_supplies":
            # Двойной запас — это еда сверх той, что съест само испытание.
            # Без этого условия помощь снижала риск и тут же обрекала на голод.
            need = AID_SUPPLIES_COST + trial_food(state)
            ready = state.supplies >= need
            if not ready:
                reason = (f"Нужно {need} припасов: {AID_SUPPLIES_COST} на запас "
                          f"и {trial_food(state)} на само испытание.")
        elif definition.definition_id == "aid_spring":
            ready = bool(state.spring_reserve)
        elif definition.definition_id == "aid_insight":
            ready = state.build.insight >= AID_INSIGHT_COST
        elif definition.definition_id == "aid_stone_seat":
            ready = state.crafting.has_item("mecu.item.stone_seat")
        else:
            ready = True
        rows.append({
            "id": definition.definition_id,
            "name": definition.name,
            "group": GROUP_TITLE[definition.group_id],
            "detail": definition.detail,
            "available": bool(ready and not used),
            "used": used,
            "reason": reason,
        })
    return rows


def forecast(state, aid_ids: tuple[str, ...] = ()) -> dict:
    """Известный риск. Остаточный существует, но его не показывают числом."""
    definition = next_stage(state)
    if definition is None:
        return {}
    risk = BASE_RISK + RISK_PER_UNMET * unmet_count(state)
    risk += RISK_PER_CONFLICT * len(state.build.conflicts())
    for aid_id in aid_ids:
        row = aid(aid_id)
        if row is not None and aid_id not in state.breakthrough.used_aids:
            risk -= row.risk_drop
    risk = max(0.02, min(0.95, risk))
    return {
        "stage": definition.definition_id,
        "stageName": definition.name,
        "stageIndex": definition.index,
        "question": definition.question,
        "days": definition.days,
        "knownRisk": round(risk, 3),
        "unknownNote": "неизвестная часть не считается",
        "conflicts": len(state.build.conflicts()),
        "unmet": unmet_count(state),
        "benefits": benefits_view(definition),
    }


# --------------------------------------------------------------------- попытка

PHASE_CONTINUE = "phase_continue"
PHASE_RETREAT = "phase_retreat"

FAIL_BODY_COST = 15
FAIL_INJURY_DAYS = 90
FAIL_LOST_DAYS = {1: 60, 2: 90, 3: 120}


def can_begin(state, aid_ids: tuple[str, ...] = ()) -> tuple[bool, str, str]:
    """Можно ли начинать. Возвращает (можно, код, объяснение)."""
    definition = next_stage(state)
    if definition is None:
        return False, "no_more_stages", "Дальше ступеней в игре пока нет."
    if state.breakthrough.attempt is not None:
        return False, "attempt_in_progress", "Попытка уже идёт."
    if state.day < state.breakthrough.ready_after_day:
        left = int(state.breakthrough.ready_after_day - state.day)
        return False, "too_soon", f"После срыва нужно ещё {left} дн."
    if definition.index > 1 and not state.at_power_site():
        return False, "needs_place", "Для этой ступени нужно место силы."
    if state.activity is not None:
        return False, "busy", "Сначала закончить или прервать занятие."
    for aid_id in aid_ids:
        if aid(aid_id) is None:
            return False, "unknown_aid", "Такой подготовки нет."
        if aid_id in state.breakthrough.used_aids:
            return False, "aid_used", "Эта подготовка уже потрачена."
    return True, "ok", ""


def begin(state, aid_ids: tuple[str, ...] = ()) -> Attempt | None:
    """Начать попытку, потратив подготовку. Дни списываются сразу."""
    definition = next_stage(state)
    if definition is None:
        return None
    known = forecast(state, aid_ids)["knownRisk"]
    hidden = state.rng.stream("run.breakthrough").random() * HIDDEN_RISK_MAX

    for aid_id in aid_ids:
        row = aid(aid_id)
        if row is None:
            continue
        state.breakthrough.used_aids.append(aid_id)
        if aid_id == "aid_supplies":
            state.supplies = max(0, state.supplies - AID_SUPPLIES_COST)
        elif aid_id == "aid_spring":
            state.spring_reserve = False
        elif aid_id == "aid_insight":
            state.build.insight = max(0, state.build.insight - AID_INSIGHT_COST)
        elif aid_id == "aid_rest":
            state._spend_days(AID_REST_DAYS)
        elif aid_id == "aid_stone_seat":
            # Седалище остаётся под ступенью: вещь тратится, а не одалживается.
            state.crafting.take_item("mecu.item.stone_seat")

    attempt = Attempt(definition.index, tuple(aid_ids), known, hidden, definition.days)
    state.breakthrough.attempt = attempt
    return attempt


def advance(state, days: float) -> None:
    """Фазы идут сами; между ними мир останавливается и спрашивает."""
    attempt = state.breakthrough.attempt
    if attempt is None:
        return
    definition = stage_by_index(attempt.stage_index)
    attempt.days_done += days
    phase_size = max(1.0, definition.days / max(1, len(definition.phases)))

    if attempt.days_done >= definition.days:
        finish(state)
        return
    # Спрашивают на границе: одна фаза позади, следующая ещё не начата. Решение
    # в первый же день было бы не решением, а вторым подтверждением старта.
    reached = min(len(definition.phases) - 1, int(attempt.days_done // phase_size))
    if reached > attempt.phase:
        attempt.phase = reached
        _raise_phase_decision(state, definition, attempt)


def _raise_phase_decision(state, definition, attempt: Attempt) -> None:
    done_name = definition.phases[attempt.phase - 1]
    ahead_name = definition.phases[min(attempt.phase, len(definition.phases) - 1)]
    hint = "Новых признаков срыва нет."
    if attempt.hidden_risk > HIDDEN_RISK_MAX * 0.6:
        hint = "Неизвестные факторы заметно повышают риск срыва."
    elif attempt.known_risk > 0.45:
        hint = "Известный риск остаётся высоким."
    retreat_free = "yield_to_force" in _principle_hooks(state)
    state._raise_notice(
        "breakthrough", f"{definition.name}: {done_name}",
        f"{hint}\n\nПройдено {int(attempt.days_done)} из {definition.days} дней. "
        f"Следующая фаза: «{ahead_name}»."
        + ("\nПринцип «Уступить силе» позволяет отступить без срока ожидания." if retreat_free else ""),
        [
            {"id": PHASE_CONTINUE, "label": "Продолжать", "hint": "перейти к следующей фазе с текущим риском"},
            {"id": PHASE_RETREAT, "label": "Отступить",
             "hint": "завершить попытку; потраченные дни не возвращаются"},
        ],
    )


def resolve_phase(state, choice_id: str) -> bool:
    attempt = state.breakthrough.attempt
    if attempt is None or choice_id not in (PHASE_CONTINUE, PHASE_RETREAT):
        return False
    if choice_id == PHASE_CONTINUE:
        state.notice = None
        return True
    retreat(state)
    return True


def retreat(state) -> None:
    """Отступить: дни не возвращаются, но тело целое."""
    attempt = state.breakthrough.attempt
    if attempt is None:
        return
    attempt.retreated = True
    keeps_progress = "yield_to_force" in _principle_hooks(state)
    state.breakthrough.history.append({
        "stage": attempt.stage_index,
        "result": "retreated",
        "day": int(state.day),
        "aids": list(attempt.aids),
        "knownRisk": attempt.known_risk,
    })
    state.breakthrough.attempt = None
    state.notice = None
    if keeps_progress:
        state._note("Попытка прекращена. Принцип «Уступить силе» отменил срок ожидания.")
    else:
        state.breakthrough.ready_after_day = state.day + RETRY_DELAY_DAYS // 2
        state._note("Попытка прекращена. Потраченные дни не возвращены, повреждений нет.")


def finish(state) -> None:
    """Исход попытки. Провал не обнуляет заход."""
    attempt = state.breakthrough.attempt
    if attempt is None:
        return
    definition = stage_by_index(attempt.stage_index)
    roll = state.rng.stream("run.breakthrough").random()
    failed = roll < min(0.95, attempt.known_risk + attempt.hidden_risk)
    state.breakthrough.attempt = None

    entry = {
        "stage": attempt.stage_index,
        "stageName": definition.name,
        "result": "failed" if failed else "passed",
        "day": int(state.day),
        "aids": list(attempt.aids),
        "knownRisk": round(attempt.known_risk, 3),
        "actualRisk": round(min(0.95, attempt.known_risk + attempt.hidden_risk), 3),
    }
    if not failed:
        before_stats = state.hero_stats()
        before_remaining = state.remaining_days()
        state.breakthrough.stage_index = attempt.stage_index
        award = apply_stage_benefits(state, definition)
        after_stats = state.hero_stats()
        entry["benefit"] = {
            **award,
            "remainingBefore": int(before_remaining),
            "remainingAfter": int(state.remaining_days()),
            "statsBefore": before_stats,
            "statsAfter": after_stats,
        }
        state.breakthrough.history.append(entry)
        attack_before = int(before_stats.get("attack", 0))
        attack_after = int(after_stats.get("attack", 0))
        hp_before = int(before_stats.get("hp", 0))
        hp_after = int(after_stats.get("hp", 0))
        state._note(f"Ступень пройдена: {definition.name.lower()}.")
        state._raise_notice("stage_passed", f"{definition.name} пройдена",
                            f"{definition.question}\n\n"
                            f"Предел жизни: +{definition.benefits.lifespan_years} лет. "
                            f"Тело в бою: {hp_before} → {hp_after}; "
                            f"сила удара: {attack_before} → {attack_after}.\n"
                            "Награда закреплена и повторно не начисляется.")
        return

    state.breakthrough.history.append(entry)
    _apply_failure(state, definition, attempt)


def _apply_failure(state, definition, attempt: Attempt) -> None:
    lost = FAIL_LOST_DAYS.get(attempt.stage_index, 90)
    state._spend_days(lost)
    state.breakthrough.ready_after_day = state.day + RETRY_DELAY_DAYS
    consequence = ""

    if attempt.stage_index == 1:
        state._injure("Закалка сорвалась.")
        consequence = "увечье"
    elif attempt.stage_index == 2:
        if state.build.loop is not None:
            state.build.loop.stored = 0.0
        consequence = "вместилище опустело"
    else:
        if state.build.loop is not None:
            state.build.loop.stored = 0.0
        state.supplies = max(0, state.supplies - 25)
        if state.build.rule is not None:
            state.build.rule.on_resource_spent(10.0)
        consequence = "вместилище повреждено; событие повлияло на дальнейшие встречи"

    state.body = max(1, state.body - FAIL_BODY_COST)
    state._note(f"{definition.failure_note} Потеряно {lost} дней: {consequence}.")
    state._raise_notice("stage_failed", f"{definition.name}: срыв",
                        f"{definition.failure_note}\n\nПотеряно {lost} дней, {consequence}. "
                        f"Повторить можно через {RETRY_DELAY_DAYS} дней.")


def view(state) -> dict:
    """Снимок для панели. Ступени IV–V сюда не попадают."""
    definition = next_stage(state)
    attempt = state.breakthrough.attempt
    rows = {
        "stageIndex": state.breakthrough.stage_index,
        "stagesTotal": len(PLAYER_STAGES),
        "passed": [row for row in state.breakthrough.history if row.get("result") == "passed"],
        "effectiveStats": state.hero_stats(),
        "currentBenefits": [
            benefits_view(stage_by_index(index))
            for index in range(1, state.breakthrough.stage_index + 1)
            if stage_by_index(index) is not None
        ],
        "readyAfterDay": int(state.breakthrough.ready_after_day),
        "attempt": {},
        "next": {},
        "groups": [],
        "aids": [],
    }
    if attempt is not None:
        stage_definition = stage_by_index(attempt.stage_index)
        rows["attempt"] = {
            "stageName": stage_definition.name,
            "phase": min(attempt.phase + 1, len(stage_definition.phases)),
            "phases": len(stage_definition.phases),
            "daysDone": int(attempt.days_done),
            "days": stage_definition.days,
            "progress": round(attempt.progress(), 3),
            "knownRisk": round(attempt.known_risk, 3),
        }
        return rows
    if definition is None:
        return rows
    rows["next"] = forecast(state)
    rows["groups"] = readiness(state)
    rows["aids"] = available_aids(state)
    can, code, text = can_begin(state)
    rows["canBegin"] = bool(can)
    rows["reasonCode"] = code
    rows["reason"] = text
    return rows
