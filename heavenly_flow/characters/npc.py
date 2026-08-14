"""
NPC class with AI behavior for Heavenly Flow.
Based on GDD.md sections 8 (NPC System), 8.3 (AI NPC)
"""

import logging
from typing import Optional, List, Dict, Any, TYPE_CHECKING
from enum import Enum
import random

from .character import Character, CharacterType, PersonalityTrait
from systems.items import Inventory, Item, ItemType, ProceduralItemFactory
from core.config import (
    NPC_AMBIENT_COMBAT_CHANCE,
    NPC_EVENT_COOLDOWN_MULTIPLIER,
    NPC_EVENT_FREQUENCY_MULTIPLIER,
    NPC_TRAVEL_CHRONICLE_COOLDOWN_TICKS,
    NPC_MENTOR_LEAD_COOLDOWN_TICKS,
)


if TYPE_CHECKING:
    from systems.relationships import RelationshipManager


logger = logging.getLogger(__name__)


class AIAction(Enum):
    """Possible AI actions for NPCs (GDD 8.3)."""
    CULTIVATE = "cultivate"
    SEEK_RESOURCES = "seek_resources"
    EXPLORE = "explore"
    FIGHT = "fight"
    FLEE = "flee"
    HIDE = "hide"
    SEEK_ALLY = "seek_ally"
    SEEK_MENTOR = "seek_mentor"
    TEACH = "teach"
    FOUND_SECT = "found_sect"
    JOIN_SECT = "join_sect"
    AVENGE = "avenge"
    REST = "rest"


FATE_GRADES = [
    ("Ordinary", "#7b879d", 0),
    ("Notable", "#67c7b0", 0),
    ("Rare", "#5797df", 1),
    ("Heaven-Touched", "#aa78e6", 1),
    ("War God Vessel", "#df6c74", 2),
    ("Reincarnated Immortal", "#e0b95b", 3),
]

