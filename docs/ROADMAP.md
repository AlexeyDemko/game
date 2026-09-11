# Heavenly Flow — Production Roadmap

Версия: 2.0, 13 августа 2026  
Статус: каноническая история вех основной кампании M0–M10; не является планом MeCultivate
Принцип: сначала доказать причинный минутный цикл и одну глубокую провинцию; затем делать инфраструктуру длинной кампании, локализацию и расширение.

Актуальное направление новой игры: [`actual/README.md`](actual/README.md).

## Как пользоваться roadmap

Этот файл — краткий execution index. Полные задачи, формулы, риски, тесты и Definition of Done находятся в:

- [`archive/2026-08-22-pre-mecultivate/design/MASTER_DEVELOPMENT_PLAN.md`](archive/2026-08-22-pre-mecultivate/design/MASTER_DEVELOPMENT_PLAN.md) — исторический audit, core experience и выполненные milestones;
- [`design/SYSTEMS_DESIGN.md`](design/SYSTEMS_DESIGN.md) — system contracts, formulas, state machines and invariants;
- [`design/VERTICAL_SLICE.md`](design/VERTICAL_SLICE.md) — Reedfall Basin и поминутный опыт;
- [`design/WORLD_AND_NARRATIVE_BIBLE.md`](design/WORLD_AND_NARRATIVE_BIBLE.md) — sect, quests, events and story scenes;
- [`design/CONTENT_MATRIX.md`](design/CONTENT_MATRIX.md) — hard content ceilings;
- [`design/TECHNICAL_MIGRATION_PLAN.md`](design/TECHNICAL_MIGRATION_PLAN.md) — files, APIs, migrations, RNG/save/QML;
- [`design/PLAYTEST_AND_BALANCE_PLAN.md`](design/PLAYTEST_AND_BALANCE_PLAN.md) — deterministic scenarios and measurable gates.

Нельзя помечать milestone готовым по наличию UI/classes. Готовность определяется player outcome и test gates.

## 0. Product gate

Цепочка, которую должна доказать каждая крупная система:

```text
мир сформировал ситуацию
→ игрок понял контекст и доступные риски
→ подготовился и выбрал
→ профильная система разрешила outcome
→ мир сохранил последствия
→ появилась новая цель
```

Feature входит в production только если:

- проходит anti-facade ≥8/10;
- меняет действие/правило/eligibility/consequence, а не только процент;
- связана минимум с тремя другими системами;
- имеет deterministic fixture and measurable DoD;
- укладывается в content ceiling первой провинции.

### 0.1 Зафиксированные продуктовые принципы (14 августа 2026)

- **Нищий старт.** Первая жизнь начинается с одной позорной, неполной основной техники и одного слабого боевого фрагмента. Полный M3-набор не выдаётся автоматически.
- **Мир не подстраивает силу под игрока.** Ранний герой закономерно борется с голытьбой, слабыми бродячими культиваторами и повреждёнными зверями; гений великой секты является читаемой угрозой, а не честным scaled encounter.
- **Лестница угроз в духе Pendor.** В провинции сосуществуют запоминающиеся слабые, средние, элитные и почти легендарные группы. Их происхождение, состав, трофеи и поведение различаются; верхние ступени требуют техники, союзников и подготовки.
- **Редкое возвышение.** Полноценная техника приходит от учителя/секты, опасного наследия, редкого authored-события либо дорогого наследия следующей жизни. Heavenly Eye — исключительное знамение раз в десятки игровых дней, не регулярный лут.
- **Знание открывает интерфейс.** Stance появляется после боя, anatomy после осознанной сессии, dossier у барьера, provenance после сделки/контракта. Locked content даёт один намёк, а не восемь панелей.
- **Мастерство только от применения.** Боевая форма растёт, если реально использована; фоновая культивация не прокачивает весь набор приёмов.

## 1. Canonical milestones

### M0 — Truth baseline and deterministic contract

Оценка: 2–3 сессии. Отдельный PR: да.

