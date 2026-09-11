# MeCultivate SB4 — несколько боёв и повторная проверка связки

Статус: **закрыта по коду, миграции, автоматической трассе настоящего старта
и QML smoke 8 сентября 2026.** Живой пользовательский gate не выполнен.
Следующая сессия не начата.

План: `docs/actual/MECULTIVATE_SANDBOX_PLAN_ACTUAL.md`, SB4.
Вход: `MECULTIVATE_SB1.md`, `MECULTIVATE_SB2.md`, `MECULTIVATE_SB3A.md`.

## Результат для игрока

От обычного старта теперь есть короткий повторяемый цикл:

1. `road_training` открывает источник общего уворота;
2. источник изучается за 10 дней без прозрения;
3. известный приём можно отработать за 12 дней до уровня «Отработана»;
4. в любом достигнутом поселении доступен безопасный учебный поединок;
5. первый выигранный поединок открывает блок и даёт одно прозрение на разбор;
6. после семидневного отката блок можно включить в новую связку и проверить во
   втором бою. Реально сработавший блок получает опыт.

Учебный бой не меняет тело и припасы, но по-прежнему расходует оперативный
ресурс выбранного основания. Его опыт ограничен порогом первой ступени: глубже
приёмы растут в настоящих боях. Повтор не выдаёт новое прозрение.

Исход показывает не больше трёх причин, вычисленных из боевой записи: остаток
тела сторон, чаще всего применённый приём и число защитных реакций. Скорость и
повтор анимации не имеют доступа к состоянию мира и не увеличивают счётчик боёв.

## Закрытый интеграционный разрыв SB3

Полная SB3 не была закрыта на входе. В границах SB4 добавлены только две
необходимые связи:

- ранний источник `source_road_dodge` после существующей дорожной выучки;
- один command path `practice_technique` через `TechniqueLedger`, ограниченный
  первым уровнем.

Это убирает измеренный путь в 457 дней до первого доступного приёма и делает
цепочку SB4 возможной без fixture. Повторяемая практика крови, отдельное
выражение скорости практики на ступенях 1–3 и полная перекладка показателей в
QML не добавлялись: это не требовалось боевому циклу и не объявляется закрытым.

## Контракты core

### Encounter definitions и instances

`core/mecultivate/encounters.py` хранит три профиля данных:

- `defender` — прежний дорожный заслон;
- `fast_rival` — быстрый учебный соперник;
- `spirit_beast` — более тяжёлый зверь для размещения в SB7.

Два контекста доступны сейчас: старая засада на карте и учебный поединок в
физически достигнутом поселении. Зверь пока только профиль данных; скрытого
world placement у него нет.

`EncounterInstance` хранит стабильный ID определения и места, generation,
status, день предложения, следующий доступный день, флаг награды, собственный
seed, число реальных боёв и исход. `EncounterLedger` хранит все экземпляры
жизни, serial, активный ID, outcome receipts и счётчик боёв.

Один повтор учебного боя создаёт новый instance и новый seed. Исход переводит
его в cooldown на 7 дней. Дорожный экземпляр остаётся одноразовым. Receipt
`<instance>:outcome` не позволяет повторно применить последствия после load.

### Combat adapter и resolver

Новый `combat.resolve_fight` принимает профиль и instance ID, но использует тот
же `combat_resolver.duel`, подготовку и Replay. Старый `resolve_bandit_fight`
сохранён как совместимый wrapper. Resolver, VFX и боевой баланс не менялись.

Профиль задаёт только открытую карточку, stats/loadout, ресурс, фон и облик.
В записи появляются `encounterInstanceId` и `resultReasons`. Подготовка учебного
боя честно сообщает, что поражение не отнимет припасы и тело.

### Освоение приёмов

`TechniqueLedger.practice_to_student` поднимает известный приём ровно до 20 XP.
`gain_from_record(..., experience_limit=...)` по-прежнему считает только
`move_start` героя и дедуплицирует seed. Учебная встреча ставит lifetime-cap
20 XP; обычный бой этим пределом не ограничен.

## Save, state и presentation

Схема сохранения поднята **v3 → v4**, content version —
`mecultivate-sb4-2026-09-08`.

- новый root field: `encounters`;
- новые объектные контракты: `EncounterInstance`, `EncounterLedger`;
- миграция v3 синтезирует один `road_bandits` instance из прежних полей
  `encounter_*` и combat checkpoint;
- сохранение в `prepare` не считается проведённым боем; `replay/result` и уже
  закрытый старый бой сохраняют проведённый исход;
- v1/v2 проходят прежние миграции и затем v3 → v4;
- загрузка всех фаз оставляет игру на паузе, seed и receipt не меняются.

Старые поля `encounter_resolved`, `encounter_choice` и combat checkpoint пока
сохранены как совместимый контракт первой засады. Они не используются как
глобальный запрет повторяемых встреч.

Новые public commands:

