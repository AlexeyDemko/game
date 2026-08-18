"""Monotonic realm power budget and player-facing threat forecasts."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

from core.config import CULTIVATION_SUBLEVELS


# Authored combat bands from the design contract. A major realm always starts
# above the ordinary ceiling of the previous realm; marked condition/setup
# factors are the only way to cross that boundary in the opposite direction.
REALM_COMBAT_BANDS: dict[int, tuple[float, float]] = {
    1: (100.0, 180.0),
    2: (240.0, 420.0),
    3: (520.0, 900.0),
    4: (1050.0, 1800.0),
    5: (2100.0, 3600.0),
}


@dataclass(frozen=True)
class PowerProfile:
    realm_budget: float
    prepared_budget: float
    foundation_factor: float = 1.0
    condition_factor: float = 1.0
    setup_factor: float = 1.0
    exceptional_rules: tuple[str, ...] = ()

    def to_dict(self) -> dict:
        return {
            "realmBudget": round(self.realm_budget, 1),
            "preparedBudget": round(self.prepared_budget, 1),
            "foundationFactor": round(self.foundation_factor, 3),
            "conditionFactor": round(self.condition_factor, 3),
            "setupFactor": round(self.setup_factor, 3),
            "exceptionalRules": list(self.exceptional_rules),
        }


def realm_combat_budget(stage: int, sublevel: int) -> float:
    """Interpolate the authored sublevel band with strict major-realm floors."""
    stage = max(1, min(max(REALM_COMBAT_BANDS), int(stage)))
    sublevel = max(1, min(CULTIVATION_SUBLEVELS, int(sublevel)))
    lower, upper = REALM_COMBAT_BANDS[stage]
    progress = (sublevel - 1) / max(1, CULTIVATION_SUBLEVELS - 1)
    return lower + (upper - lower) * progress


def prepared_power_profile(
    stage: int,
    sublevel: int,
    foundation_factor: float = 1.0,
    condition_factor: float = 1.0,
    setup_factor: float = 1.0,
    exceptional_rules: Iterable[str] = (),
) -> PowerProfile:
    realm = realm_combat_budget(stage, sublevel)
    foundation = max(0.85, min(1.15, float(foundation_factor)))
    condition = max(0.45, min(1.0, float(condition_factor)))
    setup = max(0.70, min(1.35, float(setup_factor)))
    prepared = realm * foundation * condition * setup
    return PowerProfile(
        realm_budget=realm,
        prepared_budget=prepared,
        foundation_factor=foundation,
        condition_factor=condition,
        setup_factor=setup,
        exceptional_rules=tuple(str(row) for row in exceptional_rules if row),
    )


def character_condition_factor(character) -> float:
    hp_ratio = max(0.0, min(1.0, float(character.hp) / max(1.0, float(character.max_hp))))
    # Low HP matters without making a small scratch invalidate realm truth.
    factor = 0.72 + hp_ratio * 0.28
    for wound in getattr(character, "wounds", ()):  # M2 wound definitions carry explicit factors.
        factor *= float(wound.get("condition_factor", 1.0) or 1.0)
    return max(0.45, min(1.0, factor))


def character_power_profile(character, setup_factor: float = 1.0, exceptional_rules: Iterable[str] = ()) -> PowerProfile:
    foundation = 0.95 + max(0.0, min(100.0, float(character.talent))) / 1000.0
    return prepared_power_profile(
        character.cultivation.stage,
        character.cultivation.sublevel,
        foundation_factor=foundation,
        condition_factor=character_condition_factor(character),
        setup_factor=setup_factor,
        exceptional_rules=exceptional_rules,
    )


def forecast_band(enemy_to_own_ratio: float) -> str:
    ratio = max(0.01, float(enemy_to_own_ratio))
    if ratio < 0.55:
        return "trivial"
    if ratio < 0.85:
        return "favorable"
    if ratio <= 1.18:
        return "even"
    if ratio <= 1.55:
        return "dangerous"
    return "overwhelming"


def estimated_win_probability(own_budget: float, enemy_budget: float) -> float:
    """A calibrated prior; the resolver can still move it through valid setup."""
    ratio = max(0.01, float(enemy_budget)) / max(0.01, float(own_budget))
    return 1.0 / (1.0 + ratio ** 6.0)


def threat_forecast(
    own: PowerProfile,
    enemy: PowerProfile,
    information_confidence: float = 1.0,
    context_factors: Iterable[str] = (),
) -> dict:
    confidence = max(0.25, min(1.0, float(information_confidence)))
    ratio = enemy.prepared_budget / max(1.0, own.prepared_budget)
    probability = estimated_win_probability(own.prepared_budget, enemy.prepared_budget)
    uncertainty = (1.0 - confidence) * 0.24 + 0.04
    minimum = max(0.01, probability - uncertainty)
    maximum = min(0.99, probability + uncertainty)
    factors: list[dict] = []
    if enemy.realm_budget > own.realm_budget * 1.05:
        factors.append({"id": "realm_gap", "label": "Enemy realm baseline", "impact": "enemy"})
    elif own.realm_budget > enemy.realm_budget * 1.05:
        factors.append({"id": "realm_advantage", "label": "Your realm baseline", "impact": "player"})
    if enemy.condition_factor < 0.82:
        factors.append({"id": "enemy_condition", "label": "Enemy is visibly impaired", "impact": "player"})
    if own.condition_factor < 0.82:
        factors.append({"id": "player_condition", "label": "Your wounds and condition", "impact": "enemy"})
    if own.setup_factor > 1.05:
        factors.append({"id": "prepared_setup", "label": "Prepared position or counter", "impact": "player"})
    if enemy.setup_factor > 1.05:
        factors.append({"id": "enemy_setup", "label": "Enemy controls the opening", "impact": "enemy"})
    for row in context_factors:
        factors.append({"id": str(row), "label": str(row).replace("_", " ").title(), "impact": "context"})
    if not factors:
        factors.append({"id": "comparable_power", "label": "Comparable prepared power", "impact": "neutral"})
    return {
        "band": forecast_band(ratio),
        "ratio": round(ratio, 3),
        "own": own.to_dict(),
        "enemy": enemy.to_dict(),
        "winChanceMin": round(minimum * 100.0),
        "winChanceMax": round(maximum * 100.0),
        "confidence": round(confidence, 2),
        "uncertain": confidence < 0.99,
        "topFactors": factors[:4],
    }


def cultivation_progression_index(stage: int, sublevel: int) -> int:
    stage = max(1, int(stage))
    sublevel = max(1, min(CULTIVATION_SUBLEVELS, int(sublevel)))
    return (stage - 1) * CULTIVATION_SUBLEVELS + (sublevel - 1)


def cultivation_stat_budget(
    stage: int,
    sublevel: int,
    talent: float,
    luck: float,
    path: str,
) -> dict[str, float]:
    """Return stats whose minimum value strictly increases at every realm boundary."""
    stage = max(1, int(stage))
    step = cultivation_progression_index(stage, sublevel)
    major = stage - 1

    # The authored realm budget carries the large strategic gap. Sheet stats
    # receive a smaller monotonic boundary step so offense/defense/speed do not
    # multiply that advantage four times and turn a target 90% matchup into 100%.
    attack = 18.5 + step * 1.5 + major * 1.0 + float(talent) * 0.12
    defense = 17.5 + step * 1.5 + major * 0.5 + float(talent) * 0.10
    speed = 12.5 + step * 0.5 + major * 0.5
    body = 14.0 + step + major * 1.0 + float(talent) * 0.15
    soul = 14.0 + step + major * 1.0 + float(luck) * 0.12

    attack *= {"Sword": 1.20, "Body": 1.00, "Soul": 1.10}.get(path, 1.0)
    defense *= {"Sword": 0.90, "Body": 1.30, "Soul": 0.80}.get(path, 1.0)
    speed *= {"Sword": 1.00, "Body": 0.90, "Soul": 1.10}.get(path, 1.0)
    return {
        "attack": attack,
        "defense": defense,
        "speed": speed,
        "body": body,
        "soul": soul,
        "progression_index": float(step),
        "combat_budget": realm_combat_budget(stage, sublevel),
    }
