"""Current authored-content adapter for the M0 definition validator."""

from __future__ import annotations

from core.definitions import DefinitionRecord, DefinitionRegistry
from core.ids import make_definition_id
from core.situations import PLACE_KIND_DEFINITIONS
from systems.cultivation_methods import create_starter_methods
from systems.aftermath import WOUND_DEFINITIONS
from systems.enemies import ENEMY_ARCHETYPES, ENEMY_MOVES
from systems.items import ITEMS_DATABASE
from systems.techniques import create_slice_techniques, create_starter_techniques
from systems.situation_director import all_situation_specs
from systems.economy import RESOURCE_DEFINITIONS
from systems.crafting import RECIPE_DEFINITIONS, validate_recipes
from systems.tasks import TASK_TEMPLATES


def build_core_definition_registry() -> DefinitionRegistry:
    registry = DefinitionRegistry()
    for item in ITEMS_DATABASE.values():
        registry.register(DefinitionRecord(item.definition_id))
    for technique in [*create_starter_techniques(), *create_slice_techniques()]:
        registry.register(DefinitionRecord(technique.definition_id))
    for method in create_starter_methods():
        registry.register(DefinitionRecord(
            method.definition_id,
            references=(make_definition_id("item", method.resource_name),),
        ))
    for definition in PLACE_KIND_DEFINITIONS.values():
        registry.register(DefinitionRecord(definition.definition_id))
    for spec in all_situation_specs():
        registry.register(DefinitionRecord(
            spec.definition_id,
            required_tags=spec.required_all_tags,
            forbidden_tags=spec.forbidden_tags,
        ))
    for move in ENEMY_MOVES.values():
        registry.register(DefinitionRecord(move.definition_id))
    for enemy in ENEMY_ARCHETYPES.values():
        registry.register(DefinitionRecord(
            enemy.definition_id,
            references=enemy.move_ids,
        ))
    for wound in WOUND_DEFINITIONS.values():
        registry.register(DefinitionRecord(wound.definition_id))
    for resource in RESOURCE_DEFINITIONS.values():
        registry.register(DefinitionRecord(
            resource.definition_id,
            references=(f"item.{resource.item_key}",),
        ))
    for recipe in RECIPE_DEFINITIONS.values():
        registry.register(DefinitionRecord(
            recipe.definition_id,
            references=tuple(resource_id for resource_id, _quantity in recipe.inputs),
        ))
    for task in TASK_TEMPLATES:
        registry.register(DefinitionRecord(
            task.definition_id,
            references=(task.reward_resource_id,),
        ))
    recipe_errors = validate_recipes(set(RESOURCE_DEFINITIONS))
    if recipe_errors:
        raise ValueError("; ".join(recipe_errors))
    return registry


def validate_core_definitions() -> DefinitionRegistry:
    registry = build_core_definition_registry()
    registry.assert_valid()
    return registry
