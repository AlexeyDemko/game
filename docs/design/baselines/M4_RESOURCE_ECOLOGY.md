# M4 — Resource ecology acceptance

Дата: 14 августа 2026. Канонический запуск: `python -m tools.m4_report` из `heavenly_flow`.

## Что теперь истинно в симуляции

- 18 resource definitions, 12 recipe contracts, 6 cause-driven task templates и ровно 3 начальных рынка.
- Предмет на рынке — свободная часть конкретного `StockLot`: source, producer, owner, quality, reservations и history существуют до действия игрока.
- Покупка переносит lot; отсутствие свободного lot блокирует покупку. Цена показывает base value, scarcity, route risk и free/desired stock.
- Поручение резервирует и ресурс, и деньги giver при принятии. Прибытие только открывает три подхода; выбранный подход меняет condition/next cycle источника. Claim переносит зарезервированный lot, а не создаёт reward item.
- Critical resources имеют минимум три реальных направления: рынок, работа/услуга у источника и рискованный прямой сбор. Социальные favor/theft routes остаются контрактами для M5/M7, где появятся NPC intent, trust и law action.
- Producers, consumer demands и trade routes обновляются по дням. 90-дневный deterministic soak намеренно видит дефицит Moon Dew, последующее производство и отсутствие permanent deadlock.

## Связанные коррекции прогрессии

- Новый герой знает одну позорную форму вместо шести M3 forms.
- Фоновая культивация медленно упражняет только одну cultivation-compatible форму; бой — только реально использованные moves.
- Heavenly Eye впервые открывается через 10–20 дней, затем через 30–90 дней.
- Слабая жизнь даёт 1 Dao Point; kills/число техник больше не являются прямым farm multiplier.
- UI раскрывает planner, anatomy, stance, economy provenance и breakthrough dossier после соответствующего знания.

## Локализация

M4 ввёл ключевой RU/EN catalog boundary, русский режим по умолчанию, переключатель в header, русские task names/descriptions, ресурсы и основные market/task labels. Полная литературная редактура методов, Chronicle и системных сообщений остаётся M9: текущая архитектура позволяет переводить новые M5–M8 строки один раз по стабильным ключам.

## Acceptance gates

- `python -m unittest discover -s tests -v`: 58 tests.
- Offscreen Qt/QML load: one root object, no Python/QML binding errors.
- Report: conservation passes; negative lots = 0; shortage count > 0; permanent deadlocks = 0.
