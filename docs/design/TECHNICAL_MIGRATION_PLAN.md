# Heavenly Flow — Technical Migration Plan

Версия: 1.0  
Ограничение: сохраняется Python simulation core + PySide6/QML. Переписывание на другой engine не требуется и не оправдано.

## 1. Технический диагноз

Текущая архитектура уже содержит правильную границу: Python решает simulation/combat, QML читает bridge. Проблема не в QML и не в производительности карты. Проблемы:

1. `core/engine.py` (~1900 lines) одновременно orchestration, quests, travel, economy, combat aftermath, death, events and persistence facade.
2. Global `random` используется рядом с `RandomGen`, поэтому seed мира не воспроизводит campaign.
3. Domain entities смешаны: секта существует как runtime dict и отдельный unused dataclass subsystem.
4. Event payloads — свободные dicts; причина, source, visibility and state machine не обязательны.
5. UI bridge poll-refresh every 160ms and derives important changes instead of receiving typed notifications.
6. SQLite stores generated world rows, but not aggregate runtime/save; `_save_game()` is a log line.
7. Stable IDs отсутствуют у многих definitions/instances; names используются как keys.
8. QML has hardcoded English and colors; light theme changes shell but not all components.

Migration is incremental. Shared resolver/combat/inventory code stays live while orchestration is extracted behind commands and repositories.

## 2. Keep / extend / split / retire

| Existing file/class | Decision | Concrete action |
|---|---|---|
| `core/time_system.py` | Keep/extend | Add pause tokens, scheduled domain deadlines and serializable clock/RNG counters |
| `core/engine.py` | Split, keep facade temporarily | Reduce to initialization, command dispatch, scheduler and compatibility properties; move each subsystem by PR |
| `systems/combat.py` | Keep core resolver | Replace free-form keyword effects with typed modules; accept immutable combat snapshot and RNG stream; no world mutation |
| `characters/character.py` | Split state/behavior | Preserve migration loader; move cultivation/technique calculations to systems, keep ActorState data |
| `characters/player.py` | Keep player-specific projection/inventory temporarily | Remove duplicate derived formula; shared `PowerBudget`; replace name-keyed inventory actions with instance IDs |
| `characters/npc.py` | Replace planner, keep serialized fields | Retire per-tick random action and random odds; add task/travel/knowledge state |
| `systems/cultivation.py` | Extend then replace API | Pure `preview_session/resolve_session/preview_breakthrough/resolve_breakthrough` |
| `systems/cultivation_methods.py` | Replace model | Migration adapter from refinements/insight to starter MethodInstance; three family rulesets |
| `systems/techniques.py` | Keep typed concept, redesign effects | Definition registry, role/tell/counter/effect IDs; preserve mastery/history migration |
| `systems/random_events.py` | Retire after M1 | Keep only legacy fixtures until EventDirector parity; no production mutation |
| `systems/event_chains.py` | Retire random chain | Replace with scheduled consequences and authored story runtime |
| `systems/events.py` | Audit/remove or reuse types only | Avoid third event abstraction; one `DomainEvent/Situation` model |
| `systems/items.py` | Keep inventory/rarity/history | Stable item instance IDs, StockLot/ownership, definition registry; restrict procedural factory |
| `systems/relationships.py` | Extend | Multi-axis relation, evidence-based memories/obligations, knowledge hooks |
| `systems/sects.py` | Use concepts, replace storage | Merge with runtime world sect dict into one `SectState` |
| `systems/conflicts.py` | Retire duplicate after migration | Move useful reason/status enums into new faction conflict state machine |
| `world/regions.py`, `world/places.py` | Keep/extend | Add type tags, law/security, states, production and stable definition/instance IDs |
| `world/generator.py` | Split authored province vs instance init | One authored Reedfall definition; generator only instantiates bounded variation/background |
| `data/database.py` | Keep connection utility, replace schema role | Versioned save repository and migrations; current tables not treated as complete save |
| `ui/qml_bridge.py` | Split projections/commands | Typed signals, list models, no domain calculations; compatibility properties during migration |
| `ui/qml/*.qml` | Keep and reshape | New incident/session/task/chronicle components; Theme/Strings; release/debug separation |
| `ui/main_window.py`, `ui/world_map.py`, old widgets/styles | Retire later | Remove only after QML debug/feature parity; entry point already does not use them |
| `ui/start_menu.py` | Keep temporarily | Enable Continue/Load after save repository; later migrate launcher to QML only if useful |

## 3. Target package layout

