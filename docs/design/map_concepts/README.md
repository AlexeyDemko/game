# Map visual direction

Статус: утверждён гибрид вариантов 1+3; вариант 2 исключён из целевого стиля.

## Концепты

1. [Living Ink Map](variant-01-living-ink-map.png) — **утверждённая основа**. Светлая рисовая бумага, тушь и минеральная акварель; реальные горы, реки и уникальные силуэты мест вместо кругов и квадратных нод.
2. [Cultivation World Diorama](variant-02-cultivation-world-diorama.png) — отклонён: слишком тёмный и диорамный для основной карты.
3. [Celestial Jade Atlas](variant-03-celestial-jade-atlas.png) — референс для потоков Ци, тумана знаний, влияния сект и управления информационными слоями.

Изображения созданы встроенным ImageGen в режиме `ui-mockup`. Краткие prompt-направления: `Living Ink Map` — традиционная китайская тушь и акварель на светлой бумаге; `Cultivation World Diorama` — объёмный 2.5D ландшафт; `Celestial Jade Atlas` — чистый небесный атлас с нефритовыми динамическими слоями. Во всех prompt запрещены node graph, квадратная сетка, тёмный фон и нагромождение маркеров.

## Целевой гибрид

- Основа, палитра, природная детализация и композиция — вариант 1.
- Чистота атласа, сдержанные нефритовые акценты, туман знаний, границы влияния
  и переключаемые слои — вариант 3.
- Вариант 2 не смешивается с основной картой.
- Это игровая карта одной авторской провинции, а не статичная иллюстрация и не граф из нод.

## Реализация на текущем стеке

Текущий `WorldPage.qml` уже использует `Canvas`, динамические дороги, `Repeater` для мест и движущихся персонажей. Целевой вид не требует смены Python/PySide6/QML.

Карта собирается из слоёв:

1. Авторская светлая растровая подложка провинции без текста, городов, сект и игровых маркеров; природный рельеф остаётся насыщенным.
2. Маски биомов, высот, воды и знания; при необходимости несколько тайлов для масштабирования.
3. Реки и постоянные дороги принадлежат основной иллюстрации; динамически
   рисуются выбранный маршрут, влияние, опасность и потоки Ци.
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

## MeCultivate B4

Актуальная статичная карта:

- композиционная схема — [`static-world-layout-guide-v1.png`](static-world-layout-guide-v1.png);
- первый арт-кандидат 1+3 —
  `heavenly_flow/ui/assets/maps/mecultivate/candidates/mecultivate-static-world-living-jade-v1.png`;
- точные референсы, hash и prompt —
  [`MECULTIVATE_STATIC_WORLD_LIVING_JADE_V1.md`](MECULTIVATE_STATIC_WORLD_LIVING_JADE_V1.md);
- runtime-landmarks, их prompts и hashes —
  [`MECULTIVATE_STATIC_WORLD_LANDMARKS_V1.md`](MECULTIVATE_STATIC_WORLD_LANDMARKS_V1.md);
- города, поселения и секты будут отдельными прозрачными значками, а не частью
  растра карты.

Первая попытка собирать карту из восьми самостоятельных изображений отклонена:
она давала видимый коллаж и пустоты. Актуальная схема — одна цельная основа на
layout, невидимые логические зоны и отдельные сменные landmarks. География и
prompt-каркас первой основы записаны в
[`MECULTIVATE_RIVER_ARC_REFERENCE.md`](MECULTIVATE_RIVER_ARC_REFERENCE.md).
История отклонённого v1 находится в
[`MECULTIVATE_RIVER_ARC_B4_3_V1.md`](MECULTIVATE_RIVER_ARC_B4_3_V1.md), а
актуальная гибридная основа, prompt и runtime-решения — в
[`MECULTIVATE_RIVER_ARC_B4_3_V3.md`](MECULTIVATE_RIVER_ARC_B4_3_V3.md).
Две следующие цельные основы, три pilot-landmark, точные prompts, hashes и
описание alpha-подготовки — в
[`MECULTIVATE_B4_5_B4_6_ASSETS.md`](MECULTIVATE_B4_5_B4_6_ASSETS.md).
