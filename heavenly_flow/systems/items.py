"""Items, inventory, procedural loot and the Heavenly Eye for Heavenly Flow."""

from __future__ import annotations

import copy
import random
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, Iterable, List, Optional

from core.ids import make_definition_id, new_instance_id

from core.config import (
    HEAVENLY_EYE_COOLDOWN_MAX_TICKS,
    HEAVENLY_EYE_COOLDOWN_MIN_TICKS,
    HEAVENLY_EYE_INITIAL_MAX_TICKS,
    HEAVENLY_EYE_INITIAL_MIN_TICKS,
)


class ItemRarity(Enum):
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
    """A generated or curated item with a small persistent history."""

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
    definition_id: str = ""
    item_id: str = field(default_factory=lambda: new_instance_id("item"))
    metadata: Dict = field(default_factory=dict)
    history: List[Dict] = field(default_factory=list)

    def __post_init__(self) -> None:
        if not self.definition_id:
            self.definition_id = make_definition_id("item", self.name)

    def __str__(self) -> str:
        quantity = f" x{self.quantity}" if self.quantity > 1 else ""
        return f"[{self.rarity.value}] {self.name}{quantity}"

    def can_use_at_stage(self, stage: int) -> bool:
        return stage >= self.stage_requirement

    def record_history(self, tick: int, event_type: str, owner: str = "", detail: str = "") -> None:
        self.history.append({
            "tick": int(tick),
            "type": event_type,
            "owner": owner,
            "detail": detail,
        })
        # Avoid unbounded save growth while still preserving a useful lineage.
        if len(self.history) > 24:
            self.history = self.history[-24:]

    def to_dict(self) -> Dict:
        return {
            "definition_id": self.definition_id,
            "item_id": self.item_id,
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
            "metadata": copy.deepcopy(self.metadata),
            "history": copy.deepcopy(self.history),
        }

    @classmethod
    def from_dict(cls, data: Dict) -> "Item":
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
            definition_id=data.get("definition_id", ""),
            item_id=data.get("item_id") or new_instance_id("item"),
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
            metadata=copy.deepcopy(data.get("metadata", {})),
            history=copy.deepcopy(data.get("history", [])),
        )


ITEMS_DATABASE: Dict[str, Item] = {
    "basic_spirit_stone": Item(
        definition_id="item.basic_spirit_stone",
        name="Basic Spirit Stone",
        item_type=ItemType.CURRENCY,
        rarity=ItemRarity.COMMON,
        description="A low-grade spirit stone containing a trace of spiritual energy.",
        effect_description="Common cultivation currency",
        stackable=True,
        quantity=10,
    ),
    "qi_breakthrough_pill": Item(
        definition_id="item.qi_breakthrough_pill",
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
        definition_id="item.basic_cultivation_pill",
        name="Basic Cultivation Pill",
        item_type=ItemType.CULTIVATION_PILL,
        rarity=ItemRarity.COMMON,
        description="A simple pill that releases concentrated spiritual energy.",
        effect_value=8.0,
        effect_description="Immediately gain 8% cultivation progress",
        stage_requirement=1,
        stackable=True,
    ),
    "five_color_essence": Item(
        definition_id="item.five_color_essence",
        name="Five-Color Essence", item_type=ItemType.MATERIAL, rarity=ItemRarity.COMMON,
        description="A cheap blend of five elemental residues used to mend incomplete circulation diagrams.",
        effect_description="Required by Five Elements cultivation methods", stackable=True,
    ),
    "moon_dew": Item(
        definition_id="item.moon_dew",
        name="Moon Dew", item_type=ItemType.MATERIAL, rarity=ItemRarity.COMMON,
        description="Dew gathered before sunrise while a trace of Yin remains in the air.",
        effect_description="Required by Yin–Yang cultivation methods", stackable=True,
    ),
    "refined_iron_sand": Item(
        definition_id="item.refined_iron_sand",
        name="Refined Iron Sand", item_type=ItemType.MATERIAL, rarity=ItemRarity.COMMON,
        description="Fine iron grains used to abrade and temper a novice cultivator's body.",
        effect_description="Required by Body Tempering cultivation methods", stackable=True,
    ),
}

