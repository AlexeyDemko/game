# M2 baseline — Combat truth, warning and aftermath

Дата фиксации: 13 августа 2026

Воспроизводимые проверки запускаются из `heavenly_flow`:

```powershell
python -m tools.m2_report
python -m unittest tests.test_m2_combat -v
```

## Контракт видимого боя

Player combat теперь проходит цепочку:

`valid SituationSpec → pending CombatIncident → pause token → player response → resolver or avoidance → aftermath`

До ответа игрока не меняются HP, журнал боёв и состояние источника. Скорость заблокирована паузой инцидента. Доступны `engage`, `withdraw`, а при подходящем контексте — `negotiate` и `call aid`; недоступные ответы остаются видимыми с причиной. После принятого боя UI открывает Battles, но не раньше.

Каждый player battle хранит incident/situation/source/place IDs, objective, выбранный ответ, threat forecast, пошаговый replay, rule/damage breakdown, ранения, изменения владения и реакцию закона/свидетелей. Городской конфликт разрешается как supervised first blood, а не случайная смерть.

## Сила и экология

Realm budget задаётся непересекающимися authored bands: BR `100–180`, Qi `240–420`, Foundation `520–900`, Golden Core `1050–1800`, Nascent Soul `2100–3600`. Состояние, подготовка и явно названные exceptional rules меняют prepared power, не скрывая baseline realm gap.

В мир добавлены 4 ранних archetype, 6 читаемых moves и 6 persistent wounds. Beast population создаётся для конкретного habitat один раз, хранит definition/tier/count/state version и не масштабируется вслед за игроком. Победа может уменьшить популяцию; спор культиваторов может менять ownership; раны переживают serialization и со временем восстанавливаются.

## Числовые evidence

Детерминированная матрица содержит ровно 10 000 боёв по шести fixtures:

| Fixture | Player/left win | Mean turns | Gate |
|---|---:|---:|---|
| Equal duel | 48.71% | 14.33 | 40–60% |
| One-realm gap, higher realm | 94.00% | 12.78 | 80–95% |
| Perfect BR9 vs injured Qi1 | 54.59% | 13.49 | 45–65% exception |
| Prepared lower-realm counter | 54.23% | 12.58 | 45–60% exception |
| Equal ambush | 65.31% | 14.04 | 65–75% |
| BR5 vs Red-Mist Crane | 20.77% | 13.11 | 15–40% dangerous |

Все combat gates проходят. Максимальный обычный удар в equal fixture — 11.73% HP. Forecast calibration имеет максимальную ошибку 9.0 percentage points при блокирующем пороге 10.0. Flee/surrender и first-blood доказывают, что конфликт не обязан заканчиваться смертью.

Отдельный regression проверяет жалобу «в danger zone не происходят бои»: в 20/20 фиксированных seeds естественный pending encounter появился не позднее 300 ticks (median 80, maximum 284). Причиной прежней тишины была временная отметка provenance: после tick 0 локальная популяция ошибочно считалась источником «из будущего».

Точные sheet-stat числа из M0 остаются историческим снимком того milestone. M2 сохраняет monotonic invariant, но намеренно перебалансирует их под новый realm budget и числовую боевую матрицу.

## Ручная граница M2

Для функциональной проверки в danger place служит debug-кнопка `⚔`: она создаёт только допустимый локальный инцидент и отказывается работать в несовместимом месте. На карте у места показываются фиксированные known local threats.

M2 ещё не является тактической боевой игрой: после выбора `Engage` resolver пока разыгрывает бой автоматически. Party combat, mid-round commands, полноценные stance/counter choices, лечение и authored combat scenes относятся к последующим milestones. M2 доказывает честный вход, силу, источник и последствия боя — не финальную глубину боевой системы.
