# MeCultivate Static World — landmarks v1

Статус: **все четыре новых места встроены в knowledge-filtered runtime**.  
Дата: 26 августа 2026.  
Режим: встроенный ImageGen (`stylized-concept`), затем детерминированная
подготовка alpha через `heavenly_flow/tools/mecultivate_prepare_landmark.py`.

## Финальные assets

| Asset | Назначение | Runtime | SHA-256 |
|---|---|---:|---|
| `reed-bay.png` | Тростниковая Заводь | да | `1B117E2282F923564A9A04810A5147F4BAACAA3D5C5242B7DF584E6FAB80EF30` |
| `quiet-ford.png` | Переправа Тихого Брода | да | `6357E9ED2CA1790C9C19406D97F0CA024936F0F2CE424FFEC69C3C93B7A83F58` |
| `rivergate-city.png` | Нефритовая Переправа | да | `5C27F13BEF5A8217449ED72731358303B716AFF67B97658C29594D455A7FEF85` |
| `cloud-step-sect.png` | Секта Облачной Ступени | да | `9B8432AECA2B31448E07AB0687144EAED951D45282730700BBCFD80C90E2CCCA` |

Все финальные файлы находятся в
`heavenly_flow/ui/assets/maps/mecultivate/landmarks/`, имеют `RGBA 512×512`,
нулевой alpha в углах и не содержат подписей/UI. RGB-источники сохранены в
`heavenly_flow/ui/assets/maps/mecultivate/candidates/landmark-sources/`.

## Prompt: большой город

```text
Use case: stylized-concept
Asset type: production game-map landmark asset with genuine transparent background
Primary request: Create one large cultivated river city landmark for MeCultivate, designed to be overlaid as a separate icon on the Living Ink / Celestial Jade world map.
Input images: Image 1 is the target map and defines palette, aerial-oblique cartographic perspective, ink linework and mineral watercolor. Images 2 and 3 define the exact landmark asset language: isolated hand-painted architectural vignette, clear silhouette, soft irregular painted footprint and transparent outside area.
Subject: a prosperous ancient Chinese-inspired walled cultivation city, compact rather than sprawling; pale stone oval walls and a strong gate, layered dark-jade tiled roofs, one taller central pavilion, several smaller courtyard compounds, two subtle turquoise spirit lanterns or roof finials. It should clearly read as a major city even when reduced to about 140 pixels.
Style/medium: fine Chinese ink drawing and restrained mineral watercolor, matching the map; semi-realistic illustrated atlas landmark, crisp local detail, no heavy 3D rendering.
Composition/framing: centered single landmark, three-quarter aerial/cartographic view, roughly square footprint, entire silhouette visible with generous transparent padding. Ground contact only as a small irregular patch of pale road and stone directly under the city.
Lighting/mood: soft luminous daylight, dignified, inviting and ancient.
Color palette: warm pale stone, charcoal ink, muted ochre wood, desaturated jade roofs and extremely restrained pale turquoise accents.
Constraints: genuinely transparent RGBA background outside the small footprint; no opaque white, black, gray or parchment square; no landscape scene, mountains, horizon, river, large terrain island, characters, caravans, text, letters, labels, banners with writing, UI frame, pin shape, circular badge, border, watermark or signature. No glow halo. Match the scale and viewing angle of Images 2 and 3.
Avoid: photorealism, modern city, European castle, oversized fantasy palace, diorama base, floating island, icon button, thick outline, neon cyan, excessive saturation.
```

## Prompt: Тростниковая Заводь

```text
Use case: stylized-concept
Asset type: production game-map landmark asset with genuine transparent background
Primary request: Create the separate map landmark for Тростниковая Заводь, a small poor reed-bank settlement in MeCultivate.
Input images: Image 1 defines the Living Ink / Celestial Jade map palette and aerial-oblique perspective. Image 2 defines architecture linework and the exact isolated landmark presentation. Image 3 defines soft organic watercolor edges.
Subject: a compact mortal hamlet of seven or eight weathered timber houses with muted gray-green tiled and reed roofs, a short wooden landing stage, two narrow tied fishing boats, drying racks and modest reed bundles. Buildings cluster around a small muddy yard. No walls, no grand temple, no magical tower. It must read clearly as a humble river settlement when reduced to about 100 pixels.
Style/medium: fine Chinese ink drawing and restrained mineral watercolor, matching the target map; semi-realistic illustrated atlas landmark, crisp silhouette and readable roof rhythm.
Composition/framing: centered single landmark, same three-quarter aerial/cartographic view as Image 2, entire footprint visible, generous transparent padding. Only a small irregular patch of muddy riverbank, shallow pale water and reeds directly under the houses.
Lighting/mood: soft daylight, lived-in, quiet and slightly weathered.
Color palette: warm aged timber, pale earth, gray-green roofs, muted reed gold, tiny desaturated jade reflection in water.
Constraints: genuinely transparent RGBA outside the small painted footprint; no opaque square and do not draw a checkerboard. No broad landscape, horizon, city wall, palace, sect gate, characters, text, letters, labels, banners, pin, circular badge, UI frame, border, watermark or signature. No black or white background. Match Image 2's scale, ink density and viewing angle.
Avoid: prosperous city, fantasy village, European houses, giant boats, crowded market, oversized foreground grass, diorama base, floating island, neon glow, excessive saturation.
```

