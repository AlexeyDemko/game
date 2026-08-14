# Heavenly Flow — Content Matrix for Reedfall Basin

Версия: 1.0  
Принцип: бюджет — верхняя граница для vertical slice, а не минимальный чеклист. Новый экземпляр добавляется только если создаёт отсутствующее решение/контрпример.

## 1. Классификация

- **Authored**: правила, effect set, identity and branching authored вручную; instance stable.
- **Procedural**: instance собирается из безопасных параметров и не несёт уникальную системную роль.
- **Hybrid**: authored rule/archetype + constrained casting/quality/origin/combination.

Runtime prose не генерируется свободно. Procedural content обязан ссылаться на stable definitions, sources and effect modules.

## 2. Executive budget

| Category | Authored | Hybrid | Procedural | Total slice | Почему этого достаточно |
|---|---:|---:|---:|---:|---|
| Main cultivation method families | 3 | 3 damaged lineages | 0 core rules | 3 playable | Три поведения — минимум для divergence; четвёртый замедлит проверку |
| Primary cultivation scriptures | 8 player-relevant | damaged copies, missing chapters, provenance | background NPC copies only | 3 starter + 3 attainable + 2 high inheritance trails | Family задаёт механику; конкретное писание задаёт grade, ceiling и объект охоты |
| Method nodes | 24 | 6 personal/deviant option variants | 0 | 24 nodes / 60–66 options | 8 на method дают early/foundation/final arc без бессмысленного дерева |
| Combat techniques | 15 | 6 mastery branches | background NPC kits only | 15 playable | Достаточно для 3–5 stances и counters; не превращает игру в deck catalog |
| Stance archetypes | 6 | player policy combinations | NPC policy parameters | 6 examples, open combinations | Два на method + universal variants доказывают build choice |
| Significant NPC cores | 10 | 2–4 role casts per run | background names/population | 10 + 8–15 background | Игрок способен запомнить людей; LOD остаётся проверяемым |
| Sects | 1 full | 2 internal factions + outsider cast | background membership | 1 | Одна законченная организация лучше трёх списков |
| Civil factions | 3 light | leadership cast | background population | settlement, city, quarry | Нужны для law/economy; без отдельных management screens |
| Places | 7 | 2–4 state variants each | ambient node placement | 7 | Покрывает требуемые types и один связный маршрутный puzzle |
| Routes | 9 authored edges | weather/security states | minor delays | 9 | Не нужен свободный graph; хватает альтернатив и bottlenecks |
| Resource definitions | 18 | lot quality/origin | lot instances | 18 | По 3–5 на каждый linked loop, с переиспользованием |
| Item definitions | 26 | quality/flaw/provenance | routine stack instances | 26 | Tools, medicines, materials, evidence and gear without loot flood |
| Recipes | 12 | substitutions/failure flaw | lot outcome quality | 12 | 4 alchemy, 4 temper/repair, 4 array/travel support |
| Enemy archetypes | 6 | individual condition/technique | population instances | 6 | Каждый учит другой threat/tell; ecology remains legible |
| Systemic task templates | 12 | eligible casting/approach availability | 0 freeform | 12; 6–8/run | Достаточно intersections and reruns without radiant spam |
| Situated event archetypes | 24 | actors/place/state casting | ambience wording/lot details | 24; 15 exemplars mandatory | 3–4 per place pressure, not hundreds of disconnected texts |
| Authored chains | 4 main + prologue | alternate casting/absence | 0 | 4 + cross-life continuation | Personal, relationship, sect and region cover scales |
| Story beats | 34–42 | timeout/death alternatives | 0 | ≤42 | Upper bound controls combinatorics; beats reuse domain resolvers |
| Major breakthrough rituals | 3 | 3 approaches each | risk rolls only | 3 method rituals | One Body→Qi transformation per method |
| Minor bottleneck proofs | 12 | context/actor source | 0 | 4 per method | Replaces nine repeated bars without 27 bespoke quests |
| Tribulations | 0 full | 1 foreshadowed breach backlash | weather parameters | 0 playable | True heavenly tribulation is outside Body/Qi slice |
| Injuries/deviations | 12 | severity/body part/element | incident instances | 12 | 6 physical + 6 qi/mind cover real consequences |
| Visual archetypes | 18 | palette/condition variants | background combinations | 18 | Focus on information/value, not bespoke portrait for every actor |
| High-value animations | 8 | color/method variant | 0 | 8 | Alerts, transitions, hit/reaction, breakthrough and place change |
| Sound cues | 14 | intensity/method variation | ambience layering | 14 + 7 ambiences | Audio communicates priority/risk, not continuous spectacle |
| Localization entries | ~900 baseline | formatted actor/item values | 0 prose generation | RU + EN | Includes UI, definitions, scenes, tooltips and reason codes |

