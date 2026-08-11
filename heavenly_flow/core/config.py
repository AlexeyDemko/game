"""
Global constants and configuration for Heavenly Flow.
Based on GDD.md and DevelopmentRules.md
"""

# Game version
VERSION = "0.1.0-dev"

# Tick system
TICK_DURATION_SECONDS = 1.0  # Real seconds per game tick at 1x speed
OFFLINE_PROGRESS_CAP_HOURS = 8  # Maximum offline progress (GDD 2.4, DevRules 2.3)

# Cultivation pacing. One tick is one game hour. The old value was effectively
# ~1% per hour, which made a sublevel finish in roughly a minute at x1.
# This rate makes ordinary cultivation a long-term background process while
# insights, pills and setbacks remain emotionally meaningful.
BASE_CULTIVATION_PROGRESS_PER_TICK = 0.055
CULTIVATION_FLOW_MIN = 0.76
CULTIVATION_FLOW_MAX = 1.24

# Heavenly Eye (GDD 15): it is an omen, not a button that can be spammed.
# The exact next opening is intentionally hidden from the player.
HEAVENLY_EYE_INITIAL_MIN_TICKS = 36
HEAVENLY_EYE_INITIAL_MAX_TICKS = 72
HEAVENLY_EYE_COOLDOWN_MIN_TICKS = 72   # 3 game days
HEAVENLY_EYE_COOLDOWN_MAX_TICKS = 168  # 7 game days

# Player/NPC encounters. Known NPCs are discovered through actual meetings.
PLAYER_NPC_ENCOUNTER_CHANCE_PER_TICK = 0.022
PLAYER_NPC_ENCOUNTER_COOLDOWN_TICKS = 18


# Iteration 2 — pacing / build systems
# Player-facing root events are intentionally scarcer than NPC/private life events.
PLAYER_EVENT_FREQUENCY_MULTIPLIER = 0.50
NPC_EVENT_FREQUENCY_MULTIPLIER = 1.00
PLAYER_EVENT_COOLDOWN_MULTIPLIER = 1.55
NPC_EVENT_COOLDOWN_MULTIPLIER = 1.00

# Chains are consequences, not a second event spam source.
EVENT_CHAIN_MIN_DELAY_TICKS = 12
EVENT_CHAIN_MAX_DELAY_TICKS = 30
EVENT_CHAIN_MAX_ACTIVE = 2
EVENT_CHAIN_MAX_DEPTH = 4

# Readability / inventory / techniques.
CHRONICLE_VISIBLE_EVENTS = 50
PLAYER_INVENTORY_SLOTS = 100
ACTIVE_TECHNIQUE_SLOTS = 3

# Combat pacing. NPCs should fight sometimes, not every few hours.
NPC_AMBIENT_COMBAT_CHANCE = 0.010
BEAST_LOOT_CHANCE = 0.28
CULTIVATOR_LETHALITY_CHANCE = 0.24
NPC_BEAST_LETHALITY_CHANCE = 0.22
NPC_TRAVEL_CHRONICLE_COOLDOWN_TICKS = 36
NPC_MENTOR_LEAD_COOLDOWN_TICKS = 72
NPC_CHRONICLE_VISIBLE_EVENTS = 80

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
    BASE_CULTIVATION_PROGRESS_PER_TICK = BASE_CULTIVATION_PROGRESS_PER_TICK
    CULTIVATION_FLOW_MIN = CULTIVATION_FLOW_MIN
    CULTIVATION_FLOW_MAX = CULTIVATION_FLOW_MAX
    HEAVENLY_EYE_INITIAL_MIN_TICKS = HEAVENLY_EYE_INITIAL_MIN_TICKS
    HEAVENLY_EYE_INITIAL_MAX_TICKS = HEAVENLY_EYE_INITIAL_MAX_TICKS
    HEAVENLY_EYE_COOLDOWN_MIN_TICKS = HEAVENLY_EYE_COOLDOWN_MIN_TICKS
    HEAVENLY_EYE_COOLDOWN_MAX_TICKS = HEAVENLY_EYE_COOLDOWN_MAX_TICKS
    PLAYER_EVENT_FREQUENCY_MULTIPLIER = PLAYER_EVENT_FREQUENCY_MULTIPLIER
    NPC_EVENT_FREQUENCY_MULTIPLIER = NPC_EVENT_FREQUENCY_MULTIPLIER
    PLAYER_EVENT_COOLDOWN_MULTIPLIER = PLAYER_EVENT_COOLDOWN_MULTIPLIER
    NPC_EVENT_COOLDOWN_MULTIPLIER = NPC_EVENT_COOLDOWN_MULTIPLIER
    EVENT_CHAIN_MIN_DELAY_TICKS = EVENT_CHAIN_MIN_DELAY_TICKS
    EVENT_CHAIN_MAX_DELAY_TICKS = EVENT_CHAIN_MAX_DELAY_TICKS
    EVENT_CHAIN_MAX_ACTIVE = EVENT_CHAIN_MAX_ACTIVE
    EVENT_CHAIN_MAX_DEPTH = EVENT_CHAIN_MAX_DEPTH
    CHRONICLE_VISIBLE_EVENTS = CHRONICLE_VISIBLE_EVENTS
    PLAYER_INVENTORY_SLOTS = PLAYER_INVENTORY_SLOTS
    ACTIVE_TECHNIQUE_SLOTS = ACTIVE_TECHNIQUE_SLOTS
    NPC_BEAST_LETHALITY_CHANCE = NPC_BEAST_LETHALITY_CHANCE
    NPC_TRAVEL_CHRONICLE_COOLDOWN_TICKS = NPC_TRAVEL_CHRONICLE_COOLDOWN_TICKS
    NPC_MENTOR_LEAD_COOLDOWN_TICKS = NPC_MENTOR_LEAD_COOLDOWN_TICKS
    NPC_CHRONICLE_VISIBLE_EVENTS = NPC_CHRONICLE_VISIBLE_EVENTS
