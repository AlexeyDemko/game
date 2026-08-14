# Heavenly Flow — Systems Design Specification

Версия: 1.0  
Scope: первая провинция Нижнего мира; архитектура допускает девять realm, но vertical slice реализует Body Refinement и начало Qi Condensation.

## 1. Общий контракт глубины

### 1.1 Единица игры

Минимальная содержательная единица — не event text и не reward, а `Situation`:

```text
Situation = cause + source + actors + place + time + eligibility
          + known/unknown stakes + available choices + resolver
          + immediate effects + scheduled consequences + Chronicle links
```

Любое действие игрока — `Command` с preview, стоимостью времени и reason codes. Любой результат — `Outcome`, который меняет устойчивое domain state. UI не рассчитывает правила.

### 1.2 Типы состояния

- `Definition`: неизменяемый authored/hybrid контент со stable string ID.
- `EntityState`: уникальный instance в мире — actor, item, stock, place, sect, story.
- `KnowledgeState`: что конкретный actor/игрок знает и насколько уверен.
- `IntentState`: цель, plan, task, travel и ожидаемый результат.
- `SituationState`: candidate/pending/resolving/resolved/cancelled.
- `CausalRecord`: ссылки cause → decision → outcome → consequence.

### 1.3 Матрица ключевых влияний

| Источник | Влияет на | Направление влияния |
|---|---|---|
| Realm | тело, qi capacity, travel, threat, place access, lifespan | Открывает новые правила и верхние пределы, не только multiplier |
| Foundation | breakthrough, deviation, combat resilience, method evolution | Качество подготовки определяет надёжность и необратимые варианты |
| Meridians | cultivation routes, qi flow, wounds, technique costs | Топология и состояние ограничивают методы и stance |
| Main method | sessions, resources, nodes, event choices, combat expression | Определяет ежедневное поведение и условия роста |
| Method nodes | economy, locations, techniques, breakthrough | Открывают действия/правила и закрывают несовместимые ветви |
| Techniques/stance | combat, travel, social reputation, mastery | Создают тактику и узнаваемый стиль actor |
| Body/soul/mind | cultivation compatibility, wounds, stories, threat | Три разных вектора силы и уязвимости |
| Injuries/deviation | sessions, combat, travel, NPC care, economy | Меняют допустимые риски и создают задачи лечения |
| Environment/five elements | sessions, resources, crafting, events, seasons | Место и время становятся инструментом опытного игрока |
| Places/travel | schedules, event eligibility, economy, witnesses | География создаёт opportunity cost и контекст |
| Resources/economy | methods, crafting, sect duties, conflict, crime | Ограниченный stock связывает цели мира |
| Crafting/alchemy | breakthrough, wounds, equipment, specialists | Превращают подготовку и знания в материальное преимущество |
| NPC/relationships | quests, combat, shops, mentorship, stories | Люди становятся путями доступа и носителями последствий |
| Sects/reputation | access, methods, duties, law, markets, war | Социальная структура задаёт возможности и обязательства |
| Event Director | все resolver-системы и Chronicle | Только отбирает допустимую ситуацию; не симулирует outcome сам |
| Combat | wounds, ownership, law, relations, sects, stories | Перераспределяет состояние и запускает последствия |
| Death/rebirth | world time, NPC memory, legacy, story casting | Продолжает причинность между жизнями |
| Chronicle | knowledge, goals, UI, testing | Делает причинность читаемой и проверяемой |

## 2. Cultivation, realm и breakthrough

### 2.1 Назначение

Превратить культивацию из пассивной шкалы опыта в планирование состояния тела, meridians, метода, окружения и риска.

### 2.2 Player fantasy

Игрок не «гриндит XP», а изучает закон своего Пути, готовит сосуд, выбирает момент и совершает преобразование, которое меняет доступные действия.

### 2.3 Текущая проблема

`progress` автоматически растёт; breakthrough — probability roll; major realm может уменьшить stats; место и метод влияют преимущественно процентами; foundation и meridians отсутствуют.

### 2.4 Состояния и данные

```yaml
CultivationState:
  realm_id: realm.body_refinement
  sublevel: 1..9
  progress: 0..100
  vessel:
    skin: 0..100
    sinew: 0..100
    bone: 0..100
    organs: 0..100
    marrow: 0..100
  meridians:
    opened: [meridian_id]
    blocked: [meridian_id]
    strain_by_id: {id: 0..100}
    topology_id: optional
  foundation:
    stability: 0..100
    purity: 0..100
    coherence: 0..100
    grade: cracked|common|sound|superior|perfect|deviant
  qi:
    current: number
    capacity: number
    pressure: 0..100
    impurities: {element_id: number}
  conditions: [injury_id, deviation_id, fatigue_id]
  breakthrough_plan_id: optional
```

### 2.5 Доступные действия

- запланировать cultivation session на 2/4/8/12 часов;
- выбрать focus: progress, insight, purification, meridian, healing, method state;
- выбрать environment/station/support item/mentor;
- остановить сессию при warning threshold;
- обследовать foundation/meridians доступным знанием;
- подготовить breakthrough plan и выбрать safe/balanced/desperate approach;
- отложить breakthrough и укрепить bottleneck.

### 2.6 Правила realm

| Realm | Новая системная задача | Что открывает | Цена ошибки |
|---|---|---|---|
| 1. Body Refinement | Подготовить пять слоёв сосуда и выдерживать нагрузку | Physical actions, first meridians, basic stance | Травма, scar, organ weakness |
| 2. Qi Condensation | Построить замкнутую meridian topology и управлять давлением | Qi techniques, sustained effects, flight-assisted travel | Blockage, leakage, deviation |
| 3. Foundation Establishment | Выбрать 3–5 pillars из метода, связей, vows и опыта | Stable domain rules, sect authority, artifact bonding | Cracked foundation, locked branch |
| 4. Golden Core | Сжать внутренний закон; качество зависит от накопленной coherence | Core aspect, area influence, longevity | Core flaw, permanent affinity loss |
| 5. Nascent Soul | Отделить soul-aspect и сохранить identity | Remote perception, soul techniques, possession defense | Memory fracture, karmic vulnerability |
| 6. Spirit Severing | Осознанно отсечь attachment или превратить его в Dao anchor | Law-breaking actions, higher realm gates | Потеря связи/части identity |
| 7. Dao Domain | Сделать личный закон локально реальным | Terrain/domain combat and settlement transformation | Backlash, faction fear, domain collapse |
| 8. Tribulation Crossing | Выдержать targeted heavenly trials по накопленным contradictions | Near-immortal body/soul, world-scale influence | Final death, shattered legacy |
| 9. Ascendant Gate | Решить, что унести и что оставить миру | Ascension or chosen world-bound ending | Необратимое завершение линии |

В production первой провинции полноценно реализуются realms 1–3; 4 служит далёкой целью/финалом провинции. Остальные — design constraints, а не backlog обещаний.

### 2.7 Формулы и псевдоформулы

```text
SessionGain = Hours × RealmBaseRate
              × QiAvailability(known environment)
              × MethodFit(method state, focus)
              × VesselEfficiency
              × Attention
              × (1 - FatiguePenalty)

SessionRisk = MethodInstability + QiPressure + EnvironmentMismatch
              + InjuryLoad + DurationLoad
              - Preparation - MentorSupport - SafeFacility

FoundationScore = 0.25×VesselReadiness
                + 0.25×MethodIntegrity
                + 0.20×MeridianCoherence
                + 0.15×RelevantInsight
                + 0.10×EnvironmentFit
                + 0.05×Social/FormationSupport
                - PermanentFlawPenalty
```

Preview показывает диапазон, потому что часть environment/actor knowledge может быть неизвестна. RNG меняет outcome внутри публичной risk category, но не подменяет requirements.

Foundation grade — не голый multiplier:

- Cracked: один pillar slot закрыт; deviation events разрешены.
- Common: базовые действия realm.
- Sound: один дополнительный method evolution choice.
- Superior: сохраняется один prepared state после нефатального провала.
- Perfect: уникальная authored branch, но требует высокой opportunity cost.
- Deviant: сильное rule exception + социальная/телесная цена.

### 2.8 State machine

```text
Unprepared
  -> SessionPlanned
  -> Running
      -> Completed -> Progress/BottleneckUpdated
      -> Warning -> Continue | ReduceLoad | Stop
      -> IncidentPending -> Resolved -> Running/Ended
  -> BreakthroughReady
  -> PlanPrepared
  -> RitualPending
      -> Success -> RealmTransformation -> Stabilizing
      -> Partial -> Injury/Flaw/NewTask
      -> Failure -> Recovery/Death
  -> StableRealm
```

### 2.9 Связи

Method выбирает значимые environment/resources; place задаёт qi/element/safety; economy поставляет support; NPC даёт mentor/formation; injury меняет risk; combat проверяет vessel/qi; sect открывает facilities; breakthrough создаёт story/world reaction.

### 2.10 UI и объяснение

- Session preview: время, известный gain range, risk tier, contributing rules и неизвестные факторы.
- Foundation panel: не одна цифра, а 5 компонентов и bottleneck.
- Breakthrough dossier: requirements met/missing, три подхода, possible consequence categories.
- После сессии: planned vs actual и rule breakdown.
- Major transformation имеет отдельную сцену; время всегда paused.

### 2.11 Источники контента

Authored realm rules, injuries и breakthrough approaches; hybrid method/environment interactions; procedural only для параметров конкретной травмы, погоды и quality внутри допустимого диапазона.

### 2.12 Пример

Yin–Yang player планирует 8 часов на рассвете в Moonwell Garden. Yin=74, Yang=31; смена фазы через два часа. Safe preview: до перехода копить Yin только 2 часа, затем switch action. Продолжение без switch создаёт turbulence. Игрок может провести shorter session, позвать Mei An как observer или рискнуть ради rare Dusk Insight.

### 2.13 Edge cases

- Session пересекает travel/story deadline: план блокируется или явно включает interruption.
- Environment меняется по ходу: warning обновляет preview, не применяет скрытый штраф.
- Actor умер во время pending breakthrough: ritual outcome отменён, costs остаются по definition.
- Max progress при unmet bottleneck: progress не копится бесконечно; action направляется на bottleneck.

### 2.14 Эксплойты

- Микросессии для бесплатного insight: startup cost и diminishing repetition.
- Save scumming: outcome RNG stream фиксируется при создании ritual; load не reroll.
- Идеальный room один раз навсегда: seasons, wear, stock and social access создают upkeep, но без random invalidation.
- Debug auto-breakthrough исключён из telemetry/achievements.

### 2.15 Тесты

Monotonic realm stats; deterministic session; requirement gates; preview category contains outcome; no gain beyond bottleneck; environment mismatch explained; method divergence; failure consequences persist.

### 2.16 Definition of Done

Три starter methods завершают Body Refinement разными последовательностями; игрок до outcome называет главный риск; major breakthrough не уменьшает базовые параметры; минимум 70% sessions требуют содержательного выбора, а не повторения last action.

### 2.17 Технические изменения

Новые `CultivationState`, `CultivationSession`, `BreakthroughPlan`, `ConditionState`; `CultivationSystem` становится pure preview/resolve service; QML вызывает commands через bridge; старые `progress/stage/sublevel` мигрируются.

