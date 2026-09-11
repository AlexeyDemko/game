# MeCultivate B4.3 — кандидат `river_arc` v1

Дата: 24 августа 2026.  
Состояние: **исторический отклонённый кандидат; заменён v3 после проверки в
настоящем игровом масштабе**.  
Владелец: Codex.

## Результат

- Asset: `heavenly_flow/ui/assets/maps/mecultivate/candidates/river-arc-b4.3-v1.png`.
- Production: `heavenly_flow/ui/assets/maps/river-arc.png`.
- Размер: 1672 × 941, соотношение 1.777 (16:9), 3 062 381 байт, без alpha.
- Режим: встроенный ImageGen, use case `sketch-to-render`.
- Image 1 — `river-arc-composition.png`, структурная цель: зоны, связность воды,
  дорожные коридоры и пустые sockets.
- Image 2 — `reedfall-living-ink-base.png`, reference только для широкого
  shanshui-стиля, бумаги, перспективы и читаемости.
- Image 3 — `home-lowland.png`, reference только для приглушённой воды,
  тростника и масштаба низины.

Проверка до gate: земля цельная, внутренних дыр и швов нет; три русла связаны;
север читается общей горной дугой; центр остаётся проходимой долиной;
юго-запад и юго-восток различаются без приклеенных биомов; интерактивных
зданий, текста, UI и рамки нет.

Оговорка для решения пользователя: на основе присутствуют очень слабые тропы.
Если нужна максимальная изменяемость дорожной сети между seed, до интеграции
можно сделать одну точечную edit-итерацию и оставить в растре только рельефные
намеки на коридоры.

## Фактический prompt v1

```text
Use case: sketch-to-render
Asset type: one production candidate for a 16:9 game world base map, MeCultivate B4.3
Input images:
- Image 1 is the structural edit target. Preserve its exact broad composition, connected river topology, terrain-mass placement, road corridors, and empty socket clearings. Transform the schematic into natural terrain; remove every diagram color, straight polygon edge, circle, and dashed line as a graphic element.
- Image 2 is a style and medium reference only. Use its oblique aerial shanshui cartography, rice-paper texture, brushwork, terrain readability, and coherent single-landscape feeling. Do not copy any city, sect, observatory, ruin, temple, or other landmark from it.
- Image 3 is a supporting palette and lowland-texture reference only. Use its restrained reed/water textures and desaturated scale. Do not copy huts, boats, farms, or other built landmarks.

Primary request: Render Image 1 as one coherent, continuous cultivation province rather than a collage. The northern and northwestern dark masses become one physically connected mountain arc; the pale center becomes a broad traversable inner valley; the southwest becomes quiet reed lowland and river delta; the southeast gradually becomes natural wetland and mire; the eastern middle becomes foothills and shallow spring ravines. The main river enters from the north, bends through the central valley, and opens toward the southern edge. Both tributaries must visibly and naturally join it. Keep the river topology and approximate crossing positions from Image 1. Turn the dashed corridors into very subtle natural dirt roads that follow valleys and river terraces and cross water only at the four indicated passages. Keep the small oval areas as subtle empty natural clearings reserved for later transparent landmarks, but do not outline or mark them.

Style/medium: hand-painted traditional Chinese shanshui ink and restrained mineral watercolor on warm pale rice paper; game-map readability; slightly oblique aerial perspective; consistent scale, viewpoint, brushwork, lighting, and atmospheric depth across the entire province.
Composition/framing: exact wide 16:9 landscape canvas; one uninterrupted landmass; terrain fills the useful map area; soft atmospheric fading only at the outer perimeter, never as holes inside the province.
Color palette: markedly less saturated than the previous plates; warm ivory paper, gray-green mountains, muted sage lowlands, cool gray-jade water, restrained ochre roads; no bright cyan, neon jade, or high saturation.
Lighting/mood: calm overcast daylight, ancient and exploratory, readable under a dark discovery-fog overlay.

Hard constraints: no interactive buildings at all; no settlement, quarry structures, ford huts, bridge, monastery, bell pavilion, spiritual shrine, caravan, iron grove landmark, kiln, city, sect, pagoda, tower, character, animal, boat, monster, glowing magic, UI, text, labels, pins, icons, borders, grid, region outlines, decorative scroll frame, watermark. No collage seams, separate terrain islands, interior blank voids, mismatched perspectives, or pasted biome patches. Do not bake dynamic routes, markers, fog, or gameplay information into the bitmap.
```

## Решение gate

24 августа 2026 пользователь сначала допустил v1 к интеграции и отдельно решил
не менять слабые дороги. После просмотра в runtime решение пересмотрено: в
полном размере видны повторяющиеся кистевые штампы, горы и растительность имеют
несовместимый с картой масштаб. V1 сохранён только как история итерации; runtime
использует v3-кандидат из `MECULTIVATE_RIVER_ARC_B4_3_V3.md`.
