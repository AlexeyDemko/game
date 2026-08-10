"""
Main entry point for Heavenly Flow.
GUI application with PySide6.
"""

import sys
import logging
from pathlib import Path

# Make imports deterministic on Windows/Linux when main.py is launched directly.
PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QTimer

from core.engine import GameEngine
from core.time_system import TimeSpeed
from ui.main_window import MainWindow
from ui.rebirth_screen import RebirthDialog


def setup_logging():
    """Configure logging."""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler(sys.stdout)
        ]
    )


def main():
    """Main entry point with GUI."""
    setup_logging()

    # Create Qt application
    app = QApplication(sys.argv)
    app.setStyle('Fusion')  # Modern cross-platform style

    # Initialize game engine
    engine = GameEngine()

    # Show rebirth dialog first
    rebirth_dialog = RebirthDialog(is_first_time=True)
    if rebirth_dialog.exec() != RebirthDialog.Accepted:
        sys.exit(0)

    # Get selected bonuses
    selected_bonuses = rebirth_dialog.get_selected_bonuses()
    logging.info(f"Player selected bonuses: {selected_bonuses}")

    # Initialize engine with optional seed and bonuses
    seed = None  # Could get from UI later
    if not engine.initialize(seed, selected_bonuses):
        logging.error("Failed to initialize engine!")
        sys.exit(1)

    logging.info(f"Engine initialized with seed: {engine.world.seed}")

    # Create main window
    window = MainWindow(engine)

    # Connect time speed signals
    def on_speed_changed(speed_str: str):
        """Handle time speed change."""
        speed_map = {
            'paused': TimeSpeed.PAUSED,
            'x1': TimeSpeed.X1,
            'x2': TimeSpeed.X2,
            'x4': TimeSpeed.X4,
            'x8': TimeSpeed.X8,
        }
        engine.set_speed(speed_map.get(speed_str, TimeSpeed.X1))

    window.time_speed_changed.connect(on_speed_changed)

    # Start engine (ticks will flow when speed is not paused)
    engine.start(TimeSpeed.X1)

    # Start engine update timer
    update_timer = QTimer()
    def update_engine():
        """Update game engine."""
        engine.update()

    update_timer.timeout.connect(update_engine)
    update_timer.start(50)  # Poll engine at 20 FPS; TimeSystem still controls tick rate.
    
    # Show window
    window.show()
    
    # Run application
    sys.exit(app.exec())


if __name__ == '__main__':
    main()
