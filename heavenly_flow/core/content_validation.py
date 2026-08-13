"""Current authored-content adapter for the M0 definition validator."""

from __future__ import annotations

from core.definitions import DefinitionRecord, DefinitionRegistry
from core.ids import make_definition_id
from core.situations import BEAST_INCIDENT_SPEC
from systems.cultivation_methods import create_starter_methods
from systems.items import ITEMS_DATABASE
from systems.techniques import create_starter_techniques


def build_core_definition_registry() -> DefinitionRegistry:
    registry = DefinitionRegistry()
    for item in ITEMS_DATABASE.values():
        registry.register(DefinitionRecord(item.definition_id))
    for technique in create_starter_techniques():
        registry.register(DefinitionRecord(technique.definition_id))
    for method in create_starter_methods():
        registry.register(DefinitionRecord(
            method.definition_id,
            references=(make_definition_id("item", method.resource_name),),
        ))
    registry.register(DefinitionRecord(
        BEAST_INCIDENT_SPEC.definition_id,
        required_tags=BEAST_INCIDENT_SPEC.required_all_tags,
        forbidden_tags=BEAST_INCIDENT_SPEC.forbidden_tags,
    ))
    return registry


def validate_core_definitions() -> DefinitionRegistry:
    registry = build_core_definition_registry()
    registry.assert_valid()
    return registry
