"""Versioned JSON codec for one complete MeCultivate world and life.

The codec performs no file I/O and imports no Qt types.  Content definitions
are rebuilt from their stable seed; every mutable runtime field is listed here
explicitly so adding state without a migration fails loudly.
"""

from __future__ import annotations

import copy
from dataclasses import dataclass
import math
from typing import Any

from core.mecultivate import (
    actors, breakthroughs, crafting, economy, encounters, endings, factions, jobs,
    relationships, situations, technique_progress,
)
from core.mecultivate.cultivation import BuildRuntime
from core.mecultivate.definitions import actor as actor_definition
from core.mecultivate.flaw_rules import (
    DevouringBloodRule, EmptyQiSeaRule, FlawRule, TornMeridiansRule,
)
from core.mecultivate.prototype_world import KnowledgeState, PressureRuntime, WorldTruth
from core.mecultivate.vessel_loops import BloodLoop, BonesLoop, DantianLoop, VesselLoop
from core.rng_streams import RngStreamRegistry


SCHEMA_VERSION = 5
CONTENT_VERSION = "mecultivate-sb5r-2026-09-09"
CONTENT_VERSION_V4 = "mecultivate-sb4-2026-09-08"
CONTENT_VERSION_V3 = "mecultivate-sb3-2026-09-08"
CONTENT_VERSION_V2 = "mecultivate-sb2-2026-09-07"
CONTENT_VERSION_V1 = "mecultivate-sb1-2026-09-07"
# Прежнее имя сохранено: на него ссылаются тесты SB2 и внешние отчёты.
LEGACY_CONTENT_VERSION = CONTENT_VERSION_V1
MAX_DEPTH = 64
MAX_CONTAINER_ITEMS = 200_000


class SaveGameError(ValueError):
    """A payload is not a valid save for this build."""


class SaveVersionError(SaveGameError):
    """A save was written by an unsupported schema."""


@dataclass(frozen=True)
class _ObjectContract:
    cls: type
    fields: tuple[str, ...]


def _contract(cls: type, *fields: str) -> _ObjectContract:
    return _ObjectContract(cls, tuple(fields))