### 2.18 Не входит в первую версию

Realms 4–9, group formations, user-designed meridian graph, сотни pills, complex weather simulation.

## 3. Основные cultivation methods

### 3.1 Назначение

Сделать главный метод идентичностью культиватора: он меняет resource loop, schedule, места, event actions, breakthrough и combat expression.

### 3.2 Player fantasy

«Мой Путь — не редкость книги, а способ жить и решать проблемы; его изъян стал частью моей истории».

### 3.3 Текущая проблема

Три метода имеют одинаковые `refinements`, insight без consumer и один multiplier. Method UI обещает дерево, которого нет.

### 3.4 Состояния и данные

```yaml
MethodInstance:
  id: actor-scoped stable id
  definition_id: method.five_elements.fragmented
  grade: disgraced|restored|personal|deviant|orthodox
  chapter_states: {chapter_id: missing|rumored|owned|integrated|rejected}
  node_choices: {node_id: option_id}
  flaw_states: {flaw_id: dormant|active|mastered|transformed}
  insight_by_principle: {principle_id: number}
  resources: method-specific meters
  vows: [vow_state]
  lineage: creator/teachers/copied_from
```

### 3.5 Доступные действия

Practice, inspect, seek chapter, compare teaching, integrate resource, choose node, respec only through authored transformation, use method action in event/combat/place, teach/transcribe, restore/corrupt/personalize.

### 3.6 Правила

Authored core задаёт state machine и 7–9 nodes. Procedural variation может менять потерянную chapter, provenance, one secondary affinity, teacher commentary и resource quality — но не заменяет node effect. У каждого node 2–3 mutually exclusive options. Полноценный node обязан открыть действие, изменить правило, eligibility, consequence или серьёзный trade-off.

### 3.7 Формулы

У метода нет общего `cultivation_multiplier`. Он возвращает модификаторы правил:

```text
MethodRuleSet.evaluate(SessionContext) ->
  allowed_actions, conversions, thresholds, risks, insights, event_tags

MethodIntegrity = integrated_required_chapters
                + mastered_flaw
                + coherent_node_links
                - contradictions
```

Числовые modifiers допустимы только как вторичный параметр нового поведения, например conversion 3 Wood → 2 Fire вместо открытия ещё одного +5%.

### 3.8 State machine

```text
Disgraced -> FlawDiscovered
  -> RestoreOrthodoxChapter -> RestoredLineage
  -> PersonalInsight -> PersonalVariant
  -> ExploitFlaw -> DeviantVariant
Each realm: Bottleneck -> NodeChoice -> PracticeProof -> Integrated
Final province: LowerWorldCompletion -> preserve | transcend | sacrifice method
```

### 3.9 Связи

Минимум: cultivation, resources, places, combat techniques, NPC teachers, sect law, quests/stories, breakthrough, reputation.

### 3.10 UI

Method diagram показывает current state и причинные links. Перед node choice: новое действие, изменённые rules, закрываемая branch, upkeep/risk, примеры мест и событий. Flaw всегда рядом с beneficial exception.

### 3.11 Источники контента

Первая провинция: 3 authored families, hybrid damaged variants. Полный Нижний мир после proof: 6 families. Long-term ceiling: 10 authored families + 2 secret/deviant, не 100 procedural names.

Важно: **family — не само наследие**. Five Elements, Yin–Yang и Precious Body задают механическое семейство, но внутри каждого семейства существуют разные главные писания. Персонаж совершенствуется ровно по одному основному писанию; боевые приёмы, движения и заклинания являются отдельным слоем и не заменяют его.

### 3.11.1 Иерархия главных писаний

```yaml
PrimaryScripture:
  definition_id: scripture.five_elements.broken_market_copy
  family_id: five_elements
  grade: scrap|mortal|spirit|earth|heaven|immortal
  completeness: 0..100
  realm_ceiling: body|qi_condensation|foundation|golden_core|nascent_soul|unbounded
  foundation_quality: ruined|shallow|sound|peerless
  power_expression: weak|ordinary|superior|overwhelming
  chapter_states: {chapter_id: missing|rumored|owned|integrated}
  provenance: creator/sect/copy_chain/teacher/previous_owners
  requirements: resources/constitution/vows/place/schedule
  upgrade_routes: restore|replace|derive_personal|deviate
```

| Grade | Типичный потолок | Что это означает в игре |
|---|---|---|
| Обрезок / нищенская копия | Конденсация Ци; иногда ущербное Основание | Медленный и опасный рост, слабое основание, пропущенные главы; старт первой жизни |
| Смертное писание | Основание или дефектное Золотое Ядро | Доступно бродягам и малым школам; путь существует, но верхняя граница реальна |
| Духовное писание | Золотое Ядро / ранняя Зарождающаяся Душа | За такое наследие уже конкурируют кланы, города и внешние ученики сект |
| Земное писание | Зарождающаяся Душа | Редкое полное наследие с сильным основанием и собственными действиями |
| Небесное писание | Преображение Души и выше | Определяет региональных гениев; требует совместимости, клятв и редких условий |
| Бессмертное / Дао-писание | Нет фиксированного потолка Нижнего мира | Уникальный закон, мировые последствия и охота великих сил; не обычный random drop |

Потолок — жёсткое правило, а не текст редкости. Низшее писание может довести героя до своего предела, но не должно тайно масштабироваться вместе с ним. У идеального прохождения плохой техники есть три честных выхода: восстановить утраченные главы и повысить grade, создать личное производное через большую арку либо отказаться от неё и перестроить основание с необратимой ценой. Одна найденная «легендарная книга» не применяется кнопкой: нужны чтение, проверка совместимости, источник первой главы, безопасная смена и последствия для прежнего пути.

Сила зависит не только от realm. При равном realm писание меняет качество основания, доступный объём/чистоту Ци, характер боевого выражения и цену восстановления. Разница заметна, но realm advantage остаётся главным: нищая копия позволяет бороться с такими же бродягами и слабыми зверями, а не честно побеждать гениев бессмертных сект.

### 3.11.2 Контент и охота за наследием

Для Reedfall нужны три ущербных стартовых писания (по одному на текущее семейство), три достижимых полноценных наследия смертного/духовного grade и два высоких писания, которые в первой провинции существуют как доказуемые слухи, владельцы и фрагменты, но не как гарантированная награда. Источники: учитель и вклад в секту, аукцион/чёрный рынок с provenance, опасное место с прежним владельцем, победа или долг перед носителем, редкая сюжетная цепь, наследие прошлой жизни. Gacha может открыть зацепку или фрагмент, но не регулярно выдавать готовый лучший путь.

Процедурная генерация разрешена для названия копии, истории владельцев, пропавшей главы и одного вторичного условия. Grade, потолок realm, core state machine и уникальные ветви проектируются вручную. Это сохраняет ощущение множества техник без генерации сотен пустых синонимов.

### 3.12 Семейства

| Family | Центральное состояние | Поведение | Социальная/мировая связь |
|---|---|---|---|
| Five Elements | пять reservoirs, generation/suppression cycle | сезонный сбор, баланс/доминирование, terrain conversion | element sects, mines/gardens, weather |
| Yin–Yang | два полюса, transition window, turbulence | schedule по времени, накопление/выброс | moon sites, dual teachers, vows of balance |
| Precious Body | body-part temper, stress, scars | нагрузка, heat/quench, лечение | forges, beasts, labor, body schools |
| Sword Heart | intent clarity, oath, edge | мало forms, commitment, counters | duels, reputation, broken vows |
| Dreaming Spirit | dream depth, anchor, memory | уязвимое тело, remote information | ghosts, past lives, secrets |
| Blood-Demon | blood debt, corruption, appetite | быстрый рост через sacrifice and risk | law hostility, black market, victims |
| Beast Transformation | graft slots, instinct, harmony | hunt/contract/shape shift | ecology, beast territories, tamers |
| Karma and Fate | debts, promises, transferred fortune | indirect control, delayed payoff | relationships, Chronicle, rebirth |
| Void-Step | anchors, absence, spatial strain | route shortcuts, storage, evasion | secret places, transport arrays |
| Inner Furnace | heat, toxin, recipe circulation | consume/cook substances in body | alchemy, markets, medical NPC |

### 3.13 Edge cases

Missing required NPC/item must have at least two world-supported alternatives; chapter destruction creates a recovery story, not hard lock; teaching never clones personal insight without compatibility test.

### 3.14 Эксплойты

Node hopping запрещён; respec оставляет scar/cost and Chronicle consequence. Procedural variant cannot roll strictly dominant combination. Method resource cannot be infinitely bought from all hubs.

### 3.15 Тесты

Node anti-facade test; three-build behavior trace; serialization; branch exclusivity; chapter alternatives; AI method compatibility; UI preview matches resolver.

### 3.16 Definition of Done

В blind playtest по журналу действий можно с ≥85% точностью определить выбранный family; минимум половина method decisions меняет маршрут, schedule или social plan; ни один node не является чистым процентом.

### 3.17 Технические изменения

Заменить `CultivationMethod` dataclass registry-driven `MethodDefinition + MethodInstance + MethodRuleSet`; отдельные resolvers по family, общий command/session protocol.

### 3.18 Не входит

Свободный visual scripting метода, бесконечная генерация laws, merge любых families, PvP balance.

## 4. Production-ready method: Fragmented Five Phases Cycle

### 4.1 Fantasy и core loop

Повреждённый метод должен гонять Wood → Fire → Earth → Metal → Water → Wood, но две диаграммы утрачены. Игрок добывает элементальные essences, выбирает anchor, планирует места/сезоны, переводит surplus в следующий reservoir и решает: восстановить цикл, сделать один элемент доменом или превратить излом в неожиданную схему.

Состояние: `reservoir[5] 0..100`, `dominant_element`, `imbalance`, `cycle_links`, `suppression_marks`, `impurity`. Session action `Feed`, `Generate`, `Suppress`, `Purge`, `ResonatePlace`.

### 4.2 Nodes

| # | Выбор | Реальный эффект | Компромисс/проверка |
|---|---|---|---|
| 1. Anchor Phase | Один из 5 элементов | Открывает `Draw <element>` в соответствующих places; первая combat form получает element; anchor reservoir может хранить 140 | Противоположный element cap 70; sect/NPC reactions |
| 2. Missing First Link | Orthodox Diagram / Local Graft / Severed Cycle | Diagram восстанавливает standard generation; Graft позволяет place-resource заменить missing element; Severed превращает разрыв в `Vent` burst | Diagram требует sect access; Graft зависит от ecology; Vent создаёт impurity/witness danger |
| 3. Vessel Shape | Five Lakes / Single River / Furnace Wheel | Five independent reserves и flexible responses; River автоматически передаёт overflow; Wheel сжигает полный цикл ради combat charge | Lakes требуют micromanagement; River уязвим к blockage; Wheel расходует rare essence |
| 4. Control Excess | Suppression Seal / Gift to Land / Embrace Mutation | Seal открывает tactical counter element; Gift меняет place element/репутацию; Mutation создаёт personal hybrid effect | Seal требует technique slot; Gift теряет ресурс; Mutation вызывает deviation/social suspicion |
| 5. Seasonal Concord | Pilgrim Calendar / Portable Array / Predatory Harvest | Forecast and bonus action at seasonal sites; deploy limited array; steal element from target/event | Time opportunity cost; crafted upkeep; hostility/ecology damage |
| 6. Combat Expression | Generating Stance / Conquering Stance / Empty Phase Feint | Actions chain and reduce next cost; suppression counters known element; once/round omit phase to evade then destabilize | Разные counters; locked stance identity |
| 7. Foundation Blueprint | Five Pillars / Sovereign Element / Living Landscape | Foundation needs five world proofs; domain single element; bind one changed place as pillar | Breadth vs specialization vs place dependency |
| 8. Lower World Completion | Perfect Cycle / Heaven-Defying Broken Cycle / Province Concord | Stable cross-element conversion; intentionally reverse one link for unique rule; province ecology participates in breakthrough | Perfect needs all chapters; broken attracts tribulation; concord ties fate to region |

