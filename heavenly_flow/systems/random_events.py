"""
Random events system for cultivation game.
Generates interesting events for players and NPCs.
"""

import random
from enum import Enum
from dataclasses import dataclass, field
from typing import Optional, List, Dict, Callable
from datetime import datetime


class EventType(Enum):
    """Types of random events."""
    DISCOVERY = "discovery"      # Found item, herb, legacy
    COMBAT = "combat"           # Fight with enemy/beast
    SOCIAL = "social"           # Met someone, made friend/enemy
    SECT = "sect"               # Sect-related event
    LEGACY = "legacy"           # Found ancient inheritance
    BREAKTHROUGH = "breakthrough"  # Attempting breakthrough
    CULTIVATION = "cultivation"    # Special cultivation event
    MISFORTUNE = "misfortune"   # Bad luck event
    OPPORTUNITY = "opportunity" # Rare opportunity


class EventImportance(Enum):
    """Event importance levels for filtering."""
    TRIVIAL = 1      # Minor events, can be skipped in logs
    MINOR = 2        # Somewhat notable
    NORMAL = 3       # Standard events
    IMPORTANT = 4    # Should always show
    CRITICAL = 5     # Major events (death, legendary discovery)


@dataclass
class GameEvent:
    """Represents a game event."""
    event_type: EventType
    title: str
    description: str
    source: str  # Character name who triggered the event
    importance: EventImportance = EventImportance.NORMAL
    timestamp: int = 0  # Tick number
    data: Dict = field(default_factory=dict)  # Additional event data
    
    def to_log_string(self) -> str:
        """Convert event to log string."""
        icon = {
            EventType.DISCOVERY: "🔍",
            EventType.COMBAT: "⚔️",
            EventType.SOCIAL: "💬",
            EventType.SECT: "🏯",
            EventType.LEGACY: "📜",
            EventType.BREAKTHROUGH: "✨",
            EventType.CULTIVATION: "🧘",
            EventType.MISFORTUNE: "⚠️",
            EventType.OPPORTUNITY: "🌟",
        }.get(self.event_type, "📝")
        
        return f"[Tick {self.timestamp}] {icon} {self.source}: {self.title} - {self.description}"
    
    def to_dict(self) -> Dict:
        """Convert to dictionary for serialization."""
        return {
            "type": self.event_type.value,
            "title": self.title,
            "description": self.description,
            "source": self.source,
            "importance": self.importance.value,
            "timestamp": self.timestamp,
            "data": self.data,
        }


