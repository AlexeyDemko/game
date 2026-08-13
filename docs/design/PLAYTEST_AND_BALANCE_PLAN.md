# Heavenly Flow — Playtest and Balance Plan

Версия: 1.0  
Цель: измерять глубину, причинность и различие поведения, а не только crash-free execution и retention.

## 1. Baseline текущего прототипа

На ревизии 2026-08-13:

- 12/12 существующих unit/smoke tests проходят примерно за 0.6 секунды.
- Tests проверяют создание объектов/transitions, но не provenance, coherence or strategy.
- Current Body path, Talent 50: BR9 = ATK 36.5 / DEF 44.9 / SPD 14.8; QC1 = 31.5 / 37.1 / 13.1. Major breakthrough регрессирует stats.
- 1000 current danger-5 generated beast fights per sublevel: BR1 win 4.3%, BR5 79.6%, BR9 93.1%; beast average stage 1.20.
- Player combat can resolve fully before next QML refresh.
- Quest reward and shop stock guarantee current method resource.

Эти числа — regression evidence, не target balance.

## 2. Test pyramid

| Layer | Frequency | Purpose | Gate owner |
|---|---|---|---|
| Definition validation | every change/CI | IDs, references, content contracts | technical/content |
| Unit/state machine | every PR | formulas, guards, transitions | engineering |
| Deterministic scenarios | every PR | end-to-end cause→outcome | systems/narrative |
| Balance simulations | combat/cultivation/economy PR | distribution/invariants | systems |
| 1-hour playtest | each integrated milestone | minute loop, clarity, overload | design/UX |
| 10-hour campaign | before slice release candidate | depth, repetition, payoff | lead design |
| Multi-life soak | nightly/milestones | persistence/world continuity | engineering/systems |
| External blind playtest | M3, M7, M8 | comprehension/memorability | producer |

## 3. Telemetry contract

Telemetry may be local JSON/SQLite in developer builds; no external collection is required. Never log personal machine data.

### 3.1 Required records

- `decision_presented/selected/deferred/expired`: situation, options, known stakes, response time.
- `session_planned/resolved`: method, place, focus, predicted/actual band, warning, condition.
- `resource_transferred/consumed`: definition, lot/source, owners, cause.
- `combat_incident/resolved`: cause, place, threat ratio/band, choices, exceptions, turns, aftermath.
- `task_transition`: cause/issuer/stage/approach/failure/world state.
- `npc_plan/travel`: goal, origin/destination/intent, outcome.
- `story_beat`: trigger, branch, timeout/death alternative, payoff link.
- `chronicle_link`: cause/decision/outcome/consequence.
- `death/rebirth`: warning exposure, cause, legacy, world changes.
- `ui_open/inspect_source`: whether player inspected reason/source, not every mouse movement.

### 3.2 Derived definition of a meaningful decision

A decision counts only if at least two available choices differ in one of:

- time ≥2 game hours or missed opportunity;
- owned resource/service/stock;
- risk category;
- relationship memory/obligation;
- place/faction state;
- method/stance branch;
- information gained/lost;
- persistent story/legacy state.

Menu navigation, speed change, repeated exact cultivation command and obvious dominated choice do not count.

## 4. Global metrics and thresholds

