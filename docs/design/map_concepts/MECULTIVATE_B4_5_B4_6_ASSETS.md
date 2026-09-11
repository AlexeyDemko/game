# MeCultivate B4.5/B4.6 — asset manifest and exact prompts

Дата: 24 августа 2026. Генератор: встроенный ImageGen Codex; CLI/API fallback
не использовался. `river-arc.png` служил только style reference, а две
композиционные схемы из `.artifacts/mecultivate/` — binding geography reference.

## Runtime assets

| Asset | Формат | SHA-256 | Статус |
|---|---:|---|---|
| `ui/assets/maps/ridge-spine.png` | 1672×941 RGB | `CDD8E84E9093D0A26BEC8F4EA20A044E9D9AE7ED142BC9E5EA19B9D29C56E5A8` | rejected reference |
| `ui/assets/maps/crosswinds.png` | 1672×941 RGB | `EDDD721EB0CB1427FB0F4E328F5B26D18FE9572B7920D73534D62F1F96C9FC2B` | rejected reference |
| `ui/assets/maps/mecultivate/landmarks/bell-ruins.png` | 512×512 RGBA | `5E3C11514FD8B23E571FB3F4FEAC9A39477E477C2261F4C0BA7AC6D35943AABE` | rejected branch/reference |
| `ui/assets/maps/mecultivate/landmarks/stone-quarry.png` | 512×512 RGBA | `785AEF799E5BF1EA866DB468629F35E0276D216EDC0DCEDF3994F04CE2B3DC7C` | rejected branch/reference |
| `ui/assets/maps/mecultivate/landmarks/iron-grove.png` | 512×512 RGBA | `08DF6738AE7FC81F749B1D60351035159945AB9F7142781ADFAA8E9978CD0E84` | rejected branch/reference |

Полноразмерные кандидаты сохранены также в
`ui/assets/maps/mecultivate/candidates/`. Исходные landmark plates сохранены в
`ui/assets/maps/mecultivate/landmarks/raw/`.

## Exact prompt — `ridge_spine`

```text
Create a complete 16:9 macro-terrain underpainting for a cultivation game world map. IMAGE 1 is the binding geography/composition guide: preserve its large terrain-zone arrangement, with a powerful high mountain ridge running from the northwest toward the center, a lower western basin, rolling northern spring country, a misty eastern wetland, and a broad calm lowland in the southeast for the starting region. The blue lines and ochre dashed lines in IMAGE 1 are engineering guides only: DO NOT paint any river, stream, road, path, bridge, line, marker, boundary, socket, label, settlement, building, ruin, tree, bush, grass blade, crop, object, icon, or UI. IMAGE 2 is the binding art-direction reference only: match its restrained ancient Chinese shanshui atlas underpainting, subdued warm parchment, pale mineral grey, desaturated sage and dusted moss, layered ink wash, broad geological masses, near-orthographic high aerial map scale, low contrast, diffuse mist, no obvious copied brush stamps, no repeated mountain motifs, no collage seams, and no empty hole or void in the middle. Fill the entire canvas edge-to-edge as one coherent continuous landscape. The result must read as terrain at province scale, never as a close-up landscape scene. No text. Opaque RGB-style background, not transparent.
```

## Exact prompt — `crosswinds`

```text
Create a complete 16:9 macro-terrain underpainting for a cultivation game world map. IMAGE 1 is the binding geography/composition guide: preserve its large terrain-zone arrangement as a distinct second province, with a broad inhabited lowland on the west for the starting region, intersecting open valleys through the center, a hard eastern mountain ridge, subdued northern hills, a damp eastern lowland, and a remote southern foothill basin. The blue lines and ochre dashed lines in IMAGE 1 are engineering guides only: DO NOT paint any river, stream, road, path, bridge, line, marker, boundary, socket, label, settlement, building, ruin, tree, bush, grass blade, crop, object, icon, or UI. IMAGE 2 is the binding art-direction reference only: match its restrained ancient Chinese shanshui atlas underpainting, subdued warm parchment, pale mineral grey, desaturated sage and dusted moss, layered ink wash, broad geological masses, near-orthographic high aerial map scale, low contrast, diffuse mist, no obvious copied brush stamps, no repeated mountain motifs, no collage seams, and no empty hole or void in the middle. Fill the entire canvas edge-to-edge as one coherent continuous landscape. Keep this composition visibly different from IMAGE 2 while retaining the same material and palette. The result must read as terrain at province scale, never as a close-up landscape scene. No text. Opaque RGB-style background, not transparent.
```