### 4.3 Ресурсы и места

Wood Sap (spirit garden), Ember Pearl (forge/demonic ash), Loam Heart (farms/earth shrine), Refined Iron Sand (mine), Moon/Deepwater Dew (night wetland/well). Essences существуют в ledgers независимо от метода. Любой missing element имеет минимум три routes: production/trade, relationship service, risky expedition/theft.

### 4.4 Риски и бой

Imbalance >35 открывает minor deviation; >60 блокирует generation и может повредить associated meridian. В бою stance читает реально накопленные reservoirs; нельзя бесплатно сменить element. Enemy scouting показывает known affinity, поэтому suppression — знание, а не угадывание.

### 4.5 Breakthrough Body → Qi

Requirements: vessel average ≥65, 5 opened meridians, выбранная topology, method integrity ≥2 links, imbalance <35 (кроме Broken Cycle), один world proof. Approaches: five-site procession (safe/time), sect array (cost/reputation), single-night internal cycle (fast/high deviation).

### 4.6 Финал провинции

- Perfect Cycle stabilizes region after climax and earns orthodox invitation.
- Broken Cycle consumes the disaster’s reversed ley line and becomes feared deviant lineage.
- Province Concord saves one place permanently but future incarnations inherit its elemental debt.

## 5. Production-ready method: Faded Yin–Yang Turning Art

### 5.1 Fantasy и core loop

Метод чередует накопление холодного/скрытого Yin и активный расход Yang. Его утраченная dusk-transition diagram делает момент переключения опасным. Игрок планирует время, освещение, состояние тела и социальные пары; сила рождается не из равенства, а из управляемого перехода.

Состояние: `yin`, `yang`, `polarity`, `transition_window`, `turbulence`, `paired_anchor_id`, `sun/moon marks`. Actions: `Accumulate`, `Turn`, `Discharge`, `Still`, `Mirror`, `ShareBreath`.

### 5.2 Nodes

| # | Выбор | Реальный эффект | Цена |
|---|---|---|---|
| 1. First Polarity | Yin-first / Yang-first | Стартовый session и combat opener; разные доступные night/day actions | Противоположная фаза initially unstable |
| 2. Lost Dusk | Recover Diagram / Borrow a Partner / Force the Turn | Safe dusk transition; partner can absorb turbulence; manual action turns anytime | Sect/quest; relationship obligation; injury risk |
| 3. Storage | Twin Seas / Pendulum Heart / Empty Mirror | Две capacities; momentum grows on exact alternation; reflection stores last external effect | Capacity; strict schedule; limited charges/unknown effects |
| 4. Turbulence | Dissipate / Refine / Weaponize | Rest action removes it; convert to insight at dawn; combat burst/deviation | Time; narrow timing; damage and law suspicion |
| 5. Social Principle | Paired Cultivation / Solitary Eclipse / Ten-Thousand Reflections | Partner compatibility actions; solo rare eclipse windows; learn small echoes from many relationships | Dependence; calendar rarity; shallow but broad bonds |
| 6. Combat Expression | Moon Guard / Solar Release / Turning Counter | Barrier builds in Yin; Yang spends stored force; switch polarity after enemy action to counter | Defense/offense/timing identity |
| 7. Foundation | Balanced Gates / Dominant Sun-Moon / Living Pair | Two equal pillars; one 70/30 dominant rule; relationship becomes foundation anchor | Stability vs specialization vs social vulnerability |
| 8. Lower World Completion | Perfect Revolution / Eternal Eclipse / Human Concord | Autonomous safe cycle; permanent twilight rule; share breakthrough with partner/descendant | Less burst; world anomaly; intertwined fate |

### 5.3 Места, события и бой

Moonwell, dawn ridge, furnace noon, shaded city archives and seasonal eclipse all create different windows. Event options include cooling angry negotiation, storing poison as Yin, exposing hidden actor with Yang, or taking someone’s turbulence. Combat uses displayed polarity and forecasted next turn; counterplay can delay, blind or force transition.

### 5.4 Risks и breakthrough

Turbulence 30/60/90 maps to warning/minor deviation/major meridian burn. Body→Qi requires two polarity meridians, three successful transitions in different contexts, chosen storage and either partner trust ≥ threshold or solitary proof. Forced approach can succeed but records `Dusk Scar`, which later authored scenes use.

### 5.5 Финал провинции

Revolution restores the original line; Eternal Eclipse uses regional calamity to make the flaw a domain; Human Concord makes an NPC lineage/co-cultivator part of the legacy and can continue after player death.

## 6. Production-ready method: Tarnished Precious Body Sutra

### 6.1 Fantasy и core loop

Тело становится артефактом через material, load, heat, impact, recovery and quench. Дешёвая копия перепутала порядок tempering, поэтому без диагностики кожа твердеет раньше sinew и передаёт нагрузку органам. Игрок выбирает, какие части развивать, какую боль принять и когда лечиться.

Состояние: пять body parts, `temper`, `stress`, `damage`, `material_affinity`, `scar`, `heat`, `recovery_debt`. Actions: `Load`, `Infuse`, `Heat`, `Quench`, `Recover`, `ReforgeScar`, `ConsumeBeastEssence`.

### 6.2 Nodes

| # | Выбор | Реальный эффект | Цена |
|---|---|---|---|
| 1. First Temper | Skin / Sinew / Bone | Открывает соответствующее physical action и combat defense/mobility/guard break rule | Остальные parts получают больше transferred stress |
| 2. Crooked Order | Correct Manual / Counter-Temper / Keep the Error | Safe required order; action uses opposite temperature to rebalance; overhardened skin reflects first hit but injures organs | Chapter access; facility/time; persistent self-damage risk |
| 3. Material Doctrine | Metal / Jade / Beast | Mine/forge infusion; purity/fracture; trophy graft and instinct | Weight/conductivity; rarity; beast hostility/identity |
| 4. Pain | Anesthetize / Read Pain / Feed on Pain | Medical support allows longer safe session; warnings reveal exact stress; stress becomes temporary combat fuel | Cost; slower; temptation to self-harm |
| 5. Recovery | Medicinal Baths / Active Recovery / Molting | Alchemy treatment; labor/travel heals specific stress; shed damaged layer after long downtime | Stock; schedule; temporary vulnerability |
| 6. Combat Expression | Mountain Guard / Breaking Step / Living Weapon | Stable guard and intercept; movement converts momentum; body part becomes attack form | Slow; stress spike; injury disables move |
| 7. Foundation | Fivefold Vessel / Immortal Bone / Hundred Scars | All parts threshold; bone pillar and artifact bond; named scars become abilities | Breadth; specialization; social/health cost |
| 8. Lower World Completion | Precious Vessel / Beast-Jade Chimera / Unbroken Mortal | Restore artifact-body; combine rare beast/jade traits; reject immortality shortcut and gain anti-suppression | Resource intensive; identity/law hostility; slower cultivation |

### 6.3 Места, экономика и бой

Mines supply ore but add labor opportunity; city forge controls heat facility; hot spring supports quench; healer owns bath recipe; beast territory offers dangerous material. Combat wound targets actual body parts. Broken sinew disables movement technique; organ damage caps session duration; tempered bone resists guard break. Враг может видеть внешнюю skin, но не inner state без technique.

### 6.4 Risks и breakthrough

Stress is not HP. >70 on a part creates warning; 100 converts to injury/scar. Repeating safe lowest load stops producing proof. Body→Qi requires chosen foundation parts, average relevant temper ≥65, no untreated major organ injury, one true load test, one quench and a meridian-boring ritual. Desperate breakthrough can use recent combat trauma as load proof, risking permanent flaw.

### 6.5 Финал провинции

Precious Vessel becomes orthodox artifact-body; Chimera ties player to the fate of a regional beast; Unbroken Mortal survives sect suppression and creates a legacy technique usable by ordinary descendants.

## 7. Combat techniques and stances

### 7.1 Назначение

Дать игроку компактную тактическую сборку, в которой метод определяет ресурс/ограничения, а техники — конкретные действия и ответы.

### 7.2 Player fantasy

Игрок наблюдает противника, собирает узнаваемую стойку и побеждает не редкостью карточек, а совместимостью темпа, дистанции, защиты и метода.

### 7.3 Текущая проблема

Техника — набор процентов и один автоматически используемый strongest move. Три active slots не образуют stance; AI всегда применяет доступный strongest skill; element identity определяется keywords в тексте.

### 7.4 Состояния и данные

```yaml
TechniqueDefinition:
  id: technique.reed_swaying_exhale
  roles: [opener, control]
  ranges: [near]
  costs: {qi: 6, method_resource: optional, stress: optional}
  tempo: {windup: 1, recovery: 1, cooldown: 2}
  requirements: [rule predicates]
  effects: [typed effect modules]
  counters: [effect tags]
  tells: [observable cues]
TechniqueMastery:
  rank: 0..5
  proofs: [use conditions achieved]
  chosen_masteries: [option IDs]
Stance:
  opener: technique_id
  actions: 3 technique IDs
  reaction: technique_id
  movement: technique_id
  finisher: optional
  policy: player-authored conditional priorities
```

### 7.5 Действия

Learn, observe, practice, slot, set opener/reaction, define 3–5 readable conditions, inspect compatibility, execute manually in important battles or auto-resolve by saved policy, copy only observed/public fragment.

### 7.6 Правила

- Cultivation method ≠ combat technique. Method supplies resource/conversions and compatibility; technique supplies action.
- Slice stance: 1 opener + 3 core + 1 reaction + 1 movement; finisher unlocks at Qi Condensation.
- Active form resolves typed effects; passive mastery changes conditional behavior, never only `+5%`.
- Technique can be unavailable due to range, qi, cooldown, injured body part, polarity/reservoir or tell/counter state.
- Compatibility is explicit links: produces/consumes tags, shared body requirement, method conversion, conflict.

### 7.7 Формулы

```text
ActionTempo = windup + recovery - stance reductions + condition penalties
QiCost = base cost + pressure surcharge - valid method conversion
MasteryXP = proof difficulty × novelty × stakes; repeated safe dummy use -> diminishing 0
Compatibility = produced_tags consumed by later actions - conflicts - overloaded requirement
```

### 7.8 State machine

`Unknown → Rumored → Observed → FragmentKnown → Learned → Practiced → MasteryChoice → Personalized`; in combat `Ready → Windup → Resolve/Interrupted → Recovery → Cooldown → Ready`.

