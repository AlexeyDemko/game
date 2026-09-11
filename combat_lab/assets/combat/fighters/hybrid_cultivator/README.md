# Hybrid Cultivator

Проба безопасной модульности поверх цельного атласа. `silver_head_poses_v1.png`
и `silver_head_palm_v1.png` содержат по шесть согласованных верхних слоёв:
голову, волосы, шею и небольшой запас воротника. `duel/sprites.py` приводит
неточные размеры ImageGen к проверенным точкам воротника, удаляет исходную
голову только под новым слоем и собирает итоговый кадр в памяти. Корпус, руки,
ноги, ткань и падение не разрезаются.

Встроенный ImageGen получил `key_poses_v3.png` и `palm_strike_v2.png` как
точные референсы координат. Основной запрос для первого листа:

> Create a 1536x1024 transparent 3x2 overlay sheet containing only the
> replacement head, neck, long hair and a narrow collar overlap for the six
> corresponding poses of the supplied wuxia sheet. Use one consistent adult
> male with long silver-white hair, a dark jade clasp and forehead mark.
> Match every original head position, direction, scale, camera and pose,
> including recoil and the horizontal knocked-down pose. Preserve the
> hand-painted Chinese ink and restrained cel-shaded style. No body below the
> shoulders, limbs, effects, grid, text or scenery.

Для ладони запрос повторён с `palm_strike_v2.png` как геометрией шести кадров;
нижний ряд отдельно исправлен, чтобы он оставался последовательностью удара, а
не заимствовал позы получения урона и падения.

`monk_head_poses_v1.png` и `monk_head_palm_v1.png` оставлены как отрицательная
проба. Бритая голова открывает плечо, которое в исходном цельном кадре скрыто
волосами; без отдельной плечевой подложки такой вариант нельзя считать
качественным и он не подключён к интерфейсу.

ImageGen вернул RGB с нарисованной клеткой вместо настоящего alpha. Провайдер
временно снимает её в памяти. Финальные исходники должны экспортироваться с
настоящей прозрачностью.
