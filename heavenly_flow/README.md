# Heavenly Flow

**Idle Xianxia World Simulator**

A procedural cultivation world simulator where every world is unique and every story is real. You don't play through a script—you live in a world without a scenarist.

## Project Status: Iteration 1 (Core Engine) ✅

### Completed Features (Iteration 1)
- ✅ Tick-based simulation engine
- ✅ Time control (pause, ×1, ×2, ×4, ×8 speeds)
- ✅ SQLite database with full schema
- ✅ Procedural world generation (regions, sects)
- ✅ Seeded RNG for reproducible worlds
- ✅ Layered simulation architecture (4 layers)
- ✅ CLI test harness

### How to Run

```bash
cd heavenly_flow
python main.py
```

Enter a seed when prompted (or press Enter for random), then watch the world simulate!

## Project Structure

```
heavenly_flow/
├── main.py                 # Entry point (CLI test)
├── core/                   # Core engine
│   ├── engine.py           # Main game engine
│   ├── time_system.py      # Time control
│   └── config.py           # Configuration
├── data/                   # Data layer
│   └── database.py         # SQLite management
├── world/                  # World simulation
│   ├── generator.py        # Procedural generation
│   └── regions.py          # Region model
├── utils/                  # Utilities
│   └── random_gen.py       # Seeded RNG, name generators
├── docs/                   # Documentation
│   ├── GDD.md              # Game Design Document
│   └── DevelopmentRules.md # Development guidelines
└── tests/                  # Tests (coming soon)
```

## Architecture

Based on **GDD.md** and **DevelopmentRules.md**:

### Tick-Based Simulation (GDD 2.3, 3.5)
- 1 tick = 1 hour of game time
- Player can pause, speed up (×1, ×2, ×4, ×8), or slow down
- Offline progress capped at 8 hours

### Layered World Simulation (GDD 3.2, DevRules 2.4)
1. **Layer 4 - Personal** (every tick): NPCs cultivate, move, interact
2. **Layer 3 - Faction** (every 10 ticks): Sect decisions, politics
3. **Layer 2 - Regional** (every 100 ticks): Wars, migrations
4. **Layer 1 - Cosmological** (every 1000 ticks): Era shifts, qi changes

### Data-Driven Design (DevRules 2.2)
- All game data in SQLite tables
- Configuration through database records
- Easy to balance without code changes

## Development Plan

### Iteration 1: Core Engine & Data Foundation ✅
- Tick engine, SQLite, world generation
- **Status:** COMPLETE

### Iteration 2: Cultivation System & NPCs (Next)
- Cultivation stages (1-5 for MVP)
- Breakthrough mechanics
- 3 paths (Sword, Body, Soul)
- NPC AI for autonomous cultivation

### Iteration 3: World Simulation & Sects
- Sect system (join, leave, warfare)
- Relationships (ally/enemy/neutral)
- Conflict generation
- Legacy system (basic)

### Iteration 4: UI & Rebirth — MVP Complete
- PySide6 interface
- Rebirth with Dao Points
- Offline progress
- NPC tracking

## Technical Stack

- **Language:** Python 3.12
- **GUI:** PySide6 (Iteration 4)
- **Database:** SQLite
- **Architecture:** Modular, tick-based

## MVP Scope (GDD 21.2)

### In MVP
- Tick-based simulation
- World generation (3-5 regions, 3 sects, 50 NPCs)
- Cultivation (stages 1-5, 3 paths)
- Player character with breakthroughs
- NPC simulation
- Relationships (ally/enemy/neutral)
- Sects (join, basic warfare)
- Events (10-15 types)
- Rebirth with Dao Points
- Offline progress

### Not in MVP
- Immortal/Dao Worlds
- Full perk system
- Pets, formations, alchemy
- Parallel worlds
- Extended technique generation

## Success Criteria (MVP)

Player can:
1. Launch the game
2. Observe world for 30 minutes without boredom
3. Develop character to stage 3
4. Join a sect
5. Experience 1 rebirth
6. Find 1 legacy
7. Track 1 NPC and see their story
8. Feel that the world lives independently

## Documentation

- [`docs/GDD.md`](docs/GDD.md) — Full Game Design Document
- [`docs/DevelopmentRules.md`](docs/DevelopmentRules.md) — Development guidelines
- [`ARCHITECTURE_AND_PLAN.md`](../ARCHITECTURE_AND_PLAN.md) — Architecture & iteration plan

## License

Personal project for single developer.

---

*"Every world is unique. Every story is real. You don't play through a script—you live in a world without a scenarist."*
