"""
Item system for cultivation game.
Handles items, rarities, types, and gacha system.
"""

import random
from enum import Enum
from dataclasses import dataclass, field
from typing import Optional, List, Dict


class ItemRarity(Enum):
    """Item rarity levels."""
    COMMON = "Common"
    UNCOMMON = "Uncommon"
    RARE = "Rare"
    EPIC = "Epic"
    LEGENDARY = "Legendary"

    @property
    def color(self) -> str:
        """Get color code for rarity."""
        colors = {
            ItemRarity.COMMON: "#808080",  # Gray
            ItemRarity.UNCOMMON: "#00FF00",  # Green
            ItemRarity.RARE: "#0080FF",  # Blue
            ItemRarity.EPIC: "#A020F0",  # Purple
            ItemRarity.LEGENDARY: "#FFD700",  # Gold
        }
        return colors.get(self, "#FFFFFF")

    @property
    def weight(self) -> int:
        """Get drop weight for gacha."""
        weights = {
            ItemRarity.COMMON: 60,
            ItemRarity.UNCOMMON: 25,
            ItemRarity.RARE: 10,
            ItemRarity.EPIC: 4,
            ItemRarity.LEGENDARY: 1,
        }
        return weights.get(self, 1)


class ItemType(Enum):
    """Item type categories."""
    CULTIVATION_PILL = "Cultivation Pill"
    BREAKTHROUGH_PILL = "Breakthrough Pill"
    TECHNIQUE = "Technique"
    ARTIFACT = "Artifact"
    MATERIAL = "Material"
    WEAPON = "Weapon"
    ARMOR = "Armor"
    MISC = "Miscellaneous"


@dataclass
class Item:
    """Base item class."""
    name: str
    item_type: ItemType
    rarity: ItemRarity
    description: str
    effect_value: float = 0.0
    effect_description: str = ""
    stage_requirement: int = 0  # Minimum cultivation stage to use

    def __str__(self) -> str:
        return f"[{self.rarity.value}] {self.name}"

    def to_dict(self) -> Dict:
        """Convert to dictionary for serialization."""
        return {
            "name": self.name,
            "type": self.item_type.value,
            "rarity": self.rarity.value,
            "description": self.description,
            "effect_value": self.effect_value,
            "effect_description": self.effect_description,
            "stage_requirement": self.stage_requirement,
        }