- [x] Stable IDs для definitions/instances.
- [x] Named seeded RNG streams и воспроизводимый scenario harness.
- [x] Baseline combat/event/economy reports.
- [x] Failing → passing invariants: major realm monotonic stats, location/source validation.
- [x] Definition validation skeleton.

Готово: одинаковый seed + commands = одинаковый state hash; domain no longer adds untracked random paths in migrated scope.

Статус: выполнено 13 августа 2026. Evidence: `docs/design/baselines/M0_BASELINE.md`, `heavenly_flow/tests/test_m0_contract.py`, `python -m tools.m0_report`.

### M1 — Situated Situation Kernel

Оценка: 3–5 сессий. Зависимость: M0.

- [x] `PlaceContext`, law/security/tags/witnesses.
- [x] `ActorProvenance`, `SituationSpec`, eligibility reason codes.
- [x] Current-place propagation for player and event candidates.
- [x] Repetition/interruption budgets and causal IDs.
- [x] Crane-in-city rejection and explicit exception fixtures.

Готово: 100% important situations have cause/source/place/eligibility/stakes/resolver/consequence contract; incompatible-place rate = 0.

Статус: выполнено 13 августа 2026. Evidence: `docs/design/baselines/M1_SITUATION_KERNEL.md`, `heavenly_flow/tests/test_m1_situations.py`, `python -m tools.m1_report`.

### M2 — Combat truth, warning and aftermath

Оценка: 4–6 сессий. Зависимость: M1.

- [x] Monotonic realm power budget and threat forecast.
- [x] Ecological persistent enemy tiers; remove player-scaled beasts.
- [x] Pending combat incident, pause token and player response.
- [x] Objectives beyond death, escape/surrender, witness/law response.
- [x] Wounds, ownership transfer, source breakdown and replay link.
- [x] Six numerical scenarios and 10k simulation gates.

Готово: no player battle resolves unseen; unexplained realm upset = 0; testers identify top outcome causes.

Статус: выполнено 13 августа 2026. Evidence: `docs/design/baselines/M2_COMBAT_TRUTH.md`, `heavenly_flow/tests/test_m2_combat.py`, `python -m tools.m2_report`.

### M3 — Cultivation sessions and three real methods

Оценка: 7–11 сессий. Зависимости: M1, M2 effect vocabulary.

- [x] Vessel, meridians, foundation, injuries/deviation.
- [x] Session plan/preview/warning/resolution.
- [x] Five Elements, Yin–Yang, Precious Body state machines.
- [x] 8 nodes per method with incompatible behavioral choices.
- [x] 15 slice combat techniques and stance policy.
- [x] Prepared Body→Qi breakthrough and no stat regression.

Готово: three run traces diverge ≥45%; no pure percentage node; methods change route/schedule/social/combat plans.

Статус: выполнено 14 августа 2026. Evidence: `docs/design/baselines/M3_CULTIVATION_METHODS.md`, `heavenly_flow/tests/test_m3_cultivation.py`, `python -m tools.m3_report`.

### M4 — Resource ecology, ownership and meaningful tasks

Оценка: 5–8 сессий. Зависимости: M1, M3.

- [x] Producers, StockLots, ownership, reservations, consumers and routes.
- [x] Scarcity/price/access with visible reasons.
- [x] 18 slice resources, 12 recipes, finite critical stocks.
- [x] Replace Survey quests with first 4–6 world-state tasks.
- [x] Three acquisition routes for each critical resource.
- [x] RU/EN catalog boundary and Russian M4 task/market reading path (full literary localization remains M9).

Готово: no virtual reward/universal stock; 90-day economy has shortages but zero permanent deadlocks.

Статус: выполнено 14 августа 2026. Evidence: `docs/design/baselines/M4_RESOURCE_ECOLOGY.md`, `heavenly_flow/tests/test_m4_economy.py`, `python -m tools.m4_report`.

### M5 — NPC intent, knowledge and purposeful travel

Оценка: 6–10 сессий. Зависимости: M1, M4.

- [x] Need/goal/task planner, risk estimate and schedule.
- [x] Physical place presence and travel state machine.
- [x] Knowledge/belief provenance; no omniscient revenge.
- [x] Relationship axes, memories and obligations.
- [x] Background/Known/Tracked/Fated LOD.
- [x] Ten significant Reedfall NPC cores.

