# Painted modular puppet

Три совместимых листа ImageGen для `PaintedFighter.qml`:

- `wanderer_v1.png` — странник;
- `monk_v1.png` — бритый телесный культиватор;
- `adept_v1.png` — тёмный адепт Ци.

Каждый лист имеет сетку 3×2 по 512×512. Порядок ячеек: голова, корпус без
конечностей, плечо с рукавом, предплечье с кистью, бедро, голень с обувью.
Голова выбирает свой лист; корпус и обе руки — свой; обе ноги — свой. Поэтому
три набора дают 27 сочетаний при одной системе анимаций.

## Генерация

Использован встроенный ImageGen. `key_poses_v3.png` был референсом стиля и
костюма. Основной prompt:

> Create exactly six isolated modular body components for one male wandering
> cultivator in a precise 3x2 sheet: right-facing head and topknot; armless
> layered robe torso; vertical upper sleeve from shoulder to elbow; vertical
> forearm and hand from elbow to wrist; vertical trouser thigh from hip to
> knee; vertical wrapped lower leg and boot from knee to foot. Match the
> reference's anatomy, gray-beige robe, charcoal trousers, dark wraps, muted
> jade accent, hand-painted Chinese ink linework and restrained cel shading.
> Keep one component centered in every 512x512 cell, all long pieces on the
> vertical center axis, with identical joint endpoints and no overlap. Use a
> genuinely transparent background. No text, grid, markers, scenery, effects,
> weapons, extra anatomy, assembled character or watermark.

`monk_v1.png` и `adept_v1.png` созданы точным редактированием первого листа.
Для монаха изменены только лицо, бритая голова и весь материал одежды на тёплый
охристо-коричневый. Для адепта изменены лицо, длинные собранные волосы и одежда
на узкую угольно-синюю с тёмно-нефритовой отделкой. В обоих prompts отдельно
зафиксированы размер холста, позиции, масштаб, силуэты, вертикальные оси и точки
стыков всех шести деталей.

ImageGen снова сохранил клетку как RGB. Провайдер снимает светлый нейтральный
фон в памяти и обрезает пустые поля. Финальный арт следует экспортировать с
настоящим alpha.
