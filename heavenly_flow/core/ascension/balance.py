"""Pace, ageing and progression formulas.

Everything here is a number a designer may want to retune. Keeping the formulas
in one module means a balance pass never has to touch the engine.
"""

from __future__ import annotations

# Schema 3 adds origins, support arts, discoveries, prepared consumables and
# remembered knowledge. Schema 2 saves migrate without losing a single life.
ASCENSION_SCHEMA = 3

OFFLINE_CAP_SECONDS = 24 * 60 * 60
SECONDS_PER_YEAR = 12.0
STARTING_AGE = 16.0
BASE_LIFESPAN = 72.0
MAX_CHRONICLE = 12

# Universal reincarnation acceleration stops growing after six lives; further
# speed has to be bought as a specific, capped legacy instead.
REBIRTH_SPEED_CAP = 6
REBIRTH_SPEED_STEP = 0.18


def xp_required(level: int) -> float:
    """Experience for the next level of an activity."""
    return 8.0 * (level + 1) * (1.045 ** level)


def rank_bonus(rank: int, amount: float) -> float:
    """Diminishing returns for a capped legacy rank."""
    if rank <= 0:
        return 0.0
    return amount * rank / (1.0 + .18 * max(0, rank - 1))


def lifespan_bonus(path_id: str) -> float:
    return {"adamant_body": 18.0, "jade_current": 12.0, "silent_mirror": 10.0}.get(path_id, 0.0)
