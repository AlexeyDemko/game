"""Small keyed localization boundary introduced in M4.

Content can migrate incrementally without putting language conditionals into
simulation code. Russian is the default playtest language; English remains the
canonical fallback while the literary translation pass is in progress.
"""

from __future__ import annotations


CATALOG: dict[str, dict[str, str]] = {
    "ru": {
        "app.subtitle": "живой мир совершенствования",
        "debug.cultivation": "СОВЕРШ. ×10",
        "debug.immortal": "БЕССМЕРТИЕ",
        "debug.auto": "АВТОПРОРЫВ",
        "time.day": "ДЕНЬ",
        "time.hour": "ЧАС",
        "world.danger": "Опасность",
        "world.services": "Службы",
        "world.threats": "Известные местные угрозы",
        "world.journey": "Начать путешествие",
        "world.market": "Местный рынок",
        "world.purse": "В кошеле: {stones} духовных камней",
        "world.travel_trade": "Чтобы торговать, доберитесь сюда.",
        "world.sell_junk": "Продать обычный хлам",
        "world.board": "Доска поручений",
        "world.accept": "Принять",
        "world.active_tasks": "Активные поручения",
        "world.claim": "Забрать награду",
        "world.out_of_stock": "Нет свободной партии",
        "world.stock": "В наличии: {quantity}",
        "world.origin": "Источник: {origin}",
        "world.routes": "Пути получения: {routes}",
        "task.choose": "Выберите подход",
        "method.locked.planner": "Сначала примите первое необратимое решение в своей ущербной технике.",
        "method.locked.anatomy": "Строение тела станет понятнее после первой осознанной сессии.",
        "method.locked.breakthrough": "Подготовка к прорыву откроется у настоящего барьера.",
    },
    "en": {},
}


def translate(language: str, key: str, fallback: str = "", **values) -> str:
    text = CATALOG.get(language, {}).get(key) or CATALOG.get("en", {}).get(key) or fallback or key
    try:
        return text.format(**values)
    except (KeyError, ValueError):
        return text