# Pre-defined items database
ITEMS_DATABASE: Dict[str, Item] = {
    # Cultivation Pills
    "basic_cultivation_pill": Item(
        name="Basic Cultivation Pill",
        item_type=ItemType.CULTIVATION_PILL,
        rarity=ItemRarity.COMMON,
        description="A simple pill that aids cultivation.",
        effect_value=0.5,
        effect_description="+0.5% cultivation progress",
        stage_requirement=1,
    ),
    "spirit_cultivation_pill": Item(
        name="Spirit Cultivation Pill",
        item_type=ItemType.CULTIVATION_PILL,
        rarity=ItemRarity.UNCOMMON,
        description="A refined pill infused with spiritual energy.",
        effect_value=1.0,
        effect_description="+1.0% cultivation progress",
        stage_requirement=2,
    ),
    "golden_cultivation_pill": Item(
        name="Golden Cultivation Pill",
        item_type=ItemType.CULTIVATION_PILL,
        rarity=ItemRarity.RARE,
        description="A precious pill forged with golden essence.",
        effect_value=2.0,
        effect_description="+2.0% cultivation progress",
        stage_requirement=3,
    ),

    # Breakthrough Pills
    "qi_breakthrough_pill": Item(
        name="Qi Breakthrough Pill",
        item_type=ItemType.BREAKTHROUGH_PILL,
        rarity=ItemRarity.UNCOMMON,
        description="Helps break through to the next Qi Condensation stage.",
        effect_value=0.15,
        effect_description="+15% breakthrough success chance",
        stage_requirement=1,
    ),
    "foundation_breakthrough_pill": Item(
        name="Foundation Breakthrough Pill",
        item_type=ItemType.BREAKTHROUGH_PILL,
        rarity=ItemRarity.RARE,
        description="Assists in establishing a solid Foundation Establishment.",
        effect_value=0.20,
        effect_description="+20% breakthrough success chance",
        stage_requirement=2,
    ),
    "golden_core_pill": Item(
        name="Golden Core Pill",
        item_type=ItemType.BREAKTHROUGH_PILL,
        rarity=ItemRarity.EPIC,
        description="A legendary pill for forming the Golden Core.",
        effect_value=0.30,
        effect_description="+30% breakthrough success chance",
        stage_requirement=3,
    ),

    # Techniques
    "basic_meditation_technique": Item(
        name="Basic Meditation Technique",
        item_type=ItemType.TECHNIQUE,
        rarity=ItemRarity.COMMON,
        description="A simple technique to improve focus during cultivation.",
        effect_value=0.1,
        effect_description="+0.1 base cultivation rate",
        stage_requirement=1,
    ),
    "heavenly_absorption_method": Item(
        name="Heavenly Absorption Method",
        item_type=ItemType.TECHNIQUE,
        rarity=ItemRarity.RARE,
        description="An ancient method to absorb heavenly energy more efficiently.",
        effect_value=0.3,
        effect_description="+0.3 base cultivation rate",
        stage_requirement=2,
    ),
    "nine_turns_rebirth_art": Item(
        name="Nine Turns Rebirth Art",
        item_type=ItemType.TECHNIQUE,
        rarity=ItemRarity.LEGENDARY,
        description="A mythical technique that enhances rebirth bonuses.",
        effect_value=0.5,
        effect_description="+0.5 base cultivation rate, +10% rebirth bonus",
        stage_requirement=3,
    ),

    # Artifacts
    "spirit_stone": Item(
        name="Spirit Stone",
        item_type=ItemType.ARTIFACT,
        rarity=ItemRarity.COMMON,
        description="A stone imbued with faint spiritual energy.",
        effect_value=0.05,
        effect_description="+5% luck in finding items",
        stage_requirement=1,
    ),
    "fortune_charm": Item(
        name="Fortune Charm",
        item_type=ItemType.ARTIFACT,
        rarity=ItemRarity.UNCOMMON,
        description="A charm that brings good fortune.",
        effect_value=0.10,
        effect_description="+10% luck in all endeavors",
        stage_requirement=2,
    ),
    "heaven_eye_artifact": Item(
        name="Heaven Eye Artifact",
        item_type=ItemType.ARTIFACT,
        rarity=ItemRarity.EPIC,
        description="An artifact that allows glimpses into fate.",
        effect_value=0.25,
        effect_description="+25% luck, reveals hidden opportunities",
        stage_requirement=3,
    ),

    # Materials
    "spirit_herb": Item(
        name="Spirit Herb",
        item_type=ItemType.MATERIAL,
        rarity=ItemRarity.COMMON,
        description="A common herb with minor spiritual properties.",
        effect_value=0.0,
        effect_description="Used in crafting pills",
        stage_requirement=1,
    ),
    "dragon_blood_crystal": Item(
        name="Dragon Blood Crystal",
        item_type=ItemType.MATERIAL,
        rarity=ItemRarity.LEGENDARY,
        description="A crystal containing essence of ancient dragons.",
        effect_value=0.0,
        effect_description="Required for legendary breakthroughs",
        stage_requirement=4,
    ),
}