# M4 vertical-slice materials and recipe outputs.  These are definitions only;
# runtime instances must still come from EconomySystem lots or a declared
# recipe, never from a universal shop table.
for _key, _name, _description in (
    ("bitter_reed", "Bitter Reed", "A harsh medicinal reed cut from the cold edge of the marsh."),
    ("clean_river_water", "Clean River Water", "Sealed water from an upstream channel, suitable for basic medicine."),
    ("marsh_resin", "Marsh Resin", "Sticky resin used to seal timber, leather and simple wards."),
    ("wood_sap_essence", "Wood Sap Essence", "Living Wood-aspect sap drawn without killing its source."),
    ("ember_pearl", "Ember Pearl", "A bead of persistent Fire pressure recovered from hot stone."),
    ("loam_heart", "Loam Heart", "Dense Earth-aspect loam that holds a stable spiritual pattern."),
    ("deepwater_pearl", "Deepwater Pearl", "A cold pearl formed where river Qi settles below sunlight."),
    ("common_iron_ore", "Common Iron Ore", "Unrefined ore from a working vein; useful but still impure."),
    ("brace_timber", "Brace Timber", "Straight timber selected for mine braces and heavy repairs."),
    ("burrow_beast_hide", "Burrow Beast Hide", "Tough hide with a trace of subterranean Earth Qi."),
    ("burrow_beast_marrow", "Burrow Beast Marrow", "Potent marrow used in dangerous body-tempering medicine."),
    ("cooling_moss", "Cooling Moss", "Pale moss that draws heat from flesh and unstable meridians."),
    ("array_ink", "Array Ink", "Mineral ink that holds a novice formation line for several days."),
    ("storm_glass", "Storm Glass", "Fused translucent grit left where lightning struck wet stone."),
):
    ITEMS_DATABASE[_key] = Item(
        definition_id=f"item.{_key}", name=_name, item_type=ItemType.MATERIAL,
        rarity=ItemRarity.COMMON, description=_description,
        effect_description="A finite sourced material", stackable=True,
    )

for _key, _name, _type, _effect in (
    ("meridian_cooling_paste", "Meridian Cooling Paste", ItemType.CULTIVATION_PILL, "Reduces heat and deviation load"),
    ("bone_setting_poultice", "Bone-Setting Poultice", ItemType.CULTIVATION_PILL, "Supports recovery from bone wounds"),
    ("reed_clearing_draught", "Reed-Clearing Draught", ItemType.CULTIVATION_PILL, "Clears a small amount of impurity"),
    ("balanced_gate_pill", "Balanced Gate Pill", ItemType.BREAKTHROUGH_PILL, "Stabilizes a prepared breakthrough"),
    ("treated_brace_timber", "Treated Brace Timber", ItemType.MATERIAL, "A reinforced structural component"),
    ("quarry_guard_vest", "Quarry Guard Vest", ItemType.ARMOR, "Protection against impact and hot grit"),
    ("body_infusion_salve", "Body Infusion Salve", ItemType.CULTIVATION_PILL, "Enables a controlled body-tempering load"),
    ("five_line_diagnostic_set", "Five-Line Diagnostic Set", ItemType.ARTIFACT, "Reveals elemental imbalance"),
    ("dusk_turning_lamp", "Dusk Turning Lamp", ItemType.ARTIFACT, "Stabilizes one Yin–Yang transition"),
    ("reed_route_ward", "Reed Route Ward", ItemType.ARTIFACT, "Reduces one route pressure"),
    ("elemental_suppression_seal", "Elemental Suppression Seal", ItemType.ARTIFACT, "Suppresses a local elemental surge"),
):
    ITEMS_DATABASE[_key] = Item(
        definition_id=f"item.{_key}", name=_name, item_type=_type,
        rarity=ItemRarity.UNCOMMON, description=f"An authored M4 recipe output. {_effect}.",
        effect_value=0.08, effect_description=_effect,
        stackable=_type in {ItemType.CULTIVATION_PILL, ItemType.BREAKTHROUGH_PILL, ItemType.MATERIAL},
    )