# Only mutable runtime objects belong here.  Immutable authored definitions do
# not enter a save; ActorRuntime stores a stable definition reference instead.
_CONTRACTS = {
    "breakthrough_attempt": _contract(
        breakthroughs.Attempt, "stage_index", "aids", "known_risk",
        "hidden_risk", "days_needed", "days_done", "phase", "retreated"),
    "breakthrough_state": _contract(
        breakthroughs.BreakthroughState, "stage_index", "attempt", "history",
        "ready_after_day", "used_aids", "benefit_receipts"),
    "build": _contract(
        BuildRuntime, "flaw_id", "vessel_id", "principle_ids", "principle_cap",
        "locked", "loop", "rule", "found_vessels", "technique_ids",
        "flawed_techniques", "insight", "technique_progress"),
    "technique_progress": _contract(
        technique_progress.TechniqueProgress, "technique_id", "source_id",
        "quality", "experience", "upgrades"),
    "technique_ledger": _contract(
        technique_progress.TechniqueLedger, "records", "observed_sources",
        "credited_combats"),
    "encounter_instance": _contract(
        encounters.EncounterInstance, "instance_id", "definition_id", "location_id",
        "world_generation", "status", "offered_day", "next_available_day",
        "reward_claimed", "seed", "combats", "result_id"),
    "encounter_ledger": _contract(
        encounters.EncounterLedger, "instances", "serial", "active_id",
        "outcome_receipts", "combat_count"),
    "vessel": _contract(VesselLoop, "stored", "scars", "produced_days", "techniques"),
    "dantian": _contract(
        DantianLoop, "stored", "scars", "produced_days", "techniques", "_warned_full"),
    "bones": _contract(BonesLoop, "stored", "scars", "produced_days", "techniques"),
    "blood": _contract(
        BloodLoop, "stored", "scars", "produced_days", "techniques",
        "window_days", "spent_total"),
    "flaw_rule": _contract(FlawRule),
    "empty_qi_rule": _contract(EmptyQiSeaRule, "leaked"),
    "torn_meridians_rule": _contract(
        TornMeridiansRule, "continuous_days", "tears", "_pending_injury"),
    "devouring_blood_rule": _contract(
        DevouringBloodRule, "debt", "fed_days", "bitten_days"),
    "pressure": _contract(
        PressureRuntime, "definition_id", "target_id", "arrival_day", "result"),
    "world_truth": _contract(WorldTruth, "opportunity_status", "pressures"),
    "knowledge": _contract(
        KnowledgeState, "opportunity_state", "known_rumors", "verified_rumors",
        "found_clues", "finished_talks", "discovery_source", "known_world_changes"),
    "actor_leg": _contract(
        actors.ActorLeg, "leg_id", "purpose", "from_place_id", "destination_id",
        "depart_day", "arrive_day", "status"),
    "actor_runtime": _contract(
        actors.ActorRuntime, "definition", "pressure_id", "target_id", "arrival_day",
        "pressure_result", "current_place_id", "present_until_day", "met",
        "meeting_resolved", "known_facets", "meeting_choice", "meeting_phase",
        "known_where", "known_agenda", "home_place_id", "last_place_id", "leg",
        "agenda_revision", "agenda_cursor", "competition_count", "active"),
    "actor_roster": _contract(actors.ActorRoster, "actors", "_by_pressure"),
    "actor_memory": _contract(
        relationships.ActorMemory, "cause_id", "day", "text", "weight"),
    "obligation": _contract(
        relationships.Obligation, "obligation_id", "actor_id", "description",
        "due_day", "call_place_id", "state", "called_day", "expires_day"),
    "relationship": _contract(
        relationships.RelationshipRuntime, "actor_id", "trust", "respect", "fear",
        "pursuit_heat", "pursuit_state", "pursuit_due_day", "pursuit_events",
        "memories", "obligations"),
    "relationship_ledger": _contract(relationships.RelationshipLedger, "_relations"),
    "faction": _contract(
        factions.FactionRuntime, "definition_id", "standing", "known", "facts",
        "memories", "causes"),
    "faction_ledger": _contract(factions.FactionLedger, "_rows"),
    "stock_lot": _contract(
        economy.StockLot, "lot_id", "resource_id", "quantity", "quality",
        "origin_place_id", "producer_id", "owner_id", "created_day",
        "reservations", "history"),
    "standing_order": _contract(
        economy.StandingOrder, "producer_id", "units_per_cycle", "accrued",
        "placed_day", "last_cycle_day"),
    "economy_ledger": _contract(
        economy.EconomyLedger, "lots", "serial", "next_production",
        "next_consumption", "next_shipment", "order", "shortage_days",
        "produced_units", "start_units", "shipped_units", "retired_lots",
        "shortages", "recoveries", "sinks"),
    "crafted_item": _contract(
        crafting.CraftedItem, "item_uid", "item_id", "recipe_id", "quality",
        "flawed", "made_day", "station", "maker", "owner_id", "origin"),
    "craft_process": _contract(
        crafting.CraftProcess, "recipe_id", "mode", "form", "days_done",
        "days_needed", "units", "substituted", "reservation_id", "reserved",
        "origin", "roll", "margin", "maker", "station_place_id", "paid_supplies"),
    "craft_ledger": _contract(
        crafting.CraftLedger, "known", "understanding", "clean_counts", "items",
        "process", "serial", "started", "finished", "flawed", "spoiled",
        "commissions", "batches", "interruptions", "used"),
    "life_record": _contract(
        endings.LifeRecord, "index", "ending_id", "days", "stage_index",
        "vessel_id", "principles", "transfer_id"),
    "life_ledger": _contract(
        endings.LifeLedger, "index", "history", "pending_ending", "carried",
        "carried_note"),
    "job_ledger": _contract(
        jobs.JobLedger, "levels", "experience", "current", "pending_supplies",
        "paid_toward_unit", "days_worked", "earned", "levels_taken", "extra"),
    "situation_director": _contract(
        situations.SituationDirector, "next_day", "pending_id", "pending_cause",
        "last_day", "occurrences", "cooldowns", "interruptions", "triggered",
        "resolved", "cancelled", "blocked_ids", "outcomes", "history"),
}