## Prompt: горная секта

```text
Use case: stylized-concept
Asset type: production game-map landmark asset with genuine transparent background
Primary request: Create one orthodox mountain cultivation sect landmark for MeCultivate, designed as a separate overlay on the Living Ink / Celestial Jade map.
Input images: Image 1 defines the target map palette and aerial-oblique cartographic perspective. Images 2 and 3 define exact ink density, architectural vocabulary, isolated transparent landmark framing and soft painted edges.
Subject: a disciplined mountain sect built vertically on one narrow dark-ink stone peak: a ceremonial gate at the lowest ledge, a long zigzag stone stair, three elegant jade-roofed halls on successive terraces, a small training court, and one slender summit pavilion partly surrounded by pale mist. A restrained turquoise spiritual glow gathers around the summit roof finial. It must read unmistakably as a powerful sect when reduced to about 120 pixels.
Style/medium: fine Chinese ink linework and restrained mineral watercolor, matching the world map; semi-realistic illustrated atlas landmark, crisp unique silhouette, no heavy 3D rendering.
Composition/framing: centered single landmark in three-quarter aerial/cartographic view, entire mountain and base visible, tall but balanced silhouette, generous transparent padding. Only the compact rocky peak and attached mist belong to the footprint.
Lighting/mood: luminous high-mountain daylight, austere, ancient, elevated and slightly mysterious.
Color palette: charcoal blue-gray rock, pale stone, muted dark-jade roofs, warm timber, tiny pale turquoise qi accent.
Constraints: genuinely transparent RGBA outside the irregular painted peak and mist; no opaque square and do not draw a checkerboard. No broad landscape, horizon, second mountain range, city walls, village, characters, text, letters, labels, flags with writing, map pin, circular badge, UI frame, border, watermark or signature. No black or white background. Match reference scale and viewing angle.
Avoid: giant fantasy castle, European monastery, floating island, dramatic night, dark background, neon beam, excessive cyan glow, oversized clouds, diorama pedestal, thick outline, excessive saturation.
```

## Prompt: Тихий Брод

```text
Use case: stylized-concept
Asset type: production game-map landmark asset with genuine transparent background
Primary request: Create the separate map landmark for Переправа Тихого Брода, a modest river ford and ferry station in MeCultivate.
Input images: Image 1 defines the Living Ink / Celestial Jade map palette and aerial-oblique cartographic perspective. Images 2 and 3 define the exact isolated landmark scale, ink linework, mineral watercolor and soft irregular footprint.
Subject: a shallow pale-turquoise river channel crossed by a clear line of broad stepping stones, a small weathered wooden ferry raft tied to one bank, a short landing stage, one simple tiled-roof ferryman shelter and a stone waymarker. Two narrow dirt paths meet the water on opposite banks. No bridge and no village. It must read clearly as a crossing when reduced to about 90 pixels.
Style/medium: fine Chinese ink drawing and restrained mineral watercolor, matching the world map; semi-realistic illustrated atlas landmark with a simple unmistakable silhouette.
Composition/framing: centered single landmark in three-quarter aerial/cartographic view, compact horizontal footprint, whole crossing visible, generous transparent padding. Only a small irregular patch of both banks and river belongs to the footprint.
Lighting/mood: quiet clear daylight, practical, humble and well travelled.
Color palette: pale turquoise water, warm gray stone, muted ochre timber, sage bank vegetation and a gray-green roof.
Constraints: genuinely transparent RGBA outside the irregular painted footprint; no opaque square and do not draw a checkerboard. No broad landscape, horizon, large bridge, houses beyond the single shelter, city, sect, characters, animals, text, letters, labels, banner, pin, circular badge, UI frame, border, watermark or signature. No black or white background. Match reference scale and viewing angle.
Avoid: monumental bridge, modern road, highway, fantasy portal, oversized boat, giant grass, diorama pedestal, floating island, neon glow, excessive saturation.
```

## Alpha preparation

ImageGen дважды вернул визуальную шахматку в RGB вместо настоящей
прозрачности, несмотря на явный запрос RGBA. Background-extraction prompt для
города также сохранил шахматку. Поэтому sources не подключаются напрямую:
`mecultivate_prepare_landmark.py` удаляет только связанную с границами светлую
нейтральную область, создаёт мягкий alpha, кадрирует и приводит результат к
контракту `512×512`. Тест проверяет режим RGBA, долю полностью прозрачных и
полупрозрачных пикселей и нулевой alpha в углу.

Точный extraction prompt, результат которого стал source финального города:

```text
Use case: background-extraction
Asset type: production game-map landmark PNG
Primary request: Remove only the checkerboard background from Image 1 and output the city with a genuinely transparent alpha channel.
Input images: Image 1 is the exact edit target.
Constraints: preserve the city drawing, its architecture, colors, proportions, perspective, fine ink lines, ground footprint and framing exactly; change only the background. The full checkerboard must become real transparency. Preserve soft watercolor edge detail without halos. Output RGBA with transparent pixels all around the landmark.
Avoid: drawing another checkerboard, white background, black background, gray background, parchment square, crop, redesign, new buildings, removed roofs, text, border, shadow rectangle, glow, watermark.
```
