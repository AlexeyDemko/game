"""
Compatibility facade for the procedural event system.

Historically the project had a second template-only EventSystem in this module.
The active implementation now lives in random_events.py + event_chains.py so
there is only one GameEvent/EventType model across the game.
"""

from __future__ import annotations

from typing import Dict, List, Optional

from systems.event_chains import EventChainSystem
from systems.random_events import (
    EventImportance,
    EventType,
    GameEvent,
    RandomEventsGenerator,
    get_events_generator,
)


class EventSystem:
    """Small manager facade around procedural generation and causal chains."""

    def __init__(self, max_log_size: int = 500):
        self.generator: RandomEventsGenerator = get_events_generator()
        self.chains = EventChainSystem(self.generator)
        self.event_log: List[GameEvent] = []
        self.max_log_size = max_log_size

    def log_event(self, event: GameEvent) -> GameEvent:
        self.event_log.append(event)
        if len(self.event_log) > self.max_log_size:
            self.event_log = self.event_log[-self.max_log_size:]
        return event

    def generate_event(
        self,
        character_name: str,
        character_stage: int,
        character_talent: float,
        character_luck: float,
        current_tick: int,
        context: Optional[Dict] = None,
        force: bool = False,
    ) -> Optional[GameEvent]:
        event = self.generator.generate_event(
            character_name=character_name,
            character_stage=character_stage,
            character_talent=character_talent,
            character_luck=character_luck,
            current_tick=current_tick,
            context=context,
            force=force,
        )
        if event:
            self.chains.maybe_start_chain(event, current_tick)
            self.log_event(event)
        return event

    def advance_chains(
        self,
        character_name: str,
        character_stage: int,
        character_talent: float,
        character_luck: float,
        current_tick: int,
        context: Optional[Dict] = None,
    ) -> List[GameEvent]:
        events = self.chains.update(
            current_tick=current_tick,
            character_name=character_name,
            character_stage=character_stage,
            character_talent=character_talent,
            character_luck=character_luck,
            context=context,
        )
        for event in events:
            self.log_event(event)
        return events

    def get_recent_events(
        self,
        count: int = 10,
        event_type: Optional[EventType] = None,
    ) -> List[GameEvent]:
        events = self.event_log
        if event_type is not None:
            events = [event for event in events if event.event_type == event_type]
        return list(reversed(events[-count:]))

    def get_important_events(self, min_importance: int = 4) -> List[GameEvent]:
        return [event for event in self.event_log if event.importance.value >= min_importance]

    def clear_log(self) -> None:
        self.event_log.clear()

    def to_dict(self) -> Dict:
        return {
            "total_events": len(self.event_log),
            "recent_events": [event.to_dict() for event in self.event_log[-20:]],
        }


__all__ = [
    "EventSystem",
    "EventType",
    "EventImportance",
    "GameEvent",
    "RandomEventsGenerator",
    "EventChainSystem",
]