_TYPE_BY_CLASS = {row.cls: name for name, row in _CONTRACTS.items()}


_STATE_FIELDS = (
    "day", "tick_remainder", "time_scale", "paused", "expired", "season",
    "x", "y", "destination", "route_waypoints", "moving", "arrival_serial",
    "arrival_feedback", "start_age_days", "age_days", "lifespan_expectation_days",
    "starting_remaining_days", "body", "supplies", "upkeep_owed", "hungry_days",
    "hungry_days_total", "pack_bonus", "bought_goods", "journey_experience_days",
    "injury_days", "mount", "_vessel_speed", "selected_place_id", "known_places",
    "breakthrough", "codex_seen", "build", "flaw_offer_order", "explored_cells",
    "trail", "seen_waypoints", "personal_log", "world_truth", "knowledge", "actors",
    "relationships", "actor_encounter_count", "actor_travel_legs",
    "actor_competitions", "actor_competitions_won", "actor_debts_honored",
    "actor_debts_broken", "actor_debts_released", "actor_pursuit_events", "factions",
    "economy", "economy_day", "economy_shares", "economy_share_units",
    "economy_purchases", "economy_deliveries", "economy_order_units", "crafting",
    "craft_road_days", "craft_road_quality", "lives", "jobs",
    "faction_contexts_opened", "faction_standing_changes", "faction_situations",
    "situations", "activity", "activity_progress", "completed_activities",
    "paid_activities", "activity_mastery_xp", "activity_completion_counts",
    "activity_milestones_claimed", "activity_effects", "activity_runs_started",
    "activity_receipts", "conditioning_level", "sect_admitted",
    "spring_reserve", "meditation_attempts", "flaw_understood", "body_tempering",
    "body_answer_found", "encounters", "encounter_warned", "encounter_resolved",
    "encounter_choice", "combat_result", "combat_phase", "combat_record",
    "combat_seed", "combat_aftermath_applied", "notice", "ending", "summary",
    "real_seconds", "real_seconds_moving", "real_seconds_activity",
    "real_seconds_paused", "routes_set", "routes_changed", "days_since_note",
    "longest_quiet_days", "first_rumor_id", "first_rumor_day",
)

_CONSTRUCTED_FIELDS = {
    "seed", "lifespan_years", "base_upkeep_per_day", "province_mode", "rng",
    "province", "map_places", "map_opportunities", "map_rumors", "map_clues",
    "map_waypoints", "map_pressures", "map_roads", "map_terrain_areas",
    "map_start_position", "map_encounter_position",
}


def _world_contract(state) -> dict:
    province = state.province
    if province is None:
        return {"revision": 0, "layout": "prototype", "origin": ""}
    return {
        "revision": int(province.revision),
        "layout": str(province.layout_id),
        "origin": str(province.origin_id),
        "chunks": [row.definition.definition_id for row in province.chunks],
    }


def _encode(value: Any, depth: int = 0) -> Any:
    if depth > MAX_DEPTH:
        raise SaveGameError("Состояние сохранения вложено слишком глубоко.")
    if isinstance(value, float) and not math.isfinite(value):
        raise SaveGameError("Состояние содержит недопустимое число.")
    if value is None or isinstance(value, (bool, int, float, str)):
        return value
    if isinstance(value, list):
        _check_count(value)
        return [_encode(row, depth + 1) for row in value]
    if isinstance(value, tuple):
        _check_count(value)
        return {"$tuple": [_encode(row, depth + 1) for row in value]}
    if isinstance(value, set):
        _check_count(value)
        return {"$set": [_encode(row, depth + 1)
                         for row in sorted(value, key=repr)]}
    if isinstance(value, frozenset):
        _check_count(value)
        return {"$frozenset": [_encode(row, depth + 1)
                               for row in sorted(value, key=repr)]}
    if isinstance(value, dict):
        _check_count(value)
        if not all(isinstance(key, str) for key in value):
            raise SaveGameError("У словаря состояния найден нестабильный ключ.")
        return {key: _encode(row, depth + 1) for key, row in value.items()}
    if isinstance(value, actors.ActorRuntime):
        name = "actor_runtime"
        contract = _CONTRACTS[name]
        fields = {}
        for field in contract.fields:
            raw = value.actor_id if field == "definition" else getattr(value, field)
            fields[field] = ({"$actor": raw} if field == "definition"
                             else _encode(raw, depth + 1))
        _assert_object_shape(value, contract)
        return {"$type": name, "fields": fields}
    name = _TYPE_BY_CLASS.get(type(value))
    if name is None:
        raise SaveGameError(f"Состояние содержит незаявленный тип: {type(value).__name__}.")
    contract = _CONTRACTS[name]
    _assert_object_shape(value, contract)
    return {"$type": name, "fields": {
        field: _encode(getattr(value, field), depth + 1) for field in contract.fields
    }}


