"""Versioned, atomic aggregate saves for a complete Heavenly Flow campaign."""

from __future__ import annotations

import hashlib
import importlib
import json
import sqlite3
import time
import zlib
from dataclasses import fields, is_dataclass
from enum import Enum
from pathlib import Path
from typing import Any, Optional

from core.rng_streams import RngSnapshot
from core.time_system import TimeSpeed


SAVE_FORMAT = "heavenly-flow.aggregate"
SAVE_SCHEMA_VERSION = 3
GAME_STATE_VERSION = "m8"


class SaveError(RuntimeError):
    """A save could not be safely read or written."""


class SaveChecksumError(SaveError):
    pass


class UnsupportedSaveError(SaveError):
    pass


def _canonical(payload: Any) -> bytes:
    return json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


class DomainCodec:
    """JSON codec for our own passive domain objects (constructors never run)."""

    _PREFIXES = ("characters.", "world.", "systems.", "core.situations")
    _SKIP = {"rng", "generator", "economy", "_tick_callbacks", "_last_real_time"}

    @classmethod
    def encode(cls, value: Any) -> Any:
        if isinstance(value, Enum):
            return {"$enum": f"{value.__class__.__module__}:{value.__class__.__qualname__}", "value": value.value}
        if value is None or isinstance(value, (bool, int, float, str)):
            return value
        if isinstance(value, tuple):
            return {"$tuple": [cls.encode(row) for row in value]}
        if isinstance(value, frozenset):
            return {"$frozenset": [cls.encode(row) for row in sorted(value, key=str)]}
        if isinstance(value, set):
            return {"$set": [cls.encode(row) for row in sorted(value, key=str)]}
        if isinstance(value, list):
            return [cls.encode(row) for row in value]
        if isinstance(value, dict):
            if all(isinstance(key, str) and not key.startswith("$") for key in value):
                return {key: cls.encode(row) for key, row in value.items()}
            return {"$dict": [[cls.encode(key), cls.encode(row)] for key, row in value.items()]}
        module = value.__class__.__module__
        if not module.startswith(cls._PREFIXES):
            raise TypeError(f"Unsupported save value: {module}.{value.__class__.__qualname__}")
        if hasattr(value, "__dict__"):
            state = {key: cls.encode(row) for key, row in vars(value).items() if key not in cls._SKIP}
        else:
            state = {field.name: cls.encode(getattr(value, field.name)) for field in fields(value) if field.name not in cls._SKIP}
        return {"$object": f"{module}:{value.__class__.__qualname__}", "state": state}

    @classmethod
    def _resolve(cls, path: str):
        module_name, _, qualname = path.partition(":")
        if not module_name.startswith(cls._PREFIXES) or not qualname or "<" in qualname:
            raise UnsupportedSaveError(f"Save contains forbidden type {path!r}")
        value = importlib.import_module(module_name)
        for part in qualname.split("."):
            value = getattr(value, part)
        return value

    @classmethod
    def decode(cls, value: Any) -> Any:
        if value is None or isinstance(value, (bool, int, float, str)):
            return value
        if isinstance(value, list):
            return [cls.decode(row) for row in value]
        if "$enum" in value:
            return cls._resolve(value["$enum"])(value["value"])
        if "$tuple" in value:
            return tuple(cls.decode(row) for row in value["$tuple"])
        if "$set" in value:
            return set(cls.decode(row) for row in value["$set"])
        if "$frozenset" in value:
            return frozenset(cls.decode(row) for row in value["$frozenset"])
        if "$dict" in value:
            return {cls.decode(key): cls.decode(row) for key, row in value["$dict"]}
        if "$object" in value:
            object_type = cls._resolve(value["$object"])
            instance = object_type.__new__(object_type)
            for key, row in value.get("state", {}).items():
                object.__setattr__(instance, key, cls.decode(row))
            return instance
        return {key: cls.decode(row) for key, row in value.items()}