## Exact prompt — ruins with bell

```text
Create one isolated transparent-background map landmark asset for a cultivation game: the RUINS OF A SMALL HILLSIDE MONASTERY WITH A SINGLE ANCIENT BRONZE BELL. Near-orthographic high aerial atlas view, readable at tiny size, compact asymmetrical silhouette, two broken tiled roof sections, a cracked low courtyard wall, and one unmistakable hanging bell. Match the reference image only in restrained ancient Chinese shanshui ink-and-mineral-pigment material: warm stone, pale mineral grey, muted oxidized bronze, desaturated, low contrast but clean shape hierarchy. IMPORTANT SCALE: this is a province-map symbol, not a close landscape; no individual grass blades, leaves, flowers, pebbles, humans, animals, smoke, mountain panorama, road, river, label, text, icon border, shadow plate, paper rectangle, colored square, vignette, or surrounding terrain patch. The actual pixels outside the painted ruin must be transparent alpha, including all four corners. Softly feather only the outer ink edges; keep the central silhouette solid enough to read. Center the object with generous transparent padding. Square PNG RGBA.
```

## Exact prompt — stone quarry

```text
Create one isolated transparent-background map landmark asset for a cultivation game: a SMALL GREY STONE QUARRY CUT INTO A MOUNTAIN SHOULDER. Near-orthographic high aerial atlas view, readable at tiny size, compact asymmetrical silhouette, three broad stepped rock cuts, one dark extraction face, a simple timber lifting frame and a few large stone blocks arranged as masses rather than tiny debris. Match the reference image only in restrained ancient Chinese shanshui ink-and-mineral-pigment material: pale mineral grey, warm stone, muted charcoal, desaturated, low contrast but clean shape hierarchy. IMPORTANT SCALE: this is a province-map symbol, not a close landscape; no individual grass blades, leaves, flowers, pebbles, people, carts, animals, smoke, mountain panorama, road, river, label, text, icon border, shadow plate, paper rectangle, colored square, vignette, or surrounding terrain patch. The actual pixels outside the painted quarry must be transparent alpha, including all four corners. Softly feather only the outer ink edges; keep the central silhouette solid enough to read. Center the object with generous transparent padding. Square PNG RGBA.
```

## Exact prompt — iron grove

```text
Create one isolated transparent-background map landmark asset for a cultivation game: a SMALL GROVE OF IRON-BARK TREES at a remote boundary. Near-orthographic high aerial atlas view, readable at tiny size, compact asymmetrical silhouette of five to seven gnarled dark trunks whose crowns merge into only three broad ink masses; the bark should look subtly metallic and unnaturally resilient, with one split trunk exposing a muted rust-red mineral vein. Match the reference image only in restrained ancient Chinese shanshui ink-and-mineral-pigment material: charcoal, muted umber, desaturated deep sage, tiny oxidized-rust accent, low contrast but clean shape hierarchy. IMPORTANT SCALE: this is a province-map symbol, not a close landscape; do not draw individual leaves or grass blades. No flowers, shrubs, pebbles, people, animals, smoke, mountain panorama, road, river, label, text, icon border, shadow plate, paper rectangle, colored square, vignette, or surrounding terrain patch. The actual pixels outside the painted grove must be transparent alpha, including all four corners. Softly feather only the outer ink edges; keep the central silhouette solid enough to read. Center the object with generous transparent padding. Square PNG RGBA.
```

## Alpha correction

Несмотря на запрос RGBA, ImageGen вернул RGB с нарисованной шахматной сеткой.
Повторное edit-задание «remove checkerboard, genuine transparent alpha» дало тот
же RGB и потому не использовано в runtime. `tools.mecultivate_landmark_assets`
детерминированно удаляет только яркий нейтральный checkerboard, сохраняет тёплый
камень/тушь, создаёт настоящий alpha, обрезает пустое поле и валидирует долю
transparent/opaque/feathered pixels. Это техническая подготовка существующего
арта, а не дорисовка изображения.
