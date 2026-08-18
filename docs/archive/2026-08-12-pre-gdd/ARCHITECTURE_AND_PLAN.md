# Heavenly Flow — Project Architecture & Development Plan

## Project Structure

```
heavenly_flow/
├── main.py                 # Entry point, application bootstrap
├── core/                   # Core engine (tick system, game loop)
│   ├── __init__.py
│   ├── engine.py           # Main game engine, tick manager
│   ├── time_system.py      # Time control (pause, speed ×1/×2/×4/×8)
│   └── config.py           # Global constants, settings
│
├── data/                   # Data layer (SQLite)
│   ├── __init__.py
│   ├── database.py         # DB connection, migrations
│   ├── models.py           # SQLAlchemy-style model definitions
│   └── repositories.py     # Data access layer
│
├── world/                  # World simulation
│   ├── __init__.py
│   ├── generator.py        # Procedural world generation
│   ├── regions.py          # Region model and logic
│   ├── factions.py         # Sects/factions system
│   └── simulation.py       # Layered simulation (4 layers)
│
├── characters/             # Character system
│   ├── __init__.py
│   ├── character.py        # Base character class (player + NPC)
│   ├── cultivation.py      # Cultivation stages, breakthroughs
│   ├── paths.py            # Cultivation paths (Sword, Body, Soul, etc.)
│   └── npc_ai.py           # NPC decision-making AI
│
├── systems/                # Game systems
│   ├── __init__.py
│   ├── events.py           # Event generation and handling
│   ├── relationships.py    # NPC relationships (ally/enemy/neutral)
│   ├── items.py            # Items, pills, artifacts, techniques
│   ├── legacy.py           # Legacy/inheritance system
│   └── rebirth.py          # Rebirth mechanics, Dao Points
│
├── ui/                     # PySide6 UI
│   ├── __init__.py
│   ├── main_window.py      # Main application window
│   ├── widgets/            # Reusable UI components
│   │   ├── __init__.py
│   │   ├── event_log.py    # Event log panel
│   │   ├── character_panel.py  # Character status
│   │   ├── world_view.py   # World/region view
│   │   └── time_controls.py # Speed/pause controls
│   └── styles/             # QSS stylesheets
│
├── utils/                  # Utilities
│   ├── __init__.py
│   ├── random_gen.py       # Seeded RNG, name generators
│   └── helpers.py          # Common utilities
│
├── docs/                   # Documentation
│   ├── GDD.md              # Game Design Document
│   └── DevelopmentRules.md # Development guidelines
│
├── tests/                  # Unit and integration tests
│   ├── __init__.py
│   └── ...
│
└── resources/              # Static assets (if any)
    └── ...
```

---

## Development Plan: 4 Iterations to MVP

### **Iteration 1: Core Engine & Data Foundation**
**Goal:** Running tick-based simulation with SQLite backend, no UI yet

**Deliverables:**
- [ ] Project structure initialized
- [ ] SQLite database with migrations
- [ ] Core tick engine (pause, resume, speed control)
- [ ] Basic data models: World, Region, Character
- [ ] Command-line test harness to run ticks
- [ ] Seeded random generation system

**Success Criteria:**
- Can start simulation from CLI
- Ticks advance correctly at different speeds
- World state persists in SQLite
- Can generate a basic world (3 regions, seed-based)

**Files to create:**
- `main.py`, `core/engine.py`, `core/time_system.py`, `core/config.py`
- `data/database.py`, `data/models.py`, `data/repositories.py`
- `world/generator.py`, `world/regions.py`
- `utils/random_gen.py`

---

### **Iteration 2: Cultivation System & Basic NPCs**
**Goal:** Functional cultivation mechanics, NPCs that cultivate autonomously

**Deliverables:**
- [ ] Cultivation stages (1-5 for MVP: Body Refinement → Soul Formation)
- [ ] Breakthrough mechanics with success/failure
- [ ] 3 cultivation paths (Sword, Body, Soul for MVP)
- [ ] NPC AI: auto-cultivate, make basic decisions
- [ ] Player character with manual cultivation control
- [ ] Simple event system (cultivation events, breakthrough events)

