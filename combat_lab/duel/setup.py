"""Настройка бойца: школа и порядок связки. Qt здесь нет намеренно.

Мост только показывает это в окне и принимает нажатия; сами правила сборки
живут тут, поэтому их можно проверить тестом без единого окна.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from heavenly_flow.core.mecultivate.definitions import combat_forms as schools

SIDES = ("left", "right")
MAX_ACTIVE_MOVES = schools.MAX_ACTIVE_MOVES

NAMES = {
    schools.BODY: ("Боец I", "Боец II"),
    schools.QI: ("Боец I", "Боец II"),
    schools.BLOOD: ("Боец I", "Боец II"),
}


@dataclass
class Side:
    """Один боец.

    В каталоге лежат приёмы школы, передышка, блок и уворот. Порядок задаёт выбор:
    боец делает первый приём, который сейчас можно сделать. Выключенный приём
    не рассматривается вовсе, но из списка не пропадает — иначе не видно, что
    у школы вообще есть.
    """

    school_id: str
    order: list[str] = field(default_factory=list)
    used: set[str] = field(default_factory=set)

    @classmethod
    def fresh(cls, school_id: str) -> "Side":
        if schools.school(school_id) is None:
            raise ValueError(f"нет такой школы: {school_id}")
        default = list(schools.DEFAULT_LOADOUT[school_id])
        rest = [row.definition_id for row in schools.moves_of(school_id)
                if row.definition_id not in default]
        return cls(school_id, default + rest + [row.definition_id for row in schools.COMMON_MOVES], set(default))

    def preset(self, key: str) -> bool:
        loadout = schools.DEFAULT_LOADOUT[self.school_id] if key == "original" else schools.BUILD_PRESETS[self.school_id].get(key)
        if loadout is None:
            return False
        self.order = list(loadout) + [move for move in self.order if move not in loadout]
        self.used = set(loadout)
        return True

    def loadout(self) -> tuple[str, ...]:
        return tuple(move_id for move_id in self.order if move_id in self.used)

    def name(self, side: str) -> str:
        return NAMES[self.school_id][0 if side == "left" else 1]

    def swap(self, first: int, second: int) -> bool:
        if not (0 <= first < len(self.order) and 0 <= second < len(self.order)):
            return False
        self.order[first], self.order[second] = self.order[second], self.order[first]
        return True

    def toggle(self, index: int) -> bool:
        if not (0 <= index < len(self.order)):
            return False
        move_id = self.order[index]
        if move_id in self.used:
            self.used.discard(move_id)
        else:
            if len(self.used) >= MAX_ACTIVE_MOVES:
                return False
            self.used.add(move_id)
        return True

    def rows(self) -> list[dict]:
        """Список для окна: приём, его цена и что он делает кроме урона."""
        out = []
        for index, move_id in enumerate(self.order):
            move = schools.move(move_id)
            out.append({
                "id": move_id, "index": index, "name": move.name,
                "effect": move.line,
                "used": move_id in self.used, "basic": move.basic,
                "rest": move.definition_id == "catch_breath", "breath": move.breath,
                "defense": move.defense,
                "resource": move.resource, "cooldown": move.cooldown,
                "power": move.power, "hits": move.hits, "speed": move.speed,
                "note": note_of(move),
            })
        return out


def note_of(move: schools.MoveDefinition) -> str:
    parts = [f"дыхание {move.breath}"]
    if move.resource:
        definition = schools.school(move.school_id)
        name = definition.resource_name if definition else "Ресурс"
        parts.append(f"{name} {move.resource}")
    if move.cooldown:
        parts.append(f"откат {move.cooldown} обм.")
    if move.guard_break:
        parts.append("сбивает блок")
    return " · ".join(parts)


def school_rows() -> list[dict]:
    short = {schools.BODY: "Тело", schools.QI: "Ци", schools.BLOOD: "Кровь"}
    return [{"id": row.definition_id, "name": row.name,
             "shortName": short[row.definition_id],
             "resourceName": row.resource_name} for row in schools.SCHOOLS]


def side_view(side: str, setup: Side) -> dict:
    definition = schools.school(setup.school_id)
    resource_cap = {schools.BODY: 100, schools.QI: 60, schools.BLOOD: 100}
    return {
        "side": side, "name": setup.name(side), "schoolId": setup.school_id,
        "school": definition.name, "resourceName": definition.resource_name,
        "line": definition.line, "winsWhen": definition.wins_when,
        "losesWhen": definition.loses_when, "hp": definition.hp,
        "breath": definition.breath, "breathRegen": definition.breath_regen,
        "speed": definition.speed, "guard": definition.guard,
        "startResource": definition.start_resource,
        "resourceCap": resource_cap[setup.school_id],
        "guardPierce": definition.guard_pierce,
        "stunImmune": definition.stun_immune,
        "moves": setup.rows(), "activeMoves": len(setup.loadout()),
        "maxActiveMoves": MAX_ACTIVE_MOVES, "empty": not setup.loadout(),
    }
