"""Immutable content definitions for MeCultivate builds.

A definition is what the world could contain; a runtime is what this hero
actually has.  They are separate types on purpose: a definition never carries
progress, and a runtime never carries prose.

Everything here is addressed by a stable ``definition_id``.  IDs are part of the
save contract from B2 onward — rename a definition and you break old runs, so
the validator treats duplicates and dangling references as errors.
"""

from __future__ import annotations

from .flaws import FLAWS, FlawAnswer, FlawDefinition, flaw
from .base_maps import (
    BASE_MAPS,
    CROSSWINDS,
    RIVER_ARC,
    RIDGE_SPINE,
    BaseMapDefinition,
    BaseMapSocketDefinition,
    CrossingDefinition,
    MapZoneDefinition,
    RouteCorridorDefinition,
    WaterwayDefinition,
    base_map_for_layout,
    validate_base_map,
)
from .chunks import (
    ANSWER_CATEGORIES,
    CHUNKS,
    ChunkDefinition,
    PlacementSocket,
    chunk,
)
from .landmarks import (
    LANDMARKS,
    LandmarkDefinition,
    landmark_for_content,
    validate_landmarks,
)
from .principles import (
    PRINCIPLE_CAP_DEFAULT,
    PRINCIPLE_CAP_MIN,
    PRINCIPLES,
    PrincipleDefinition,
    principle,
)
from . import combat_forms, stages
from .stages import (
    AIDS,
    PLAYER_STAGES,
    STAGES,
    AidDefinition,
    StageBenefits,
    StageDefinition,
    stage,
    stage_by_index,
)
from .techniques import (
    RECIPES,
    TECHNIQUES,
    DerivationRecipe,
    TechniqueDefinition,
    recipe,
    technique,
)
from .vessels import VESSELS, VesselDefinition, vessel
from .actors import (
    ACTORS,
    ActorDefinition,
    actor,
    validate_actors,
)

__all__ = [
    "FLAWS", "FlawAnswer", "FlawDefinition", "flaw",
    "BASE_MAPS", "RIVER_ARC", "RIDGE_SPINE", "CROSSWINDS",
    "BaseMapDefinition", "BaseMapSocketDefinition",
    "MapZoneDefinition", "WaterwayDefinition", "CrossingDefinition",
    "RouteCorridorDefinition", "base_map_for_layout", "validate_base_map",
    "CHUNKS", "ChunkDefinition", "PlacementSocket", "chunk", "ANSWER_CATEGORIES",
    "LANDMARKS", "LandmarkDefinition", "landmark_for_content", "validate_landmarks",
    "PRINCIPLES", "PrincipleDefinition", "principle",
    "PRINCIPLE_CAP_DEFAULT", "PRINCIPLE_CAP_MIN",
    "VESSELS", "VesselDefinition", "vessel",
    "TECHNIQUES", "TechniqueDefinition", "technique",
    "RECIPES", "DerivationRecipe", "recipe",
    "STAGES", "PLAYER_STAGES", "StageBenefits", "StageDefinition", "stage", "stage_by_index",
    "AIDS", "AidDefinition", "stages", "combat_forms",
    "ACTORS", "ActorDefinition", "actor", "validate_actors",
]