class Inventory:
    """Player/NPC inventory management."""

    def __init__(self, max_slots: int = 20):
        self.items: List[Item] = []
        self.max_slots = max_slots

    def __len__(self):
        return len(self.items)

    def __iter__(self):
        return iter(self.items)

    def __contains__(self, item_name):
        return any(item.name == item_name for item in self.items)

    def __getitem__(self, index):
        return self.items[index]

    def get_summary(self) -> list[str]:

        return [
            f"{item.name} ({item.rarity.value})"
            for item in self.items
        ]
    def add_item(self, item: Item) -> bool:
        """Add item to inventory. Returns False if full."""
        if len(self.items) >= self.max_slots:
            return False
        self.items.append(item)
        return True

    def remove_item(self, item_name: str) -> Optional[Item]:
        """Remove item by name. Returns the item or None."""
        for i, item in enumerate(self.items):
            if item.name == item_name:
                return self.items.pop(i)
        return None

    def has_item(self, item_name: str) -> bool:
        """Check if inventory has item by name."""
        return any(item.name == item_name for item in self.items)

    def get_items_by_type(self, item_type: ItemType) -> List[Item]:
        """Get all items of a specific type."""
        return [item for item in self.items if item.item_type == item_type]

    def get_items_by_rarity(self, rarity: ItemRarity) -> List[Item]:
        """Get all items of a specific rarity."""
        return [item for item in self.items if item.rarity == rarity]

    def count(self) -> int:
        """Get total item count."""
        return len(self.items)

    def is_full(self) -> bool:
        """Check if inventory is full."""
        return len(self.items) >= self.max_slots

    def clear(self):
        """Clear all items."""
        self.items.clear()

    def get_breakthrough_bonus(self) -> float:
        """
        Sum all breakthrough pill bonuses currently in inventory.
        """
        bonus = 0.0

        for item in self.items:
            if item.item_type == ItemType.BREAKTHROUGH_PILL:
                bonus += item.effect_value

        return bonus

    def consume_first_breakthrough_item(self) -> bool:
        """
        Consume first breakthrough pill found.
        """
        for idx, item in enumerate(self.items):
            if item.item_type == ItemType.BREAKTHROUGH_PILL:
                self.items.pop(idx)
                return True

        return False

    def get_item_names(self) -> list[str]:
        return [item.name for item in self.items]

    def to_list(self) -> List[Dict]:
        """Convert inventory to list of dictionaries."""
        return [item.to_dict() for item in self.items]


class ProceduralItemFactory:
    PREFIXES = [
        "Ancient",
        "Heavenly",
        "Demonic",
        "Spirit",
        "Void",
        "Dragon",
        "Phoenix",
        "Celestial"
    ]

    BASE_TYPES = [
        ("Sword", ItemType.WEAPON),
        ("Pill", ItemType.CULTIVATION_PILL),
        ("Manual", ItemType.TECHNIQUE),
        ("Artifact", ItemType.ARTIFACT),
        ("Crystal", ItemType.MATERIAL),
    ]

    SUFFIXES = [
        "of Thunder",
        "of Frost",
        "of Rebirth",
        "of Dragons",
        "of Heavenly Fate",
        "of Blood",
        "of the Void",
    ]

    def create_random_item(
            min_rarity: ItemRarity = ItemRarity.COMMON
    ) -> Item:

        for _ in range(20):

            item = ProceduralItemFactory.create_random_item()

            if item.rarity.weight <= min_rarity.weight:
                return item

        return ProceduralItemFactory.create_random_item()


class GachaSystem:
    """Heavenly Eye gacha system for obtaining items."""

    def __init__(self):
        self._build_pool()

    def _build_pool(self):
        """Build weighted item pool for gacha."""
        self._pool: List[Item] = []
        for item in ITEMS_DATABASE.values():
            # Add item multiple times based on rarity weight
            for _ in range(item.rarity.weight):
                self._pool.append(item)

    def pull(self, count: int = 1) -> List[Item]:
        """Pull items from gacha. Returns list of obtained items."""
        results = []
        for _ in range(count):
            if self._pool:
                item = random.choice(self._pool)
                results.append(item)
        return results

    def pull_with_guarantee(self, pity_counter: int, guarantee_threshold: int = 10) -> tuple[List[Item], int]:
        """
        Pull with pity system.
        Returns (items, new_pity_counter).
        Guarantees Rare+ every `guarantee_threshold` pulls.
        """
        items = []
        pity_counter += 1

        if pity_counter >= guarantee_threshold:
            # Guaranteed Rare or better
            rare_items = [item for item in self._pool
                          if item.rarity in [ItemRarity.RARE, ItemRarity.EPIC, ItemRarity.LEGENDARY]]
            if rare_items:
                items.append(random.choice(rare_items))
            pity_counter = 0
        else:
            items = self.pull(1)

        return items, pity_counter


def get_item_by_name(name: str) -> Optional[Item]:
    """Get item from database by name."""
    return ITEMS_DATABASE.get(name)


def create_random_item(min_rarity: ItemRarity = ItemRarity.COMMON) -> Item:
    """Create a random item with at least min_rarity."""
    valid_items = [item for item in ITEMS_DATABASE.values()
                   if item.rarity.value >= min_rarity.value]
    if valid_items:
        return random.choice(valid_items)
    return random.choice(list(ITEMS_DATABASE.values()))
