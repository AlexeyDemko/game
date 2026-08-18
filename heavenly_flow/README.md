# Heavenly Flow

**Idle Xianxia World Simulator**

A procedural cultivation world simulator where every world is unique and every story is real. You don't play through a script—you live in a world without a scenarist.

## Project Status: MVP Complete ✅

All 4 iterations completed! The game features a full GUI, cultivation system, sects, combat, conflicts, and rebirth mechanics.

## Quick Start

### Prerequisites
- Python 3.12+
- PySide6

### Installation & Running

```bash
# Navigate to project directory
cd heavenly_flow

# Install dependencies
pip install pyside6

# Run the game
python main.py
```

The game will start with:
1. **Rebirth Screen** - Choose your starting bonuses (1 bonus for first-time players)
2. **Main Window** - Watch the world simulate in real-time

### Quiet Cultivation companion

Choose **ТИХАЯ КУЛЬТИВАЦИЯ** in the launcher to open the small desktop companion instead of the campaign.

- progression uses real wall-clock time and has no speed control;
- 36 automatic minor stages lead from Body Refinement to the peak of Golden Core;
- the cultivator cannot die and completed stages never regress;
- a Russian meditation record is added every 20 minutes;
- breakthroughs raise an in-window card and, where supported, a system-tray notification;
- closing and reopening applies the genuinely elapsed time from a separate compact-mode save.

The pin keeps the window above other applications, the journal button switches to the shorter view, and the dash minimizes it normally.

### Path of Ascension incremental

Choose **ПУТЬ ВОЗНЕСЕНИЯ** for the focused xianxia incremental mode.

- click an activity bar to select it; only that one bar advances;
- worldly work produces copper, herbs and spirit stones while cultivation builds Body, Qi, Insight and Spirit;
- activity levels provide cross-system multipliers and unlock more efficient practices;
- age advances with real time; major realms extend life, while old age ends it and opens a life summary;
- three earned paths form distinct Foundations, Golden Cores and Nascent Souls from the activities actually mastered;
- breakthroughs are manual and show attributes, resources and path consequences before commitment;
- reincarnation resets the current life but preserves Dao, capped soul legacies, discoveries and a compact chronicle;
- the mode has a separate atomic save and applies up to 24 hours of closed-time progress.

This is intentionally a small system-first game rather than another content-heavy quest campaign.

### Controls
- **⏸️ Pause** - Stop time
- **▶️ x1** - Normal speed (default)
- **⏩ x2** - 2x speed
- **⏩⏩ x4** - 4x speed
- **⚡ x8** - Maximum speed

### Tabs
- **🌍 World** - View world information, regions, and sects
- **⚔️ Sects** - List of all sects with their philosophies
- **👥 Characters** - Track NPCs and their cultivation progress
- **📜 Events** - Live event log showing world occurrences

## Features Completed

### Iteration 1: Core Engine ✅
- Tick-based simulation engine
- Time control (pause, ×1, ×2, ×4, ×8 speeds)
- SQLite database with full schema (10 tables)
- Procedural world generation (regions, sects)
- Seeded RNG for reproducible worlds
- Layered simulation architecture (4 layers)

### Iteration 2: Cultivation & AI ✅
- 5 cultivation stages (Qi Condensation → Golden Core)
- 3 cultivation paths (Sword, Body, Soul)
- Breakthrough mechanics with success chances
- NPC AI with priority-based decision making
- Relationship system (-100 to +100)
- Event system with 11+ event types

### Iteration 3: Sects & Conflicts ✅
- Sect hierarchy (Outer disciple → Elder)
- Sect resources and contributions
- Combat system with power calculation
- Conflict types (duels, wars, resource disputes)
- War resolution and consequences
- Territory control mechanics

### Iteration 4: GUI & Rebirth ✅
- PySide6 interface with Xianxia theme
- Rebirth screen with 6 selectable bonuses
- Real-time world simulation display
- Event logging system
- Time speed controls
- Character and sect tracking

## Project Structure

```
heavenly_flow/
├── main.py                 # Entry point (GUI application)
├── README.md               # This file
├── core/                   # Core engine
│   ├── engine.py           # Main game engine
│   ├── time_system.py      # Time control
│   └── config.py           # Configuration
├── data/                   # Data layer
│   └── database.py         # SQLite management
├── world/                  # World simulation
│   ├── generator.py        # Procedural generation
│   └── regions.py          # Region model
├── characters/             # Character system
│   ├── character.py        # Base character class
│   ├── player.py           # Player character
│   └── npc.py              # NPC AI
├── systems/                # Game systems
│   ├── cultivation.py      # Cultivation mechanics
│   ├── sects.py            # Sect management
│   ├── combat.py           # Combat system
│   ├── conflicts.py        # Conflicts & wars
│   ├── relationships.py    # Relationship system
│   └── events.py           # Event generation
├── ui/                     # User interface
│   ├── main_window.py      # Main game window
│   ├── rebirth_screen.py   # Rebirth dialog
│   ├── styles/             # UI styles & themes
│   └── widgets/            # Custom widgets
├── utils/                  # Utilities
│   └── random_gen.py       # Seeded RNG, name generators
├── docs/                   # Documentation
│   ├── GDD.md              # Game Design Document
│   └── DevelopmentRules.md # Development guidelines
└── tests/                  # Tests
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

## MVP Scope (GDD 21.2)

### In MVP ✅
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
- GUI interface

### Not in MVP (Future)
- Immortal/Dao Worlds
- Full perk system
- Pets, formations, alchemy
- Parallel worlds
- Extended technique generation

## Success Criteria (MVP) ✅

Player can:
1. ✅ Launch the game with GUI
2. ✅ Observe world for 30 minutes without boredom
3. ✅ Develop character to stage 3
4. ✅ Join a sect
5. ✅ Experience 1 rebirth with bonus selection
6. ✅ Find 1 legacy
7. ✅ Track 1 NPC and see their story
8. ✅ Feel that the world lives independently

## Technical Stack

- **Language:** Python 3.12+
- **GUI:** PySide6
- **Database:** SQLite
- **Architecture:** Modular, tick-based, layered simulation

## Rebirth Bonuses

Choose wisely! Each rebirth grants bonuses:

| Bonus | Effect |
|-------|--------|
| 🌿 Heavenly Root | +20% cultivation speed, -10% breakthrough chance |
| 💪 Divine Body | +30% HP, +15% defense |
| ⚔️ Sword Heart | +25% sword damage, unlocks Sword Path earlier |
| 🍀 Fortune Blessing | +15% luck, better event outcomes |
| 📜 Ancient Memory | Start with basic cultivation technique |
| 👁️ Spirit Sight | Can see Qi density, find treasures easier |

First-time players choose 1 bonus. Subsequent rebirths allow 2 bonuses.

## Documentation

- [`docs/GDD.md`](docs/GDD.md) — Full Game Design Document
- [`docs/DevelopmentRules.md`](docs/DevelopmentRules.md) — Development guidelines
- [`ARCHITECTURE_AND_PLAN.md`](../ARCHITECTURE_AND_PLAN.md) — Architecture & iteration plan

## Troubleshooting

### "Module not found" errors
Ensure you're running from the correct directory:
```bash
cd heavenly_flow
python main.py
```

### PySide6 not installed
```bash
pip install pyside6
```

### Display issues on Linux
If running headless (no display), use virtual framebuffer:
```bash
xvfb-run python main.py
```

## License

Personal project for single developer.

---

*"Every world is unique. Every story is real. You don't play through a script—you live in a world without a scenarist."*
