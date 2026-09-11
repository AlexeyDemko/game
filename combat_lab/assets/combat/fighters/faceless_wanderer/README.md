# Странник · обезличенный человек

Создан встроенным ImageGen 3 сентября 2026. Режим: генерация нового персонажа
с локальным `prototype_cultivator/key_poses_v3.png` как референсом качества
живописи и раскладки. Сторонние игровые ассеты не использовались.

Файл: `stranger_poses_v1.png`, 1536×1024, шесть ячеек 512×512.
Порядок: стойка, защитный шаг, выпуск ладони, тяжёлый приём, получение удара,
падение. Это цельный человек в одежде с закрытым лицом, не дымная тень.

Несмотря на запрос RGBA, генератор сохранил RGB с клеткой. Существующий
`PrototypeSpriteProvider` снимает светлый нейтральный фон один раз при загрузке
и кеширует прозрачные кадры в памяти. Во время боя ключ не пересчитывается.
Исходник не изменяется. Перед релизом нужен подготовленный RGBA-экспорт.

Нижние непрозрачные строки после импорта (порог alpha >32):
481, 481, 481, 426, 435, 432. `OpponentSprite.groundFraction` привязывает
каждую позу к земле отдельно: стойка, тяжёлый приём и падение имеют разную
нижнюю границу. Все шесть поз проверены runtime-тестом.

## Промпт

Use case: stylized-concept. Asset type: production 2D game character pose atlas, exact 1536x1024 canvas, 3 columns by 2 rows of 512x512 cells. Reference image is for painterly rendering quality and six pose positions only; generate a NEW clearly human anonymous opponent, not the same protagonist. Full body Chinese wuxia travelling martial artist, normal adult male human proportions, neat muted slate-blue and grey layered travel robe, fitted cloth sleeves, dark cloth belt, trousers and boots, weathered broad conical straw hat, plain charcoal cloth veil fully covering the face below the hat; no readable facial features. Natural solid cloth, normal hands, no monster elements, no smoke, no tendrils, no horns, no glow. Beautiful detailed restrained painterly ink-wash game illustration matching the reference level of finish. Same costume and same person in all six cells, facing right in side/three-quarter combat view. Cell order: top left relaxed ready guard, top middle guarded small step with hands raised, top right extended palm casting; bottom left deep stance performing downward heavy palm, bottom middle recoiling from a hit but on feet, bottom right lying prone on ground facing right. Each entire figure isolated within its own cell with 24px clear padding, no overlap between cells. Upright adult approximately 420px tall, soles at local y=470; prone body lies with lowest contact at local y=470. NO grid lines, numbers, shadows, ground, weapons, lettering, UI, scenery or decorative frames. GENUINELY TRANSPARENT RGBA BACKGROUND, not painted checkerboard or white. Keep alpha transparent outside the human silhouettes. One cohesive character atlas only.
