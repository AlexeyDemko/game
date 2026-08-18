# Heavenly Flow — Master Development Plan

Статус: production baseline 1.0  
Дата ревизии: 2026-08-13  
Область: существующий Python/PySide6/QML-прототип и первая провинция Нижнего мира

## 1. Исполнительное решение

Heavenly Flow не требуется ещё один слой контента поверх текущего прототипа. Требуется заменить модель «генератор выбрал текст и сразу применил награду» на единую цепочку:

> состояние мира → допустимая ситуация → понятная игроку подготовка → решение → системное разрешение → устойчивое последствие → новая цель.

Уникальная игра здесь — не idle-культивация, не менеджер колонии и не каталог случайных новелл. Это однопользовательская **системная RPG о нескольких жизнях в одном запоминающем мире**, где игрок:

1. строит культиватора через основной метод, окружение, знания и отношения;
2. наблюдает автономных людей, но вмешивается в понятные, причинные ситуации;
3. рискует жизнью ради целей, которые переживают одно воплощение;
4. после смерти возвращается в мир, изменённый его решениями и чужой жизнью.

До доказательства этой фантазии запрещено расширять число провинций, методов, процедурных событий и декоративных экранов. Первая цель производства — законченный срез Body Refinement → Qi Condensation в одной провинции.

### Что меняется в приоритетах

- Save/load нужен до длинной кампании и перерождения, но **не раньше доказательства минутного игрового цикла**. Сначала три коротких вертикальных цепочки в памяти, затем версия сохранения их состояния.
- Архитектура локализации вводится одновременно со стабильными definition ID; полный русский перевод — после стабилизации текста среза.
- Светлая тема, compact window, вторая провинция, широкий crafting и основание собственной секты не являются доказательством fun и отложены.
- Основной метод, контекст места и значимый бой образуют первый fun-triad. Экономика, NPC и квесты подключаются как поставщики причин и последствий, а не как отдельные меню.

## 2. Метод аудита и источники

Полностью прочитаны `docs/GDD.md`, `docs/ROADMAP.md`, `docs/CURRENT_STATE_AUDIT.md`, `docs/DevelopmentRules.md` и материалы `docs/archive/`. Проверены Python-модели, `GameEngine`, генерация мира, QML bridge, семь основных QML-страниц и 12 существующих тестов. Выполнены unit/smoke tests и отдельная серия из 3000 боевых симуляций.

Референсы используются как источники принципов, не как шаблоны продукта:

- [Ascend From Nine Mountains — Steam](https://store.steampowered.com/app/3992260/): разные realm-механики, сборка стойки из техник, crafting с риском качества, отношения и меняющиеся по сезонам места.
- [Официальные обновления Ascend From Nine Mountains](https://steamcommunity.com/app/3992260/allnews/): отдельные breakthrough-процедуры, formation, уникальные эффекты condensation arts, companion combat, репутационные/токенные рынки и постепенное усложнение.
- [Amazing Cultivation Simulator — Steam](https://store.steampowered.com/app/955900/Amazing_Cultivation_Simulator/): cultivation laws, окружение, формации, tribulations, секты и последствия действий.
- [ACS Wiki — вторичный источник](https://amazing-cultivation-simulator.fandom.com/wiki/Amazing_Cultivation_Simulator_Wiki): связь laws, manuals, five elements, qi gathering, breakthrough quality, world locations и agencies.

Из ACS заимствуется принцип «знание правил превращается в преимущество»; управление десятками работников и строительство базы не переносятся. Из AFNM заимствуется принцип «каждый realm меняет действия»; конкретные школы, интерфейсы и контент не копируются.

## 3. Forensic audit

### 3.1 Карта реально существующих систем

| Система | Реализация и состояние | Реальные правила и связи | Вердикт |
|---|---|---|---|
| Simulation clock | `core/time_system.py`, `core/engine.py` | Часовой tick; personal/faction/regional/cosmological интервалы; QTimer вызывает `engine.update()` | Сохранить. Отделить domain time от UI refresh; важные ситуации должны останавливать время |
| World generation | `world/generator.py`, `world/regions.py`, `world/places.py` | 3–5 регионов, линейные связи, по hub/danger/sect/landmark на регион, NPC и секты | Сохранить географию и карту; заменить генерацию функционально одинаковых мест на authored province definitions |
| Places/travel | `engine.py:286–365`, `1479–1507` | Euclidean travel, минимум 8 часов, realm speed; `current_place_id` есть только у игрока | Расширить. Ввести location context, routes, schedule и пребывание NPC в place, а не только region |
| Main cultivation method | `systems/cultivation_methods.py`, `player.py`, `CultivatorPage.qml` | Три текста, один resource, три одинаковые refinement-точки; каждая даёт +4.5% скорости | Полностью переработать модель. Текущие «ноды» — фасад |
| Cultivation progress | `systems/cultivation.py`, `character.py`, `player.py` | Один progress bar; talent, qi density, path, flow и multiplier меняют скорость | Сохранить session math как основу, убрать пассивную полноту: добавить vessel, meridians, bottleneck, fatigue/deviation и подготовку |
| Breakthrough | `systems/cultivation.py`, `engine.py:1649` | Вероятность по realm/sublevel/talent/pill; провал отнимает progress/HP | Переписать major breakthrough. Оставить preview и resolver; результат должен зависеть от foundation, метода, места и подхода |
| Derived stats | `player.py:192–277`, `character.py:401–420` | Stage и sublevel линейно добавляют ATK/DEF; path, technique и equipment применяются | Срочно исправить budget. Переход BR9 → QC1 сейчас уменьшает ATK/DEF/Speed |
| Combat techniques | `systems/techniques.py`, `character.py:225–332` | Три active slots, modifiers, mastery, один move, elemental keyword status | Сохранить typed entities/mastery. Заменить генеративные проценты на проверенные effect modules и stance rules |
| Combat resolver | `systems/combat.py`, `engine.py:767–1108` | Turn loop, attack/defend/flee/skill, qi, cooldown, log, injury/death sync | Сохранить resolver и replay; переписать threat validation, action policy, preparation, wounds и presentation |
| Enemy spawning | `random_events.py:325–385`, `engine.py:956–979`, `825–855` | Beast создаётся в момент события, stage = player stage + random offset; тип места неизвестен | Удалить player scaling и spontaneous spawn. Враг обязан существовать/прибыть из ecology source до боя |
| Battle presentation | `BattlesPage.qml`, `ChroniclePage.qml`, bridge `746–779` | Полный replay есть после расчёта; вкладка не открывается при старте | Сохранить replay. Добавить pre-combat incident, priority signal, pause, stakes и aftermath |
| Random events | `systems/random_events.py` | Weighted event type по region danger/qi/relationship; immediate item/progress/combat | Заменить Event Director. Нынешний context не знает place, law, witness, source inventory или schedule |
| Event chains | `systems/event_chains.py` | Follow-up выбирается из type map, переносит несколько полей cause/object/target | Сохранить идею chain ID/delay; заменить случайный follow-up на authored/systemic consequence rules |
| Chronicle | `engine.py` logs, `ChroniclePage.qml` | Хранит строки и вложенный payload, иногда battle ID | Расширить до causal graph: cause IDs, consequence IDs, actors, place, rules, visibility |
| Quests | `engine.py:286–309`, `1580–1608` | Один Survey на danger-place; arrival автоматически завершает objective; reward совпадает с method resource | Удалить текущую модель как основной content. Оставить только временным fixture до новой task state machine |
| Economy/shop | `engine.py:1516–1578` | Все магазины имеют одинаковый бесконечный stock; три method resources всегда доступны; цены фиксированы | Переписать в stock ledger с production, ownership, demand, restock и access gates |
| Items/equipment | `systems/items.py`, `player.py` | Typed inventory, rarity, equipment slots, effects, provenance history; procedural factory | Сохранить inventory/ownership/history. Ограничить procedural items recipe-based affixes и region provenance |
| NPC AI | `characters/npc.py`, `world/generator.py:503–552` | Каждый tick выбирает приоритет; cultivate/explore/fight/rest; explore иногда меняет region мгновенно | Переписать вокруг intent/task/travel plan. Сохранить личности, цели, inventories, fate grades и LOD |
| Relationships | `systems/relationships.py` | Число, type, memories, obligations; бой меняет hostility | Расширить. Память должна влиять на доступ, помощь, слухи, testimony, vengeance и authored casting |
| Sects | Runtime dicts в `world/generator.py`; отдельный `systems/sects.py` | Engine использует dict-секты и упрощённую diplomacy; `SectManager` почти не подключён | Объединить в одну модель. `systems/sects.py` и `conflicts.py` — дублирующий изолированный дизайн |
| Faction conflict | `world/generator.py:609–660`, отдельно `systems/conflicts.py` | Random relation drift → war → random territory flip; detailed manager не используется | Заменить одной conflict state machine с causes, fronts, resource costs и participant incidents |
| Death/rebirth | `engine.py:1250–1450`, `player.py` | Causes, Dao score, one perk/technique/item, 1–3 year fast-forward, world continues | Сохранить как ключевую особенность. Нужны save state, NPC memory, legacy object и anti-farm rules |
| Save/load | SQLite schema и `_save_game()` | World rows вставляются; `_save_game` только пишет debug log; load отсутствует | После fun-triad реализовать versioned aggregate save; текущую БД не считать сохранением |
| Start/localization/theme | QWidget launcher, QML `Main.qml` | Start/Exit работают, Load disabled; строки hardcoded English; light theme меняет лишь часть shell | Launcher сохранить временно. Ввести string IDs; тему перевести в palette singleton после vertical slice |
| Tests | `heavenly_flow/tests/` | 12 smoke/unit tests проходят за ~0.6s | Сохранить, но заменить presence tests на invariants/coherence tests; один тест закрепляет нежелательный universal shop shortcut |

### 3.2 Проверенные цепочки исполнения

#### Цепочка A — квест «туда и обратно»

`WorldPage.Accept` → `GameBridge.acceptQuest()` → `GameEngine.accept_place_quest()` → копия quest в `player.active_quests` → `travelToPlace()` → `_advance_player_travel()` → только совпадение `target_place_id` меняет state на `return` → обратная поездка → `claim_place_quest()` → камни + `reward_resource`.

Причинная проблема: в `_initialize_places_and_quests()` reward заранее равен `player.cultivation_method.resource_name`; objective не имеет resolver, риска, наблюдения или предмета доказательства. Мир буквально подгоняет работу под текущую ноду.

#### Цепочка B — «нода» основного метода

`CultivatorPage.Refine` → `GameBridge.refineCultivationMethod()` → `GameEngine.refine_player_cultivation_method()` → `CultivationMethod.refine()` удаляет один resource и увеличивает `refinements` → `cultivation_multiplier` растёт на 0.045 → QML закрашивает следующий ромб.

Не меняются доступные действия, event eligibility, бой, place interaction, breakthrough condition или ресурсный цикл. Insight накапливается, но переход `level` нигде не реализован. Это подтверждённый фасад.

#### Цепочка C — незаметный бой игрока

`TimeSystem tick` → `GameEngine._process_simulation()` → `generate_random_event()` → `RandomEventsGenerator._select_event_type()` → combat payload → `_publish_procedural_event()` → `_apply_procedural_event_effects()` → `_resolve_player_combat_event()` → `CombatSystem.resolve_duel()` → `_record_battle()` → Chronicle payload и список Battles.

Бой полностью завершается до следующего refresh. Bridge не имеет `battleStarted`/`decisionRequested`; QML остаётся на текущей странице. Игрок видит его только если заметил Chronicle и вручную открыл replay.

#### Цепочка D — зверь и география

`_get_player_region_context()` передаёт region, qi, danger и всех NPC региона, но не `current_place.kind`, law или witnesses → `random_events._build_event(COMBAT)` выбирает имя зверя → `_beast_combatant(player.stage, danger)` создаёт его → бой.

Поэтому storm crane допустим в городе: resolver не может отличить городской парк от wilderness. NPC хранят только `region_id`; их собственный `FIGHT` при отсутствии цели также создаёт случайного зверя в регионе.

#### Цепочка E — NPC бой и память

`World.simulate_personal_layer()` → `NPC.tick()` → `evaluate_priorities()` → `execute_action(FIGHT)` → `engine.resolve_npc_combat()` → target из hostile/nearby либо новый beast → shared combat resolver → HP/item/death/relationship → private Fate log; известная/отслеживаемая смерть иногда поднимается в main Chronicle.

Сильная часть: outcome реально меняет HP, ownership, life/death и relationship. Слабая часть: intent, place, witnesses, crime и travel provenance отсутствуют; `_estimate_odds()` возвращает random.

#### Цепочка F — breakthrough и силовой провал

`CultivatorPage.Breakthrough` → bridge → `engine.attempt_player_breakthrough()` → `Player.attempt_breakthrough()` → `CultivationSystem.attempt_breakthrough()` → probability roll → stage/sublevel/progress/HP → Chronicle.

Derived stat formula использует `stage * constant + sublevel * constant`. Поэтому переход с Body Refinement 9 на Qi Condensation 1 уменьшает числовые статы. В контрольном состоянии Body path/Talent 50: BR9 = ATK 36.5, DEF 44.9, SPD 14.8; QC1 = ATK 31.5, DEF 37.1, SPD 13.1. Major breakthrough не должен ослаблять без отдельного публичного состояния suppression.

#### Цепочка G — смерть и продолжение мира

Combat/lifespan/debug death → `_handle_player_death()` → summary/Dao calculation → rebirth overlay → `complete_rebirth()` → ограниченный legacy selection → мир fast-forward 1–3 года через ticks → новый player, прежние NPC/world objects остаются.

Это наиболее ценная готовая цепочка, но без реального save/load и persistent authored flags она пока не выдерживает кампанию.

### 3.3 Количественные выводы

- Все 12 текущих тестов проходят. Они доказывают отсутствие crash и простые transitions, но не доказывают интерес, причинность или баланс.
- В 1000 боях для каждого Body-подуровня против danger-5 зверя, создаваемого текущим player-scaled spawner: BR1 выиграл 4.3%, BR5 — 79.6%, BR9 — 93.1%. Необъяснимое поражение BR9 возможно примерно в 6.9% таких боёв, хотя UI не показывает исключительную причину.
- Средняя generated beast stage при player stage 1 = 1.20, потому что диапазон `[-1,0,0,0,+1]` после clamp систематически несимметричен.
- Major realm transition регрессирует статы; значит текущий combat matchmaking нельзя балансировать настройкой drop chance — сначала нужен realm power budget.
- Shop, quest и method образуют замкнутый shortcut: exact resource всегда в shop, exact resource всегда в quest, resource всегда превращается в одинаковый multiplier.
- `systems/sects.py`/`systems/conflicts.py` и runtime dict-модели мира реализуют две несовместимые версии одной области; это технический долг, а не глубина.

## 4. Диагноз core experience

### 4.1 Уникальная фантазия

«Я — не центр сгенерированного мира, а одна судьба в его истории. Я изучаю реальные правила Пути, людей и мест, готовлю рискованное восхождение, оставляю последствия и возвращаюсь спустя годы, чтобы увидеть, во что они выросли».

Привязанность создают не коллекционные rarity, а:

- человек, которого игрок помнит по общей истории;
- метод, который изменился из-за конкретных решений;
- место, чьи правила были изучены и преобразованы;
- долг/клятва/вражда, пережившие смерть;
- предмет с владельцами и историей;
- мир, который не откатывается после поражения.

### 4.2 Что игрок делает во времени

| Интервал | Действия и вопрос игрока |
|---|---|
| 10 секунд | Считывает состояние: цель, место, время, риск, активный intent; выбирает паузу, inspection или реакцию на сигнал |
| 1 минута | Сравнивает 2–4 действия: культивационная сессия, разговор, работа, покупка, путь, разведка; понимает opportunity cost времени |
| 10 минут | Готовит малую цель: добывает ресурс несколькими путями, меняет schedule, собирает stance, лечит травму, договаривается с NPC |
| 1 час | Завершает системную/авторскую цепочку, переживает бой или breakthrough, видит delayed consequence и меняет план |
| Одна жизнь | Создаёт вариант метода, занимает социальную позицию, разрешает региональную арку, оставляет legacy и умирает с понятной эпитафией |
| Несколько жизней | Использует знание и ограниченные наследия, встречает потомков/учеников/врагов, меняет баланс провинции, готовит Вознесение |

### 4.2.1 Горизонты открытия

| Горизонт | Что игрок впервые понимает | Почему это не просто новый контент |
|---|---|---|
| 1 час | Место допускает одни события и запрещает другие; method flaw можно использовать тремя способами; бой начинается из конкретного конфликта | Открываются базовые причинные правила и первое build-поведение |
| 10 часов | Один stock связывает healer, sect trial и rival; NPC действует без игрока; региональная проблема имеет несколько политико-механических решений; смерть сохраняет последствия | Игрок переоценивает ранние решения и видит delayed payoff/cross-life context |
| 100 часов | Знание разных laws/realms позволяет находить нетривиальные совместимости; прежние воплощения стали чужими историями; higher regions меняют сами законы cultivation, а не только числа | Глубина возникает из композиции освоенных правил, lineage и изменившегося мира; этот горизонт строится только после доказательства первой провинции |

### 4.3 Где сейчас игра играет сама с собой

- бой рассчитывается и заканчивается без решения;
- NPC меняют регионы без видимого intent или route;
- sect relations дрейфуют случайно и территория меняет владельца без кампании;
- random events сразу дают предмет/progress;
- квест автоматически считает прибытие выполнением;
- cultivation bar растёт без планирования сессии;
- Chronicle сообщает outcome после факта, но редко создаёт новую decision card.

### 4.4 Первый fun-triad

1. **Cultivation Method + Session/Breakthrough**: три метода требуют разных действий, мест и ресурсов.
2. **Place Context + Event Director**: место определяет допустимость, источники, свидетелей и последствия.
3. **Combat Incident + Consequence**: бой имеет prelude, разведку, решение вступить/уйти/позвать помощь, паузу и aftermath.

Связующий минимум: finite resource stock и три authored NPC. Без него три системы не получают причин; полноценные секты, crafting и procedural volume пока не нужны.

## 5. Системная карта

```mermaid
flowchart TD
    P["Place: ecology, law, season"] --> R["Resources and economy"]
    P --> E["Situation eligibility"]
    N["NPC intent, memory, possessions"] --> E
    S["Sect duties, reputation, conflict"] --> N
    S --> P
    R --> M["Cultivation method and nodes"]
    P --> C["Cultivation session"]
    M --> C
    C --> F["Foundation, meridians, injuries"]
    F --> B["Breakthrough or tribulation"]
    M --> T["Techniques and stance"]
    T --> X["Combat resolver"]
    E --> X
    F --> X
    X --> K["Witness, reputation, ownership, wounds"]
    K --> N
    K --> S
    K --> Q["New tasks and authored flags"]
    Q --> E
    B --> L["Lifespan and new realm rules"]
    L --> D["Death and rebirth"]
    D --> G["Legacy and world time skip"]
    G --> N
    G --> Q
    E --> H["Causal Chronicle"]
    X --> H
    B --> H
    D --> H
```

Правило допуска: production-система должна иметь минимум три исходящих или входящих содержательных связи. Полная попарная матрица находится в `SYSTEMS_DESIGN.md`.

### Изолированные системы и решение

| Изолят | Почему изолирован | Решение |
|---|---|---|
| Method insight/refinements | Меняют только multiplier/UI | Переработать в method state machines; старые поля мигрировать в node choices |
| `SectManager`/`ConflictManager` | Engine использует другие dict-модели | Объединить вокруг stable `SectState`/`ConflictState`; старые классы удалить после migration tests |
| Gacha/Heavenly Eye | Создаёт предмет вне экономики | Не включать в slice; позже превратить в редкий omen с источником/долгом либо удалить |
| Legacy rarity item generation | Не обязан иметь владельца/место до события | Перейти к world treasure registry; procedural factory создаёт экземпляр только по recipe/source |
| Light theme | Меняет shell, но не palette компонентов | Отложить polish; затем общий Theme singleton и contrast tests |
| Legacy QWidget UI | Entry point его не использует | Удалить после паритета необходимых debug tools в QML |

## 6. Anti-facade production gate

Каждая feature-spec и PR проходят десять вопросов. Оценка 0/1; минимум 8/10, а вопросы 1, 3, 5 и 6 обязательны.

1. Удаление системы заметно меняет игру?
2. Игрок может построить вокруг неё стратегию?
3. Она создаёт неожиданный, но объяснимый результат?
4. Она оставляет delayed consequence?
5. Минимум три другие системы используют её состояние?
6. Игрок видит причину и влияние?
7. Знание даёт опытному игроку преимущество?
8. Есть минимум два разумных действия, включая отказ?
9. Есть opportunity cost/компромисс?
10. Это не скрытый генератор текста или процентов?

| Система текущего прототипа | Балл | Решение |
|---|---:|---|
| Travel time | 6 | Интегрировать routes, incidents, schedules и time opportunity cost |
| Typed combat + replay | 7 | Сохранить; добавить incident/agency/consequence |
| Current method refinement | 2 | Заменить |
| Survey quest | 2 | Удалить как production content |
| Static shop | 2 | Заменить stock economy |
| Relationship memories | 6 | Интегрировать в casting, access, testimony и delayed payoff |
| Rebirth/world skip | 7 | Сохранить; добавить persistent context и exploit guard |
| Random item discovery | 3 | Ограничить provenance/ownership/recipe rules |
| Fate tracking | 7 | Сохранить; tracked LOD и personal alerts сделать механически значимыми |

## 7. Производственная последовательность

Размер указан в сфокусированных рабочих сессиях по 2–4 часа, включая тесты и документацию. Каждый milestone допускает отдельный PR; нельзя начинать следующий, пока обязательные DoD предыдущего не выполнены.

### M0 — Truth baseline и deterministic contract (2–3 сессии)

- Проблема: случайность не воспроизводится, тесты подтверждают только наличие объектов.
- Результат: одинаковый seed + command log даёт одинаковый outcome; известны базовые метрики.
- Задачи: typed IDs; RNG streams; deterministic scenario harness; combat realm invariant; event/quest/economy audit fixtures; deprecation list.
- Данные/UI/контент: без нового контента; debug panel показывает seed, situation ID и reason codes.
- Тесты: reproduce 1000 ticks; BR9→QC1 never loses stats; no unseeded domain random calls.
- Ручная проверка: два запуска одного scenario имеют идентичные events/battles.
- DoD: deterministic hash совпадает; baseline report сохраняется как test artifact.
- Риски: скрытый global `random`; порядок обхода dict/list.
- Не входит: save UI, rebalancing всего combat.
- PR: да, `simulation-contract`.

### M1 — Situated Situation Kernel (3–5 сессий)

- Проблема: event не знает место, источник и допустимость.
- Результат: каждая ситуация объясняет why here/why now/where actor came from.
- Задачи: `PlaceContext`, `ActorProvenance`, `SituationSpec`, `EligibilityResult`, typed tags; validator; witnesses/law; repetition budget; causal IDs.
- Зависимости: M0.
- Data: authored definitions для settlement/city/wilderness/danger/sect gate.
- UI: incident card с cause/source/place/stakes/choices; reason tooltip.
- Контент: 8 fixtures, не 100 событий.
- Тесты: crane forbidden in ordinary city; beast tide exception allowed; actor must own/be assigned source.
- Ручная проверка: 200 forced candidates, 0 nonsense incidents.
- DoD: 100% resolved important events имеют cause/source/place/eligibility/result/consequence IDs.
- Риск: over-modeling; ограничить tags нуждами slice.
- Не входит: authored story runtime.
- Статус: выполнено 13 августа 2026; evidence — `design/baselines/M1_SITUATION_KERNEL.md` и `heavenly_flow/tests/test_m1_situations.py`.

### M2 — Combat truth, warning и interruption (4–6 сессий)

- Проблема: силовые провалы и невидимый бой.
- Результат: игрок понимает угрозу, может подготовиться/отказаться, видит начало и итог.
- Задачи: monotonic realm budget; ecological threat tier; encounter validator; pre-combat state; important pause; choice engage/withdraw/negotiate/call aid where eligible; witness/crime outcomes; wounds; outcome breakdown.
- Зависимости: M1.
- Data: 4 enemy archetypes, 6 moves, 6 wound definitions.
- UI: modal/nonmodal battle alert, threat comparison, Battle page auto-open only on accepted important combat, aftermath panel.
- Тесты: числовые invariants из `PLAYTEST_AND_BALANCE_PLAN.md`.
- Ручная проверка: equal duel, +1 realm, BR9/QC1, counterbuild, ambush, beast.
- DoD: 0 background player combats; 100% battles have a valid initiating situation and known aftermath.
- Риск: слишком частые паузы; importance tiers и queue.
- Не входит: party combat, arena tournaments.
- Статус: выполнено 13 августа 2026; evidence — `design/baselines/M2_COMBAT_TRUTH.md`, `heavenly_flow/tests/test_m2_combat.py` и `python -m tools.m2_report`.

### M3 — Three real cultivation methods (7–11 сессий)

- Проблема: method nodes — одинаковые проценты.
- Результат: Five Elements, Yin–Yang и Precious Body требуют разных расписаний, мест, ресурсов и risk responses.
- Задачи: cultivation session command/preview; meridian/foundation/injury state; three method state machines; 8 nodes each; incompatible branches; method-specific event actions; breakthrough preparation.
- Зависимости: M1, часть M2 для combat effects.
- Data: 24 nodes, 9 flaws/evolutions, 12 method resources/states.
- UI: method diagram, preview delta/risk/source, session planner, node comparison.
- Тесты: каждый node меняет action/rule/eligibility/compromise; no pure +X% node.
- Ручная проверка: одна и та же цель решается тремя различными маршрутами.
- DoD: build divergence metrics проходят; major breakthrough never stat-regresses.
- Риск: три мини-игры; общий session framework, разные rulesets.
- Не входит: остальные семь method families.
- Статус: выполнено 14 августа 2026; evidence — `design/baselines/M3_CULTIVATION_METHODS.md`, `heavenly_flow/tests/test_m3_cultivation.py` и `python -m tools.m3_report`.

### M4 — Resource ecology, stock economy и meaningful work (5–8 сессий)

- Проблема: ресурс возникает под игрока и бесконечно продаётся.
- Результат: игрок понимает, где ресурс производится, кто им владеет и почему он доступен.
- Задачи: resource nodes, stock ledger, producers/consumers, restock, routes, scarcity/price, ownership/crime, three acquisition routes; task contracts вместо Survey.
- Cross-cutting: RU/EN catalog boundary и русский critical path для market/tasks; полный литературный xianxia-pass после стабилизации текста в M9.
- Progression correction: первая жизнь получает одну ущербную технику; остальные M3 forms становятся наградами учителя, места, наследия и исключительно редкого omen. Mastery начисляется только использованной форме.
- Зависимости: M1, M3.
- Data: 18 resources, 12 recipes, 3 markets, 8 systemic work definitions.
- UI: stock/source/history/demand, route and seasonal forecast, contract provenance.
- Тесты: no reward not reserved/owned; shop cannot sell absent stock; method resource never guaranteed.
- Ручная проверка: Moon Dew через покупку, услугу NPC, night harvest или theft, каждый путь с ценой.
- DoD: shortage observable and recoverable; economy не deadlock-ится 90 дней.
- Риск: spreadsheet burden; показывать только player-relevant chains.
- Не входит: auction simulation, inter-province trade.

### M5 — NPC intent, relationships и purposeful travel (6–10 сессий)

- Проблема: NPC культивируют/телепортируются/дерутся без плана.
- Результат: известный NPC имеет текущую цель, расписание, владения и память; его путь объясним.
- Задачи: need/goal planner; task/travel state machines; place presence; knowledge; risk estimate; duties; memories/obligations; LOD tiers; three relationship payoffs.
- Зависимости: M1, M4.
- Data: 10 authored NPC cores + procedural background profiles.
- UI: «что известно», intent and ETA, rumor uncertainty, relationship memory and leverage.
- Тесты: every travel has origin/destination/intent/duration; no omniscient NPC; tracked/fated deterministic soak.
- Ручная проверка: следить 30 дней за mentor/rival/merchant и объяснить каждое крупное действие.
- DoD: ≥80% playtesters correctly answer why tracked NPC travelled/acted.
- Риск: simulation cost; LOD and scheduled evaluation.
- Не входит: romance depth, dynasties.
- Cross-cutting: различать family и конкретное главное писание. Significant NPC получают grade/ceiling/provenance своего наследия и знания только о тех писаниях, о которых действительно могли узнать. Стартовый герой остаётся владельцем ущербной копии, а не полноценной техники высокого класса.
- Статус: выполнено 15 августа 2026; evidence — `design/baselines/M5_NPC_INTENT.md`, `heavenly_flow/tests/test_m5_npc_intent.py` и `python -m tools.m5_report`.

### M6 — Versioned save and multi-life continuity (5–8 сессий)

- Проблема: длинный slice и rebirth нельзя доверять без сохранения.
- Результат: player/world/situations/economy/stories/RNG полностью продолжаются после load.
- Задачи: aggregate save schema; migrations; atomic slots; command/RNG counters; autosave safety; legacy object/world flags.
- Зависимости: stable state из M0–M5.
- UI: New/Continue/Load, slot metadata, incompatible save message.
- Тесты: round-trip hash, mid-travel, pending battle, pending story, rebirth, migration.
- DoD: 10-hour soak with periodic reload has no divergence/data loss.
- Риск: сериализация QML-derived state; сохранять только domain.
- Не входит: cloud saves.

### M7 — First sect and authored/systemic story framework (8–12 сессий)

- Проблема: секта — список, события — строки.
- Результат: Verdant Reed Sect имеет доступ, outer/inner ranks, duties, mentors, library/shop, conflict and consequences with/without player.
- Задачи: unified sect model; reputation/contribution; access gates; story scene state machine; procedural casting; delayed flags; conflict timeline; Scripture Hall, teacher compatibility и первая полноценная арка восстановления/смены главного писания.
- Зависимости: M4–M6.
- Data: одна секта, 5 internal roles, 3 ranks in slice, 4 story chains.
- UI: place-with-services, sect status, duties, politics, scene choices.
- Тесты: story continues without player; expulsion/death/rebirth branches; stock/access tied to rank.
- DoD: минимум две разные траектории секты после regional climax.
- Риск: authored combinatorics; explicit state tables and bounded casting.
- Не входит: founding own sect, full wars.

### M8 — Vertical slice integration and first life (10–16 сессий)

- Проблема: системы ещё могут ощущаться демо-панелями.
- Результат: законченная 3–10-часовая первая жизнь из `VERTICAL_SLICE.md`.
- Задачи: onboarding, progression gates, 8–12 quests, 3–5 stories, regional climax, death/epitaph/rebirth return, pacing pass.
- Зависимости: все M0–M7.
- Data/UI/content: точный бюджет `CONTENT_MATRIX.md`; release/debug separation; English baseline strings via IDs.
- Тесты: 1h, 10h, multi-life, narrative payoff, accessibility.
- DoD: все семь slice proof statements проходят; no critical coherence violation in 10 runs.
- Риск: content masks systems; каждую scene проверять anti-facade gate.
- Не входит: higher province, broad crafting, 10 methods.

### M9 — Localization, Russian release text and presentation pass (5–8 сессий)

- Проблема: hardcoded English, inconsistent theme, weak audiovisual hierarchy.
- Результат: RU/EN toggle, complete slice translation, coherent palettes, readable alerts and limited VFX/audio.
- Задачи: string catalogs/plurals/format args; font/fallback; palette singleton; localization CI; event icons, 6 high-value animations/sounds.
- Зависимости: stable slice text and definitions.
- DoD: 0 raw player-facing strings in domain/QML except approved debug; both languages fit minimum window.
- Не входит: full art replacement, voice acting.

### M10 — Depth expansion after fun proof (по отдельным gates)

- Добавить ещё три method families только после divergence success трёх первых.
- Добавить crafting/refinement depth только если resource preparation удерживает интерес.
- Добавить companion/romance только после remembered-NPC metrics.
- Добавить festivals/tournaments как scheduled world activities после стабильного calendar director.
- Добавить compact companion window после доказанной основной кампании; это alternative presentation, не отдельная simulation.
- Добавить вторую провинцию только после прохождения первой кампании без новых systemic gaps.

## 8. Ближайшие три рабочие сессии

### Сессия 1 — Truth harness

1. Ввести scenario fixture API без изменения production behavior.
2. Зафиксировать current combat/economy/event metrics.
3. Написать failing tests: BR9→QC1 monotonic stats; city rejects wild beast; quest reward requires world source.
4. Инвентаризировать global random и stable IDs.

Выход: небольшой PR с тестовой инфраструктурой и доказанными failures, без «балансировки на глаз».

### Сессия 2 — PlaceContext + SituationSpec

1. Добавить typed place tags/law/security/witness/source.
2. Протащить контекст `current_place` через engine в event candidate.
3. Ввести validator и reason codes.
4. Отключить неподтверждённый spontaneous beast combat в несовместимых местах.

Выход: первая видимая причинность; город больше не принимает wild encounter без exception source.

### Сессия 3 — Combat incident contract

1. Разделить pending combat и resolution.
2. Добавить bridge signal/incident card/pause.
3. Ввести ecological enemy tier и threat preview.
4. Исправить monotonic realm budget и проверить шесть deterministic scenarios.

Выход: первый законченный PR-кандидат, где бой нельзя не заметить и его сила объяснима.

## 9. Первый PR и границы scope

Первый feature PR: **`codex/situated-combat-contract`**.

Входит:

- deterministic RNG stream skeleton;
- stable situation/place/actor IDs;
- `PlaceContext`, `SituationSpec`, eligibility/provenance validator;
- current-place propagation;
- pending player combat state and important pause signal;
- monotonic Body Refinement/Qi Condensation combat budget;
- tests: location eligibility, provenance, combat power invariants, deterministic replay;
- один city exception fixture (escaped menagerie beast) и один wilderness beast fixture.

Не входит:

- новый визуальный бой;
- все методы;
- экономика;
- новые квесты;
- save/load;
- массовый content generation.

## 10. Что удалить или вывести из production path

- `Survey {danger}` как основной квестовый template; оставить лишь test fixture до замены.
- exact `reward_resource = current method resource`.
- бесконечный одинаковый stock всех городов.
- player-scaled beast creation.
- random sect relation drift без incident/resource cause.
- `_estimate_odds()` на случайном числе.
- пассивные method diamonds, дающие только multiplier.
- direct progress/item random events без situation/resolver.
- `Heavenly Eye` gacha из vertical slice; вернуть только с world provenance либо удалить.
- legacy QWidget main UI после QML debug parity.
- одну из двух sect/conflict моделей после миграции.

Удаление производится отдельными безопасными PR после replacement tests, а не массовой чисткой заранее.

## 11. Осознанно отложенные и отклонённые идеи

| Идея | Решение | Причина |
|---|---|---|
| Сразу 12–20 методов | Отклонить сейчас | Три production-ready метода лучше докажут divergence; остальные становятся multiplier catalog |
| Полный colony management как ACS | Отклонить | Противоречит личной наблюдательной RPG и размывает NPC-привязанность |
| Отдельная мини-игра для каждого craft | Отклонить | Создаёт параллельные интерфейсы; crafting должен использовать общие состояния method/environment/risk |
| Основание своей секты в первой провинции | Отложить | Нужны доказанные membership, politics и economy; иначе это пустой экран |
| Вторая/высшая карта | Отложить | Новая география умножит фасад; первая должна стать законченной кампанией |
| Compact work-window | Отложить до M10 | Полезен как режим наблюдения после появления содержательных decisions/alerts |
| Визуальный polish карты/иконок | Ограничить slice readability | Нынешняя карта уже достаточна для теста механик; art pass не исправит причинность |

## 12. Критерий готовности первой провинции

Первая провинция готова к расширению, когда одновременно выполнено:

1. три метода приводят к статистически и качественно различным планам;
2. 100% важных событий имеют видимые cause/source/place/stakes/consequences;
3. необъяснимых боёв в 10-часовых тестах — 0;
4. игрок принимает не менее 6 значимых решений в час, но получает не более 4 hard interrupts;
5. минимум 70% значимых outcomes создают новый task, relationship, scarcity, story flag или place change;
6. после 10 часов игроки по имени помнят минимум трёх NPC и могут пересказать причинную цепочку с каждым;
7. первая смерть меняет контекст второй жизни, а не только числовой бонус;
8. save/load, deterministic replay и localization IDs стабильны;
9. все системы vertical slice проходят anti-facade gate ≥8/10;
10. команда может добавить новый authored quest/event через definitions и resolvers без правки монолитного `GameEngine`.

## 13. Связанные документы

- `SYSTEMS_DESIGN.md` — формулы, state machines и полные системные спецификации.
- `VERTICAL_SLICE.md` — первая провинция и поминутный опыт.
- `WORLD_AND_NARRATIVE_BIBLE.md` — правила мира, секта и authored chains.
- `CONTENT_MATRIX.md` — точный бюджет контента.
- `TECHNICAL_MIGRATION_PLAN.md` — привязка к файлам и миграции.
- `PLAYTEST_AND_BALANCE_PLAN.md` — deterministic tests, simulations и метрики.
