"""
Item, inventory and Heavenly Eye systems for Heavenly Flow.

The module keeps a small curated database for starter/legacy content, while all
normal rewards and gacha results are generated procedurally.
"""

from __future__ import annotations

import copy
import random
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, Iterable, List, Optional

from core.config import (
    HEAVENLY_EYE_COOLDOWN_MAX_TICKS,
    HEAVENLY_EYE_COOLDOWN_MIN_TICKS,
    HEAVENLY_EYE_INITIAL_MAX_TICKS,
    HEAVENLY_EYE_INITIAL_MIN_TICKS,
)


class ItemRarity(Enum):
    """Item rarity levels, ordered from mundane to world-changing."""

    COMMON = "Common"
    UNCOMMON = "Uncommon"
    RARE = "Rare"
    EPIC = "Epic"
    LEGENDARY = "Legendary"
    MYTHIC = "Mythic"
    HEAVENLY = "Heavenly"

    @property
    def color(self) -> str:
        return {
            ItemRarity.COMMON: "#B8B8B8",
            ItemRarity.UNCOMMON: "#55CC66",
            ItemRarity.RARE: "#4F9DFF",
            ItemRarity.EPIC: "#B36BFF",
            ItemRarity.LEGENDARY: "#FF9F43",
            ItemRarity.MYTHIC: "#FF4D5A",
            ItemRarity.HEAVENLY: "#FFD700",
        }[self]

    @property
    def rank(self) -> int:
        return list(ItemRarity).index(self)

    @property
    def weight(self) -> float:
        """Base generation weight, close to GDD 13.4 probabilities."""
        return {
            ItemRarity.COMMON: 50.0,
            ItemRarity.UNCOMMON: 25.0,
            ItemRarity.RARE: 15.0,
            ItemRarity.EPIC: 7.0,
            ItemRarity.LEGENDARY: 2.5,
            ItemRarity.MYTHIC: 0.45,
            ItemRarity.HEAVENLY: 0.05,
        }[self]

    @property
    def power_multiplier(self) -> float:
        return {
            ItemRarity.COMMON: 1.0,
            ItemRarity.UNCOMMON: 1.5,
            ItemRarity.RARE: 2.5,
            ItemRarity.EPIC: 5.0,
            ItemRarity.LEGENDARY: 10.0,
            ItemRarity.MYTHIC: 25.0,
            ItemRarity.HEAVENLY: 100.0,
        }[self]

    @classmethod
    def from_value(cls, value: object) -> "ItemRarity":
        if isinstance(value, ItemRarity):
            return value
        text = str(value or "Common").strip().lower()
        for rarity in cls:
            if text in {rarity.name.lower(), rarity.value.lower()}:
                return rarity
        return cls.COMMON


class ItemType(Enum):
    """Item type categories used by gameplay systems."""

    CULTIVATION_PILL = "Cultivation Pill"
    BREAKTHROUGH_PILL = "Breakthrough Pill"
    TECHNIQUE = "Technique"
    ARTIFACT = "Artifact"
    MATERIAL = "Material"
    WEAPON = "Weapon"
    ARMOR = "Armor"
    CURRENCY = "Currency"
    MISC = "Miscellaneous"

    @classmethod
    def from_value(cls, value: object) -> "ItemType":
        if isinstance(value, ItemType):
            return value

        text = str(value or "misc").strip().lower().replace("_", " ")
        aliases = {
            "pill": cls.CULTIVATION_PILL,
            "cultivation": cls.CULTIVATION_PILL,
            "cultivation pill": cls.CULTIVATION_PILL,
            "breakthrough": cls.BREAKTHROUGH_PILL,
            "breakthrough pill": cls.BREAKTHROUGH_PILL,
            "technique": cls.TECHNIQUE,
            "manual": cls.TECHNIQUE,
            "artifact": cls.ARTIFACT,
            "material": cls.MATERIAL,
            "weapon": cls.WEAPON,
            "armor": cls.ARMOR,
            "currency": cls.CURRENCY,
            "misc": cls.MISC,
            "miscellaneous": cls.MISC,
        }
        if text in aliases:
            return aliases[text]

        for item_type in cls:
            if text in {item_type.name.lower().replace("_", " "), item_type.value.lower()}:
                return item_type
        return cls.MISC