Names are proposed and may be adjusted to existing style; responsibilities are normative.

```text
heavenly_flow/
  core/
    engine.py                 # facade + scheduler + command dispatch
    commands.py               # typed player/debug commands
    domain_events.py          # immutable facts
    event_bus.py              # synchronous ordered dispatch
    ids.py                    # StableId validation/generation
    rng_streams.py            # seeded named streams + counters
    save_game.py              # aggregate snapshot orchestration
    time_system.py
  domain/
    actors.py                 # ActorState, KnowledgeState, PresenceState
    cultivation.py            # CultivationState, Foundation, Meridian, Condition
    methods.py                # MethodInstance and node/chapter/flaw states
    techniques.py             # TechniqueState, Stance, CombatPolicy
    world.py                  # PlaceState, RouteState, EcologyNode
    economy.py                # StockLot, Producer, Demand, OwnershipClaim
    situations.py             # SituationSpec/State, eligibility/provenance
    tasks.py                  # TaskState, VowState
    factions.py               # SectState, Membership, ConflictState
    stories.py                # StoryState/flags/beats
    legacy.py                 # DeathRecord, LegacyState, SoulLine
  systems/
    cultivation_system.py
    method_rules/
      five_elements.py
      yin_yang.py
      precious_body.py
    combat_system.py          # current resolver evolved
    combat_effects.py
    threat_model.py
    situation_validator.py
    event_director.py
    aftermath_system.py
    economy_system.py
    crafting_system.py
    task_system.py
    npc_planner.py
    relationship_system.py
    sect_system.py
    story_runtime.py
    legacy_system.py
    chronicle_system.py
  definitions/
    realms.json
    methods/*.json
    techniques.json
    conditions.json
    places/reedfall.json
    resources.json
    items.json
    recipes.json
    actors/reedfall.json
    tasks/reedfall.json
    events/reedfall.json
    stories/reedfall.json
    strings/en.json
    strings/ru.json
  data/
    database.py
    migrations/
    repositories.py
  ui/
    projections/              # QObject/list model projections if bridge grows
    qml_bridge.py
    qml/
      Theme.qml
      pages/
      components/
        IncidentCard.qml
        RuleBreakdown.qml
        SessionPlanner.qml
        MethodNodeCard.qml
        TaskDossier.qml
        CausalThread.qml
```

Do not create every directory in first PR. Add a module only when its first state/resolver moves out of engine.

## 4. Stable IDs and definition contract

### 4.1 Formats

Definitions use human-readable immutable IDs:

```text
realm.body_refinement
method.five_elements.fragmented
method.five_elements.node.anchor.wood
technique.reedstep
place.reedfall.reedbank
resource.moon_dew
task.reedfall.promised_dose
story.reed_breach.climax
string.ui.incident.why_here
```

Instances use prefixed UUID/ULID-like strings created once and persisted:

```text
actor_01H...
item_01H...
lot_01H...
situation_01H...
task_01H...
battle_01H...
```

Integers from generated world may be read by migration adapter but never reused as new cross-domain identity. Display names are never keys.

### 4.2 Definition validation

At startup/CI validate:

- unique IDs and localization keys;
- referenced IDs exist;
- method node graph is acyclic/reachable and branch exclusions valid;
- techniques have role/tell/counter/effects;
- place/event required and forbidden tags do not contradict;
- recipe inputs have producers or explicit finite source;
- task rewards point to owned/reservable assets or service definitions;
- story beat transitions have timeout/death fallback;
- all player-facing definitions have EN/RU entries by M9.

JSON is sufficient; no new dependency required. Python dataclasses parse/validate. YAML is not chosen because current runtime has no guaranteed YAML dependency.

## 5. Command, event bus and resolver boundaries

### 5.1 Command flow

```text
QML action
 -> GameBridge typed Slot
 -> CommandBus.dispatch(Command)
 -> owning System.validate(current state, actor knowledge)
 -> Preview or CommandResult
 -> state transaction
 -> DomainEvents emitted
 -> Chronicle / Director / UI projection / scheduler consume
```

Validation and resolution happen once in Python. QML receives `reason_codes` and formatted projections.

### 5.2 DomainEvent rules

Domain events are immutable past-tense facts, for example:

```python
StockTransferred(lot_id, from_owner, to_owner, quantity, cause_id)
ActorTravelStarted(actor_id, origin_id, destination_id, intent_id, eta)
CombatIncidentCreated(situation_id, cause_id, place_id, participant_ids)
ConditionApplied(actor_id, condition_id, severity, cause_id)
StoryFlagChanged(story_id, flag_id, old, new, cause_id)
```

