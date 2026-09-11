"""MeCultivate combat preparation, production resolution and replay metadata.

This facade owns world choices and aftermath-facing data.  The deterministic
exchange calculation lives in :mod:`core.mecultivate.combat_resolver`.
"""

from __future__ import annotations

from dataclasses import dataclass
from types import SimpleNamespace

from core.mecultivate import combat_resolver
from core.mecultivate.definitions import combat_forms, techniques

HERO_ID = "hero"
ENEMY_ID = "enemy"
MAX_PREPARED_TECHNIQUES = 4
COMBAT_STATE_SCHEMA_VERSION = 2


@dataclass(frozen=True)
class StanceDefinition:
    definition_id: str
    name: str
    description: str
    policy: str
    attack_delta: int
    defense_delta: int
    speed_delta: int
    retreat_below: float


@dataclass(frozen=True)
class ObjectiveDefinition:
    definition_id: str
    name: str
    description: str
    enemy_yields_below: float
    supplies_on_success: int


@dataclass(frozen=True)
class FightResolution:
    result_id: str
    turns: int
    hero_hp: float
    hero_max_hp: float
    hero_escaped: bool
    success: bool


STANCES = (
    StanceDefinition("cautious", "Осторожно",
                     "Сначала сохранить тело; отступить, если бой складывается плохо.",
                     "guarded", -1, 4, 1, .42),
    StanceDefinition("balanced", "Ровно",
                     "Чередовать защиту и давление без раннего риска.",
                     "balanced", 0, 0, 0, .20),
    StanceDefinition("aggressive", "Напором",
                     "Быстро сломить заслон, принимая больше ответных ударов.",
                     "aggressive", 4, -2, 2, .08),
)

OBJECTIVES = (
    ObjectiveDefinition("defeat", "Разбить заслон",
                        "Довести бой до полной победы и забрать оставленные припасы.", 0.0, 25),
    ObjectiveDefinition("break_through", "Пробить путь",
                        "Заставить противников отступить; добыча не является главной целью.", .38, 14),
    ObjectiveDefinition("hold_ground", "Удержать место",
                        "Не отдать позицию и вынудить противников прекратить натиск.", .26, 18),
    ObjectiveDefinition("withdraw", "Оторваться",
                        "Искать выход из боя с первого обмена и сохранить оставшиеся силы.", 0.0, 0),
)

_STANCE_BY_ID = {row.definition_id: row for row in STANCES}
_OBJECTIVE_BY_ID = {row.definition_id: row for row in OBJECTIVES}
_VESSEL_SCHOOL = {
    "dantian": combat_forms.QI,
    "bones": combat_forms.BODY,
    "blood": combat_forms.BLOOD,
}
_FORM_SFX = {
    "thread_of_qi": "sfx.technique_soft",
    "iron_stance": "sfx.guard_low",
    "red_rush": "sfx.rush_low",
    "bandit_road_press": "sfx.hit_low",
}


def _uses_line(max_uses: int) -> str:
    if max_uses == 1:
        return "1 раз за бой"
    if max_uses > 1:
        return f"до {max_uses} раз за бой"
    return "без лимита применений"


def _move_cost_line(form: combat_forms.MoveDefinition) -> str:
    parts = [f"{form.breath} дыхания" if form.breath else "без расхода дыхания"]
    if form.resource:
        school = combat_forms.school(form.school_id)
        parts.append(f"{form.resource} {school.resource_name.lower()}")
    if form.cooldown and form.max_uses != 1:
        parts.append(f"откат {form.cooldown}")
    parts.append(_uses_line(form.max_uses))
    return " · ".join(parts)


def _condition_line(technique_id: str, form: combat_forms.MoveDefinition,
                    authored: str) -> str:
    """Keep upgrade-sensitive requirements numeric and truthful."""
    if technique_id in {"thread_of_qi", "iron_stance", "red_rush"}:
        return authored
    if form.needs_target_hp_below:
        return f"Тело цели не выше {int(round(form.needs_target_hp_below * 100))}%."
    if form.needs_hp_below:
        return f"Своё тело не выше {int(round(form.needs_hp_below * 100))}%."
    if form.needs_resource:
        school = combat_forms.school(form.school_id)
        resource = school.resource_name if school is not None else "ресурса"
        return f"Нужно {form.needs_resource} {resource.lower()}."
    return authored


