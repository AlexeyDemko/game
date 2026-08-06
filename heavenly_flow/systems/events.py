"""
Event System for Heavenly Flow.
Based on GDD.md sections 10 (Events), 21.2 (MVP: 10-15 event types)
Generates and manages world events from templates.
"""

import logging
from typing import Dict, Any, List, Optional, Callable
from dataclasses import dataclass, field
from enum import Enum
import random


logger = logging.getLogger(__name__)


class EventType(Enum):
    """Event types for categorization."""
    CULTIVATION = "cultivation"
    BREAKTHROUGH = "breakthrough"
    BREAKTHROUGH_FAIL = "breakthrough_fail"
    COMBAT = "combat"
    EXPLORATION = "exploration"
    SOCIAL = "social"
    SECT = "sect"
    WORLD = "world"
    ITEM = "item"
    DEATH = "death"
    LEGACY = "legacy"


@dataclass
class GameEvent:
    """
    Represents a game event.
    Based on GDD 10.1-10.3.
    """
    event_type: EventType
    message: str
    tick: int
    game_hour: int
    participants: List[int] = field(default_factory=list)  # Character IDs
    data: Dict[str, Any] = field(default_factory=dict)
    importance: int = 1  # 1-5, affects journal display
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for database storage."""
        return {
            'tick': self.tick,
            'game_hour': self.game_hour,
            'type': self.event_type.value,
            'message': self.message,
            'participants': ','.join(map(str, self.participants)),
            'data_json': str(self.data),
            'importance': self.importance
        }


class EventSystem:
    """
    Manages event generation and logging.
    Based on GDD section 10.
    
    Features:
    - Template-based event generation
    - Event filtering by type/importance
    - Event log with configurable size
    - Contextual event creation
    """
    
    def __init__(self, max_log_size: int = 500):
        self.event_log: List[GameEvent] = []
        self.max_log_size = max_log_size
        
        # Event templates (GDD 10.2: generated from templates with variables)
        self.templates = self._initialize_templates()
        
        # Event handlers/callbacks
        self.handlers: Dict[EventType, List[Callable]] = {}
    
    def _initialize_templates(self) -> Dict[EventType, List[str]]:
        """Initialize event message templates."""
        return {
            EventType.CULTIVATION: [
                "{name} cultivated diligently, gaining {progress:.1f}% progress",
                "{name} felt the flow of Qi and advanced slightly",
                "{name}'s cultivation base solidified",
            ],
            EventType.BREAKTHROUGH: [
                "{name} broke through to {stage_name}! Heavens shake!",
                "{name} successfully advanced to {stage_name} Level {sublevel}",
                "{name}'s breakthrough sent ripples through the Qi",
            ],
            EventType.BREAKTHROUGH_FAIL: [
                "{name}'s breakthrough failed! Progress lost.",
                "{name} was too hasty and suffered setbacks",
                "{name}'s foundation shook during the attempt",
            ],
            EventType.COMBAT: [
                "{name} engaged in combat with {opponent}",
                "{name} fought fiercely against {opponent}",
                "A battle erupted between {name} and {opponent}",
            ],
            EventType.EXPLORATION: [
                "{name} explored {location} and found something interesting",
                "{name} discovered a hidden spot in {location}",
                "{name} ventured into {location}",
            ],
            EventType.SOCIAL: [
                "{name} and {other} formed a new bond",
                "{name} had a heated argument with {other}",
                "{name} learned from {other}",
            ],
            EventType.SECT: [
                "The {sect_name} sect welcomed new members",
                "{sect_name} sect's reputation grows",
                "Tensions rise in {sect_name} sect",
            ],
            EventType.WORLD: [
                "Qi density shifted in {region}",
                "A strange phenomenon occurred in {region}",
                "The heavens changed over {region}",
            ],
            EventType.ITEM: [
                "{name} obtained {item_name}",
                "{name} crafted a {item_name}",
                "{name} lost {item_name} in an unfortunate incident",
            ],
            EventType.DEATH: [
                "{name} has died at {stage_name}. A legend ends.",
                "{name}'s cultivation path ended tragically",
                "The world lost {name}, a {stage_name} cultivator",
            ],
            EventType.LEGACY: [
                "{name} discovered a legacy left by {ancestor}",
                "An ancient inheritance appeared in {location}",
                "{name} found traces of a powerful technique",
            ],
        }
    
    def create_event(self, event_type: EventType, 
                     context: Dict[str, Any],
                     tick: int, game_hour: int,
                     participants: Optional[List[int]] = None,
                     importance: int = 1) -> GameEvent:
        """
        Create an event from template with context.
        Based on GDD 10.2.
        """
        templates = self.templates.get(event_type, ["Event occurred"])
        template = random.choice(templates)
        
        # Format message with context
        try:
            message = template.format(**context)
        except KeyError as e:
            logger.warning(f"Missing context key {e} for event {event_type}")
            message = f"Event: {event_type.value}"
        
        event = GameEvent(
            event_type=event_type,
            message=message,
            tick=tick,
            game_hour=game_hour,
            participants=participants or [],
            data=context,
            importance=importance
        )
        
        self.log_event(event)
        
        # Call registered handlers
        if event_type in self.handlers:
            for handler in self.handlers[event_type]:
                try:
                    handler(event)
                except Exception as e:
                    logger.error(f"Event handler error: {e}")
        
        return event
    
    def log_event(self, event: GameEvent) -> None:
        """Add event to log, respecting max size."""
        self.event_log.append(event)
        
        # Trim log if too large
        while len(self.event_log) > self.max_log_size:
            self.event_log.pop(0)
    
    def get_recent_events(self, count: int = 10, 
                          event_type: Optional[EventType] = None) -> List[GameEvent]:
        """Get recent events, optionally filtered by type."""
        if event_type:
            filtered = [e for e in reversed(self.event_log) if e.event_type == event_type]
            return filtered[:count]
        else:
            return list(reversed(self.event_log))[:count]
    
    def get_events_since_tick(self, tick: int) -> List[GameEvent]:
        """Get all events since a specific tick."""
        return [e for e in self.event_log if e.tick > tick]
    
    def get_important_events(self, min_importance: int = 4) -> List[GameEvent]:
        """Get high-importance events."""
        return [e for e in self.event_log if e.importance >= min_importance]
    
    def register_handler(self, event_type: EventType, handler: Callable) -> None:
        """Register a callback for event type."""
        if event_type not in self.handlers:
            self.handlers[event_type] = []
        self.handlers[event_type].append(handler)
    
    def clear_log(self) -> None:
        """Clear event log."""
        self.event_log.clear()
    
    def export_events(self, format: str = 'dict') -> List[Any]:
        """Export events for saving/display."""
        if format == 'dict':
            return [e.to_dict() for e in self.event_log]
        elif format == 'messages':
            return [e.message for e in self.event_log]
        else:
            return self.event_log
    
    # Convenience methods for common events
    
    def cultivation_event(self, character_id: int, name: str, progress: float,
                         tick: int, game_hour: int) -> GameEvent:
        """Log cultivation progress."""
        return self.create_event(
            EventType.CULTIVATION,
            context={'name': name, 'progress': progress},
            tick=tick,
            game_hour=game_hour,
            participants=[character_id],
            importance=1
        )
    
    def breakthrough_event(self, character_id: int, name: str, 
                          stage_name: str, sublevel: int,
                          success: bool, tick: int, game_hour: int) -> GameEvent:
        """Log breakthrough attempt."""
        if success:
            event_type = EventType.BREAKTHROUGH
            importance = 4
        else:
            event_type = EventType.BREAKTHROUGH_FAIL
            importance = 3
        
        return self.create_event(
            event_type,
            context={
                'name': name,
                'stage_name': stage_name,
                'sublevel': sublevel
            },
            tick=tick,
            game_hour=game_hour,
            participants=[character_id],
            importance=importance
        )
    
    def death_event(self, character_id: int, name: str, stage_name: str,
                   tick: int, game_hour: int) -> GameEvent:
        """Log character death."""
        return self.create_event(
            EventType.DEATH,
            context={'name': name, 'stage_name': stage_name},
            tick=tick,
            game_hour=game_hour,
            participants=[character_id],
            importance=5  # Always important
        )
    
    def combat_event(self, char_a_id: int, char_a_name: str,
                    char_b_id: int, char_b_name: str,
                    tick: int, game_hour: int) -> GameEvent:
        """Log combat between two characters."""
        return self.create_event(
            EventType.COMBAT,
            context={'name': char_a_name, 'opponent': char_b_name},
            tick=tick,
            game_hour=game_hour,
            participants=[char_a_id, char_b_id],
            importance=3
        )
    
    def legacy_event(self, character_id: int, name: str, location: str,
                    tick: int, game_hour: int) -> GameEvent:
        """Log legacy discovery."""
        return self.create_event(
            EventType.LEGACY,
            context={'name': name, 'location': location},
            tick=tick,
            game_hour=game_hour,
            participants=[character_id],
            importance=5  # Very important
        )
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        return {
            'total_events': len(self.event_log),
            'recent_events': [e.to_dict() for e in self.event_log[-20:]]
        }