### 7.9 Связи

Method resources, meridian/body injury, NPC teachers/observation, sect library, crafting weapon, combat threat, Chronicle reputation and relationship duels.

### 7.10 UI

Stance builder uses roles and a small timeline, not deck grid. Compatibility panel lists concrete chains: «Moon Guard creates Guarded; Turning Counter consumes Guarded after enemy hit». Enemy dossier separates known tells from guessed/unknown slots.

### 7.11 Источники контента

12–18 authored techniques in slice; hybrid mastery variants; procedural generation only recombines approved effects for background NPCs and cannot create player manuals until validated.

### 7.12 Пример

Yin stance: Moon Guard → wait for heavy tell → Turning Counter changes polarity → Solar Release. Противник с feint может заставить потратить reaction; игрок меняет policy after observation.

### 7.13 Edge cases

Missing weapon disables weapon action but policy falls back to named action; tied speed resolves seeded initiative; unavailable reaction never silently consumes resource; auto policy cannot use hidden information.

### 7.14 Эксплойты

Mastery farming suppressed by novelty/stakes; instant stance swap only outside pending combat; scouting cannot reveal private slots without observation/relationship technique; incompatible negative percentages capped and explained.

### 7.15 Тесты

Typed effect contract, action availability, policy determinism, reaction timing, injury disabling, method resource use, AI knowledge parity, every technique has counter/tell/use case.

### 7.16 Definition of Done

Каждая из 12 slice-techniques имеет role, tell, counter, typed effect и минимум две meaningful stance links; минимум три viable builds на method; player can predict why an action did/not fire.

### 7.17 Технические изменения

Заменить `TechniqueMove` на `TechniqueDefinition + TechniqueState`; effect module registry; `CombatPolicy`; bridge preview and stance commands; legacy one-move techniques migrate to default role.

### 7.18 Не входит

Большие decks, PvP, manual control каждой фоновой NPC-схватки, сотни generated skills, real-time action combat.

## 8. Combat and threat model

### 8.1 Назначение

Разрешать конфликт честно, разборчиво и с устойчивыми последствиями; сила realm должна быть надёжной, но preparation/counterplay — значимой.

### 8.2 Player fantasy

«Я понял, почему начался бой, оценил угрозу, подготовил стойку и принял риск. Победа/поражение изменила людей и мир».

### 8.3 Текущая проблема

Бой стартует и заканчивается в tick; beast масштабируется к player; realm formula регрессирует; defender/skill AI прост; город не реагирует; persistent HP — почти единственная wound-модель.

### 8.4 Состояния и данные

`CombatIncident` хранит initiator, cause, objective, place, participants, sides, witnesses, law context, surprise, escape routes, known threat range, choices and deadline. `CombatState` хранит range band, initiative, guard, qi/typed method resources, statuses, body-part wounds, action timeline. `CombatOutcome` хранит achieved objectives, surrender/escape/casualties, ownership transfers, testimony, law/faction/relationship changes.

### 8.5 Действия

До боя: inspect, talk, pay/concede, withdraw, call aid, choose terrain, set stance. В бою важных incidents: выбрать/изменить policy, spend limited intervention, flee/surrender. После: mercy, execute where legal/possible, claim/return loot, treat, report/conceal.

### 8.6 Правила threat и power budget

Realm создаёт неснижаемый baseline. Sublevel, foundation, condition, equipment, stance и information распределяют budget, но не отменяют realm без маркированного exceptional rule.

| Realm | Baseline combat budget | Sublevel 1–9 band | Fair lower-realm win ceiling |
|---|---:|---:|---:|
| Body Refinement | 100 | 100–180 | — |
| Qi Condensation | 240 | 240–420 | BR9 ≤20% без exception |
| Foundation | 520 | 520–900 | QC9 ≤15% |
| Golden Core | 1050 | 1050–1800 | Foundation9 ≤10% |
| Nascent Soul | 2100 | 2100–3600 | GoldenCore9 ≤8% |

Budget allocation is not a displayed «power level» replacing stats. It generates monotonic caps/floors for vitality, offense, defense, qi throughput and control resistance; encounter validator uses range.

Allowed exceptional explanations for upset:

- known hard counter and fully exploited tell;
- major untreated injury/deviation;
- realm suppression with visible source;
- artifact above owner’s realm with cost/provenance;
- prepared ambush/trap and surprise;
- special life-form tag with dossier clue;
- incorrect player intelligence, explicitly marked uncertain.

#### 8.6.1 Лестница угроз и контраст сил

Принцип Mount & Blade: Pendor адаптируется как **контраст устойчивых сил мира**, а не как копирование фракций или армейного управления.

| Tier | Роль в первой провинции | Примеры | Требуемый ответ |
|---|---|---|---|
| T0 — destitute | первая победа и обучение tells | голытьба, истощённый бродяга, раненый молодой зверь | позорная техника достаточна при нормальном состоянии |
| T1 — local | повседневный риск | сборщики дани, болотный волк, одиночка Body Refinement | stance, лечение или выгодная местность |
| T2 — organized | первая стена билда | банда с ролями, взрослая стая, outer patrol | нормальная техника, союзник, ловушка или отступление |
| T3 — elite | социальная и системная асимметрия | гений секты, кадровые культисты, редкий духовный зверь | подготовленный counterbuild и цена победы; часто переговоры |
| T4 — regional | долгосрочная цель жизни | старший герой, демоническая героиня, владыка популяции | группа, наследие, политика и несколько систем подготовки |
| T5 — calamity | движущийся мировой кризис | Red Mist host/бедствие провинции | региональная коалиция или изменение мира, не обычный grind |

Каждый tier имеет стабильный ecological/faction source, состав, тактику, tells, loot ceiling и социальный контекст. Мир не масштабирует его к герою. Encounter Director обязан иногда показывать недостижимые силы из безопасного наблюдения; это создаёт цель, а не дешёвую смерть. Техника и realm открывают право реально оспаривать следующий tier, но не удаляют слабые группы из мира.

### 8.7 Формулы и числовые примеры

```text
RealmBudget = table[realm] × (1 + 0.075 × (sublevel - 1))
PreparedBudget = RealmBudget × FoundationFactor(0.85..1.15)
                 × ConditionFactor(0.45..1.00)

AttackScore = allocation.offense + technique power + valid setup
DefenseScore = allocation.defense + guard + reaction - exposed
Damage = max(1, AttackScore × action coefficient
             × 100/(100 + effective defense)
             × range/condition multipliers)

ThreatRatio = known enemy PreparedBudget / own PreparedBudget
Forecast = trivial <0.55, favorable <0.85, even 0.85..1.18,
           dangerous 1.18..1.55, overwhelming >1.55
```

| Сценарий | Параметры | Ожидаемый результат |
|---|---|---|
| Равные | BR5 138 vs BR5 141, neutral terrain | 45–55% win band; stance/tells decide |
| +1 major realm | BR9 180 vs QC1 240, fair | QC wins 80–95%; BR gets clear overwhelming/dangerous warning |
| Max BR vs early QC | BR9 perfect foundation 207 vs QC1 cracked/injured 184 | BR may win 55–65%; exception breakdown shows foundation + injury |
| Counterbuild | BR9 180 + perfect anti-channel trap vs QC1 240, known linear technique | BR can reach 45–60%, but spends trap/resource and surprise |
| Ambush | Equal 150/150; defender surprised -25% first 2 tempo units | Ambusher 65–75%; alert says intelligence/terrain caused swing |
| Spirit beast | Ecological Tier BR7 budget 160 exists in den | Player BR5 sees dangerous; beast does not change when player levels |

Current measured baseline for comparison: generated danger-5 beast produced BR1/5/9 player wins 4.3%/79.6%/93.1%; these are not target values because beast tier was tied to player and cause invisible.

### 8.8 State machine

```text
CauseExists -> IncidentCandidate -> Eligible -> Warning/Pending
  -> Avoided/Negotiated/Reported
  -> Accepted -> Positioning -> CombatRound
      -> ActionPlanning -> TimelineResolve -> NewRound
      -> Surrender/Escape/Intervention/Defeat
  -> AftermathChoice -> ConsequencesScheduled -> ChronicleClosed
```

### 8.9 Связи

Place law/witnesses, NPC intent/relations, sect duty, resource ownership, techniques/method, injuries/cultivation, loot/economy, stories, death/rebirth, Chronicle.

### 8.10 UI

- Important player fight emits priority-1 alert and pauses.
- Prelude shows cause, objectives, known participants, law, witnesses, escape chance and threat range.
- Unknown facts are explicitly `Unknown`, not hidden modifiers presented as certainty.
- Replay timeline shows rule tooltips and damage breakdown.
- Aftermath shows HP/qi/wounds, items and prior/current owner, reputation/testimony, new tasks and causal links.

### 8.11 Источники контента

Authored enemy archetypes/effect kits and law responses; hybrid individuals/equipment/terrain; no unconstrained procedural enemy math.

### 8.12 Пример

В city market rival draws sword over a forged deed. Law forbids lethal combat; 3 guards and merchant witness. Choices: submit evidence, accept supervised duel to first blood, flee (crime), attack lethally. Resolver objective is not always kill. Lethal victory creates murder testimony, confiscation attempt, sect discipline and revenge seed.

### 8.13 Edge cases

Attacker dies before pending decision → incident cancelled with cause link; travel arrival during incident paused; third party joins only through eligible intent/range; simultaneous death preserves ownership rules; 80-turn draw resolves by objective/position, not arbitrary HP only.

### 8.14 Эксплойты

Flee spam consumes route/time and pursuer knowledge; surrender loot is bounded by claim; kiting city law creates guard escalation; save RNG fixed at incident creation; power forecast uncertainty cannot be refreshed for free.

### 8.15 Тесты

Six numeric scenarios, monotonic realm stats, ecological tier persistence, player fight interruption, witness/law reactions, no double damage/death, ownership transfer, deterministic replay, 10k matchup simulation.

### 8.16 Definition of Done

0 player fights complete without notification; 0 unexplained one-realm upsets in 10k fair simulations; ≥90% testers correctly identify top two outcome causes; every battle creates/changes at least one noncombat state when stakes justify it.

### 8.17 Технические изменения

Split current `_resolve_player_combat_event` into incident builder, validator, pending command and resolver; `CombatSystem` remains pure; new `ThreatModel`, `WitnessResolver`, `AftermathResolver`; QML signals and pause token.

### 8.18 Не входит

Large armies, real-time animation control, destructible tactical grid, PvP, full party tactics. Third-party intervention is limited to 1 ally/authority in slice.

## 9. World, geography and ecology

### 9.1 Назначение

Сделать place набором правил, inhabitants, stocks, law and rhythms, а не названием над одинаковыми services.

### 9.2 Player fantasy

Игрок учится читать мир: знает, где безопасно, где добывают material, кто контролирует дорогу и почему определённая ситуация возможна именно здесь.

### 9.3 Текущая проблема

NPC живут только в region; event context не знает place; каждый регион получает схожий hub/danger/sect; connections linear; enemies возникают по danger number.

### 9.4 Состояния и данные