def _decode(value: Any, depth: int = 0) -> Any:
    if depth > MAX_DEPTH:
        raise SaveGameError("Состояние сохранения вложено слишком глубоко.")
    if isinstance(value, float) and not math.isfinite(value):
        raise SaveGameError("Сохранение содержит недопустимое число.")
    if value is None or isinstance(value, (bool, int, float, str)):
        return value
    if isinstance(value, list):
        _check_count(value)
        return [_decode(row, depth + 1) for row in value]
    if not isinstance(value, dict):
        raise SaveGameError("В сохранении найден неподдерживаемый тип значения.")
    _check_count(value)
    if set(value) == {"$tuple"}:
        return tuple(_decode(row, depth + 1) for row in _list(value["$tuple"]))
    if set(value) == {"$set"}:
        return set(_decode(row, depth + 1) for row in _list(value["$set"]))
    if set(value) == {"$frozenset"}:
        return frozenset(_decode(row, depth + 1) for row in _list(value["$frozenset"]))
    if "$actor" in value:
        if set(value) != {"$actor"} or not isinstance(value["$actor"], str):
            raise SaveGameError("Повреждена ссылка на определение человека.")
        definition = actor_definition(value["$actor"])
        if definition is None:
            raise SaveGameError(f"Неизвестный человек в сохранении: {value['$actor']}.")
        return definition
    if "$type" not in value:
        if any(key.startswith("$") for key in value):
            raise SaveGameError("В сохранении найден неизвестный служебный тег.")
        return {str(key): _decode(row, depth + 1) for key, row in value.items()}
    if set(value) != {"$type", "fields"} or not isinstance(value["$type"], str):
        raise SaveGameError("Повреждена запись объекта сохранения.")
    contract = _CONTRACTS.get(value["$type"])
    fields = value["fields"]
    if contract is None or not isinstance(fields, dict):
        raise SaveGameError(f"Неизвестный тип объекта: {value.get('$type', '')}.")
    if set(fields) != set(contract.fields):
        raise SaveGameError(f"Неверный набор полей объекта {value['$type']}.")
    instance = object.__new__(contract.cls)
    for field in contract.fields:
        object.__setattr__(instance, field, _decode(fields[field], depth + 1))
    return instance


def _check_count(value) -> None:
    if len(value) > MAX_CONTAINER_ITEMS:
        raise SaveGameError("Сохранение превышает допустимый размер контейнера.")


def _list(value) -> list:
    if not isinstance(value, list):
        raise SaveGameError("Повреждён контейнер сохранения.")
    _check_count(value)
    return value


def _assert_object_shape(value, contract: _ObjectContract) -> None:
    actual = set(vars(value))
    expected = set(contract.fields)
    if actual != expected:
        missing = sorted(expected - actual)
        extra = sorted(actual - expected)
        raise SaveGameError(
            f"Изменился контракт {type(value).__name__}: missing={missing}, extra={extra}.")


def _rng_payload(registry: RngStreamRegistry) -> dict:
    return {
        "rootSeed": registry.root_seed,
        "algorithmVersion": registry.algorithm_version,
        "streams": {
            name: {
                "algorithmVersion": stream.algorithm_version,
                "operationCount": stream.operation_count,
                "state": _encode(stream.getstate()),
            }
            for name, stream in sorted(registry._streams.items())
        },
    }