class Inventory:
    """Single inventory implementation for Player and NPC objects."""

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
                    # Preserve meaningful lineage on merged stacks.
                    existing.history.extend(copy.deepcopy(item.history))
                    existing.history = existing.history[-24:]
                    return True
        if self.is_full():
            return False
        self.items.append(copy.deepcopy(item))
        return True

    def get_item(self, item_name: str) -> Optional[Item]:
        return next((item for item in self.items if item.name == item_name), None)

    def get_item_by_id(self, item_id: str) -> Optional[Item]:
        return next((item for item in self.items if item.item_id == item_id), None)

    def remove_item(self, item_name: str, quantity: int = 1) -> Optional[Item]:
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
            item for item in self.items
            if item.item_type == ItemType.BREAKTHROUGH_PILL and item.can_use_at_stage(character_stage)
        ]
        return max(candidates, key=lambda item: (item.effect_value, item.rarity.rank), default=None)

    def get_breakthrough_bonus(self, character_stage: Optional[int] = None) -> float:
        if character_stage is None:
            return max((item.effect_value for item in self.get_items_by_type(ItemType.BREAKTHROUGH_PILL)), default=0.0)
        item = self.get_best_breakthrough_item(character_stage)
        return item.effect_value if item else 0.0

    def consume_breakthrough_item(self, character_stage: int) -> Optional[Item]:
        item = self.get_best_breakthrough_item(character_stage)
        return self.remove_item(item.name, 1) if item else None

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
    """Combinatorial item generator with realm-aware rarity gates."""

    PREFIXES = [
        "Ancient", "Forgotten", "Heavenly", "Demonic", "Bloodstained", "Emerald",
        "Void", "Sealed", "Awakened", "Cursed", "Silent", "Starforged", "Moonlit",
        "Ninefold", "Primordial", "Stormbound",
    ]
    ROOTS = {
        ItemType.CULTIVATION_PILL: ["Lotus Elixir", "Qi Nectar", "Jade Extract", "Spirit Dew", "Cloud Powder"],
        ItemType.BREAKTHROUGH_PILL: ["Meridian Pill", "Foundation Elixir", "Heaven Gate Pill", "Core Nectar"],
        ItemType.TECHNIQUE: ["Manual", "Scripture", "Jade Slip", "True Record"],
        ItemType.ARTIFACT: ["Mirror", "Bell", "Pagoda", "Ring", "Needle", "Seal", "Compass"],
        ItemType.MATERIAL: ["Crystal", "Ore", "Herb", "Essence", "Feather", "Scale", "Bone"],
        ItemType.WEAPON: ["Blade", "Sword", "Spear", "Fan", "Bow", "Halberd"],
        ItemType.ARMOR: ["Robe", "Mail", "Mantle", "Bracers", "Crown"],
    }
    SUFFIXES = {
        ItemType.CULTIVATION_PILL: ["of Clear Mind", "of Flowing Qi", "of Nine Breaths", "of the Jade Spring"],
        ItemType.BREAKTHROUGH_PILL: ["of Heaven's Gate", "of Stable Foundations", "of the Golden Path", "of Ascension"],
        ItemType.TECHNIQUE: ["of the Hidden Path", "of Ten Thousand Breaths", "of the Silent Dao", "of Returning Light"],
        ItemType.ARTIFACT: ["of Echoing Fate", "of the Hidden Moon", "of Thousand Spirits", "of Returning Light"],
        ItemType.MATERIAL: ["of the Deep Earth", "of Dragon Veins", "of the Astral Sea", "of Pure Yang"],
        ItemType.WEAPON: ["of Thunder", "of Frost", "of Falling Stars", "of the Void", "of Dragon Blood"],
        ItemType.ARMOR: ["of Mountain Breath", "of Silent Waters", "of Phoenix Ash", "of the Iron Body"],
    }
    ORIGIN_MASTERS = ["Master Yun", "Immortal Xu", "Sage Lian", "Demon Lord Hei", "Artificer Mo", "Elder Shen"]
    ORIGIN_PLACES = ["Cloudpeak", "the Ruins of Red Lotus Sect", "Nine Rivers Valley", "Starfall Crater", "the Silent Sea"]
    TYPE_WEIGHTS = {
        ItemType.CULTIVATION_PILL: 18,
        ItemType.BREAKTHROUGH_PILL: 8,
        ItemType.TECHNIQUE: 10,
        ItemType.ARTIFACT: 9,
        ItemType.MATERIAL: 34,
        ItemType.WEAPON: 12,
        ItemType.ARMOR: 9,
    }

    NORMAL_RARITY_CAP = {
        1: ItemRarity.UNCOMMON,
        2: ItemRarity.RARE,
        3: ItemRarity.EPIC,
        4: ItemRarity.LEGENDARY,
        5: ItemRarity.MYTHIC,
    }
    EXCEPTIONAL_RARITY_CAP = {
        1: ItemRarity.RARE,
        2: ItemRarity.EPIC,
        3: ItemRarity.LEGENDARY,
        4: ItemRarity.MYTHIC,
        5: ItemRarity.HEAVENLY,
    }

    @classmethod
    def max_rarity_for_stage(cls, stage: int, exceptional: bool = False) -> ItemRarity:
        table = cls.EXCEPTIONAL_RARITY_CAP if exceptional else cls.NORMAL_RARITY_CAP
        return table.get(max(1, min(5, int(stage))), ItemRarity.HEAVENLY)

    @classmethod
    def _roll_rarity(
        cls,
        luck: float,
        min_rarity: ItemRarity,
        max_rarity: ItemRarity,
    ) -> ItemRarity:
        luck = max(1.0, min(100.0, float(luck)))
        if min_rarity.rank > max_rarity.rank:
            min_rarity = max_rarity
        rarities = [r for r in ItemRarity if min_rarity.rank <= r.rank <= max_rarity.rank]
        luck_factor = (luck - 50.0) / 50.0
        weights = []
        for rarity in rarities:
            rarity_adjustment = 1.0 + rarity.rank * 0.13 * luck_factor
            # High tiers are deliberately suppressed even inside the allowed gate.
            gate_suppression = 1.0 / (1.0 + max(0, rarity.rank - 1) * 0.18)
            weights.append(max(0.001, rarity.weight * max(0.08, rarity_adjustment) * gate_suppression))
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
        if rarity.rank >= ItemRarity.EPIC.rank:
            epithet = random.choice(["Heaven-Sundering", "World-Quieting", "Fate-Binding", "Nine-Rebirth", "Dragon-Waking"])
            return f"{epithet} {root} {suffix}"
        return f"{prefix} {root} {suffix}"

    @classmethod
    def _effect_for(cls, item_type: ItemType, rarity: ItemRarity, stage: int) -> tuple[float, str, List[str]]:
        power = rarity.power_multiplier
        if item_type == ItemType.CULTIVATION_PILL:
            value = min(32.0, 3.0 + 1.5 * power + stage * 0.8)
            description = f"Immediately gain {value:.1f}% cultivation progress"
        elif item_type == ItemType.BREAKTHROUGH_PILL:
            value = min(0.35, 0.04 + 0.022 * power)
            description = f"+{value * 100:.0f}% breakthrough success chance"
        elif item_type == ItemType.ARTIFACT:
            value = min(0.45, 0.025 + 0.016 * power)
            description = f"Passive fortune resonance +{value * 100:.0f}%"
        elif item_type == ItemType.WEAPON:
            value = 4.0 + 3.2 * power + stage * 1.6
            description = f"Weapon power {value:.0f}"
        elif item_type == ItemType.ARMOR:
            value = 4.0 + 2.8 * power + stage * 1.6
            description = f"Defensive power {value:.0f}"
        elif item_type == ItemType.TECHNIQUE:
            value = 0.0
            description = "Contains a complete cultivation technique"
        else:
            value = max(1.0, power)
            description = "A spiritually active crafting material"

        extra_count = min(3, max(0, rarity.rank - ItemRarity.UNCOMMON.rank))
        pool = [
            "+Qi stability", "+spiritual perception", "+resistance to qi deviation",
            "+fortune while exploring", "+compatibility with formations", "+meridian resilience",
        ]
        secondary = random.sample(pool, min(extra_count, len(pool))) if extra_count else []
        return round(value, 3), description, secondary

    @classmethod
    def create_random_item(
        cls,
        stage: int = 1,
        luck: float = 50.0,
        item_type: Optional[ItemType] = None,
        min_rarity: ItemRarity = ItemRarity.COMMON,
        max_rarity: Optional[ItemRarity] = None,
        exceptional: bool = False,
        source: str = "world",
        preferred_path: Optional[str] = None,
    ) -> Item:
        stage = max(1, int(stage))
        item_type = item_type or cls._roll_type()
        stage_cap = cls.max_rarity_for_stage(stage, exceptional=exceptional)
        if max_rarity is not None and max_rarity.rank < stage_cap.rank:
            stage_cap = max_rarity
        # Pity/guarantees may request a tier that the current realm is not
        # allowed to produce yet. Clamp the floor to the realm gate instead of
        # creating an impossible rarity range.
        effective_min = min_rarity if min_rarity.rank <= stage_cap.rank else stage_cap
        rarity = cls._roll_rarity(luck, effective_min, stage_cap)
        name = cls._generate_name(item_type, rarity)
        value, effect_description, secondary = cls._effect_for(item_type, rarity, stage)
        unique = rarity.rank >= ItemRarity.EPIC.rank
        stackable = item_type in {
            ItemType.CULTIVATION_PILL, ItemType.BREAKTHROUGH_PILL, ItemType.MATERIAL,
        } and not unique
        origin = cls._generate_origin(rarity)
        metadata: Dict = {"source": source}

        if item_type == ItemType.TECHNIQUE:
            # Delayed import avoids a module cycle: techniques reuses ItemRarity.
            from systems.techniques import ProceduralTechniqueFactory
            technique = ProceduralTechniqueFactory.generate(
                stage=stage,
                luck=luck,
                rarity=rarity,
                preferred_path=preferred_path,
            )
            name = f"{technique.name} — Jade Manual"
            value = technique.cultivation_bonus
            effect_description = technique.passive_summary()
            origin = technique.origin
            secondary = [
                f"Path: {', '.join(technique.paths)}",
                f"{technique.move.name}: power {technique.move.base_power}, Qi {technique.move.qi_cost}",
            ]
            metadata["technique"] = technique.to_dict()

        description = f"{origin} {effect_description}."
        item = Item(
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
            metadata=metadata,
        )
        item.record_history(0, "generated", detail=f"source={source}")
        return item