`PlaceDefinition`: type, permanent tags, services, base law/security, ecology nodes, capacities. `PlaceState`: owner, population groups, present actors, stock, prosperity, damage, active incidents, seasonal modifiers, discovery/knowledge. `RouteState`: endpoints, distance, terrain, controller, danger sources, closure, traffic. `EcologyPopulation`: species, count band, territory, migration/reproduction, aggression causes.

### 9.5 Действия

Enter/camp/observe, use service, speak, work, gather if rights permit, investigate, report, steal, change place through story/sect/economy, plan route and escort.

### 9.6 Place rule matrix

| Type | Ритм/inhabitants | Allowed event tags | Forbidden by default | Resource/enemy sources | Law/violence response | Services/season/change |
|---|---|---|---|---|---|---|
| Settlement | Dawn labor, evening tavern; farmers, artisans, travelers | local_work, rumor, theft, illness, minor dispute | wild beast combat inside, sect duel | crops, common herbs; bandits on route | Local elders/militia; witnesses identify known actors | Shop, inn, board; harvest season/raid can raise/fall prosperity |
| City | Market/day, curfew/night; guilds, guards, cultivators | trade, politics, auction, supervised duel, crime | spontaneous hunt, lethal open combat | routed goods; criminals, escaped/called beasts only | High law; guards interrupt, fine, arrest, testimony | Market, healer, archive, tavern; festivals, shortages, district damage |
| Sect | Duties, lessons, closed cultivation; ranked disciples | teaching, trial, discipline, spar, politics | outsider free trade/access, random predator | gardens/mines/library; infiltrator/tribulation | Sect code; elders, punishment, contribution | Library, pavilion, mentor; rank/war/leadership changes |
| Mountain peak | Weather windows, pilgrims, hermits | insight, weather hazard, duel, rare gathering | city crime/merchant spam | storm essence, ore, resident beast/hermit | Low civil law; owner/custom may apply | Altar/cave; seasonal access, avalanche, claim |
| Wilderness | Travel/gather/hunt; hunters, caravans, wildlife | ecology, ambush, gathering, rescue | urban politics without traveler source | herbs, wood, known populations | Low law; later testimony if survivors | Camp/gather; fire, migration, overharvest |
| Ruins | Expedition rhythm; scavengers, guardians | trap, legacy, rival expedition, collapse | routine shop/tavern | finite caches, constructs, bound ghosts | Claim custom/faction permit; theft dispute | Survey/camp; depleted, opened, collapsed |
| Beast territory | Territorial cycles; beasts, tamers, poachers | hunt, migration, nest defense, contract | ordinary civilian event | population/trophies/nests | No civil law inside; owner faction/eco consequence | Track/harvest; population can migrate/die/recover |
| Mine | Shifts, transport days; miners, guards, owners | labor, accident, smuggling, strike, vein find | unrelated beast unless burrow ecology | finite vein, tailings, underground species | Owner rules + regional law; theft/strike reactions | Extract/refine; depletion, collapse, new shaft |
| Spirit garden | Timed tending/harvest; gardeners, insects | cultivation, blight, theft, seasonal bloom | random lethal duel | planted herbs, pollinators, controlled qi | Owner permission; trespass and compensation | Cultivate/harvest; crop cycle and soil exhaustion |
| Secret realm | Access windows; trapped remnants/entrants | trial, anomaly, time shift, inheritance | routine economy/social ambience | finite unique resources and authored guardians | Realm rules, no normal authority | Explore/ritual; closes, transforms, claimed |
| Demonic zone | Corruption pulse; exiles, demons, hunters | corruption, sacrifice, hunt, rescue, anomaly | safe routine without ward | tainted nodes, spawned-from-source entities | Orthodox factions punish collaboration; survival rules | Purify/exploit; spreads, shrinks or changes owner |

### 9.7 Формулы

```text
TravelHours = route.base_hours × realm mobility × weather × condition × encumbrance
Security = law_capacity + present_authorities + fortification - active_crisis
IncidentEligibility = required_tags subset context.tags
                      and forbidden_tags disjoint context.tags
                      and source exists and actors can arrive before deadline
```

Danger is a derived summary for UI, not a universal spawn parameter.

### 9.8 State machine

Place: `Stable → Pressure (scarcity/conflict/ecology) → Incident → Damaged/Occupied/Recovered/Transformed`. Route: `Open → Threatened → Closed/Patrolled → Reopened`. Ecology: `Stable → Growth/Decline → Migration/Attack → NewEquilibrium`.

### 9.9 Связи

Events, economy/stock/routes, NPC schedules, sect ownership/law, methods/environment, crafting stations, combat/witnesses, stories and Chronicle.

### 9.10 UI

Place card: known tags, owner/law/security, current rhythm, present known actors, production/stock trends, active pressures, allowed services. Map shows routes and incident sources, not every service icon. Unknown state has rumor confidence.

### 9.11 Источники контента

First province topology/important places authored; seasonal/resource parameters hybrid; ambient population and minor route states procedural within authored capacities.

### 9.12 Пример

Crane event in city is eligible only if provenance is `menagerie.cage_3 escaped`, `cultivator companion`, `beast_tide front reached gate`, `summoned construct`, or peaceful park population. Each source exists before event and produces a different resolver/law reaction.

### 9.13 Edge cases

Player between places uses route context; NPC present in overlapping district uses most specific place; destroyed service keeps NPC/stock ownership but disables action; secret realm closure ejects/strands per definition, never deletes actor.

### 9.14 Эксплойты

Safe hub cannot nullify all risk: social/economic/legal incidents remain, but no arbitrary combat. Route cancellation costs time; camping at boundary uses route law; overharvesting lowers real stock/ecology.

### 9.15 Тесты

Eligibility matrix, source existence, actor arrival feasibility, law response, route duration, seasonal production, place transformation and 1000-candidate nonsense scan.

### 9.16 Definition of Done

В blind test игрок по incident list определяет type места с ≥80% точностью; 0 forbidden event without explicit exception; every resource/enemy points to place/ecology owner/source.

### 9.17 Технические изменения

Extend `WorldPlace`; add `PlaceState`, `RouteState`, `PresenceState`, `EcologyNode`; NPC gets `current_place_id`; context builder replaces `_get_player_region_context`; definitions for authored province.

### 9.18 Не входит

Continuous spatial simulation, tile-level pathfinding, global climate model, fully procedural continents, second province.

## 10. Living economy and ownership

### 10.1 Назначение

Сделать ресурсы заранее существующей частью экологии, труда, владения и конфликта, чтобы получение было планом, а не персональной выдачей.

### 10.2 Player fantasy

Игрок читает хозяйство мира: знает сезон, производителя, владельца, дефицит и альтернативные способы договориться, сделать, украсть или рискнуть.

### 10.3 Текущая проблема

Одинаковый бесконечный stock, fixed prices, no owner/reservation/demand; rewards/items создаются фабрикой при событии; exact method resources доступны всегда.

### 10.4 Состояния и данные

`ResourceDefinition`, `StockLot(quantity, quality, origin_place, producer, owner, created_tick, reservations)`, `ProducerState(inputs, outputs, capacity, schedule)`, `ConsumerDemand`, `MarketState`, `TradeRoute`, `OwnershipClaim`, `PriceQuote`, `TheftRecord`.

### 10.5 Действия

Inspect source/price, reserve, buy/sell, barter, request favor, work for share, gather, craft substitute, escort shipment, speculate, steal, report theft, auction later.

### 10.6 Правила

- Любая выдача item/resource переносит существующий lot либо создаёт lot из объявленного producer/recipe/ecology harvest.
- Quest reserves stock at acceptance or asks for actor-owned acquisition; no virtual reward.
- Market inventory belongs to seller; price and access depend on stock, demand, relation/reputation and realm gate.
- Item history records every ownership transfer.
- NPC needs can consume the same stock, но LOD aggregation не симулирует каждый обед.

Access channels are systemic:

- reputation unlocks a seller’s willingness and credit of trust, not a magically spawned shelf;
- realm gate applies when handling the item is dangerous, illegal or the faction reserves it for ranked cultivators; UI names the reason;
- rarity gate comes from source/recipe/finite world registry. A Common market cannot randomly restock Mythic stock;
- black market is a network of actors and hidden lots with provenance, fencing discount, law risk and relationship access;
- auction is a scheduled future city activity for unique world lots: real bidders reserve funds, seller owns the lot, failure to win transfers nothing. Slice may show one authored sealed-lot scene but does not simulate a global auction house.

Классы ресурсов:

| Class | Origin | Consumers | Scarcity drivers |
|---|---|---|---|
| Mundane supplies | farms/workshops/routes | population, travel, basic craft | season, raid, route closure |
| Elemental essence | garden/mine/well/weather/ecology | methods, arrays, artifacts | harvest window, overuse, ownership |
| Beast material | persistent population/kill/trade | body method, alchemy, gear | migration, hunting pressure, law |
| Medicinal herb | planted/wild nodes | healing, breakthrough, sect | growth cycle, blight, demand |
| Knowledge/chapter | library/person/item/ruin | method, technique, story | access, trust, copy limits |
| Service capacity | healer/forge/mentor/facility time | sessions, crafting, recovery | schedule, duty, reputation |
| Currency/tokens | labor/trade/sect contribution | markets, fines, duties | faction policy and sinks |

### 10.7 Формулы

```text
DailyProduction = capacity × input_availability × labor × season × facility_condition
DesiredStock = expected_consumption × restock_horizon + reserved
Scarcity = clamp((DesiredStock - free_stock) / DesiredStock, -0.5, 2.0)
Quote = base_value × (1 + 0.55×scarcity + route_risk + quality)
        × access_modifier × relationship_modifier
```

Prices change at scheduled market ticks, not every UI refresh. Hard caps prevent runaway; reason breakdown visible.

### 10.8 State machine

Lot: `Produced/Harvested → Owned → Reserved/ListForSale/InUse → Transferred/Consumed/Stolen → History`. Market: `Normal → Tight → Shortage → Recovery`; route can trigger shortage pressure.

### 10.9 Связи

Places/ecology, travel/routes, methods, crafting/healing, NPC jobs/possessions, sect resources, quests/conflicts, crime/reputation, stories.

### 10.10 UI

Market shows quantity, next known restock, origin, owner, price causes, access lock and known alternatives. Method node links to world codex sources, not a glowing exact quest.

### 10.11 Источники контента

Authored resource classes/recipes/producers; hybrid quality and seasonal yield; procedural lot instances and routine price noise bounded by state.

### 10.12 Пример

Moon Dew: 3 lots at Moonwell Garden harvest on clear waning nights; one reserved by Verdant Reed healer, one contracted to city apothecary, one free. Игрок покупает дорого, помогает gardener with blight for a share, harvests illegal runoff at risk, trades a favor, or uses Yin node substitute. Ничего не появляется из-за player need.

### 10.13 Edge cases

Reserved giver dies → ownership inheritance/faction claim; full inventory blocks transfer without consuming currency; route destroyed → lot remains at origin; quantity aggregation preserves unique high-rarity lots.

### 10.14 Эксплойты

Buy/sell loop prevented by spread/market update; theft fencing leaves provenance and black-market discount; sleep-to-restock advances competitors/demand; infinite labor capped by capacity/time/fatigue.

### 10.15 Тесты

