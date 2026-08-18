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
HEAVENLY_EYE_INITIAL_MIN_TICKS = 240   # 10 game days
HEAVENLY_EYE_INITIAL_MAX_TICKS = 480   # 20 game days
HEAVENLY_EYE_COOLDOWN_MIN_TICKS = 720   # 30 game days
HEAVENLY_EYE_COOLDOWN_MAX_TICKS = 2160  # 90 game days

# Player/NPC encounters. Known NPCs are discovered through actual meetings.
PLAYER_NPC_ENCOUNTER_CHANCE_PER_TICK = 0.022
PLAYER_NPC_ENCOUNTER_COOLDOWN_TICKS = 18


# Iteration 2 — pacing / build systems
# Player-facing root events are intentionally scarcer than NPC/private life events.
PLAYER_EVENT_FREQUENCY_MULTIPLIER = 0.40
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
# M3 stance: opener + three core actions + reaction + movement.
ACTIVE_TECHNIQUE_SLOTS = 6

# Combat pacing. NPCs should fight sometimes, not every few hours.
NPC_AMBIENT_COMBAT_CHANCE = 0.010
BEAST_LOOT_CHANCE = 0.28
CULTIVATOR_LETHALITY_CHANCE = 0.24
NPC_BEAST_LETHALITY_CHANCE = 0.22
NPC_TRAVEL_CHRONICLE_COOLDOWN_TICKS = 36
NPC_MENTOR_LEAD_COOLDOWN_TICKS = 72
NPC_CHRONICLE_VISIBLE_EVENTS = 80

# Iteration 3 — life cycle / world continuity
# One in-world year is intentionally shorter than 365 simulated days: this lets
# lifespan and rebirth exist inside a playable campaign without making a life
# end after dozens of real-world hours.
GAME_HOURS_PER_YEAR = 720  # 30 simulated days
LIFESPAN_BY_STAGE = {1: 82, 2: 120, 3: 180, 4: 280, 5: 460}
PLAYER_COMBAT_LETHALITY_CHANCE = 0.18
PLAYER_BEAST_LETHALITY_CHANCE = 0.12

# Keep the world alive across generations. Dead NPC objects remain in history;
# these values only control how many living cultivators the world replenishes.
NPC_TARGET_LIVING_POPULATION = 15
NPC_MIN_LIVING_POPULATION = 10
NPC_REPLENISH_INTERVAL_TICKS = 48
NPC_REPLENISH_BATCH = 2

# Player activity / travel.
PLAYER_EXPLORE_TRAVEL_CHANCE = 0.16
PLAYER_EXPLORE_EVENT_BONUS = 1.35
PLAYER_REST_HEAL_FRACTION = 0.035

# Longer, more legible combat.
# Stabilization pass after Iteration 3. Combat is intentionally slower and
# easier to read: techniques should have time to cycle, defenses/statuses should
# matter, and an even duel should usually last well beyond three turns.
COMBAT_DAMAGE_MULTIPLIER = 0.45
COMBAT_CHARACTER_HP_MULTIPLIER = 1.35
COMBAT_BODY_HP_SCALING = 2.4
COMBAT_BEAST_HP_MULTIPLIER = 1.45
COMBAT_FLEE_HP_THRESHOLD = 0.08
COMBAT_DEFEND_HP_THRESHOLD = 0.20
COMBAT_MAX_TURNS = 80
BATTLE_HISTORY_LIMIT = 60
PLAYER_BATTLE_HISTORY_LIMIT = 30

# Rebirth: the world advances while the soul is between incarnations.
REBIRTH_WORLD_SKIP_MIN_YEARS = 6
REBIRTH_WORLD_SKIP_MAX_YEARS = 12

# World-map incidents remain visible for several days.
WORLD_INCIDENT_TTL_TICKS = 120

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
    GAME_HOURS_PER_YEAR = GAME_HOURS_PER_YEAR
    PLAYER_COMBAT_LETHALITY_CHANCE = PLAYER_COMBAT_LETHALITY_CHANCE
    PLAYER_BEAST_LETHALITY_CHANCE = PLAYER_BEAST_LETHALITY_CHANCE
    NPC_TARGET_LIVING_POPULATION = NPC_TARGET_LIVING_POPULATION
    NPC_MIN_LIVING_POPULATION = NPC_MIN_LIVING_POPULATION
    PLAYER_EXPLORE_TRAVEL_CHANCE = PLAYER_EXPLORE_TRAVEL_CHANCE
    PLAYER_EXPLORE_EVENT_BONUS = PLAYER_EXPLORE_EVENT_BONUS
    PLAYER_REST_HEAL_FRACTION = PLAYER_REST_HEAL_FRACTION
    COMBAT_DAMAGE_MULTIPLIER = COMBAT_DAMAGE_MULTIPLIER
    COMBAT_CHARACTER_HP_MULTIPLIER = COMBAT_CHARACTER_HP_MULTIPLIER
    COMBAT_BODY_HP_SCALING = COMBAT_BODY_HP_SCALING
    COMBAT_BEAST_HP_MULTIPLIER = COMBAT_BEAST_HP_MULTIPLIER
    COMBAT_FLEE_HP_THRESHOLD = COMBAT_FLEE_HP_THRESHOLD
    COMBAT_DEFEND_HP_THRESHOLD = COMBAT_DEFEND_HP_THRESHOLD
    COMBAT_MAX_TURNS = COMBAT_MAX_TURNS
    BATTLE_HISTORY_LIMIT = BATTLE_HISTORY_LIMIT
    PLAYER_BATTLE_HISTORY_LIMIT = PLAYER_BATTLE_HISTORY_LIMIT
    REBIRTH_WORLD_SKIP_MIN_YEARS = REBIRTH_WORLD_SKIP_MIN_YEARS
    REBIRTH_WORLD_SKIP_MAX_YEARS = REBIRTH_WORLD_SKIP_MAX_YEARS
    WORLD_INCIDENT_TTL_TICKS = WORLD_INCIDENT_TTL_TICKS
