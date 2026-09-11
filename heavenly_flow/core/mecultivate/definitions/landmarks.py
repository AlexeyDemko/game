"""Small authored map illustrations revealed by player knowledge.

The base painting contains only macro terrain.  A landmark is a transparent
illustration placed at a compatible authored socket; it is never projected to
QML before the hero knows the corresponding place or opportunity.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class LandmarkDefinition:
    definition_id: str
    role: str
    content_id: str
    content_kind: str
    asset_filename: str
    width_fraction: float
    anchor_y: float
    compatible_terrain_tags: tuple[str, ...]


LANDMARKS: tuple[LandmarkDefinition, ...] = (
    LandmarkDefinition(
        "landmark.reed_bay", "home", "reed_bay", "place",
        "reed-bay.png", 0.095, 0.72,
        ("lowland", "reeds", "delta"),
    ),
    LandmarkDefinition(
        "landmark.quiet_ford", "crossing", "quiet_ford", "place",
        "quiet-ford.png", 0.090, 0.70,
        ("river", "ford", "lowland"),
    ),
    LandmarkDefinition(
        "landmark.grey_quarry", "ridge", "grey_quarry", "place",
        "stone-quarry.png", 0.105, 0.76,
        ("mountains", "quarry", "stone", "hills"),
    ),
    LandmarkDefinition(
        "landmark.ruined_monastery", "bells", "ruined_monastery", "opportunity",
        "bell-ruins.png", 0.100, 0.78,
        ("hills", "ruins", "mist", "mountains"),
    ),
    LandmarkDefinition(
        "landmark.iron_grove", "border", "iron_grove", "opportunity",
        "iron-grove.png", 0.115, 0.80,
        ("grove", "foothills", "boundary"),
    ),
    LandmarkDefinition(
        "landmark.rivergate_city", "city", "rivergate_city", "place",
        "rivergate-city.png", 0.135, 0.78,
        ("valley", "road", "riverbank"),
    ),
    LandmarkDefinition(
        "landmark.cloud_step_sect", "sect", "cloud_step_sect", "place",
        "cloud-step-sect.png", 0.120, 0.82,
        ("mountains", "hills", "mist"),
    ),
)

_BY_CONTENT = {row.content_id: row for row in LANDMARKS}


def landmark_for_content(content_id: str) -> LandmarkDefinition | None:
    return _BY_CONTENT.get(content_id)


def validate_landmarks(
        definitions: tuple[LandmarkDefinition, ...] = LANDMARKS) -> list[str]:
    problems: list[str] = []
    ids = [row.definition_id for row in definitions]
    content_ids = [row.content_id for row in definitions]
    assets = [row.asset_filename for row in definitions]
    if len(ids) != len(set(ids)):
        problems.append("duplicate landmark definition id")
    if len(content_ids) != len(set(content_ids)):
        problems.append("duplicate landmark content id")
    if len(assets) != len(set(assets)):
        problems.append("duplicate landmark asset")
    for row in definitions:
        if row.content_kind not in {"place", "opportunity"}:
            problems.append(f"{row.definition_id}: invalid content kind")
        if not row.asset_filename.endswith(".png"):
            problems.append(f"{row.definition_id}: landmark must be PNG")
        if not 0.04 <= row.width_fraction <= 0.18:
            problems.append(f"{row.definition_id}: implausible map scale")
        if not 0.0 <= row.anchor_y <= 1.0:
            problems.append(f"{row.definition_id}: invalid vertical anchor")
        if not row.compatible_terrain_tags:
            problems.append(f"{row.definition_id}: no compatible terrain")
    return problems
