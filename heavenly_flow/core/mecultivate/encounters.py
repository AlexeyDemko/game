"""Persistent encounter instances for the MeCultivate world.

Definitions are authored data.  Instances are the mutable history of one life:
they own their seed, cooldown and outcome receipt, while the combat resolver
continues to own every exchange of the actual fight.
"""

from __future__ import annotations

from dataclasses import dataclass, field


AVAILABLE = "available"
ACTIVE = "active"
COOLDOWN = "cooldown"
RESOLVED = "resolved"


@dataclass(frozen=True)
class EnemyProfile:
    definition_id: str
    name: str
    stage: int
    school_id: str
    stats: dict
    loadout: tuple[str, ...]
    resource: int
    appearance_id: str
    background_id: str
    public_type: str
    known: tuple[str, ...]
    unknown: str


@dataclass(frozen=True)
class EncounterDefinition:
    definition_id: str
    title: str
    description: str
    profile_id: str
    location_kind: str
    location_id: str
    repeatable: bool
    cooldown_days: int
    fight_days: int
    safe_training: bool = False


@dataclass
class EncounterInstance:
    instance_id: str
    definition_id: str
    location_id: str
    world_generation: int
    status: str
    offered_day: float
    next_available_day: float
    reward_claimed: bool
    seed: str
    combats: int = 0
    result_id: str = ""


@dataclass
class EncounterLedger:
    instances: dict[str, EncounterInstance] = field(default_factory=dict)
    serial: int = 0
    active_id: str = ""
    outcome_receipts: set[str] = field(default_factory=set)
    combat_count: int = 0

    def active(self) -> EncounterInstance | None:
        return self.instances.get(self.active_id)

    def latest(self, definition_id: str, location_id: str = "") -> EncounterInstance | None:
        rows = [row for row in self.instances.values()
                if row.definition_id == definition_id
                and (not location_id or row.location_id == location_id)]
        return max(rows, key=lambda row: (row.offered_day, row.instance_id)) if rows else None

    def availability(self, definition_id: str, location_id: str, day: float) -> tuple[bool, float]:
        definition = encounter(definition_id)
        if definition is None:
            return False, 0.0
        previous = self.latest(definition_id, location_id)
        if previous is None:
            return True, 0.0
        if previous.status == ACTIVE:
            return False, previous.next_available_day
        if not definition.repeatable:
            return False, previous.next_available_day
        return day >= previous.next_available_day, previous.next_available_day

    def open(self, definition_id: str, location_id: str, day: float,
             seed: str) -> EncounterInstance | None:
        available, _ = self.availability(definition_id, location_id, day)
        if not available:
            return None
        self.serial += 1
        instance_id = f"encounter:{definition_id}:{self.serial}"
        row = EncounterInstance(
            instance_id, definition_id, location_id, 1, ACTIVE,
            float(day), 0.0, False, str(seed))
        self.instances[instance_id] = row
        self.active_id = instance_id
        return row

    def mark_fought(self, result_id: str) -> bool:
        row = self.active()
        if row is None or row.combats:
            return False
        row.combats = 1
        row.result_id = str(result_id)
        self.combat_count += 1
        return True

    def claim_outcome(self, day: float) -> bool:
        row = self.active()
        if row is None:
            return False
        receipt = f"{row.instance_id}:outcome"
        if receipt in self.outcome_receipts:
            return False
        self.outcome_receipts.add(receipt)
        definition = encounter(row.definition_id)
        if definition is not None and definition.repeatable:
            row.status = COOLDOWN
            row.next_available_day = float(day) + definition.cooldown_days
        else:
            row.status = RESOLVED
            row.next_available_day = float(day)
        return True

    def close_active(self) -> None:
        self.active_id = ""


PROFILES: tuple[EnemyProfile, ...] = (
    EnemyProfile(
        "defender", "Разбойники северной дороги", 1, "body",
        {"hp": 90, "qi": 0, "attack": 22, "defense": 8, "speed": 14,
         "crit_chance": 0.08, "crit_damage": 1.6},
        ("bandit_road_press", "iron_palm"), 0, "shadow", "bamboo",
        "дорожный заслон",
        ("Удерживают узкое место и давят короткими атаками.",
         "Победа, прорыв и отход дают разные последствия."),
        "Точный запас дыхания и предел стойкости неизвестны.",
    ),
    EnemyProfile(
        "fast_rival", "Странствующий ученик", 1, "qi",
        {"hp": 68, "attack": 10, "defense": 3, "speed": 18},
        ("dodge", "jade_needle"), 0, "stranger", "courtyard",
        "учебный соперник",
        ("Быстро уходит с линии удара.",
         "Поединок учебный: тело и припасы после него не теряются."),
        "Порядок его приёмов станет понятен только в бою.",
    ),
    EnemyProfile(
        "spirit_beast", "Каменная рысь", 2, "blood",
        {"hp": 112, "attack": 24, "defense": 7, "speed": 12},
        ("boiling_step", "red_claw"), 18, "beast", "gorge",
        "духовный зверь",
        ("Рывок ломает защиту перед следующим ударом.",
         "Зверь опаснее обычного дорожного противника."),
        "Сколько жара удерживает зверь, с расстояния не определить.",
    ),
)

ENCOUNTERS: tuple[EncounterDefinition, ...] = (
    EncounterDefinition(
        "road_bandits", "Засада на северной дороге",
        "Дорогу перекрыли трое вооружённых людей. Они заранее выбрали узкий участок.",
        "defender", "map", "north_road", False, 0, 3),
    EncounterDefinition(
        "training_duel", "Учебный поединок",
        "Местный ученик согласен проверить твою связку без настоящей расправы.",
        "fast_rival", "settlement", "", True, 7, 1, safe_training=True),
    EncounterDefinition(
        "gorge_beast", "След каменной рыси",
        "На камне остались глубокие следы духовного зверя.",
        "spirit_beast", "world", "", True, 45, 2),
)

_PROFILE_BY_ID = {row.definition_id: row for row in PROFILES}
_ENCOUNTER_BY_ID = {row.definition_id: row for row in ENCOUNTERS}


def profile(definition_id: str) -> EnemyProfile | None:
    return _PROFILE_BY_ID.get(definition_id)


def encounter(definition_id: str) -> EncounterDefinition | None:
    return _ENCOUNTER_BY_ID.get(definition_id)


def validate() -> tuple[str, ...]:
    problems: list[str] = []
    for row in ENCOUNTERS:
        if row.profile_id not in _PROFILE_BY_ID:
            problems.append(f"{row.definition_id}: неизвестный профиль {row.profile_id}")
        if row.repeatable and row.cooldown_days <= 0:
            problems.append(f"{row.definition_id}: повторяемой встрече нужен откат")
    for row in PROFILES:
        if not row.loadout:
            problems.append(f"{row.definition_id}: пустая связка противника")
    return tuple(problems)