Conservation of lots/currency, no negative stock, reservation, owner death, scarcity response, deadlock recovery, source trace, 90-day economy soak.

### 10.16 Definition of Done

100% method/breakthrough resources trace to source/owner; each critical slice resource has ≥3 acquisition routes; shortage changes player plan but has no permanent random hard lock.

### 10.17 Технические изменения

Replace `get_shop_stock()` hardcoded rows with `EconomySystem`; items get instance IDs/lots; world update runs daily producers/consumers; quest resolver transfers reservations.

### 10.18 Не входит

Full macroeconomics, bank/loans, global auction, player shop, inter-realm exchange, thousands of commodity agents.

## 11. Crafting, alchemy and refinement

### 11.1 Назначение

Дать подготовке материальное выражение: преобразовывать sourced resources и specialist knowledge в treatment, breakthrough aid, method component or equipment.

### 11.2 Player fantasy

Игрок выбирает рецепт, мастера, место, качество и допустимый риск, а не нажимает «craft all» ради отдельного progress bar.

### 11.3 Текущая проблема

В production loop crafting отсутствует; procedural factory мгновенно создаёт items с rarity/effects. Добавление трёх изолированных мини-игр умножило бы фасад.

### 11.4 Состояния и данные

`RecipeDefinition(inputs with qualities/tags, station, steps, specialist skill, environment, outputs, risks)`, `CraftPlan`, `ProcessState`, `QualityVector(purity, stability, potency)`, `FailureOutcome`, `KnowledgeState`.

### 11.5 Действия

Learn/commission/assist craft; substitute ingredient; choose safe/standard/ambitious quality target; choose stabilizer; stop/recover partial product; refine existing item where recipe permits.

### 11.6 Правила

Slice has one shared process framework and three categories:

1. Alchemy: treatment and breakthrough support.
2. Tempering/refinement: Precious Body materials and one equipment chain.
3. Arrays/talismans: place/session preparation and one combat trap.

Player need not personally master all. NPC specialists, sect facility and commission are first-class paths. Quality changes behavior thresholds/duration/side effects, not just +power.

### 11.7 Формулы

```text
Control = recipe_knowledge + specialist + station + method_synergy + preparation
Complexity = recipe difficulty + substitution + target_quality + environment instability
Margin = Control - Complexity

Margin bands -> clean success | success with flaw | recoverable failure | loss/incident
```

Outcome seed is fixed at plan start; player sees risk bands and may reduce target.

### 11.8 State machine

`UnknownRecipe → Rumored/Learned → PlanDraft → InputsReserved → Processing → DecisionPoint → Complete/Flawed/RecoverableFailure/Lost → ItemHistory`.

### 11.9 Связи

Economy/ownership, NPC specialist/relationship, sect facilities/knowledge, environment, method nodes, breakthrough, injuries, combat equipment, quests.

### 11.10 UI

Single craft dossier: source of recipe, reserved lots, substitutions and exact changed rules, risk causes, owner of output, specialist schedule. No reflex mini-game.

### 11.11 Источники контента

12 authored slice recipes; procedural lot quality; hybrid flaw within authored failure table.

### 11.12 Пример

Meridian Cooling Paste needs Moon Dew + Bitter Reed at healer station. Substitute marsh water is allowed: treatment removes heat but adds impurity. Mei An can craft cleanly for favor; player can assist and learn; theft of reserved Dew causes a relationship/law chain.

### 11.13 Edge cases

Station destroyed mid-process creates salvage state; specialist absent pauses; unique ingredient cannot be consumed twice; owner/output contract survives crafter death.

### 11.14 Эксплойты

No reroll on load; bulk craft after proven safe recipe allowed as QoL but consumes real stock/time; commissions cannot train player mastery without assist; cheap substitutions carry actual rule cost.

### 11.15 Тесты

Input conservation, substitutions, quality bands, fixed outcome seed, specialist access, mid-process interruption, item provenance, recipe UI parity.

### 11.16 Definition of Done

Every slice recipe supports at least one meaningful preparation decision; at least half can be commissioned; crafting solves existing goals and never exists solely to level crafting.

### 11.17 Технические изменения

New `CraftingSystem`, recipe definitions, process scheduler; restrict `ProceduralItemFactory` to validated instance assembly; economy reservations; bridge craft preview/command.

### 11.18 Не входит

Freeform shard puzzle, dozens of professions, factory automation, artifact spirits, player-built workshop.

## 12. Tasks, quests and vows

### 12.1 Назначение

Превратить состояние мира и отношения в структурированные долгосрочные намерения с несколькими решениями и последствиями.

### 12.2 Player fantasy

Игрок не обслуживает маркеры, а выбирает, чью проблему и каким способом сделать частью собственной истории.

### 12.3 Текущая проблема

Survey quest автоматически завершается по arrival и выдаёт exact method resource. Нет participants, owner, resolver, failure/deadline или world consequence.

### 12.4 Состояния и данные

`TaskDefinition/archetype`, `TaskInstance(cause, issuer, stakeholders, target states, deadlines, reserved rewards, known facts, approaches, stages, failure states, consequences, story flags)`, `VowState` for multi-stage commitments.

### 12.5 Действия

Ask/investigate, accept/refuse/negotiate terms, choose approach, recruit, reserve resources, report honestly/lie, abandon, fulfill partially, convert task into vow.

### 12.6 Правила и типы

| Type | Source | Основной resolver | Typical consequence |
|---|---|---|---|
| Local work | real producer need | time/skill/resource | stock/prosperity/relation |
| Sect commission | duty/conflict/shortage | rank, team, combat/craft | contribution/politics |
| Relationship request | NPC goal/debt | social/resource/travel | memory/obligation |
| Investigation | incident/contradiction | evidence/knowledge | culprit/law/story flag |
| Resource conflict | competing claims/shortage | bargain/law/combat | ownership/price/enmity |
| Escort | actor/lot planned travel | route/incident | arrival/safety/stock |
| Hunt | ecology pressure/contract | tracking/combat | population/trophy/law |
| Craft order | reserved inputs and buyer | crafting/quality | stock/reputation/debt |
| Political task | faction agenda | evidence/influence | rank/conflict/access |
| Personal story | authored NPC state | scene/system mix | identity and delayed payoff |
| Long-term vow | player-declared promise | tracked predicates over time/lives | method/karma/legacy |

No task is generated from missing player item. Director queries issuers with unmet needs; player compatibility only affects visibility/interest, never creates need/reward.

### 12.7 Формулы

```text
TaskPriority = issuer_need + urgency + relationship_relevance
               + world_impact - repetition - distance_cost
RewardOffer <= issuer free assets + promised service capacity + reputation authority
```

### 12.8 State machine

`NeedExists → Offerable → Offered → Refused/Negotiated/Accepted → Investigating/Preparing/Executing → Partial/Success/Failure/Abandoned → ConsequencesPending → Remembered`.

### 12.9 Связи

NPC goals/possessions, economy/stock, places/routes, event incidents, combat/crafting, law/reputation, method proofs, stories, Chronicle/rebirth.

### 12.10 UI

Task dossier begins with «Почему это существует». It shows issuer assets, stakeholders, deadline, known approaches, failure stakes and causal history. Objective text describes world-state predicate, not coordinate click.

### 12.11 Источники контента

8–12 authored systemic templates with concrete province definitions; 3–5 authored chains; hybrid casting from eligible persistent actors; no freeform generated prose objectives.

### 12.12 Пример

Mine foreman needs missing stabilizer because the north shaft revealed hot Metal qi. The task exists whether player uses Precious Body or not. Approaches: craft braces with smith; convince workers to close shaft (lost income); investigate sabotage; exploit the heat for body temper against owner’s rules; refuse and later face collapse/shortage.

Twelve full production examples are in `WORLD_AND_NARRATIVE_BIBLE.md`.

### 12.13 Edge cases

Issuer dies → heir/faction may continue, cancel or reinterpret; target state resolves without player → outcome and missed-opportunity scene; reward spent after acceptance → contract debt; player changes method → task remains unchanged.

### 12.14 Эксплойты

No accept-all without deadline/opportunity cost; abandoning affects trust only when promise existed; reward preview cannot be rerolled; repeated local work has diminishing relationship value and real producer capacity.

### 12.15 Тесты

Provenance, reserved reward, three approaches, refusal/failure, NPC resolves independently, issuer death, no player-adaptive resource, causal Chronicle.

### 12.16 Definition of Done

100% tasks have pre-existing cause/issuer/stakes/assets; ≥80% have at least three resolutions including refusal/failure; ≥70% outcomes change a non-player world state.

### 12.17 Технические изменения

Replace `_place_quests` dicts with `TaskSystem` and resolver predicates; definitions reference stable IDs; economy reservations; story flags; bridge generic task command.

### 12.18 Не входит

Infinite radiant quests, daily checklist, quest level scaling, voice dialogue tree editor.

## 13. Event Director and causal Chronicle

### 13.1 Назначение

Отбирать и представлять допустимые ситуации из уже существующего состояния; не создавать причины задним числом.

### 13.2 Player fantasy

Мир удивляет, но не врёт: игрок может восстановить «кто, откуда, почему и что изменилось».

### 13.3 Текущая проблема

Weighted random type immediately creates reward/enemy/progress; follow-up случайно выбирается по type map; context lacks place/source/witness; event text and resolver mixed.

### 13.4 Состояния и данные

```yaml
SituationSpec:
  id, archetype_id, cause_ids, source_ids
  place_id, start_tick, deadline_tick
  actor_roles: [{role, actor_id, provenance}]
  eligibility_snapshot, visibility, stakes
  choices: [command_id]
  resolver_id
  immediate_effects, scheduled_consequences
  witnesses, faction_reactions, story_flags
  chronicle_parent_ids, cooldown_key, repetition_key
```

### 13.5 Действия

Observe/ignore/respond; investigate hidden fields; pin; choose; delegate where relationship permits; review causal chain. Director actions are candidate score/schedule/cancel, never direct reward/damage.

### 13.6 Правила и archetypes

| Tier | Purpose | Visibility/pause |
|---|---|---|
| Ambience | Подтвердить ритм/изменение без решения | batched, no pause, strict repetition |
| Opportunity | Optional time-sensitive gain/knowledge | alert priority 3 |
| Danger | Threat with avoid/prepare choices | priority 2; pause if imminent |
| Relationship scene | Memory/goal intersection | priority by tracked/impact |
| Combat incident | Cause may resolve to fight | priority 1 for player; pending |
| Faction incident | Duty/law/conflict | summary unless player involved |
| World event | Changes region/calendar | priority 1–2, map context |
| Authored scene | Persistent flags and casting | authored priority/pause policy |

Eligibility checks required tags, forbidden tags, source existence, actor provenance/presence/arrival, cooldown, knowledge visibility, law, schedule and unresolved conflicts.

Anti-spam:

- max one priority-1 pending choice;
- max four hard interrupts per game hour of real play, target ≤2;
- same repetition key decays 100% → 35% → 10% and blocks after third until state changes;
- ambience batched by place/day;
- known consequence updates existing Chronicle thread instead of new root row;
- interestingness never overrides eligibility.

### 13.7 Формулы