class SaveRepository:
    """SQLite generation store: transactionally swap active save, retain backup."""

    def __init__(self, connection: sqlite3.Connection):
        self.connection = connection
        self.initialize_schema()

    def initialize_schema(self) -> None:
        self.connection.executescript("""
            CREATE TABLE IF NOT EXISTS save_slots (
                slot_id TEXT PRIMARY KEY,
                active_generation INTEGER NOT NULL,
                metadata_json TEXT NOT NULL,
                updated_at INTEGER NOT NULL
            );
            CREATE TABLE IF NOT EXISTS save_generations (
                slot_id TEXT NOT NULL,
                generation INTEGER NOT NULL,
                schema_version INTEGER NOT NULL,
                checksum TEXT NOT NULL,
                payload BLOB NOT NULL,
                created_at INTEGER NOT NULL,
                PRIMARY KEY (slot_id, generation)
            );
        """)
        self.connection.commit()

    @staticmethod
    def _validate_slot(slot_id: str) -> str:
        slot = str(slot_id).strip()
        if not slot or len(slot) > 48 or not all(ch.isalnum() or ch in "_-" for ch in slot):
            raise SaveError("Invalid save slot name")
        return slot

    def save(self, slot_id: str, payload: dict, metadata: dict) -> dict:
        slot = self._validate_slot(slot_id)
        raw = _canonical(payload)
        checksum = hashlib.sha256(raw).hexdigest()
        packed = zlib.compress(raw, level=9)
        now = int(time.time())
        row = self.connection.execute(
            "SELECT active_generation FROM save_slots WHERE slot_id = ?", (slot,)
        ).fetchone()
        generation = (int(row[0]) if row else 0) + 1
        meta = dict(metadata)
        meta.update({"slotId": slot, "generation": generation, "schemaVersion": SAVE_SCHEMA_VERSION, "savedAt": now})
        try:
            self.connection.execute("BEGIN IMMEDIATE")
            self.connection.execute(
                "INSERT INTO save_generations VALUES (?, ?, ?, ?, ?, ?)",
                (slot, generation, SAVE_SCHEMA_VERSION, checksum, packed, now),
            )
            self.connection.execute(
                "INSERT INTO save_slots VALUES (?, ?, ?, ?) ON CONFLICT(slot_id) DO UPDATE SET "
                "active_generation=excluded.active_generation, metadata_json=excluded.metadata_json, updated_at=excluded.updated_at",
                (slot, generation, json.dumps(meta, ensure_ascii=False), now),
            )
            self.connection.execute(
                "DELETE FROM save_generations WHERE slot_id=? AND generation NOT IN "
                "(SELECT generation FROM save_generations WHERE slot_id=? ORDER BY generation DESC LIMIT 2)",
                (slot, slot),
            )
            self.connection.commit()
        except Exception:
            self.connection.rollback()
            raise
        return meta

    def _decode_row(self, row) -> dict:
        try:
            raw = zlib.decompress(bytes(row["payload"]))
        except Exception as exc:
            raise SaveChecksumError("Save payload is damaged") from exc
        if hashlib.sha256(raw).hexdigest() != row["checksum"]:
            raise SaveChecksumError("Save checksum does not match")
        try:
            payload = json.loads(raw.decode("utf-8"))
        except Exception as exc:
            raise SaveError("Save payload is not valid JSON") from exc
        return migrate_payload(payload, int(row["schema_version"]))

    def load(self, slot_id: str, allow_backup: bool = True) -> tuple[dict, dict]:
        slot = self._validate_slot(slot_id)
        active = self.connection.execute(
            "SELECT active_generation, metadata_json FROM save_slots WHERE slot_id=?", (slot,)
        ).fetchone()
        if not active:
            raise SaveError(f"Save slot {slot!r} does not exist")
        rows = self.connection.execute(
            "SELECT * FROM save_generations WHERE slot_id=? ORDER BY generation DESC", (slot,)
        ).fetchall()
        failures: list[str] = []
        for row in rows[:2 if allow_backup else 1]:
            try:
                payload = self._decode_row(row)
                metadata = json.loads(active["metadata_json"])
                metadata["generation"] = int(row["generation"])
                metadata["recoveredFromBackup"] = int(row["generation"]) != int(active["active_generation"])
                return payload, metadata
            except SaveError as exc:
                failures.append(str(exc))
        raise SaveError("No valid generation remains: " + "; ".join(failures))

    def list_slots(self) -> list[dict]:
        result = []
        for row in self.connection.execute("SELECT * FROM save_slots ORDER BY updated_at DESC").fetchall():
            try:
                _, metadata = self.load(row["slot_id"])
                metadata["valid"] = True
                result.append(metadata)
            except SaveError as exc:
                result.append({"slotId": row["slot_id"], "valid": False, "error": str(exc)})
        return result


def migrate_payload(payload: dict, stored_version: int) -> dict:
    if payload.get("format") != SAVE_FORMAT:
        raise UnsupportedSaveError("This is not a Heavenly Flow aggregate save")
    version = int(stored_version)
    if version == 0:  # Golden pre-release fixture: explicit defaults, never legacy DB import.
        payload.setdefault("stories", {"active": [], "flags": {}, "scheduledConsequences": []})
        payload["schemaVersion"] = 1
        version = 1
    if version == 1:
        # M7 adds authoritative sect/story aggregates. An M6 save is first
        # initialized from its world/cast and then any present M7 state wins.
        payload.setdefault("stories", {"active": [], "flags": {}, "scheduledConsequences": []})
        payload["schemaVersion"] = 2
        payload["gameStateVersion"] = "m7"
        version = 2
    if version == 2:
        # M8 adds authored province/onboarding state. When an older save has no
        # aggregate for it, engine initialization supplies a safe Reedfall
        # campaign and the restored M7 systems remain authoritative.
        payload["schemaVersion"] = 3
        payload["gameStateVersion"] = "m8"
        version = 3
    if version != SAVE_SCHEMA_VERSION:
        raise UnsupportedSaveError(f"Unsupported save schema {version}; expected {SAVE_SCHEMA_VERSION}")
    return payload