No event is a prose string. Localization projection generates message. Consumers cannot recursively mutate arbitrary state; they enqueue explicit commands/consequences in deterministic order.

### 5.3 Bus ordering

1. Owning transaction commits.
2. Invariants run.
3. Chronicle records fact.
4. Schedulers/story/tasks evaluate deterministic subscribers.
5. Event Director receives new causes/candidates.
6. UI projection emits notification.

Subscriber order is fixed and tested. A maximum causal depth prevents loops; cycle is a test failure, not silently dropped content.

## 6. GameEngine migration

### 6.1 Desired facade

`GameEngine` owns:

- `GameState` aggregate and repositories;
- clock/scheduler/RNG registry;
- command bus and systems;
- initialize/load/save/shutdown;
- compatibility getters during migration.

It must not contain hardcoded shop rows, quest definitions, beast construction, QML formatting or story prose.

### 6.2 Extraction sequence

1. Extract context/ID/RNG without behavior change.
2. Extract Situation validator and pending incident.
3. Extract threat/battle aftermath.
4. Extract cultivation/method states.
5. Extract economy/task.
6. Extract NPC planner/presence.
7. Extract sect/story.
8. Extract legacy/save.
9. Delete compatibility paths and dead imports.

At each step, old public methods may delegate to new system until QML/tests migrate.

## 7. Required state machines

| Machine | Owner module | Persisted states | Commands/events |
|---|---|---|---|
| Situation | `event_director.py` / domain | candidate, scheduled, pending, resolving, resolved, expired | inspect/respond/ignore; created/resolved/consequence |
| Travel | `npc_planner.py` and world | preparing, en_route, delayed, arrived, acting | start/cancel/respond incident; progress/arrival |
| Cultivation session | cultivation | planned, running, warning, interrupted, completed | plan/start/stop/continue; condition/progress |
| Breakthrough | cultivation | unprepared, prepared, ritual_pending, resolving, stabilizing, failed | prepare/attempt/abort; realm transformed |
| Combat incident | threat/aftermath | warning, pending, positioning, fighting, aftermath, closed | negotiate/engage/flee/aftermath choice |
| Task/vow | task | offered, accepted, staged, partial, success/fail/abandoned, remembered | accept/negotiate/approach/report |
| Craft process | crafting | plan, reserved, processing, decision, complete/fail | reserve/substitute/target/stop |
| Membership/discipline | sect | outsider, applicant, member ranks, probation, expelled/left | petition/duty/hearing/promotion |
| Faction conflict | sect | tension, claim, negotiation, limited conflict, war, settlement | propose/respond/mobilize/peace |
| Story beat | story runtime | dormant, eligible, active, timed_out, completed, alternate | scene choice + domain commands |
| Death/rebirth | legacy | warning, dying, dead, legacy_select, skip, rebirth | last action/select legacy/context |

Every transition has guard predicates, side-effect commands, domain events and serialization test.

## 8. Seeded RNG streams

### 8.1 Registry

Root world seed derives named streams via stable hash:

- `world.geometry`
- `world.background_population`
- `director.schedule`
- `economy.daily.<day>`
- `actor.<actor_id>.planner`
- `situation.<situation_id>.resolution`
- `combat.<battle_id>`
- `craft.<process_id>`
- `story.<story_id>.<beat_id>`
- `rebirth.<life_id>`

Each stream records algorithm version and draw counter/state. Adding an unrelated visual/UI draw cannot change combat outcome.

### 8.2 Migration rule

All domain `random.*` calls found in `engine.py`, `character.py`, `npc.py`, `items.py`, `techniques.py`, `random_events.py` and `world/generator.py` are replaced incrementally. Tests patching global random are temporary. Cosmetic QML animation may use UI randomness but cannot affect domain.

### 8.3 Repro packet

Every important outcome can export:

```text
save schema/version + root seed + stream name/version/counter
+ situation ID + command sequence + relevant state snapshot hash
```

This enables exact bug reproduction and balance simulations.

## 9. Save architecture and migrations

### 9.1 Save aggregate

Persist:

- metadata: save ID, schema/game/definition versions, locale, timestamps;
- root seed, named stream states/counters;
- clock, scheduler, pause/pending decision tokens;
- world: region/place/route/ecology states and transformations;
- all materialized actors, tombstones, presence, tasks, knowledge, possessions;
- player life/soul line, method/techniques/conditions, settings;
- economy producers, stocks/lots/reservations/ownership/claims;
- sects/memberships/conflicts/resources;
- situations/tasks/crafts/stories and scheduled consequences;
- causal Chronicle records and visibility;
- death/legacy/rebirth pending state.

