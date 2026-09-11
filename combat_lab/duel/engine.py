"""Compatibility view of the production MeCultivate combat resolver.

The lab remains an isolated UI harness.  Its public and test-facing imports are
kept stable, but the actual calculation lives under ``core/mecultivate``.
"""

from heavenly_flow.core.mecultivate import combat_resolver as _resolver

MAX_EXCHANGES = _resolver.MAX_EXCHANGES
DAMAGE_SPREAD = _resolver.DAMAGE_SPREAD
GUARD_DECAY = _resolver.GUARD_DECAY
DEFENSE_REACTION_COST = _resolver.DEFENSE_REACTION_COST
BLOCK_REDUCTION = _resolver.BLOCK_REDUCTION
WINDED_AT = _resolver.WINDED_AT
WINDED_FACTOR = _resolver.WINDED_FACTOR
EVENT_SCHEMA_VERSION = _resolver.EVENT_SCHEMA_VERSION
EVENT_TYPES = _resolver.EVENT_TYPES
EVENT_SNAPSHOT_FIELDS = _resolver.EVENT_SNAPSHOT_FIELDS
RECORD_FIELDS = _resolver.RECORD_FIELDS

Fighter = _resolver.Fighter
make_fighter = _resolver.make_fighter
duel = _resolver.duel
validate_record = _resolver.validate_record

# The focused rule tests exercise one exchange at a time.  These aliases keep
# that narrow seam without copying implementation back into the Lab.
_Rolls = _resolver._Rolls
_usable = _resolver._usable
_choose = _resolver._choose
_initiative = _resolver._initiative
_perform = _resolver._perform
_clear_defense = _resolver._clear_defense
_strike = _resolver._strike
_end_of_exchange = _resolver._end_of_exchange
_fighter_view = _resolver._fighter_view

__all__ = [
    "MAX_EXCHANGES", "DAMAGE_SPREAD", "GUARD_DECAY",
    "DEFENSE_REACTION_COST", "BLOCK_REDUCTION", "WINDED_AT",
    "WINDED_FACTOR", "Fighter", "make_fighter", "duel",
    "EVENT_SCHEMA_VERSION", "EVENT_TYPES", "EVENT_SNAPSHOT_FIELDS",
    "RECORD_FIELDS", "validate_record",
]
