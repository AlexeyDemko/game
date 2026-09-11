# MeCultivate B4.3 — кандидат `river_arc` v3, atlas underpainting

Дата: 24 августа 2026.  
Состояние: **интегрирован для живого художественного gate; не объявлен
production**.  
Владелец: Codex.

## Почему понадобилась новая версия

V1 выглядел цельным в отдельном preview, но в настоящем размере игры обнаружил
ошибку масштаба: повторяющиеся кистевые горы, отдельные листья/трава размером с
регион и ощущение клонированного пейзажа. Тёмный туман и второй слой дорог это
усиливали, но не были первопричиной. V1 отклонён после runtime-проверки.

Новая архитектура разделяет ответственность:

```text
PNG underpainting -> только бумага и крупные массы рельефа
BaseMapDefinition -> точные русла, дороги, зоны и spawn
QML Canvas -> сглаженные реки и дороги
Knowledge/fog -> мягкая дымка и скрытые неизвестные объекты
Landmarks -> отдельные alpha-assets после gate
```

## Assets

- промежуточный v2:
  `ui/assets/maps/mecultivate/candidates/river-arc-b4.3-v2-underpainting.png`;
- выбранный v3:
  `ui/assets/maps/mecultivate/candidates/river-arc-b4.3-v3-atlas-underpainting.png`;
- runtime-копия кандидата: `ui/assets/maps/river-arc.png`;
- размер v3: 1672 × 941, opaque RGB;
- SHA-256 runtime-копии:
  `EAD6F52672477FD8DF7DBF2F3DBE77159D24FC36A72D1F671869F58EB840B5D1`;
- режим: встроенный ImageGen, use case `sketch-to-render`;
- единственный reference: чистая структурная схема
  `.artifacts/mecultivate/river-arc-composition.png`. V1 и старые plates модели
  не передавались, чтобы не наследовать их масштаб и штампы.

## Финальный prompt v3

```text
Use case: sketch-to-render
Asset type: final-candidate 16:9 macro cartographic underpainting for a cultivation game province; exact rivers, roads, fog, and landmarks will be drawn later by code.
Input images: Image 1 is only a normalized structural guide for broad terrain zones and three valley corridors. Preserve the overall zone layout but remove every diagram graphic.
Primary request: Create a very-high-altitude, near-orthographic ancient atlas terrain wash, not a scenic landscape. The province must feel hundreds of kilometers wide. Represent elevation as broad layered ink-wash contour masses and low-relief ridge bands, not as large individual picturesque peaks. Keep the central half spacious and traversable, with a wide pale inner valley. Confine the strongest mountain relief to a restrained northern/northwestern arc occupying roughly the upper third. Southwest is a broad quiet lowland; southeast is a broad muted wetland wash; east is gentle foothill relief.
Runtime-layer separation: the blue lines are alignment guides for broad recessed valley corridors only. Erase all blue and paint no visible water. The ochre dashed lines are alignment guides only. Paint no roads or trails. Erase every circle, polygon edge, border, and diagram color.
Style/medium: sophisticated Chinese ink-wash topographic atlas on warm rice paper, restrained watercolor zoning, fine uniform paper grain, macro terrain abstraction, clean readable game-map foundation. Strict 90-degree or near-orthographic overhead cartographic view; no horizon and no foreground.
Color palette: desaturated ivory, smoke gray, muted stone, quiet gray-sage, faint warm earth; lower contrast and calmer detail than a landscape illustration.
Scale constraints: no individually readable grass, reeds, leaves, branches, shrubs, trees, boulders, fields, or brush clusters. No foreground vegetation. No scenic mountain brushstrokes, triangular hero peaks, repeated mountain stamps, cloned ridge motifs, tiled texture, repeated marks, or copy-pasted details. Texture frequency must stay small and uniform relative to the whole province.
Hard constraints: terrain underpainting only. No rivers, streams, roads, paths, settlement, quarry, ruin, monastery, bell, shrine, caravan, grove landmark, kiln, pagoda, city, sect, buildings, people, animals, text, labels, UI, icons, pins, frame, grid, watermark. One continuous plate with no collage seams, inner holes, separate islands, or photographic terrain.
```

## Сопутствующие runtime-правки

- пустая карточка «Место не выбрано» скрыта целиком;
- реки и дороги рисуются сглаженными кривыми из `BaseMapDefinition`, а не
  запекаются и не дублируются в PNG;
- QML получает только безымянную геометрию русел, без stable ID, crossings и
  landmark sockets;
- дорожная сеть остаётся world truth: projection отдаёт только уже исследованные
  фрагменты, поэтому неизвестный мир не превращается обратно в видимый граф;
- непройденная земля остаётся видимой под лёгкой холодной дымкой `0.46`;
- раскрытие имеет мягкий радиальный край, а gameplay knowledge по-прежнему
  использует точный `VISION_RADIUS = 0.03`.

## Gate

Пользователь проверяет v3 именно внутри игры. При положительном решении
`asset_status` меняется с `candidate` на `production` и начинается B4.5. При
отклонении landmarks и другие основы не производятся.
