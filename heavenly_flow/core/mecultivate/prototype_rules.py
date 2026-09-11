"""Pure geometry and time rules for the prototype.

Everything here is a function of content plus a position or a day, with no
state of its own, so both the simulation and the tests can ask the same
question and get the same answer.
"""

from __future__ import annotations

import math

from core.mecultivate import prototype_content as content
from core.mecultivate.definitions.stages import stage_by_index


def clamp01(value: float) -> float:
    return 0.0 if value < 0.0 else (1.0 if value > 1.0 else float(value))


def distance(ax: float, ay: float, bx: float, by: float) -> float:
    return math.hypot(bx - ax, by - ay)


def _distance_to_segment(px: float, py: float, ax: float, ay: float, bx: float, by: float) -> float:
    dx, dy = bx - ax, by - ay
    length_sq = dx * dx + dy * dy
    if length_sq <= 0.0:
        return math.hypot(px - ax, py - ay)
    t = ((px - ax) * dx + (py - ay) * dy) / length_sq
    t = 0.0 if t < 0.0 else (1.0 if t > 1.0 else t)
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))


def distance_to_road(x: float, y: float, roads=None) -> float:
    best = float("inf")
    for line in roads if roads is not None else content.ROADS:
        for index in range(len(line) - 1):
            ax, ay = line[index]
            bx, by = line[index + 1]
            best = min(best, _distance_to_segment(x, y, ax, ay, bx, by))
    return best


def terrain_at(x: float, y: float, roads=None, terrain_areas=None) -> str:
    """Road wins over everything: a road through hills is still a road."""
    if distance_to_road(x, y, roads) <= content.ROAD_WIDTH:
        return "road"
    for area in terrain_areas if terrain_areas is not None else content.TERRAIN_AREAS:
        polygon = getattr(area, "polygon", ())
        if ((polygon and _point_in_polygon(x, y, polygon))
                or (not polygon and distance(x, y, area.x, area.y) <= area.radius)):
            return area.kind
    return "land"


def _point_in_polygon(x: float, y: float,
                      polygon: tuple[tuple[float, float], ...]) -> bool:
    """Even/odd containment for normalized authored terrain masks."""
    inside = False
    previous_x, previous_y = polygon[-1]
    for current_x, current_y in polygon:
        intersects = ((current_y > y) != (previous_y > y)) and (
            x < (previous_x - current_x) * (y - current_y)
            / (previous_y - current_y) + current_x
        )
        if intersects:
            inside = not inside
        previous_x, previous_y = current_x, current_y
    return inside


def units_per_day(x: float, y: float, mount: bool = False, roads=None,
                  terrain_areas=None) -> float:
    kind = terrain_at(x, y, roads, terrain_areas)
    speed = content.BASE_UNITS_PER_DAY * content.TERRAIN_SPEED[kind]
    if mount:
        # The mount is found in the world, not switched on in the interface.
        # It is the only acceleration the prototype has, and it is deliberately
        # useless in the hills.
        speed *= {"road": 1.45, "land": 1.15, "hills": 1.0}[kind]
    return speed


def estimate_travel_days(from_x: float, from_y: float, to_x: float, to_y: float,
                         mount: bool = False, samples: int = 160, factor: float = 1.0,
                         roads=None, terrain_areas=None) -> float:
    """Cost of a straight route in days, so the price is visible before paying.

    The prototype has no pathfinding: the hero walks the straight line, and this
    samples that same line. It is an estimate only because terrain is sampled,
    not integrated.
    """
    total = distance(from_x, from_y, to_x, to_y)
    if total <= 0.0:
        return 0.0
    step = total / samples
    days = 0.0
    for index in range(samples):
        t = (index + 0.5) / samples
        x = from_x + (to_x - from_x) * t
        y = from_y + (to_y - from_y) * t
        days += step / (units_per_day(x, y, mount, roads, terrain_areas)
                        * max(0.05, factor))
    return days


