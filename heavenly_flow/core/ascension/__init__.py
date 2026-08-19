"""Content definitions for the Path of Ascension incremental mode.

The engine lives in ``core.ascension_incremental``; everything that is content
rather than behaviour lives here. Definitions are addressed by stable ids and
never by their display text, so translations and rewording cannot break saves.
"""

from core.ascension.balance import (
    ASCENSION_SCHEMA,
    BASE_LIFESPAN,
    MAX_CHRONICLE,
    OFFLINE_CAP_SECONDS,
    SECONDS_PER_YEAR,
    STARTING_AGE,
    rank_bonus,
    MAX_ACTIVITY_LEVEL,
    xp_required,
)
from core.ascension.conditions import (
    ActivityCycles,
    ActivityLevel,
    All,
    Any,
    AttributeAtLeast,
    Condition,
    ConditionPart,
    ConditionReport,
    HasAttainment,
    HasDiscovery,
    Not,
    OriginIs,
    PreviousLifeResult,
    RealmAtLeast,
    ResourceAtLeast,
    Veiled,
    YearsRemainingBelow,
)
from core.ascension.activities import ACTIVITIES, ActivityDefinition, activity_by_id
from core.ascension.discoveries import DISCOVERIES, DiscoveryDefinition, discovery_by_id
from core.ascension.legacy import META_UPGRADES
from core.ascension.paths import PATH_MASTERY, PATHS, REALMS
from core.ascension.resources import (
    ATTRIBUTE_IDS,
    LABELS,
    RESOURCE_IDS,
    resource_sources,
)
from core.ascension.visuals import (
    age_stage,
    age_tone,
    aura_colors,
    core_sigil,
    portrait_candidates,
)

__all__ = [
    "ACTIVITIES", "ASCENSION_SCHEMA", "ATTRIBUTE_IDS", "ActivityCycles",
    "ActivityDefinition", "ActivityLevel", "All", "Any", "AttributeAtLeast",
    "BASE_LIFESPAN", "Condition", "ConditionPart", "ConditionReport",
    "DISCOVERIES", "DiscoveryDefinition", "HasAttainment", "HasDiscovery",
    "LABELS", "MAX_CHRONICLE", "META_UPGRADES", "Not", "OFFLINE_CAP_SECONDS",
    "OriginIs", "PATHS", "PATH_MASTERY", "PreviousLifeResult", "REALMS",
    "RESOURCE_IDS", "RealmAtLeast", "ResourceAtLeast", "SECONDS_PER_YEAR",
    "STARTING_AGE", "Veiled", "YearsRemainingBelow", "activity_by_id",
    "age_stage", "age_tone", "aura_colors", "core_sigil", "discovery_by_id",
    "MAX_ACTIVITY_LEVEL", "portrait_candidates", "rank_bonus", "resource_sources", "xp_required",
]
