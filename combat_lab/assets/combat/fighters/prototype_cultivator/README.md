# Prototype Cultivator

Вертикальная проба одного переиспользуемого бойца. `key_poses_v3.png` — сетка
3×2 по 512×512 пикселей:

1. спокойная стойка;
2. шаг вперёд;
3. удар ладонью;
4. тяжёлый удар сверху;
5. получение удара;
6. падение.

Лист создан в режиме генерации ImageGen. Исходный prompt:

> Create one production-oriented 3x2 character key-pose sheet, 1536x1024,
> exactly six equal 512x512 cells. The same adult male wuxia cultivator in
> every cell: lean athletic build, long black hair in a high knot with loose
> strands, plain gray-beige layered robe, dark trousers and forearm wraps,
> muted jade sash, no weapons and no ornaments. Hand-painted Chinese ink and
> restrained cel-shaded game art, clean readable silhouette, consistent face,
> costume, proportions, lighting and camera. Full body entirely inside each
> cell. Poses left to right, top then bottom: neutral guard; forward step;
> palm strike; heavy downward strike; recoil from a hit; knocked down. No text,
> labels, borders, grid lines, scenery, shadows or effects.

Затем выполнено редактирование с тем же изображением:

> Preserve every character and pose exactly. Replace the checkerboard-looking
> background with one perfectly uniform matte parchment background #F5F0E6.
> No texture, vignette, shadow, grid, border, text or extra marks.

ImageGen сохранил RGB, а не настоящий прозрачный PNG. Поэтому Combat Lab
временно снимает бумажный фон в памяти через `duel/sprites.py`. Для финальной
графики этот шаг не нужен: художник или 3D-конвейер должен экспортировать те же
состояния с alpha и без захода одной позы в соседнюю ячейку.

## Удар ладонью

`palm_strike_v2.png` — отдельная шестикадровая последовательность того же
бойца: стойка, замах, первый шаг, разгон, полный контакт и возврат. Лист создан
ImageGen в режиме редактирования по референсу `key_poses_v3.png`. Основной
prompt:

> Preserve the exact wuxia cultivator, costume, proportions, palette and
> right-facing camera from the reference. Create a production-oriented 3x2
> sprite sheet with exactly six sequential key frames of one palm strike:
> neutral guard; anticipation with the shoulder drawn back; first forward
> step and hip rotation; rapid drive with the palm halfway extended; full
> contact at maximum reach; controlled recovery. Keep one full-body fighter
> inside every equal 512x512 cell, with a consistent baseline and scale. No
> text, borders, effects, weapons, scenery or overlap between cells.

Поскольку первая версия снова получила нарисованную клетчатую подложку, к ней
применено точное редактирование фона:

> Replace only the checkerboard-looking background with one perfectly uniform
> matte parchment color #F5F0E6. Preserve all six characters, poses,
> positions, scale, linework and colors. Do not redraw or move anything.

И этот лист остался RGB. В прототипе фон снимается тем же провайдером; для
production нужна экспортированная прозрачность.
