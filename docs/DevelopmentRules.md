# Development Rules — Heavenly Flow

## 1. Technical Stack
- **Language**: Python 3.12
- **GUI**: PySide6
- **Database**: SQLite
- **Architecture**: Modular, tick-based simulation

## 2. Development Principles

### 2.1. Single Developer Constraints
- All systems must be implementable by one person
- Prioritize simplicity over completeness
- Use procedural generation instead of manual content creation
- Text/symbol output instead of graphics

### 2.2. Data-Driven Design
- All game data stored in SQLite tables
- Configuration through database records, not hardcoded values
- Easy to balance and extend without code changes

### 2.3. Tick-Based Simulation
- Game runs on discrete time ticks (1 tick = 1 hour game time)
- Player can pause, speed up (×1, ×2, ×4, ×8), or slow down
- Offline progress capped at 8 hours game time

### 2.4. Layered World Simulation
- **Layer 1** (Cosmological): Ticks every 1000 hours - era shifts, qi density changes
- **Layer 2** (Regional): Ticks every 100 hours - wars, migrations, territory changes
- **Layer 3** (Faction): Ticks every 10 hours - sect politics, resource distribution
- **Layer 4** (Personal): Every tick - NPC cultivation, movement, interactions

### 2.5. Code Quality
- Modular architecture: each system is a separate module
- Clear separation between data, logic, and presentation
- Extensible design for future features

## 3. MVP Scope (Iteration Focus)

### Core Requirements
- Tick-based simulation engine
- World generation (3-5 regions, 3 sects, 50 NPCs)
- Cultivation system (stages 1-5, 3 paths)
- Player character: cultivation, breakthroughs, 1-2 techniques
- NPCs: simplified simulation (cultivation, movement, conflicts)
- Relationships: ally/enemy/neutral
- Sects: join, basic warfare
- Events: 10-15 types, generated from conditions
- Event log
- Rebirth system with Dao Points meta-progression
- Offline progress

### Out of MVP
- Immortal World and Dao World
- Full perk system and synergies
- Pets
- Formations
- Alchemy as separate path
- Parallel worlds
- Full chronicle system
- Extended technique generation

## 4. Success Criteria for MVP
Player can:
1. Launch the game
2. Observe the world for 30 minutes without boredom
3. Develop character to stage 3
4. Join a sect
5. Experience 1 rebirth
6. Find 1 legacy
7. Track 1 NPC and see their story
8. Feel that the world lives without them

## 5. Iteration Guidelines
- Each iteration should produce a playable state
- Build from core outward: engine → world → character → systems → polish
- Test on long sessions to ensure simulation stability
- Avoid scope creep: stick to MVP feature list