def _technique_details(technique_id: str, form: combat_forms.MoveDefinition,
                       reason: str) -> dict:
    counters = {
        "thread_of_qi": "Не наносит урон. Полученная защита расходуется входящими попаданиями.",
        "iron_stance": "Не наносит урон. Повторяется только после отката.",
        "red_rush": "Попадание смягчают защита и блок; уворот отменяет его полностью.",
    }
    return {
        "when": "Приём проверяется по порядку связки и выполняется, когда доступен.",
        "hits": form.line,
        "counter": counters.get(technique_id, "Защита и реакция цели применяются к каждому попаданию."),
        "availability": reason or "Сейчас доступен.",
    }


def _entry_cost(build, stored: float) -> dict:
    if build.vessel_id == "dantian":
        amount = 10 if "thread_of_qi" in build.technique_ids else 20
        enough = stored >= amount
        return {
            "resource": "Ци", "amount": amount,
            "line": (f"При вступлении будет потрачено {amount} Ци из даньтяня."
                     if enough else
                     f"Для усиления нужно {amount} Ци; сейчас {int(stored)}. Бой возможен без усиления."),
            "available": enough,
        }
    if build.vessel_id == "blood":
        amount = int(stored)
        return {
            "resource": "жар", "amount": amount,
            "line": (f"При вступлении будет потрачен весь жар: {amount}." if amount
                     else "Жар не разожжён: усиления крови не будет."),
            "available": True,
        }
    if build.vessel_id == "bones":
        return {
            "resource": "закалка", "amount": 0,
            "line": "Закалка и рубцы не расходуются в бою.",
            "available": True,
        }
    return {
        "resource": "", "amount": 0,
        "line": "Основание не выбрано: отдельного расхода нет.",
        "available": True,
    }


def _resource_view(build, hero_stats: dict | None, supplies: int | None,
                   injured: bool, safe_training: bool = False) -> list[dict]:
    rows: list[dict] = []
    if hero_stats is not None:
        detail = "рана учтена" if injured else "без раны"
        rows.append({"name": "Тело в бою", "value": int(hero_stats.get("hp", 0)),
                     "detail": detail})
    if supplies is not None:
        rows.append({"name": "Припасы", "value": int(supplies),
                     "detail": ("в учебном бою не теряются" if safe_training
                                else "поражение отнимет 25")})
    loop = build.loop
    if loop is not None:
        detail = ""
        if build.vessel_id == "bones":
            detail = f"рубцов: {int(loop.scars)}"
        elif build.vessel_id == "blood":
            detail = f"действует ещё {int(max(0.0, getattr(loop, 'window_days', 0.0)))} д."
        rows.append({"name": loop.resource_name.capitalize(), "value": int(loop.stored),
                     "detail": detail})
    return rows


def _enemy_preview(name: str, stage: int, comparison: str, profile=None) -> dict:
    if not name:
        return {}
    stage_names = {1: "первая", 2: "вторая", 3: "третья"}
    stage_line = stage_names.get(stage, str(stage))
    return {
        "name": name,
        "type": getattr(profile, "public_type", "дорожный заслон"),
        "threat": f"Угроза: {stage_line} ступень",
        "comparison": comparison or "сравнение сил неизвестно",
        "known": list(getattr(profile, "known", (
            "Люди удерживают дорогу и давят короткими атаками.",
            "Победа, прорыв и отход дают разные последствия.",
        ))),
        "unknown": getattr(
            profile, "unknown",
            "Точный запас дыхания и предел стойкости неизвестны."),
    }


def _objective_view(row: ObjectiveDefinition, safe_training: bool = False) -> dict:
    description = row.description
    if safe_training:
        success_line = "Учебный исход: тело и припасы не меняются."
        failure_line = "Проигрыш безопасен; награда не выдаётся."
        description = {
            "defeat": "Довести учебный бой до победы. Припасов за него не дают.",
            "break_through": "Вынудить ученика уступить путь, не доводя бой до полного истощения.",
            "hold_ground": "Удержать позицию и вынудить ученика прекратить натиск.",
            "withdraw": "Отработать выход из боя. Награды за отход нет.",
        }[row.definition_id]
    elif row.definition_id == "withdraw":
        success_line = "Отход: без добычи; припасы не меняются."
        failure_line = "После решения об отходе бой не продолжается."
    else:
        success_line = (f"Успех: +{row.supplies_on_success} припасов."
                        if row.supplies_on_success else "Успех: добычи нет.")
        failure_line = "Поражение: −25 припасов и рана."
    return {
        "id": row.definition_id,
        "name": row.name,
        "description": description,
        "successLine": success_line,
        "failureLine": failure_line,
        "noRetreat": row.definition_id == "hold_ground",
        "immediateRetreat": row.definition_id == "withdraw",
    }