def _restore_rng(payload: dict, seed: str) -> RngStreamRegistry:
    if not isinstance(payload, dict) or set(payload) != {
            "rootSeed", "algorithmVersion", "streams"}:
        raise SaveGameError("Повреждён раздел случайности.")
    if payload["rootSeed"] != seed or not isinstance(payload["streams"], dict):
        raise SaveGameError("Сохранение случайности относится к другому миру.")
    algorithm = payload["algorithmVersion"]
    if type(algorithm) is not int or algorithm < 1:
        raise SaveGameError("Повреждена версия алгоритма случайности.")
    registry = RngStreamRegistry(seed, algorithm)
    for name, raw in payload["streams"].items():
        if not isinstance(name, str) or not isinstance(raw, dict) or set(raw) != {
                "algorithmVersion", "operationCount", "state"}:
            raise SaveGameError("Повреждён именованный поток случайности.")
        stream = registry.stream(name)
        stream_algorithm = raw["algorithmVersion"]
        operation_count = raw["operationCount"]
        if type(stream_algorithm) is not int or type(operation_count) is not int:
            raise SaveGameError("Повреждены счётчики именованного потока.")
        if stream_algorithm != stream.algorithm_version:
            raise SaveVersionError(f"Не поддерживается алгоритм потока {name}.")
        if operation_count < 0:
            raise SaveGameError("Счётчик именованного потока не может быть отрицательным.")
        try:
            stream.setstate(_decode(raw["state"]))
        except (TypeError, ValueError) as exc:
            raise SaveGameError(f"Повреждено состояние потока {name}.") from exc
        stream.operation_count = operation_count
    return registry


def _number(value: Any, name: str, *, minimum: float | None = None) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise SaveGameError(f"Поле «{name}» должно быть числом.")
    number = float(value)
    if not math.isfinite(number) or (minimum is not None and number < minimum):
        raise SaveGameError(f"Поле «{name}» имеет недопустимое значение.")
    return number


def _validate_loaded_state(state) -> None:
    _number(state.day, "день", minimum=0)
    _number(state.tick_remainder, "остаток тика", minimum=0)
    _number(state.age_days, "возраст", minimum=0)
    _number(state.lifespan_expectation_days, "ожидаемый срок", minimum=1)
    _number(state.starting_remaining_days, "начальный остаток", minimum=1)
    _number(state.body, "тело", minimum=0)
    _number(state.supplies, "припасы", minimum=0)
    _number(state.x, "координата x")
    _number(state.y, "координата y")
    if type(state.paused) is not bool or type(state.moving) is not bool:
        raise SaveGameError("Повреждены флаги хода времени.")
    if not isinstance(state.route_waypoints, list):
        raise SaveGameError("Повреждён маршрут.")
    for point in state.route_waypoints:
        if not isinstance(point, tuple) or len(point) != 2:
            raise SaveGameError("Повреждена точка маршрута.")
        _number(point[0], "точка маршрута x")
        _number(point[1], "точка маршрута y")
    if state.destination is not None:
        if not isinstance(state.destination, tuple) or len(state.destination) != 2:
            raise SaveGameError("Повреждена цель пути.")
        _number(state.destination[0], "цель пути x")
        _number(state.destination[1], "цель пути y")
    if not isinstance(state.known_places, set) or not all(
            isinstance(row, str) for row in state.known_places):
        raise SaveGameError("Повреждены знания о местах.")

    place_ids = {row.definition_id for row in state.map_places}
    if not state.known_places <= place_ids:
        raise SaveGameError("Сохранение ссылается на неизвестное место.")
    if state.selected_place_id and state.selected_place_id not in place_ids:
        raise SaveGameError("Выбранное место отсутствует в этой версии карты.")
    if not isinstance(state.encounters, encounters.EncounterLedger):
        raise SaveGameError("Повреждён реестр встреч.")
    if state.encounters.active_id and state.encounters.active_id not in state.encounters.instances:
        raise SaveGameError("Активная встреча отсутствует в реестре.")
    for key, row in state.encounters.instances.items():
        if key != row.instance_id or encounters.encounter(row.definition_id) is None:
            raise SaveGameError("В сохранении найдена неизвестная встреча.")
        if row.status not in {encounters.AVAILABLE, encounters.ACTIVE,
                              encounters.COOLDOWN, encounters.RESOLVED}:
            raise SaveGameError("У встречи неизвестное состояние.")
    try:
        state.presentation()
    except (AttributeError, KeyError, TypeError, ValueError, ZeroDivisionError) as exc:
        raise SaveGameError("Состояние мира не прошло игровую проверку.") from exc