Do not persist QML selection, derived colors or recalculable projections. Optional UI settings live separately or in metadata.

### 9.2 Storage

Recommended first implementation: SQLite save slot with normalized metadata + one versioned compressed JSON aggregate transaction. This minimizes premature schema churn while domain stabilizes. Later hot queries may normalize Chronicle/actors, but snapshot remains authoritative.

Atomic save:

1. serialize/validate to temp row/file;
2. write checksum;
3. transaction swaps active generation;
4. keep previous generation for recovery;
5. load validates definitions/migration/checksum before replacing live state.

### 9.3 Existing database

Current generated rows are not a recoverable game save. Do not enable «Continue» for them. New schema starts at `save_schema=1`. Optional developer importer can reuse seed/world labels, but production UI must state older prototype worlds unsupported rather than silently invent missing runtime state.

### 9.4 Migration policy

- Additive fields get explicit defaults derived from saved version, never current player need.
- Definition ID rename uses mapping table.
- Removed content resolves to tombstone/compensation rule with Chronicle migration note.
- Migration runs copy-on-write and retains original.
- CI holds golden saves for schema versions.

## 10. GameBridge API

### 10.1 Signals

```python
stateChanged()                              # compatibility, later narrowed
notificationRaised(notification: dict)
decisionRequested(decision: dict)
decisionResolved(decision_id: str, outcome: dict)
combatIncidentRaised(situation_id: str)
battleResolved(battle_id: str)
chronicleThreadUpdated(thread_id: str)
saveStateChanged(state: dict)
localeChanged(locale: str)
themeChanged(theme: str)
```

Important simulation changes cannot rely only on `stateChanged` polling.

### 10.2 Command slots

```text
previewCultivationSession(planDraft) -> dict
startCultivationSession(planDraft)
respondToDecision(decisionId, choiceId, parameters)
previewBreakthrough(planDraft) -> dict
prepareBreakthrough(planDraft)
attemptBreakthrough(planId)
previewTravel(destinationId, routeId?) -> dict
startTravel(destinationId, routeId?)
acceptTask(taskId, termsId?)
advanceTask(taskId, approachId, parameters)
inspectSource(entityOrFactId)
setStance(stanceDraft)
setCombatPolicy(policyDraft)
selectChronicleThread(threadId)
saveGame(slotId)
loadGame(slotId)
setLocale(localeId)
```

Existing `buyShopItem(place_id, item_key)` becomes lot/quote command; `claimQuest` disappears; `refineCultivationMethod` becomes node/session commands; `attemptBreakthrough` delegates prepared plan.

### 10.3 Projections

Bridge exposes read-only models by stable ID:

- `playerSummary`, `cultivationView`, `methodView`, `stanceView`;
- `worldMapView`, `selectedPlaceView`, `routePreview`;
- `knownActors`, `selectedActorView`;
- `marketLots`, `taskViews`, `sectView`;
- `pendingDecision`, `notifications`, `chronicleThreads`, `battleView`.

Each projection carries localization keys/format args or already localized display strings through a dedicated service. It never exposes mutable Python objects.

## 11. QML migration

### 11.1 `Main.qml`

- Replace local `lightTheme` colors with `Theme` singleton tokens.
- Move debug buttons behind developer-mode drawer; release header has only time/alerts/settings.
- Add Inbox indicator and mandatory decision overlay.
- Use pause tokens/status, not assume speed button alone determines running.

### 11.2 `WorldPage.qml`

- Preserve map renderer and interpolation.
- Replace generic service/quest block with Place Context: law/security/rhythm/pressures/present known actors/stock/tasks.
- Route preview shows duration, condition, known incident sources and opportunity cost.
- Markers remain place-shaped, not services.

### 11.3 `CultivatorPage.qml`

- Replace refinement diamonds with method graph/node cards.
- Add Session Planner, foundation components, meridian/condition views.
- Derived stats use `RuleBreakdown` source rows.
- Breakthrough button opens dossier; no direct probability click.

### 11.4 `BattlesPage.qml`

- Add pending incident prelude and aftermath around existing replay.
- Preserve separate beast/cultivator visuals.
- Timeline entries show effect IDs/tooltips, objectives, surrender/escape.
- Important battle auto-navigation occurs only after player accepts or setting allows; alert always shown.

### 11.5 `FatesPage.qml`