```text
CandidateScore = urgency + player_relevance + relationship_weight
                 + world_impact + novelty + payoff_due
                 - interruption_budget - repetition - cognitive_load

Only candidates with EligibilityResult.allowed == true enter scoring.
```

### 13.8 State machine

`DormantCause → Candidate → Ineligible/Eligible → Scheduled → Visible/Pending → Chosen/Ignored/Expired → Resolver → ImmediateOutcome → ConsequencesScheduled → Followup/Closed`.

### 13.9 Связи

Every domain system supplies causes/resolvers; Director uses place/NPC/knowledge; Chronicle links outcomes; UI manages priority; tasks/stories subscribe to flags.

### 13.10 UI and Chronicle

Incident card uses five lines: What/Why here/Who/What is at stake/When. Rule inspector shows eligibility reason codes. Chronicle thread renders root cause, player decision, outcome, delayed consequences and spawned goals. Unknown actor may be «masked raider», with identity later linked, not retroactively changed text only.

### 13.11 Источники контента

Authored archetype definitions and consequence rules; hybrid casting; procedural ambience details only. Fifteen situated examples are in the world bible.

### 13.12 Пример

`mine.supports_weakened` cause schedules collapse risk. Director may show worker warning when player visits, offer foreman task, or resolve collapse offscreen at deadline. It never invents collapse because player needs iron. All paths join the same Chronicle thread.

### 13.13 Edge cases

Multiple causes merge; actor unavailable recasts only if role allows and provenance remains; no eligible choice can auto-resolve by declared default; expired unseen events alter world but Chronicle visibility respects knowledge.

### 13.14 Эксплойты

Entering/leaving place cannot reroll candidate; outcome seed fixed; ignored events do not freeze indefinitely; alert queue cannot pause world forever; pinning gives no deadline extension.

### 13.15 Тесты

Eligibility, provenance, repetition, interruption budget, causal graph acyclic links, delayed payoff, offscreen resolution, knowledge visibility, no direct Director mutation.

### 13.16 Definition of Done

100% important events pass schema; ≥95% display known source or explicitly unknown-investigable source; duplicate event rate <15% per 10 hours; 0 incompatible-place events in automated scan.

### 13.17 Технические изменения

Replace `random_events.py` and current random follow-up map with `EventDirector`, `SituationRepository`, typed resolver registry and `CausalChronicle`; event bus emits domain facts, not prose.

### 13.18 Не входит

LLM-generated runtime prose, unconstrained story synthesis, global simulation of every trivial human activity, cinematic cutscene system.

## 14. NPC, knowledge and relationships

### 14.1 Назначение

Создать небольшое число объяснимых автономных судеб с целями, владением, ограниченным знанием и отношениями, которые порождают доступ и последствия.

### 14.2 Player fantasy

Игрок узнаёт человека, предугадывает его выбор, помогает или мешает, а спустя годы видит ответ этой личности, а не нового случайного имени.

### 14.3 Текущая проблема

NPC выбирает action каждый tick, `_estimate_odds()` random, explore телепортирует между region, tasks FOUND_SECT/AVENGE не исполняются, place presence/schedule/duty отсутствуют, memories мало меняют доступ.

### 14.4 Состояния и данные

```yaml
ActorState:
  identity, body/cultivation/method/stance/conditions
  needs: safety, recovery, resources, belonging, status, knowledge
  goals: [{id, priority, deadline, target_state}]
  personality: traits + risk_tolerance + moral_boundaries
  beliefs: {fact_id: confidence/source/tick}
  memories: [{cause_id, valence, weight, decay_rule}]
  possessions: [item/lot/claim IDs]
  relationships: debts, grudges, trust, affection, fear, respect
  faction_duties, schedule, current_task, travel_plan
  legacy/heirs/teacher/students
```

### 14.5 Действия

NPC can plan work/cultivation/recovery, seek resource/knowledge/person, negotiate, travel, teach, fulfill duty, fight with objective, flee, form/break relationship, record/report information, leave legacy. Player can observe/ask/help/oppose/mentor/befriend/romance later, call obligation, share cultivation, track.

### 14.6 Rules and LOD

| LOD | Кто | Симуляция | Visibility |
|---|---|---|---|
| Background | большинство неизвестных | daily aggregate needs/task outcomes; no full combat unless promoted | anonymous population/rumor |
| Known | встреченные | scheduled personal plan, possessions, relationships, important incidents | profile + known facts |
| Tracked | до 5 | full task/travel/condition and alert evaluation | ETA, intent clues, Chronicle alerts |
| Fated | rare/story actors | full simulation, destiny rules, authored casting, legacy | omen/known after contact; no plot armor without visible source |

Planner chooses a target state, not random action:

```text
Goal utility = need relief + personality fit + duty + relationship pressure
               + expected value - time - risk - opportunity cost
Plan valid only if actor knows source/route and can afford it.
```

Travel contract always has origin, destination, intent, depart/arrival, route, incidents, arrival action. Movement updates physical progress, not region jump.

Relationships are multi-axis but UI summarizes:

- Trust: believes promises/information.
- Affection: desires welfare/proximity.
- Respect: values ability/principle.
- Fear: predicts danger.
- Obligation: explicit debt/promise.

Companionship is an explicit shared `JointPlan`, not a permanent party toggle: both actors agree on destination/objective, contribute stance/service, share risk and remember outcome. Romance requires mutual affection + trust, compatible boundaries and authored consent beats; it never unlocks from gift score alone. Cultivation partnership is separate from romance and checks method compatibility, safety and obligations. Slice supports companionship seeds and one `ShareBreath` partner action, while full romance/cohabitation is intentionally post-slice.

Relationship label is derived; memories and obligations remain concrete.

### 14.7 Формулы

```text
PlanUtility = Σ goal satisfaction × urgency × personality
              - travel_time - known_risk - resource_cost
              + duty_weight + relationship_weight

MemoryImpact = base_weight × personal_relevance × recency_decay
RelationshipResponse = axes + strongest applicable memories + current stakes
```

### 14.8 State machines

Task: `Idle → Need/Order → Planning → Reserved → Executing → Interrupted → Replan/Resume → Complete/Fail`.  
Travel: `AtOrigin → Preparing → EnRoute(progress) → Incident/Delayed → Arrived → IntentAction → Complete`.  
Relationship: no single ladder; obligation `None → Owed → Called → Honored/Broken/Forgiven`.

### 14.9 Связи

Places/routes, economy/ownership, methods/techniques, combat, sect duties, tasks/stories, Event Director, death/legacy, Chronicle and player knowledge.

### 14.10 UI

Profile separates Known, Inferred and Unknown. «Current intent» is shown only if observed/told/inferred. Travel card: why, route, ETA/confidence. Relationship panel lists top memories and actionable obligations, not only a meter.

### 14.11 Источники контента

8–12 authored NPC cores in slice; hybrid traits/goals/method variants and casting; background names/ages routine generated from constrained culture pools.

### 14.12 Пример

Lin Shuo, mine guard, wants medicine for his injured sister and owes foreman duty. Shortage raises price; he plans night escort to city, not random explore. Player can escort, buy medicine, reveal foreman’s hoarding, rob shipment or ignore. Each path alters his trust, duty, possessions and later testimony in mine conflict.

### 14.13 Edge cases

Goal target destroyed → replan/grief/retaliation based on knowledge; two duties conflict → personality/priority decision becomes incident; unknown killer creates suspicion belief, not omniscient revenge; teacher/student death transfers unfinished notes if item exists.

### 14.14 Эксплойты

Gift spam bounded by need/value and suspicion; relationship axes cannot exceed thresholds without memories; tracking gives information only, no destiny buff; NPC cannot buy from stock while physically absent; background promotion materializes consistent possessions/history.

### 14.15 Tests

Purposeful travel invariant, knowledge-limited planning, no random odds, ownership, conflicting goals, witness belief propagation, obligations, LOD promotion consistency, 30-year soak.

### 14.16 Definition of Done

≥80% testers explain three tracked NPC actions; ≥3 NPC remembered by name after 10h; no travel without intent; relationship creates at least one access, aid, testimony or story change per meaningful arc.

### 14.17 Технические изменения

Replace per-tick `evaluate_priorities` with scheduled `NpcPlanner`; add `TaskState`, `TravelPlan`, `KnowledgeGraph`, `PresenceState`; relationship manager evolves axes/memories; world uses LOD scheduler.

### 14.18 Не входит

Natural-language AI dialogue, full family genetics, hundreds of full-detail NPCs, deep romance in first slice, free player orders to any NPC.

## 15. Sects, reputation and conflict

### 15.1 Назначение

Сделать секту социально-экономической организацией, где knowledge/access имеют цену duties, rank and politics.

### 15.2 Player fantasy

Игрок из outsider превращается в disciple/ally/enemy, выбирает наставника и сторону внутреннего спора, пользуется возможностями и несёт обязательства.

### 15.3 Текущая проблема

Секта — dict с random philosophy/resources; access фактически stage≥2; отдельный rich `SectManager` не подключён; wars возникают от random drift; Sects page mostly observational.

### 15.4 Состояния и данные

`SectState`: philosophy, doctrine rules, territories/places, ranks/permissions, roles/actors, treasury/stocks/facilities/library, duties/calendar, contribution ledger, reputation by actor, leadership council, factions/agendas, discipline cases, relations/conflicts, succession, methods/techniques.

### 15.5 Действия

Seek audience, accept trial, join/decline, choose mentor, take/decline duty with consequence, contribute resource/knowledge/service, spend contribution, study, trade, petition, report crime, side in politics, leave/defect, negotiate as outsider. Own sect is late feature.

### 15.6 Правила

Ranks in slice: Outsider → Guest/Applicant → Outer Disciple → Inner Disciple. Each is permissions, duties and liability, not level label. Reputation is external belief; contribution is spendable/recorded service; trust/politics remain separate. Sect method access requires fit, mentor/library and oath. War requires explicit cause, mobilization, resources, fronts and peace state.

### 15.7 Формулы

```text
AdmissionScore = sponsor + trial proofs + doctrine fit + reputation
                 - known crimes - rival pressure
PromotionEligible = rank duties + contribution proofs + mentor/council support
SectCapacity = treasury + production + members by role + territory
ConflictPressure = unresolved_claims + casualties + ideology + resource_need
                   - diplomacy - war_exhaustion
```

Threshold triggers unlock a council decision, not automatic promotion/war.

### 15.8 State machines

Membership: `Outsider → Applicant → Trial → Guest/Rejected/Outer → Probation/Outer → Inner/Expelled/Leaves`.  
Conflict: `Tension → Claim → Negotiation/Raid → LimitedConflict → War → Armistice/Settlement → Memory`.

### 15.9 Связи

NPC duties/mentors, places/law, resources/markets, methods/techniques, tasks/stories, combat/witnesses, reputation/relationships, death/succession, Chronicle.

### 15.10 UI

Sect screen centers on current status, permissions, duties, people/agendas and active claims. Shop/library show why locked. Politics shows evidence known to player, not omniscient faction bars.

### 15.11 Источники контента

One fully authored Verdant Reed Sect; hybrid cast among eligible authored NPCs; procedural background disciples only. Full production example in the world bible.

### 15.12 Пример

