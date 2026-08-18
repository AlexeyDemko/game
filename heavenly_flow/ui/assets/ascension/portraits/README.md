# Портреты «Пути Вознесения»

Сюда кладутся изображения возрастных ступеней и путей. Файлов может не быть —
`ui/qml/ascension/PortraitStack.qml` перебирает кандидатов и берёт первый
загрузившийся, вплоть до портретов из `ui/assets/companion/`.

Ожидаемая структура:

```
mortal/young.png  mortal/mature.png  mortal/late.png  mortal/old.png  mortal/ancient.png
adamant_body/foundation.png   adamant_body/foundation_old.png   adamant_body/core.png   adamant_body/soul.png
jade_current/foundation.png   jade_current/foundation_old.png   jade_current/core.png   jade_current/soul.png
silent_mirror/foundation.png  silent_mirror/foundation_old.png  silent_mirror/core.png  silent_mirror/soul.png
```

Требования к кадрам и готовые промпты — в `docs/design/PORTRAIT_PROMPTS.md`.
Ключевое: одинаковая композиция и масштаб головы, иначе кроссфейд в 2.6 с
превратится из старения в подмену.
