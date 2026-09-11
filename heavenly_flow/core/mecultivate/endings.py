"""Чем кончается жизнь и что переходит в следующую.

До сих пор заход кончался одной строкой: «Срок вышел». Всё построенное —
дороги, знакомства, группы, хозяйство, ремесло и ступени — вело в старость и
там обрывалось. Это делало каждое решение локальным: цена была, а итога не
было.

Здесь появляются две вещи.

**Итог** — не оценка билда, а причинная цепочка: куда ушли дни, что герой
понял про свой изъян, чем он держал силу, кто ему помог и кому он помешал.
Проигранный итог ничего не объявляет неправильным; он объясняет, где кончились
дни.

**Перенос** — ровно один факт прожитой жизни, который переходит дальше. Не
сила и не координаты: память дорог, усвоенный принцип, чужое слово, имя в
группе или набитая рука. Мир при этом не пересобирается: он продолжает стареть,
знакомые остаются на своих местах, долг созревает, а прежнее место может
оказаться занятым.

Модуль чистый: ни Qt, ни presentation. Состояние принимается duck-typed — тот
же приём, что в ``situations.py``, ``breakthroughs.py``, ``economy.py`` и
``crafting.py``.
"""

from __future__ import annotations

from dataclasses import dataclass, field

SCHEMA_VERSION = 1

PATH_FORMED = "path_formed"
EXPIRED = "expired"
RELEASED = "released"

WON = "won"
LOST = "lost"

# Ступень, после которой Путь считается сложенным: он действует без героя.
PATH_STAGE = 3


@dataclass(frozen=True)
class EndingDefinition:
    definition_id: str
    title: str
    kind: str
    line: str
    closing: str


ENDINGS: tuple[EndingDefinition, ...] = (
    EndingDefinition(
        PATH_FORMED, "Путь сложен", WON,
        "Собранное держится без него.",
        "Он дожил свой срок, зная, что построенное продолжится и без его рук.",
    ),
    EndingDefinition(
        RELEASED, "Отпущено", WON,
        "Он не стал досиживать отпущенное.",
        "Путь остался работать; человек, который его сложил, ушёл раньше срока "
        "и по своей воле.",
    ),
    EndingDefinition(
        EXPIRED, "Срок вышел", LOST,
        "Дни кончились раньше, чем сложился Путь.",
        "Ничего не было сделано неправильно. Просто дней оказалось столько, "
        "сколько было.",
    ),
)

_ENDING_BY_ID = {row.definition_id: row for row in ENDINGS}


def ending(definition_id: str) -> EndingDefinition | None:
    return _ENDING_BY_ID.get(definition_id)


def won(definition_id: str) -> bool:
    row = ending(definition_id)
    return bool(row and row.kind == WON)


@dataclass(frozen=True)
class TransferDefinition:
    """Один факт жизни, который переходит дальше.

    ``fact`` объясняет, откуда он взялся: перенос предлагается не из списка, а
    из того, что герой действительно сделал.
    """

    definition_id: str
    name: str
    fact: str
    line: str
    weight: int          # чем выше, тем ценнее предложение при равном праве


TRANSFERS: tuple[TransferDefinition, ...] = (
    TransferDefinition(
        "transfer_roads", "Память дорог",
        "он прошёл эти места сам",
        "Новое тело узнаёт уезд с первого взгляда: известные места и дороги "
        "остаются известными.",
        weight=1,
    ),
    TransferDefinition(
        "transfer_principle", "Усвоенный принцип",
        "он принял его и прожил с ним",
        "Один принятый принцип переходит целиком. Он не даёт силы — он даёт "
        "правило, которое не нужно выводить заново.",
        weight=3,
    ),
    TransferDefinition(
        "transfer_bond", "Оставленное слово",
        "кто-то запомнил его добром",
        "Один знакомый узнаёт в новом человеке прежнего. Разговор начинается "
        "не с нуля.",
        weight=2,
    ),
    TransferDefinition(
        "transfer_standing", "Имя в группе",
        "он работал на них достаточно долго",
        "Одна группа помнит имя. Отношение переходит вместе с причиной.",
        weight=2,
    ),
    TransferDefinition(
        "transfer_hands", "Руки помнят",
        "он делал это сам, а не заказывал",
        "Один рецепт и половина набитого понимания остаются в новых руках.",
        weight=2,
    ),
)

_TRANSFER_BY_ID = {row.definition_id: row for row in TRANSFERS}

OFFER_LIMIT = 3

# Сколько исследованного уезда считается «прошёл сам».
ROADS_PLACES = 3
# Доверие, с которого знакомый вообще станет помнить.
BOND_TRUST = 10
# Отношение, с которого группа помнит имя.
STANDING_KEPT = 2
# Какая доля понимания переходит в новые руки.
HANDS_SHARE = 0.5

# Новая жизнь начинается в том же мире и в тот же день: душа переходит в тело,
# которое уже живёт. Мир не отматывается назад и не прыгает вперёд.
SECOND_LIFE_AGE_YEARS = 18


def transfer(definition_id: str) -> TransferDefinition | None:
    return _TRANSFER_BY_ID.get(definition_id)