Sect healer reserves Moon Dew for fever patients while elder wants it for an applicant ritual. Player as outsider can earn sponsor by solving supply, expose elder’s diversion, steal dose, or protect garden. Admission and internal faction state use same economy incident.

### 15.13 Edge cases

Leader dies during trial → succession pauses decision; sect loses territory/service → permissions remain but facility unavailable; player reborn with legacy token is not automatically member; expelled member retains relationships and knowledge but oath may restrict teaching.

### 15.14 Эксплойты

Contribution from repeated trivial goods capped by need; donation cannot buy rank without proofs; leaving/rejoining retains trust and discipline history; killing rivals in lawless place still creates missing-person investigation when evidence emerges.

### 15.15 Tests

Admission branches, rank permissions, stock/contribution conservation, duty failure, politics, leader succession, conflict causes, world continuation without player, rebirth identity.

### 15.16 Definition of Done

First sect offers at least three long-term positions; membership changes daily actions and obligations; internal arc has ≥2 stable outcomes; no war/promotion occurs without a visible cause and state transition.

### 15.17 Технические изменения

Unify runtime dicts and `systems/sects.py` into `SectDefinition/SectState/SectSystem`; retire `ConflictManager` duplicate after migration; stable membership/permission APIs; QML place services reuse sect screen.

### 15.18 Не входит

Player-founded sect, building placement, dozens of ranks, continent-scale wars, direct management of outer disciples.

## 16. Death, rebirth and legacy

### 16.1 Назначение

Сделать смерть честной кульминацией жизни и источником нового контекста в продолжающемся мире.

### 16.2 Player fantasy

Игрок принимает конечность воплощения, оставляет выбранный след, возвращается спустя годы и обнаруживает, что люди и обещания продолжили жить.

### 16.3 Текущая проблема

Core loop уже существует, но Dao rewards mostly stat perks, world skip выполняется без save, NPC recognition/legacy object/story continuation ограничены; debug death легко farmить без guard.

### 16.4 Состояния и данные

`DeathRecord(cause chain, warnings, killer/source, witnesses, place, unresolved vows, possessions disposition)`, `LifeSummary`, `Epitaph`, `LegacyPlan(objects/knowledge/relationship instructions)`, `SoulLineState(dao, inherited memories, exploit counters)`, `WorldContinuationReport`, `RebirthContext(identity, sponsor/debt/place/time)`.

### 16.5 Действия

При предсмертном warning: flee, treatment, last message, appoint heir where time permits. После смерти: review causal epitaph, choose one material legacy, one knowledge fragment or social instruction within budget, select rebirth context from world-supported options, not perks only.

### 16.6 Правила

- Death source must be traceable and normally warned by risk category; sudden death only from explicitly unknown lethal cause with prior genre-appropriate clue.
- World simulates skip using same systems at coarse LOD; no frozen favorites.
- Previous player identity becomes dead ActorRecord; new incarnation is not automatically recognized.
- Legacy is a world object/rumor/teacher instruction with owner and discovery path.
- Dao primarily buys **context permissions**: preserve one memory, strengthen reincarnation clue, choose region/sponsor band, bind oath — not raw permanent stats.
- NPC memory follows their knowledge. Witness may recognize technique/legacy, not soul by magic unless rule exists.

### 16.7 Формулы

```text
DaoEarned = meaningful_realms + resolved_vows + relationships_changed
            + regional_impact + accepted_risk - exploit/repetition penalty

LegacyBudget = base + life_impact + prepared_legacy_actions
WorldSkipYears = authored band affected by death/rebirth choice, seeded once
```

Raw stat inheritance is capped to <5% effective early-realm budget and never stacks infinitely.

### 16.8 State machine

`Alive → MortalRiskWarning → Escaped/Recovered/Dying → DeathResolved → Epitaph → LegacySelection → WorldContinuation → RebirthContext → NewIdentity → LegacyDiscoverable → Recognized/Unclaimed/Lost`.

### 16.9 Связи

Combat/injury/lifespan, NPC memory/legacy, economy ownership, sect succession, stories/vows, world time, method knowledge, Chronicle/save.

### 16.10 UI

Death screen shows cause graph, warnings player had, final relationships/tasks and world objects left. Rebirth preview shows uncertainty bands and what is *not* preserved. Return report gives 5–8 highest-impact changes, then lets discovery continue in world.

### 16.11 Источники контента

Authored death/rebirth contexts and cross-life story scenes; hybrid cast/legacy placement; procedural epitaph details assembled from causal records.

### 16.12 Пример

Player dies closing the Reed Breach. Mei An receives the method notes by explicit last instruction; Lin Shuo survives and tells the story. Eight years later, new incarnation can hear a tavern song, find Mei’s clinic, steal the notes, ask as pupil, or never recover them. The regional scar and NPC relations exist regardless.

### 16.13 Edge cases

No living heir → item estate handled by place/sect law; entire cast dies in skip → legacy may become ruin cache with provenance; death during secret realm closure → body/item disposition by realm rule; save during selection atomic.

### 16.14 Эксплойты

Debug death yields zero Dao; repeated early suicide sharply penalized and offers weak/uncontrolled context; duplicate unique legacy impossible; reload cannot change skip outcome; immortality disables death telemetry/achievements and is marked debug.

### 16.15 Tests

Cause/warning trace, item disposition, NPC knowledge, world skip determinism, story continuation, identity separation, exploit guard, save/load at every state.

### 16.16 Definition of Done

First death creates at least three visible world changes and one new decision in second life; testers distinguish legacy from permanent perk; no unexplained or rerollable death outcome.

### 16.17 Технические изменения

Extend existing rebirth flow with `DeathRecord/LegacyState/SoulLine`; move skip to persisted scheduler; actor tombstones; story flags/knowledge; versioned save aggregate.

### 16.18 Не входит

Infinite meta-skill tree, direct possession of descendants, undo death, online lineage, dozens of reincarnation races.

## 17. UI, information direction and debug separation

### 17.1 Назначение

Показывать не все числа, а достаточную причинность: что произошло, почему, какие правила сработали, что изменилось и какая новая возможность появилась.

### 17.2 Player fantasy

Игрок чувствует себя наблюдателем и стратегом, а не читателем лога, который опоздал к собственной игре.

### 17.3 Текущая проблема

UI refresh polling; важные события не имеют signals/priority; battle tab passive; tooltips дают мало sources; light theme fragmented; hardcoded English; debug controls находятся в release header.

### 17.4 Состояния и данные

`Notification(priority, cause_id, pause_policy, expiry, actions)`, `DecisionQueue`, `PauseToken`, `KnowledgeView`, `BreakdownRow(source_id, rule, delta/effect)`, `ChronicleThread`, `UISettings(theme, locale, debug_visible)`.

### 17.5 Действия

Open/acknowledge/defer where allowed, inspect cause, follow actor/place/item link, compare node/stance, pin goal, set alert preferences inside safe bounds, pause/resume, toggle debug only in developer mode.

### 17.6 Rules

Priority:

1. Lethal/irreversible player decision, major combat/breakthrough/death — forced pause.
2. Imminent danger, expiring authored choice, tracked fate crisis — pause by setting, default yes.
3. Opportunity/task update/stock warning — toast + inbox.
4. Ambience/routine NPC/world changes — batch summary.

Pause is token-based: simulation resumes only when all mandatory tokens resolve. One priority-1 decision visible; other incidents queue and deadlines freeze only when their definition says so.

Progressive disclosure:

- first 5 min: character, place, immediate goal, session, one relationship;
- 15 min: method flaw/node, travel, first danger;
- 30–60 min: stance, economy provenance, sect gate;
- later: full politics, Chronicle graph, rebirth.

### 17.7 Формулы

No gameplay formulas in QML. Breakdown values come from preview/resolver. `CognitiveLoadScore = visible primary decisions + alerts + expanded panels`; target ≤5 simultaneous primary choices and ≤1 mandatory modal.

### 17.8 State machine

Notification: `Created → Queued → Presented → Inspected/Acted/Deferred → Archived`. Decision: `Pending + PauseToken → Choice → CommandResult → Aftermath → TokenReleased`. Chronicle thread: `OpenCause → Decisions/Outcomes appended → Consequences pending → Closed/Reopened`.

### 17.9 Связи

Every system emits typed facts/previews; Event Director sets priority; knowledge limits view; Chronicle connects; localization formats; settings/save persist.

### 17.10 Screen contract

- World: place/routing/context/pressures, not service icon clutter.
- Cultivator: session/foundation/method; stats have source breakdown.
- Stance/Battles: preparation, pending incident, replay and aftermath.
- Fates: known/inferred facts, intent/travel, memories/obligations.
- Sects: permissions/duties/people/conflicts.
- Chronicle: causal threads and filters, not flat reverse log.
- Inbox: priority 2–4 notifications and expiring decisions.
- Start: New/Continue/Load/Settings/Exit; onboarding skip after first completion.

### 17.11 Источники контента

Authored UI labels/help and rule explanations via localization IDs; domain inserts formatted values/actor names; no prose assembly in QML.

### 17.12 Пример

Battle alert: «North Road ambush» → cause «Iron shipment leaked by clerk» → attackers «2 masked figures, source unknown» → stakes «shipment and Lin Shuo» → law «outside city patrol» → choices and forecast. Aftermath links stolen lot, Lin’s debt and investigation task.

### 17.13 Edge cases

Window loses focus during pause; multiple death-causing incidents; locale switch mid-thread; missing localization key; minimum resolution; pending decision on load; compact mode later cannot hide mandatory decision.

### 17.14 Эксплойты

Pause cannot be used to extend world deadlines unless simulation itself paused globally; repeated open/close no reroll; hidden debug flag marks save; source breakdown never reveals unknown enemy data.

### 17.15 Tests

Notification priority, pause tokens, queue, source breakdown parity, locale coverage/layout, contrast, keyboard navigation, pending load, no QML domain mutation.

### 17.16 Definition of Done

≥90% testers answer What/Why/Changed after major event; 0 important outcomes seen first only in flat log; RU/EN coverage 100% for slice; debug controls absent from release setting.

### 17.17 Технические изменения

Typed GameBridge signals/models; Theme and Strings singletons; pending decisions repository; new Inbox/Method/Incident components; Chronicle graph; remove domain calculations and most polling-derived change detection.

### 17.18 Не входит

Full UI skin replacement, voice acting, cinematic camera, mobile UI, compact companion window before core slice proof.

## 18. Глобальные инварианты

1. Major realm breakthrough never lowers base stats or action capacity without an explicit temporary suppression condition.
2. No enemy exists only because player power/need changed.
3. No resource reward exists without source, owner/producer and transfer.
4. No combat resolves for player before a pending incident is presented.
5. No place accepts an event forbidden by its tags unless an explicit exception source exists before the event.
6. No node is pure percentage; every node changes an action, rule, eligibility, consequence or mutually exclusive cost.
7. No NPC travels without origin, destination, intent, duration and arrival action.
8. No faction war begins from random relation drift alone.
9. No important outcome lacks a Chronicle cause and at least one changed persistent state.
10. Save/load reproduces the same pending outcome; it never rerolls domain RNG.
11. UI never claims certainty above actor/player knowledge.
12. A new system cannot enter production unless it passes anti-facade ≥8/10 and connects to three other systems.