- `PrototypeState.begin_encounter(id)` / bridge `beginEncounter(id)`;
- `PrototypeState.practice_technique(id)` / bridge `practiceTechnique(id)`.

Новая projection:

- `presentation()["encounters"]` — локальные доступность, цена, cooldown;
- `build.techniques[*].practiceAvailable/practiceDays/practiceReason`;
- `combat.encounterId`, `record.encounterInstanceId`, `record.resultReasons`.

В `ActivitiesPanel` есть компактная кнопка учебного боя, в `PathPanel` — кнопка
ограниченной отработки, в результате боя — до трёх причин.

## Проверки

Входной baseline до изменений:

```text
python -m unittest discover -s tests -q
885 tests — OK
```

После реализации:

```text
python -m unittest tests.test_mecultivate_sb4 tests.test_mecultivate_combat \
  tests.test_mecultivate_technique_progress tests.test_mecultivate_savegame -q
62 tests — OK

python -m unittest discover -s tests -q
894 tests — OK

python -m unittest discover -s combat_lab/tests -q   # из корня репозитория
128 tests — OK

python -m tools.mecultivate_content_report
exit 0; 2289 строк; проблем нет

python -m tools.mecultivate_text_report
exit 0; 2289 строк; проблем нет

python -m tools.qml_lint
exit 0

python -m compileall -q core ui tools tests
exit 0

python -m tools.mecultivate_hour_report
python -m tools.mecultivate_sb2_report
python -m tools.mecultivate_sb3_report
python -m tools.mecultivate_sb4_report
все exit 0
```

Трасса SB4: Тростниковая Заводь → дорожная выучка → изучение и отработка
уворота → первый учебный бой → изучение блока → второй бой со связкой
`block, dodge`. Завершение — день 74, два instance, два разных seed, две
победы, 20 XP блока, три причины исхода.

QML smoke без предупреждений:

- Activities: 1366×768;
- Path: 1920×1080;
- combat replay: 1920×1080.

Снимки просмотрены: панели не обрезаны, кнопка учебного боя помещается,
production Replay использует прежний фон и визуал. Первый запуск Combat Lab
выявил прежний разрыв после SB2: 11 из 128 тестов звали удалённый
`hero_combat_stats`. Узкий adapter Lab переведён на текущий
`effective_combat_stats`; повторный прогон — 128/128.

## Все изменённые файлы этой сессии

| Файл | Назначение |
|---|---|
| `core/mecultivate/encounters.py` | профили, определения, instances, cooldown и receipts |
| `core/mecultivate/technique_progress.py` | ранний источник, ограниченная отработка, cap учебного XP |
| `core/mecultivate/combat.py` | общий профильный adapter и причины исхода |
| `core/mecultivate/prototype_state.py` | команды, жизненный цикл встреч, последствия и projection |
| `core/mecultivate/savegame.py` | схема v4, контракты, migration v3 → v4, validation |
| `ui/mecultivate_prototype_bridge.py` | два public Qt slots |
| `ui/qml/mecultivate/ActivitiesPanel.qml` | вход в учебный бой |
| `ui/qml/mecultivate/PathPanel.qml` | вход во внебоевую отработку |
| `ui/qml/mecultivate/CombatOverlay.qml` | до трёх причин результата |
| `tools/mecultivate_content_report.py` | validation encounter definitions |
| `tools/mecultivate_sb4_report.py` | настоящая приёмочная трасса SB4 |
| `tests/test_mecultivate_sb4.py` | 9 проверок SB4 и миграции |
| `combat_lab/lab_core.py` | совместимость стенда с единым расчётом stats SB2 |
| `docs/actual/MECULTIVATE_SANDBOX_PLAN_ACTUAL.md` | статус SB4 |
| `docs/actual/README.md` | актуальный указатель ближайшей сессии |
| `docs/design/baselines/MECULTIVATE_SB4.md` | эта передача |

Все перечисленные игровые каталоги уже были untracked на входе, а рабочая
копия содержала многочисленные чужие изменения. Ничего чужого не откатывалось,
массовый add/commit не выполнялся.

## Не проверено и риски

- Не выполнен живой пользовательский прогон кликами и оценка удовольствия.
- Не проверены нестандартный DPI и resize ниже заявленного minimum window.
- Учебный бой пока общий для всех поселений; конкретные world placements и
  зверь принадлежат SB7.
- Кнопка учебного боя намеренно компактна; композицию экрана меняет SB5.
- Полная SB3 всё ещё не объявляется закрытой по UI/кровавой практике и отдельной
  матрице скорости практики ступеней 1–3.
- Автотесты доказывают детерминизм и достижимость, но не интерес.

## Точная точка входа следующей модели

Начать только **SB5**: собрать основной экран вокруг выбранного развития,
используя готовые `presentation()["encounters"]`, practice fields и combat
result reasons. Не менять resolver, encounter receipts, save v4 и Combat Lab
без доказанного интеграционного разрыва. Сначала сверить эту передачу с
рабочей копией и повторить полный baseline.