Cross-cutting correction: current Five Elements/Yin–Yang/Precious Body are mechanical families, not three globally unique techniques. The player starts with one damaged low-grade primary scripture with a real realm ceiling. M5 NPC cores receive believable access to different scripture grades and knowledge/rumors about better inheritances; acquisition and replacement are implemented through M7–M8 stories, sect access and dangerous places.

Готово: every NPC journey has origin/destination/intent/duration/arrival result; ≥80% testers explain tracked actions.

Статус: выполнено 15 августа 2026. Evidence: `docs/design/baselines/M5_NPC_INTENT.md`, `heavenly_flow/tests/test_m5_npc_intent.py`, `python -m tools.m5_report`.

### M6 — Versioned save and multi-life continuity

Оценка: 5–8 сессий. Зависимости: stable M0–M5 state.

- [x] Atomic aggregate save, schema/version/checksum/backup.
- [x] Persist clock/scheduler/RNG, world, actors, economy, situations, stories, Chronicle and legacy.
- [x] Mid-travel/mid-decision/mid-combat/rebirth round trips.
- [x] New/Continue/Load and safe failure messaging.
- [x] Golden migration fixtures.

Готово: 10-hour periodic reload and deterministic state hash pass; existing prototype DB is never presented as valid save.

Статус: выполнено 15 августа 2026. Evidence: `docs/design/baselines/M6_VERSIONED_SAVE.md`, `heavenly_flow/tests/test_m6_save_load.py`, `python -m tools.m6_report`.

### M7 — One complete sect and authored/systemic story runtime

Оценка: 8–12 сессий. Зависимости: M4–M6.

- [x] Unified `SectState`; remove duplicate runtime/manager path after migration.
- [x] Verdant Reed ranks, duties, contribution, facilities, mentors and discipline.
- [x] Internal factions and cause-driven conflict/succession.
- [x] Story beats with procedural casting, timeout/death continuation and persistent flags.
- [x] Chronicle/Fates significance filter: routine duties collapse into summaries; cards require a state change, conflict, discovery, relationship turn or authored beat, with acceleration-aware batching and personal arc variety.
- [x] Borrowed Breath, Promised Dose, Green Water/Iron Root and Reed Breach chains.
- [x] Scripture Hall access, teacher compatibility and the first safe replacement/restoration route for a primary cultivation scripture.

Готово: sect transforms in ≥2 ways and story continues without player; membership has opportunity cost.

Статус: выполнено 15 августа 2026. Evidence: `docs/design/baselines/M7_SECT_AND_STORY.md`, `heavenly_flow/tests/test_m7_sect_story.py`, `python -m tools.m7_report`.

### M8 — Integrated Reedfall vertical slice

Оценка: 10–16 сессий. Зависимости: M0–M7.

- [x] Seven places and nine routes in authored first province.
- [x] 10 significant NPC, 12 systemic tasks, 24 event archetypes, ≤42 story beats.
- [x] Progressive onboarding and skippable prologue.
- [x] Nищий старт и threat ladder T0–T5: голытьба/раненые звери → бродяги → организованные группы → ученики и культисты → региональные герои → бедствие.
- [x] Нет level scaling: для каждого tier заданы faction/source, tactics, tells, loot ceiling и причины обойти, договориться либо вернуться позже.
- [x] Regional climax with political + method actions and failure continuation.
- [x] First death/epitaph/legacy/world skip/second-life variation.
- [x] Causal Chronicle and complete battle/session/task information direction.
- [x] 3 damaged starter scriptures, 3 attainable mortal/spirit-grade scriptures and 2 high-grade inheritance trails with explicit owners, provenance, ceilings and non-gacha acquisition arcs.
- [x] Approved Living Ink map substrate, authored landmark silhouettes, real route overlay and fog-of-knowledge layer.

Готово: all seven proof statements покрыты integration-контрактами; deterministic 1h/10h surrogates, two-life test и content ceilings проходят. Реальные ручные 1h/10h sessions остаются player-acceptance gate, а не автотестом.

