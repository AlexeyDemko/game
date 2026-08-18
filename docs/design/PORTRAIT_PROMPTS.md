# Портреты «Пути Вознесения» — промпты и правила

Игра уже работает без этих файлов: если картинки нет, `PortraitStack` спускается
по списку кандидатов и берёт один из трёх существующих портретов. Каждая новая
картинка просто включается сама, как только окажется в нужной папке.

## Куда класть

```
heavenly_flow/ui/assets/ascension/portraits/
    mortal/young.png      mortal/mature.png    mortal/late.png    mortal/old.png
    mortal/ancient.png
    adamant_body/foundation.png   adamant_body/core.png   adamant_body/soul.png
    adamant_body/foundation_old.png
    jade_current/foundation.png   jade_current/core.png   jade_current/soul.png
    jade_current/foundation_old.png
    silent_mirror/foundation.png  silent_mirror/core.png  silent_mirror/soul.png
    silent_mirror/foundation_old.png
```

17 файлов. Порядок поиска для конкретного состояния:
`<путь>/<царство>_<возраст>.png` → `<путь>/<царство>.png` →
`<царство>/<возраст>.png` → `<царство>.png` → `mortal/<возраст>.png` →
существующий портрет компаньона.

## Технические требования (важнее художественных)

Кроссфейд длится 2.6 секунды, поэтому кадры обязаны совпадать геометрически,
иначе переход будет читаться как подмена, а не как старение:

- 1024×1024, PNG;
- поясной портрет, голова в верхней трети, глаза примерно на 0.30 высоты кадра;
- одинаковый разворот корпуса (три четверти влево), взгляд чуть мимо зрителя;
- одинаковое расстояние до камеры — силуэт головы не должен «прыгать»;
- фон: размытая бумага/туман, без узнаваемых объектов, без рамок и текста;
- никаких подписей, иероглифов и водяных знаков в кадре;
- освещение мягкое, слева сверху, без резких контровых бликов.

## Базовый стиль (добавлять к каждому промпту)

```
traditional Chinese ink-wash painting blended with soft realistic rendering,
muted paper palette: bone white, warm ochre, ink grey, faded jade green,
visible rice-paper texture, soft diffused light from the upper left,
waist-up portrait, three-quarter turn to the left, gaze slightly past the viewer,
head in the upper third of the frame, blurred misty paper background,
no text, no calligraphy, no watermark, no border, no jewelry logos,
1024x1024, painterly, restrained, melancholic dignity
```

## 17 дельт

### Смертный (Закалка тела и Собирание Ци)

| Файл | Дельта промпта |
|---|---|
| `mortal/young.png` | `a thin peasant youth of about 18, shaved temples, coarse undyed hemp robe frayed at the collar, dirt under the fingernails, wary but unbroken expression` |
| `mortal/mature.png` | `the same man at about 35, sinewy from labour, hair tied in a plain wooden pin, sun-darkened face, first hard lines around the mouth, calm and stubborn` |
| `mortal/late.png` | `the same man near 55, grey streaking the temples, deeper hollows under the cheekbones, hands visibly worn, quieter and more inward gaze` |
| `mortal/old.png` | `the same man near 70, thin white beard, heavy eyelids, stooped shoulders under the same worn robe, skin like old paper` |
| `mortal/ancient.png` | `the same man past 85, almost translucent skin, sparse white hair, eyes half closed, holding stillness rather than strength` |

### Путь Алмазного тела (тёплая охра, бронза)

| Файл | Дельта промпта |
|---|---|
| `adamant_body/foundation.png` | `a broad-shouldered cultivator in his thirties, bare arms marked with faint pale scars, dark bronze-toned robe open at the chest, faint amber glow under the skin along the collarbones, immovable posture` |
| `adamant_body/foundation_old.png` | `the same body cultivator near sixty, greying hair, the same amber glow now dimmer and deeper, scars faded into the skin, weight of decades in the shoulders` |
| `adamant_body/core.png` | `the same cultivator, unaged and heavier with power, a small faceted amber light burning behind the sternum through the robe, ochre and bronze palette, faint golden dust in the air` |
| `adamant_body/soul.png` | `the same figure, skin like warm polished stone, a second translucent silhouette of the same man faintly overlapping his outline, amber and old-gold palette` |

### Путь Нефритового потока (нефрит, зелёно-бирюзовый)

| Файл | Дельта промпта |
|---|---|
| `jade_current/foundation.png` | `a lean cultivator in his late twenties, pale jade-green robe with a simple sash, thin lines of soft green light tracing the meridians of the neck and hands, breath visible as faint mist` |
| `jade_current/foundation_old.png` | `the same qi cultivator near sixty, silver hair bound simply, the green meridian light steadier and paler, face thinner, expression serene` |
| `jade_current/core.png` | `the same cultivator with five faint concentric rings of green light rotating behind him like a halo seen edge-on, jade and celadon palette, still air` |
| `jade_current/soul.png` | `the same figure with a small luminous infant-shaped silhouette of green light seated above his head, jade palette, absolutely still composition` |

### Путь Безмолвного зеркала (пепельно-фиолетовый, лунный)

| Файл | Дельта промпта |
|---|---|
| `silent_mirror/foundation.png` | `a frail scholar-cultivator around thirty, pale ash-violet robe, ink-stained fingers, unnaturally calm eyes, a faint mirror-like sheen on the skin of the forehead` |
| `silent_mirror/foundation_old.png` | `the same scholar near sixty, white hair loose, very thin, the mirror sheen now covering more of the face, expression emptied of urgency` |
| `silent_mirror/core.png` | `the same figure with a disc of still water hanging behind his head like a moon, faint ripples crossing it, ash-violet and moonlight palette` |
| `silent_mirror/soul.png` | `the same figure half-dissolved into reflection, his outline doubled and slightly offset as if seen through water, pale violet and silver palette` |

## Как проверить, что вышло правильно

1. Положить хотя бы `mortal/young.png` и `mortal/mature.png`.
2. Запустить игру, дождаться перехода возраста (или временно уменьшить
   `SECONDS_PER_YEAR` в `core/ascension/balance.py`).
3. Переход обязан быть незаметным: если видно «подмену», кадры не совпадают
   геометрически — это проблема композиции, а не кода.

## Что делает код помимо картинок

Непрерывное старение (`ageTone`) работает всегда, даже на одном файле:
обесцвечивание, тёплая сепия, усиление виньетки, зерно туши и замедление
«дыхания» портрета. Картинки нужны для скачка качества, а не для того, чтобы
эффект вообще появился.
