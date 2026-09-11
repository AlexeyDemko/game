"""Место как несколько домов, а не как россыпь карточек.

Прежняя сцена места раскладывала дела точками по картинке. Точек бывало одна
или две, ложились они по фиксированной сетке и висели криво; понять, где ты
находишься и что здесь вообще есть, было нельзя.

Дом — это адрес. У него есть имя, которое можно запомнить, и внутри лежит то,
что в таком доме и должно лежать: на причале говорят, в сараях солят и топят
жир, на рынке смотрят цены, у наставников проверяют тело. Слух перестаёт быть
занятием на месяц и становится тем, за чем заходят в конкретную дверь.

Модуль чистый: ни Qt, ни presentation. Состав дома объявлен поимённо — дом не
угадывается по категории занятия, иначе новая категория молча меняла бы карту
поселения.
"""

from __future__ import annotations

from dataclasses import dataclass

SCHEMA_VERSION = 1

# Что дом показывает сверх своих занятий. Пусто — только занятия.
PANEL_NONE = ""
PANEL_CRAFT = "craft"      # досье ремесла: рецепты, станок, очередь вещей
PANEL_SHOP = "shop"        # полки лавки: что продают и почём


@dataclass(frozen=True)
class Building:
    definition_id: str
    place_id: str
    name: str
    line: str
    panel: str = PANEL_NONE
    activity_ids: tuple[str, ...] = ()


BUILDINGS: tuple[Building, ...] = (
    # --- Тростниковая Заводь -------------------------------------------------
    Building(
        "reed_pier", "reed_bay", "Причал",
        "Лодки, короба и люди, которые весь день говорят при деле.",
        activity_ids=("talk_reed_bay", "ask_city_reed", "reed_upstream_word"),
    ),
    Building(
        "reed_shop", "reed_bay", "Лавка перевозчика",
        "Короба, канат и записи для тех, кто собрался дальше.",
        panel=PANEL_SHOP,
        activity_ids=("reed_channel_marks",),
    ),

    # --- Каменоломня Серых Плит ---------------------------------------------
    Building(
        "quarry_rows", "grey_quarry", "Торговые ряды",
        "Возчики, приёмщики и разговоры о том, куда пошёл камень.",
        panel=PANEL_SHOP,
        activity_ids=("talk_quarry", "ask_city_quarry"),
    ),
    Building(
        "quarry_face", "grey_quarry", "Забой",
        "Клинья, пласт и плата за целую плиту.",
        activity_ids=("quarry_shift", "quarry_road_stones"),
    ),
    Building(
        "quarry_cutting", "grey_quarry", "Тёсаный ряд",
        "Где плиту доводят до вида, за который платят вдвое.",
        activity_ids=("quarry_wedge_rhythm",),
    ),
    Building(
        "quarry_camp", "grey_quarry", "Стан каменотёсов",
        "Место, где тело привыкает к весу, а не к разговорам.",
        activity_ids=("quarry_resonance_drill", "quarry_carry_yoke",
                      "quarry_night_stone"),
    ),

    # --- Переправа Тихого Брода ---------------------------------------------
    Building(
        "ford_landing", "quiet_ford", "Перевоз",
        "Канат, плоты и очередь из тех, кому надо на тот берег.",
        activity_ids=("help_at_ford", "ford_guide_convoy", "ford_rope_duty"),
    ),
    Building(
        "ford_bank", "quiet_ford", "Берег проводников",
        "Костры, чужие обозы и рассказы о том, где вода поднялась.",
        activity_ids=("talk_ford", "ask_city_ford", "ford_guide_talk"),
    ),
    Building(
        "ford_shed", "quiet_ford", "Ларь у перевоза",
        "Кузов, канат и то, что берут с собой на тот берег.",
        panel=PANEL_SHOP,
    ),
    Building(
        "ford_table", "quiet_ford", "Стол с картой",
        "Доска с зарубками уровня воды и обход в объезд разлива.",
        activity_ids=("ford_read_flood", "ford_safe_detour"),
    ),

    # --- Нефритовая Переправа ------------------------------------------------
    Building(
        "city_teahouse_hall", "rivergate_city", "Чайный дом",
        "Где узнают всё раньше, чем это станет правдой.",
        activity_ids=("city_teahouse",),
    ),
    Building(
        "city_mentors", "rivergate_city", "Двор наставников",
        "Осмотр, урок и честный ответ о том, что с тобой не так.",
        activity_ids=("city_physician", "city_observe_qi_thread"),
    ),
    Building(
        "city_manuals", "rivergate_city", "Рынок руководств",
        "Листы и записи. Дорого, и половина не подойдёт именно тебе.",
        panel=PANEL_SHOP,
        activity_ids=("city_buy_march_manual", "city_buy_red_rush_manual"),
    ),
    Building(
        "city_hiring", "rivergate_city", "Площадь найма",
        "Подряды, поручительства и очередь таких же, как ты.",
        activity_ids=("city_courier_rounds", "city_hiring_yard",
                      "city_guild_surety"),
    ),
    Building(
        "city_caravans", "rivergate_city", "Караванный двор",
        "Обозы, книги маршрутов и подписи, за которые отвечают головой.",
        activity_ids=("city_caravan_contract", "city_caravan_master",
                      "city_registry_routes"),
    ),

    # --- Секта Облачной Ступени ---------------------------------------------
    Building(
        "sect_gate", "cloud_step_sect", "Внешние ворота",
        "Отсюда либо пускают внутрь, либо разворачивают.",
        activity_ids=("sect_request_entry",),
    ),
    Building(
        "sect_court", "cloud_step_sect", "Внешний двор",
        "Круг, ступени и старшие, которые смотрят, кто чем занят.",
        activity_ids=("sect_study_qi_steps", "sect_temper_cloud_stairs"),
    ),
    Building(
        "sect_tablets", "cloud_step_sect", "Каменные наставления",
        "Стёртые строки, в которых больше пропусков, чем слов.",
        activity_ids=("sect_contemplate_tablets",),
    ),
)

_BY_PLACE: dict[str, list[Building]] = {}
for _row in BUILDINGS:
    _BY_PLACE.setdefault(_row.place_id, []).append(_row)

_BY_ID = {row.definition_id: row for row in BUILDINGS}


def building(building_id: str) -> Building | None:
    return _BY_ID.get(building_id)


def buildings_at(place_id: str) -> list[Building]:
    return list(_BY_PLACE.get(place_id, ()))


def has_buildings(place_id: str) -> bool:
    return place_id in _BY_PLACE


def building_of_activity(activity_id: str) -> Building | None:
    """В какой дом заходят за этим делом."""
    for row in BUILDINGS:
        if activity_id in row.activity_ids:
            return row
    return None


def homeless_activities(place_id: str, activity_ids) -> list[str]:
    """Дела места, которым не назначен дом. Должно быть пусто."""
    housed = {row for building in buildings_at(place_id)
              for row in building.activity_ids}
    return [row for row in activity_ids if row not in housed]
