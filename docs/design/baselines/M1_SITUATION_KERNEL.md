# M1 baseline — Situated Situation Kernel

Дата фиксации: 13 августа 2026

Воспроизводимый отчёт запускается из `heavenly_flow`:

```powershell
python -m tools.m1_report
python -m unittest tests.test_m1_situations -v
```

## Что теперь является ситуацией

Каждый принятый процедурный инцидент проходит один контракт:

`candidate → eligibility → visible → resolved → archived`

Контракт хранит runtime ID ситуации, archetype, cause/source IDs, точное место, проверку допустимости, stakes, resolver, result и consequence IDs. Источник обязан существовать, находиться в том же месте и иметь разрешённый тип. Для действий с authority отдельно проверяются owner/assignment.

Шесть типов мест получают authored tags, law, security и witness policy: settlement, city, wilderness, danger, sect gate и landmark. Player/NPC-контекст теперь использует точное `current_place_id`, а не только регион.

## Контрольные fixtures

В `tests/test_m1_situations.py` зафиксированы восемь содержательных контекстов:

1. Выдуманный зверь в городе — запрещён.
2. Явный beast tide в городе — разрешён.
3. Локальная популяция зверей в danger habitat — разрешена.
4. Популяция из другого места — запрещена.
5. Непроверенный побег из menagerie — запрещён.
6. Состояние landmark может породить discovery.
7. Секта может действовать у собственных ворот.
8. Та же секта не может быть источником из другого места.

Дополнительный fixture проверяет, что actor authority принадлежит только owner или явно назначенному actor.

## Stress evidence

Детерминированный прогон `python -m tools.m1_report`:

| Metric | Result |
|---|---:|
| Forced candidates | 200 |
| Accepted after anti-spam budgets | 36 |
| Important accepted | 20 |
| Complete important contracts | 20/20 |
| Incompatible-place accepted | 0 |
| Ordinary city beast incidents | 0 |

Повтор одного archetype от неизменившегося источника получает decay, затем исчерпывается. Новый `source_state_version` сбрасывает repetition fingerprint. Interruption budget допускает не больше четырёх важных сигналов за 24 ticks. Causal graph отклоняет циклы.

## UI и граница M2

Important-инцидент показывается поверх игры карточкой `Situated Incident`: what, why here, source, stakes, result, cause/consequence IDs и раскрываемый rule breakdown. Карточку можно архивировать.

M1 проверяет существование и объяснимость ситуации. Остановка симуляции перед боем, threat forecast и содержательный ответ игрока относятся к M2 и намеренно не имитируются мгновенной декоративной кнопкой.