# Event templates with variable placeholders
EVENT_TEMPLATES: Dict[EventType, List[Dict]] = {
    EventType.DISCOVERY: [
        {
            "title": "Found Hidden Herb",
            "description": "Discovered a {item_name} while exploring.",
            "importance": EventImportance.NORMAL,
        },
        {
            "title": "Treasure Chest",
            "description": "Found an ancient chest containing {item_name}.",
            "importance": EventImportance.IMPORTANT,
        },
        {
            "title": "Rare Material",
            "description": "Stumbled upon a deposit of {item_name}.",
            "importance": EventImportance.MINOR,
        },
    ],
    EventType.COMBAT: [
        {
            "title": "Beast Attack",
            "description": "Attacked by a {enemy_type}! Victory: {victory}.",
            "importance": EventImportance.NORMAL,
        },
        {
            "title": "Duel with Rival",
            "description": "Challenged by {enemy_name}. Outcome: {outcome}.",
            "importance": EventImportance.IMPORTANT,
        },
        {
            "title": "Ambush",
            "description": "Ambushed by {enemy_type}. Managed to {result}.",
            "importance": EventImportance.IMPORTANT,
        },
    ],
    EventType.SOCIAL: [
        {
            "title": "New Acquaintance",
            "description": "Met {person_name}, a cultivator from {origin}.",
            "importance": EventImportance.MINOR,
        },
        {
            "title": "Made an Enemy",
            "description": "Offended {person_name} over {reason}.",
            "importance": EventImportance.NORMAL,
        },
        {
            "title": "Formed Alliance",
            "description": "Became allies with {person_name}.",
            "importance": EventImportance.IMPORTANT,
        },
    ],
    EventType.SECT: [
        {
            "title": "Sect Invitation",
            "description": "Received invitation to join {sect_name}.",
            "importance": EventImportance.IMPORTANT,
        },
        {
            "title": "Sect Mission",
            "description": "Completed mission for {sect_name}. Reward: {reward}.",
            "importance": EventImportance.NORMAL,
        },
        {
            "title": "Sect Conflict",
            "description": "{sect_name} clashed with {enemy_sect}.",
            "importance": EventImportance.NORMAL,
        },
    ],
    EventType.LEGACY: [
        {
            "title": "Ancient Inheritance",
            "description": "Discovered legacy of {ancestor_name}. Gained: {reward}.",
            "importance": EventImportance.CRITICAL,
        },
        {
            "title": "Hidden Cave",
            "description": "Found hidden cave with {contents}.",
            "importance": EventImportance.CRITICAL,
        },
        {
            "title": "Spiritual Insight",
            "description": "Comprehended ancient technique: {technique_name}.",
            "importance": EventImportance.IMPORTANT,
        },
    ],
    EventType.BREAKTHROUGH: [
        {
            "title": "Breakthrough Success",
            "description": "Successfully broke through to {stage_name}!",
            "importance": EventImportance.CRITICAL,
        },
        {
            "title": "Breakthrough Failed",
            "description": "Failed to break through. Lost {loss}% progress.",
            "importance": EventImportance.IMPORTANT,
        },
        {
            "title": "Breakthrough with Injury",
            "description": "Broke through but suffered {injury_type}.",
            "importance": EventImportance.IMPORTANT,
        },
    ],
    EventType.CULTIVATION: [
        {
            "title": "Deep Meditation",
            "description": "Entered deep meditation. Progress boosted by {boost}%.",
            "importance": EventImportance.NORMAL,
        },
        {
            "title": "Energy Surge",
            "description": "Experienced sudden energy surge. Gained {gain}% progress.",
            "importance": EventImportance.MINOR,
        },
        {
            "title": "Realm Stabilization",
            "description": "Stabilized cultivation base. Efficiency increased.",
            "importance": EventImportance.NORMAL,
        },
    ],
    EventType.MISFORTUNE: [
        {
            "title": "Cultivation Deviation",
            "description": "Suffered qi deviation. Lost {loss}% progress.",
            "importance": EventImportance.IMPORTANT,
        },
        {
            "title": "Robbed",
            "description": "Ambushed and robbed of {lost_item}.",
            "importance": EventImportance.IMPORTANT,
        },
        {
            "title": "Poisoned",
            "description": "Ingested poisoned pill. Suffered {effect}.",
            "importance": EventImportance.NORMAL,
        },
    ],
    EventType.OPPORTUNITY: [
        {
            "title": "Secret Realm Opens",
            "description": "Secret realm opened nearby! Duration: {duration} days.",
            "importance": EventImportance.CRITICAL,
        },
        {
            "title": "Auction House",
            "description": "Rare auction starting. Featured item: {item_name}.",
            "importance": EventImportance.NORMAL,
        },
        {
            "title": "Master's Guidance",
            "description": "Received guidance from elder. Cultivation speed +{boost}%.",
            "importance": EventImportance.IMPORTANT,
        },
    ],
}


