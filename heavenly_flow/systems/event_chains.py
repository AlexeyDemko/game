"""Causal event-chain scheduler for Heavenly Flow."""

from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Dict, List, Optional

from core.config import (
    EVENT_CHAIN_MAX_ACTIVE,
    EVENT_CHAIN_MAX_DEPTH,
    EVENT_CHAIN_MAX_DELAY_TICKS,
    EVENT_CHAIN_MIN_DELAY_TICKS,
)
from core.ids import new_instance_id
from systems.random_events import EventType, GameEvent, RandomEventsGenerator, get_events_generator


@dataclass
class ActiveEventChain:
    chain_id: str
    last_event: GameEvent
    depth: int
    next_tick: int
    max_depth: int


class EventChainSystem:
    """Schedule sparse consequences without turning chains into event spam."""

    CHAINABLE_TYPES = {
        EventType.DISCOVERY, EventType.COMBAT, EventType.SOCIAL, EventType.SECT,
        EventType.LEGACY, EventType.CULTIVATION, EventType.MISFORTUNE, EventType.OPPORTUNITY,
    }

    def __init__(self, generator: Optional[RandomEventsGenerator] = None, max_depth: int = EVENT_CHAIN_MAX_DEPTH):
        self.generator = generator or get_events_generator()
        self.max_depth = max(1, max_depth)
        self.active: Dict[str, ActiveEventChain] = {}

    def maybe_start_chain(self, event: GameEvent, current_tick: int) -> bool:
        if event.event_type not in self.CHAINABLE_TYPES or len(self.active) >= EVENT_CHAIN_MAX_ACTIVE:
            return False

        # Most root events end cleanly. Important events are more likely to echo.
        chance = min(0.42, 0.08 + event.importance.value * 0.055)
        if random.random() > chance:
            return False

        chain_id = new_instance_id("situation")
        event.data["chain_id"] = chain_id
        event.data["chain_depth"] = 0
        self.active[chain_id] = ActiveEventChain(
            chain_id=chain_id,
            last_event=event,
            depth=0,
            next_tick=current_tick + random.randint(EVENT_CHAIN_MIN_DELAY_TICKS, EVENT_CHAIN_MAX_DELAY_TICKS),
            max_depth=random.randint(2, self.max_depth),
        )
        return True

    def update(
        self,
        current_tick: int,
        character_name: str,
        character_stage: int,
        character_talent: float,
        character_luck: float,
        context: Optional[Dict] = None,
    ) -> List[GameEvent]:
        produced: List[GameEvent] = []
        for chain_id, chain in list(self.active.items()):
            if chain.next_tick > current_tick:
                continue

            followup = self.generator.generate_followup(
                previous_event=chain.last_event,
                character_name=character_name,
                character_stage=character_stage,
                character_talent=character_talent,
                character_luck=character_luck,
                current_tick=current_tick,
                context=context,
            )
            if followup is None:
                self.active.pop(chain_id, None)
                continue

            chain.depth += 1
            followup.data["chain_id"] = chain_id
            followup.data["chain_depth"] = chain.depth
            followup.data["chain_parent"] = chain.last_event.title
            followup.data["cause_ids"] = [chain.last_event.situation_id]
            followup.data["chronicle_parent_ids"] = [chain.last_event.situation_id]
            produced.append(followup)
            chain.last_event = followup

            continuation_chance = max(0.12, 0.48 - chain.depth * 0.10)
            if chain.depth >= chain.max_depth or random.random() > continuation_chance:
                self.active.pop(chain_id, None)
            else:
                chain.next_tick = current_tick + random.randint(
                    EVENT_CHAIN_MIN_DELAY_TICKS, EVENT_CHAIN_MAX_DELAY_TICKS
                )
        return produced
