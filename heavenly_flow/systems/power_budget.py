"""Single monotonic realm-to-stat budget used by players and NPCs."""

from __future__ import annotations

from core.config import CULTIVATION_SUBLEVELS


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

    attack = 18.5 + step * 1.5 + major * 7.0 + float(talent) * 0.12
    defense = 17.5 + step * 1.5 + major * 6.0 + float(talent) * 0.10
    speed = 12.5 + step * 0.5 + major * 2.0
    body = 14.0 + step + major * 4.0 + float(talent) * 0.15
    soul = 14.0 + step + major * 4.0 + float(luck) * 0.12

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
    }