## 3. Main methods

### 3.1 Authored scope

| Method | Unique states | Node options | Dedicated place actions | Combat techniques | Breakthrough ritual |
|---|---:|---:|---:|---:|---:|
| Fragmented Five Phases | 5 reservoirs, imbalance, links | 8 nodes / 21–23 options | 5 element draws + place gift | 5 | Five-site cycle / sect array / internal cycle |
| Faded Yin–Yang | yin/yang, polarity, transition, turbulence | 8 / 20–22 | dawn/dusk/moon/share breath | 4 | Paired gates / solitary eclipse / forced turn |
| Tarnished Precious Body | 5 parts, stress, heat, scars | 8 / 20–22 | load/forge/quench/beast infusion | 3 dedicated + 2 universal | Meridian boring / forge array / trauma proof |

### 3.2 Procedural boundary

Allowed: creator/name suffix, which of two minor chapters is missing, origin owner, one approved material affinity, secondary visual motif. Forbidden: random node effect, random drawback with no counter, random resource not present in province, strictly dominant combination.

### 3.3 Primary scripture distribution

Текущие три playable methods — повреждённые стартовые писания внутри трёх families, а не вся библиотека мира. Бюджет Reedfall:

- 3 нищенские повреждённые копии с потолком Конденсации Ци/ущербного Основания;
- 3 достижимых смертных или духовных писания с полноценным владельцем, происхождением и acquisition arc;
- 2 высоких наследия, существующих в первой провинции как носитель, глава, слух и долгосрочная цель, но не гарантированный loot;
- 10 значимых NPC имеют собственные concrete scripture profiles четырёх grades; профиль NPC не означает, что каждое писание доступно игроку или требует отдельного полного family ruleset.

После M8 число concrete scriptures расширяется до 18 только при доказательстве, что охота, совместимость и смена пути уже интересны. Procedural generation меняет копию и provenance, но не grade/ceiling/core laws.

## 4. Techniques and stance coverage

| Tactical role | Count | Minimum counters/tells |
|---|---:|---|
| Movement | 3 | root, light, sinew injury, range lock |
| Guard/reaction | 4 | break, feint, resource drain, delayed hit |
| Setup/resource | 3 | interruption, terrain denial, pressure |
| Direct attack | 4 | guard, range, suppression, recovery window |
| Control/observation | 3 | concealment, speed, alternate tell |

Некоторые техники имеют две роли; итог 15. Каждый method получает минимум два viable stance patterns, но универсальные techniques создают cross-family vocabulary.

## 5. NPC content budget

### 5.1 Significant cast

10 cores from `VERTICAL_SLICE.md`: Mei An, Lin Shuo, Qiao Fen, Elder Shen Ru, Wei Nuo, Yan Bo, Cao Lian, Su Nian, Luo Sen, Gao Rui.

Для каждого authored минимум:

- goal, fear, boundary, contradiction;
- method/stance or mundane competence;
- 2 possessions/claims with provenance;
- daily schedule and 2 travel intents;
- 3 relationship memories/responses;
- one task role and one story role;
- death/absence continuation;
- one possible cross-life state.