Статус: выполнено 15 августа 2026. Evidence: `docs/design/baselines/M8_REEDFALL_VERTICAL_SLICE.md`, `heavenly_flow/tests/test_m8_vertical_slice.py`, `python -m tools.m8_report`.

### M9 — RU/EN, settings and presentation

Оценка: 5–8 сессий. Зависимость: stable M8 text/definitions.

- [ ] String IDs and complete EN/RU catalogs/glossary.
- [ ] Литературная редактура xianxia-терминологии и имён поверх M4 critical-path каталога; новая строка из M5–M8 сразу получает ключ и русский draft.
- [ ] Locale switch in settings/start; layout/plural/fallback tests.
- [ ] Theme singleton and coherent dark/light palettes.
- [ ] Перенести в основную игру утверждённый в Quiet Cultivation визуальный язык: светлая рисовая бумага, тёплые пергаментные панели, тушь/минеральная акварель, нефритовые и золотые акценты, спокойная типографика и персонаж как главный визуальный фокус; тёмную синюю dashboard-палитру оставить только как опциональную тему.
- [ ] Debug UI separate from release UI and flagged saves.
- [ ] Eight high-value animations, fourteen cues and seven ambiences.
- [ ] Polish the implemented [Living Ink Map direction](design/map_concepts/README.md): animated Qi/influence overlays, zoom LOD, route hover forecasts and final theme/localization tokens.

Готово: 100% slice localization coverage; 0 raw player-facing domain/QML strings except approved debug; both themes and languages readable.

### M10 — Expansion gates, not automatic backlog

- [ ] Add method families 4–6 only after method divergence proof; expand to 18 authored primary scriptures across existing families only after scripture-hunt and replacement tests pass.
- [ ] Expand crafting only after voluntary preparation use.
- [ ] Add companion/romance only after remembered-NPC gate.
- [ ] Add festivals/tournaments only after calendar/Event Director stability.
- [ ] Add compact work-window as presentation of same simulation.
- [ ] Add second province only after Reedfall end states and cross-life stories are stable.

## 2. Nearest three sessions

### Session 1 — Truth harness

- Scenario fixture API and baseline metrics.
- Failing tests for BR9→QC1, city beast, resource provenance.
- Inventory global random and unstable IDs.

### Session 2 — PlaceContext/SituationSpec

- Typed place/source/actor contracts.
- Context propagation and validator.
- Disable incompatible spontaneous beast incident in migrated path.

### Session 3 — Pending combat contract

- Separate incident creation and resolution.
- Priority signal + pause + response.
- Ecological tier and realm budget.
- Six deterministic balance fixtures.

## 3. First implementation PR

Proposed branch/PR: `codex/situated-combat-contract`.

In scope:

- deterministic RNG skeleton and stable IDs;
- PlaceContext/SituationSpec/eligibility/provenance;
- current place in event candidate;
- pending player combat and pause signal;
- monotonic BR/QC power budget;
- city exception + wilderness beast fixtures;
- deterministic/location/provenance/combat invariant tests.

Out of scope: new art, all methods, economy, save/load, broad event pack.

## 4. Stop list

До завершения M3 нельзя:

- добавлять новые random event texts/items/sects/regions;
- расширять procedural technique generator;
- делать вторую карту или compact mode;
- балансировать player-scaled beasts коэффициентами вместо удаления source problem;
- включать Load без complete persisted state;
- переводить unstable bulk prose вручную;
- начинать visual polish, не связанный с alert/rule readability.

## 5. Contradictions with roadmap 1.0 and old documents

