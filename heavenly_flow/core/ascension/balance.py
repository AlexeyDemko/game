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
    """Experience for the next level of an activity.

    Cheap start, expensive depth. Almost every gate in the game — path
    requirements, discovery conditions, attainment quality — is keyed on an
    activity *level*, so a curve that costs a whole first life to reach level
    three locks the design away from the player. The multiplier is small and
    the exponent large: the first three levels arrive inside one life, level
    ten is a project spanning several.
    """
    return 3.0 * (level + 1) * (1.09 ** level)


# Выше этого уровня занятие ничего не даёт: руки уже знают всё, что оно может
# рассказать. Потолок нужен не ради числа, а ради состояния «освоено» — иначе
# полосу, из которой давно нечего извлечь, нельзя ни отличить, ни убрать с глаз.
MAX_ACTIVITY_LEVEL = 10


def rank_bonus(rank: int, amount: float) -> float:
    """Diminishing returns for a capped legacy rank."""
    if rank <= 0:
        return 0.0
    return amount * rank / (1.0 + .18 * max(0, rank - 1))


def lifespan_bonus(path_id: str) -> float:
    return {"adamant_body": 18.0, "jade_current": 12.0, "silent_mirror": 10.0}.get(path_id, 0.0)
