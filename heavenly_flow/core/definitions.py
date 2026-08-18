"""Minimal data-definition registry and referential validation for M0."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterable, Mapping

from core.ids import is_definition_id


@dataclass(frozen=True)
class DefinitionRecord:
    definition_id: str
    references: tuple[str, ...] = ()
    localization_keys: tuple[str, ...] = ()
    required_tags: frozenset[str] = field(default_factory=frozenset)
    forbidden_tags: frozenset[str] = field(default_factory=frozenset)


@dataclass(frozen=True)
class DefinitionIssue:
    code: str
    definition_id: str
    detail: str


class DefinitionValidationError(ValueError):
    def __init__(self, issues: Iterable[DefinitionIssue]):
        self.issues = tuple(issues)
        message = "; ".join(f"{issue.code}:{issue.definition_id}" for issue in self.issues)
        super().__init__(message or "definition validation failed")


class DefinitionRegistry:
    """Collect definitions first, validate cross-references second."""

    def __init__(self):
        self._records: list[DefinitionRecord] = []

    def register(self, record: DefinitionRecord) -> None:
        self._records.append(record)

    def extend(self, records: Iterable[DefinitionRecord]) -> None:
        for record in records:
            self.register(record)

    @property
    def records(self) -> tuple[DefinitionRecord, ...]:
        return tuple(self._records)

    def validate(self, localization: Mapping[str, object] | None = None) -> list[DefinitionIssue]:
        localization = localization or {}
        issues: list[DefinitionIssue] = []
        counts: dict[str, int] = {}
        for record in self._records:
            counts[record.definition_id] = counts.get(record.definition_id, 0) + 1
            if not is_definition_id(record.definition_id):
                issues.append(DefinitionIssue(
                    "definition.invalid_id", record.definition_id,
                    "Expected a dotted lower_snake_case identifier.",
                ))
            overlap = record.required_tags & record.forbidden_tags
            if overlap:
                issues.append(DefinitionIssue(
                    "definition.contradictory_tags", record.definition_id,
                    f"Tags are both required and forbidden: {sorted(overlap)}",
                ))

        known_ids = set(counts)
        for definition_id, count in counts.items():
            if count > 1:
                issues.append(DefinitionIssue(
                    "definition.duplicate_id", definition_id, f"Registered {count} times.",
                ))

        for record in self._records:
            for reference in record.references:
                if reference not in known_ids:
                    issues.append(DefinitionIssue(
                        "definition.missing_reference", record.definition_id, reference,
                    ))
            for key in record.localization_keys:
                if key not in localization:
                    issues.append(DefinitionIssue(
                        "definition.missing_localization", record.definition_id, key,
                    ))
        return sorted(issues, key=lambda row: (row.definition_id, row.code, row.detail))

    def assert_valid(self, localization: Mapping[str, object] | None = None) -> None:
        issues = self.validate(localization=localization)
        if issues:
            raise DefinitionValidationError(issues)
