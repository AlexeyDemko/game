"""
Global constants and configuration for Heavenly Flow.
Based on GDD.md and DevelopmentRules.md
"""

# Game version
VERSION = "0.1.0-dev"

# Tick system
TICK_DURATION_SECONDS = 1.0  # Real seconds per game tick at 1x speed
OFFLINE_PROGRESS_CAP_HOURS = 8  # Maximum offline progress (GDD 2.4, DevRules 2.3)

# Time speeds
TIME_SPEEDS = {
    'paused': 0,
    'x1': 1,
    'x2': 2,
    'x4': 4,
    'x8': 8,
}

# World generation defaults (MVP scope: GDD 21.2)
DEFAULT_WORLD_REGIONS = 5
DEFAULT_WORLD_SECTS = 3
DEFAULT_WORLD_NPCS = 50

# Cultivation stages (MVP: stages 1-5, GDD 6.2, 21.2)
CULTIVATION_STAGES = [
    "Body Refinement",      # Stage 1
    "Qi Condensation",      # Stage 2
    "Foundation Building",  # Stage 3
    "Golden Core",          # Stage 4
    "Soul Formation",       # Stage 5
    # Stages 6-10 are post-MVP
]

CULTIVATION_SUBLEVELS = 9  # Each stage has 1-9 sublevels (GDD 6.2)
# Backward-compatible alias for older modules/saves.
CULTIVATION_SUBLLEVELS = CULTIVATION_SUBLEVELS

# Cultivation paths (MVP: 3 paths, GDD 6.5, 21.2)
CULTIVATION_PATHS = [
    "Sword",
    "Body",
    "Soul",
]

# Layer simulation intervals (in ticks, GDD 3.2, DevRules 2.4)
LAYER_INTERVALS = {
    'personal': 1,      # Every tick
    'faction': 10,      # Every 10 hours
    'regional': 100,    # Every 100 hours
    'cosmological': 1000,  # Every 1000 hours
}

# Database
DATABASE_NAME = "heavenly_flow.db"
DATABASE_PATH = "data/heavenly_flow.db"

# NPC simulation limits (DevRules performance)
MAX_ACTIVE_NPCS = 100
MAX_TRACKED_NPCS = 5  # Player can track up to 5 NPCs (GDD 21.2)

# Rebirth system
DAO_POINTS_BASE = 100  # Base points per rebirth

# Logging
LOG_MAX_ENTRIES = 500  # Maximum event log entries to keep

# Sect configuration
SECT_MEMBER_UPKEEP = 10  # Spirit stones per member per tick


class Config:
    """Configuration class for easy access"""
    
    TICK_DURATION_SECONDS = 1.0
    OFFLINE_PROGRESS_CAP_HOURS = 8
    DEFAULT_WORLD_REGIONS = 5
    DEFAULT_WORLD_SECTS = 3
    DEFAULT_WORLD_NPCS = 50
    CULTIVATION_SUBLEVELS = CULTIVATION_SUBLEVELS
    CULTIVATION_SUBLLEVELS = CULTIVATION_SUBLEVELS
    SECT_MEMBER_UPKEEP = 10
    MAX_ACTIVE_NPCS = 100
    MAX_TRACKED_NPCS = 5
    DAO_POINTS_BASE = 100
    LOG_MAX_ENTRIES = 500
