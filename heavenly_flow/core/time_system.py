"""
Time system for Heavenly Flow.
Controls game speed, pause, and tick progression.
Based on GDD 2.3 and DevelopmentRules 2.3
"""

from enum import Enum
from typing import Callable, Optional
import time


class TimeSpeed(Enum):
    """Game time speed settings."""
    PAUSED = 'paused'
    X1 = 'x1'
    X2 = 'x2'
    X4 = 'x4'
    X8 = 'x8'


class TimeSystem:
    """
    Manages game time flow.
    
    Features:
    - Pause/resume simulation
    - Speed control (×1, ×2, ×4, ×8)
    - Tick tracking
    - Offline progress calculation
    """
    
    def __init__(self):
        self._speed = TimeSpeed.PAUSED
        self._current_tick = 0
        self._game_hours = 0
        self._last_real_time = 0.0
        self._tick_callbacks: list[Callable[[int], None]] = []
        self._is_running = False
        self._accumulated_time = 0.0  # Accumulate fractional time between updates
        
    @property
    def current_tick(self) -> int:
        """Get current tick number."""
        return self._current_tick
    
    @property
    def game_hours(self) -> int:
        """Get total game hours elapsed."""
        return self._game_hours
    
    @property
    def speed(self) -> TimeSpeed:
        """Get current time speed."""
        return self._speed
    
    @property
    def is_paused(self) -> bool:
        """Check if simulation is paused."""
        return self._speed == TimeSpeed.PAUSED
    
    def set_speed(self, speed: TimeSpeed) -> None:
        """Set time speed without accumulating real time spent while paused."""
        previous_speed = self._speed
        self._speed = speed

        if speed == TimeSpeed.PAUSED:
            # Freeze the real-time reference at the moment of pausing.
            self._last_real_time = time.time()
            return

        if not self._is_running:
            self._is_running = True

        # Resuming from pause must reset the clock or the next update would
        # incorrectly convert the entire paused duration into game ticks.
        if previous_speed == TimeSpeed.PAUSED:
            self._last_real_time = time.time()

    def pause(self) -> None:
        """Pause the simulation immediately."""
        self.set_speed(TimeSpeed.PAUSED)

    def resume(self, speed: TimeSpeed = TimeSpeed.X1) -> None:
        """Resume simulation at the requested speed."""
        if speed == TimeSpeed.PAUSED:
            speed = TimeSpeed.X1
        self.set_speed(speed)

    def register_tick_callback(self, callback: Callable[[int], None]) -> None:
        """Register a function to be called on each tick."""
        self._tick_callbacks.append(callback)
    
    def unregister_tick_callback(self, callback: Callable[[int], None]) -> None:
        """Remove a tick callback."""
        if callback in self._tick_callbacks:
            self._tick_callbacks.remove(callback)
    
    def update(self) -> Optional[int]:
        """
        Update time system. Returns number of ticks to process.
        
        Should be called from main loop. Returns 0 if paused,
        or number of ticks that should be processed this frame.
        """
        if self._speed == TimeSpeed.PAUSED:
            return 0
        
        if not self._is_running:
            self._is_running = True
            self._last_real_time = time.time()
            return 0
        
        current_real_time = time.time()
        elapsed = current_real_time - self._last_real_time
        self._last_real_time = current_real_time
        
        # Calculate ticks based on speed
        # At x1: 1 tick per second (TICK_DURATION_SECONDS)
        from core.config import TICK_DURATION_SECONDS
        
        # Map speed enum to numeric multiplier
        speed_multipliers = {
            TimeSpeed.PAUSED: 0,
            TimeSpeed.X1: 1,
            TimeSpeed.X2: 2,
            TimeSpeed.X4: 4,
            TimeSpeed.X8: 8,
        }
        speed_multiplier = speed_multipliers[self._speed]
        
        # Accumulate elapsed time and calculate ticks
        self._accumulated_time += elapsed * speed_multiplier
        ticks_to_process = int(self._accumulated_time / TICK_DURATION_SECONDS)
        self._accumulated_time -= ticks_to_process * TICK_DURATION_SECONDS
        
        return max(0, ticks_to_process)
    
    def advance_tick(self) -> None:
        """
        Advance simulation by one tick.
        Called after processing tick logic.
        """
        self._current_tick += 1
        self._game_hours += 1  # 1 tick = 1 game hour (GDD 3.5)
        
        # Notify callbacks
        for callback in self._tick_callbacks:
            try:
                callback(self._current_tick)
            except Exception as e:
                print(f"Tick callback error: {e}")
    
    def calculate_offline_progress(self, offline_seconds: float) -> int:
        """
        Calculate offline progress in ticks.
        Capped at OFFLINE_PROGRESS_CAP_HOURS (GDD 2.4).
        """
        from core.config import OFFLINE_PROGRESS_CAP_HOURS
        
        max_offline_ticks = OFFLINE_PROGRESS_CAP_HOURS * 3600  # hours to seconds at 1 tick/sec
        offline_ticks = int(offline_seconds)
        
        return min(offline_ticks, max_offline_ticks)
    
    def get_day_info(self) -> dict:
        """Get current day/time information."""
        total_hours = self._game_hours
        days = total_hours // 24
        hours = total_hours % 24
        
        return {
            'day': days,
            'hour': hours,
            'total_hours': total_hours,
            'total_ticks': self._current_tick,
        }