def encode_state(state) -> dict:
    """Return a JSON-compatible, complete save payload."""
    actual = set(vars(state))
    expected = set(_STATE_FIELDS) | _CONSTRUCTED_FIELDS
    if actual != expected:
        missing = sorted(expected - actual)
        extra = sorted(actual - expected)
        raise SaveGameError(
            f"Изменился корневой контракт состояния: missing={missing}, extra={extra}.")
    runtime = {field: _encode(getattr(state, field)) for field in _STATE_FIELDS}
    # A loaded game always opens paused.  Storing that canonical state also
    # makes save -> load -> save stable.
    runtime["paused"] = True
    return {
        "schemaVersion": SCHEMA_VERSION,
        "contentVersion": CONTENT_VERSION,
        "game": "mecultivate",
        "configuration": {
            "seed": state.seed,
            "lifespanYears": state.lifespan_years,
            "baseUpkeepPerDay": state.base_upkeep_per_day,
            "provinceMode": state.province_mode,
        },
        "worldContract": _world_contract(state),
        "rng": _rng_payload(state.rng),
        "runtime": runtime,
    }


def _migrate_v1_to_v2(payload: dict) -> dict:
    """Add explicit stage receipts without taking or duplicating old gains."""
    if payload.get("contentVersion") != LEGACY_CONTENT_VERSION:
        raise SaveVersionError("Старая схема относится к неизвестной версии содержимого.")
    migrated = copy.deepcopy(payload)
    runtime = migrated.get("runtime")
    configuration = migrated.get("configuration")
    if not isinstance(runtime, dict) or not isinstance(configuration, dict):
        raise SaveGameError("Повреждены данные старого сохранения.")
    breakthrough = runtime.get("breakthrough")
    if (not isinstance(breakthrough, dict)
            or breakthrough.get("$type") != "breakthrough_state"
            or not isinstance(breakthrough.get("fields"), dict)):
        raise SaveGameError("Повреждено состояние прорыва старого сохранения.")
    fields = breakthrough["fields"]
    expected = {"stage_index", "attempt", "history", "ready_after_day", "used_aids"}
    if set(fields) != expected:
        raise SaveGameError("Неверный контракт прорыва старого сохранения.")
    stage_index = fields.get("stage_index")
    body_tempering = runtime.get("body_tempering")
    lifespan = runtime.get("lifespan_expectation_days")
    lifespan_years = configuration.get("lifespanYears")
    if (type(stage_index) is not int or type(body_tempering) is not int
            or isinstance(lifespan, bool) or not isinstance(lifespan, (int, float))
            or type(lifespan_years) is not int):
        raise SaveGameError("Повреждены legacy-поля ступени или срока жизни.")

    receipts: list[str] = []
    base_lifespan = lifespan_years * 365
    if body_tempering > 0:
        receipts.append(breakthroughs.LEGACY_BODY_TEMPERING_RECEIPT)
        if lifespan >= base_lifespan + 10 * 365:
            receipts.append(breakthroughs.LEGACY_BODY_LIFESPAN_RECEIPT)

    if stage_index >= 1:
        tempering = breakthroughs.stage_benefit_receipt("tempering")
        legacy_credit = (10 if breakthroughs.LEGACY_BODY_LIFESPAN_RECEIPT in receipts
                         else 0)
        # Version 1 changed the stage index but had no benefit transaction.
        # Complete the intended twenty-year total once during migration.
        lifespan += max(0, 20 - legacy_credit) * 365
        receipts.append(tempering)

    fields["benefit_receipts"] = receipts
    runtime["lifespan_expectation_days"] = lifespan
    migrated["schemaVersion"] = 2
    migrated["contentVersion"] = CONTENT_VERSION_V2
    return migrated