Budget: 8–12 meaningful lines per scene state, not hundreds of ambient barks. Dialogue reuses facts but changes claim/attitude, not synonyms.

### 5.2 Background pools

- 24 family names, 30 given names per locale display rule.
- 8 occupations, 8 goal seeds, 10 trait pair constraints.
- 6 safe background stance kits.
- No background NPC gets full diary until Known/Tracked/Fated promotion.

## 6. Places and transformations

| Place | Authored states | Unique visual/readability requirement |
|---|---|---|
| Reedbank | recovering, clinic center, abandoned | water level, crop health, clinic activity |
| Jadebridge | open market, rationed, sect-controlled | crowd/guard density, market shutters |
| Verdant Reed | reformed, fortified orthodox, split | banners, garden access, outer yard population |
| Siltwood | thriving, blighted, protected | water color, reed density, route marks |
| Dawnspine | open, storm-locked, pilgrimage | sky/light/time cues |
| Quarry | stable, closed, collapsed, worker-run | shaft/brace/heat and labor activity |
| Observatory | sealed, restored, inverted, public array | five-line pattern and active element flow |

Map art remains one light stylized province. Variants should be layer/state changes, not seven new maps.

## 7. Resources and items

### 7.1 Eighteen resource definitions

1. Basic Spirit Stones.
2. Bitter Reed.
3. Clean River Water.
4. Moon Dew.
5. Marsh Resin.
6. Five-Color Diagnostic Stone.
7. Wood Sap Essence.
8. Ember Pearl.
9. Loam Heart.
10. Refined Iron Sand.
11. Deepwater Pearl/Dew.
12. Common Iron Ore.
13. Brace Timber.
14. Burrow Beast Hide.
15. Burrow Beast Marrow.
16. Cooling Moss.
17. Array Ink.
18. Storm Glass.

Every definition names producer, season, consumers, storage decay if any, owner class and alternatives.

### 7.2 Twenty-six item definitions

- 18 resource items/lots above.
- 4 medicines: Meridian Cooling Paste, Reed Fever Draught, Bone-Setting Poultice, Breath-Extending Decoction.
- 2 equipment: Quarry Guard Vest, Reed-Iron Practice Blade.
- 2 evidence/legacy items: First Breach Survey Slate, Forged Entry Seal.

Method chapters/manuals are knowledge-bearing unique items and counted within story/knowledge content, not random loot budget: 6 authored chapter objects.

### 7.3 Twelve recipes

- Alchemy: four medicines.
- Temper/repair: brace, iron sand refinement, guard vest repair, body infusion salve.
- Array/support: five-line diagnostic set, dusk lamp, route ward, suppression seal.

## 8. Enemy archetypes

| Archetype | Source/place | Tactical lesson | Noncombat resolution |
|---|---|---|---|
| Injured Marsh Wolf | migrated ecology/Siltwood | movement/tell, not high power | drive, feed/tag, route change |
| Burrow Guardian | quarry chamber population | guard break, territorial objective | close/lure away |
| Red-Mist Crane | marsh/ridge population affected by breach | range and qi pressure | calm/purify/redirect; never ordinary city spawn |
| Route Thief Pair | persistent actors with stolen permit | ambush, surrender, witness | negotiate, decoy, report |
| Sect Applicant Rival | Qiao/eligible applicant | supervised first-blood, counters | decline/negotiate proof |
| Array Remnant | Observatory authored guardian | pattern, elemental/polarity/body solution | disable/repair/answer trial |

No generic «rogue cultivator» spawns. A hostile cultivator is an actor with goal, method, route and consequence.

## 9. Quests, events and stories

### 9.1 Distribution by place