def preparation_view(build, *, hero_stats: dict | None = None,
                     supplies: int | None = None, injured: bool = False,
                     enemy_name: str = "", enemy_stage: int = 0,
                     comparison: str = "", enemy_profile=None,
                     safe_training: bool = False) -> dict:
    loop = build.loop
    stored = float(loop.stored) if loop is not None else 0.0
    scars = int(loop.scars) if loop is not None else 0
    dantian_base = 10 if "thread_of_qi" in build.technique_ids else 20
    rows = []
    for technique_id in build.technique_ids:
        definition = techniques.combat_technique(technique_id)
        base = techniques.technique(technique_id)
        if definition is None or base is None:
            continue
        form = build.combat_form(technique_id)
        if form is None:
            continue
        available = technique_id not in build.flawed_techniques
        reason = ""
        if available and technique_id == "thread_of_qi" and stored < 10:
            available, reason = False, "В даньтяне меньше 10 единиц Ци."
        elif available and technique_id == "iron_stance" and scars < 1:
            available, reason = False, "Нет полностью зажившего рубца."
        elif available and technique_id == "red_rush" and stored <= 0:
            available, reason = False, "Жар крови не разожжён."
        elif (available and build.vessel_id == "dantian"
              and form.school_id == combat_forms.QI
              and max(dantian_base, form.resource) > stored):
            available, reason = (
                False,
                f"Нужно {max(dantian_base, form.resource)} Ци; сейчас {int(stored)}.")
        elif (available and build.vessel_id == "blood"
              and form.school_id == combat_forms.BLOOD
              and form.resource > stored):
            available, reason = (
                False,
                f"Нужно {form.resource} жара; сейчас {int(stored)}.")
        elif not available:
            reason = "Неполная версия техники ненадёжна для подготовки к бою."
        progress = build.technique_progress.view(technique_id)
        form_school = combat_forms.school(form.school_id)
        rows.append({
            "id": technique_id,
            "name": base.name,
            "role": definition.role,
            "condition": _condition_line(technique_id, form, definition.condition),
            "effect": form.line,
            "cost": _move_cost_line(form),
            "breathCost": form.breath,
            "resourceCost": form.resource,
            "resourceName": form_school.resource_name if form_school is not None else "",
            "maxUses": form.max_uses,
            "maxBreathCost": form.breath * max(1, form.max_uses),
            "maxResourceCost": form.resource * max(1, form.max_uses),
            "details": _technique_details(technique_id, form, reason),
            "available": available,
            "reason": reason,
            "selectedByDefault": available,
            "masteryLevel": progress["level"],
            "masteryName": progress["levelName"],
            "masteryProgress": progress["progress"],
            "chosenUpgrades": [row["name"] for row in progress["upgrades"]
                               if row["chosen"]],
        })
    entry_cost = _entry_cost(build, stored)
    school_id = _VESSEL_SCHOOL.get(build.vessel_id, combat_forms.BODY)
    fallback = combat_forms.basic_move(school_id)
    return {
        "stances": [{
            "id": row.definition_id, "name": row.name,
            "description": row.description,
            "retreatBelow": int(round(row.retreat_below * 100)),
            "retreatLine": f"Отступление при {int(round(row.retreat_below * 100))}% тела.",
        } for row in STANCES],
        "objectives": [_objective_view(row, safe_training) for row in OBJECTIVES],
        "techniques": rows,
        "maxTechniques": MAX_PREPARED_TECHNIQUES,
        "orderRule": "Первый доступный приём в связке выполняется первым.",
        "fallback": {
            "id": fallback.definition_id,
            "name": fallback.name,
            "effect": fallback.line,
            "cost": _move_cost_line(fallback),
            "rule": "Выполняется, когда ни один выбранный приём сейчас недоступен.",
        },
        "entryCost": entry_cost,
        "resourceCommitment": entry_cost["line"],
        "resources": _resource_view(
            build, hero_stats, supplies, injured, safe_training),
        "enemy": _enemy_preview(enemy_name, enemy_stage, comparison, enemy_profile),
    }