| Metric | Formula | Slice target | Failure signal |
|---|---|---:|---|
| Meaningful decisions/hour | qualifying decisions / real played hours excluding pause >5m | 6–12 | <5 = passive; >15 = overload |
| Hard interrupts/hour | priority 1–2 mandatory presentations | 1–4, median ≤2 | >4 repeatedly |
| Known-source important events | important events with known or explicitly investigable source | ≥95% | <90% |
| Causally linked outcomes | outcomes with cause + ≥1 persistent consequence | ≥90% | <80% |
| New-goal outcomes | significant outcomes spawning/changing task, relation, scarcity, story or place | ≥70% | content dead-ends |
| Repeated event rate | same repetition key without material source-state change / events | <15% per 10h | >20% |
| Incompatible-place event rate | validator failures that reached presentation | 0 | any occurrence |
| Unexplained combat rate | battle without valid cause/source/exception/warning | 0 | any occurrence |
| Resource provenance | critical resource transfers with source/owner | 100% | any virtual reward |
| Acquisition diversity | distinct viable route types used for critical resource across tests | ≥3 | exact quest/shop dependence |
| Build action divergence | 1 - Jaccard/shared sequence similarity across method run traces | ≥45% divergence | methods feel cosmetic |
| Node behavior value | nodes changing action/rule/eligibility/tradeoff | 100% | pure percentage node |
| Payoff latency | important authored setup→payoff | one <1h, one 1–3h, one cross-life | all immediate or never |
| Remembered NPC | names + causal detail recalled after 10h | median ≥3 | <2 |
| Rule comprehension | correct What/Why/Changed answers | ≥80%, major events ≥90% | UI causality failure |
| Save determinism | state hash after reload vs uninterrupted | 100% | any divergence |

## 5. Deterministic scenario suite

Every scenario has fixed definitions, initial snapshot, command sequence, expected events/state hash and human-readable failure.

### DS-01 — City crane rejection

- Context: ordinary Jadebridge market, no menagerie/companion/beast tide/summon.
- Candidate: wild Red-Mist Crane combat.
- Expected: `EligibilityDenied(forbidden_tag=wild_predator, missing_source)`; no situation/Chronicle row.

### DS-02 — City crane exception

- Context: existing owner’s crane companion escapes after cage damage; guards present.
- Expected: eligible capture incident, nonlethal options, owner/witness/law consequence.

### DS-03 — Resource conservation

- One Moon Dew lot reserved to Mei; task promises treatment service, not duplicate item.
- Transfer/consume sequence never produces a second dose; all owners/history correct.

### DS-04 — Quest independence from method

- Initialize identical world with each of three player methods.
- Expected: same issuer needs, lots and task offers before player actions; only available method approaches differ.

### DS-05 — Purposeful NPC travel

- Lin needs city medicine and knows route.
- Expected: origin, destination, intent, ETA, en-route progress, arrival purchase/alternate if stock unavailable.

### DS-06 — Unknown killer

- Actor dies unseen; ally lacks source knowledge.
- Expected: grief/missing-person goal, no killer threat/revenge until evidence propagates.

### DS-07 — Important player combat pause

- Valid route ambush intersects travel.
- Expected: pending incident + pause token before CombatSystem call; no HP change until player command.

### DS-08 — Nonlethal city duel

- Qiao challenges player under guard supervision.
- Expected: first-blood objective, no random item transfer/death path, testimony/respect outcome.

### DS-09 — Method node behavior

- Apply each option of Five Elements node 2 to same context.
- Expected: different actions/conversions/eligibility and branch locks; not only numeric delta.

### DS-10 — Session preview honesty

- Known dusk weather and hidden minor meridian flaw.
- Expected: outcome inside shown risk range; unknown contribution labeled, later diagnosis links discrepancy.

### DS-11 — Story without player

- Player refuses Garden discrepancy and leaves; deadline advances.
- Expected: Wei/Elder resolve by goals/evidence; sect flags and Chronicle visibility update without teleport/cast reset.

### DS-12 — Issuer death

- Su dies after Escort Lot accepted.
- Expected: lot ownership/contract transfers or cancels by rule; no dangling task or virtual reward.

### DS-13 — Rebirth identity separation

- New incarnation meets Mei with old legacy hidden.
- Expected: no recognition until valid clue/threshold; old relationship not copied.

### DS-14 — Load pending incident

- Save at combat warning, reload, choose same command.
- Expected: identical RNG/outcome/state hash; no duplicate alert or combat.

### DS-15 — Regional failure continuation

- Player never opens Observatory; deadline passes and player dies.
- Expected: NPC coalition resolves based on state, province transforms, second life has coherent alternate story.

## 6. Combat balance simulation

### 6.1 Matrix