- Separate Known/Inferred/Unknown.
- Show task/travel intent with source/confidence, possessions and top memories/obligations.
- Tracking controls alert detail, not simulation luck.

### 11.6 `SectsPage.qml`

- Current permissions/duties/contribution/people/agendas/conflicts.
- Reuse Place service components for shop/library/mentor.
- Explain every lock via reason codes.

### 11.7 `ChroniclePage.qml`

- Replace flat list with thread list + cause chain.
- Links to actor/place/item/battle/task.
- Show claim vs verified fact distinctly.
- Filters affect view only, not data retention.

### 11.8 Start menu/localization

- `StartMenuDialog` enables Continue/Load only after valid slot query.
- String catalogs own all QML/domain player text.
- Locale toggle RU/EN persists per user; save stores last display locale only for convenience.

## 12. Data migration from current runtime

During development, in-memory compatibility adapter maps:

- integer region/place/NPC IDs → new instance IDs with legacy mapping;
- `stage/sublevel/progress` → `CultivationState`;
- `method.refinements=n` → first `n` legacy placeholder choices marked `migration.needs_review`; only test worlds use it;
- current techniques → definitions generated from exact known starter/procedural payload where effect valid;
- inventory name stacks → item definitions + StockLots owned by actor;
- relationship value/memory → axes initialized by documented mapping;
- sect dicts → `SectState` basic assets/members;
- event log strings → legacy Chronicle thread, read-only, not causal production facts.

Because no real save exists, production does not owe perfect conversion of ad-hoc worlds. The adapter protects tests and live development sessions only.

## 13. Test architecture

```text
tests/
  unit/             pure formulas, validators, state transitions
  scenarios/        deterministic end-to-end command traces
  invariants/       combat/location/economy/provenance
  migrations/       golden save fixtures
  definitions/      referential/localization/content validation
  soak/             90-day/30-year/multi-life simulations
  qml/              load, signal, layout and projection smoke
```

Current 12 tests remain until equivalent stronger tests exist. Replace `test_shop_resource_can_refine_primary_method`: it currently canonizes the universal-shop shortcut. New test proves the resource lot is produced/reserved/transferred and alternative acquisition remains possible.

## 14. Performance constraints

- Personal full-detail evaluation only Known/Tracked/Fated; background daily aggregate.
- Event Director evaluates indexed causes/tags, not Cartesian actor pairs.
- Economy updates producers daily and critical reservations immediately.
- QML models emit row diffs/signals; 160ms refresh can remain for smooth visual projections but not importance detection.
- Chronicle stores structured records and creates localized strings lazily.
- Soak target: 30 simulated years, ≤100 materialized living actors, bounded situations/records with archive compaction that preserves causal summaries.

## 15. PR migration sequence

| PR | Scope | Compatibility exit criterion |
|---:|---|---|
| 1 | IDs, RNG registry, PlaceContext, Situation/Eligibility, deterministic tests | no new event without typed context |
| 2 | pending combat, threat budget, ecological enemies, bridge priority signal | no player combat auto-resolves unseen |
| 3 | cultivation state/session + three method rules skeleton | old refine button removed |
| 4 | method nodes/stance effects/conditions and breakthrough plans | old multiplier method path deleted |
| 5 | economy stock/ownership/producers + 4 critical tasks | hardcoded shop/reward path deleted |
| 6 | NPC presence/task/travel/knowledge/relationship axes | per-tick random explore/fight deleted |
| 7 | versioned save/load/RNG continuation | launcher Continue enabled |
| 8 | unified Verdant Reed Sect + story runtime | duplicate sect/conflict models removed |
| 9 | vertical slice content/causal Chronicle | random event generator removed from production |
| 10 | RU/EN, Theme, onboarding and presentation QA | raw strings/debug header removed from release |

Every PR includes migration notes, definitions, unit/scenario tests, manual scenario and removal list. Avoid cross-cutting mega-PR.

## 16. Technical Definition of Done

1. `engine.py` contains no content tables or QML prose.
2. All domain randomness uses persisted named streams.
3. Every player command has preview/validation and stable reason codes.
4. All important state machines serialize at every state.
5. Save round-trip preserves aggregate hash and pending outcome.
6. No domain mutation occurs in QML/bridge projection code.
7. Definitions pass referential, anti-facade and RU/EN validation.
8. Event/quest/combat/item records use stable IDs and causal links.
9. Duplicate sect/conflict and legacy widget paths are removed after parity.
10. Deterministic scenario suite and balance gates run in CI/headless Python.