@dataclass
class Item:
    """A generated or curated game item."""

    name: str
    item_type: ItemType
    rarity: ItemRarity
    description: str
    effect_value: float = 0.0
    effect_description: str = ""
    stage_requirement: int = 1
    origin: str = ""
    secondary_effects: List[str] = field(default_factory=list)
    unique: bool = False
    quantity: int = 1
    stackable: bool = False

    def __str__(self) -> str:
        quantity = f" x{self.quantity}" if self.quantity > 1 else ""
        return f"[{self.rarity.value}] {self.name}{quantity}"

    def can_use_at_stage(self, stage: int) -> bool:
        return stage >= self.stage_requirement

    def to_dict(self) -> Dict:
        return {
            "name": self.name,
            "type": self.item_type.value,
            "rarity": self.rarity.value,
            "description": self.description,
            "effect_value": self.effect_value,
            "effect_description": self.effect_description,
            "stage_requirement": self.stage_requirement,
            "origin": self.origin,
            "secondary_effects": list(self.secondary_effects),
            "unique": self.unique,
            "quantity": self.quantity,
            "stackable": self.stackable,
        }

    @classmethod
    def from_dict(cls, data: Dict) -> "Item":
        """Convert both the old dict format and the new serialized format."""
        item_type = ItemType.from_value(data.get("type", data.get("item_type")))
        rarity = ItemRarity.from_value(data.get("rarity", "Common"))

        effect_value = data.get("effect_value")
        if effect_value is None:
            if item_type == ItemType.CULTIVATION_PILL:
                effect_value = data.get("cultivation_bonus", 0.0)
            elif item_type == ItemType.BREAKTHROUGH_PILL:
                effect_value = data.get("success_bonus", 0.0)
            else:
                effect_value = data.get("value", 0.0)

        stackable_default = item_type in {
            ItemType.CULTIVATION_PILL,
            ItemType.BREAKTHROUGH_PILL,
            ItemType.MATERIAL,
            ItemType.CURRENCY,
        }

        return cls(
            name=data.get("name", "Unknown Item"),
            item_type=item_type,
            rarity=rarity,
            description=data.get("description", ""),
            effect_value=float(effect_value or 0.0),
            effect_description=data.get("effect_description", ""),
            stage_requirement=int(data.get("stage_requirement", 1) or 1),
            origin=data.get("origin", ""),
            secondary_effects=list(data.get("secondary_effects", [])),
            unique=bool(data.get("unique", False)),
            quantity=max(1, int(data.get("quantity", 1) or 1)),
            stackable=bool(data.get("stackable", stackable_default)),
        )


# Curated items remain useful as deterministic starter/quest rewards.
ITEMS_DATABASE: Dict[str, Item] = {
    "basic_spirit_stone": Item(
        name="Basic Spirit Stone",
        item_type=ItemType.CURRENCY,
        rarity=ItemRarity.COMMON,
        description="A low-grade spirit stone containing a trace of spiritual energy.",
        effect_description="Common cultivation currency",
        stackable=True,
        quantity=10,
    ),
    "qi_breakthrough_pill": Item(
        name="Qi Breakthrough Pill",
        item_type=ItemType.BREAKTHROUGH_PILL,
        rarity=ItemRarity.UNCOMMON,
        description="A pill that stabilizes the meridians during a breakthrough.",
        effect_value=0.15,
        effect_description="+15% breakthrough success chance",
        stage_requirement=1,
        stackable=True,
    ),
    "basic_cultivation_pill": Item(
        name="Basic Cultivation Pill",
        item_type=ItemType.CULTIVATION_PILL,
        rarity=ItemRarity.COMMON,
        description="A simple pill that releases concentrated spiritual energy.",
        effect_value=8.0,
        effect_description="Immediately gain 8% cultivation progress",
        stage_requirement=1,
        stackable=True,
    ),
}