**Success Criteria:**
- Player can cultivate and breakthrough
- NPCs cultivate on their own each tick
- Can track cultivation progress in logs
- Breakthrough has meaningful risk/reward

**Files to create:**
- `characters/character.py`, `characters/cultivation.py`, `characters/paths.py`
- `characters/npc_ai.py`
- `systems/events.py`

---

### **Iteration 3: World Simulation & Sects**
**Goal:** Living world with sects, conflicts, and relationships

**Deliverables:**
- [ ] Sect system: create, join, leave
- [ ] Faction simulation layer (ticks every 10 hours)
- [ ] Relationships: ally/enemy/neutral tracking
- [ ] Regional simulation layer (ticks every 100 hours)
- [ ] Conflict generation: sect wars, resource disputes
- [ ] Legacy/inheritance system (basic)
- [ ] Event log with filtering

**Success Criteria:**
- Can join a sect as player
- Sects grow/decline based on simulation
- Conflicts arise naturally between sects
- Can see event history in structured log
- NPCs form relationships over time

**Files to create:**
- `world/factions.py`, `world/simulation.py`
- `systems/relationships.py`, `systems/legacy.py`
- Expand `systems/events.py`

---

### **Iteration 4: UI & Rebirth — MVP Complete**
**Goal:** Full PySide6 interface, rebirth system, playable MVP

**Deliverables:**
- [ ] Main window with panels:
  - Character status panel
  - Event log panel
  - World/region view
  - Time controls (pause, ×1, ×2, ×4, ×8)
- [ ] Rebirth system with Dao Points meta-progression
- [ ] Offline progress (cap at 8 hours)
- [ ] NPC tracking system (track up to 5 NPCs)
- [ ] Save/load game state
- [ ] Basic styling and UX polish

**Success Criteria (MVP Ready):**
- ✅ Launch the game with GUI
- ✅ Observe world for 30 minutes without boredom
- ✅ Develop character to stage 3 (Foundation Establishment)
- ✅ Join a sect
- ✅ Experience 1 rebirth with Dao Points carryover
- ✅ Find 1 legacy
- ✅ Track 1 NPC and see their story unfold
- ✅ Feel that the world lives independently

**Files to create:**
- `ui/main_window.py`, `ui/widgets/*.py`
- `systems/rebirth.py`
- `core/save_load.py` (or integrate into data layer)

---

## Post-MVP Backlog (Future Iterations)
- Immortal World and Dao World transitions
- Full perk system and path synergies
- Pets and spiritual beasts
- Formation system
- Alchemy crafting
- Parallel worlds
- Full chronicle/historical record
- Extended technique generation
- More cultivation paths (Demon, Summoning, Dao, etc.)
- Advanced NPC stories (fated NPCs)

---

## Technical Notes

### Database Schema (Key Tables)
- `world_settings` — seed, qi density, aggressiveness, era
- `regions` — id, name, type, qi_density, element, resources, controller_id
- `sects` — id, name, philosophy, speciality, leader_id, region_id
- `characters` — id, name, stage, path, talent, sect_id, region_id, is_player
- `cultivation_progress` — character_id, stage, sublevel, progress_percent
- `relationships` — char_a_id, char_b_id, type, value
- `events` — id, timestamp, type, data_json, participants
- `items` — id, owner_id, type, name, rarity, data_json
- `dao_points` — total_earned, total_spent, bonuses

### Tick Processing Order
1. Process player commands (queued actions)
2. Layer 4: Personal (all characters cultivate, move, interact)
3. Layer 3: Faction (every 10 ticks — sect decisions)
4. Layer 2: Regional (every 100 ticks — wars, migrations)
5. Layer 1: Cosmological (every 1000 ticks — era shifts)
6. Generate events from tick results
7. Update UI (if not paused)
8. Save state (periodic autosave)

### Performance Considerations
- Batch process NPCs (don't iterate one-by-one if possible)
- Use SQL queries for bulk operations
- Lazy-load detailed NPC data only for tracked characters
- Cap active simulation to 50-100 NPCs; others use simplified rules