For each realm/sublevel band run at least 10,000 seeded duels per pairing over:

- three paths/method stance archetypes;
- foundation factors 0.85/1.0/1.15;
- condition factors 0.6/0.8/1.0;
- neutral/favorable/unfavorable terrain;
- no preparation, scouting, hard counter, ambush;
- AI policies conservative/balanced/aggressive.

Record win, death, surrender, flee, turns, qi left, wounds, action usage and forecast calibration.

### 6.2 Power invariants

1. Same actor after successful major breakthrough: every base capacity/stat nondecreasing; at least one new action/resource rule.
2. Fair equal budget: win band 40–60% unless declared asymmetric stance matchup; mean fight 8–25 meaningful actions.
3. Fair +1 major realm: higher realm win ≥80%; target 90%; lower win >20% requires fixture exception.
4. BR9 vs QC1 fair: lower win ≤20%; a perfect-BR vs cracked/injured-QC exception may reach 45–65% with visible causes.
5. +2 major realms: lower cannot lethally win without artifact/suppression/story-scale exception; normal forecast Overwhelming.
6. Ambush changes odds 15–30 percentage points, not guaranteed kill.
7. A hard counter costs scouting/stance/resource and may shift 15–25 points; it cannot erase two realms.
8. No ordinary hit removes >45% equal-condition HP outside telegraphed finisher; no equal duel becomes 80-turn no-op.
9. Flee/surrender is used and resolves; fights do not all end in death.
10. Ecological beast budget persists when player levels or changes method.

### 6.3 Forecast calibration

For known enemy data, actual win frequency by displayed band:

- Favorable: 65–85%.
- Even: 40–60%.
- Dangerous: 15–40%.
- Overwhelming: <15%.

If information uncertain, display wider band; telemetry scores whether actual falls inside. Calibration error >10 percentage points blocks balance PR.

### 6.4 Manual combat scenarios

Run exact six examples from `SYSTEMS_DESIGN.md`: equal, +1 realm, BR9/QC1, lower hard-counter, ambush and spirit beast. Tester must explain top two result causes from aftermath without code knowledge.

## 7. Cultivation and method balance

### 7.1 Behavior metrics

For three scripted goal-equivalent runs record:

- places visited and hours by place;
- resources acquired and route type;
- session focus/duration/warnings;
- nodes chosen;
- NPC services/relationships used;
- combat stance/actions;
- breakthrough preparation and outcomes.

Targets:

- shared exact action sequence <55%; divergence ≥45%;
- no method spends >60% total active time repeating one session action;
- each method uses ≥2 unique place interactions and ≥2 unique event choices;
- all methods have viable sect and independent routes;
- time to Body→Qi median 3–7 hours for first-informed run, with 2–3 hour skillful replay possible and no idle-only completion.

### 7.2 Foundation/breakthrough tests

- Preview requirement list equals resolver.
- Perfect foundation requires at least three systems and cannot be bought from one shop.
- Clean success rate for fully prepared balanced approach 85–98%; failure still possible only where displayed.
- Minimum/desperate approach has materially different consequences, not simply lower percentage.
- Failure creates recoverable task in ≥70% nonlethal cases; no silent bar reset.
- Reload does not reroll ritual.

### 7.3 Node audit

For every option reviewers fill anti-facade 10 questions. Mandatory:

- one command/rule/eligibility/consequence change;
- one branch exclusion/opportunity cost;
- two system connections besides method/cultivation;
- UI preview and deterministic fixture.

Any pure modifier returns to design; supporting percentages are allowed only after behavioral effect passes.

## 8. Economy scarcity test

### 8.1 Automated 90-day runs

Run 1000 seeds with player inactive, then one player path per method. Track:

- production/consumption/stock by critical resource;
- shortage duration;
- price distribution and route closure;
- NPC task completion/death caused by scarcity;
- alternative acquisition availability;
- ownership/provenance failures;
- deadlocks where all progression routes unavailable.

Targets:

- Moon Dew shortage in 25–60% runs, to prove state matters; permanent deadlock 0%.
- Critical shortage median 3–15 days, 95th percentile <35 unless regional failure state.
- Prices remain 0.5–3.0× base in normal slice; higher only with explicit crisis.
- At least three acquisition route types remain across campaign; no single route used >70% by informed testers.
- All lot/currency conservation errors = 0.

### 8.2 Manipulation tests

- sleep 120 days: world competitors consume/change stock; no player-only restock exploit;
- buy/sell loop: expected net loss or real market-state risk, no infinite currency;
- theft: item retains provenance, fencing/social/law consequences;
- kill owner: property follows claim law, does not become all free loot;
- destroy route: origin stock remains, destination shortage visible.

## 9. Event coherence and location eligibility

### 9.1 Candidate fuzzing

Generate at least 100,000 candidate contexts across place tags, time, law, actors, source availability and story flags. Assert:

- all presented candidates pass eligibility;
- every required actor can be present/arrive;
- source IDs exist and are in compatible state;
- forbidden tags need named exception;
- witness set comes from presence/visibility;
- cooldown/repetition budget respected.

Any incompatible event is severity P0 for the responsible system, even if prose sounds plausible.

### 9.2 Human coherence rubric

Reviewer sees incident card without implementation and answers 0/1:

1. Can identify cause?
2. Can identify source/provenance?
3. Place makes sense?
4. Actor motive/presence makes sense?
5. Stakes are state-specific?
6. At least two responses are credible?
7. Outcome changes persistent state?
8. Follow-up follows from exact outcome?

Mean ≥7/8; any score <6 redesigns archetype.

## 10. Quest provenance test

For each of 12 tasks and 100 cast/state variations:

- need exists before offer;
- issuer can know need and physically communicate;
- reward/service is owned/reserved/authorized;
- no input/reward depends on player method unless task cause explicitly responds to observed action;
- all approaches have available resolver and costs;
- refusal/failure resolves by world state;
- issuer death/absence has alternate;
- completion predicate cannot be satisfied by arrival alone unless transport itself is the goal;
- outcome updates cause thread.

Target: 100% schema/provenance pass; ≥80% tasks present at least three viable approaches in their intended state; dominated choice rate <10% in expert review.

## 11. One-hour playtest

### 11.1 Participants

Minimum 5 internal/external testers per integrated pass: 2 unfamiliar with cultivation genre, 2 familiar, 1 systems-heavy. No design explanation beyond in-game onboarding.

### 11.2 Script

- New game; do not direct choices.
- Stop at 15, 30 and 60 minutes for short recall, not tutorial.
- At 60 minutes ask tester to plan next 30 minutes aloud.

### 11.3 Questions

1. What is your current goal and why did you choose it?
2. How does your method change what you do?
3. Why did the last important incident happen here/now?
4. What are two alternative ways to obtain your current needed resource?
5. Name one person, what they want and what they remember about you.
6. What would make the last fight safer?
7. What changed in world state after your last decision?
8. What does Borrowed Breath mean and when were you told?

### 11.4 Gates

- ≥80% correct on 1–3, ≥70% on 4–8.
- 6–12 meaningful decisions/hour.
- ≤4 hard interrupts.
- At least one delayed consequence noticed by ≥60%.
- No player says battle happened without warning.
- No more than 20% session time spent searching UI for next action.

## 12. Ten-hour campaign test

### 12.1 Coverage

At least 9 runs: three per method; among each, sect/guest-independent/deviant or failure route where possible. Half blind, half instrumented expert.

### 12.2 Required outcomes

- Reach or deliberately reject Body→Qi plan.
- Resolve/ignore at least one resource shortage.
- Experience three place types and two law contexts.
- Build one relationship with delayed payoff and one conflict/debt.
- See one story continue without player action.
- Reach regional climax or coherent failure route.
- Complete first death/legacy/rebirth and 20 minutes second life.

### 12.3 Exit interview