| Старое решение | Новое решение | Причина |
|---|---|---|
| Save/load — самый первый feature milestone | Save/load = M6 после стабилизации state M0–M5 | Иначе save schema цементирует facade/dict states; короткий fun loop проверяется in-memory |
| Localization/settings сразу после save | IDs/definition contract starts M0, full RU/EN = M9 | Architecture early, expensive translation only after stable slice text |
| Onboarding before method/combat redesign | Prologue authored now, implementation integrated M8 | Нельзя обучать правилам, которые будут заменены |
| Methods after infrastructure/localization | Methods = M3 immediately after context/combat truth | Они входят в first fun-triad and must prove game identity early |
| Combat/art late | Combat causality/balance = M2; art polish remains late | Invisible/unfair battle is core failure, not presentation backlog |
| Current places/quests listed as MVP-ready | Treat as prototype fixtures/facade | Code trace proves arrival-only objective and player-adaptive reward |
| Current main-method nodes described as depth | Replace entirely | They currently change only multiplier; insight has no completion consumer |
| Sects/conflicts considered one working system | Unify duplicate models in M7 | Runtime dicts and unused managers diverge |
| Current random events described as causal | Replace Director contract | Cause/source/place eligibility are not mandatory, rewards/enemies created on demand |

`docs/GDD.md` остаётся источником систем и контента основной кампании.
Датированный pre-forensic audit уже перенесён в
`docs/archive/2026-08-22-pre-mecultivate/CURRENT_STATE_AUDIT.md` и не является
свидетельством текущей готовности.

---

## Historical roadmap 1.0 — superseded, preserved for history

Ниже сохранён предыдущий план от 12 августа 2026. Его checklist не определяет новый порядок работ; он нужен для понимания принятых ранее решений.

Версия: 1.0, 12 августа 2026  
Принцип планирования: сначала законченный вертикальный срез Нижнего мира, затем расширение масштаба.

## 0. Точка старта

### Сделано в текущем проходе

- [x] Убрано непрерывное изменение цели tracked NPC от simulation tick.
- [x] Добавлено плавное реальное движение маркеров с защитой от быстрых разворотов A→B→A.
- [x] Добавлена кнопка тёмной/светлой темы.
- [x] Убраны стартовые благословения первой жизни.
- [x] Добавлен стартовый экран: New Game, Load Game, Exit.
- [x] `Load Game` оставлен отключённым до настоящего save/load.
- [x] Добавлены developer controls: cultivation ×10, immortality, auto-breakthrough, death.
- [x] Бессмертие защищает от системных и прямых путей смерти.
- [x] Добавлены smoke-тесты debug-функций; полный набор — 12 успешных тестов.
- [x] Старые планы перенесены в `docs/archive/2026-08-12-pre-gdd/`.
- [x] Сформированы новый GDD, аудит и roadmap.

## 1. Правила приоритета

Перед началом новой функции задаются четыре вопроса:

1. Помогает ли она закончить первую провинцию как кампанию?
2. Создаёт ли она решение, а не только новую статистику?
3. Использует ли она минимум две существующие системы?
4. Можно ли проверить её коротким сценарием и автотестом?

Если ответы в основном отрицательные, функция уходит в backlog независимо от привлекательности.

## 2. Milestone A — надёжное продолжение игры

**Приоритет:** следующий.  
**Оценка:** 3–5 рабочих сессий.

### Зачем

Без сохранения невозможно честно тестировать длинную жизнь, перерождение, развитие мира и будущий compact mode. Это фундамент, а не полировка.

### Работы

- [ ] Описать сериализуемый `GameState` отдельно от UI и открытого DB connection.
- [ ] Ввести `save_version` и таблицу/файл metadata.
- [ ] Сохранять: время/RNG, мир, places, NPC, игрока, inventory/equipment, методы/техники, отношения, секты, квесты, события, battles, rebirth/meta-state.
- [ ] Делать запись атомарно: temp → validation → replace.
- [ ] Добавить autosave slots и один ручной slot.
- [ ] Реализовать load + миграцию хотя бы `v1 → current`.
- [ ] Включить кнопку `LOAD GAME` только при наличии валидного сохранения.
- [ ] При повреждении показывать понятную ошибку и не портить последний рабочий save.
- [ ] Добавить round-trip тест и тест загрузки старой версии.
- [ ] Не сохранять developer toggles в обычный save.

### Готово, когда

