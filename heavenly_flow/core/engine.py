"""
Main game engine for Heavenly Flow.
Coordinates all systems and manages the simulation loop.
Based on GDD Section 3 (World Simulation) and DevelopmentRules 2.4
"""

from typing import Optional, Callable
import logging

from core.time_system import TimeSystem, TimeSpeed
from core.config import LOG_MAX_ENTRIES


logger = logging.getLogger(__name__)


class GameEngine:
    """
    Main game engine coordinating all systems.
    
    Responsibilities:
    - Initialize all subsystems
    - Run the main simulation loop
    - Coordinate tick processing across layers
    - Manage event log
    """
    
    def __init__(self):
        self.time_system = TimeSystem()
        
        # Systems (initialized later)
        self.database = None
        self.world = None
        self.player = None
        
        # Event log
        self._event_log: list[dict] = []
        
        # State
        self._is_initialized = False
        self._last_save_tick = 0
        
        # Register tick callback
        self.time_system.register_tick_callback(self._on_tick)
    
    def initialize(self, seed: Optional[str] = None, selected_bonuses: Optional[list] = None) -> bool:
        """
        Initialize the game engine and all systems.
        
        Args:
            seed: World generation seed (optional, random if None)
            selected_bonuses: List of bonus IDs from rebirth screen
            
        Returns:
            True if initialization successful
        """
        logger.info("Initializing Heavenly Flow engine...")
        logger.info(f"Selected bonuses: {selected_bonuses}")
        
        try:
            # Initialize database
            from data.database import Database
            self.database = Database()
            self.database.connect()
            self.database.initialize_schema()
            
            # Initialize world
            from world.generator import WorldGenerator
            generator = WorldGenerator(self.database, seed)
            self.world = generator.generate_world(engine=self)
            
            # Create player character AFTER world is generated
            from characters.player import Player
            self.player = self._create_player(selected_bonuses or [])
            
            logger.info(f"World generated: {self.world.name}")
            logger.info(f"Regions: {len(self.world.regions)}, Sects: {len(self.world.sects)}")
            logger.info(f"Player created: {self.player.name}, Stage: {self.player.cultivation.get_stage_name()}")
            
            self._is_initialized = True
            return True
            
        except Exception as e:
            logger.error(f"Initialization failed: {e}", exc_info=True)
            return False
    
    def _create_player(self, selected_bonuses: list) -> 'Player':
        """Create player character with selected bonuses."""
        from characters.player import Player
        
        # Generate player name (could be customized later)
        player_names = ["Wei Wuxian", "Lan Wangji", "Xie Lian", "Hua Cheng", "Shen Qingqiu"]
        import random
        name = random.choice(player_names)
        
        # Find starting region (use first region or random)
        starting_region_id = 1
        if self.world and self.world.regions:
            starting_region_id = self.world.regions[0].id
        
        # Create base player
        player = Player(
            name=name,
            region_id=starting_region_id,
            talent=50,  # Base talent for player
        )
        
        # Apply rebirth bonuses
        self._apply_player_bonuses(player, selected_bonuses)
        
        # Give starter items/techniques based on bonuses
        if 'ancient_memory' in selected_bonuses:
            player.add_technique({
                'name': 'Ancient Breathing Technique',
                'multiplier': 1.2,
                'tier': 1
            })
            logger.info(f"Player starts with technique: Ancient Breathing Technique")
        
        # Add starter item
        player.add_item({
            'name': 'Basic Spirit Stone',
            'type': 'currency',
            'value': 10
        })
        
        logger.info(f"Player '{player.name}' created with bonuses: {selected_bonuses}")
        return player
    
    def _apply_player_bonuses(self, player: 'Player', bonuses: list) -> None:
        """Apply selected rebirth bonuses to player."""
        BONUS_EFFECTS = {
            'heavenly_root': {'cultivation_speed': 0.2, 'breakthrough_chance': -0.1},
            'divine_body': {'hp_bonus': 0.3, 'defense_bonus': 0.15},
            'sword_heart': {'sword_damage': 0.25, 'sword_path_discount': True},
            'fortune_blessing': {'luck': 0.15, 'event_quality': 0.1},
            'ancient_memory': {'start_technique': True, 'exp_bonus': 0.1},
            'spirit_sight': {'qi_vision': True, 'treasure_find': 0.2},
        }
        
        for bonus_id in bonuses:
            if bonus_id in BONUS_EFFECTS:
                effects = BONUS_EFFECTS[bonus_id]
                logger.info(f"Applying bonus '{bonus_id}': {effects}")
                
                # Apply HP bonus
                if 'hp_bonus' in effects:
                    player.max_hp *= (1 + effects['hp_bonus'])
                    player.hp = player.max_hp
                
                # Apply talent bonus for heavenly_root
                if 'cultivation_speed' in effects:
                    # Store as a multiplier attribute
                    player.cultivation_speed_bonus = effects['cultivation_speed']
                
                # Mark sword path preference
                if 'sword_path_discount' in effects:
                    player.preferred_path = 'Sword'
                    player.cultivation.path = 'Sword'
                
                # Store luck
                if 'luck' in effects:
                    player.luck = 50 + int(effects['luck'] * 100)
                
                # Mark qi vision
                if 'qi_vision' in effects:
                    player.has_qi_vision = True
        
        # Log final player stats
        logger.info(f"Player final stats - HP: {player.max_hp}, Talent: {player.talent}, Path: {player.cultivation.path}")
    
    def _on_tick(self, tick: int) -> None:
        """Called when a tick is advanced."""
        # Process simulation layers based on tick intervals
        self._process_simulation(tick)
        
        # Auto-save every 100 ticks
        if tick % 100 == 0 and tick != self._last_save_tick:
            self._save_game()
            self._last_save_tick = tick
    
    def _process_simulation(self, tick: int) -> None:
        """
        Process simulation layers in order (DevRules 2.4, ARCHITECTURE_AND_PLAN.md).
        
        Order:
        1. Layer 4: Personal (every tick) - player cultivation
        2. Layer 3: Faction (every 10 ticks)
        3. Layer 2: Regional (every 100 ticks)
        4. Layer 1: Cosmological (every 1000 ticks)
        """
        from core.config import LAYER_INTERVALS
        
        # Layer 4: Personal - Player cultivates every tick
        if self.player and self.player.is_alive and tick % LAYER_INTERVALS['personal'] == 0:
            # Get Qi density from player's region
            qi_density = 5  # Default
            if self.world and self.world.regions:
                for region in self.world.regions:
                    if region.id == self.player.region_id:
                        qi_density = region.qi_density
                        break
            
            # Player auto-cultivates
            progress = self.player.cultivate(qi_density=qi_density)
            logger.debug(f"Tick {tick}: Player cultivated, gained {progress:.2f}% progress")
            
            # Generate random events for player (25% chance per tick)
            try:
                from systems.random_events import generate_random_event
                event = generate_random_event(
                    character_name=self.player.name,
                    character_stage=self.player.cultivation.stage,
                    character_talent=self.player.talent / 100.0,
                    character_luck=self.player.luck / 100.0,
                    current_tick=tick,
                    context={'region': self.player.region_id}
                )
                if event:
                    self.add_event(
                        event_type=event.event_type.value,
                        message=event.to_log_string().replace(f"[Tick {tick}] ", ""),
                        data=event.to_dict()
                    )
            except Exception as e:
                logger.debug(f"Event generation error: {e}")
            
            # Check if player is ready for breakthrough
            if self.player.cultivation.progress >= 100 and self.player.cultivation.sublevel >= 9:
                self.add_event(
                    event_type="breakthrough_ready",
                    message=f"✨ {self.player.name} is ready for breakthrough to {self.player.cultivation.get_next_stage_name()}!",
                    data={'stage': self.player.cultivation.get_stage_name(), 'sublevel': self.player.cultivation.sublevel, 'character_id': self.player.id}
                )
            elif self.player.cultivation.progress >= 100:
                # Only log once when reaching 100%
                if not hasattr(self, '_player_reached_max_progress') or self._player_reached_max_progress != tick:
                    self._player_reached_max_progress = tick
                    self.add_event(
                        event_type="cultivation",
                        message=f"{self.player.name} reached 100% progress at sublevel {self.player.cultivation.sublevel}. Reach max sublevel (9) for breakthrough.",
                        data={'progress': progress, 'character_id': self.player.id}
                    )
            # Log cultivation milestone every 100 ticks to avoid spam
            elif tick % 100 == 0:
                self.add_event(
                    event_type="cultivation",
                    message=f"🧘 {self.player.name} cultivated diligently. Progress: {self.player.cultivation.progress:.1f}%",
                    data={'progress': self.player.cultivation.progress, 'qi_density': qi_density, 'character_id': self.player.id}
                )
        
        # Layer 4: Personal - NPCs cultivate, move, interact
        if self.world and tick % LAYER_INTERVALS['personal'] == 0:
            npc_results = self.world.simulate_personal_layer(tick=tick, engine=self)
            # Log notable NPC events
            if npc_results and 'events' in npc_results:
                for event_data in npc_results.get('events', [])[:3]:  # Limit to 3 events per tick
                    self.add_event(**event_data)
        
        # Layer 3: Faction - sect decisions
        if self.world and tick % LAYER_INTERVALS['faction'] == 0:
            faction_results = self.world.simulate_faction_layer()
            if faction_results and 'events' in faction_results:
                for event_data in faction_results.get('events', [])[:2]:
                    self.add_event(**event_data)
        
        # Layer 2: Regional - wars, migrations
        if self.world and tick % LAYER_INTERVALS['regional'] == 0:
            regional_results = self.world.simulate_regional_layer()
            if regional_results and 'events' in regional_results:
                for event_data in regional_results.get('events', [])[:2]:
                    self.add_event(**event_data)
        
        # Layer 1: Cosmological - era shifts
        if self.world and tick % LAYER_INTERVALS['cosmological'] == 0:
            cosmo_results = self.world.simulate_cosmological_layer()
            if cosmo_results and 'events' in cosmo_results:
                for event_data in cosmo_results.get('events', []):
                    self.add_event(**event_data)
        
        # Debug log every 50 ticks
        if tick % 50 == 0 and tick > 0:
            if self.player:
                logger.info(f"Tick {tick}: Player stage={self.player.cultivation.get_stage_name()}, "
                           f"sublevel={self.player.cultivation.sublevel}, "
                           f"progress={self.player.cultivation.progress:.1f}%")
            else:
                logger.info(f"Tick {tick}: No player")
    
    def start(self, speed: TimeSpeed = TimeSpeed.X1) -> None:
        """Start the simulation."""
        if not self._is_initialized:
            logger.error("Engine not initialized")
            return
        
        self.time_system.resume(speed)
        logger.info(f"Simulation started at {speed.value}")
    
    def pause(self) -> None:
        """Pause the simulation."""
        self.time_system.pause()
        logger.info("Simulation paused")
    
    def set_speed(self, speed: TimeSpeed) -> None:
        """Set simulation speed."""
        self.time_system.set_speed(speed)
        logger.info(f"Speed set to {speed.value}")
    
    def update(self) -> int:
        """
        Update the engine. Call from main loop.
        
        Returns:
            Number of ticks processed this frame
        """
        if not self._is_initialized:
            return 0
        
        ticks_to_process = self.time_system.update()
        
        for _ in range(ticks_to_process):
            self.time_system.advance_tick()
        
        return ticks_to_process
    
    def add_event(self, event_type: str, message: str, data: Optional[dict] = None) -> None:
        """
        Add an event to the log.
        
        Args:
            event_type: Type of event (cultivation, combat, discovery, etc.)
            message: Human-readable message
            data: Additional structured data
        """
        event = {
            'tick': self.time_system.current_tick,
            'game_hours': self.time_system.game_hours,
            'type': event_type,
            'message': message,
            'data': data or {},
        }
        
        self._event_log.append(event)
        
        # Trim log if too long
        if len(self._event_log) > LOG_MAX_ENTRIES:
            self._event_log = self._event_log[-LOG_MAX_ENTRIES:]
        
        logger.debug(f"[{event['type']}] {message}")
    
    def get_events(self, limit: int = 50) -> list[dict]:
        """Get recent events."""
        return self._event_log[-limit:]
    
    def clear_events(self) -> None:
        """Clear event log."""
        self._event_log.clear()
    
    def _save_game(self) -> None:
        """Save game state to database."""
        if self.database:
            # TODO: Implement save logic
            logger.info("Game saved")
    
    def shutdown(self) -> None:
        """Shutdown the engine cleanly."""
        logger.info("Shutting down engine...")
        
        self.pause()
        
        if self.database:
            self.database.close()
        
        self._is_initialized = False
        logger.info("Engine shutdown complete")
    
    @property
    def is_running(self) -> bool:
        """Check if simulation is running."""
        return self._is_initialized and not self.time_system.is_paused
    
    @property
    def current_tick(self) -> int:
        """Get current tick number."""
        return self.time_system.current_tick
    
    @property
    def game_time(self) -> dict:
        """Get current game time info."""
        return self.time_system.get_day_info()