@dataclass
class LifeRecord:
    """Одна прожитая жизнь. Хроника захода, а не сохранение."""

    index: int
    ending_id: str
    days: int
    stage_index: int
    vessel_id: str
    principles: list[str] = field(default_factory=list)
    transfer_id: str = ""

    def snapshot(self) -> dict:
        return {
            "index": int(self.index),
            "ending_id": self.ending_id,
            "days": int(self.days),
            "stage_index": int(self.stage_index),
            "vessel_id": self.vessel_id,
            "principles": list(self.principles),
            "transfer_id": self.transfer_id,
        }


@dataclass
class LifeLedger:
    """Сколько жизней прожито и что каждая передала дальше."""

    index: int = 1
    history: list[LifeRecord] = field(default_factory=list)
    pending_ending: str = ""
    carried: str = ""
    carried_note: str = ""

    def snapshot(self) -> dict:
        return {
            "schemaVersion": SCHEMA_VERSION,
            "index": int(self.index),
            "history": [row.snapshot() for row in self.history],
            "pending_ending": self.pending_ending,
            "carried": self.carried,
            "carried_note": self.carried_note,
        }


# ------------------------------------------------------------------- предложения

def offers(state) -> list[dict]:
    """Три переноса, выбранных из фактов жизни. Не список, а следствие.

    Порядок — по тому, сколько в этот факт вложено. Один вес на вид переноса
    давал бы жизнь, в которой ремесло доведено до конца, а предлагают принцип,
    принятый мимоходом. Поэтому вес умножается на количество прожитого:
    сколько принципов принято, насколько доверяют, как высоко отношение,
    сколько раз сделано руками, сколько мест пройдено.

    «Память дорог» остаётся в запасе всегда: без неё возможен заход, в котором
    выбирать не из чего, а это уже не решение.
    """
    rows: list[tuple[float, dict]] = []

    principles = list(state.build.principle_ids)
    if principles:
        row = transfer("transfer_principle")
        name = state.principle_name(principles[0])
        rows.append((_score(row, len(principles)), {
            "id": row.definition_id, "name": row.name, "line": row.line,
            "fact": f"«{name}» — {row.fact}",
            "detail": name, "ref": principles[0],
        }))

    bond = _best_bond(state)
    if bond is not None:
        row = transfer("transfer_bond")
        rows.append((_score(row, bond[2] / float(BOND_TRUST)), {
            "id": row.definition_id, "name": row.name, "line": row.line,
            "fact": f"{bond[1]} — {row.fact}",
            "detail": bond[1], "ref": bond[0],
        }))

    group = _best_standing(state)
    if group is not None:
        row = transfer("transfer_standing")
        rows.append((_score(row, group[2] / float(STANDING_KEPT)), {
            "id": row.definition_id, "name": row.name, "line": row.line,
            "fact": f"{group[1]} — {row.fact}",
            "detail": group[1], "ref": group[0],
        }))

    hands = _best_recipe(state)
    if hands is not None:
        row = transfer("transfer_hands")
        rows.append((_score(row, hands[2]), {
            "id": row.definition_id, "name": row.name, "line": row.line,
            "fact": f"«{hands[1]}» — {row.fact}",
            "detail": hands[1], "ref": hands[0],
        }))

    if len(state.known_places) >= ROADS_PLACES:
        row = transfer("transfer_roads")
        rows.append((_score(row, len(state.known_places) / float(ROADS_PLACES)), {
            "id": row.definition_id, "name": row.name, "line": row.line,
            "fact": f"мест пройдено: {len(state.known_places)} — {row.fact}",
            "detail": f"{len(state.known_places)} мест", "ref": "",
        }))

    rows.sort(key=lambda item: (-item[0], item[1]["id"]))
    chosen = [item[1] for item in rows[:OFFER_LIMIT]]
    if not chosen:
        # Жизнь, в которой не случилось ничего, всё равно оставляет дорогу.
        row = transfer("transfer_roads")
        chosen = [{"id": row.definition_id, "name": row.name, "line": row.line,
                   "fact": "он всё-таки где-то был", "detail": "", "ref": ""}]
    return chosen


def _score(row: TransferDefinition, evidence: float) -> float:
    """Вес вида, умноженный на то, сколько в него вложено."""
    return row.weight * (1.0 + max(0.0, float(evidence)))


def _best_bond(state):
    best = None
    for actor in state.actors.actors.values():
        if not actor.met:
            continue
        relation = state.relationships.known(actor.actor_id)
        if relation is None or relation.trust < BOND_TRUST:
            continue
        if best is None or relation.trust > best[2]:
            best = (actor.actor_id, actor.definition.name, relation.trust)
    return best


def _best_standing(state):
    best = None
    for row in state.factions.all():
        if not row.known or row.standing < STANDING_KEPT:
            continue
        if best is None or row.standing > best[2]:
            best = (row.definition.definition_id, row.definition.name, row.standing)
    return best


def _best_recipe(state):
    best = None
    for recipe_id in sorted(state.crafting.known):
        level = state.crafting.level(recipe_id)
        if level <= 0:
            continue
        if best is None or level > best[2]:
            best = (recipe_id, state.recipe_name(recipe_id), level)
    return best
