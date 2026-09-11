"""Сборка страницы с проигрыванием боя.

Журнал боя — это уже готовая раскадровка: в каждом событии лежит имя приёма,
ключ анимации, цвет вспышки и сила тряски. Страница ничего не досочиняет, она
только проигрывает записанное. Поэтому её можно смотреть, спорить о таймингах
и переносить те же числа в QML.
"""

from __future__ import annotations

import json
from pathlib import Path

from combat_lab.duel import replay
from heavenly_flow.core.mecultivate.definitions import combat_forms as schools
from heavenly_flow.core.mecultivate.combat_resolver import duel, make_fighter

TEMPLATE = Path(__file__).with_name("preview_template.html")

NAMES = {
    "body": ("Боец I", "Боец II"),
    "qi": ("Боец I", "Боец II"),
    "blood": ("Боец I", "Боец II"),
}

# Пары в том порядке, в котором их стоит смотреть: сначала короткий бой,
# потом длинный, потом размен.
PAIRS = (("blood", "body"), ("qi", "body"), ("body", "blood"), ("blood", "qi"), ("qi", "blood"))


def _one(left_id: str, right_id: str, seed: str) -> dict:
    left = make_fighter("left", NAMES[left_id][0], left_id)
    right = make_fighter("right", NAMES[right_id][1], right_id)
    return duel(left, right, seed)


def pick_fight(left_id: str, right_id: str, seed: str, tries: int = 40) -> dict:
    """Ищет бой, который стоит показывать: с исходом и не в два удара.

    Не «самый красивый», а первый подходящий при переборе посевов — иначе
    страница врала бы о том, как система себя ведёт обычно.
    """
    best = None
    for index in range(tries):
        record = _one(left_id, right_id, f"{seed}-{left_id}-{right_id}-{index:03d}")
        if not record["winner"]:
            continue
        if record["exchanges"] < 4:
            best = best or record
            continue
        return record
    return best or _one(left_id, right_id, f"{seed}-{left_id}-{right_id}-000")


def build(target: Path, seed: str = "показ") -> Path:
    logs = [pick_fight(left, right, seed) for left, right in PAIRS]
    page = TEMPLATE.read_text(encoding="utf-8")
    page = page.replace("__LOGS__", json.dumps(logs, ensure_ascii=False))
    page = page.replace("__REPLAY__", json.dumps(replay.as_dict(), ensure_ascii=False))
    target.write_text(page, encoding="utf-8")
    return target