def _migrate_v2_to_v3(payload: dict) -> dict:
    """Дать старому сохранению квитанции кругов, ничего не выплатив заново.

    Прежняя схема не знала о запусках и кругах: занятие хранило только дни.
    Круг, который шёл в момент записи, продолжится как первый круг нового
    запуска, а уже выплаченное остаётся выплаченным — новых наград миграция
    не выдаёт и старых не отнимает.
    """
    if payload.get("contentVersion") != CONTENT_VERSION_V2:
        raise SaveVersionError("Схема 2 относится к неизвестной версии содержимого.")
    migrated = copy.deepcopy(payload)
    runtime = migrated.get("runtime")
    if not isinstance(runtime, dict):
        raise SaveGameError("Повреждены данные сохранения схемы 2.")
    if "activity_runs_started" in runtime or "activity_receipts" in runtime:
        raise SaveGameError("В сохранении схемы 2 уже есть поля схемы 3.")

    activity = runtime.get("activity")
    started = 0
    if isinstance(activity, dict) and activity.get("id"):
        started = 1
        activity.setdefault("run_id", f"0:{activity['id']}:1")
        activity.setdefault("cycle", 0)
        activity.setdefault("watch", 0.0)
    elif activity not in (None, {}):
        raise SaveGameError("Повреждено текущее занятие старого сохранения.")

    runtime["activity_runs_started"] = started
    # Пустой список: незавершённый круг ещё не выплачен, а всё завершённое
    # уже отражено в состоянии героя и второй раз не начисляется.
    runtime["activity_receipts"] = []
    migrated["schemaVersion"] = 3
    migrated["contentVersion"] = CONTENT_VERSION_V3
    return migrated


def _migrate_v3_to_v4(payload: dict) -> dict:
    """Wrap the old single road fight in the encounter-instance ledger."""
    if payload.get("contentVersion") != CONTENT_VERSION_V3:
        raise SaveVersionError("Схема 3 относится к неизвестной версии содержимого.")
    migrated = copy.deepcopy(payload)
    runtime = migrated.get("runtime")
    if not isinstance(runtime, dict) or "encounters" in runtime:
        raise SaveGameError("Повреждены данные встречи схемы 3.")
    ledger = encounters.EncounterLedger()
    choice = str(runtime.get("encounter_choice", ""))
    phase = str(runtime.get("combat_phase", ""))
    if choice or phase:
        combat_record = runtime.get("combat_record") or {}
        fought = bool(combat_record.get("result")) or phase in {"replay", "result"}
        ledger.serial = 1
        instance = encounters.EncounterInstance(
            "encounter:road_bandits:1", "road_bandits", "north_road", 1,
            encounters.ACTIVE if phase else encounters.RESOLVED,
            float(runtime.get("day", 0.0)), float(runtime.get("day", 0.0)),
            bool(runtime.get("combat_aftermath_applied", False)),
            str(runtime.get("combat_seed", "")),
            1 if fought else 0,
            str(combat_record.get("result", choice)),
        )
        ledger.instances[instance.instance_id] = instance
        ledger.combat_count = instance.combats
        if phase:
            ledger.active_id = instance.instance_id
        if runtime.get("combat_aftermath_applied", False) or not phase:
            ledger.outcome_receipts.add(f"{instance.instance_id}:outcome")
    runtime["encounters"] = _encode(ledger)
    migrated["schemaVersion"] = 4
    migrated["contentVersion"] = CONTENT_VERSION_V4
    return migrated


def _migrate_v4_to_v5(payload: dict) -> dict:
    """Дать старой жизни нулевой уровень стойки, ничего не отнимая.

    Стойка — новое постоянное развитие. Герой, чья жизнь шла без неё, её и не
    набирал: миграция ставит ноль и не выдаёт задним числом ни уровня, ни
    боевой прибавки.
    """
    if payload.get("contentVersion") != CONTENT_VERSION_V4:
        raise SaveVersionError("Схема 4 относится к неизвестной версии содержимого.")
    migrated = copy.deepcopy(payload)
    runtime = migrated.get("runtime")
    if not isinstance(runtime, dict):
        raise SaveGameError("Повреждены данные сохранения схемы 4.")
    if "conditioning_level" in runtime:
        raise SaveGameError("В сохранении схемы 4 уже есть поле схемы 5.")
    runtime["conditioning_level"] = 0
    migrated["schemaVersion"] = 5
    migrated["contentVersion"] = CONTENT_VERSION
    return migrated


