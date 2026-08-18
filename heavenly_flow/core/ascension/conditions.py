"""Declarative unlock conditions with a single evaluator.

Activities, discoveries, origins, support arts, breakthrough variants and hidden
hybrids all describe their requirements with the same tree. The evaluator never
returns a bare boolean: it returns a report the UI can render part by part, so a
locked bar can always explain itself without a second, parallel code path.

``Veiled`` is what makes the three knowledge levels (unknown / rumour /
understood) possible without duplicating content: the same condition renders its
numbers as "…" until the matching clue has been found.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol, Sequence

from core.ascension.format import number


class EvaluationContext(Protocol):
    """Everything a condition may ask about the current life."""

    def realm_index(self) -> int: ...
    def sublevel(self) -> int: ...
    def activity_level(self, activity_id: str) -> int: ...
    def activity_cycles(self, activity_id: str) -> int: ...
    def attribute(self, key: str) -> float: ...
    def resource(self, key: str) -> float: ...
    def has_discovery(self, discovery_id: str) -> bool: ...
    def attainment_quality(self, kind: str) -> int: ...
    def previous_life(self, key: str) -> bool: ...
    def origin_id(self) -> str: ...
    def support_art_id(self) -> str: ...
    def age(self) -> float: ...
    def years_remaining(self) -> float: ...
    def life_flag(self, key: str) -> bool: ...
    def label(self, key: str) -> str: ...


@dataclass(frozen=True)
class ConditionPart:
    """One renderable line of a requirement."""

    key: str
    name: str
    current: float
    required: float
    ready: bool
    hidden: bool = False

    def as_dict(self) -> dict:
        return {
            "key": self.key, "name": self.name,
            "current": 0.0 if self.hidden else float(self.current),
            "required": 0.0 if self.hidden else float(self.required),
            "ready": bool(self.ready), "hidden": bool(self.hidden),
            "text": self.text(),
        }

    def text(self) -> str:
        if self.hidden:
            return f"{self.name} …"
        if self.required in (0.0, 1.0) and self.current in (0.0, 1.0):
            return self.name
        return f"{self.name} {number(self.current)}/{number(self.required)}"


@dataclass(frozen=True)
class ConditionReport:
    satisfied: bool
    parts: tuple[ConditionPart, ...] = ()

    def unmet(self) -> tuple[ConditionPart, ...]:
        return tuple(part for part in self.parts if not part.ready)

    def text(self) -> str:
        return ", ".join(part.text() for part in self.unmet())

    def as_dict(self) -> dict:
        return {"satisfied": self.satisfied, "parts": [part.as_dict() for part in self.parts], "text": self.text()}


class Condition:
    """Base class. Subclasses only implement :meth:`report`."""

    def report(self, ctx: EvaluationContext) -> ConditionReport:  # pragma: no cover - abstract
        raise NotImplementedError

    def evaluate(self, ctx: EvaluationContext) -> bool:
        return self.report(ctx).satisfied

    def referenced_ids(self) -> set[str]:
        """Definition ids this condition points at; used by content validation."""
        return set()


def _leaf(key: str, name: str, current: float, required: float) -> ConditionReport:
    ready = current + 1e-9 >= required
    return ConditionReport(ready, (ConditionPart(key, name, current, required, ready),))


@dataclass(frozen=True)
class Always(Condition):
    def report(self, ctx: EvaluationContext) -> ConditionReport:
        return ConditionReport(True, ())


@dataclass(frozen=True)
class RealmAtLeast(Condition):
    index: int

    def report(self, ctx: EvaluationContext) -> ConditionReport:
        return _leaf("realm", ctx.label(f"realm:{self.index}"), ctx.realm_index(), self.index)


@dataclass(frozen=True)
class ActivityLevel(Condition):
    activity_id: str
    level: int

    def report(self, ctx: EvaluationContext) -> ConditionReport:
        return _leaf(f"activity:{self.activity_id}", ctx.label(self.activity_id), ctx.activity_level(self.activity_id), self.level)

    def referenced_ids(self) -> set[str]:
        return {self.activity_id}


@dataclass(frozen=True)
class ActivityCycles(Condition):
    activity_id: str
    cycles: int

    def report(self, ctx: EvaluationContext) -> ConditionReport:
        name = f"{ctx.label(self.activity_id)}, циклов"
        return _leaf(f"cycles:{self.activity_id}", name, ctx.activity_cycles(self.activity_id), self.cycles)

    def referenced_ids(self) -> set[str]:
        return {self.activity_id}


@dataclass(frozen=True)
class AttributeAtLeast(Condition):
    key: str
    value: float

    def report(self, ctx: EvaluationContext) -> ConditionReport:
        return _leaf(self.key, ctx.label(self.key), ctx.attribute(self.key), self.value)


@dataclass(frozen=True)
class ResourceAtLeast(Condition):
    key: str
    value: float

    def report(self, ctx: EvaluationContext) -> ConditionReport:
        return _leaf(self.key, ctx.label(self.key), ctx.resource(self.key), self.value)


@dataclass(frozen=True)
class HasDiscovery(Condition):
    discovery_id: str

    def report(self, ctx: EvaluationContext) -> ConditionReport:
        known = ctx.has_discovery(self.discovery_id)
        return _leaf(f"discovery:{self.discovery_id}", ctx.label(self.discovery_id), 1.0 if known else 0.0, 1.0)

    def referenced_ids(self) -> set[str]:
        return {self.discovery_id}


@dataclass(frozen=True)
class HasAttainment(Condition):
    kind: str
    quality: int = 1

    def report(self, ctx: EvaluationContext) -> ConditionReport:
        return _leaf(f"attainment:{self.kind}", ctx.label(f"attainment:{self.kind}"), ctx.attainment_quality(self.kind), self.quality)


@dataclass(frozen=True)
class PreviousLifeResult(Condition):
    key: str

    def report(self, ctx: EvaluationContext) -> ConditionReport:
        held = ctx.previous_life(self.key)
        return _leaf(f"past:{self.key}", ctx.label(f"past:{self.key}"), 1.0 if held else 0.0, 1.0)


@dataclass(frozen=True)
class OriginIs(Condition):
    origin_ids: tuple[str, ...]

    def report(self, ctx: EvaluationContext) -> ConditionReport:
        held = ctx.origin_id() in self.origin_ids
        name = " / ".join(ctx.label(row) for row in self.origin_ids)
        return _leaf("origin", name, 1.0 if held else 0.0, 1.0)

    def referenced_ids(self) -> set[str]:
        return set(self.origin_ids)


@dataclass(frozen=True)
class SupportArtIs(Condition):
    art_ids: tuple[str, ...]

    def report(self, ctx: EvaluationContext) -> ConditionReport:
        held = ctx.support_art_id() in self.art_ids
        name = " / ".join(ctx.label(row) for row in self.art_ids)
        return _leaf("support_art", name, 1.0 if held else 0.0, 1.0)

    def referenced_ids(self) -> set[str]:
        return set(self.art_ids)


@dataclass(frozen=True)
class AgeAtLeast(Condition):
    years: float

    def report(self, ctx: EvaluationContext) -> ConditionReport:
        return _leaf("age", "возраст", ctx.age(), self.years)


@dataclass(frozen=True)
class YearsRemainingBelow(Condition):
    """Attainment while the thread of life is already thin."""

    years: float

    def report(self, ctx: EvaluationContext) -> ConditionReport:
        remaining = ctx.years_remaining()
        ready = remaining <= self.years
        part = ConditionPart("years_remaining", "осталось лет не больше", remaining, self.years, ready)
        return ConditionReport(ready, (part,))


@dataclass(frozen=True)
class LifeWithout(Condition):
    """A voluntary refusal: this life never used the named crutch."""

    flag: str

    def report(self, ctx: EvaluationContext) -> ConditionReport:
        used = ctx.life_flag(self.flag)
        part = ConditionPart(f"without:{self.flag}", ctx.label(f"without:{self.flag}"), 0.0 if used else 1.0, 1.0, not used)
        return ConditionReport(not used, (part,))


def _merge(children: Sequence[Condition], ctx: EvaluationContext) -> tuple[list[ConditionPart], list[bool]]:
    parts: list[ConditionPart] = []
    flags: list[bool] = []
    for child in children:
        report = child.report(ctx)
        parts.extend(report.parts)
        flags.append(report.satisfied)
    return parts, flags


@dataclass(frozen=True)
class All(Condition):
    children: tuple[Condition, ...]

    def __init__(self, *children: Condition) -> None:
        object.__setattr__(self, "children", tuple(children))

    def report(self, ctx: EvaluationContext) -> ConditionReport:
        parts, flags = _merge(self.children, ctx)
        return ConditionReport(all(flags), tuple(parts))

    def referenced_ids(self) -> set[str]:
        return set().union(*(child.referenced_ids() for child in self.children)) if self.children else set()


@dataclass(frozen=True)
class Any(Condition):
    children: tuple[Condition, ...]

    def __init__(self, *children: Condition) -> None:
        object.__setattr__(self, "children", tuple(children))

    def report(self, ctx: EvaluationContext) -> ConditionReport:
        parts, flags = _merge(self.children, ctx)
        satisfied = any(flags)
        # An "any" group is fully satisfied as soon as one branch is, so its
        # unmet siblings must not keep showing up as blockers in the UI.
        if satisfied:
            parts = [ConditionPart(row.key, row.name, row.current, row.required, True, row.hidden) for row in parts]
        return ConditionReport(satisfied, tuple(parts))

    def referenced_ids(self) -> set[str]:
        return set().union(*(child.referenced_ids() for child in self.children)) if self.children else set()


@dataclass(frozen=True)
class Not(Condition):
    child: Condition

    def report(self, ctx: EvaluationContext) -> ConditionReport:
        inner = self.child.report(ctx)
        parts = tuple(ConditionPart(row.key, f"не {row.name}", row.current, row.required, not inner.satisfied, row.hidden) for row in inner.parts)
        return ConditionReport(not inner.satisfied, parts)

    def referenced_ids(self) -> set[str]:
        return self.child.referenced_ids()


@dataclass(frozen=True)
class Veiled(Condition):
    """Hide exact numbers until the matching clue has been found.

    The requirement is still evaluated normally — the player can satisfy it by
    accident — but the codex shows a hint instead of a formula. This is the
    single mechanism behind "rumour" versus "understood".
    """

    child: Condition
    discovery_id: str
    hint: str = ""

    def report(self, ctx: EvaluationContext) -> ConditionReport:
        inner = self.child.report(ctx)
        if ctx.has_discovery(self.discovery_id):
            return inner
        name = self.hint or "неясное условие"
        parts = tuple(ConditionPart(row.key, name if len(inner.parts) == 1 else row.name, row.current, row.required, row.ready, True) for row in inner.parts)
        return ConditionReport(inner.satisfied, parts)

    def referenced_ids(self) -> set[str]:
        return self.child.referenced_ids() | {self.discovery_id}
