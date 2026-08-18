"""Authored early-game enemies and persistent place ecology for M2."""

from __future__ import annotations

from dataclasses import dataclass

from core.ids import new_instance_id
from systems.power_budget import prepared_power_profile


@dataclass(frozen=True)
class EnemyMoveDefinition:
    definition_id: str
    name: str
    description: str
    base_power: int
    qi_cost: int
    cooldown: int
    tags: tuple[str, ...]


@dataclass(frozen=True)
class EnemyArchetype:
    definition_id: str
    name: str
    kind: str
    stage: int
    sublevel: int
    path: str
    foundation_factor: float
    condition_factor: float
    move_ids: tuple[str, ...]
    habitat_tags: frozenset[str]
    objective: str
    noncombat_options: tuple[str, ...]
    combat_hp_factor: float
    move_power_factor: float

    @property
    def profile(self):
        return prepared_power_profile(
            self.stage,
            self.sublevel,
            self.foundation_factor,
            self.condition_factor,
        )


@dataclass(frozen=True)
class ThreatTierDefinition:
    tier: int
    name: str
    name_ru: str
    source: str
    faction: str
    tactics: str
    tells: tuple[str, ...]
    loot_ceiling: str
    reasons_to_avoid: tuple[str, ...]
    noncombat_answer: str
    return_signal: str

ENEMY_MOVES: dict[str, EnemyMoveDefinition] = {
    "move.rending_pounce": EnemyMoveDefinition(
        "move.rending_pounce", "Rending Pounce", "A readable leap that punishes exposed movement.",
        20, 4, 2, ("movement", "wound_sinew"),
    ),
    "move.guardian_roll": EnemyMoveDefinition(
        "move.guardian_roll", "Stoneback Roll", "A guarded charge that builds force behind armor.",
        31, 8, 3, ("guard", "impact"),
    ),
    "move.red_mist_dive": EnemyMoveDefinition(
        "move.red_mist_dive", "Red-Mist Dive", "A long approach telegraphed by gathering red vapour.",
        28, 7, 3, ("range", "qi_pressure"),
    ),
    "move.pressure_cry": EnemyMoveDefinition(
        "move.pressure_cry", "Meridian-Shaking Cry", "A pulse that disrupts breathing and Qi control.",
        17, 9, 4, ("control", "wound_meridian"),
    ),
    "move.stolen_blade_feint": EnemyMoveDefinition(
        "move.stolen_blade_feint", "Stolen Blade Feint", "A false surrender conceals a route-side cut.",
        23, 5, 2, ("deception", "weapon"),
    ),
    "move.binding_net": EnemyMoveDefinition(
        "move.binding_net", "Permit-Binder Net", "A weighted net closes the easiest escape route.",
        12, 6, 3, ("control", "escape_denial"),
    ),
}


ENEMY_ARCHETYPES: dict[str, EnemyArchetype] = {
    "enemy.injured_marsh_wolf": EnemyArchetype(
        "enemy.injured_marsh_wolf", "Injured Marsh Wolf", "beast", 1, 7, "Body",
        0.94, 0.82, ("move.rending_pounce", "move.pressure_cry"),
        frozenset({"wild", "beast_habitat"}), "drive_off", ("withdraw", "calm"), 1.45, 1.0,
    ),
    "enemy.burrow_guardian": EnemyArchetype(
        "enemy.burrow_guardian", "Burrow Guardian", "beast", 2, 2, "Body",
        1.04, 1.0, ("move.guardian_roll", "move.rending_pounce"),
        frozenset({"dangerous", "beast_habitat"}), "cross_territory", ("withdraw", "lure_away"), 1.35, 0.9,
    ),
    "enemy.red_mist_crane": EnemyArchetype(
        "enemy.red_mist_crane", "Red-Mist Crane", "beast", 1, 9, "Soul",
        1.02, 1.0, ("move.red_mist_dive", "move.pressure_cry"),
        frozenset({"wild", "beast_habitat"}), "survive_or_redirect", ("withdraw", "calm", "purify"), 1.0, 0.6,
    ),
    "enemy.route_thief": EnemyArchetype(
        "enemy.route_thief", "Route Thief", "cultivator", 1, 8, "Sword",
        1.0, 1.0, ("move.stolen_blade_feint", "move.binding_net"),
        frozenset({"remote"}), "claim_toll", ("withdraw", "negotiate", "surrender", "report"), 1.0, 1.0,
    ),
    "enemy.verdant_outer_rival": EnemyArchetype(
        "enemy.verdant_outer_rival", "Verdant Outer-Court Rival", "cultivator", 2, 6, "Sword",
        1.12, 1.05, ("move.stolen_blade_feint", "move.pressure_cry"),
        frozenset({"sect", "organized"}), "prove_superiority", ("withdraw", "invoke_witness", "offer_proof"), 1.10, 1.15,
    ),
    "enemy.drowned_array_remnant": EnemyArchetype(
        "enemy.drowned_array_remnant", "Drowned Array Remnant", "spirit", 3, 4, "Soul",
        1.18, 1.0, ("move.red_mist_dive", "move.binding_net", "move.pressure_cry"),
        frozenset({"secret", "array"}), "seal_the_intruder", ("withdraw", "decode", "redirect"), 1.45, 1.20,
    ),
}


