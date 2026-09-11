"""Чистый MeCultivate-resolver: поединок обмен за обменом.

Правила простые настолько, чтобы их можно было объяснить одной страницей.

* Бой идёт **обменами**. В каждом обмене оба бойца делают ровно один приём.
* Кто ходит первым, решает скорость: скорость школы плюс скорость приёма.
* Приём выбирается **по порядку связки**: первый, который сейчас можно
  сделать. Порядок связки — это вся тактика игрока.
* Если сделать нечего, боец берёт передышку и восстанавливает дыхание.
* Бой кончается, когда у кого-то кончилось тело, или на 20-м обмене.

Ничего не бросается вслепую: при одном посеве бой повторяется дословно. Случай
входит только через маленький разброс урона, и только именованным потоком.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field

from .definitions import combat_forms as schools

MAX_EXCHANGES = 20
DAMAGE_SPREAD = 0.2
GUARD_DECAY = 3
DEFENSE_REACTION_COST = 6
BLOCK_REDUCTION = 0.70
# Ниже этой доли дыхания приёмы выходят вполсилы. Это то, ради чего вообще
# существует урон по дыханию: он не убивает, он отбирает силу удара.
WINDED_AT = 0.33
WINDED_FACTOR = 0.6

EVENT_SCHEMA_VERSION = 2
EVENT_TYPES = frozenset({
    "enter", "move_start", "hit", "block", "dodge", "guard",
    "guard_break", "defense_ready", "defense_break", "breath", "heal",
    "recoil", "resource", "burn", "stunned", "shrug", "interrupted",
    "counter_start", "move_end", "exchange_end", "retreat", "yield",
    "down", "finish",
})
EVENT_SNAPSHOT_FIELDS = (
    "sequence", "exchange", "type", "actor",
    "leftHp", "rightHp", "leftBreath", "rightBreath",
    "leftResource", "rightResource", "leftGuard", "rightGuard",
    "leftDefense", "rightDefense", "leftDefenseCharges",
    "rightDefenseCharges", "leftBell", "rightBell",
)
RECORD_FIELDS = (
    "schemaVersion", "seed", "exchanges", "winner", "verdict", "title",
    "left", "right", "events",
)


@dataclass
class Fighter:
    fighter_id: str
    name: str
    school_id: str
    loadout: tuple[str, ...]
    hp: float = 0.0
    max_hp: float = 0.0
    breath: float = 0.0
    max_breath: float = 0.0
    resource: float = 0.0
    guard: float = 0.0
    stun: int = 0
    cooldowns: dict = field(default_factory=dict)
    taken: float = 0.0
    dealt: float = 0.0
    winded_said: bool = False
    defense: str = ""
    defense_charges: int = 0
    defense_turns: int = 0
    bell_power: int = 0
    bell_turns: int = 0
    move_uses: dict = field(default_factory=dict)
    move_overrides: dict[str, schools.MoveDefinition] = field(default_factory=dict)
    speed_bonus: int = 0
    power_bonus: float = 0.0
    retreat_below: float = 0.0
    yield_below: float = 0.0

    @property
    def definition(self) -> schools.SchoolDefinition:
        return schools.school(self.school_id)

    def alive(self) -> bool:
        return self.hp > 0

    def hp_share(self) -> float:
        return max(0.0, self.hp / max(1.0, self.max_hp))

    def breath_share(self) -> float:
        return max(0.0, self.breath / max(1.0, self.max_breath))

    def winded(self) -> bool:
        return self.breath_share() < WINDED_AT


def make_fighter(fighter_id: str, name: str, school_id: str,
                 loadout: tuple[str, ...] | None = None,
                 *, hp_bonus: int = 0, resource_bonus: int = 0,
                 max_hp: float | None = None, max_breath: float | None = None,
                 resource: float | None = None, guard: float | None = None,
                 speed_bonus: int = 0, power_bonus: float = 0.0,
                 retreat_below: float = 0.0, yield_below: float = 0.0,
                 move_overrides: dict[str, schools.MoveDefinition] | None = None) -> Fighter:
    definition = schools.school(school_id)
    if definition is None:
        raise ValueError(f"нет такой школы: {school_id}")
    rows = tuple(schools.DEFAULT_LOADOUT[school_id] if loadout is None else loadout)
    if len(rows) > schools.MAX_ACTIVE_MOVES:
        raise ValueError(f"в связке может быть не больше {schools.MAX_ACTIVE_MOVES} приёмов")
    for move_id in rows:
        row = (move_overrides or {}).get(move_id) or schools.move(move_id)
        if row is None:
            raise ValueError(f"нет такого приёма: {move_id}")
        if row.definition_id != move_id:
            raise ValueError(f"подмена приёма {move_id} имеет другой id")
        # Передышка, блок и уворот доступны каждой школе.
        if row.school_id and row.school_id != school_id:
            raise ValueError(f"приём {move_id} не из этой школы")
    fighter = Fighter(fighter_id, name, school_id, rows)
    fighter.move_overrides = dict(move_overrides or {})
    fighter.max_hp = (definition.hp + hp_bonus if max_hp is None
                      else max(1.0, float(max_hp)))
    fighter.hp = fighter.max_hp
    fighter.max_breath = (definition.breath if max_breath is None
                          else max(1.0, float(max_breath)))
    fighter.breath = fighter.max_breath
    fighter.resource = (max(0, definition.start_resource + resource_bonus)
                        if resource is None else max(0.0, float(resource)))
    fighter.guard = (definition.guard if guard is None else max(0.0, float(guard)))
    fighter.speed_bonus = int(speed_bonus)
    fighter.power_bonus = float(power_bonus)
    fighter.retreat_below = max(0.0, float(retreat_below))
    fighter.yield_below = max(0.0, float(yield_below))
    return fighter


class _Rolls:
    """Посеянный разброс. Отдельный поток, чтобы бой был воспроизводим."""

    def __init__(self, seed: str) -> None:
        self._seed = seed
        self._index = 0

    def next(self) -> float:
        self._index += 1
        digest = hashlib.blake2b(f"{self._seed}:{self._index}".encode(),
                                 digest_size=8).digest()
        return int.from_bytes(digest, "big") / float(1 << 64)


def _usable(fighter: Fighter, move: schools.MoveDefinition, target: Fighter) -> bool:
    if move.defense and fighter.defense_charges > 0:
        return False
    if move.bell_power and fighter.bell_power > 0:
        return False
    if fighter.cooldowns.get(move.definition_id, 0) > 0:
        return False
    if move.max_uses and fighter.move_uses.get(move.definition_id, 0) >= move.max_uses:
        return False
    if fighter.breath < move.breath:
        return False
    if move.resource and fighter.resource < move.resource:
        return False
    if move.needs_resource and fighter.resource < move.needs_resource:
        return False
    if move.needs_hp_below and fighter.hp_share() > move.needs_hp_below:
        return False
    if move.needs_target_hp_below and target.hp_share() > move.needs_target_hp_below:
        return False
    return True


def _choose(fighter: Fighter, target: Fighter) -> schools.MoveDefinition:
    fallback = schools.REST
    for move_id in fighter.loadout:
        move = fighter.move_overrides.get(move_id) or schools.move(move_id)
        if move is None or not _usable(fighter, move, target):
            continue
        return move
    return fallback


def _initiative(fighter: Fighter, move: schools.MoveDefinition) -> int:
    return fighter.definition.speed + fighter.speed_bonus + move.speed


def duel(left: Fighter, right: Fighter, seed: str = "duel") -> dict:
    """Один поединок. Возвращает журнал, который можно проиграть анимацией."""
    rolls = _Rolls(seed)
    events: list[dict] = []
    exchange = 0

    def add(kind: str, actor: Fighter | None, **extra) -> None:
        row = {
            "sequence": len(events),
            "exchange": exchange,
            "type": kind,
            "actor": actor.fighter_id if actor else "",
            "leftHp": round(left.hp, 1), "rightHp": round(right.hp, 1),
            "leftBreath": round(left.breath, 1), "rightBreath": round(right.breath, 1),
            "leftResource": round(left.resource, 1), "rightResource": round(right.resource, 1),
            "leftGuard": round(left.guard, 1), "rightGuard": round(right.guard, 1),
            "leftDefense": left.defense, "rightDefense": right.defense,
            "leftDefenseCharges": left.defense_charges, "rightDefenseCharges": right.defense_charges,
            "leftBell": left.bell_power, "rightBell": right.bell_power,
        }
        row.update(extra)
        events.append(row)

    for fighter in (left, right):
        add("enter", fighter, name=fighter.name,
            school=fighter.definition.name, text=fighter.definition.line)

    retreated: Fighter | None = None
    yielded: Fighter | None = None
    while exchange < MAX_EXCHANGES and left.alive() and right.alive():
        for fighter in (left, right):
            if fighter.retreat_below and fighter.hp_share() <= fighter.retreat_below:
                retreated = fighter
                add("retreat", fighter, text=f"{fighter.name}: выходит из боя.")
                break
            if fighter.yield_below and fighter.hp_share() <= fighter.yield_below:
                yielded = fighter
                add("yield", fighter, text=f"{fighter.name}: прекращает сопротивление.")
                break
        if retreated is not None or yielded is not None:
            break
        exchange += 1
        plans = []
        for fighter, target in ((left, right), (right, left)):
            move = _choose(fighter, target)
            plans.append((_initiative(fighter, move), fighter, target, move))
        # При равной скорости первым бьёт не тот, кто записан слева, а тот, кому
        # выпало. Иначе сторона стола решала бы бой.
        coin = rolls.next()
        plans.sort(key=lambda row: (-row[0], row[1].fighter_id if coin < 0.5
                                    else ("right" if row[1].fighter_id == "left" else "left")))

        for _, fighter, target, move in plans:
            if not (left.alive() and right.alive()):
                break
            if fighter.stun > 0:
                fighter.stun -= 1
                add("stunned", fighter, text=f"{fighter.name}: ход пропущен.")
                continue
            # A faster attack can drain the breath reserved by the slower plan.
            if not _usable(fighter, move, target):
                add("interrupted", fighter, text=f"{fighter.name}: приём недоступен, передышка.")
                move = schools.REST
            _perform(fighter, target, move, rolls, add)

        if left.alive() and right.alive():
            for fighter in (left, right):
                _end_of_exchange(fighter, exchange, add)
            # The view needs the post-decay pool even when neither school emits burn.
            add("exchange_end", None)

    winner = ""
    verdict = "knockout"
    if retreated is not None or yielded is not None:
        loser = retreated or yielded
        winner = right.fighter_id if loser is left else left.fighter_id
        verdict = "retreat" if retreated is not None else "yield"
    elif left.alive() and not right.alive():
        winner = left.fighter_id
    elif right.alive() and not left.alive():
        winner = right.fighter_id
    elif left.alive() and right.alive():
        # Обмены кончились. Смотрят, кто стоит ровнее.
        verdict = "decision"
        gap = round(left.hp_share() - right.hp_share(), 4)
        if gap:
            winner = left.fighter_id if gap > 0 else right.fighter_id
        else:
            verdict = "draw"
    else:
        verdict = "draw"
    if not winner:
        title = "Ничья"
    elif verdict == "decision":
        title = f"{(left if winner == left.fighter_id else right).name} побеждает решением"
    elif verdict == "retreat":
        title = f"{retreated.name} выходит из боя"
    elif verdict == "yield":
        title = f"{yielded.name} прекращает сопротивление"
    else:
        title = f"{(left if winner == left.fighter_id else right).name} побеждает нокаутом"
    add("finish", None, text=title, winner=winner, verdict=verdict)

    record = {
        "schemaVersion": EVENT_SCHEMA_VERSION,
        "seed": seed,
        "exchanges": exchange,
        "winner": winner,
        "verdict": verdict,
        "title": title,
        "left": _fighter_view(left),
        "right": _fighter_view(right),
        "events": events,
    }
    if retreated is not None:
        record["retreated"] = retreated.fighter_id
    if yielded is not None:
        record["yielded"] = yielded.fighter_id
    return record


def _perform(fighter: Fighter, target: Fighter, move: schools.MoveDefinition,
             rolls: _Rolls, add) -> None:
    fighter.breath = max(0.0, fighter.breath - move.breath)
    if move.resource:
        fighter.resource = max(0.0, fighter.resource - move.resource)
    if move.cooldown:
        fighter.cooldowns[move.definition_id] = move.cooldown + 1
    fighter.move_uses[move.definition_id] = fighter.move_uses.get(move.definition_id, 0) + 1

    add("move_start", fighter, moveId=move.definition_id, name=move.name,
        text=move.line, animation=move.animation, vfx=move.vfx, tint=move.tint,
        shake=move.shake, hits=move.hits, target=target.fighter_id)

    if move.defense:
        fighter.defense = move.defense
        fighter.defense_charges = 2 if move.defense == "block" else 1
        fighter.defense_turns = 2
        add("defense_ready", fighter, moveId=move.definition_id,
            text=f"{fighter.name}: {move.name.lower()} готов.")
    if move.bell_power:
        fighter.bell_power = move.bell_power
        fighter.bell_turns = 2

    if move.guard_gain:
        fighter.guard += move.guard_gain
        add("guard", fighter, moveId=move.definition_id, amount=move.guard_gain,
            text=f"{fighter.name}: защита +{move.guard_gain}.")
    if move.heal_breath:
        fighter.breath = min(fighter.max_breath, fighter.breath + move.heal_breath)
    if move.heal_hp:
        fighter.hp = min(fighter.max_hp, fighter.hp + move.heal_hp)
        add("heal", fighter, moveId=move.definition_id, amount=move.heal_hp,
            text=f"{fighter.name}: тело +{move.heal_hp}.")

    weakened = fighter.winded()
    if weakened and not fighter.winded_said:
        fighter.winded_said = True
        add("winded", fighter, text=f"{fighter.name}: усталость, сила приёмов 60%.")
    elif not weakened:
        fighter.winded_said = False

    total = 0.0
    connected = 0
    resolved = 0
    for index in range(max(0, move.hits) if move.power else 0):
        damage, landed = _strike(fighter, target, move, index + 1, rolls, add,
                                 break_guard=connected == 0)
        resolved += 1
        connected += int(landed)
        total += damage
        if target.hp <= 0:
            break

    if move.breath_damage and connected and target.alive():
        lost = min(target.breath, move.breath_damage)
        target.breath -= lost
        add("breath", fighter, moveId=move.definition_id, target=target.fighter_id,
            amount=round(lost, 1), text=f"{target.name}: дыхание −{lost:.1f}.")
    if move.stun and connected and target.alive():
        if target.definition.stun_immune:
            add("shrug", target, moveId=move.definition_id,
                text=f"{target.name}: сбивание не действует.")
        else:
            target.stun = max(target.stun, move.stun)
    if move.self_damage:
        fighter.hp -= move.self_damage
        add("recoil", fighter, moveId=move.definition_id,
            damage=move.self_damage, text=f"{fighter.name}: тело −{move.self_damage}.")

    # Закалённое тело копит Стойкость от полученного, а не от нанесённого.
    definition = target.definition
    if definition.resource_from_damage and total:
        target.resource += total * definition.resource_from_damage
        add("resource", target, amount=round(total * definition.resource_from_damage, 1),
            text=f"{target.name}: стойкость +{total * definition.resource_from_damage:.1f}.")

    add("move_end", fighter, moveId=move.definition_id, resolved=resolved)
    if total > 0 and target.alive() and fighter.alive() and target.bell_power > 0:
        power = target.bell_power
        target.bell_power = 0
        target.bell_turns = 0
        # A reply is one recorded strike and cannot recursively trigger another reply.
        reply = schools.MoveDefinition("spirit_bell", schools.BODY, "Духовный колокол",
                                       "Ответная волна.", 0, 0, 0, power, 0,
                                       animation="barrier", vfx="bell", tint="#f2ce88", shake=0.25)
        add("counter_start", target, moveId=reply.definition_id, target=fighter.fighter_id,
            name=reply.name, animation=reply.animation, vfx=reply.vfx, hits=1, text=f"{target.name}: ответ колокола.")
        returned, _ = _strike(target, fighter, reply, 1, rolls, add, break_guard=False)
        if fighter.definition.resource_from_damage and returned:
            fighter.resource += returned * fighter.definition.resource_from_damage
            add("resource", fighter, amount=round(returned * fighter.definition.resource_from_damage, 1))
        add("move_end", target, moveId=reply.definition_id, resolved=1)

    if target.hp <= 0:
        add("down", target, text=f"{target.name}: нокаут.")
    if fighter.hp <= 0:
        add("down", fighter, text=f"{fighter.name}: нокаут.")


def _clear_defense(fighter: Fighter) -> None:
    fighter.defense = ""
    fighter.defense_charges = 0
    fighter.defense_turns = 0


def _strike(fighter: Fighter, target: Fighter, move: schools.MoveDefinition,
            index: int, rolls: _Rolls, add, *, break_guard: bool) -> tuple[float, bool]:
    impact = dict(moveId=move.definition_id, target=target.fighter_id,
                  hitIndex=index, hits=move.hits, animation=move.animation,
                  vfx=move.vfx, tint=move.tint, shake=move.shake)
    spread = 1.0 + (rolls.next() - 0.5) * 2 * DAMAGE_SPREAD
    raw = max(0.0, move.power + fighter.power_bonus) * spread * (
        WINDED_FACTOR if fighter.winded() else 1.0)
    if target.defense_charges and (target.breath < DEFENSE_REACTION_COST or target.stun):
        reason = "ход сбит" if target.stun else "не хватает дыхания"
        _clear_defense(target)
        add("defense_break", target, text=f"{target.name}: защита сорвана — {reason}.")
    if target.defense == "dodge" and target.defense_charges and not move.unavoidable:
        target.breath -= DEFENSE_REACTION_COST
        _clear_defense(target)
        add("dodge", fighter, **impact, damage=0, text=f"{target.name}: уворот.")
        return 0.0, False
    if break_guard and move.guard_break:
        if target.defense == "block":
            _clear_defense(target)
            add("defense_break", target, text=f"{target.name}: блок пробит.")
        if target.guard > 0:
            broken = min(target.guard, move.guard_break)
            target.guard -= broken
            if target.guard <= target.definition.guard:
                target.bell_power = target.bell_turns = 0
            add("guard_break", fighter, moveId=move.definition_id, amount=round(broken, 1),
                target=target.fighter_id, text=f"Защита цели −{broken:.1f}.")
    blocked = min(target.guard, raw * 0.5) * (1.0 - fighter.definition.guard_pierce)
    target.guard = max(0.0, target.guard - blocked * 0.5)
    damage = max(1.0, raw - blocked)
    absorbed = 0.0
    if target.defense == "block" and target.defense_charges:
        target.breath -= DEFENSE_REACTION_COST
        target.defense_charges -= 1
        absorbed = damage * BLOCK_REDUCTION
        damage -= absorbed
        if target.defense_charges == 0:
            _clear_defense(target)
    target.hp -= damage
    target.taken += damage
    fighter.dealt += damage
    drained = min(target.breath, move.breath_damage_per_hit)
    target.breath -= drained
    if target.guard <= target.definition.guard:
        target.bell_power = target.bell_turns = 0
    add("block" if absorbed else "hit", fighter, **impact, damage=round(damage, 1),
        blocked=round(blocked, 1), guardSpent=round(blocked * 0.5, 1),
        blockAbsorbed=round(absorbed, 1), breathDamage=round(drained, 1),
        text=f"{target.name}: блок." if absorbed else f"{fighter.name} — {move.name}.")
    return damage, True


def _end_of_exchange(fighter: Fighter, exchange: int, add) -> None:
    if not fighter.alive():
        return
    definition = fighter.definition
    for move_id in list(fighter.cooldowns):
        fighter.cooldowns[move_id] -= 1
        if fighter.cooldowns[move_id] <= 0:
            del fighter.cooldowns[move_id]
    fighter.breath = min(fighter.max_breath, fighter.breath + definition.breath_regen)
    fighter.guard = max(fighter.definition.guard, fighter.guard - GUARD_DECAY)
    fighter.defense_turns = max(0, fighter.defense_turns - 1)
    if not fighter.defense_turns:
        _clear_defense(fighter)
    fighter.bell_turns = max(0, fighter.bell_turns - 1)
    if not fighter.bell_turns or fighter.guard <= definition.guard:
        fighter.bell_power = 0
    if definition.resource_per_exchange:
        fighter.resource += definition.resource_per_exchange
    if definition.burn_per_exchange:
        # Жар не берут в долг под проценты — он сам и есть проценты. Цена растёт
        # с каждым обменом, поэтому затяжной бой демон проигрывает себе.
        burn = definition.burn_per_exchange * exchange * (1 + fighter.resource / 120.0)
        fighter.hp -= burn
        add("burn", fighter, damage=round(burn, 1),
            text=f"{fighter.name}: урон от жара {burn:.1f}.")
        if fighter.hp <= 0:
            add("down", fighter, text=f"{fighter.name}: нокаут от жара.")


def _fighter_view(fighter: Fighter) -> dict:
    definition = fighter.definition
    return {
        "id": fighter.fighter_id,
        "name": fighter.name,
        "schoolId": fighter.school_id,
        "school": definition.name,
        "resourceName": definition.resource_name,
        "maxHp": round(fighter.max_hp, 1),
        "hp": round(max(0.0, fighter.hp), 1),
        "maxBreath": round(fighter.max_breath, 1),
        "baseGuard": definition.guard,
        "guard": round(fighter.guard, 1),
        "loadout": list(fighter.loadout),
        "dealt": round(fighter.dealt, 1),
        "taken": round(fighter.taken, 1),
    }


def validate_record(record: dict) -> tuple[str, ...]:
    """Return stable contract errors without changing or replaying a fight."""
    errors: list[str] = []
    for key in RECORD_FIELDS:
        if key not in record:
            errors.append(f"record.{key}: missing")
    if record.get("schemaVersion") != EVENT_SCHEMA_VERSION:
        errors.append("record.schemaVersion: unsupported")
    events = record.get("events")
    if not isinstance(events, list):
        return tuple(errors + ["record.events: expected list"])
    for index, event in enumerate(events):
        if not isinstance(event, dict):
            errors.append(f"events[{index}]: expected object")
            continue
        for key in EVENT_SNAPSHOT_FIELDS:
            if key not in event:
                errors.append(f"events[{index}].{key}: missing")
        if event.get("sequence") != index:
            errors.append(f"events[{index}].sequence: expected {index}")
        if event.get("type") not in EVENT_TYPES:
            errors.append(f"events[{index}].type: unknown")
    if events and events[-1].get("type") != "finish":
        errors.append("record.events: finish must be last")
    return tuple(errors)
