"""Causal event-chain scheduler for Heavenly Flow."""

from __future__ import annotations

import random
import uuid
from dataclasses import dataclass
from typing import Dict, List, Optional

from systems.random_events import EventImportance, EventType, GameEvent, RandomEventsGenerator, get_events_generator


@dataclass
class ActiveEventChain:
    chain_id: str
    last_event: GameEvent
    depth: int
    next_tick: int
    max_depth: int


class EventChainSystem:
    """
    Keeps short causal chains alive over multiple ticks.

    A root event may schedule a consequence 2-6 ticks later. Each consequence
    explicitly carries a cause and may schedule one more consequence, capped at
    max_depth so chains cannot grow forever.
    """

    CHAINABLE_TYPES = {
        EventType.DISCOVERY,
        EventType.COMBAT,
        EventType.SOCIAL,
        EventType.SECT,
        EventType.LEGACY,
        EventType.CULTIVATION,
        EventType.MISFORTUNE,
        EventType.OPPORTUNITY,
    }

    def __init__(self, generator: Optional[RandomEventsGenerator] = None, max_depth: int = 5):
        self.generator = generator or get_events_generator()
        self.max_depth = max(1, max_depth)
        self.active: Dict[str, ActiveEventChain] = {}

    def maybe_start_chain(self, event: GameEvent, current_tick: int) -> bool:
        if event.event_type not in self.CHAINABLE_TYPES:
            return False
        if len(self.active) >= 4:
            return False

        chance = 0.20 + event.importance.value * 0.07
        if random.random() > min(0.62, chance):
            return False

        chain_id = uuid.uuid4().hex[:10]
        event.data["chain_id"] = chain_id
        event.data["chain_depth"] = 0
        event.data.setdefault("cause", "a prior condition in the world created this opportunity")
        self.active[chain_id] = ActiveEventChain(
            chain_id=chain_id,
            last_event=event,
            depth=0,
            next_tick=current_tick + random.randint(2, 6),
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
            produced.append(followup)
            chain.last_event = followup

            continuation_chance = max(0.20, 0.68 - chain.depth * 0.11)
            if chain.depth >= chain.max_depth or random.random() > continuation_chance:
                self.active.pop(chain_id, None)
            else:
                chain.next_tick = current_tick + random.randint(2, 7)

        return produced