1. Мир можно запустить, продвинуть на 500+ ticks, сохранить, закрыть и восстановить без расхождения ключевого состояния.
2. После загрузки продолжаются путешествие, квест и отношения.
3. Сломанный save не уничтожает резервную копию.
4. `Load Game` запускает реальное продолжение, а не новый seed.

## 3. Milestone B — settings, темы и локализация

**Приоритет:** сразу после каркаса save.  
**Оценка:** 2–4 сессии.

### Работы

- [ ] Ввести `SettingsStore`: theme, language, volume, skip_intro, debug_enabled.
- [ ] Сохранить выбранную тему между запусками.
- [ ] Вынести основные цвета в theme tokens; убрать самые частые литералы из страниц.
- [ ] Ввести локализационные ключи для QML и Python-событий.
- [ ] Подготовить `en` и `ru` словари и единый glossary терминов.
- [ ] Добавить переключатель RU/EN в стартовое меню и Settings.
- [ ] Перевести весь chrome UI, старт/смерть/перерождение и тексты первого часа.
- [ ] Валидировать отсутствующие ключи в тесте/CI.

### Важное ограничение

Не нужно вручную переводить тысячи будущих процедурных строк заранее. Сначала архитектура ключей и критический путь, затем контент переводится пакетами. Новые тексты после этого milestone не добавляются напрямую в QML.

### Готово, когда

- язык меняется без перезапуска либо с явно объяснённым безопасным перезапуском;
- нет смешения RU/EN на критическом пути;
- тема и язык переживают закрытие приложения;
- отсутствующий ключ виден разработчику, но не ломает игру.

## 4. Milestone C — пятиминутное вступление

**Приоритет:** первый новый игровой контент.  
**Оценка:** 4–6 сессий.

### Вертикальный сценарий «Сломанный Колокол»

1. Короткая сцена смерти/цикла.
2. Герой приходит в себя смертным в небольшом поселении.
3. Разговор и простое поручение знакомят с местом.
4. Путь к ближайшему landmark знакомит со временем и картой.
5. Опасное событие предлагает три способа воспринять ци.
6. Игрок явно выбирает один из трёх позорных методов.
7. Открывается основной интерфейс и цель первой жизни.

### Работы

- [ ] Добавить story scene model: текст, speaker, portrait/icon, варианты, conditions/effects.
- [ ] Добавить устойчивые story flags.
- [ ] Сделать progressive disclosure страниц.
- [ ] Добавить tutorial hints, которые не блокируют управление.
- [ ] Добавить Skip Intro после первого прохождения.
- [ ] При пропуске показать честный выбор метода и краткую завязку.
- [ ] Покрыть сценарий headless-тестом всех трёх ветвей.

### Готово, когда

Новый игрок за пять минут понимает: как идёт время, зачем карта, что такое основная техника, почему начало слабое и какая цель у первой жизни.

## 5. Milestone D — глубокая основная техника

**Приоритет:** главный системный milestone.  
**Оценка:** 8–12 сессий, разбить на два PR/итерации.

### D1. Data model и первые три семейства

- [ ] Перевести `CultivationMethod` на data-driven definitions с валидатором.
- [ ] Добавить method nodes, prerequisites, exclusive branches и effects.
- [ ] Добавить стабильность foundation, deviation и видимые условия.
- [ ] Сделать отдельный экран/секцию дерева метода.
- [ ] Реализовать по 5 значимых узлов для Five Elements, Yin–Yang и Precious Body.
- [ ] Каждый метод получает уникальное действие/состояние, а не только multiplier.
- [ ] Связать метод с прорывом, боем, путешествием и минимум одним типом событий.

### D2. Контент и личное прозрение

- [ ] Расширить первые три дерева до 7–9 узлов.
- [ ] Добавить Sword Heart, Dream/Soul и Blood/Demonic families.
- [ ] Добавить личные ветви, открываемые историей героя.
- [ ] Добавить восстановление утраченной главы и превращение flaw в достоинство.
- [ ] Добавить method resources в места, магазины, квесты и владение NPC.
- [ ] Добавить 2–3 визуальных акцента для ключевых состояний/прорывов.

### Контентный бюджет первой провинции