def season_index(day: float) -> int:
    return int(day // content.SEASON_LENGTH_DAYS) % len(content.SEASONS)


def season_name(day: float) -> str:
    return content.SEASONS[season_index(day)]


def age_years(age_days: float) -> float:
    return age_days / content.DAYS_PER_YEAR


def days_word(count: int) -> str:
    """«1 день», «3 дня», «11 дней» — счёт по-русски, а не «561 дней»."""
    count = abs(int(count))
    if count % 100 in range(11, 15):
        return "дней"
    last = count % 10
    if last == 1:
        return "день"
    if last in (2, 3, 4):
        return "дня"
    return "дней"


def format_span(days: float) -> str:
    """Days as a person would say them, not as a float."""
    days = max(0, int(round(days)))
    years, rest = divmod(days, content.DAYS_PER_YEAR)
    months = int(rest // 30)
    if years and months:
        return f"{years} г. {months} мес."
    if years:
        return f"{years} г."
    if months:
        return f"{months} мес. {rest - months * 30} д."
    return f"{days} д."


def bell_trial_days(spring_reserve: bool) -> int:
    """P2 number kept here because P1 has to prove the spring shortens it."""
    return content.BELL_TRIAL_DAYS_WITH_SPRING if spring_reserve else content.BELL_TRIAL_DAYS


LEGACY_BODY_TEMPERING_BONUS = {
    "hp": 40, "attack": 8, "defense": 6, "speed": 2,
    "crit_chance": 0.04,
}


def effective_combat_stats(build, stage_index: int, body: int, supplies: int,
                           injured: bool, *, legacy_body_bonus: bool = False,
                           conditioning_bonus: dict | None = None) -> dict:
    """The sole world-side calculation used by previews and actual fights.

    Body condition, completed stages, bounded vessel preparation and the one
    explicit legacy compatibility credit enter here.  Combat/QML consume the
    returned snapshot and never reproduce these rules.
    """
    stats = {
        "hp": 70 + body * 0.6 - (15 if injured else 0),
        "qi": 0,  # Пустое море Ци: копить нечего, и бой это подтверждает
        "attack": 14 + (2 if supplies > 50 else 0),
        "defense": 6,
        "speed": 14 - (3 if injured else 0),
        "crit_chance": 0.10,
        "crit_damage": 1.7,
    }
    for index in range(1, max(0, int(stage_index)) + 1):
        definition = stage_by_index(index)
        if definition is None:
            continue
        for key, value in definition.benefits.stat_bonuses:
            stats[key] = stats.get(key, 0) + value
    if legacy_body_bonus and stage_index < 1:
        for key, value in LEGACY_BODY_TEMPERING_BONUS.items():
            stats[key] = stats.get(key, 0) + value
    # Постоянная закалка тела входит сюда же: у неё нет своего расчёта, иначе
    # бой считался бы дважды и по-разному.
    for key, value in (conditioning_bonus or {}).items():
        stats[key] = stats.get(key, 0) + value
    for key, value in build.combat_bonus(stage_index).items():
        stats[key] = stats.get(key, 0) + value
    return stats


def cultivation_time_factor(stage_index: int) -> float:
    """Cumulative authored speed factor for personal cultivation practices."""
    factor = 1.0
    for index in range(1, max(0, int(stage_index)) + 1):
        definition = stage_by_index(index)
        if definition is not None:
            factor *= definition.benefits.practice_time_factor
    return max(0.5, factor)


def power_of(stats: dict) -> float:
    return stats["hp"] * 0.5 + stats["attack"] * 2.0 + stats["defense"] * 1.5 + stats["speed"]


def force_comparison(hero: dict, enemy: dict) -> str:
    """A readable answer to "can I take them?", not a number.

    The fourth power is not decoration: in CombatSystem a few points of attack
    or defence decide a duel steeply, so a raw ratio of 1.04 already means a
    72% win. Calibrated against measured outcomes over 40 seeds each — свежий
    герой 29/40, раненый 3/40, после закалки 40/40, побитый 1/40 — so the line
    the player reads matches what actually happens to him.
    """
    ratio = (power_of(hero) / max(1.0, power_of(enemy))) ** 4
    if ratio >= 2.00:
        return "ты явно сильнее"
    if ratio >= 1.12:
        return "перевес на твоей стороне"
    if ratio >= 0.95:
        return "силы примерно равны"
    if ratio >= 0.75:
        return "ты слабее"
    return "против тебя нет шансов"