class NPC(Character):
    """
    NPC with autonomous AI behavior.
    Implements priority-based decision making (GDD 8.3).
    """
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.char_type = CharacterType.NPC
        
        # AI state
        self.current_action: Optional[AIAction] = None
        self.action_ticks_remaining: int = 0
        self.last_evaluated_tick: int = 0
        self._last_travel_log_tick: int = -10_000
        self._last_flee_log_tick: int = -10_000
        self._last_mentor_lead_tick: int = -10_000
        
        # Memory of threats and opportunities
        self.known_threats: List[int] = []  # Character IDs
        self.known_allies: List[int] = []
        self.known_resources: List[Dict[str, Any]] = []
        
        # Shared typed inventory used by players and NPCs.
        self.inventory = Inventory(max_slots=30)

        # Iteration 3: NPCs have a visible narrative rarity. Exceptional destinies
        # are scarce and may survive a limited number of otherwise lethal turns.
        self.fate_grade = "Ordinary"
        self.fate_color = "#7b879d"
        self.destiny_saves = 0
        self.destiny_note = "An ordinary thread in the river of fate."
        # M5 domain state.  NpcIntentSystem fills these with authored or
        # procedural profiles; defaults keep isolated NPC tests compatible.
        self.authored_core_id = ""
        self.narrative_role = "wandering cultivator"
        self.narrative_role_ru = "странствующий культиватор"
        self.primary_scripture: Dict[str, Any] = {}
        self.needs: Dict[str, float] = {}
        self.risk_tolerance = 0.45
        self.beliefs: List[Dict[str, Any]] = []
        self.relationship_memories: List[Dict[str, Any]] = []
        self.obligations: List[Dict[str, Any]] = []
        self.current_task: Dict[str, Any] = {}
        self.travel_state: Dict[str, Any] = {}
        self.journey_history: List[Dict[str, Any]] = []
        self.task_history: List[Dict[str, Any]] = []
        self.simulation_tier = "background"
        self.next_plan_tick = 0
        self.schedule: Dict[str, str] = {}
        self.planner_explanation = ""
        self.intent_confidence = 0.0
        self.owned_resource_ids: List[str] = []
        self.assign_fate_profile()
    
    def assign_fate_profile(self, force_fated: bool = False) -> None:
        score = self.talent * 0.58 + self.luck * 0.42
        roll = random.random()
        grade_index = 0
        if score >= 52 or roll < 0.24:
            grade_index = 1
        if score >= 65 or roll < 0.075:
            grade_index = 2
        if score >= 76 or roll < 0.022:
            grade_index = 3
        if score >= 86 and roll < 0.35 or roll < 0.006:
            grade_index = 4
        if score >= 92 and roll < 0.20 or roll < 0.0015:
            grade_index = 5
        if force_fated or self.is_fated:
            grade_index = max(grade_index, 3)
        self.fate_grade, self.fate_color, base_saves = FATE_GRADES[grade_index]
        self.destiny_saves = max(getattr(self, "destiny_saves", 0), base_saves)
        notes = {
            "Ordinary": "An ordinary thread in the river of fate.",
            "Notable": "A life with enough fortune to leave a mark if nurtured.",
            "Rare": "A rare destiny with one chance to escape an early ending.",
            "Heaven-Touched": "Heaven seems to bend slightly around this cultivator.",
            "War God Vessel": "Conflict sharpens rather than consumes this battle-born fate.",
            "Reincarnated Immortal": "An ancient echo sleeps behind mortal eyes.",
        }
        self.destiny_note = notes[self.fate_grade]
        longevity = {"Ordinary": 0, "Notable": 4, "Rare": 10, "Heaven-Touched": 22, "War God Vessel": 30, "Reincarnated Immortal": 60}
        self.lifespan_bonus_years = max(self.lifespan_bonus_years, float(longevity[self.fate_grade]))

    @property
    def fate_rank(self) -> int:
        return next((i for i, row in enumerate(FATE_GRADES) if row[0] == self.fate_grade), 0)

    def try_destiny_escape(self, cause: str = "violent death") -> bool:
        if self.destiny_saves <= 0 or not self.is_alive:
            return False
        self.destiny_saves -= 1
        self.hp = max(1.0, self.max_hp * 0.12)
        self.known_threats.clear()
        return True

    def evaluate_priorities(self, tick: int, world_state: Dict[str, Any]) -> AIAction:
        """
        Evaluate priorities and choose action (GDD 8.3).
        
        Priority order:
        1. Survival - Is there a threat?
        2. Development - Can I cultivate?
        3. Goals - What brings me closer to my goals?
        4. Relationships - Do I need allies/mentor?
        5. Curiosity - Is there something interesting nearby?
        
        Modified by personality traits.
        """
        self.last_evaluated_tick = tick
        
        # Check survival first
        if self.hp < self.max_hp * 0.3 or self.known_threats:
            if self._should_fight(world_state):
                return AIAction.FIGHT
            elif self._should_flee():
                return AIAction.FLEE
            else:
                return AIAction.HIDE
        
        # Goals and personality must compete with cultivation. The old ordering
        # made every NPC cultivate forever whenever local Qi was merely adequate,
        # so nobody travelled and the world map looked frozen.
        goal_action = self._evaluate_goals(world_state)
        if goal_action and goal_action != AIAction.CULTIVATE:
            if random.random() < 0.55:
                return goal_action

        if PersonalityTrait.CURIOUS in self.personality_traits and random.random() < 0.22:
            return AIAction.EXPLORE

        if self.can_cultivate_effectively(world_state):
            cultivate_chance = 0.72
            if PersonalityTrait.AMBITIOUS in self.personality_traits:
                cultivate_chance += 0.10
            if PersonalityTrait.LAZY in self.personality_traits:
                cultivate_chance -= 0.30
            if PersonalityTrait.CURIOUS in self.personality_traits:
                cultivate_chance -= 0.12
            if random.random() < max(0.20, min(0.92, cultivate_chance)):
                return AIAction.CULTIVATE

        # Ambient conflict is rare and danger/personality driven. The engine
        # resolves the actual fight; this decision only creates the possibility.
        danger = world_state.get('region_danger', {}).get(self.region_id, 5)
        combat_chance = NPC_AMBIENT_COMBAT_CHANCE * (0.55 + danger / 8.0)
        if PersonalityTrait.CRUEL in self.personality_traits:
            combat_chance *= 1.7
        if PersonalityTrait.CAUTIOUS in self.personality_traits:
            combat_chance *= 0.45
        if random.random() < min(0.08, combat_chance):
            return AIAction.FIGHT

        # Check relationships
        if self._needs_ally():
            return AIAction.SEEK_ALLY
        
        if self._needs_mentor():
            return AIAction.SEEK_MENTOR
        
        # Default: cultivate or explore
        if PersonalityTrait.CURIOUS in self.personality_traits:
            return AIAction.EXPLORE
        
        return AIAction.CULTIVATE
    
    def _should_fight(self, world_state: Dict[str, Any]) -> bool:
        """Determine if NPC should fight based on personality and odds."""
        if not self.known_threats:
            return False
        
        # Cruel or Vengeful characters more likely to fight
        if PersonalityTrait.CRUEL in self.personality_traits:
            return True
        if PersonalityTrait.VENGEFUL in self.personality_traits:
            return True
        
        # Ambitious might fight for resources
        if PersonalityTrait.AMBITIOUS in self.personality_traits:
            # Check if opponent is weaker
            return self._estimate_odds(world_state) > 0.6
        
        # Cautious characters rarely fight
        if PersonalityTrait.CAUTIOUS in self.personality_traits:
            return False
        
        return False
    
    def _should_flee(self) -> bool:
        """Determine if NPC should flee."""
        if PersonalityTrait.CAUTIOUS in self.personality_traits:
            return True
        if PersonalityTrait.LAZY in self.personality_traits:
            return True
        
        return self.hp < self.max_hp * 0.2
    
    def can_cultivate_effectively(self, world_state: Dict[str, Any]) -> bool:
        """Check if current conditions are good for cultivation."""
        if not self.is_alive:
            return False
        
        # Need safe environment
        if self.known_threats:
            return False
        
        # Need sufficient Qi density
        region_qi = world_state.get('region_qi_density', {}).get(self.region_id, 5)
        if region_qi < 3:
            return False
        
        # Lazy characters less likely to cultivate
        if PersonalityTrait.LAZY in self.personality_traits:
            import random
            return random.random() > 0.5
        
        return True
    
    def _evaluate_goals(self, world_state: Dict[str, Any]) -> Optional[AIAction]:
        """Evaluate actions based on current goals."""
        if not self.goals:
            return None
        
        for goal in self.goals:
            if goal == "Become stronger":
                return AIAction.CULTIVATE
            elif goal == "Found a sect":
                if self._can_found_sect(world_state):
                    return AIAction.FOUND_SECT
            elif goal == "Find a legacy":
                return AIAction.EXPLORE
            elif goal == "Take revenge":
                if self.known_threats:
                    return AIAction.AVENGE
            elif goal == "Protect loved ones":
                if self.known_allies:
                    return AIAction.SEEK_ALLY
            elif goal == "Master a technique":
                return AIAction.SEEK_MENTOR
        
        return None
    
    def _can_found_sect(self, world_state: Dict[str, Any]) -> bool:
        """Check if NPC can found a sect."""
        # Need high cultivation
        if self.cultivation.stage < 3:
            return False
        
        # Need sufficient reputation/resources
        # Simplified for MVP
        return True
    
    def _needs_ally(self) -> bool:
        """Check if NPC should seek allies."""
        if len(self.known_allies) < 2:
            if PersonalityTrait.GENEROUS in self.personality_traits:
                return True
            if PersonalityTrait.PRAGMATIC in self.personality_traits:
                return True
        return False
    
    def _needs_mentor(self) -> bool:
        """Check if NPC should seek a mentor."""
        if self.cultivation.stage < 3:
            if PersonalityTrait.AMBITIOUS in self.personality_traits:
                return True
            if PersonalityTrait.PRAGMATIC in self.personality_traits:
                return True
        return False
    
    def _estimate_odds(self, world_state: Dict[str, Any]) -> float:
        """Estimate combat odds (0.0 to 1.0)."""
        # Simplified for MVP
        import random
        base = random.random()
        
        # Factor in cultivation difference
        # This would be more sophisticated in full implementation
        return base
    
    def execute_action(self, action: AIAction, world_state: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute chosen action and return result.
        Returns dict with action taken and any events generated.
        """
        self.current_action = action
        result = {
            'action': action.value,
            'character_id': self.id,
            'character_name': self.name,
            'events': []
        }
        
        if action == AIAction.CULTIVATE:
            result = self._execute_cultivate(world_state, result)
        elif action == AIAction.EXPLORE:
            result = self._execute_explore(world_state, result)
        elif action == AIAction.FIGHT:
            result = self._execute_fight(world_state, result)
        elif action == AIAction.FLEE:
            result = self._execute_flee(world_state, result)
        elif action in {AIAction.HIDE, AIAction.REST}:
            result = self._execute_rest(world_state, result)
        elif action == AIAction.SEEK_MENTOR:
            result = self._execute_seek_mentor(world_state, result)
        elif action == AIAction.JOIN_SECT:
            result = self._execute_join_sect(world_state, result)
        # Other actions are placeholders for future iterations
        
        return result
    
    def _execute_cultivate(self, world_state: Dict[str, Any], result: Dict[str, Any]) -> Dict[str, Any]:
        """Cultivate silently; only a breakthrough is noteworthy enough for the journal."""
        qi_density = world_state.get('region_qi_density', {}).get(self.region_id, 5)
        self.cultivate(qi_density=qi_density, current_tick=world_state.get('current_tick', 0))

        if self.cultivation.can_breakthrough():
            from systems.cultivation import CultivationSystem

            cultivation_system = world_state.get('cultivation_system') or CultivationSystem()
            pill = self.inventory.get_best_breakthrough_item(self.cultivation.stage)
            item_bonus = pill.effect_value if pill else 0.0
            success, message = cultivation_system.attempt_breakthrough(
                self,
                use_items=pill is not None,
                items_bonus=item_bonus,
            )
            if pill is not None:
                self.inventory.remove_item(pill.name, 1)

            result['events'].append({
                'type': 'npc_breakthrough' if success else 'npc_breakthrough_fail',
                'message': f"{self.name}: {message}",
                'data': {
                    'character_id': self.id,
                    'stage': self.cultivation.stage,
                    'sublevel': self.cultivation.sublevel,
                    'success': success,
                },
            })

        return result

    def _execute_explore(self, world_state: Dict[str, Any], result: Dict[str, Any]) -> Dict[str, Any]:
        """Explore, sometimes travelling to a connected region and sometimes discovering something."""
        old_region = self.region_id
        connections = world_state.get('region_connections', {}).get(self.region_id, [])
        if connections and random.random() < 0.34:
            self.region_id = random.choice(connections)
            destination_places = list(world_state.get('region_places', {}).get(self.region_id, []))
            self.current_place_id = random.choice(destination_places) if destination_places else None
            # Actual movement may be frequent enough to keep the map alive, but
            # biography only records meaningful journeys at a humane cadence.
            current_tick = int(world_state.get('current_tick', 0))
            if current_tick - self._last_travel_log_tick >= NPC_TRAVEL_CHRONICLE_COOLDOWN_TICKS:
                result['events'].append({
                    'type': 'npc_travel',
                    'message': (
                        f"{self.name} travelled from "
                        f"{world_state.get('region_names', {}).get(old_region, f'Region {old_region}')} to "
                        f"{world_state.get('region_names', {}).get(self.region_id, f'Region {self.region_id}')} ."
                    ).replace(' .', '.'),
                    'data': {
                        'character_id': self.id,
                        'from_region_id': old_region,
                        'region_id': self.region_id,
                    },
                })
                self._last_travel_log_tick = current_tick


        if random.random() >= 0.18:
            return result

        engine = world_state.get("engine")
        event_generator = getattr(engine, "random_events", None)
        if event_generator is None:
            from systems.random_events import get_events_generator
            event_generator = get_events_generator()

        current_place = next((
            place for place in world_state.get('places', [])
            if place.id == self.current_place_id
        ), None)
        sources = []
        if current_place:
            sources.append({
                'actor_id': current_place.stable_id,
                'current_place_id': current_place.stable_id,
                'source_type': 'place_state',
                'source_id': f"source:{current_place.stable_id}:state",
                'owner_actor_id': current_place.stable_id,
                'observed_tick': world_state.get('current_tick', 0),
                'label': current_place.name,
            })
            if 'beast_habitat' in current_place.tags:
                for population in current_place.enemy_populations:
                    sources.append({
                        'actor_id': population['population_id'],
                        'current_place_id': current_place.stable_id,
                        'source_type': 'local_population',
                        'source_id': population['population_id'],
                        'observed_tick': world_state.get('current_tick', 0),
                        'source_state_version': population.get('state_version', 0),
                        'label': f"{population['name']} population in {current_place.name}",
                        'enemy_definition_id': population['definition_id'],
                        'enemy_population_id': population['population_id'],
                    })

        event = event_generator.generate_event(
            character_name=self.name,
            character_stage=self.cultivation.stage,
            character_talent=self.talent / 100.0,
            character_luck=self.luck / 100.0,
            current_tick=world_state.get('current_tick', 0),
            context={
                'actor_id': self.id,
                'actor_stable_id': self.stable_id,
                'path': self.cultivation.path,
                'region': self.region_id,
                'region_name': world_state.get('region_names', {}).get(self.region_id, f'Region {self.region_id}'),
                'qi_density': world_state.get('region_qi_density', {}).get(self.region_id, 5),
                'danger': world_state.get('region_danger', {}).get(self.region_id, 5),
                'place_id': getattr(current_place, 'id', None),
                'place_stable_id': getattr(current_place, 'stable_id', None),
                'place_name': getattr(current_place, 'name', ''),
                'place_kind': getattr(current_place, 'kind', 'unknown'),
                'place_tags': list(getattr(current_place, 'tags', [])),
                'law_level': getattr(current_place, 'law_level', 0),
                'security': getattr(current_place, 'security', 0),
                'witness_policy': getattr(current_place, 'witness_policy', 'none'),
                'situation_sources': sources,
            },
            frequency_multiplier=NPC_EVENT_FREQUENCY_MULTIPLIER,
            cooldown_multiplier=NPC_EVENT_COOLDOWN_MULTIPLIER,
        )
        if not event:
            return result

        reward_data = event.data.get('reward_item')
        if reward_data:
            self.inventory.add_item(Item.from_dict(reward_data))

        result['events'].append({
            'type': f'npc_{event.event_type.value}',
            'message': f"{self.name}: {event.title} - {event.description}",
            'data': event.to_dict(),
        })
        return result

    def _execute_fight(self, world_state: Dict[str, Any], result: Dict[str, Any]) -> Dict[str, Any]:
        """Resolve combat through the shared engine when available."""
        engine = world_state.get('engine')
        if engine is not None:
            combat_events = engine.resolve_npc_combat(self)
            result['events'].extend(combat_events)
            return result

        # Safe fallback for isolated NPC unit tests without a GameEngine.
        enemy = random.choice(["spirit beast", "rogue cultivator", "demonic beast"])
        victory = random.random() < min(0.82, 0.42 + self.talent / 220.0)
        result['events'].append({
            'type': 'npc_combat',
            'message': f"{self.name} fought a {enemy}. {'Victory.' if victory else 'Retreated.'}",
            'data': {'enemy': enemy, 'victory': victory, 'character_id': self.id},
        })
        return result

    def _execute_flee(self, world_state: Dict[str, Any], result: Dict[str, Any]) -> Dict[str, Any]:
        """Retreat, recover enough to avoid an infinite flee loop, and log sparingly."""
        current_tick = int(world_state.get('current_tick', 0))
        self.known_threats.clear()
        self.heal(self.max_hp * random.uniform(0.10, 0.18))

        if current_tick - self._last_flee_log_tick >= 36:
            result['events'].append({
                'type': 'npc_flee',
                'message': f"{self.name} withdrew from danger and tended to their wounds.",
                'data': {'character_id': self.id},
            })
            self._last_flee_log_tick = current_tick
        return result

    def _execute_rest(self, world_state: Dict[str, Any], result: Dict[str, Any]) -> Dict[str, Any]:
        """Quiet recovery action; routine healing does not enter the Fate Chronicle."""
        self.heal(self.max_hp * random.uniform(0.05, 0.09))
        self.qi = min(self.max_qi, self.qi + self.max_qi * 0.06)
        return result
    
    def _execute_seek_mentor(self, world_state: Dict[str, Any], result: Dict[str, Any]) -> Dict[str, Any]:
        """Seeking is routine; biography records only occasional meaningful leads."""
        current_tick = int(world_state.get('current_tick', 0))
        if (
            current_tick - self._last_mentor_lead_tick >= NPC_MENTOR_LEAD_COOLDOWN_TICKS
            and random.random() < 0.075
        ):
            clues = [
                "heard that a reclusive elder had returned to the mountains",
                "received the name of a wandering instructor from a merchant",
                "found an old lecture note carrying an unfamiliar sword seal",
                "learned of a cultivator accepting one final disciple",
            ]
            result['events'].append({
                'type': 'npc_mentor_lead',
                'message': f"{self.name} {random.choice(clues)}.",
                'data': {'character_id': self.id},
            })
            self._last_mentor_lead_tick = current_tick
        return result
    
    def _execute_join_sect(self, world_state: Dict[str, Any], result: Dict[str, Any]) -> Dict[str, Any]:
        """Join a real generated sect; repeated unsuccessful attempts stay silent."""
        if self.sect_id is not None:
            return result

        local = [sect for sect in world_state.get('sects', []) if sect.get('region_id') == self.region_id]
        candidates = local or list(world_state.get('sects', []))
        if candidates and random.random() < 0.18:
            sect = random.choice(candidates)
            self.sect_id = sect.get('id')
            result['events'].append({
                'type': 'npc_join_sect',
                'message': f"{self.name} was accepted into {sect.get('name', 'a sect')}.",
                'data': {'character_id': self.id, 'sect_id': self.sect_id},
            })
        return result
    
    def tick(self, tick: int, world_state: Dict[str, Any]) -> Dict[str, Any]:
        """
        Process one tick for this NPC.
        Evaluates priorities and executes action.
        """
        if not self.is_alive:
            return {'action': 'dead', 'events': []}
        
        # Re-evaluate priorities every tick (could be optimized)
        action = self.evaluate_priorities(tick, world_state)
        
        # Execute the action
        result = self.execute_action(action, world_state)
        
        # Set action duration based on type
        if action == AIAction.CULTIVATE:
            self.action_ticks_remaining = 5  # Cultivation takes multiple ticks
        else:
            self.action_ticks_remaining = 1
        
        return result
    
    def add_threat(self, character_id: int) -> None:
        """Add a known threat."""
        if character_id not in self.known_threats:
            self.known_threats.append(character_id)
    
    def remove_threat(self, character_id: int) -> None:
        """Remove a known threat."""
        if character_id in self.known_threats:
            self.known_threats.remove(character_id)
    
    def add_ally(self, character_id: int) -> None:
        """Add a known ally."""
        if character_id not in self.known_allies:
            self.known_allies.append(character_id)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary including NPC-specific data."""
        data = super().to_dict()
        data.update({
            'current_action': self.current_action.value if self.current_action else None,
            'known_threats': self.known_threats,
            'known_allies': self.known_allies,
            'inventory': self.inventory.to_list(),
            'fate_grade': self.fate_grade,
            'fate_color': self.fate_color,
            'destiny_saves': self.destiny_saves,
            'destiny_note': self.destiny_note,
            'authored_core_id': self.authored_core_id,
            'narrative_role': self.narrative_role,
            'narrative_role_ru': self.narrative_role_ru,
            'primary_scripture': dict(self.primary_scripture),
            'needs': dict(self.needs),
            'risk_tolerance': self.risk_tolerance,
            'beliefs': [dict(row) for row in self.beliefs],
            'current_task': dict(self.current_task),
            'travel_state': dict(self.travel_state),
            'journey_history': [dict(row) for row in self.journey_history],
            'task_history': [dict(row) for row in self.task_history],
            'simulation_tier': self.simulation_tier,
            'next_plan_tick': self.next_plan_tick,
            'schedule': dict(self.schedule),
            'planner_explanation': self.planner_explanation,
            'intent_confidence': self.intent_confidence,
            'owned_resource_ids': list(self.owned_resource_ids),
        })
        return data