def _migrate_payload(payload: dict) -> dict:
    version = payload.get("schemaVersion")
    if version in (1, 2, 3, 4):
        # Compatibility fixtures are often produced from the current registry
        # and then stripped to the older contract.  A genuine older file never
        # contained these fields; ignoring them reconstructs that exact contract.
        payload = copy.deepcopy(payload)
        runtime = payload.get("runtime")
        if isinstance(runtime, dict):
            runtime.pop("conditioning_level", None)
            if version in (1, 2):
                runtime.pop("encounters", None)
    if version == 1:
        return _migrate_v4_to_v5(_migrate_v3_to_v4(
            _migrate_v2_to_v3(_migrate_v1_to_v2(payload))))
    if version == 2:
        return _migrate_v4_to_v5(_migrate_v3_to_v4(_migrate_v2_to_v3(payload)))
    if version == 3:
        return _migrate_v4_to_v5(_migrate_v3_to_v4(payload))
    if version == 4:
        return _migrate_v4_to_v5(payload)
    return payload


def decode_state(payload: dict):
    """Validate and build a replacement state without mutating a live one."""
    if not isinstance(payload, dict):
        raise SaveGameError("Файл сохранения не содержит объект.")
    payload = _migrate_payload(payload)
    version = payload.get("schemaVersion")
    if type(version) is not int:
        raise SaveGameError("В сохранении нет номера схемы.")
    if version > SCHEMA_VERSION:
        raise SaveVersionError("Сохранение создано более новой версией игры.")
    if version < SCHEMA_VERSION:
        raise SaveVersionError("Для этой старой схемы ещё нет миграции.")
    if set(payload) != {"schemaVersion", "contentVersion", "game", "configuration",
                       "worldContract", "rng", "runtime"}:
        raise SaveGameError("Повреждена оболочка сохранения.")
    if payload["game"] != "mecultivate" or payload["contentVersion"] != CONTENT_VERSION:
        raise SaveVersionError("Сохранение относится к другой версии содержимого.")
    configuration = payload["configuration"]
    if not isinstance(configuration, dict) or set(configuration) != {
            "seed", "lifespanYears", "baseUpkeepPerDay", "provinceMode"}:
        raise SaveGameError("Повреждена конфигурация сохранения.")
    if not isinstance(configuration["seed"], str) or not configuration["seed"].strip():
        raise SaveGameError("Повреждён seed мира.")
    if type(configuration["lifespanYears"]) is not int or configuration["lifespanYears"] < 1:
        raise SaveGameError("Повреждён срок жизни.")
    if type(configuration["provinceMode"]) is not bool:
        raise SaveGameError("Повреждён режим карты.")
    _number(configuration["baseUpkeepPerDay"], "базовое содержание", minimum=0)
    from core.mecultivate.prototype_state import PrototypeState
    state = PrototypeState(
        seed=configuration["seed"],
        lifespan_years=configuration["lifespanYears"],
        province_mode=configuration["provinceMode"],
        upkeep_per_day=configuration["baseUpkeepPerDay"],
    )
    if payload["worldContract"] != _world_contract(state):
        raise SaveVersionError("Карта этой версии не совпадает с сохранённым миром.")
    runtime = payload["runtime"]
    if not isinstance(runtime, dict) or set(runtime) != set(_STATE_FIELDS):
        raise SaveGameError("Неверный реестр корневого состояния.")
    for field in _STATE_FIELDS:
        setattr(state, field, _decode(runtime[field]))
    state.rng = _restore_rng(payload["rng"], state.seed)
    state.paused = True
    _validate_loaded_state(state)
    return state


def registry() -> dict:
    """Human-readable state registry for the SB1 baseline and tests."""
    return {
        "schemaVersion": SCHEMA_VERSION,
        "contentVersion": CONTENT_VERSION,
        "constructed": sorted(_CONSTRUCTED_FIELDS),
        "runtime": list(_STATE_FIELDS),
        "objectContracts": {
            name: list(contract.fields) for name, contract in sorted(_CONTRACTS.items())
        },
    }