def reserve_combat_seed(rng) -> str:
    """Consume one value from the named world stream before preparation."""
    return f"mecultivate-combat-{rng.randint(0, (1 << 63) - 1):016x}"


def resolve_bandit_fight(*, seed: str, build, hero_stats: dict, enemy_name: str,
                         enemy_stage: int, enemy_path: str, enemy_stats: dict,
                         stance_id: str, objective_id: str,
                         prepared_ids: tuple[str, ...]) -> tuple[dict, FightResolution, float, str]:
    legacy_profile = SimpleNamespace(
        name=enemy_name, stage=enemy_stage, school_id=enemy_path,
        stats=enemy_stats,
        loadout=(("bandit_road_press", "iron_palm")
                 if enemy_path == combat_forms.BODY else
                 (combat_forms.basic_move(enemy_path).definition_id,)),
        resource=0, appearance_id="shadow", background_id="bamboo")

    return resolve_fight(
        seed=seed, build=build, hero_stats=hero_stats,
        enemy_profile=legacy_profile, encounter_id="legacy:road_bandits",
        stance_id=stance_id, objective_id=objective_id,
        prepared_ids=prepared_ids, safe_training=False)


def resolve_fight(*, seed: str, build, hero_stats: dict, enemy_profile,
                  encounter_id: str, stance_id: str, objective_id: str,
                  prepared_ids: tuple[str, ...],
                  safe_training: bool = False) -> tuple[dict, FightResolution, float, str]:
    """Resolve any authored encounter profile through the production resolver."""
    stance = _STANCE_BY_ID.get(stance_id)
    chosen_objective = _OBJECTIVE_BY_ID.get(objective_id)
    if stance is None or chosen_objective is None:
        raise ValueError("Unknown combat stance or objective")
    if not seed:
        raise ValueError("Combat seed must be reserved before resolution")

    available = {row["id"] for row in preparation_view(build)["techniques"]
                 if row["available"]}
    selected = tuple(dict.fromkeys(prepared_ids))
    if len(selected) > MAX_PREPARED_TECHNIQUES or any(row not in available for row in selected):
        raise ValueError("Unavailable combat technique in preparation")

    school_id = _VESSEL_SCHOOL.get(build.vessel_id, combat_forms.BODY)
    for technique_id in selected:
        form = build.combat_form(technique_id)
        if form is None or (form.school_id and form.school_id != school_id):
            raise ValueError("Combat technique has no compatible production form")

    stats = dict(hero_stats)
    stats["attack"] = max(1, int(stats.get("attack", 1)) + stance.attack_delta)
    stats["defense"] = max(0, int(stats.get("defense", 0)) + stance.defense_delta)
    stats["speed"] = max(1, int(stats.get("speed", 1)) + stance.speed_delta)
    required_resource = max(
        (build.combat_form(technique_id).resource for technique_id in selected),
        default=0,
    )
    spent, spend_note = build.spend_for_combat(required_resource)

    hero_loadout = list(selected)
    basic_id = combat_forms.basic_move(school_id).definition_id
    if basic_id not in hero_loadout and len(hero_loadout) < MAX_PREPARED_TECHNIQUES:
        hero_loadout.append(basic_id)
    hero_overrides = {technique_id: build.combat_form(technique_id)
                      for technique_id in selected}
    hero = _fighter_from_stats(
        HERO_ID, "Ты", school_id, tuple(hero_loadout), stats,
        resource=spent,
        move_overrides=hero_overrides,
        retreat_below=(1.01 if chosen_objective.definition_id == "withdraw"
                       else 0.0 if chosen_objective.definition_id == "hold_ground"
                       else stance.retreat_below),
    )

    enemy_school = (enemy_profile.school_id
                    if combat_forms.school(enemy_profile.school_id)
                    else combat_forms.BODY)
    enemy_loadout = list(enemy_profile.loadout)
    enemy = _fighter_from_stats(
        ENEMY_ID, enemy_profile.name, enemy_school,
        tuple(enemy_loadout),
        dict(enemy_profile.stats), resource=float(enemy_profile.resource),
        yield_below=chosen_objective.enemy_yields_below,
    )
    raw_record = combat_resolver.duel(hero, enemy, seed)
    record, resolution = _presentation_record(
        raw_record, enemy_profile.name, stance, chosen_objective, selected,
        spent, spend_note, encounter_id=encounter_id,
        background_id=enemy_profile.background_id,
        appearance_id=enemy_profile.appearance_id,
        safe_training=safe_training)
    return record, resolution, spent, spend_note


