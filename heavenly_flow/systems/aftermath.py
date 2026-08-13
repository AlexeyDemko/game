"""Persistent wounds, testimony and readable battle aftermath."""

from __future__ import annotations

from dataclasses import dataclass

from core.ids import new_instance_id


@dataclass(frozen=True)
class WoundDefinition:
    definition_id: str
    name: str
    description: str
    condition_factor: float
    duration_ticks: int
    tags: tuple[str, ...]


WOUND_DEFINITIONS: dict[str, WoundDefinition] = {
    "wound.bruised_meridian": WoundDefinition(
        "wound.bruised_meridian", "Bruised Meridian", "Qi circulation catches painfully under load.",
        0.94, 30, ("qi", "meridian"),
    ),
    "wound.broken_sinew": WoundDefinition(
        "wound.broken_sinew", "Torn Sinew", "Fast movement and escape remain unreliable.",
        0.90, 48, ("movement", "sinew"),
    ),
    "wound.cracked_rib": WoundDefinition(
        "wound.cracked_rib", "Cracked Rib", "Guarding and deep breathing strain the torso.",
        0.92, 42, ("body", "impact"),
    ),
    "wound.qi_burn": WoundDefinition(
        "wound.qi_burn", "Qi Burn", "Hostile Qi scorched a channel and weakens technique control.",
        0.88, 60, ("qi", "control"),
    ),
    "wound.spirit_shock": WoundDefinition(
        "wound.spirit_shock", "Spirit Shock", "Intent wavers after direct spiritual pressure.",
        0.91, 54, ("soul", "control"),
    ),
    "wound.blood_loss": WoundDefinition(
        "wound.blood_loss", "Blood Loss", "Endurance is reduced until rest and treatment restore it.",
        0.86, 36, ("body", "bleeding"),
    ),
}


def apply_combat_wound(character, rng, battle_id: str, tick: int, severity: str = "moderate", preferred_tags=()) -> dict:
    tags = set(str(row) for row in preferred_tags)
    candidates = [row for row in WOUND_DEFINITIONS.values() if tags.intersection(row.tags)]
    definition = rng.choice(candidates or list(WOUND_DEFINITIONS.values()))
    severity_factors = {"minor": (0.99, 0.65), "moderate": (1.0, 1.0), "severe": (0.94, 1.55)}
    condition_scale, duration_scale = severity_factors.get(severity, severity_factors["moderate"])
    wound = {
        "wound_id": new_instance_id("wound"),
        "definition_id": definition.definition_id,
        "name": definition.name,
        "description": definition.description,
        "severity": severity,
        "condition_factor": round(max(0.72, definition.condition_factor * condition_scale), 3),
        "remaining_ticks": max(6, round(definition.duration_ticks * duration_scale)),
        "created_tick": int(tick),
        "source_battle_id": str(battle_id),
    }
    character.wounds.append(wound)
    character.wounds = character.wounds[-8:]
    return wound


def resolve_law_response(
    law_level: int,
    security: int,
    witness_ids,
    objective: str,
    player_choice: str,
    lethal: bool,
    player_won: bool,
) -> dict:
    witnesses = [str(row) for row in witness_ids if row]
    supervised = objective == "first_blood"
    crime = bool(law_level >= 4 and lethal and not supervised)
    disorder = bool(law_level >= 6 and player_choice == "engage" and not supervised)
    guards_respond = bool((crime or disorder) and security >= 5 and witnesses)
    fine = (law_level * (8 if crime else 3)) if guards_respond else 0
    testimony = []
    if witnesses:
        testimony.append({
            "witnessId": witnesses[0],
            "claim": (
                "lethal violence under local law" if crime
                else "a supervised first-blood resolution" if supervised
                else "combat witnessed at the scene"
            ),
            "againstPlayer": bool(crime or (disorder and player_won)),
        })
    return {
        "lawLevel": int(law_level),
        "security": int(security),
        "supervised": supervised,
        "crime": crime,
        "publicDisorder": disorder,
        "guardsRespond": guards_respond,
        "fine": fine,
        "testimony": testimony,
        "stateChanged": bool(testimony or fine or crime),
    }


def outcome_cause_breakdown(threat: dict, outcome, player_choice: str, objective: str) -> list[dict]:
    rows = []
    criticals = sum(
        1 for entry in getattr(outcome, "log", ())
        if bool(getattr(entry, "breakdown", {}).get("critical"))
    )
    damaging_actions = [entry for entry in getattr(outcome, "log", ()) if getattr(entry, "damage", 0) > 0]
    for factor in threat.get("topFactors", [])[:3]:
        rows.append({
            "id": factor.get("id", "factor"),
            "label": factor.get("label", "Combat factor"),
            "impact": factor.get("impact", "neutral"),
        })
    rows.append({
        "id": "player_response",
        "label": f"Response: {player_choice.replace('_', ' ')}",
        "impact": "player",
    })
    if criticals:
        rows.append({
            "id": "critical_execution",
            "label": f"{criticals} critical technique window{'s' if criticals != 1 else ''}",
            "impact": "context",
        })
    elif damaging_actions:
        rows.append({
            "id": "exchange_efficiency",
            "label": "Damage, guard and initiative exchange",
            "impact": "context",
        })
    rows.append({
        "id": "objective",
        "label": f"Objective: {objective.replace('_', ' ')}",
        "impact": "context",
    })
    if getattr(outcome, "turns", 0) >= 30:
        rows.append({"id": "attrition", "label": "Long-fight attrition", "impact": "context"})
    return rows[:5]