- 6 семейств основных методов;
- 3 стартовых позорных варианта;
- 7–9 узлов у каждого стартового/ключевого дерева;
- не больше 3 ресурсов одновременно требуется для одной ближайшей цели;
- минимум 2 качественно разных финала метода в Нижнем мире.

### Готово, когда

Два игрока с разными методами принимают разные решения на карте и в событиях, готовят прорыв по-разному и визуально понимают причину различия.

## 6. Milestone E — живые места и экономика

**Оценка:** 5–8 сессий.

### Работы

- [ ] Репутация отдельно для поселений/городов и сект.
- [ ] Ограниченный и обновляемый ассортимент магазинов.
- [ ] Местные цены, дефицит и спрос на материалы метода.
- [ ] Таверна как источник слухов, кандидатов и цепочек, а не отдельная мини-игра.
- [ ] Алхимик/целитель как сервис места.
- [ ] События в пути с контролируемой частотой и возможностью избежать риска.
- [ ] Изменение доступности маршрутов войной, опасностью или открытием.
- [ ] Realm/source rarity gates для предметов.
- [ ] Уникальные предметы сохраняют историю владельцев и могут стать целью NPC.

### Готово, когда

Выбор места зависит от билда, отношений и текущего состояния мира, а магазин нужен не только для продажи хлама.

## 7. Milestone F — вступление в секту и социальная прогрессия

**Оценка:** 7–10 сессий.

### Первая законченная секта

Сначала глубоко реализовать одну секту; две другие могут оставаться внешними политическими силами.

- [ ] Требования вступления и 2–3 альтернативных пути доступа.
- [ ] Ранги: внешний ученик → внутренний → основной/старший.
- [ ] Наставник и возможность взять ученика позже.
- [ ] Sect contribution и поручения без второй денежной экономики.
- [ ] Библиотека методов/техник с требованиями.
- [ ] Внутренний рынок и доступ к закрытым местам.
- [ ] Одна внутренняя фракция/конфликт.
- [ ] Обязательства во время войны или кризиса.
- [ ] Возможность изгнания, ухода и пути странника.

### Готово, когда

Вступление меняет доступный контент, отношения, риски и развитие метода, а не просто добавляет название под именем героя.

## 8. Milestone G — авторские истории внутри симуляции

**Оценка:** контентный поток, первый пакет 6–10 сессий.

### Технология

- [ ] Data-driven story chains с conditions, role casting, choices, flags и delayed consequences.
- [ ] Проверка валидности ссылок/локализации.
- [ ] Инструмент debug start/advance/inspect chain.
- [ ] Хроника показывает связь «причина → сцена → последствие».

### Первый пакет

- [ ] 8–12 коротких цепочек (долг, пропажа, соперничество, наследство, предательство).
- [ ] 2 средние истории места.
- [ ] 1 крупная история первой секты.
- [ ] 1 региональная арка, способная продолжиться без игрока.
- [ ] Минимум одна цепочка использует старого tracked NPC после перерождения.

### Готово, когда

Игрок узнаёт участников по предыдущим событиям, а выбор в сцене заметно меняет состояние через игровые годы.

## 9. Milestone H — боевой и визуальный контент

**Оценка:** 5–8 сессий для первого пакета.

- [ ] Архетипы: bandit, construct, demon, spirit.
- [ ] Для каждого: отдельный силуэт, базовое поведение и набор эффектов.
- [ ] Цвет/аура зависят от элемента и опасности.
- [ ] Replay подчёркивает ключевую технику и перелом боя.
- [ ] Травмы, захват предметов, долги и месть читаемо попадают в последствия.
- [ ] Единый набор иконок предметов по категориям и рамки редкости.
- [ ] Семантические анимации прорыва и 3–5 ключевых методов.

Не нужно производить сотни уникальных спрайтов до проверки игрового цикла. Сначала система силуэтов, палитр и деталей.

## 10. Milestone I — завершённая кампания Нижнего мира

**Оценка:** итоговый балансировочный этап.