class Inventory:
    """Single inventory implementation for both Player and NPC objects."""

    def __init__(self, max_slots: int = 20):
        self.items: List[Item] = []
        self.max_slots = max_slots

    def __len__(self) -> int:
        return sum(item.quantity for item in self.items)

    def __iter__(self):
        return iter(self.items)

    def __getitem__(self, index: int) -> Item:
        return self.items[index]

    def __contains__(self, item_name: object) -> bool:
        if isinstance(item_name, Item):
            return item_name in self.items
        return self.has_item(str(item_name))

    @property
    def used_slots(self) -> int:
        return len(self.items)

    @property
    def free_slots(self) -> int:
        return max(0, self.max_slots - self.used_slots)

    def is_full(self) -> bool:
        return self.used_slots >= self.max_slots

    def add_item(self, item: Item) -> bool:
        """Add an item, stacking compatible consumables/materials when possible."""
        if not isinstance(item, Item):
            raise TypeError("Inventory accepts Item objects only")

        if item.stackable and not item.unique:
            for existing in self.items:
                if (
                    existing.stackable
                    and not existing.unique
                    and existing.name == item.name
                    and existing.item_type == item.item_type
                    and existing.rarity == item.rarity
                ):
                    existing.quantity += item.quantity
                    return True

        if self.is_full():
            return False

        self.items.append(copy.deepcopy(item))
        return True

    def get_item(self, item_name: str) -> Optional[Item]:
        for item in self.items:
            if item.name == item_name:
                return item
        return None

    def remove_item(self, item_name: str, quantity: int = 1) -> Optional[Item]:
        """Remove quantity from a stack and return the removed item."""
        quantity = max(1, quantity)
        for index, item in enumerate(self.items):
            if item.name != item_name:
                continue

            if item.quantity > quantity:
                item.quantity -= quantity
                removed = copy.deepcopy(item)
                removed.quantity = quantity
                return removed

            return self.items.pop(index)
        return None

    def has_item(self, item_name: str, quantity: int = 1) -> bool:
        item = self.get_item(item_name)
        return item is not None and item.quantity >= quantity

    def get_items_by_type(self, item_type: ItemType) -> List[Item]:
        return [item for item in self.items if item.item_type == item_type]

    def get_items_by_rarity(self, rarity: ItemRarity) -> List[Item]:
        return [item for item in self.items if item.rarity == rarity]

    def clear(self) -> None:
        self.items.clear()

    def get_best_breakthrough_item(self, character_stage: int) -> Optional[Item]:
        candidates = [
            item
            for item in self.items
            if item.item_type == ItemType.BREAKTHROUGH_PILL
            and item.can_use_at_stage(character_stage)
        ]
        if not candidates:
            return None
        return max(candidates, key=lambda item: (item.effect_value, item.rarity.rank))

    def get_breakthrough_bonus(self, character_stage: Optional[int] = None) -> float:
        """Return the bonus of the best usable pill, not the sum of every pill."""
        if character_stage is None:
            candidates = self.get_items_by_type(ItemType.BREAKTHROUGH_PILL)
            return max((item.effect_value for item in candidates), default=0.0)
        item = self.get_best_breakthrough_item(character_stage)
        return item.effect_value if item else 0.0

    def consume_breakthrough_item(self, character_stage: int) -> Optional[Item]:
        item = self.get_best_breakthrough_item(character_stage)
        if not item:
            return None
        return self.remove_item(item.name, 1)

    def get_summary(self) -> List[str]:
        return [str(item) for item in self.items]

    def get_item_names(self) -> List[str]:
        return [item.name for item in self.items]

    def to_list(self) -> List[Dict]:
        return [item.to_dict() for item in self.items]

    @classmethod
    def from_list(cls, items: Iterable[Dict], max_slots: int = 20) -> "Inventory":
        inventory = cls(max_slots=max_slots)
        for data in items:
            inventory.add_item(Item.from_dict(data))
        return inventory


