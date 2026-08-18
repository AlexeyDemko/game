# M0 baseline — deterministic contract

Дата фиксации: 13 августа 2026

Воспроизводимый отчёт запускается из `heavenly_flow`:

```powershell
python -m tools.m0_report
```

## Combat report

До M0 переход `Body Refinement 9 → Qi Condensation 1` уменьшал базовые показатели: для Body path `36.50 → 31.50` attack, `44.85 → 37.05` defense, `14.85 → 13.05` speed. Причина — sublevel обнулялся, а major realm не компенсировал потерянные восемь уровней.

После единого monotonic power budget:

| Path | BR9 attack/defense/speed | QC1 attack/defense/speed | Invariant |
|---|---:|---:|---|
| Sword | 43.80 / 31.05 / 16.50 | 54.00 / 37.80 / 19.00 | pass |
| Body | 36.50 / 44.85 / 14.85 | 45.00 / 54.60 / 17.10 | pass |
| Soul | 40.15 / 27.60 / 18.15 | 49.50 / 33.60 / 20.90 | pass |

Автотест проверяет все четыре доступных major-realm boundary для всех трёх paths.

## Event report

До M0 player event context содержал только регион. Поэтому обычный beast combat не мог доказать ни текущее место, ни источник зверя и мог возникнуть в городе.

После M0 250 принудительных кандидатов на контекст дали:

| Context | Beast eligibility | Beast incidents |
|---|---:|---:|
| Civilized city, no source | false | 0 |
| Wild danger place, local population source | true | 73 |

Городской зверь допустим только с явным источником-исключением, например `menagerie_escape`, `summoning` или `beast_tide`. Обычная генерация получает stable place ID, kind, tags, security и список источников.

## Economy report

M0 не перебалансирует экономику, а фиксирует отправную точку:

- 5 мест с магазином;
- 22 строки ассортимента суммарно;
- цены 6–18 spirit stones;
- 5 локальных поручений;
- ресурс стартового cultivation method имеет quest source.

Эта проверка является regression baseline, а не подтверждением глубины экономики. Полный переход к stock ownership, production и task dossiers запланирован в M3.

## Identity, definitions and RNG

- 13 текущих authored definitions проходят проверку уникальности, формата и ссылок без ошибок.
- Runtime IDs имеют namespaced формат `actor_<hash>`, `item_<hash>`, `place_<hash>` и создаются детерминированно внутри campaign seed.
- `world.geometry` и `combat.resolution` — независимые именованные потоки.
- Старые domain-вызовы `random.*` во время bootstrap/tick/сценарной команды исполняются внутри отслеживаемых `world.bootstrap`, `simulation.legacy` и `command.*`. Состояние и operation counter входят в repro packet.
- Оставшиеся прямые `random.*` отмечены как migration debt: они не обходят registry в scenario harness, но должны переводиться на узкие system streams по мере извлечения систем M1–M5. `ui/world_map.py` остаётся cosmetic-only.

Контрольный сценарий `m0-report-repro` с двумя командами даёт одинаковый state hash при повторном запуске в одном runtime. Точный hash печатает отчёт и не считается save compatibility contract до M6.