class RandomEventsGenerator:
    """Generates random events for characters."""
    
    def __init__(self):
        self._event_templates = EVENT_TEMPLATES
        self._last_event_tick: Dict[str, int] = {}  # Track last event per character
    
    def generate_event(
        self,
        character_name: str,
        character_stage: int,
        character_talent: float,
        character_luck: float,
        current_tick: int,
        context: Optional[Dict] = None,
    ) -> Optional[GameEvent]:
        """
        Generate a random event for a character.
        
        Args:
            character_name: Name of the character
            character_stage: Current cultivation stage
            character_talent: Talent value (0-1)
            character_luck: Luck value (0-1)
            current_tick: Current game tick
            context: Additional context (location, sect, etc.)
        
        Returns:
            GameEvent or None if no event generated
        """
        # Check cooldown (minimum 5 ticks between events per character)
        last_tick = self._last_event_tick.get(character_name, -10)
        if current_tick - last_tick < 5:
            return None
        
        # Base chance 25%, modified by luck
        base_chance = 0.25
        luck_modifier = character_luck * 0.15  # Up to +15% with max luck
        final_chance = min(base_chance + luck_modifier, 0.5)  # Cap at 50%
        
        if random.random() > final_chance:
            return None
        
        # Select event type based on weights
        event_type = self._select_event_type(character_stage, context)
        
        # Get template for this event type
        templates = self._event_templates.get(event_type, [])
        if not templates:
            return None
        
        template = random.choice(templates)
        
        # Fill in variables
        filled_description = self._fill_template(
            template["description"],
            character_stage,
            character_talent,
            character_luck,
            context,
        )
        
        event = GameEvent(
            event_type=event_type,
            title=template["title"],
            description=filled_description,
            source=character_name,
            importance=template.get("importance", EventImportance.NORMAL),
            timestamp=current_tick,
            data=context or {},
        )
        
        self._last_event_tick[character_name] = current_tick
        return event
    
    def _select_event_type(self, stage: int, context: Optional[Dict]) -> EventType:
        """Select event type based on character state."""
        weights = {
            EventType.DISCOVERY: 20,
            EventType.COMBAT: 15,
            EventType.SOCIAL: 10,
            EventType.SECT: 10 if context and context.get("sect") else 5,
            EventType.LEGACY: 3,  # Rare
            EventType.BREAKTHROUGH: 5,
            EventType.CULTIVATION: 15,
            EventType.MISFORTUNE: 8,
            EventType.OPPORTUNITY: 5,
        }
        
        # Adjust weights based on stage
        if stage >= 3:
            weights[EventType.LEGACY] += 2
            weights[EventType.OPPORTUNITY] += 3
        
        # Normalize weights
        total = sum(weights.values())
        choices = list(weights.keys())
        weight_values = list(weights.values())
        
        return random.choices(choices, weights=weight_values, k=1)[0]
    
    def _fill_template(
        self,
        template: str,
        stage: int,
        talent: float,
        luck: float,
        context: Optional[Dict],
    ) -> str:
        """Fill template variables with actual values."""
        replacements = {
            "{item_name}": self._get_random_item_name(),
            "{enemy_type}": random.choice(["spirit beast", "rogue cultivator", "demonic beast", "rival"]),
            "{enemy_name}": self._get_random_name(),
            "{person_name}": self._get_random_name(),
            "{origin}": random.choice(["a nearby sect", "the wilderness", "a distant land", "the mortal world"]),
            "{reason}": random.choice(["a misunderstanding", "competition for resources", "ancient feud", "insult"]),
            "{sect_name}": context.get("sect", "Unknown Sect") if context else "Unknown Sect",
            "{reward}": self._get_random_reward(),
            "{ancestor_name}": self._get_random_ancestor_name(),
            "{stage_name}": self._get_stage_name(stage + 1),
            "{loss}": str(random.randint(10, 50)),
            "{outcome}": random.choice(["victory", "defeat", "draw", "fled"]),
            "{result}": random.choice(["escape", "fight back", "negotiate"]),
            "{injury_type}": random.choice(["qi deviation", "meridian damage", "soul injury"]),
            "{technique_name}": self._get_random_technique_name(),
            "{contents}": random.choice(["ancient pills", "technique scrolls", "spirit stones"]),
            "{boost}": str(random.randint(10, 50)),
            "{gain}": str(random.randint(1, 5)),
            "{duration}": str(random.randint(3, 30)),
            "{lost_item}": random.choice(["spirit stones", "a precious pill", "a weapon"]),
            "{effect}": random.choice(["nausea", "temporary weakness", "qi disruption"]),
        }
        
        result = template
        for key, value in replacements.items():
            result = result.replace(key, value)
        
        return result
    
    def _get_random_item_name(self) -> str:
        """Get random item name."""
        items = [
            "Spirit Herb", "Golden Lotus", "Blood Ginseng", "Moon Orchid",
            "Thunder Bamboo", "Phoenix Feather", "Dragon Scale", "Ice Crystal",
        ]
        return random.choice(items)
    
    def _get_random_name(self) -> str:
        """Get random character name."""
        names = [
            "Li Wei", "Zhang San", "Wu Feng", "Chen Yu", "Liu Xiang",
            "Zhao Min", "Sun Mei", "Zhou Lan", "Huang Long", "Xu Jing",
        ]
        return random.choice(names)
    
    def _get_random_ancestor_name(self) -> str:
        """Get random ancestor name."""
        names = [
            "Immortal Void", "Heavenly Sage", "Demon Lord", "Divine Phoenix",
            "Ancient Dragon", "Moon Immortal", "Star Monarch",
        ]
        return random.choice(names)
    
    def _get_random_technique_name(self) -> str:
        """Get random technique name."""
        names = [
            "Nine Heavens Art", "Eternal Spring Technique", "Blazing Sun Fist",
            "Frozen Moon Palm", "Thunder God's Wrath", "Phantom Steps",
        ]
        return random.choice(names)
    
    def _get_random_reward(self) -> str:
        """Get random reward description."""
        rewards = [
            "100 spirit stones", "cultivation pill", "technique manual",
            "ancient artifact", "mapping scroll", "rare herb",
        ]
        return random.choice(rewards)
    
    def _get_stage_name(self, stage: int) -> str:
        """Get stage name from number."""
        stages = [
            "Mortal", "Qi Condensation", "Foundation Establishment",
            "Golden Core", "Nascent Soul", "Spirit Severing",
            "Dao Seeking", "Immortal",
        ]
        if 0 <= stage < len(stages):
            return stages[stage]
        return f"Stage {stage}"


# Global instance
_events_generator = RandomEventsGenerator()


def generate_random_event(
    character_name: str,
    character_stage: int,
    character_talent: float,
    character_luck: float,
    current_tick: int,
    context: Optional[Dict] = None,
) -> Optional[GameEvent]:
    """Generate a random event using global generator."""
    return _events_generator.generate_event(
        character_name,
        character_stage,
        character_talent,
        character_luck,
        current_tick,
        context,
    )