def _fighter_from_stats(fighter_id: str, name: str, school_id: str,
                        loadout: tuple[str, ...], stats: dict, *,
                        resource: float, retreat_below: float = 0.0,
                        yield_below: float = 0.0,
                        move_overrides: dict | None = None) -> combat_resolver.Fighter:
    definition = combat_forms.school(school_id)
    return combat_resolver.make_fighter(
        fighter_id, name, school_id, loadout,
        max_hp=max(1, float(stats.get("hp", definition.hp))),
        resource=max(0.0, float(resource)),
        guard=max(0, float(stats.get("defense", definition.guard))),
        speed_bonus=int(stats.get("speed", definition.speed)) - definition.speed,
        power_bonus=float(stats.get("attack", 14)) - 14.0,
        retreat_below=retreat_below,
        yield_below=yield_below,
        move_overrides=move_overrides,
    )


def _presentation_record(raw: dict, enemy_name: str, stance: StanceDefinition,
                         chosen_objective: ObjectiveDefinition,
                         selected: tuple[str, ...], spent: float,
                         spend_note: str, *, encounter_id: str = "",
                         background_id: str = "bamboo",
                         appearance_id: str = "shadow",
                         safe_training: bool = False) -> tuple[dict, FightResolution]:
    hero_escaped = raw.get("retreated") == HERO_ID
    success = raw.get("winner") == HERO_ID and not hero_escaped
    if hero_escaped:
        result_id, title = "retreat", "Отступление удалось"
    elif success:
        result_id, title = "victory", "Заслон сломлен"
    elif raw.get("verdict") == "draw":
        result_id, title = "draw", "Бой истощил обе стороны"
    else:
        result_id, title = "defeat", "Пришлось уступить дорогу"
    if safe_training:
        title = {
            "retreat": "Учебный отход",
            "victory": "Учебный поединок выигран",
            "draw": "Поединок закончен",
            "defeat": "Учебный поединок проигран",
        }[result_id]

    actor_names = {HERO_ID: "Ты", ENEMY_ID: enemy_name, "": ""}
    events: list[dict] = []
    for source in raw["events"]:
        event = dict(source)
        actor_id = str(source.get("actor", ""))
        target_id = str(source.get("target", ""))
        move_id = str(source.get("moveId", ""))
        event["actorId"] = actor_id
        event["targetId"] = target_id
        event["actor"] = actor_names.get(actor_id, actor_id)
        event["target"] = actor_names.get(target_id, target_id)
        event["techniqueId"] = move_id
        world_contract = techniques.combat_technique(move_id)
        event["animationCue"] = (world_contract.animation_cue if world_contract
                                 else str(source.get("animation", source.get("type", ""))))
        event["vfxCue"] = (world_contract.vfx_cue if world_contract
                           else str(source.get("vfx", "")))
        event["sfxCue"] = (world_contract.sfx_cue if world_contract
                           else _FORM_SFX.get(move_id, ""))
        event.setdefault("text", "")
        events.append(event)

    record = dict(raw)
    record.update({
        "events": events,
        "stanceId": stance.definition_id,
        "stanceName": stance.name,
        "objectiveId": chosen_objective.definition_id,
        "objectiveName": chosen_objective.name,
        "preparedTechniqueIds": list(selected),
        # Stable presentation selectors. They are data, not Qt paths: another
        # frontend can render the same encounter with its own asset catalogue.
        "backgroundId": background_id,
        "heroAppearanceId": "fighter",
        "enemyAppearanceId": appearance_id,
        "encounterInstanceId": encounter_id,
        "result": result_id,
        "resultTitle": title,
        "turns": int(raw["exchanges"]),
        "heroHp": int(round(raw["left"]["hp"])),
        "heroMaxHp": int(round(raw["left"]["maxHp"])),
        "enemyHp": int(round(raw["right"]["hp"])),
        "enemyMaxHp": int(round(raw["right"]["maxHp"])),
        "spentResource": round(float(spent), 3),
        "spendNote": spend_note,
        "aftermath": "",
    })
    record["resultReasons"] = result_reasons(record)
    resolution = FightResolution(
        result_id=result_id,
        turns=int(raw["exchanges"]),
        hero_hp=float(raw["left"]["hp"]),
        hero_max_hp=float(raw["left"]["maxHp"]),
        hero_escaped=hero_escaped,
        success=success,
    )
    return record, resolution