class ProceduralItemFactory:
    """Combinatorial item generator based on GDD section 13."""

    PREFIXES = [
        "Ancient", "Forgotten", "Heavenly", "Demonic", "Bloodstained",
        "Emerald", "Void", "Sealed", "Awakened", "Cursed", "Silent",
        "Starforged", "Moonlit", "Ninefold", "Primordial", "Stormbound",
    ]

    ROOTS = {
        ItemType.CULTIVATION_PILL: ["Lotus Elixir", "Qi Nectar", "Jade Extract", "Spirit Dew", "Cloud Powder"],
        ItemType.BREAKTHROUGH_PILL: ["Meridian Pill", "Foundation Elixir", "Heaven Gate Pill", "Core Nectar"],
        ItemType.TECHNIQUE: ["Sword", "Dragon", "Thunder", "Shadow", "Blood", "Star", "Void", "Lotus"],
        ItemType.ARTIFACT: ["Mirror", "Bell", "Pagoda", "Ring", "Needle", "Seal", "Compass"],
        ItemType.MATERIAL: ["Crystal", "Ore", "Herb", "Essence", "Feather", "Scale", "Bone"],
        ItemType.WEAPON: ["Blade", "Sword", "Spear", "Fan", "Bow", "Halberd"],
        ItemType.ARMOR: ["Robe", "Mail", "Mantle", "Bracers", "Crown"],
    }

    SUFFIXES = {
        ItemType.CULTIVATION_PILL: ["of Clear Mind", "of Flowing Qi", "of Nine Breaths", "of the Jade Spring"],
        ItemType.BREAKTHROUGH_PILL: ["of Heaven's Gate", "of Stable Foundations", "of the Golden Path", "of Ascension"],
        ItemType.TECHNIQUE: ["Scripture", "Art", "Method", "Canon", "Mantra", "Sutra"],
        ItemType.ARTIFACT: ["of Echoing Fate", "of the Hidden Moon", "of Thousand Spirits", "of Returning Light"],
        ItemType.MATERIAL: ["of the Deep Earth", "of Dragon Veins", "of the Astral Sea", "of Pure Yang"],
        ItemType.WEAPON: ["of Thunder", "of Frost", "of Falling Stars", "of the Void", "of Dragon Blood"],
        ItemType.ARMOR: ["of Mountain Breath", "of Silent Waters", "of Phoenix Ash", "of the Iron Body"],
    }

    ORIGIN_MASTERS = ["Master Yun", "Immortal Xu", "Sage Lian", "Demon Lord Hei", "Artificer Mo", "Elder Shen"]
    ORIGIN_PLACES = ["Cloudpeak", "the Ruins of Red Lotus Sect", "Nine Rivers Valley", "Starfall Crater", "the Silent Sea"]

    TYPE_WEIGHTS = {
        ItemType.CULTIVATION_PILL: 22,
        ItemType.BREAKTHROUGH_PILL: 10,
        ItemType.TECHNIQUE: 12,
        ItemType.ARTIFACT: 12,
        ItemType.MATERIAL: 24,
        ItemType.WEAPON: 12,
        ItemType.ARMOR: 8,
    }

    @classmethod
    def _roll_rarity(cls, luck: float, min_rarity: ItemRarity) -> ItemRarity:
        luck = max(1.0, min(100.0, float(luck)))
        rarities = [rarity for rarity in ItemRarity if rarity.rank >= min_rarity.rank]
        weights: List[float] = []

        luck_factor = (luck - 50.0) / 50.0
        for rarity in rarities:
            # Positive luck raises high-rarity weights; poor luck lowers them.
            rarity_adjustment = 1.0 + max(0, rarity.rank) * 0.14 * luck_factor
            weights.append(max(0.001, rarity.weight * max(0.08, rarity_adjustment)))

        return random.choices(rarities, weights=weights, k=1)[0]

    @classmethod
    def _roll_type(cls) -> ItemType:
        types = list(cls.TYPE_WEIGHTS)
        return random.choices(types, weights=[cls.TYPE_WEIGHTS[t] for t in types], k=1)[0]

    @classmethod
    def _generate_origin(cls, rarity: ItemRarity) -> str:
        master = random.choice(cls.ORIGIN_MASTERS)
        place = random.choice(cls.ORIGIN_PLACES)
        origins = [
            f"Created by {master} during a closed-door cultivation retreat.",
            f"Recovered from {place} after centuries without an owner.",
            f"Forged where the spiritual veins beneath {place} converge.",
            f"Passed down from {master} and marked by an incomplete inscription.",
        ]
        if rarity.rank >= ItemRarity.EPIC.rank:
            origins.extend([
                f"Its true name was erased from the records of {place}; only {master} is mentioned in surviving fragments.",
                f"A unique treasure said to have changed hands during the fall of {place}.",
            ])
        return random.choice(origins)

    @classmethod
    def _generate_name(cls, item_type: ItemType, rarity: ItemRarity) -> str:
        prefix = random.choice(cls.PREFIXES)
        root = random.choice(cls.ROOTS[item_type])
        suffix = random.choice(cls.SUFFIXES[item_type])

        if item_type == ItemType.TECHNIQUE:
            philosophies = ["Imperial", "Wandering", "Sage", "Demonic", "Warrior", "Monastic"]
            return f"{random.choice(philosophies)} {prefix} {root} {suffix}"

        if rarity.rank >= ItemRarity.EPIC.rank:
            epithets = ["Heaven-Sundering", "World-Quieting", "Fate-Binding", "Nine-Rebirth", "Dragon-Waking"]
            return f"{random.choice(epithets)} {root} {suffix}"

        return f"{prefix} {root} {suffix}"

    @classmethod
    def _effect_for(cls, item_type: ItemType, rarity: ItemRarity, stage: int) -> tuple[float, str, List[str]]:
        power = rarity.power_multiplier
        secondary: List[str] = []

        if item_type == ItemType.CULTIVATION_PILL:
            value = min(45.0, 5.0 + 2.0 * power + stage)
            description = f"Immediately gain {value:.1f}% cultivation progress"
        elif item_type == ItemType.BREAKTHROUGH_PILL:
            value = min(0.40, 0.05 + 0.025 * power)
            description = f"+{value * 100:.0f}% breakthrough success chance"
        elif item_type == ItemType.TECHNIQUE:
            value = min(1.25, 0.04 + 0.018 * power)
            description = f"Cultivation technique multiplier +{value * 100:.0f}%"
        elif item_type == ItemType.ARTIFACT:
            value = min(0.50, 0.03 + 0.018 * power)
            description = f"Passive fortune resonance +{value * 100:.0f}%"
        elif item_type == ItemType.WEAPON:
            value = 5.0 + 4.0 * power + stage * 2.0
            description = f"Weapon power {value:.0f}"
        elif item_type == ItemType.ARMOR:
            value = 4.0 + 3.5 * power + stage * 2.0
            description = f"Defensive power {value:.0f}"
        else:
            value = max(1.0, power)
            description = "A spiritually active crafting material"

        extra_count = min(3, max(0, rarity.rank - ItemRarity.UNCOMMON.rank))
        extra_pool = [
            "+Qi stability", "+spiritual perception", "+resistance to qi deviation",
            "+fortune while exploring", "+compatibility with formations", "+meridian resilience",
        ]
        if extra_count:
            secondary = random.sample(extra_pool, min(extra_count, len(extra_pool)))

        return round(value, 3), description, secondary

    @classmethod
    def create_random_item(
        cls,
        stage: int = 1,
        luck: float = 50.0,
        item_type: Optional[ItemType] = None,
        min_rarity: ItemRarity = ItemRarity.COMMON,
    ) -> Item:
        stage = max(1, int(stage))
        item_type = item_type or cls._roll_type()
        rarity = cls._roll_rarity(luck, min_rarity)
        name = cls._generate_name(item_type, rarity)
        value, effect_description, secondary = cls._effect_for(item_type, rarity, stage)
        unique = rarity.rank >= ItemRarity.EPIC.rank
        stackable = item_type in {
            ItemType.CULTIVATION_PILL,
            ItemType.BREAKTHROUGH_PILL,
            ItemType.MATERIAL,
        } and not unique

        origin = cls._generate_origin(rarity)
        description = f"{origin} {effect_description}."

        return Item(
            name=name,
            item_type=item_type,
            rarity=rarity,
            description=description,
            effect_value=value,
            effect_description=effect_description,
            stage_requirement=max(1, min(stage, 1 + rarity.rank // 2)),
            origin=origin,
            secondary_effects=secondary,
            unique=unique,
            stackable=stackable,
        )


class GachaSystem:
    """
    Persistent Heavenly Eye system.

    The Eye opens as an unpredictable world omen. The player cannot spam it or
    buy extra attempts: after one vision the heavens close again for several
    game days. Pity survives between openings.
    """

    def __init__(self):
        self.pity_counter = 0
        self.total_pulls = 0
        self.next_available_tick: Optional[int] = None
        self._is_ready = False

    def initialize_clock(self, current_tick: int = 0) -> None:
        if self.next_available_tick is None and not self._is_ready:
            self.next_available_tick = current_tick + random.randint(
                HEAVENLY_EYE_INITIAL_MIN_TICKS,
                HEAVENLY_EYE_INITIAL_MAX_TICKS,
            )

    def update(self, current_tick: int) -> bool:
        """Return True only on the tick when a new omen becomes available."""
        self.initialize_clock(current_tick)
        if self._is_ready:
            return False
        if self.next_available_tick is not None and current_tick >= self.next_available_tick:
            self._is_ready = True
            self.next_available_tick = None
            return True
        return False

    def is_available(self, current_tick: int) -> bool:
        self.update(current_tick)
        return self._is_ready

    def ticks_until_available(self, current_tick: int) -> Optional[int]:
        if self._is_ready:
            return 0
        self.initialize_clock(current_tick)
        if self.next_available_tick is None:
            return None
        return max(0, self.next_available_tick - current_tick)

    def consume_opportunity(self, current_tick: int) -> None:
        """Close the Eye and schedule the next hidden heavenly cycle."""
        self._is_ready = False
        self.next_available_tick = current_tick + random.randint(
            HEAVENLY_EYE_COOLDOWN_MIN_TICKS,
            HEAVENLY_EYE_COOLDOWN_MAX_TICKS,
        )

    def _minimum_rarity_for_pity(self) -> ItemRarity:
        if self.pity_counter >= 50:
            return ItemRarity.LEGENDARY
        if self.pity_counter >= 25:
            return ItemRarity.RARE
        if self.pity_counter >= 10:
            return ItemRarity.UNCOMMON
        return ItemRarity.COMMON

    def pull(self, count: int = 1, luck: float = 50.0, stage: int = 1) -> List[Item]:
        results: List[Item] = []

        for _ in range(max(1, count)):
            self.pity_counter += 1
            self.total_pulls += 1
            minimum = self._minimum_rarity_for_pity()
            item = ProceduralItemFactory.create_random_item(
                stage=stage,
                luck=luck,
                min_rarity=minimum,
            )
            results.append(item)

            if item.rarity.rank >= ItemRarity.EPIC.rank:
                self.pity_counter = 0

        return results

    def pull_with_guarantee(
        self,
        pity_counter: int,
        guarantee_threshold: int = 10,
        luck: float = 50.0,
        stage: int = 1,
    ) -> tuple[List[Item], int]:
        """Compatibility wrapper for older callers."""
        self.pity_counter = max(self.pity_counter, pity_counter)
        if self.pity_counter + 1 >= guarantee_threshold:
            self.pity_counter = max(self.pity_counter, 9)
        items = self.pull(1, luck=luck, stage=stage)
        return items, self.pity_counter



def get_item_by_name(name: str) -> Optional[Item]:
    item = ITEMS_DATABASE.get(name)
    return copy.deepcopy(item) if item else None



def create_random_item(
    min_rarity: ItemRarity = ItemRarity.COMMON,
    stage: int = 1,
    luck: float = 50.0,
    item_type: Optional[ItemType] = None,
) -> Item:
    """Public procedural item factory function."""
    return ProceduralItemFactory.create_random_item(
        stage=stage,
        luck=luck,
        item_type=item_type,
        min_rarity=min_rarity,
    )
