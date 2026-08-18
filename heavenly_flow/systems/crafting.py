"""Twelve authored M4 recipe contracts.

Execution UI belongs to the later crafting milestone; M4 establishes real input
dependencies so producers, tasks and shortages already share one vocabulary.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class RecipeDefinition:
    definition_id: str
    name: str
    name_ru: str
    category: str
    station: str
    inputs: tuple[tuple[str, int], ...]
    output_item_key: str
    output_quantity: int = 1
    decision: str = "safe / standard / ambitious quality target"


RECIPE_DEFINITIONS: dict[str, RecipeDefinition] = {
    row.definition_id: row for row in (
        RecipeDefinition("recipe.meridian_cooling_paste", "Meridian Cooling Paste", "Охлаждающая паста для меридианов", "alchemy", "healer", (("resource.moon_dew", 1), ("resource.bitter_reed", 2)), "meridian_cooling_paste"),
        RecipeDefinition("recipe.bone_setting_poultice", "Bone-Setting Poultice", "Припарка для сращивания костей", "alchemy", "healer", (("resource.cooling_moss", 2), ("resource.burrow_beast_marrow", 1)), "bone_setting_poultice"),
        RecipeDefinition("recipe.reed_clearing_draught", "Reed-Clearing Draught", "Отвар очищающего тростника", "alchemy", "healer", (("resource.bitter_reed", 2), ("resource.clean_river_water", 2)), "reed_clearing_draught"),
        RecipeDefinition("recipe.balanced_gate_pill", "Balanced Gate Pill", "Пилюля уравновешенных врат", "alchemy", "pill_pavilion", (("resource.five_color_essence", 1), ("resource.moon_dew", 1), ("resource.loam_heart", 1)), "balanced_gate_pill"),
        RecipeDefinition("recipe.treat_brace_timber", "Treat Brace Timber", "Пропитать распорную древесину", "tempering", "workshop", (("resource.brace_timber", 2), ("resource.marsh_resin", 1)), "treated_brace_timber"),
        RecipeDefinition("recipe.refine_iron_sand", "Refine Iron Sand", "Очистить железный песок", "tempering", "forge", (("resource.common_iron_ore", 2), ("resource.clean_river_water", 1)), "refined_iron_sand"),
        RecipeDefinition("recipe.quarry_vest_repair", "Repair Quarry Guard Vest", "Починить шахтёрский защитный жилет", "tempering", "forge", (("resource.burrow_beast_hide", 1), ("resource.refined_iron_sand", 1)), "quarry_guard_vest"),
        RecipeDefinition("recipe.body_infusion_salve", "Body Infusion Salve", "Мазь для закалки тела", "tempering", "healer", (("resource.burrow_beast_marrow", 1), ("resource.refined_iron_sand", 1), ("resource.ember_pearl", 1)), "body_infusion_salve"),
        RecipeDefinition("recipe.five_line_diagnostic_set", "Five-Line Diagnostic Set", "Набор диагностики пяти линий", "array", "array_table", (("resource.five_color_essence", 1), ("resource.array_ink", 1)), "five_line_diagnostic_set"),
        RecipeDefinition("recipe.dusk_lamp", "Dusk Turning Lamp", "Светильник сумеречного перехода", "array", "array_table", (("resource.moon_dew", 1), ("resource.storm_glass", 1), ("resource.array_ink", 1)), "dusk_turning_lamp"),
        RecipeDefinition("recipe.route_ward", "Reed Route Ward", "Оберег тростникового пути", "array", "array_table", (("resource.wood_sap_essence", 1), ("resource.array_ink", 1), ("resource.marsh_resin", 1)), "reed_route_ward"),
        RecipeDefinition("recipe.suppression_seal", "Elemental Suppression Seal", "Печать подавления стихий", "array", "array_table", (("resource.loam_heart", 1), ("resource.deepwater_pearl", 1), ("resource.array_ink", 1)), "elemental_suppression_seal"),
    )
}


def validate_recipes(resource_ids: set[str]) -> list[str]:
    errors = []
    for recipe in RECIPE_DEFINITIONS.values():
        for resource_id, quantity in recipe.inputs:
            if resource_id not in resource_ids:
                errors.append(f"{recipe.definition_id}: unknown input {resource_id}")
            if quantity <= 0:
                errors.append(f"{recipe.definition_id}: invalid quantity for {resource_id}")
    return errors

