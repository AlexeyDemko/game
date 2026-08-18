# Map visual direction

Статус: вариант 1 утверждён как целевое визуальное направление 15 августа 2026.

## Концепты

1. [Living Ink Map](variant-01-living-ink-map.png) — **утверждённая основа**. Светлая рисовая бумага, тушь и минеральная акварель; реальные горы, реки и уникальные силуэты мест вместо кругов и квадратных нод.
2. [Cultivation World Diorama](variant-02-cultivation-world-diorama.png) — референс для объёма отдельных городов, сект, пиков и опасных земель.
3. [Celestial Jade Atlas](variant-03-celestial-jade-atlas.png) — референс для потоков Ци, тумана знаний, влияния сект и управления информационными слоями.

Изображения созданы встроенным ImageGen в режиме `ui-mockup`. Краткие prompt-направления: `Living Ink Map` — традиционная китайская тушь и акварель на светлой бумаге; `Cultivation World Diorama` — объёмный 2.5D ландшафт; `Celestial Jade Atlas` — чистый небесный атлас с нефритовыми динамическими слоями. Во всех prompt запрещены node graph, квадратная сетка, тёмный фон и нагромождение маркеров.

## Целевой гибрид

- Основа, палитра и композиция — вариант 1.
- Уникальные объёмные силуэты ключевых мест — умеренно из варианта 2, без перехода к тяжёлой 3D-диораме.
- Потоки Ци, туман знаний, границы влияния и переключаемые слои — из варианта 3.
- Это игровая карта одной авторской провинции, а не статичная иллюстрация и не граф из нод.

## Реализация на текущем стеке

Текущий `WorldPage.qml` уже использует `Canvas`, динамические дороги, `Repeater` для мест и движущихся персонажей. Целевой вид не требует смены Python/PySide6/QML.

Карта собирается из слоёв:

1. Авторская светлая растровая подложка провинции без текста и игровых маркеров.
2. Маски биомов, высот, воды и знания; при необходимости несколько тайлов для масштабирования.
3. Динамические `Shape`/`Canvas`-слои дорог, рек, выбранного маршрута, влияния, опасности и потоков Ци.
4. Отдельные прозрачные иллюстрации городов, сект, пиков, руин и опасных мест.
5. QML-маркеры игрока и NPC, подписи с LOD, hover/selection и существующая панель места.
6. Очень лёгкие shader/opacity-анимации облаков, воды и Ци; симуляция остаётся в Python.

Главный риск — не возможности QML, а производство согласованного арта и производительность при неограниченном количестве прозрачных слоёв. Для первой провинции с 7–15 значимыми местами риск низкий. Для большого мира применяется иерархия `world → province → local map`, отсечение невидимых объектов и LOD, а не одна бесконечная сцена.

## Граница концепта

Сгенерированный макет задаёт art direction, композицию и информационную иерархию. Текст, конкретная география и игровые значения на нём не являются финальным контентом. Финальная подложка должна быть создана по авторской географии Reedfall из M8, чтобы дороги, реки, ресурсы и сюжетные места совпадали с симуляцией.

## M8 production asset

- Style/composition input: `docs/design/map_concepts/variant-01-living-ink-map.png`.
- Runtime output: `heavenly_flow/ui/assets/maps/reedfall-living-ink-base.png`.
- ImageGen mode: `asset-generation`, reference used for style only; the output is a clean 16:9 terrain plate rather than an edited UI screenshot.
- Prompt direction: light parchment shanshui ink/watercolor; one compact river basin; seven fixed landmark zones (hamlet, city, sect, marsh, ridge, quarry, observatory); no UI, text, labels, pins, route lines or grid.
- Dynamic ownership: roads, discovery fog, place names, markers, actors and province states remain QML/Python layers. M9 adds animated Qi/influence overlays and zoom LOD without repainting game truth into the bitmap.
