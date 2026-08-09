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
    
    def initialize(self, seed: Optional[str] = None) -> bool:
        """
        Initialize the game engine and all systems.
        
        Args:
            seed: World generation seed (optional, random if None)
            
        Returns:
            True if initialization successful
        """
        logger.info("Initializing Heavenly Flow engine...")
        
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
            
            logger.info(f"World generated: {self.world.name}")
            logger.info(f"Regions: {len(self.world.regions)}, Sects: {len(self.world.sects)}")
            
            self._is_initialized = True
            return True
            
        except Exception as e:
            logger.error(f"Initialization failed: {e}")
            return False
    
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
        1. Layer 4: Personal (every tick)
        2. Layer 3: Faction (every 10 ticks)
        3. Layer 2: Regional (every 100 ticks)
        4. Layer 1: Cosmological (every 1000 ticks)
        """
        from core.config import LAYER_INTERVALS
        
        # Layer 4: Personal - NPCs cultivate, move, interact
        if self.world and tick % LAYER_INTERVALS['personal'] == 0:
            self.world.simulate_personal_layer()
        
        # Layer 3: Faction - sect decisions
        if self.world and tick % LAYER_INTERVALS['faction'] == 0:
            self.world.simulate_faction_layer()
        
        # Layer 2: Regional - wars, migrations
        if self.world and tick % LAYER_INTERVALS['regional'] == 0:
            self.world.simulate_regional_layer()
        
        # Layer 1: Cosmological - era shifts
        if self.world and tick % LAYER_INTERVALS['cosmological'] == 0:
            self.world.simulate_cosmological_layer()
    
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
