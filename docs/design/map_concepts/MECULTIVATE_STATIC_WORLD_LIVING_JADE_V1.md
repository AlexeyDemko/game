# MeCultivate Static World — Living Jade v1

Статус: **первый арт-кандидат, ждёт визуального gate; в runtime не встроен**.  
Дата: 25 августа 2026.  
Режим: встроенный ImageGen, генерация по трём reference images.  
Результат: `heavenly_flow/ui/assets/maps/mecultivate/candidates/mecultivate-static-world-living-jade-v1.png`  
Размер: `1672×941`.  
SHA-256: `A0BF078A0D4047D3351408A0C7E4BC49FF8CC29D835649A5BD5C156CE4854E1B`.

## Роли референсов

1. `variant-01-living-ink-map.png` — основной художественный стиль (≈75%).
2. `variant-03-celestial-jade-atlas.png` — чистота атласа и нефритовые акценты
   (≈25%); UI и здания не копируются.
3. `static-world-layout-guide-v1.png` — обязательная макрокомпозиция; буквы,
   круги, подпись и плоские цвета игнорируются.

## Prompt

```text
Use case: stylized-concept
Asset type: production candidate for a large static world-map background in the MeCultivate cultivation game
Primary request: Create one genuinely beautiful, coherent, richly illustrated 16:9 world/province map background. This is the permanent land shared by many playthroughs. It must look like a finished authored map, not a blurred underpainting and not a collage of tiles.
Input images: Image 1 is the PRIMARY art-direction reference (about 75% influence): luminous living-ink Chinese landscape atlas, warm rice paper, delicate ink linework, restrained mineral watercolor, readable mountains/rivers/valleys. Image 2 is the SECONDARY reference (about 25% influence): clean celestial-jade atlas polish, subtle jade/cyan spiritual accents and elegant information-layer clarity; do not copy its buildings, labels, UI, or bright glowing network. Image 3 is the BINDING composition guide only: preserve its broad terrain masses, main river and tributary directions, road topology, and open sockets; ignore every letter, circle, title, box, and flat diagram color.
Scene/backdrop: full-bleed rectangular atlas view with continuous land to all four edges, suitable for panning and zooming. Northwestern crescent of tall dark-ink mountains; separate colder northeastern highlands; broad living central basin with foothills and layered valleys; western reed lowlands; dense southern woodland rendered at continental/map scale; southeastern wetlands and stony lake country. A major river descends from the northern ranges, bends through the central basin and leaves toward the southwest, with east and west tributaries. Thin earth-colored roads follow valleys, passes and fords.
Subject: geography itself is the hero. Fill the land with varied, deliberate natural detail: individually composed mountain silhouettes, ravines, cliffs, terraces, rocky outcrops, riverbanks, sandbars, marsh channels, woodland masses, sparse plains, small waterfalls and mist pockets. Keep scale consistent and legible at both normal view and approximately 2x camera zoom.
Style/medium: hybrid of Image 1 and Image 2, primarily Living Ink Map. Fine Chinese ink drawing plus mineral watercolor on light warm rice paper, elegant semi-realistic illustrated atlas, crisp map-scale detail, coherent aerial/oblique-cartographic perspective. Subtle desaturated jade accents only in water, mist and a few natural spiritual currents.
Composition/framing: landscape 16:9, no UI frame or parchment scroll border. Strong macro-composition with no empty dead center. Leave eleven small believable clearings/junction spaces where Image 3 marks C/T/S so separate transparent city, settlement and sect icons can later be overlaid; these clearings must still be naturally textured ground, never obvious blank circles.
Lighting/mood: soft luminous daylight through high mist; inviting to explore; ancient, calm and slightly mysterious; light overall, never gloomy.
Color palette: warm ivory paper, sage and moss green, charcoal blue-gray mountains, pale turquoise rivers, muted ochre roads, tiny restrained jade highlights. Moderate contrast and saturation.
Materials/textures: fine dry-brush mountain contours, hand-inked rock facets, soft watercolor washes with sharp local detail, delicate paper tooth. Forests must read as distant woodland canopies and groves at map scale, never giant leaves or foreground grass.
Constraints: background art only. No cities, villages, houses, temples, sect buildings, pagodas, walls, bridges as focal icons, ruins, characters, monsters, map pins, flags, borders, labels, legends, text, letters, symbols, circles, panels, buttons, UI, watermark or signature. Do not bake any settlement icon into the image. Roads must be narrow irregular dirt/ink paths integrated into the terrain, never blue, never double-lane and never highway-like. Rivers must look natural and integrated into the painting. Preserve a single consistent map scale and one continuous world.
Avoid: blurry global texture; smeared paint; satellite imagery; photoreal terrain; 3D diorama; copied brush stamps; repeated mountains; giant grass or leaves; stitched tiles; visible seams; overlapping duplicate landscapes; empty voids; fog covering most detail; dark overlay; modern roads; neon lines; excessive cyan glow; excessive white space; coast-shaped cutout floating on blank parchment.
```

## Gate

До ответа пользователя кандидат не заменяет текущий runtime asset. Если
направление принимается, следующий проход решает только production-вопросы:
финальное разрешение, совпадение gameplay centerlines с нарисованными дорогами,
normal/zoomed QA и отдельный набор прозрачных иконок городов, поселений и сект.
