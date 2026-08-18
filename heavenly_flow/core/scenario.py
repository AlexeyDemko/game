"""In-memory deterministic scenario runner for regression tests and repro packets."""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass, is_dataclass
from enum import Enum
from typing import Any, Iterable, Mapping


def canonicalize(value: Any) -> Any:
    if is_dataclass(value):
        return canonicalize(asdict(value))
    if isinstance(value, Enum):
        return value.value
    if isinstance(value, Mapping):
        return {str(key): canonicalize(item) for key, item in sorted(value.items(), key=lambda row: str(row[0]))}
    if isinstance(value, (set, frozenset)):
        return sorted((canonicalize(item) for item in value), key=lambda item: json.dumps(item, sort_keys=True))
    if isinstance(value, (list, tuple)):
        return [canonicalize(item) for item in value]
    if isinstance(value, float):
        return round(value, 9)
    if value is None or isinstance(value, (str, int, bool)):
        return value
    return repr(value)


def stable_state_hash(state: Mapping[str, Any]) -> str:
    payload = json.dumps(canonicalize(state), ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class ScenarioCommand:
    name: str
    args: tuple[Any, ...] = ()
    kwargs: Mapping[str, Any] | None = None


@dataclass(frozen=True)
class ScenarioResult:
    seed: str
    commands: tuple[ScenarioCommand, ...]
    command_results: tuple[Any, ...]
    state: Mapping[str, Any]
    state_hash: str
    repro_packet: Mapping[str, Any]


def engine_state_projection(engine) -> dict[str, Any]:
    world = engine.world
    return canonicalize({
        "clock": {
            "tick": engine.current_tick,
            "game_hours": engine.time_system.game_hours,
            "speed": engine.time_system.speed.value,
        },
        "world": {
            "seed": getattr(world, "seed", ""),
            "name": getattr(world, "name", ""),
            "era": getattr(world, "era", ""),
            "generation": getattr(world, "generation", 0),
            "regions": [row.to_dict() for row in getattr(world, "regions", [])],
            "places": [row.to_dict() for row in getattr(world, "places", [])],
            "sects": list(getattr(world, "sects", [])),
            "npcs": [row.to_dict() for row in getattr(world, "npcs", [])],
        },
        "player": engine.player.to_dict() if engine.player else None,
        "events": list(engine._event_log),
        "npc_events": dict(engine._npc_event_logs),
        "battles": list(engine._battle_records),
        "incidents": list(engine._world_incidents),
        "travel": engine._player_travel,
        "quests": list(engine._place_quests),
        "completed_quests": set(engine._completed_quest_ids),
        "event_chains": {
            chain_id: {
                "depth": chain.depth,
                "next_tick": chain.next_tick,
                "max_depth": chain.max_depth,
                "last_event": chain.last_event.to_dict(),
            }
            for chain_id, chain in engine.event_chain_system.active.items()
        },
        "situation_director": engine.situation_director.snapshot(),
        "pending_combat": engine.get_pending_combat(),
        "combat_incidents": engine.get_combat_incident_history(),
        "law_records": list(engine._law_records),
        "pause_tokens": dict(engine._pause_tokens),
        "rng": engine.rng_streams.snapshot(include_state=False),
        "id_counters": engine.id_factory.snapshot(),
    })


class ScenarioHarness:
    """Run the same seed and command list against a fresh in-memory engine."""

    def run(self, seed: str, commands: Iterable[ScenarioCommand]) -> ScenarioResult:
        from core.engine import GameEngine

        command_list = tuple(commands)
        engine = GameEngine()
        if not engine.initialize(seed=seed, selected_bonuses=[], db_path=":memory:"):
            raise RuntimeError("Scenario engine initialization failed")
        results: list[Any] = []
        try:
            for command in command_list:
                kwargs = dict(command.kwargs or {})
                if command.name == "advance_ticks":
                    amount = int(command.args[0] if command.args else kwargs.get("amount", 1))
                    for _ in range(max(0, amount)):
                        engine.time_system.advance_tick()
                    results.append(amount)
                    continue
                with engine.domain_scope(f"command.{command.name}"):
                    handler = getattr(engine, command.name)
                    results.append(handler(*command.args, **kwargs))

            state = engine_state_projection(engine)
            state_hash = stable_state_hash(state)
            repro_packet = {
                "root_seed": str(seed),
                "state_hash": state_hash,
                "commands": [canonicalize(command) for command in command_list],
                "rng": engine.rng_streams.snapshot(include_state=False),
            }
            return ScenarioResult(
                seed=str(seed),
                commands=command_list,
                command_results=tuple(canonicalize(results)),
                state=state,
                state_hash=state_hash,
                repro_packet=repro_packet,
            )
        finally:
            engine.shutdown()