def result_reasons(record: dict) -> list[str]:
    """Explain an outcome with at most three facts already present in the record."""
    events = list(record.get("events", ()))
    reasons: list[str] = []
    hero_hp = int(record.get("heroHp", 0))
    hero_max = max(1, int(record.get("heroMaxHp", 1)))
    enemy_hp = int(record.get("enemyHp", 0))
    enemy_max = max(1, int(record.get("enemyMaxHp", 1)))
    if record.get("result") == "victory":
        reasons.append(f"Противник потерял весь запас тела; у тебя осталось {hero_hp} из {hero_max}.")
    elif record.get("result") == "retreat":
        reasons.append(f"Отход сработал через {int(record.get('turns', 0))} обменов.")
    else:
        reasons.append(f"У тебя осталось {hero_hp} из {hero_max} тела; у противника — {enemy_hp} из {enemy_max}.")
    uses: dict[str, int] = {}
    names: dict[str, str] = {}
    for row in events:
        if row.get("type") != "move_start" or row.get("actorId") != HERO_ID:
            continue
        move_id = str(row.get("moveId", ""))
        uses[move_id] = uses.get(move_id, 0) + 1
        form = combat_forms.move(move_id)
        names[move_id] = str(row.get("moveName") or
                             (form.name if form is not None else move_id))
    if uses:
        move_id = max(uses, key=lambda key: (uses[key], key))
        reasons.append(f"Чаще всего сработал приём «{names[move_id]}»: {uses[move_id]} раз.")
    defenses = sum(1 for row in events
                   if row.get("actorId") == HERO_ID
                   and row.get("type") in {"block", "dodge", "guard"})
    if defenses:
        reasons.append(f"Защита или уход с линии сработали {defenses} раз.")
    return reasons[:3]


def combat_checkpoint(*, phase: str, record: dict, aftermath_applied: bool,
                      result: str, seed: str) -> dict:
    return {
        "schemaVersion": COMBAT_STATE_SCHEMA_VERSION,
        "phase": str(phase),
        "record": dict(record),
        "aftermathApplied": bool(aftermath_applied),
        "result": str(result),
        "seed": str(seed),
    }


def migrate_combat_checkpoint(payload: dict | None) -> dict:
    """Normalize schema 1 debug snapshots and the future schema 2 save field."""
    source = dict(payload or {})
    version = int(source.get("schemaVersion", 1))
    if version not in (1, COMBAT_STATE_SCHEMA_VERSION):
        raise ValueError("Unsupported combat checkpoint schema")
    phase = str(source.get("phase", ""))
    if phase not in {"", "prepare", "replay", "result"}:
        raise ValueError("Unknown combat phase in checkpoint")
    raw_record = source.get("record", {})
    if not isinstance(raw_record, dict):
        raise ValueError("Combat record must be an object")
    record = dict(raw_record)
    if version == 1 and phase in {"replay", "result"}:
        # Old records remain displayable by the old overlay.  They are never
        # recalculated, and restoration treats their already applied aftermath
        # as authoritative.
        record["legacyReplay"] = True
    default_applied = phase in {"replay", "result"}
    return combat_checkpoint(
        phase=phase,
        record=record,
        aftermath_applied=(default_applied or bool(source.get("aftermathApplied", False))),
        result=str(source.get("result", source.get("combat_result", ""))),
        seed=str(source.get("seed", "")),
    )


def objective(definition_id: str) -> ObjectiveDefinition:
    return _OBJECTIVE_BY_ID[definition_id]
