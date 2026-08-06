"""
Main entry point for Heavenly Flow.
CLI test harness for Iteration 1.
"""

import sys
import logging
import time

# Add project root to path
sys.path.insert(0, '/workspace/heavenly_flow')

from core.engine import GameEngine
from core.time_system import TimeSpeed


def setup_logging():
    """Configure logging."""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler(sys.stdout)
        ]
    )


def print_status(engine: GameEngine):
    """Print current game status."""
    game_time = engine.game_time
    print(f"\n=== Tick {engine.current_tick} | Day {game_time['day']} Hour {game_time['hour']} ===")
    
    if engine.world:
        print(f"World: {engine.world.name} ({engine.world.era})")
        print(f"Regions: {len(engine.world.regions)}")
        for region in engine.world.regions:
            controller = f"controlled by sect #{region.controller_id}" if region.controller_id else "uncontrolled"
            print(f"  - {region.name} ({region.type}, Qi: {region.qi_density}/10, {controller})")
        
        print(f"Sects: {len(engine.world.sects)}")
        for sect in engine.world.sects:
            print(f"  - {sect['name']} ({sect['philosophy']}, {sect['character']})")
    
    events = engine.get_events(5)
    if events:
        print("\nRecent Events:")
        for event in events:
            print(f"  [{event['type']}] {event['message']}")


def run_cli_simulation():
    """Run CLI test simulation."""
    print("=" * 60)
    print("HEAVENLY FLOW - Iteration 1 CLI Test")
    print("=" * 60)
    
    # Optional seed input
    seed = input("\nEnter world seed (or press Enter for random): ").strip()
    if not seed:
        seed = None
    
    # Initialize engine
    print("\nInitializing engine...")
    engine = GameEngine()
    
    if not engine.initialize(seed):
        print("Failed to initialize engine!")
        return False
    
    print(f"\n✓ Engine initialized successfully")
    print(f"✓ World generated with seed: {engine.world.seed}")
    
    # Print initial status
    print_status(engine)
    
    # Run simulation loop
    print("\n" + "=" * 60)
    print("Starting simulation (press Ctrl+C to stop)")
    print("Commands: [p]ause, [r]esume, [s]peed, [q]uit")
    print("=" * 60)
    
    running = True
    speed = TimeSpeed.X1
    
    try:
        while running:
            # Process ticks
            ticks_processed = engine.update()
            
            # Print status every 20 ticks
            if engine.current_tick > 0 and engine.current_tick % 20 == 0:
                print_status(engine)
            
            # Small delay for readability
            time.sleep(0.1)
            
    except KeyboardInterrupt:
        print("\n\nSimulation interrupted by user")
    
    # Final status
    print("\n" + "=" * 60)
    print("Final Status:")
    print_status(engine)
    
    # Shutdown
    engine.shutdown()
    print("\n✓ Engine shutdown complete")
    
    return True


def main():
    """Main entry point."""
    setup_logging()
    
    try:
        success = run_cli_simulation()
        sys.exit(0 if success else 1)
    except Exception as e:
        logging.exception(f"Fatal error: {e}")
        sys.exit(1)


if __name__ == '__main__':
    main()
