"""Deterministic M2 combat-truth, warning and aftermath report."""

from __future__ import annotations

import json
from collections import Counter

from characters.character import Character, CharacterType, CultivationState
from core.engine import GameEngine
from core.rng_streams import RngStreamRegistry
from core.time_system import TimeSpeed
from systems.power_budget import (
    prepared_power_profile,
    realm_combat_budget,
    threat_forecast,
)


SCENARIO_NAMES = (
    "equal_duel",
    "one_realm_gap",
    "injured_higher_realm",
    "prepared_counter",
    "ambush",
    "spirit_beast",
)


def _character(character_id: int, name: str, stage: int, sublevel: int, path: str = "Sword", wounds=None) -> Character:
    return Character(
        id=character_id,
        stable_id=f"actor_m2_{name.lower().replace(' ', '_')}_{character_id}",
        name=name,
        char_type=CharacterType.PLAYER if character_id == 0 else CharacterType.NPC,
        cultivation=CultivationState(stage=stage, sublevel=sublevel, path=path),
        talent=50,
        luck=50,
        hp=100,
        max_hp=100,
        qi=100,
        max_qi=100,
        wounds=list(wounds or []),
    )


def _run_scenario(name: str, samples: int) -> dict:
    engine = GameEngine()
    engine.rng_streams = RngStreamRegistry(f"m2-balance:{name}")
    engine.combat_system.rng = engine.rng_streams.stream("combat.resolution")
    counts = Counter()
    turns = 0
    max_equal_hit = 0.0

    for _ in range(samples):
        if name == "equal_duel":
            left = _character(0, "Equal Left", 1, 5)
            right = _character(1, "Equal Right", 1, 5)
        elif name in {"one_realm_gap", "prepared_counter"}:
            left = _character(0, "Body Nine", 1, 9)
            right = _character(1, "Qi One", 2, 1)
        elif name == "injured_higher_realm":
            left = _character(0, "Perfect Body Nine", 1, 9)
            right = _character(1, "Cracked Qi One", 2, 1, wounds=[{
                "definition_id": "wound.cracked_rib",
                "condition_factor": 0.92,
                "remaining_ticks": 99,
            }])
        elif name == "ambush":
            left = _character(0, "Ambusher", 1, 5)
            right = _character(1, "Surprised Defender", 1, 5)
        else:
            left = _character(0, "Body Five", 1, 5)
            right = None

        engine.player = left
        left_combatant = engine._combatant_for_character(left)
        if name == "spirit_beast":
            right_combatant = engine._beast_combatant("enemy.red_mist_crane", "population_m2_report")
        else:
            engine.player = left
            right_combatant = engine._combatant_for_character(right)

        if name == "injured_higher_realm":
            left_combatant.attack = round(left_combatant.attack * 1.02)
            left_combatant.defense = round(left_combatant.defense * 1.02)
        elif name == "prepared_counter":
            left_combatant.attack = round(left_combatant.attack * 1.15)
            right_combatant.defense = round(right_combatant.defense * 0.95)
        elif name == "ambush":
            right_combatant.add_buff(
                "defense surprised opening", -round(right_combatant.defense * 0.40), 7,
            )
            right_combatant.add_buff(
                "speed surprised opening", -round(right_combatant.speed * 0.40), 7,
            )

        outcome = engine.combat_system.resolve_duel(left_combatant, right_combatant)
        if outcome.winner == left_combatant.character_id:
            counts["left"] += 1
        elif outcome.winner == right_combatant.character_id:
            counts["right"] += 1
        else:
            counts["draw"] += 1
        counts["surrender"] += bool(outcome.surrendered)
        counts["flee"] += bool(outcome.escaped)
        counts["casualty"] += bool(outcome.casualties)
        turns += outcome.turns
        if name == "equal_duel":
            max_equal_hit = max(
                max_equal_hit,
                max((row.damage / max(1, left_combatant.max_hp) for row in outcome.log), default=0.0),
            )

    return {
        "samples": samples,
        "leftWinRate": round(counts["left"] / samples, 4),
        "rightWinRate": round(counts["right"] / samples, 4),
        "drawRate": round(counts["draw"] / samples, 4),
        "meanTurns": round(turns / samples, 2),
        "surrenderRate": round(counts["surrender"] / samples, 4),
        "fleeRate": round(counts["flee"] / samples, 4),
        "casualtyRate": round(counts["casualty"] / samples, 4),
        "maxEqualHitRatio": round(max_equal_hit, 4),
    }


def combat_matrix(total_samples: int = 10_000) -> dict:
    base = total_samples // len(SCENARIO_NAMES)
    remaining = total_samples - base * len(SCENARIO_NAMES)
    rows = {
        name: _run_scenario(name, base + (1 if index < remaining else 0))
        for index, name in enumerate(SCENARIO_NAMES)
    }
    equal = rows["equal_duel"]["leftWinRate"]
    realm = rows["one_realm_gap"]["rightWinRate"]
    injured = rows["injured_higher_realm"]["leftWinRate"]
    counter = rows["prepared_counter"]["leftWinRate"]
    ambush = rows["ambush"]["leftWinRate"]
    beast = rows["spirit_beast"]["leftWinRate"]
    gates = {
        "equal_40_60": 0.40 <= equal <= 0.60,
        "higher_realm_80_95": 0.80 <= realm <= 0.95,
        "injury_exception_45_65": 0.45 <= injured <= 0.65,
        "counter_exception_45_60": 0.45 <= counter <= 0.60,
        "ambush_65_75": 0.65 <= ambush <= 0.75,
        "spirit_beast_dangerous_15_40": 0.15 <= beast <= 0.40,
        "meaningful_turns_8_25": all(8 <= row["meanTurns"] <= 25 for row in rows.values()),
        "ordinary_hit_below_45_percent": rows["equal_duel"]["maxEqualHitRatio"] <= 0.45,
        "nonlethal_resolution_exists": any(row["surrenderRate"] > 0 for row in rows.values()),
    }
    return {
        "totalSamples": sum(row["samples"] for row in rows.values()),
        "scenarios": rows,
        "gates": gates,
        "allGatesPass": all(gates.values()),
    }