| Place | Systemic tasks | Event archetypes | Authored beats |
|---|---:|---:|---:|
| Reedbank | 3 | 4 | 7–9 |
| Jadebridge | 3 | 4 | 5–7 |
| Verdant Reed | 4 | 5 | 10–12 |
| Siltwood | 2 | 3 | 2–4 |
| Dawnspine | 1 | 2 | 3–4 |
| Quarry | 3 | 3 | 5–6 |
| Observatory | 1 long-term | 3 | 7–9 |

Counts overlap: one task/event may use several places. Total remains 12 tasks, 24 archetypes, ≤42 authored beats.

### 9.2 Repetition protection budget

- 8 ambience archetypes, batchable.
- 6 opportunity/danger archetypes.
- 4 relationship archetypes.
- 3 combat incident archetypes.
- 2 faction/world archetypes.
- 1 authored climax carrier.

An archetype may repeat only after source state changes. Wording variants do not reset repetition.

## 10. Breakthrough, injuries and tribulation

### 10.1 Body→Qi content

Three method rituals share one `BreakthroughPlan` system. Each has:

- 4 hard requirements;
- 3 optional preparation categories;
- 3 approaches;
- 4 outcome bands (clean, success+flaw, recoverable fail, lethal risk);
- 3 visual/audio method variants.

### 10.2 Conditions

Physical: skin tear, sinew strain, bone crack, organ bruise, marrow chill, exhaustion.  
Qi/mind: minor blockage, heat deviation, cold stagnation, polarity turbulence, elemental impurity, memory echo.

Each condition changes at least two systems and has diagnosis/treatment/progression.

### 10.3 Tribulation boundary

No playable heavenly tribulation. Reed Breach can foreshadow targeted backlash for a deviant breakthrough, but calling it full tribulation would dilute later realm identity.

## 11. Visual archetypes

| Group | Count | Reuse strategy |
|---|---:|---|
| Significant NPC portraits/silhouettes | 10 | 2 condition overlays, 1 aging variant later; no recolor-only identity |
| Background humanoid silhouettes | 3 | occupation props/colors constrained by place |
| Beast silhouettes | 3 | wolf, burrow guardian, crane; condition overlay |
| Array/remnant | 1 | state-driven five-element layers |
| Place markers | 7 | type shape + state ring; services inside panel |
| Item icon families | 8 | herb, liquid, mineral, essence, medicine, equipment, knowledge, evidence |

Total archetypal sets = 18 when significant portraits count as individual authored assets. QML vector/code-native visuals may remain for prototype; bitmap replacement follows readability tests.

## 12. Animation and sound budget

### 12.1 Eight animations

1. Priority alert/pause arrival.
2. Map travel interpolation and arrival.
3. Technique windup/tell.
4. Hit/guard/reaction feedback.
5. Method resource transition (element/polarity/stress).
6. Breakthrough transformation.
7. Place-state change overlay.
8. Death → world-skip → rebirth transition.

Method/color variants reuse timing and state contract. No cosmetic animation may hide resolver timing.

### 12.2 Fourteen cues + seven ambiences

- 4 notification priorities.
- 3 combat cues: tell, impact, guard/counter.
- 3 cultivation cues: stable, warning, deviation.
- 2 breakthrough/death cues.
- 2 task/Chronicle consequence cues.
- One ambience per place; layer changes with pressure/state.

## 13. Authored/procedural/hybrid acceptance

Before adding content, producer records:

1. Missing decision/counter/state the content adds.
2. Which three systems use it.
3. Authored rules and procedural parameters.
4. Provenance/owner/source.
5. Repetition key and visibility.
6. Deterministic test fixture.
7. Content to remove or not create because this item covers the role.

## 14. Expansion gates

- Method family 4 only after three-run action divergence passes.
- Technique 16+ only if a missing tactical role/counter is observed in playtest.
- NPC 11+ full-detail only if current 10 remain memorable and a story role cannot be cast.
- Second sect only after Verdant Reed membership/absence/expulsion all play differently.
- Recipes 13+ only if crafting decisions are used voluntarily, not because quest hard-requires them.
- Second province only after all first-province end states and second-life variations are stable.