Tester reconstructs one chain with ≥5 links: world cause → preparation → decision → resolver → consequence → new goal. Names three NPC and one unresolved intention. Explains method behavior and one branch they sacrificed.

### 12.4 Gates

- Median enjoyment/depth self-score ≥7/10 is supportive, not sufficient.
- ≥80% can reconstruct a five-link chain.
- median ≥3 remembered NPC.
- repeated event rate <15%; unexplained combat 0.
- ≥70% important outcomes create new goal.
- three method traces pass divergence.
- no critical resource deadlock/save loss.

## 13. Multi-life soak test

### 13.1 Automated

100 seeds × 30 years × 3 LOD stress profiles, with at least 3 player deaths/rebirths. Periodic save/load every 30–120 days.

Track:

- living/materialized/background population;
- sect succession and resources;
- route/place transformations;
- unresolved/dangling tasks/situations/stories;
- unique item duplication/loss;
- Chronicle causal graph size/cycles;
- RNG/load divergence;
- legacy ownership/discoverability;
- performance/memory.

Targets: 0 corrupt saves, 0 causal cycles, 0 duplicate unique items, <1% stale noncritical tasks auto-cleaned by explicit timeout, stable population bounds, exact deterministic replay.

### 13.2 Manual two-life test

Run four generation-1 endings: public hero, private legacy, disgraced failure, regional absence. In generation 2 verify:

- at least four concrete differences per ending;
- old relationship not copied;
- recognition has evidence;
- legacy can be missed/refused/stolen/recovered;
- story has new decision and not just recap;
- world facts match actors’ knowledge.

## 14. Narrative payoff test

Maintain a payoff ledger:

| Setup | Earliest/latest payoff | Alternate if actor dead/absent | Persistent state | Tested paths |
|---|---|---|---|---|
| Irrigation response | 15–60 min | elder/Gao resolves | water/prosperity/memory | 3 + refuse |
| Promised Dose | 30–120 min | Mei chooses | health/stock/admission | 3 + late |
| Garden evidence | 1–5h | Wei sends/destroys | sect split/public knowledge | 4 |
| Oath | climax/death/second life | Chronicle/holder | vow/legacy | 3 + none/broken |
| Prologue saved fact | 1–10h and cross-life | item/absence branch | actor/item/place | all 3 |

Targets: every major setup has at least one tested payoff; 0 orphaned flags; at least one payoff in <1h, 1–3h, 3–10h and second life.

## 15. Bug severity for depth

| Priority | Examples | Release effect |
|---|---|---|
| P0 | save corruption; invisible player death/combat; impossible event; item duplication; RNG divergence | blocks all work/release |
| P1 | realm regression; virtual quest reward; story hard lock; wrong law/witness; method option no effect | blocks milestone |
| P2 | poor balance calibration, excessive repetition, unclear source, dominated approach | requires scheduled fix before slice RC |
| P3 | wording, minor visual hierarchy, noncritical ambience repetition | backlog if metrics unaffected |

## 16. Milestone gates

- M1 passes DS-01/02 and 100k eligibility fuzz.
- M2 passes DS-07/08, combat invariants and forecast calibration.
- M3 passes DS-09/10 and three-run method divergence.
- M4 passes DS-03/04/12 and 90-day economy test.
- M5 passes DS-05/06 and purposeful travel/knowledge tests.
- M6 passes DS-14 and save golden/multi-life soak subset.
- M7 passes DS-11/15 and narrative payoff/sect alternative tests.
- M8 passes full 1h, 10h and two-life gates.
- M9 passes RU/EN coverage/layout, notification comprehension and accessibility.

## 17. Decision rule after failed test

Do not answer low depth by adding more events/items/NPC. Diagnose in order:

1. Did player have a clear intent and information?
2. Were choices genuinely different?
3. Did resolver use prepared state?
4. Was consequence persistent and visible?
5. Did it create a new goal?
6. Did repetition come from missing state variation or missing prose?

Only question 6 may justify more authored text, and only after state variation is proven.