def _forecast_calibration(matrix: dict) -> dict:
    equal_forecast = threat_forecast(
        prepared_power_profile(1, 5), prepared_power_profile(1, 5), information_confidence=1.0,
    )
    realm_forecast = threat_forecast(
        prepared_power_profile(1, 9), prepared_power_profile(2, 1), information_confidence=1.0,
    )
    beast_forecast = threat_forecast(
        prepared_power_profile(1, 5),
        prepared_power_profile(1, 9, foundation_factor=1.02),
        information_confidence=1.0,
    )
    rows = {
        "equal_duel": {
            "forecastPlayerWin": (equal_forecast["winChanceMin"] + equal_forecast["winChanceMax"]) / 200,
            "actualPlayerWin": matrix["scenarios"]["equal_duel"]["leftWinRate"],
        },
        "one_realm_gap": {
            "forecastPlayerWin": (realm_forecast["winChanceMin"] + realm_forecast["winChanceMax"]) / 200,
            "actualPlayerWin": matrix["scenarios"]["one_realm_gap"]["leftWinRate"],
        },
        "spirit_beast": {
            "forecastPlayerWin": (beast_forecast["winChanceMin"] + beast_forecast["winChanceMax"]) / 200,
            "actualPlayerWin": matrix["scenarios"]["spirit_beast"]["leftWinRate"],
        },
    }
    for row in rows.values():
        row["absoluteErrorPoints"] = round(abs(row["forecastPlayerWin"] - row["actualPlayerWin"]) * 100, 2)
    return {
        "rows": rows,
        "maxErrorPoints": max(row["absoluteErrorPoints"] for row in rows.values()),
        "passes": max(row["absoluteErrorPoints"] for row in rows.values()) <= 10.0,
    }


def _pending_contract() -> dict:
    engine = GameEngine()
    if not engine.initialize(seed="m2-pending-report", selected_bonuses=[], db_path=":memory:"):
        raise RuntimeError("Could not initialize M2 pending report")
    try:
        danger = next(place for place in engine.world.places if place.kind == "danger")
        engine.player.current_place_id = danger.id
        engine.player.region_id = danger.region_id
        engine.start(TimeSpeed.X8)
        hp_before = engine.player.hp
        accepted, _message = engine.debug_force_combat_incident()
        pending = engine.get_pending_combat()
        battles_before_response = len(engine.get_player_battles())
        hp_unchanged_before_response = engine.player.hp == hp_before
        speed_change_blocked = not engine.set_speed(TimeSpeed.X1)
        success, _summary, battle_id = engine.respond_to_combat("engage")
        battle = engine.get_player_battle(battle_id) if battle_id is not None else None
        return {
            "candidateAccepted": accepted,
            "pendingBeforeResolution": bool(pending),
            "pausedBeforeResolution": pending and pending["status"] == "pending",
            "hpUnchangedBeforeResponse": hp_unchanged_before_response,
            "noBattlesBeforeResponse": battles_before_response == 0,
            "speedChangeBlocked": speed_change_blocked,
            "responseResolved": success,
            "battleHasIncident": bool(battle and battle.get("incident_id")),
            "battleHasAftermath": bool(battle and battle.get("aftermath", {}).get("topCauses")),
            "battleHasReplayLink": bool(battle and battle.get("replay_link")),
        }
    finally:
        engine.shutdown()


def _natural_encounter_reachability(seed_count: int = 20, horizon_ticks: int = 300) -> dict:
    reached_at = []
    for index in range(seed_count):
        engine = GameEngine()
        if not engine.initialize(seed=f"m2-natural-{index}", selected_bonuses=[], db_path=":memory:"):
            raise RuntimeError("Could not initialize natural encounter fixture")
        try:
            danger = next(
                place for place in engine.world.places
                if place.kind == "danger" and place.enemy_populations
            )
            engine.player.current_place_id = danger.id
            engine.player.region_id = danger.region_id
            engine.set_player_activity("explore")
            found = None
            for tick in range(1, horizon_ticks + 1):
                engine.time_system.advance_tick()
                if engine.get_pending_combat():
                    found = tick
                    break
            reached_at.append(found)
        finally:
            engine.shutdown()
    successes = sorted(row for row in reached_at if row is not None)
    return {
        "seeds": seed_count,
        "horizonTicks": horizon_ticks,
        "reached": len(successes),
        "medianTicks": successes[len(successes) // 2] if successes else None,
        "latestTick": max(successes) if successes else None,
        "passes": len(successes) >= round(seed_count * 0.90),
    }


def build_report(total_samples: int = 10_000) -> dict:
    matrix = combat_matrix(total_samples)
    return {
        "contractVersion": 1,
        "realmBands": {
            stage: [realm_combat_budget(stage, 1), realm_combat_budget(stage, 9)]
            for stage in range(1, 6)
        },
        "combatMatrix": matrix,
        "forecastCalibration": _forecast_calibration(matrix),
        "pendingContract": _pending_contract(),
        "naturalEncounterReachability": _natural_encounter_reachability(),
    }


if __name__ == "__main__":
    print(json.dumps(build_report(), ensure_ascii=False, indent=2, sort_keys=True))