THREAT_LADDER: tuple[ThreatTierDefinition, ...] = (
    ThreatTierDefinition(0, "Pauper Danger", "Угроза голодранца", "hunger, injury and unguarded roads", "none",
        "one desperate commitment, then flight", ("limping tracks", "a crude toll mark"), "food, hide or a common tool",
        ("a wound costs more than the loot",), "food, distance or calm can end it", "return once one reliable form is trained"),
    ThreatTierDefinition(1, "Local Predator", "Местный хищник", "displaced marsh ecology", "Siltwood packs",
        "territorial pressure and readable lunges", ("silenced frogs", "reed stems cut shoulder-high"), "common medicinal or beast material",
        ("fighting feeds the migration",), "lure it away or restore its route", "return with wound care and route knowledge"),
    ThreatTierDefinition(2, "Organized Toll", "Организованная засада", "failed trade and forged permits", "route thieves",
        "nets, feints and a second watcher", ("fresh permit cord", "cart ruts that end too cleanly"), "one uncommon lot; never a scripture",
        ("the law may blame the survivor",), "pay, expose the seal or report with evidence", "return with witnesses or a counter to binding"),
    ThreatTierDefinition(3, "Institutional Disciple", "Ученик организации", "sect discipline and internal rivalry", "Verdant Reed outer court",
        "prepared sequence backed by status", ("standardized footwork", "witness tokens placed before challenge"), "sect scrip or access; no stolen inheritance",
        ("victory can be politically worse than defeat",), "invoke rules, proof or patronage", "return with a complete mortal scripture and standing"),
    ThreatTierDefinition(4, "Regional Hero", "Герой провинции", "a named actor defending a regional stake", "city, sect or workers",
        "method-specific counters and allies", ("locals leave offerings", "the terrain was prepared in advance"), "rare service, oath or provenance trail",
        ("a pauper cannot trade blows with a finished foundation",), "change the stake, split allies or negotiate", "return after a realm and political preparation"),
    ThreatTierDefinition(5, "Breach Calamity", "Бедствие Разлома", "the broken five-line regulator", "Drowned Observatory array",
        "terrain-wide cycles, not a fair duel", ("water climbs against gravity", "five shadows point at different suns"), "province transformation and a high-inheritance lead",
        ("combat alone worsens the basin",), "redirect, anchor, seal or deliberately abstain", "return only with method action and regional coalition"),
)


ECOLOGICAL_ENEMIES = tuple(
    row for row in ENEMY_ARCHETYPES.values() if row.kind == "beast"
)


def get_enemy_archetype(definition_id: str) -> EnemyArchetype:
    return ENEMY_ARCHETYPES.get(str(definition_id), ENEMY_ARCHETYPES["enemy.injured_marsh_wolf"])


def create_place_ecology(place, rng) -> list[dict]:
    """Create populations once; their tier never follows the player's level."""
    if "beast_habitat" not in getattr(place, "tags", ()):
        return []
    danger = max(1, int(getattr(place, "danger", 5) or 5))
    if danger >= 8:
        pool = [ENEMY_ARCHETYPES["enemy.red_mist_crane"], ENEMY_ARCHETYPES["enemy.burrow_guardian"]]
    elif danger >= 6:
        pool = [ENEMY_ARCHETYPES["enemy.injured_marsh_wolf"], ENEMY_ARCHETYPES["enemy.red_mist_crane"]]
    else:
        pool = [ENEMY_ARCHETYPES["enemy.injured_marsh_wolf"]]
    count = 2 if danger >= 7 else 1
    selected = rng.sample(pool, min(count, len(pool)))
    return [{
        "population_id": new_instance_id("population"),
        "definition_id": archetype.definition_id,
        "name": archetype.name,
        "stage": archetype.stage,
        "sublevel": archetype.sublevel,
        "budget": round(archetype.profile.prepared_budget, 1),
        "count": rng.randint(2, 7),
        "state_version": 0,
    } for archetype in selected]