- [ ] Ясная цепочка условий Вознесения.
- [ ] 2–3 варианта финального испытания по стилю метода.
- [ ] Кармический узел на основе истории текущей жизни.
- [ ] Эпилог провинции: секты, NPC, наследия и изменённые места.
- [ ] Продолжение после финала или New Cycle+ без потери хроники.
- [ ] Баланс 10–20 часов до первого сознательного Вознесения (уточняется тестами).
- [ ] Soak-тест мира на тысячи ticks и несколько перерождений.
- [ ] Полный regression: save/load, intro, методы, квесты, смерть, rebirth.

Только после этого разрешается полноценная разработка второй области.

## 11. Milestone J — следующая область мира

Следующая область должна добавлять новый закон игры. Предварительное направление: **Духовные провинции**, где методы формируют внешний домен, а секты становятся надрегиональными державами.

Перед production нужны ответы:

- чем отличается повседневный цикл;
- что сохраняется из Нижнего мира;
- как игрок наблюдает оставленных учеников/секту;
- какие новые решения появляются, кроме роста чисел;
- как новая карта не дублирует первую.

## 12. Milestone K — compact companion и polish

- [ ] Отдельный compact QML window на том же bridge.
- [ ] Hero/cultivation/time/critical feed + pause/open full game.
- [ ] Настройка always-on-top и безопасное закрытие.
- [ ] Никакой отдельной логики симуляции в compact UI.
- [ ] Финальный набор иконок, типографика, звуковые акценты.
- [ ] Accessibility: масштаб UI, отключение интенсивных вспышек, скорость replay.

Этот milestone можно частично вести параллельно с polish, но не раньше стабильного save/settings API.

## 13. Ближайшие три рабочие сессии

### Сессия 1 — Save schema

1. Инвентаризация runtime state.
2. `GameState v1` и сериализация в JSON/SQLite blob без Qt.
3. Round-trip player/world/NPC/relations тест.

### Сессия 2 — Load и start menu

1. Атомарный autosave + backup.
2. Реальное восстановление engine.
3. Включение `Load Game`, обработка ошибок и smoke-тест GUI.

### Сессия 3 — Settings/localization skeleton

1. Persistent theme/language.
2. Localization service и RU/EN glossary.
3. Перевод стартового экрана и верхнего chrome.

После этих трёх сессий начинается вступление, затем метод — не наоборот.

## 14. Backlog без обязательства

- алхимия как полноценная система рецептов;
- формации;
- питомцы/духовные звери-компаньоны;
- строительство собственной секты;
- аукционы;
- procedural technique creator;
- мировые бедствия;
- дополнительные высшие миры;
- Steam achievements/cloud saves.

Элементы backlog не должны попадать в активный спринт только потому, что их легко добавить. Каждый проходит правила приоритета из раздела 1.

## 15. Что не рекомендуется

1. **Сгенерировать сотни основных методов прямо сейчас.** Они будут отличаться названием и процентами, но не поведением.
2. **Сделать несколько новых карт до завершения первой.** Это умножит пустой контент и стоимость баланса.
3. **Разнести магазин, таверну, алхимика и квесты отдельными точками на карте.** Places уже дают правильный контейнер.
4. **Писать одну полностью линейную большую кампанию.** Она сломается о смерть NPC и симуляцию; нужны авторские цепочки с процедурным кастингом.
5. **Делать companion mode как приоритетную механику.** Он улучшает удобство, но не исправляет глубину игры.
6. **Показывать debug-кнопки в release build.** Они должны скрываться настройкой/флагом сборки.
7. **Добавлять новые валюты для каждой системы.** Spirit stones, sect contribution и Dao Points уже закрывают разные масштабы; новые ресурсы должны быть предметами/условиями.

## 16. Ритм разработки

Для каждого milestone:

1. Один короткий дизайн-сценарий и критерий готовности.
2. Сначала headless simulation/API.
3. Затем QML-представление.
4. Минимум один regression test на найденный баг и один сценарный тест функции.
5. Ручной запуск приложения и визуальная проверка обеих тем.
6. Отдельный небольшой commit/PR без кэшей, БД и артефактов.
7. После завершения — обновить audit/roadmap, а старую версию плана перенести в archive.
