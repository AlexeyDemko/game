"""Primary cultivation methods, distinct from combat arts and techniques."""

from __future__ import annotations

import random
from dataclasses import dataclass, field

from core.ids import make_definition_id, new_instance_id


@dataclass
class CultivationMethod:
    name: str
    archetype: str
    principle: str
    flaw: str
    resource_name: str
    resource_per_refinement: int
    definition_id: str = ""
    method_id: str = field(default_factory=lambda: new_instance_id("method"))
    grade: str = "Disgraced"
    level: int = 1
    insight: float = 0.0
    refinements: int = 0
    max_refinements: int = 3

    def __post_init__(self) -> None:
        if not self.definition_id:
            self.definition_id = make_definition_id("method", self.archetype, self.name)

    @property
    def cultivation_multiplier(self) -> float:
        return 1.025 + self.refinements * 0.045 + (self.level - 1) * 0.035

    @property
    def insight_required(self) -> float:
        return 80.0 + self.level * 40.0

    @property
    def insight_progress(self) -> float:
        return min(100.0, self.insight / self.insight_required * 100.0)

    @property
    def next_condition(self) -> str:
        if self.refinements < self.max_refinements:
            return f"Refine {self.resource_per_refinement} × {self.resource_name} ({self.refinements}/{self.max_refinements} nodes opened)"
        if self.insight < self.insight_required:
            return f"Accumulate insight through cultivation ({self.insight_progress:.0f}%)"
        return "Breakthrough insight is ready"

    def practice(self, cultivation_gain: float) -> None:
        if cultivation_gain > 0:
            self.insight += cultivation_gain * 2.2

    def can_refine(self, inventory) -> bool:
        return self.refinements < self.max_refinements and inventory.has_item(self.resource_name, self.resource_per_refinement)

    def refine(self, inventory) -> bool:
        if not self.can_refine(inventory):
            return False
        inventory.remove_item(self.resource_name, self.resource_per_refinement)
        self.refinements += 1
        return True

    def to_dict(self) -> dict:
        return {
            "definition_id": self.definition_id, "method_id": self.method_id,
            "name": self.name, "archetype": self.archetype,
            "principle": self.principle, "flaw": self.flaw, "resource_name": self.resource_name,
            "resource_per_refinement": self.resource_per_refinement, "grade": self.grade,
            "level": self.level, "insight": self.insight, "refinements": self.refinements,
            "max_refinements": self.max_refinements,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "CultivationMethod":
        return cls(**{key: value for key, value in data.items() if key in cls.__dataclass_fields__})


def create_starter_methods() -> list[CultivationMethod]:
    return [
        CultivationMethod(
            definition_id="method.five_elements.fragmented",
            name="Fragmented Five Phases Cycle", archetype="Five Elements",
            principle="Turn Wood, Fire, Earth, Metal and Water into one circulating foundation.",
            flaw="Only three of the five circulation diagrams survived; elemental imbalance slows every cycle.",
            resource_name="Five-Color Essence", resource_per_refinement=1,
        ),
        CultivationMethod(
            definition_id="method.yin_yang.faded_turning",
            name="Faded Yin-Yang Turning Art", archetype="Yin–Yang",
            principle="Alternate still Yin accumulation with explosive Yang circulation.",
            flaw="The dusk transition is missing, causing painful qi turbulence between the two halves.",
            resource_name="Moon Dew", resource_per_refinement=1,
        ),
        CultivationMethod(
            definition_id="method.precious_body.tarnished",
            name="Tarnished Precious Body Sutra", archetype="Body Tempering",
            principle="Temper skin, marrow and organs until the mortal body becomes a cultivation vessel.",
            flaw="A cheap guard-school copy; its first tempering leaves the body stiff and bruised.",
            resource_name="Refined Iron Sand", resource_per_refinement=1,
        ),
    ]


def random_starter_method() -> CultivationMethod:
    return random.choice(create_starter_methods())