class GameStateCodec:
    """Capture and restore all mutable campaign aggregates."""

    ENGINE_FIELDS = (
        "_event_log", "_npc_event_logs", "_known_npc_ids", "_event_sequence",
        "_npc_combat_cooldowns", "_battle_records", "_player_battle_records", "_battle_sequence",
        "_world_incidents", "_rebirth_pending", "_past_incarnations", "_persistent_bonuses",
        "_initial_bonuses", "_last_save_tick", "_last_breakthrough_ready_state",
        "_last_npc_encounter_tick", "_player_travel", "_completed_quest_ids", "_place_state_versions",
        "_pending_combat", "_combat_incident_history", "_pending_cultivation_session",
        "_cultivation_session_history", "_breakthrough_history", "_session_time_skip", "_pause_tokens",
        "_law_records", "debug_cultivation_x10", "debug_immortal", "debug_auto_breakthrough",
    )
    SYSTEM_FIELDS = (
        "gacha_system", "economy_system", "task_system", "random_events", "event_chain_system",
        "situation_director", "relationship_manager",
        "sect_system", "story_system", "reedfall_campaign",
    )

    @classmethod
    def snapshot(cls, engine, locale: Optional[str] = None) -> dict:
        clock = {
            "currentTick": engine.time_system._current_tick,
            "gameHours": engine.time_system._game_hours,
            "speed": engine.time_system.speed.value,
            "running": engine.time_system._is_running,
            "accumulatedTime": engine.time_system._accumulated_time,
        }
        return {
            "format": SAVE_FORMAT,
            "schemaVersion": SAVE_SCHEMA_VERSION,
            "gameStateVersion": GAME_STATE_VERSION,
            "campaign": {
                "rootSeed": engine.rng_streams.root_seed,
                "rng": engine.rng_streams.snapshot(include_state=True),
                "instanceCounters": engine.id_factory.snapshot(),
            },
            "clock": clock,
            "world": DomainCodec.encode(engine.world),
            "player": DomainCodec.encode(engine.player),
            "systems": {name: DomainCodec.encode(getattr(engine, name)) for name in cls.SYSTEM_FIELDS},
            "runtime": {name: DomainCodec.encode(getattr(engine, name)) for name in cls.ENGINE_FIELDS},
            "stories": {
                "active": engine.story_system.summary("en"),
                "flags": dict(engine.story_system.global_flags),
                "scheduledConsequences": [
                    {"storyId": row.story_id, "dueTick": row.due_tick, "status": row.status}
                    for row in sorted(engine.story_system.states.values(), key=lambda item: item.story_id) if row.status == "active"
                ],
            },
            "presentation": {"locale": locale or getattr(engine, "saved_locale", "ru")},
        }

    @classmethod
    def restore(cls, engine, payload: dict) -> None:
        if payload.get("format") != SAVE_FORMAT:
            raise UnsupportedSaveError("Not an aggregate save")
        engine.world = DomainCodec.decode(payload["world"])
        engine.player = DomainCodec.decode(payload["player"])
        systems = {name: DomainCodec.decode(row) for name, row in payload["systems"].items()}
        for name, system in systems.items():
            setattr(engine, name, system)
        engine.task_system.economy = engine.economy_system
        engine._place_quests = engine.task_system.tasks
        engine._completed_quest_ids = engine.task_system.completed_ids
        engine.event_chain_system.generator = engine.random_events
        engine.situation_director.rng = engine.rng_streams.stream("director.schedule")
        engine.combat_system.rng = engine.rng_streams.stream("combat.resolution")
        for name, row in payload["runtime"].items():
            setattr(engine, name, DomainCodec.decode(row))
        engine._completed_quest_ids = engine.task_system.completed_ids

        campaign = payload["campaign"]
        engine.id_factory.counters = {str(key): int(value) for key, value in campaign["instanceCounters"].items()}
        for name, row in campaign["rng"].get("streams", {}).items():
            stream = engine.rng_streams.stream(name)
            stream.restore(RngSnapshot(
                name=name,
                algorithm_version=int(row["algorithm_version"]),
                operation_count=int(row["operation_count"]),
                state=row["state"],
            ))
        clock = payload["clock"]
        engine.time_system._current_tick = int(clock["currentTick"])
        engine.time_system._game_hours = int(clock["gameHours"])
        engine.time_system._accumulated_time = float(clock.get("accumulatedTime", 0.0))
        engine.time_system._is_running = bool(clock.get("running", True))
        engine.time_system.set_speed(TimeSpeed(clock.get("speed", "paused")))
        engine.player.debug_immortal = engine.debug_immortal
        engine.saved_locale = str(payload.get("presentation", {}).get("locale", "ru"))

    @staticmethod
    def state_hash(payload: dict) -> str:
        stable = {key: value for key, value in payload.items() if key != "presentation"}
        return hashlib.sha256(_canonical(stable)).hexdigest()


def open_repository(db_path: str) -> tuple[sqlite3.Connection, SaveRepository]:
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(db_path)
    connection.row_factory = sqlite3.Row
    return connection, SaveRepository(connection)
