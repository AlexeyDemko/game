"""Лавка: несколько полок, короткая строка на товар и цена.

Прежде всё, что можно было купить, лежало разными способами в разных местах:
руководства были занятиями на сорок припасов, сырьё — отдельной кнопкой в
досье хозяйства, а дорожный запас — подработкой на двадцать шесть дней. Одна
и та же мысль «отдать припасы и получить вещь» была рассказана тремя разными
интерфейсами, и ни один не помещался на экран.

Лавка — один интерфейс на всё это. Вкладка, строка «что это делает», цена.
Ассортимент у каждого места свой: в деревне мешок и канат, в городе записи и
то, чего в деревне не бывает.

Модуль чистый: ни Qt, ни presentation.
"""

from __future__ import annotations

from dataclasses import dataclass

from core.mecultivate import economy

SCHEMA_VERSION = 1

# Что делает покупка.
KIND_PACK = "pack"        # поднимает потолок переносимого
KIND_RECIPE = "recipe"    # даёт знание рецепта
KIND_RESOURCE = "resource"  # кладёт в руки меру сырья


@dataclass(frozen=True)
class Good:
    definition_id: str
    shelf: str
    name: str
    line: str
    price: int
    kind: str
    payload: str = ""
    amount: int = 1
    # Такое покупают один раз за жизнь.
    once: bool = False


@dataclass(frozen=True)
class Shop:
    definition_id: str
    place_id: str
    name: str
    line: str
    goods: tuple[Good, ...]


SHELF_GEAR = "Снаряжение"
SHELF_NOTES = "Записи"
SHELF_STOCK = "Товар"

PACK_SMALL = "mecu.good.pack_small"
PACK_LARGE = "mecu.good.pack_large"

SHOPS: tuple[Shop, ...] = (
    Shop(
        "mecu.shop.reed", "reed_bay", "Лавка перевозчика",
        "Всё, что нужно, чтобы уйти отсюда и вернуться.",
        goods=(
            Good(PACK_SMALL, SHELF_GEAR, "Дорожные короба",
                 "С ними в дорогу берут на 180 припасов больше.",
                 price=90, kind=KIND_PACK, amount=180, once=True),
            Good("mecu.good.reed_salve_note", SHELF_NOTES, "Как топить жир",
                 "Учит делать бинт с мазью — руками, где угодно.",
                 price=25, kind=KIND_RECIPE, payload="mecu.craft.reed_salve",
                 once=True),
            Good("mecu.good.reed_rope", SHELF_STOCK, "Пеньковый канат",
                 "Мера каната. Идёт на снасть и на повязку.",
                 price=10, kind=KIND_RESOURCE, payload=economy.HEMP_ROPE),
        ),
    ),
    Shop(
        "mecu.shop.city", "rivergate_city", "Торговый ряд",
        "Город продаёт то, чего в деревнях не бывает.",
        goods=(
            Good(PACK_LARGE, SHELF_GEAR, "Обозный короб",
                 "Ещё 300 припасов сверх любых коробов. Через уезд и обратно.",
                 price=210, kind=KIND_PACK, amount=300, once=True),
            Good("mecu.good.city_cordage_note", SHELF_NOTES, "Переправные узлы",
                 "Учит вязать снасть, с которой дорога дешевле.",
                 price=60, kind=KIND_RECIPE, payload="mecu.craft.road_cordage",
                 once=True),
            Good("mecu.good.city_seat_note", SHELF_NOTES, "Кладка без раствора",
                 "Учит класть помост — ровную опору под испытание.",
                 price=70, kind=KIND_RECIPE, payload="mecu.craft.stone_seat",
                 once=True),
            Good("mecu.good.city_rope", SHELF_STOCK, "Пеньковый канат",
                 "Мера каната, городская цена.",
                 price=8, kind=KIND_RESOURCE, payload=economy.HEMP_ROPE),
            Good("mecu.good.city_fish", SHELF_STOCK, "Солёная рыба",
                 "Мера солонины. Идёт в мазь и в дорогу.",
                 price=11, kind=KIND_RESOURCE, payload=economy.SALT_FISH),
        ),
    ),
    Shop(
        "mecu.shop.quarry", "grey_quarry", "Приёмная лавка",
        "При каменоломне держат то, что нужно возчику.",
        goods=(
            Good("mecu.good.quarry_stone", SHELF_STOCK, "Тёсаный плитняк",
                 "Мера камня. Идёт на груз и на помост.",
                 price=13, kind=KIND_RESOURCE, payload=economy.CUT_STONE),
            Good("mecu.good.quarry_rope", SHELF_STOCK, "Пеньковый канат",
                 "Мера каната, привозная цена.",
                 price=12, kind=KIND_RESOURCE, payload=economy.HEMP_ROPE),
        ),
    ),
    Shop(
        "mecu.shop.ford", "quiet_ford", "Ларь у перевоза",
        "Немного всего для тех, кто идёт дальше.",
        goods=(
            Good("mecu.good.ford_pack", SHELF_GEAR, "Плетёный кузов",
                 "С ним в дорогу берут на 120 припасов больше.",
                 price=70, kind=KIND_PACK, amount=120, once=True),
            Good("mecu.good.ford_rope", SHELF_STOCK, "Пеньковый канат",
                 "Мера каната у самой переправы.",
                 price=9, kind=KIND_RESOURCE, payload=economy.HEMP_ROPE),
        ),
    ),
)

_BY_PLACE = {row.place_id: row for row in SHOPS}
_GOOD_BY_ID = {good.definition_id: good for row in SHOPS for good in row.goods}


def shop_at(place_id: str) -> Shop | None:
    return _BY_PLACE.get(place_id)


def good(good_id: str) -> Good | None:
    return _GOOD_BY_ID.get(good_id)


def shelves(shop: Shop) -> list[str]:
    """Полки в порядке появления. Пустых полок не бывает."""
    order: list[str] = []
    for row in shop.goods:
        if row.shelf not in order:
            order.append(row.shelf)
    return order
