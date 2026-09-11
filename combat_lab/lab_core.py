"""Стенд боя MeCultivate: сборка бойца, один бой и серия боёв.

Модуль не импортирует Qt и ничего не меняет в игре. Он собирает настоящий
`BuildRuntime`, настоящие характеристики героя и вызывает тот же
`core.mecultivate.combat.resolve_bandit_fight`, что и заход. Стенд проверяет
боевую систему, а не её копию: расхождение между лабораторией и игрой было бы
хуже, чем отсутствие лаборатории.
"""

from __future__ import annotations

import sys
from dataclasses import dataclass, field
from pathlib import Path

GAME_ROOT = Path(__file__).resolve().parents[1] / "heavenly_flow"
if str(GAME_ROOT) not in sys.path:
    sys.path.insert(0, str(GAME_ROOT))

from core.mecultivate import combat as combat_adapter  # noqa: E402
from core.mecultivate import prototype_content as content  # noqa: E402
from core.mecultivate import prototype_rules as rules  # noqa: E402
from core.mecultivate.cultivation import BuildRuntime  # noqa: E402
from core.mecultivate.definitions import techniques as technique_defs  # noqa: E402
from core.mecultivate.definitions import vessels as vessel_defs  # noqa: E402

# Даньтянь закрыт Пустым морем Ци, поэтому у каждого основания свой изъян.
FLAW_FOR_VESSEL = {
    "dantian": "devouring_blood",
    "bones": "empty_qi_sea",
    "blood": "devouring_blood",
}

VESSEL_RESOURCE_HINT = {
    "dantian": "Ци в даньтяне",
    "bones": "закалка костей",
    "blood": "жар крови",
}

ENEMY_PRESETS = {
    "road_bandits": {
        "name": content.BANDIT_NAME,
        "stage": content.BANDIT_STAGE,
        "path": content.BANDIT_PATH,
        "stats": dict(content.BANDIT_STATS),
        "note": "Канон засады на северной дороге.",
    },
    "lone_scout": {
        "name": "Одинокий дозорный",
        "stage": 1,
        "path": "body",
        "stats": {"hp": 60, "qi": 0, "attack": 17, "defense": 5, "speed": 18,
                  "crit_chance": 0.10, "crit_damage": 1.5},
        "note": "Быстрый и хрупкий: проверяет стойку «осторожно».",
    },
    "stone_bruiser": {
        "name": "Каменотёс с клином",
        "stage": 1,
        "path": "body",
        "stats": {"hp": 130, "qi": 0, "attack": 20, "defense": 14, "speed": 9,
                  "crit_chance": 0.05, "crit_damage": 1.8},
        "note": "Медленный мешок: проверяет, окупается ли натиск.",
    },
    "sect_disciple": {
        "name": "Ученик внешнего двора",
        "stage": 2,
        "path": "qi",
        "stats": {"hp": 95, "qi": 40, "attack": 26, "defense": 10, "speed": 16,
                  "crit_chance": 0.12, "crit_damage": 1.7},
        "note": "Заведомо сильнее героя первой ступени.",
    },
}


@dataclass
class HeroSetup:
    """Всё, из чего собирается герой стенда. Ровно то, чем управляет игрок."""

    vessel_id: str = "bones"
    body: int = 70
    body_tempering: int = 0
    supplies: int = 40
    injured: bool = False
    stored: float = 0.0
    scars: int = 0
    technique_ids: tuple[str, ...] = ()
    flawed_ids: tuple[str, ...] = ()

    def flaw_id(self) -> str:
        return FLAW_FOR_VESSEL.get(self.vessel_id, "empty_qi_sea")


@dataclass
class EnemySetup:
    preset_id: str = "road_bandits"
    hp: int = 0
    attack: int = 0
    defense: int = 0
    speed: int = 0

    def resolve(self) -> dict:
        preset = ENEMY_PRESETS.get(self.preset_id, ENEMY_PRESETS["road_bandits"])
        stats = dict(preset["stats"])
        for key, value in (("hp", self.hp), ("attack", self.attack),
                           ("defense", self.defense), ("speed", self.speed)):
            if value:
                stats[key] = value
        return {"name": preset["name"], "stage": preset["stage"],
                "path": preset["path"], "stats": stats, "note": preset["note"]}


@dataclass
class Plan:
    stance_id: str = "balanced"
    objective_id: str = "defeat"
    technique_ids: tuple[str, ...] = ()


@dataclass
class BatchRow:
    result: str
    turns: int
    hero_hp: int
    hero_max_hp: int
    enemy_hp: int
    spent: float


@dataclass
class BatchSummary:
    runs: int = 0
    results: dict = field(default_factory=dict)
    turns: float = 0.0
    hero_share: float = 0.0
    enemy_share: float = 0.0
    spent: float = 0.0
    rows: list = field(default_factory=list)

    def as_dict(self) -> dict:
        return {
            "runs": self.runs,
            "results": dict(sorted(self.results.items())),
            "avgTurns": round(self.turns, 2),
            "avgHeroHpShare": round(self.hero_share, 3),
            "avgEnemyHpShare": round(self.enemy_share, 3),
            "avgSpent": round(self.spent, 2),
        }


