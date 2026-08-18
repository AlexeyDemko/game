# M6 baseline — versioned save and multi-life continuity

Статус: выполнено 15 августа 2026.

## Что стало правдой

- Сохранение — отдельный aggregate формата `heavenly-flow.aggregate`, а не старые таблицы с заготовкой мира. Наличие legacy SQLite никогда не включает Continue.
- Слот хранит две транзакционные generation. Новая compressed JSON generation и указатель на неё записываются одной SQLite-транзакцией; SHA-256 проверяется до применения. При повреждении активной generation загрузчик автоматически берет предыдущую.
- Schema и game-state version записаны явно. Миграции последовательны; golden fixture проверяет `0 → 1`. Неизвестная или чужая схема отклоняется без частичной мутации runtime.
- Aggregate покрывает clock/speed/pause tokens, named RNG states и operation counters, instance-ID counters, мир/NPC/игрока, экономику и задачи, отношения и knowledge, Situation Director/event chains, Chronicle/battles/incidents, путешествие, cultivation warning, смерть/legacy/rebirth и debug flags. Story container зарезервирован для M7.
- Launcher показывает New / Continue / Load Selected только для валидных aggregate slots. Bridge предоставляет `saveGame`, `loadGame`, `saveSlots`, `saveState`; hot-load другой кампании требует возврата в launcher.

## Evidence

- `python -m unittest discover -s tests -v`: 73 tests pass.
- `python -m tools.m6_report`: десять reload cycles, 240 simulated hours, hash совпал 10/10; поврежденная active generation восстановлена из backup.
- Специальные round trips: mid-travel, mid-cultivation-decision, mid-combat и pending rebirth.
- Offscreen Qt/QML smoke: one root object; manual save and slot projection pass without QML errors.

## Осознанная граница

M6 не делает Chronicle интереснее сам по себе: он гарантирует, что причины, незавершенные истории и долгие жизни не теряются. Повторяющиеся routine actions должны сжиматься, а значимые Fates cards — возникать из конфликтов, перемен и authored story runtime M7. Это добавлено в критерии M7 и не подменено случайным flavor text.