class GachaSystem:
    """Persistent, non-spammable Heavenly Eye omen with pity."""

    def __init__(self):
        self.pity_counter = 0
        self.total_pulls = 0
        self.next_available_tick: Optional[int] = None
        self._is_ready = False

    def initialize_clock(self, current_tick: int = 0) -> None:
        if self.next_available_tick is None and not self._is_ready:
            self.next_available_tick = current_tick + random.randint(
                HEAVENLY_EYE_INITIAL_MIN_TICKS, HEAVENLY_EYE_INITIAL_MAX_TICKS,
            )

    def update(self, current_tick: int) -> bool:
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
        return None if self.next_available_tick is None else max(0, self.next_available_tick - current_tick)

    def consume_opportunity(self, current_tick: int) -> None:
        self._is_ready = False
        self.next_available_tick = current_tick + random.randint(
            HEAVENLY_EYE_COOLDOWN_MIN_TICKS, HEAVENLY_EYE_COOLDOWN_MAX_TICKS,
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
        results = []
        for _ in range(max(1, count)):
            self.pity_counter += 1
            self.total_pulls += 1
            item = ProceduralItemFactory.create_random_item(
                stage=stage,
                luck=luck,
                min_rarity=self._minimum_rarity_for_pity(),
                exceptional=True,
                source="heavenly_eye",
            )
            results.append(item)
            # Early realms cannot legitimately roll Epic+ even from an omen.
            # Reaching the highest exceptional tier available to the current
            # realm therefore satisfies pity without bypassing rarity gates.
            realm_pity_target = ProceduralItemFactory.max_rarity_for_stage(stage, exceptional=True)
            reset_rank = min(ItemRarity.EPIC.rank, realm_pity_target.rank)
            if item.rarity.rank >= reset_rank:
                self.pity_counter = 0
        return results

    def pull_with_guarantee(
        self,
        pity_counter: int,
        guarantee_threshold: int = 10,
        luck: float = 50.0,
        stage: int = 1,
    ) -> tuple[List[Item], int]:
        self.pity_counter = max(self.pity_counter, pity_counter)
        if self.pity_counter + 1 >= guarantee_threshold:
            self.pity_counter = max(self.pity_counter, 9)
        items = self.pull(1, luck=luck, stage=stage)
        return items, self.pity_counter


def get_item_by_name(name: str) -> Optional[Item]:
    item = ITEMS_DATABASE.get(name)
    if not item:
        return None
    instance = copy.deepcopy(item)
    instance.item_id = new_instance_id("item")
    instance.history = []
    return instance


def create_random_item(
    min_rarity: ItemRarity = ItemRarity.COMMON,
    stage: int = 1,
    luck: float = 50.0,
    item_type: Optional[ItemType] = None,
    exceptional: bool = False,
    source: str = "world",
) -> Item:
    return ProceduralItemFactory.create_random_item(
        stage=stage,
        luck=luck,
        item_type=item_type,
        min_rarity=min_rarity,
        exceptional=exceptional,
        source=source,
    )