def make_build(setup: HeroSetup) -> BuildRuntime:
    """Настоящий BuildRuntime, а не заглушка: техники и цикл работают как в игре."""
    build = BuildRuntime(flaw_id=setup.flaw_id())
    build.reveal_vessel(setup.vessel_id)
    verdict = build.choose_vessel(setup.vessel_id)
    if not verdict.ok:
        raise ValueError(f"основание {setup.vessel_id} недоступно: {verdict.reason_code}")
    for technique_id in setup.technique_ids:
        build.learn_technique(technique_id,
                              flawed=technique_id in setup.flawed_ids)
    if build.loop is not None:
        build.loop.stored = float(setup.stored)
        build.loop.scars = int(setup.scars)
    return build


def hero_stats(setup: HeroSetup, build: BuildRuntime) -> dict:
    # SB2 replaced the split legacy calculation with the same canonical
    # snapshot used by production preparation and resolution.  The Lab keeps
    # its historical body-tempering switch as the explicit compatibility bit.
    return rules.effective_combat_stats(
        build, 0, setup.body, setup.supplies, setup.injured,
        legacy_body_bonus=bool(setup.body_tempering))


def preparation(setup: HeroSetup) -> dict:
    """Карточка подготовки: то же, что видит игрок перед боем в игре."""
    build = make_build(setup)
    view = combat_adapter.preparation_view(build)
    view["heroStats"] = hero_stats(setup, build)
    view["vesselResource"] = VESSEL_RESOURCE_HINT.get(setup.vessel_id, "")
    view["stored"] = int(setup.stored)
    view["scars"] = int(setup.scars)
    return view


def fight(setup: HeroSetup, enemy: EnemySetup, plan: Plan, seed: str) -> dict:
    """Один бой. Один и тот же посев обязан давать один и тот же журнал."""
    build = make_build(setup)
    stats = hero_stats(setup, build)
    resolved = enemy.resolve()
    record, resolution, spent, note = combat_adapter.resolve_bandit_fight(
        seed=seed,
        build=build,
        hero_stats=stats,
        enemy_name=resolved["name"],
        enemy_stage=resolved["stage"],
        enemy_path=resolved["path"],
        enemy_stats=resolved["stats"],
        stance_id=plan.stance_id,
        objective_id=plan.objective_id,
        prepared_ids=tuple(plan.technique_ids),
    )
    record = dict(record)
    record["seed"] = seed
    record["enemyName"] = resolved["name"]
    record["enemyNote"] = resolved["note"]
    record["heroStats"] = stats
    record["enemyStats"] = resolved["stats"]
    record["spendNote"] = note
    record["escaped"] = resolution.hero_escaped
    return record


def batch(setup: HeroSetup, enemy: EnemySetup, plan: Plan, seed: str,
          runs: int = 40) -> BatchSummary:
    """Серия боёв на последовательных посевах: то, ради чего стенд и нужен."""
    summary = BatchSummary()
    for index in range(max(1, runs)):
        record = fight(setup, enemy, plan, f"{seed}-{index:03d}")
        row = BatchRow(record["result"], record["turns"], record["heroHp"],
                       record["heroMaxHp"], record["enemyHp"], record["spentResource"])
        summary.rows.append(row)
        summary.results[row.result] = summary.results.get(row.result, 0) + 1
        summary.turns += row.turns
        summary.hero_share += row.hero_hp / max(1, row.hero_max_hp)
        summary.enemy_share += row.enemy_hp / max(1, record["enemyMaxHp"])
        summary.spent += row.spent
    summary.runs = len(summary.rows)
    if summary.runs:
        summary.turns /= summary.runs
        summary.hero_share /= summary.runs
        summary.enemy_share /= summary.runs
        summary.spent /= summary.runs
    return summary


def known_techniques(vessel_id: str) -> list[dict]:
    """Техники этого основания — то, что вообще можно выучить к бою."""
    rows = []
    for definition in technique_defs.TECHNIQUES:
        if definition.vessel_id != vessel_id:
            continue
        combat = technique_defs.combat_technique(definition.definition_id)
        rows.append({
            "id": definition.definition_id,
            "name": definition.name,
            "rule": definition.rule,
            "price": definition.price,
            "combat": combat is not None,
            "role": combat.role if combat else "",
            "condition": combat.condition if combat else "вне боя",
        })
    return rows


def vessels() -> list[dict]:
    return [{"id": row.definition_id, "name": row.name,
             "production": row.production, "strength": row.strength,
             "price": row.price}
            for row in vessel_defs.VESSELS]


def enemies() -> list[dict]:
    return [{"id": key, "name": row["name"], "note": row["note"],
             "stage": row["stage"], "stats": dict(row["stats"])}
            for key, row in ENEMY_PRESETS.items()]


def stances() -> list[dict]:
    return [{"id": row.definition_id, "name": row.name,
             "description": row.description,
             "attack": row.attack_delta, "defense": row.defense_delta,
             "speed": row.speed_delta, "retreatBelow": row.retreat_below}
            for row in combat_adapter.STANCES]


def objectives() -> list[dict]:
    return [{"id": row.definition_id, "name": row.name,
             "description": row.description,
             "enemyYieldsBelow": row.enemy_yields_below,
             "supplies": row.supplies_on_success}
            for row in combat_adapter.OBJECTIVES]
