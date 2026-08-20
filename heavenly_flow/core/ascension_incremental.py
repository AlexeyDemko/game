"""A life-limited xianxia incremental game.

Only one activity advances at a time. A mortal life is deliberately too short
to master everything: practiced activities unlock one of three cultivation
paths, death turns the finished life into Dao, and the next life starts faster.

Content lives in :mod:`core.ascension`; this module is behaviour only. Every
requirement in the game — activities, discoveries, origins, breakthrough
variants — is evaluated by the single condition evaluator, so a locked bar can
always explain itself and a secret can never become an unreproducible dice roll.
"""

from __future__ import annotations

import json
import math
import os
import time
from pathlib import Path
from typing import Callable, Iterable

from core.ascension import visuals
from core.ascension.activities import ACTIVITIES, CATEGORY_TITLES, ActivityDefinition
from core.ascension.balance import (
    ASCENSION_SCHEMA,
    BASE_LIFESPAN,
    MAX_ACTIVITY_LEVEL,
    MAX_CHRONICLE,
    OFFLINE_CAP_SECONDS,
    REBIRTH_SPEED_CAP,
    REBIRTH_SPEED_STEP,
    SECONDS_PER_YEAR,
    STARTING_AGE,
    lifespan_bonus,
    rank_bonus,
    xp_required,
)
from core.ascension.conditions import (
    All,
    AttributeAtLeast,
    Condition,
    ConditionReport,
    RealmAtLeast,
    ResourceAtLeast,
)
from core.ascension.discoveries import BONUS_LABELS, DISCOVERIES
from core.ascension.format import number, plural, years as format_years
from core.ascension.legacy import META_UPGRADES, upgrade_cost
from core.ascension.memories import MEMORIES, memory_by_id
from core.ascension.techniques import (
    BROKEN_TREATISE,
    MATRIX,
    COLUMN_TITLES,
    FAMILY_TECHNIQUE,
    HYBRID_DISCOVERY,
    HYBRID_ORDER,
    ART_COLUMNS,
    TECHNIQUES,
    matrix_cell,
    technique_by_id,
)
from core.ascension.origins import (
    ORIGINS,
    SUPPORT_ARTS,
    leading_support_art,
    origin_by_id,
    support_art_by_id,
)
from core.ascension.paths import (
    ADVANCED_MASTERY,
    PATH_MASTERY,
    PATH_REQUIREMENTS,
    PATHS,
    REALMS,
)
from core.ascension.texts import death_cause, voluntary_cause
from core.ascension.telemetry import (
    STATE_BLOCKED,
    STATE_DEAD,
    STATE_IDLE,
    STATE_PAUSED,
    STATE_RUNNING,
    NullTelemetry,
)
from core.ascension.resources import (
    ATTRIBUTE_DISPLAY,
    ATTRIBUTE_IDS,
    LABELS,
    RESOURCE_DISPLAY,
    RESOURCE_IDS,
    glyph,
    shortage_hint,
)

__all__ = [
    "ACTIVITIES", "ASCENSION_SCHEMA", "BASE_LIFESPAN", "META_UPGRADES", "PATHS",
    "REALMS", "SECONDS_PER_YEAR", "STARTING_AGE", "ActivityDefinition",
    "AscensionIncrementalState",
]

# Activity presentation states. "blocked" is not an error and not a hidden
# lock: the bar is selected and simply cannot pay for its next cycle.
STATUS_HIDDEN = "hidden"
STATUS_RUMORED = "rumored"
STATUS_LOCKED = "locked"
STATUS_AVAILABLE = "available"
STATUS_BLOCKED = "blocked"

CELLS_BY_ID = {cell.definition_id: cell for cell in MATRIX.values()}

# Aids for a major breakthrough. At most two, and each one is a real trade.
BREAKTHROUGH_AIDS = (
    {"id": "pill", "name": "Пилюля подготовки", "cost": {"pills": 1},
     "effect": "Все требования прорыва −18%.",
     "price": "Достижение перестаёт считаться сделанным без пилюль."},
    {"id": "talisman", "name": "Талисман прорыва", "cost": {"talismans": 1},
     "effect": "Снимает целиком одно — самое неподъёмное — требование.",
     "price": "Талисман сгорает, а достижение теряет чистоту в летописи."},
    {"id": "formation", "name": "Малая формация", "cost": {"spirit_stones": 2},
     "effect": "Качество результата на ступень выше.",
     "price": "Два духовных камня, которых всегда не хватает."},
    {"id": "blood", "name": "Звериная кровь", "cost": {"beast_blood": 3},
     "effect": "Качество результата на ступень выше.",
     "price": "Ядро выйдет на ступень грязнее: кровь не смывается."},
)
AIDS_BY_ID = {row["id"]: row for row in BREAKTHROUGH_AIDS}
MAX_AIDS = 2


class AscensionIncrementalState:
    def __init__(self, save_path: Path, *, activities: Iterable[ActivityDefinition] = ACTIVITIES,
                 discoveries=DISCOVERIES, clock: Callable[[], float] = time.time,
                 offline_cap_seconds: float = OFFLINE_CAP_SECONDS,
                 seconds_per_year: float = SECONDS_PER_YEAR, telemetry=None) -> None:
        self.save_path = Path(save_path)
        self.activities = tuple(activities)
        self.activity_by_id = {row.definition_id: row for row in self.activities}
        if len(self.activity_by_id) != len(self.activities):
            raise ValueError("Activity identifiers must be unique.")
        self.discoveries = tuple(discoveries)
        self.discovery_by_id = {row.definition_id: row for row in self.discoveries}
        self.clock = clock
        self.offline_cap_seconds = max(0.0, float(offline_cap_seconds))
        self.seconds_per_year = max(.01, float(seconds_per_year))
        self.load_warning = ""
        self.migrated_from_schema = 0
        # Pause is a session control, never persisted: a save that remembers it
        # would silently freeze a returning player's life.
        self.paused = False
        # Off by default: the model must stay a pure object for tests and for
        # the sect layer, which will run many of these at once.
        self.telemetry = telemetry or NullTelemetry()
        self._blocked_now = False
        # Closed-time catch-up runs once at load; doctrines that reward absence
        # are the only place this flag matters.
        self._offline_catchup = False
        self._unlock_cache: dict[str, Condition] = {}
        self.data = self._fresh(self.clock())
        self._load()
        self.last_offline_seconds = min(self.offline_cap_seconds, max(0.0, self.clock() - float(self.data.get("lastUpdatedUtc", self.clock()))))
        self._offline_catchup = True
        # Догон закрытого времени раньше проходил молча: события уходили в
        # никуда, потому что окна ещё нет. Игрок возвращался к постаревшему на
        # двадцать лет герою — или к экрану смерти — без единого слова о том,
        # что произошло. Снимок до и после даёт этот рассказ.
        before = self._snapshot()
        events = self.advance_to(self.clock(), cap_elapsed=True)
        self.offline_report = self._offline_report(before, events)
        self._offline_catchup = False
        self.save()

    def _snapshot(self) -> dict:
        return {
            "age": self.age_years(),
            "realm": self.realm_index(),
            "sublevel": self.sublevel(),
            "attributes": dict(self.data["attributes"]),
            "resources": dict(self.data["resources"]),
        }

    def _offline_report(self, before: dict, events: list[dict]) -> dict:
        seconds = float(self.last_offline_seconds)
        if seconds < 60:
            return {}
        grown = []
        for key, label in (("body", "Тело"), ("qi", "Ци"), ("insight", "Постижение"), ("spirit", "Дух")):
            delta = float(self.data["attributes"].get(key, 0.0)) - float(before["attributes"].get(key, 0.0))
            if delta > 0:
                grown.append(f"{label} +{number(delta)}")
        earned = []
        for key in ("copper", "herbs", "spirit_stones", "fragments"):
            delta = float(self.data["resources"].get(key, 0.0)) - float(before["resources"].get(key, 0.0))
            if delta > 0:
                earned.append(f"{LABELS.get(key, key)} +{number(delta)}")
        titles = [row["title"] for row in events if row["type"] in ("discovery", "origin")]
        years = self.age_years() - float(before["age"])
        return {
            "seconds": seconds,
            "hoursText": self._closed_time_text(seconds),
            "yearsText": f"{format_years(years)} {plural(int(round(years)), 'год', 'года', 'лет')}",
            "grown": grown,
            "earned": earned,
            "discoveries": titles,
            "realmChanged": self.realm_index() != int(before["realm"]) or self.sublevel() != int(before["sublevel"]),
            "realmText": f"{REALMS[self.realm_index()][0]} · {self.sublevel()}",
            "died": bool(self.data.get("dead")),
            "deathCause": str(self.data.get("deathCause", "")),
            "blocked": bool(self._missing_costs(self.activity_by_id.get(str(self.data.get("activeActivityId", ""))))
                            if self.data.get("activeActivityId") else False),
        }

    @staticmethod
    def _closed_time_text(seconds: float) -> str:
        hours, rest = divmod(int(seconds), 3600)
        minutes = rest // 60
        if hours and minutes:
            return f"{hours} ч {minutes} мин"
        if hours:
            return f"{hours} {plural(hours, 'час', 'часа', 'часов')}"
        return f"{minutes} {plural(minutes, 'минута', 'минуты', 'минут')}"

    # ------------------------------------------------------------------ state

    def _fresh(self, now: float) -> dict:
        return {
            "schemaVersion": ASCENSION_SCHEMA, "lastUpdatedUtc": float(now),
            "activeActivityId": "", "activeProgressSeconds": 0.0,
            "realmIndex": 0, "sublevel": 1, "pathId": "", "pendingPathId": "",
            "resources": {key: 0.0 for key in RESOURCE_IDS},
            "attributes": {key: 0.0 for key in ATTRIBUTE_IDS},
            "activities": {row.definition_id: {"level": 0, "xp": 0.0, "cycles": 0} for row in self.activities},
            "ageElapsedSeconds": 0.0, "dead": False, "deathCause": "", "warningsSeen": [],
            "attainments": {}, "daoPoints": 0, "totalDaoEarned": 0, "rebirths": 0,
            "metaUpgrades": {row["id"]: 0 for row in META_UPGRADES},
            "chronicle": [], "knownMilestones": [], "discoveredPaths": [],
            "lifetimeSeconds": 0.0, "allTimeSeconds": 0.0,
            # schema 3
            "originId": "", "supportArtId": "", "techniqueId": "broken_treatise",
            "techniqueFragments": 0, "rumors": {}, "discoveries": {}, "codex": {},
            "preparedConsumables": {}, "rememberedKnowledge": [], "lifeFlags": {},
            "unlockedOrigins": ["pauper"], "nextOriginId": "pauper",
            "matrixCellId": "", "preparedAids": [], "nextMemories": [], "usedDevour": False,
            # Знание о судьбах переживает тело: увиденное однажды учение и
            # восстановленная однажды техника остаются на карте следующей жизни.
            "attainedCells": [], "attainedTechniques": [],
            # Звук — единственная настройка игрока, которая живёт в сохранении:
            # выключив его однажды, он не должен выключать его каждую жизнь.
            "soundEnabled": True,
        }

    def _load(self) -> None:
        if not self.save_path.exists():
            return
        try:
            payload = json.loads(self.save_path.read_text(encoding="utf-8"))
            schema = int(payload.get("schemaVersion", 0)) if isinstance(payload, dict) else 0
            if schema == 1:
                payload = self._migrate_v1(payload)
                self.migrated_from_schema = 1
            elif schema == 2:
                payload = self._migrate_v2(payload)
                self.migrated_from_schema = 2
            self._validate(payload)
            self.data = payload
        except (OSError, ValueError, TypeError, json.JSONDecodeError) as exc:
            self.load_warning = f"Сохранение Пути Вознесения не прочитано: {exc}"

    def _migrate_v1(self, payload: dict) -> dict:
        migrated = self._fresh(float(payload.get("lastUpdatedUtc", self.clock())))
        for key in ("activeActivityId", "activeProgressSeconds", "realmIndex", "sublevel", "resources", "attributes", "activities", "daoPoints", "totalDaoEarned", "rebirths", "metaUpgrades", "lifetimeSeconds", "allTimeSeconds"):
            if key in payload:
                migrated[key] = payload[key]
        migrated["schemaVersion"] = ASCENSION_SCHEMA
        migrated["ageElapsedSeconds"] = (int(migrated["realmIndex"]) * 4 + (int(migrated["sublevel"]) - 1) * .25) * self.seconds_per_year
        migrated["lastUpdatedUtc"] = float(payload.get("lastUpdatedUtc", self.clock()))
        return migrated

    def _migrate_v2(self, payload: dict) -> dict:
        """Schema 3 only adds fields; nothing from a played life is discarded."""
        migrated = dict(payload)
        defaults = self._fresh(float(payload.get("lastUpdatedUtc", self.clock())))
        for key in ("originId", "supportArtId", "techniqueId", "techniqueFragments", "rumors", "discoveries", "codex", "preparedConsumables", "rememberedKnowledge", "lifeFlags", "unlockedOrigins", "nextOriginId", "matrixCellId", "preparedAids", "nextMemories", "usedDevour", "attainedCells", "attainedTechniques", "soundEnabled"):
            migrated.setdefault(key, defaults[key])
        migrated["schemaVersion"] = ASCENSION_SCHEMA
        return migrated

    def _validate(self, payload: dict) -> None:
        if not isinstance(payload, dict) or int(payload.get("schemaVersion", 0)) != ASCENSION_SCHEMA:
            raise ValueError("unsupported schema")
        if not 0 <= int(payload.get("realmIndex", -1)) < len(REALMS) or not 1 <= int(payload.get("sublevel", 0)) <= 9:
            raise ValueError("invalid realm")
        if not isinstance(payload.get("resources"), dict) or not isinstance(payload.get("attributes"), dict) or not isinstance(payload.get("activities"), dict):
            raise ValueError("invalid resources")
        for definition in self.activities:
            payload["activities"].setdefault(definition.definition_id, {"level": 0, "xp": 0.0, "cycles": 0})
        for key in RESOURCE_IDS:
            payload["resources"].setdefault(key, 0.0)
        for key in ATTRIBUTE_IDS:
            payload["attributes"].setdefault(key, 0.0)
        payload.setdefault("metaUpgrades", {})
        for upgrade in META_UPGRADES:
            payload["metaUpgrades"].setdefault(upgrade["id"], 0)
        defaults = self._fresh(float(payload.get("lastUpdatedUtc", self.clock())))
        for key in ("pathId", "pendingPathId", "ageElapsedSeconds", "dead", "deathCause", "warningsSeen", "attainments", "daoPoints", "totalDaoEarned", "rebirths", "chronicle", "knownMilestones", "discoveredPaths", "lifetimeSeconds", "allTimeSeconds", "originId", "supportArtId", "techniqueId", "techniqueFragments", "rumors", "discoveries", "codex", "preparedConsumables", "rememberedKnowledge", "lifeFlags", "unlockedOrigins", "nextOriginId", "matrixCellId", "preparedAids", "nextMemories", "usedDevour", "attainedCells", "attainedTechniques", "soundEnabled"):
            payload.setdefault(key, defaults[key])
        if payload["pathId"] and payload["pathId"] not in PATHS:
            raise ValueError("invalid cultivation path")

    def save(self) -> None:
        self.save_path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.save_path.with_suffix(self.save_path.suffix + ".tmp")
        temporary.write_text(json.dumps(self.data, ensure_ascii=False, indent=2, sort_keys=True), encoding="utf-8")
        os.replace(temporary, self.save_path)

    # ------------------------------------------------- evaluation context API

    def realm_index(self) -> int:
        return int(self.data["realmIndex"])

    def sublevel(self) -> int:
        return int(self.data["sublevel"])

    def activity_level(self, activity_id: str) -> int:
        state = self.data["activities"].get(activity_id)
        return int(state["level"]) if state else 0

    def activity_cycles(self, activity_id: str) -> int:
        state = self.data["activities"].get(activity_id)
        return int(state.get("cycles", 0)) if state else 0

    def attribute(self, key: str) -> float:
        return float(self.data["attributes"].get(key, 0.0))

    def resource(self, key: str) -> float:
        return float(self.data["resources"].get(key, 0.0))

    def has_discovery(self, discovery_id: str) -> bool:
        return bool(self.data.get("discoveries", {}).get(discovery_id))

    def has_rumor(self, discovery_id: str) -> bool:
        return bool(self.data.get("rumors", {}).get(discovery_id)) or self.has_discovery(discovery_id)

    def attainment_quality(self, kind: str) -> int:
        return int(self.data.get("attainments", {}).get(kind, {}).get("quality", 0))

    def previous_life(self, key: str) -> bool:
        return key in set(self.data.get("knownMilestones", []))

    def origin_id(self) -> str:
        return str(self.data.get("originId", ""))

    def support_art_id(self) -> str:
        return str(self.data.get("supportArtId", ""))

    def age(self) -> float:
        return self.age_years()

    def life_flag(self, key: str) -> bool:
        return bool(self.data.get("lifeFlags", {}).get(key))

    def label(self, key: str) -> str:
        if key.startswith("realm:"):
            return REALMS[int(key.split(":", 1)[1])][0]
        if key in self.activity_by_id:
            return self.activity_by_id[key].name
        if key in self.discovery_by_id:
            return self.discovery_by_id[key].name
        return LABELS.get(key, key)

    # ------------------------------------------------------------ derivations

    @staticmethod
    def xp_required(level: int) -> float:
        return xp_required(level)

    @staticmethod
    def _rank_bonus(rank: int, amount: float) -> float:
        return rank_bonus(rank, amount)

    def _level(self, activity_id: str) -> int:
        return self.activity_level(activity_id)

    def age_years(self) -> float:
        return STARTING_AGE + float(self.data.get("ageElapsedSeconds", 0.0)) / self.seconds_per_year

    def lifespan_years(self) -> float:
        legacy = int(self.data["metaUpgrades"].get("borrowed_years", 0)) * 5
        doctrine = self._bonus("lifespan")
        return max(20.0, BASE_LIFESPAN + REALMS[self.realm_index()][3]
                   + lifespan_bonus(self.data.get("pathId", "")) + legacy + doctrine)

    def years_remaining(self) -> float:
        return max(0.0, self.lifespan_years() - self.age_years())

    def _activity_state(self, activity_id: str) -> dict:
        return self.data["activities"][activity_id]

    def _discovery_bonus(self, key: str) -> float:
        total = 0.0
        for definition in self.discoveries:
            if self.has_discovery(definition.definition_id):
                total += float(definition.bonuses.get(key, 0.0))
        return total

    def _origin_modifier(self, key: str) -> float:
        origin = origin_by_id().get(str(self.data.get("originId", "")))
        return float(origin.modifiers.get(key, 0.0)) if origin else 0.0

    def _bonus(self, key: str) -> float:
        """Everything that bends a number this life: clues, birth, technique, doctrine."""
        return (self._discovery_bonus(key) + self._origin_modifier(key)
                + self._technique_modifier(key) + self._cell_modifier(key))

    def technique(self):
        return technique_by_id().get(str(self.data.get("techniqueId", "")), BROKEN_TREATISE)

    def cell(self):
        """The Path × Craft cell this life has landed in, if it has one yet."""
        stored = str(self.data.get("matrixCellId", ""))
        if stored:
            # Once a Foundation is formed the cell is fixed: later craft levels
            # change what the *next* life can become, never this one.
            fixed = CELLS_BY_ID.get(stored)
            if fixed:
                return fixed
        path_id = self.data.get("pathId") or self.data.get("pendingPathId")
        return matrix_cell(path_id, self.support_art()[0]) if path_id else None

    def _cell_modifier(self, key: str) -> float:
        cell = self.cell()
        if not cell or not self.data.get("matrixCellId"):
            return 0.0
        return float(cell.modifiers.get(key, 0.0))

    def _technique_modifier(self, key: str) -> float:
        return float(self.technique().modifiers.get(key, 0.0))

    def support_art(self) -> tuple[str, int]:
        levels = {row.definition_id: self.activity_level(row.definition_id) for row in self.activities}
        return leading_support_art(levels)

    # --------------------------------------------------------- unlock reports

    def _unlock_condition(self, definition: ActivityDefinition) -> Condition:
        cached = self._unlock_cache.get(definition.definition_id)
        if cached is not None:
            return cached
        children: list[Condition] = []
        if definition.unlock_realm:
            children.append(RealmAtLeast(definition.unlock_realm))
        for key, value in definition.requirements.items():
            children.append(AttributeAtLeast(key, value) if key in ATTRIBUTE_IDS else ResourceAtLeast(key, value))
        if definition.condition is not None:
            children.append(definition.condition)
        built = All(*children)
        self._unlock_cache[definition.definition_id] = built
        return built

    def _unlock_report(self, definition: ActivityDefinition) -> ConditionReport:
        return self._unlock_condition(definition).report(self)

    def _path_gate_open(self, definition: ActivityDefinition) -> bool:
        return not definition.paths or self.data.get("pathId") in definition.paths

    def _foreseeable(self, definition: ActivityDefinition) -> bool:
        """Should a still-locked bar be visible at all?

        A wall of fifty grey cards is worse than a short list that grows. A door
        appears only once the player has touched what stands in front of it: the
        activity it follows from, or the rumour that hints at it. Realm and
        attribute gates stay visible, because those are goals, not secrets.
        """
        if definition.condition is None:
            return True
        for referenced in definition.condition.referenced_ids():
            if referenced in self.activity_by_id:
                if self.activity_cycles(referenced) <= 0:
                    return False
            elif referenced in self.discovery_by_id:
                if not self.has_rumor(referenced):
                    return False
        return True

    def _missing_costs(self, definition: ActivityDefinition) -> list[dict]:
        pool = {**self.data["resources"], **self.data["attributes"]}
        rows = []
        for key, amount in definition.costs.items():
            have = float(pool.get(key, 0.0))
            if have + 1e-9 < amount:
                rows.append({
                    "id": key, "name": LABELS.get(key, key),
                    "need": float(amount), "have": have,
                    "hint": shortage_hint(self.activities, key),
                })
        return rows

    def activity_status(self, definition: ActivityDefinition) -> dict:
        """Full presentation contract for one bar."""
        active = str(self.data.get("activeActivityId", "")) == definition.definition_id
        if self.data.get("dead"):
            return {"status": STATUS_LOCKED, "unlockText": "жизнь завершена", "unlockParts": [], "missingCosts": [], "blockedText": "", "resourceSources": []}
        if not self._path_gate_open(definition):
            # Practices of a path never taken this life are not a locked door in
            # front of the player — they simply are not part of this life.
            return {"status": STATUS_HIDDEN, "unlockText": "", "unlockParts": [], "missingCosts": [], "blockedText": "", "resourceSources": []}
        # A bar behind a clue does not exist until the rumour lands, and shows
        # only its silhouette until the clue is understood.
        if definition.revealed_by and not self.has_rumor(definition.revealed_by):
            return {"status": STATUS_HIDDEN, "unlockText": "", "unlockParts": [], "missingCosts": [], "blockedText": "", "resourceSources": []}
        if definition.revealed_by and not self.has_discovery(definition.revealed_by):
            return {
                "status": STATUS_RUMORED, "unlockText": definition.rumor,
                "unlockParts": [], "missingCosts": [], "blockedText": "", "resourceSources": [],
            }
        report = self._unlock_report(definition)
        if not report.satisfied:
            if not self._foreseeable(definition):
                return {"status": STATUS_HIDDEN, "unlockText": "", "unlockParts": [], "missingCosts": [], "blockedText": "", "resourceSources": []}
            return {
                "status": STATUS_LOCKED, "unlockText": report.text(),
                "unlockParts": [part.as_dict() for part in report.parts],
                "missingCosts": [], "blockedText": "", "resourceSources": [],
            }
        missing = self._missing_costs(definition)
        if missing and active:
            names = ", ".join(f"{number(row['need'])} {row['name']}" for row in missing)
            return {
                "status": STATUS_BLOCKED, "unlockText": "", "unlockParts": [],
                "missingCosts": missing, "blockedText": f"НЕ ХВАТАЕТ: {names}",
                "resourceSources": [row["hint"] for row in missing],
            }
        return {
            "status": STATUS_AVAILABLE, "unlockText": "", "unlockParts": [],
            "missingCosts": missing, "blockedText": "",
            "resourceSources": [row["hint"] for row in missing],
        }

    def _is_unlocked(self, definition: ActivityDefinition) -> bool:
        return self.activity_status(definition)["status"] in (STATUS_AVAILABLE, STATUS_BLOCKED)

    def _unlock_text(self, definition: ActivityDefinition) -> str:
        return self.activity_status(definition)["unlockText"]

    # --------------------------------------------------------- multipliers

    def cultivation_speed(self) -> float:
        upgrades = self.data["metaUpgrades"]
        return (1 + self._level("dawn_breath") * .018 + self._level("meridian_cycle") * .022
                + rank_bonus(int(upgrades.get("meridian_memory", 0)), .12)
                + self._bonus("cultivation_speed"))

    def livelihood_yield(self) -> float:
        upgrades = self.data["metaUpgrades"]
        return (1 + self._level("carry_water") * .01 + self._level("trade_herbs") * .018
                + rank_bonus(int(upgrades.get("artisan_memory", 0)), .14)
                + self._bonus("livelihood_yield"))

    def activity_xp_multiplier(self) -> float:
        return 1 + self._level("five_phase_contemplation") * .009 + rank_bonus(int(self.data["metaUpgrades"].get("patient_soul", 0)), .12)

    def activity_speed(self, definition: ActivityDefinition) -> float:
        # Repeated mortal beginnings should become visibly shorter, but the
        # universal acceleration stops growing after six lives. Further depth
        # comes from chosen, capped Dao legacies rather than an infinite scalar.
        result = 1 + min(REBIRTH_SPEED_CAP, int(self.data["rebirths"])) * REBIRTH_SPEED_STEP
        if definition.category != "livelihood":
            result *= self.cultivation_speed()
        path = self.data.get("pathId")
        body_keys = definition.category == "body_path" or definition.definition_id in ("horse_stance", "caravan_guard", "deep_dive", "bone_washing")
        # Stretching is worth almost no Body of its own; its whole point is that
        # every other body practice stops fighting the practitioner.
        if body_keys:
            # 1.2% за уровень означали, что растяжка не окупается никогда: за
            # время, которое она отнимает у стойки, она возвращает вдвое
            # меньше Тела, чем стоила. Обмен обязан сходиться внутри одной жизни.
            result *= 1 + self._level("tendon_pulling") * .10
        result *= 1 + self._bonus("activity_speed")
        if definition.definition_id in ("seal_reading", "array_stakes", "draw_talismans"):
            result *= 1 + rank_bonus(int(self.data["metaUpgrades"].get("seal_tongue", 0)), .12)
        if definition.definition_id in ("gather_herbs", "carry_water", "reed_meridian_breathing"):
            result *= 1 + rank_bonus(int(self.data["metaUpgrades"].get("hollow_stem", 0)), .10)
        if self._offline_catchup:
            result *= 1 + self._bonus("offline_power")
        soul_keys = definition.category == "soul_path" or definition.definition_id in ("copy_scriptures", "five_phase_contemplation")
        qi_keys = definition.category == "qi_path" or definition.definition_id in ("dawn_breath", "meridian_cycle")
        if path == "adamant_body":
            result *= 1.32 if body_keys else .86 if soul_keys else 1
        elif path == "jade_current" and qi_keys:
            result *= 1.25
        elif path == "silent_mirror":
            result *= 1.30 if soul_keys else .82 if body_keys else 1
        return max(.05, result)

    def _yield_multiplier(self, definition: ActivityDefinition, key: str) -> float:
        result = self.livelihood_yield() if definition.category == "livelihood" else 1.0
        upgrades = self.data["metaUpgrades"]
        if key == "body":
            result *= 1 + rank_bonus(int(upgrades.get("body_memory", 0)), .15) + self._bonus("body_gain")
        if key == "qi":
            result *= 1 + rank_bonus(int(upgrades.get("qi_memory", 0)), .15) + self._bonus("qi_gain")
            # The shadow at the grave is exactly the Yin penalty being paid off.
            if definition.category == "craft" and definition.definition_id in ("grave_lamp", "listen_silence", "bone_washing"):
                result *= 1 + rank_bonus(int(upgrades.get("grave_shadow", 0)), .10)
        if key == "spirit" and definition.definition_id in ("grave_lamp", "listen_silence", "bone_washing", "read_names"):
            result *= 1 + rank_bonus(int(upgrades.get("grave_shadow", 0)), .12)
        if key in ("insight", "spirit"):
            result *= 1 + rank_bonus(int(upgrades.get("spirit_memory", 0)), .15) + self._bonus(f"{key}_gain")
        if key == "herbs":
            result *= 1 + self._bonus("herbs_yield")
        if key == "copper":
            result *= 1 + self._bonus("copper_yield")
        return max(.05, result)

    # -------------------------------------------------------------- controls

    def sound_enabled(self) -> bool:
        return bool(self.data.get("soundEnabled", True))

    def toggle_sound(self) -> tuple[bool, str]:
        self.data["soundEnabled"] = not self.sound_enabled()
        self.save()
        return True, "Звук включён." if self.sound_enabled() else "Звук выключен."

    def set_paused(self, value: bool) -> tuple[bool, str]:
        """Freeze age and the active bar without touching progress."""
        self.advance_to()
        self.paused = bool(value)
        self.data["lastUpdatedUtc"] = float(self.clock())
        self.save()
        return True, "Время остановлено." if self.paused else "Время снова течёт."

    def select_activity(self, activity_id: str) -> tuple[bool, str]:
        self.advance_to()
        definition = self.activity_by_id.get(str(activity_id))
        if not definition:
            return False, "Неизвестное занятие."
        status = self.activity_status(definition)
        if status["status"] in (STATUS_HIDDEN, STATUS_RUMORED, STATUS_LOCKED):
            return False, f"Ещё не открыто: {status['unlockText'] or 'условия не выполнены'}."
        if self.data["activeActivityId"] == definition.definition_id:
            return True, f"Занятие не меняется: {definition.name}."
        self.data["activeActivityId"] = definition.definition_id
        self.data["activeProgressSeconds"] = 0.0
        self.data["lastUpdatedUtc"] = float(self.clock())
        self.telemetry.event("activity", id=definition.definition_id, age=round(self.age_years(), 1))
        self.save()
        return True, f"Выбрано: {definition.name}. Остальные полосы остановлены."

    # ----------------------------------------------------------------- ticks

    def _resolve_cycle(self, definition: ActivityDefinition, events: list[dict]) -> None:
        for key, amount in definition.costs.items():
            target = self.data["resources"] if key in self.data["resources"] else self.data["attributes"]
            target[key] = max(0.0, float(target.get(key, 0.0)) - amount)
        for key, amount in definition.gains.items():
            target = self.data["resources"] if key in self.data["resources"] else self.data["attributes"]
            target[key] = float(target.get(key, 0.0)) + amount * self._yield_multiplier(definition, key)
        if definition.sets_flag:
            self.data.setdefault("lifeFlags", {})[definition.sets_flag] = True
        state = self._activity_state(definition.definition_id)
        state["cycles"] = int(state.get("cycles", 0)) + 1
        if int(state["level"]) >= MAX_ACTIVITY_LEVEL:
            state["xp"] = 0.0
            return
        state["xp"] = float(state.get("xp", 0.0)) + self.activity_xp_multiplier()
        levels = 0
        while (state["xp"] + 1e-9 >= xp_required(int(state["level"]))
               and int(state["level"]) < MAX_ACTIVITY_LEVEL):
            state["xp"] -= xp_required(int(state["level"]))
            state["level"] = int(state["level"]) + 1
            levels += 1
        if int(state["level"]) >= MAX_ACTIVITY_LEVEL:
            state["xp"] = 0.0
        if levels:
            events.append({"type": "activity_level", "title": f"{definition.name} · уровень {state['level']}", "detail": definition.effect})

    def _refresh_discoveries(self, events: list[dict]) -> None:
        """Deterministic: the same life always yields the same clues."""
        rumors = self.data.setdefault("rumors", {})
        known = self.data.setdefault("discoveries", {})
        for definition in self.discoveries:
            key = definition.definition_id
            if known.get(key):
                continue
            if not rumors.get(key) and definition.rumor_condition.evaluate(self):
                rumors[key] = True
                events.append({"type": "rumor", "title": f"Слух · {definition.name}", "detail": definition.rumor_text})
            if definition.understood_condition.evaluate(self):
                known[key] = True
                rumors[key] = True
                bonus = "  ·  ".join(f"{BONUS_LABELS.get(row, row)} +{value * 100:.0f}%" for row, value in definition.bonuses.items())
                events.append({"type": "discovery", "title": f"Открытие · {definition.name}", "detail": definition.understood_text + (f"\n{bonus}" if bonus else "")})

    def _refresh_origins(self, events: list[dict]) -> None:
        """Origins are earned by living, never bought."""
        unlocked = self.data.setdefault("unlockedOrigins", ["pauper"])
        for definition in ORIGINS:
            if definition.definition_id in unlocked or definition.unlock is None:
                continue
            if definition.unlock.evaluate(self):
                unlocked.append(definition.definition_id)
                events.append({
                    "type": "origin",
                    "title": f"Открыто происхождение · {definition.name}",
                    "detail": f"{definition.benefit} {definition.price}",
                })

    def advance_to(self, now: float | None = None, *, cap_elapsed: bool = False) -> list[dict]:
        target = float(self.clock() if now is None else now)
        previous = float(self.data.get("lastUpdatedUtc", target))
        elapsed = max(0.0, target - previous)
        if cap_elapsed:
            elapsed = min(elapsed, self.offline_cap_seconds)
        self.data["lastUpdatedUtc"] = max(previous, target)
        if self.paused:
            # Paused time is consumed, not banked: closed time is counted from
            # the moment the window closed, never from the moment of pausing.
            self.telemetry.spend(elapsed, STATE_PAUSED)
            return []
        if elapsed <= 0 or self.data.get("dead"):
            if elapsed > 0:
                self.telemetry.spend(elapsed, STATE_DEAD)
            return []
        events: list[dict] = []
        active_id = str(self.data.get("activeActivityId", ""))
        definition = self.activity_by_id.get(active_id)
        # Some work burns years faster than the calendar does; diving is the
        # first example, and the cost has to be paid in age, not in a number.
        burn = definition.ageing if definition and self._is_unlocked(definition) else 1.0
        remaining_seconds = self.years_remaining() * self.seconds_per_year / max(.01, burn)
        applied = min(elapsed, remaining_seconds)
        self.data["ageElapsedSeconds"] = float(self.data.get("ageElapsedSeconds", 0.0)) + applied * burn
        self.data["lifetimeSeconds"] = float(self.data.get("lifetimeSeconds", 0.0)) + applied
        self.data["allTimeSeconds"] = float(self.data.get("allTimeSeconds", 0.0)) + applied
        if definition and self._is_unlocked(definition) and applied > 0:
            self.data["activeProgressSeconds"] = float(self.data["activeProgressSeconds"]) + applied * self.activity_speed(definition)
            cycles = int(self.data["activeProgressSeconds"] // definition.base_seconds)
            resolved = 0
            for _ in range(cycles):
                pool = {**self.data["resources"], **self.data["attributes"]}
                if any(float(pool.get(key, 0.0)) < amount for key, amount in definition.costs.items()):
                    break
                self._resolve_cycle(definition, events)
                resolved += 1
            self.data["activeProgressSeconds"] -= resolved * definition.base_seconds
            if resolved < cycles:
                # A blocked bar must not silently bank a full extra cycle.
                self.data["activeProgressSeconds"] = min(definition.base_seconds, float(self.data["activeProgressSeconds"]))
        self._refresh_discoveries(events)
        self._refresh_origins(events)
        self.data["supportArtId"] = self.support_art()[0]
        self._account(applied, definition)
        for row in events:
            if row["type"] in ("discovery", "rumor", "origin"):
                self.telemetry.event(row["type"], title=row["title"], age=round(self.age_years(), 1))
        remaining = self.years_remaining()
        for threshold in (10, 3, 1):
            marker = f"life:{threshold}"
            if remaining <= threshold and marker not in self.data["warningsSeen"] and remaining > 0:
                self.data["warningsSeen"].append(marker)
                events.append({"type": "age_warning", "title": "Нить жизни истончается", "detail": f"До предела жизни осталось около {threshold} "
                                       f"{plural(threshold, 'года', 'лет', 'лет')}."})
        if applied + 1e-8 >= remaining_seconds:
            self.data["dead"] = True
            self.data["deathCause"] = self._death_cause()
            self.data["activeActivityId"] = ""
            events.append({"type": "death", "title": "Жизнь завершена", "detail": self.data["deathCause"]})
            self.telemetry.event("death", age=round(self.age_years(), 1), realm=self.realm_index(),
                                 life=int(self.data["rebirths"]) + 1, cause=self.data["deathCause"])
        return events[-10:]

    def _death_cause(self) -> str:
        return death_cause(self.realm_index(), str(self.data.get("matrixCellId", "")),
                           str(self.data.get("techniqueId", "")), self.age_years(), self.lifespan_years())

    def _account(self, seconds: float, definition: ActivityDefinition | None) -> None:
        """Where the seconds actually went. The only honest source for balance."""
        if seconds <= 0:
            return
        if definition is None:
            self.telemetry.spend(seconds, STATE_IDLE)
            return
        blocked = bool(self._missing_costs(definition))
        if blocked != self._blocked_now:
            self._blocked_now = blocked
            self.telemetry.event("blocked_start" if blocked else "blocked_end",
                                 id=definition.definition_id, age=round(self.age_years(), 1))
        self.telemetry.spend(seconds, STATE_BLOCKED if blocked else STATE_RUNNING, definition.definition_id)

    # ------------------------------------------------------------- path/realm

    def path_options(self) -> list[dict]:
        pool = {**self.data["resources"], **self.data["attributes"]}
        labels = {"body": "Тело", "qi": "Ци", "insight": "Постижение", "spirit": "Дух", "horse_stance": "Стойка", "caravan_guard": "Караван", "dawn_breath": "Дыхание", "meridian_cycle": "Меридианы", "copy_scriptures": "Сутры", "five_phase_contemplation": "Пять фаз"}
        options = []
        for path_id, path in PATHS.items():
            rows = []
            for key, required in PATH_REQUIREMENTS[path_id].items():
                current = float(pool.get(key, self._level(key)))
                rows.append({"name": labels[key], "current": current, "required": required, "ready": current >= required})
            options.append({
                "id": path_id, "name": path["name"], "short": path["short"],
                "description": path["description"], "strength": path["strength"],
                "weakness": path["weakness"], "color": path["color"], "requirements": rows,
                "eligible": all(row["ready"] for row in rows),
                "selected": self.data.get("pendingPathId") == path_id,
                "discovered": path_id in self.data.get("discoveredPaths", []),
            })
        return options

    def select_path(self, path_id: str) -> tuple[bool, str]:
        self.advance_to()
        if self.data.get("pathId"):
            return False, "Путь этой жизни уже сформирован."
        option = next((row for row in self.path_options() if row["id"] == path_id), None)
        if not option or not option["eligible"]:
            return False, "Основа для этого пути ещё не подготовлена."
        self.data["pendingPathId"] = path_id
        self.telemetry.event("path", id=path_id, age=round(self.age_years(), 1))
        self.save()
        return True, f"Для прорыва выбран {PATHS[path_id]['name']}."

    def _path_quality(self, realm_index: int) -> int:
        path_id = self.data.get("pathId") or self.data.get("pendingPathId")
        levels = sum(self._level(row) for row in PATH_MASTERY.get(path_id, ()))
        if realm_index >= 2:
            levels += sum(self._level(row) for row in ADVANCED_MASTERY.get(path_id, ()))
        threshold = 28 if realm_index >= 4 else 20 if realm_index >= 3 else 12
        quality = 3 if levels >= threshold * 1.8 else 2 if levels >= threshold else 1
        # Aids and doctrine bend the result, but a technique's ceiling is a
        # ceiling: the Torn Treatise cannot produce a flawless anything.
        prepared = set(self.data.get("preparedAids", []))
        quality += sum(1 for row in ("formation", "blood") if row in prepared)
        cell = self.cell()
        if cell:
            if realm_index == 3:
                quality += int(cell.modifiers.get("core_quality", 0))
            if realm_index == 4:
                quality += int(cell.modifiers.get("soul_quality", 0))
        if realm_index == 3:
            quality += int(self._technique_modifier("core_quality"))
        if "blood" in prepared and realm_index >= 3:
            quality -= 1
        if self.life_flag("calm_first_breakthrough") and not self.data.get("attainments"):
            quality = max(quality, 2)
        return max(1, min(self.technique().quality_cap, quality))

    def _required_for_breakthrough(self) -> dict[str, float]:
        realm, sublevel = self.realm_index(), self.sublevel()
        step = sublevel if sublevel < 9 else 10
        if realm == 0:
            # Первые нужды — целые числа: «1.2 Ци» невозможно набрать ровно, а
            # цель в первые минуты обязана быть очевидной до последней единицы.
            return {"body": float(math.ceil(1.4 * step ** 1.25)),
                    "qi": float(math.ceil(1.2 * step ** 1.30)),
                    "insight": float(max(0, step - 6))}
        if realm == 1:
            return {"body": float(round(20 + step * 5)), "qi": float(round(25 + step * 9.5)),
                    "insight": float(round(4 + step * 2.1))}
        if realm == 2:
            base = {"body": 200 + step * 25, "qi": 420 + step * 65, "insight": 75 + step * 14, "spirit": 6 + step * 3}
            if sublevel == 9:
                base["spirit_stones"] = 18
        elif realm == 3:
            base = {"body": 420 + step * 55, "qi": 1100 + step * 230, "insight": 230 + step * 55, "spirit": 60 + step * 28}
            if sublevel == 9:
                base["spirit_stones"] = 45
        else:
            base = {"body": 900 + step * 110, "qi": 3800 + step * 550, "insight": 800 + step * 135, "spirit": 420 + step * 110}
        path = self.data.get("pathId")
        if path == "adamant_body":
            base["body"] *= 1.10; base["qi"] *= .20; base["insight"] *= .20; base["spirit"] *= .40
        elif path == "jade_current":
            base["body"] *= .25; base["qi"] *= 1.18; base["insight"] *= .45; base["spirit"] *= .55
            if "spirit_stones" in base:
                base["spirit_stones"] *= .82
        elif path == "silent_mirror":
            base["body"] *= .12; base["qi"] *= .25; base["insight"] *= 1.15; base["spirit"] *= 1.20
        return base

    def _attainment_name(self, kind: str, realm_index: int) -> str:
        path_id = self.data.get("pathId") or self.data.get("pendingPathId")
        quality = self._path_quality(realm_index)
        cell = self.cell()
        if cell:
            return cell.names(kind)[quality - 1]
        if path_id:
            return PATHS[path_id][kind][quality - 1]
        return REALMS[realm_index][0]

    # ---------------------------------------------------- breakthrough aids

    def aid_options(self) -> list[dict]:
        """Up to two aids, each of which is a real trade rather than a tax."""
        prepared = set(self.data.get("preparedAids", []))
        pool = {**self.data["resources"], **self.data["attributes"]}
        rows = []
        for definition in BREAKTHROUGH_AIDS:
            affordable = all(float(pool.get(key, 0.0)) >= amount for key, amount in definition["cost"].items())
            rows.append({
                **definition,
                "costText": "  ".join(f"{number(amount)} {LABELS.get(key, key)}" for key, amount in definition["cost"].items()),
                "selected": definition["id"] in prepared,
                "affordable": affordable,
                "enabled": affordable or definition["id"] in prepared,
            })
        return rows

    def toggle_aid(self, aid_id: str) -> tuple[bool, str]:
        self.advance_to()
        definition = AIDS_BY_ID.get(str(aid_id))
        if not definition:
            return False, "Неизвестное средство подготовки."
        if not self.is_major_breakthrough():
            return False, "Средства готовят только к большому прорыву."
        prepared = list(self.data.get("preparedAids", []))
        if definition["id"] in prepared:
            prepared.remove(definition["id"])
            self.data["preparedAids"] = prepared
            self.save()
            return True, f"{definition['name']}: отложено."
        if len(prepared) >= MAX_AIDS:
            return False, "Больше двух средств одновременно не готовят."
        pool = {**self.data["resources"], **self.data["attributes"]}
        if any(float(pool.get(key, 0.0)) < amount for key, amount in definition["cost"].items()):
            return False, f"Не хватает: {definition['name'].lower()} требует {', '.join(LABELS.get(key, key) for key in definition['cost'])}."
        prepared.append(definition["id"])
        self.data["preparedAids"] = prepared
        self.telemetry.event("aid", id=definition["id"])
        self.save()
        return True, f"{definition['name']}: подготовлено. {definition['price']}"

    def is_major_breakthrough(self) -> bool:
        return self.sublevel() == 9 and self.realm_index() < len(REALMS) - 1

    def _consume_aids(self) -> None:
        prepared = list(self.data.get("preparedAids", []))
        free_pill = int(self.data["metaUpgrades"].get("furnace_ash", 0)) > 0 and not self.data.get("attainments")
        for aid_id in prepared:
            definition = AIDS_BY_ID[aid_id]
            if aid_id == "pill" and free_pill:
                continue
            for key, amount in definition["cost"].items():
                target = self.data["resources"] if key in self.data["resources"] else self.data["attributes"]
                target[key] = max(0.0, float(target.get(key, 0.0)) - amount)
        flags = self.data.setdefault("lifeFlags", {})
        if "pill" in prepared:
            flags["used_pills"] = True
        if "talisman" in prepared:
            flags["used_talismans"] = True
        self.data["preparedAids"] = []

    # ---------------------------------------------------------- main technique

    def technique_options(self) -> dict:
        """What this life could recover, and what it would cost to do it."""
        current = self.technique()
        fragments = self.resource("fragments")
        path_id = self.data.get("pathId") or self.data.get("pendingPathId")
        target_id = self._restoration_target()
        target = technique_by_id().get(target_id) if target_id else None
        reasons = []
        if current.definition_id != BROKEN_TREATISE.definition_id:
            reasons.append("техника уже восстановлена")
        if not path_id:
            reasons.append("путь ещё не избран")
        if target and fragments + 1e-9 < target.fragments:
            reasons.append(f"фрагментов {number(fragments)}/{target.fragments}")
        return {
            "currentId": current.definition_id, "currentName": current.name,
            "currentDescription": current.description,
            "strength": current.strength, "weakness": current.weakness,
            "realmCap": current.realm_cap, "realmCapName": REALMS[min(current.realm_cap, len(REALMS) - 1)][0],
            "qualityCap": current.quality_cap,
            "fragments": number(fragments),
            "targetId": target.definition_id if target else "",
            "targetName": target.name if target else "",
            "targetDescription": target.description if target else "",
            "targetStrength": target.strength if target else "",
            "targetWeakness": target.weakness if target else "",
            "targetCost": target.fragments if target else 0,
            "canRestore": bool(target) and not reasons,
            "blockedText": ", ".join(reasons),
            "clues": self.hybrid_clues(),
        }

    def hybrid_clues(self) -> list[dict]:
        """Сколько улик собрано по каждому гибриду — и какие именно.

        Незакрытая цепочка должна быть видна: три улики, из которых найдены две,
        — это цель на следующую жизнь, а не молчание.
        """
        rows = []
        definitions = self.discovery_by_id
        for hybrid_id in HYBRID_ORDER:
            clues = HYBRID_DISCOVERY[hybrid_id]
            known = [clue for clue in clues if self.has_discovery(clue)]
            if not known and not any(self.has_rumor(clue) for clue in clues):
                continue
            technique = technique_by_id()[hybrid_id]
            rows.append({
                "id": hybrid_id, "name": technique.name,
                "found": len(known), "total": len(clues),
                "clueNames": [definitions[clue].name if clue in known else "…" for clue in clues],
                "complete": len(known) == len(clues),
            })
        return rows

    def _restoration_target(self) -> str:
        """A hybrid if its clue was understood, otherwise the family scripture."""
        for hybrid_id in HYBRID_ORDER:
            if all(self.has_discovery(clue) for clue in HYBRID_DISCOVERY[hybrid_id]):
                return hybrid_id
        path_id = self.data.get("pathId") or self.data.get("pendingPathId")
        return FAMILY_TECHNIQUE.get(path_id, "")

    def restore_technique(self) -> tuple[bool, str]:
        self.advance_to()
        contract = self.technique_options()
        if not contract["canRestore"]:
            return False, f"Восстановить нечего: {contract['blockedText'] or 'нет подходящей техники'}."
        target = technique_by_id()[contract["targetId"]]
        self.data["resources"]["fragments"] = max(0.0, self.resource("fragments") - target.fragments)
        self.data["techniqueId"] = target.definition_id
        self._remember_fate("attainedTechniques", target.definition_id)
        self.telemetry.event("technique", id=target.definition_id, age=round(self.age_years(), 1),
                             life=int(self.data["rebirths"]) + 1)
        self.save()
        return True, f"Техника восстановлена: {target.name}. {target.strength}"

    def devour_attainment(self) -> tuple[bool, str]:
        """The Empty Pill's one trick: eat what you achieved, keep the understanding."""
        self.advance_to()
        if self.technique().definition_id != "empty_pill":
            return False, "Так умеет только Пустая пилюля."
        if self.data.get("usedDevour"):
            return False, "Однажды за жизнь — значит однажды."
        attainment = self.data.get("attainments", {}).get("foundation")
        if not attainment:
            return False, "Съедать пока нечего: Основание не возведено."
        quality = int(attainment.get("quality", 1))
        self.data["usedDevour"] = True
        self.data["attributes"]["insight"] = self.attribute("insight") + 220 * quality
        self.data["daoPoints"] = int(self.data["daoPoints"]) + 2 * quality
        self.telemetry.event("devour", quality=quality)
        self.save()
        return True, f"Основание съедено. Постижение +{220 * quality}, Дао +{2 * quality}."

    def _apply_aids(self, required: dict[str, float]) -> dict[str, float]:
        """A prepared aid changes the contract the player is about to sign."""
        prepared = set(self.data.get("preparedAids", []))
        if not prepared:
            return required
        result = dict(required)
        if "pill" in prepared:
            power = 1.0 + self._bonus("pill_power")
            for key in result:
                result[key] *= max(.4, 1 - .18 * power)
        if "talisman" in prepared and result:
            pool = {**self.data["resources"], **self.data["attributes"]}
            worst = max(result, key=lambda key: result[key] - float(pool.get(key, 0.0)))
            result[worst] = 0.0
        return result

    def breakthrough_requirements(self) -> dict:
        realm, sublevel = self.realm_index(), self.sublevel()
        if realm == len(REALMS) - 1 and sublevel == 9:
            return {"atPeak": True, "requirements": [], "ready": False, "needsPath": False, "options": []}
        base = self._required_for_breakthrough()
        required = self._apply_aids(dict(base))
        labels = {"body": "Тело", "qi": "Ци", "insight": "Постижение", "spirit": "Дух", "spirit_stones": "Духовные камни"}
        pool = {**self.data["resources"], **self.data["attributes"]}
        # Число в требовании форматирует одна и та же функция, что и всё
        # остальное. Пока QML округлял сам, «1.2 Ци» показывались как «1», и
        # игрок честно набирал единицу, а прорыв не срабатывал.
        rows = [{"id": key, "name": labels[key],
                 "current": float(pool.get(key, 0)), "required": float(value),
                 "currentText": number(float(pool.get(key, 0))), "requiredText": number(float(value)),
                 "ready": float(pool.get(key, 0)) + 1e-9 >= value,
                 # Требование, стёртое талисманом, остаётся на виду: за это и
                 # платили. А нулевое от природы просто не показывается.
                 "erased": value <= 0 < base.get(key, 0)}
                for key, value in required.items() if value > 0 or base.get(key, 0) > 0]
        needs_path = realm == 1 and sublevel == 9 and not self.data.get("pathId")
        selected_ready = bool(self.data.get("pendingPathId")) if needs_path else True
        next_realm = realm + 1 if sublevel == 9 else realm
        next_sublevel = 1 if sublevel == 9 else sublevel + 1
        outcome = REALMS[next_realm][0]
        if next_realm >= 2 and (self.data.get("pathId") or self.data.get("pendingPathId")):
            key = "foundation" if next_realm == 2 else "core" if next_realm == 3 else "soul"
            outcome = self._attainment_name(key, next_realm)
        capped = sublevel == 9 and next_realm > self.technique().realm_cap
        return {
            "atPeak": False, "requirements": rows,
            "ready": all(row["ready"] for row in rows) and selected_ready and not capped and not self.data.get("dead"),
            "needsPath": needs_path, "options": self.path_options() if needs_path else [],
            "nextName": f"{outcome} · {next_sublevel}-я ступень",
            "cappedByTechnique": capped,
            "capText": (f"{self.technique().name} держит только до царства «{REALMS[self.technique().realm_cap][0]}»."
                        if capped else ""),
            "isMajor": self.is_major_breakthrough(),
            "aids": self.aid_options() if self.is_major_breakthrough() else [],
            "preparedAids": list(self.data.get("preparedAids", [])),
        }

    def breakthrough_forecast(self) -> list[dict]:
        """Сколько лет осталось до каждого требования при текущем занятии.

        Правая половина окна повторяла полосу цикла, которая и так идёт слева, —
        одно и то же дважды. Полезно здесь другое: занятие показывает не только
        что оно даёт за цикл, но и куда это ведёт. «Тело закроется за девять
        лет, а Ци это занятие не даёт вовсе» — вот решение, которое игрок
        принимает каждую минуту и раньше принимал вслепую.
        """
        contract = self.breakthrough_requirements()
        if contract.get("atPeak"):
            return []
        definition = self.activity_by_id.get(str(self.data.get("activeActivityId", "")))
        rows = []
        for row in contract.get("requirements", []):
            key = row["id"]
            required, current = float(row["required"]), float(row["current"])
            gap = max(0.0, required - current)
            per_second = 0.0
            if definition is not None and not row["ready"]:
                gain = float(definition.gains.get(key, 0.0))
                if gain:
                    seconds = definition.base_seconds / max(.01, self.activity_speed(definition))
                    per_second = gain * self._yield_multiplier(definition, key) / seconds
            years = gap / per_second / self.seconds_per_year if per_second > 0 else 0.0
            rows.append({
                "id": key, "name": row["name"],
                "currentText": row["currentText"], "requiredText": row["requiredText"],
                "ready": row["ready"], "erased": row.get("erased", False),
                "progress": 1.0 if required <= 0 else min(1.0, current / required),
                "feeds": per_second > 0,
                "etaText": ("" if row["ready"] or row.get("erased")
                            else (f"≈{format_years(years)} {plural(int(round(years)), 'год', 'года', 'лет')}"
                                  if per_second > 0 else "это занятие сюда не идёт")),
            })
        return rows

    def attempt_breakthrough(self) -> tuple[bool, str]:
        self.advance_to()
        contract = self.breakthrough_requirements()
        if contract["atPeak"]:
            return False, "Достигнут пик Зарождающейся Души."
        if contract.get("cappedByTechnique"):
            technique = self.technique()
            return False, (f"{technique.name} не может нести следующее царство. "
                           f"Нужно восстановить настоящую технику — вкладка «Культивация».")
        if contract.get("needsPath") and not self.data.get("pendingPathId"):
            return False, "Сначала подготовь основу и выбери путь: без него прорыв не состоится."
        if not contract["ready"]:
            missing = ", ".join(row["name"] for row in contract["requirements"] if not row["ready"])
            return False, f"Основа ещё неустойчива. Не хватает: {missing or 'условий пути'}."
        stone = next((row for row in contract["requirements"] if row["id"] == "spirit_stones"), None)
        if stone:
            self.data["resources"]["spirit_stones"] -= stone["required"]
        was_major = self.is_major_breakthrough()
        old_realm = self.realm_index()
        if self.sublevel() == 9:
            self.data["realmIndex"] = min(len(REALMS) - 1, old_realm + 1)
            self.data["sublevel"] = 1
            new_realm = self.realm_index()
            if new_realm == 2 and not self.data.get("pathId"):
                self.data["pathId"] = self.data.get("pendingPathId", "")
                self.data["pendingPathId"] = ""
            if new_realm == 2 and not self.data.get("matrixCellId"):
                # The doctrine is decided by the craft the life actually
                # practised, and it is decided once — at the Foundation.
                cell = matrix_cell(self.data["pathId"], self.support_art()[0])
                if cell:
                    self.data["matrixCellId"] = cell.definition_id
                    self._remember_fate("attainedCells", cell.definition_id)
            if new_realm >= 2:
                key = "foundation" if new_realm == 2 else "core" if new_realm == 3 else "soul" if new_realm == 4 else ""
                if key:
                    quality = self._path_quality(new_realm)
                    self.data["attainments"][key] = {"quality": quality, "name": self._attainment_name(key, new_realm)}
        else:
            self.data["sublevel"] = self.sublevel() + 1
        if was_major:
            self._consume_aids()
        self.telemetry.event("breakthrough", realm=self.realm_index(), sublevel=self.sublevel(),
                             age=round(self.age_years(), 1), result=self.breakthrough_result_name())
        if self.realm_index() != old_realm:
            self.telemetry.event("realm_reached", realm=self.realm_index(),
                                 name=REALMS[self.realm_index()][0], age=round(self.age_years(), 1),
                                 life=int(self.data["rebirths"]) + 1)
        self.save()
        return True, f"Прорыв завершён: {self.breakthrough_result_name()}."

    def breakthrough_result_name(self) -> str:
        realm = self.realm_index()
        key = "foundation" if realm == 2 else "core" if realm == 3 else "soul" if realm == 4 else ""
        return self.data["attainments"].get(key, {}).get("name", f"{REALMS[realm][0]}, {self.data['sublevel']}-я ступень")

    def _quality_source_text(self) -> str:
        prepared = set(self.data.get("preparedAids", []))
        parts = [AIDS_BY_ID[row]["name"] for row in prepared]
        return "  ·  ".join(parts)

    # ---------------------------------------------------------------- rebirth

    def dao_breakdown(self, *, voluntary: bool | None = None) -> dict:
        voluntary = not bool(self.data.get("dead")) if voluntary is None else voluntary
        realm_step = self.realm_index() * 9 + self.sublevel() - 1
        mastery = sum(int(row["level"]) for row in self.data["activities"].values())
        quality = sum(int(row.get("quality", 0)) for row in self.data.get("attainments", {}).values())
        milestones = [f"realm:{index}" for index in range(1, self.realm_index() + 1)]
        if self.data.get("pathId"):
            milestones.extend(f"path:{self.data['pathId']}:{key}" for key in self.data.get("attainments", {}))
        # Variety is what Dao pays for: a doctrine already achieved once is
        # still useful, it just stops being news.
        milestones.extend(f"attain:{row.get('name', '')}" for row in self.data.get("attainments", {}).values())
        if self.data.get("techniqueId") and self.data["techniqueId"] != "broken_treatise":
            milestones.append(f"technique:{self.data['techniqueId']}")
        flags = self.data.get("lifeFlags", {})
        if self.data.get("attainments") and not flags.get("used_pills") and not flags.get("used_talismans"):
            milestones.append("clean:" + str(self.data.get("matrixCellId", "")))
        milestones.extend(f"discovery:{key}" for key, value in self.data.get("discoveries", {}).items() if value)
        firsts = sum(1 for row in milestones if row not in self.data.get("knownMilestones", []))
        firsts = int(round(firsts * max(0.0, 1 - self._bonus("firsts_penalty"))))
        realm_score = max(0, realm_step // 4)
        mastery_score = int(math.sqrt(max(0, mastery)) // 3)
        efficiency = int((realm_step + quality * 3) / max(6.0, self.age_years() - STARTING_AGE) * 5)
        raw = max(0, realm_score + quality + mastery_score + firsts * 2 + efficiency)
        if self.realm_index() < 1:
            raw = 0
        reached_peak = self.realm_index() == len(REALMS) - 1 and self.sublevel() == 9
        multiplier = .55 if voluntary and not reached_peak else 1.0
        total = int(math.floor(raw * multiplier))
        if raw and not voluntary:
            total = max(1, total)
        return {"realm": realm_score, "quality": quality, "mastery": mastery_score, "firsts": firsts * 2, "efficiency": efficiency, "voluntaryMultiplier": multiplier, "total": total, "milestones": milestones}

    def reincarnation_gain(self) -> int:
        return int(self.dao_breakdown()["total"])

    def _voluntary_cause(self) -> str:
        at_peak = self.realm_index() == len(REALMS) - 1 and self.sublevel() == 9
        return voluntary_cause(self.realm_index(), at_peak)

    def _life_summary(self, gain: int) -> dict:
        return {
            "life": int(self.data["rebirths"]) + 1,
            "realm": f"{REALMS[self.realm_index()][0]} · {self.data['sublevel']}",
            "path": PATHS.get(self.data.get("pathId"), {}).get("short", "Путь не сформирован"),
            "age": int(round(self.age_years())), "dao": gain,
            "cause": self.data.get("deathCause") or self._voluntary_cause(),
            "discoveries": sum(1 for value in self.data.get("discoveries", {}).values() if value),
            "technique": self.technique().name,
            "doctrine": (self.cell().name if self.cell() else "Доктрина не сложилась"),
        }

    def reincarnate(self) -> tuple[bool, str]:
        self.advance_to()
        gain = self.reincarnation_gain()
        if gain <= 0 and not self.data.get("dead"):
            return False, "Эта жизнь ещё не оставила следа в Дао."
        now = float(self.clock())
        chronicle = list(self.data.get("chronicle", []))
        summary = self._life_summary(gain)
        summary_realm, summary_age = summary["realm"], summary["age"]
        summary_technique = summary["technique"]
        chronicle.insert(0, summary)
        known = set(self.data.get("knownMilestones", [])) | set(self.dao_breakdown()["milestones"])
        discovered = set(self.data.get("discoveredPaths", []))
        if self.data.get("pathId"):
            discovered.add(self.data["pathId"])
        # The codex is knowledge, not power: what was understood stays legible
        # in the next life even though the strength of this one is gone.
        codex = dict(self.data.get("codex", {}))
        for key, value in self.data.get("discoveries", {}).items():
            if value:
                codex[key] = "understood"
        for key, value in self.data.get("rumors", {}).items():
            if value:
                codex.setdefault(key, "rumor")
        retained = {
            "daoPoints": int(self.data["daoPoints"]) + gain,
            "totalDaoEarned": int(self.data["totalDaoEarned"]) + gain,
            "rebirths": int(self.data["rebirths"]) + 1,
            "metaUpgrades": dict(self.data["metaUpgrades"]),
            "chronicle": chronicle[:MAX_CHRONICLE],
            "knownMilestones": sorted(known),
            "discoveredPaths": sorted(discovered),
            "allTimeSeconds": float(self.data.get("allTimeSeconds", 0.0)),
            "codex": codex,
            "unlockedOrigins": list(self.data.get("unlockedOrigins", ["pauper"])),
            "nextOriginId": str(self.data.get("nextOriginId", "pauper")),
            "nextMemories": list(self.data.get("nextMemories", [])),
            "attainedCells": sorted(set(self.data.get("attainedCells", []))),
            "attainedTechniques": sorted(set(self.data.get("attainedTechniques", []))),
            "soundEnabled": bool(self.data.get("soundEnabled", True)),
        }
        remembered_rumors = {key: True for key, value in self.data.get("rumors", {}).items() if value}
        self.data = self._fresh(now)
        self.data.update(retained)
        dowry = int(self.data["metaUpgrades"].get("mortal_dowry", 0))
        self.data["resources"]["copper"] = dowry * 35
        self.data["resources"]["herbs"] = dowry
        self.telemetry.event("rebirth", life=int(retained["rebirths"]), dao=gain,
                             realm=summary_realm, age=summary_age, technique=summary_technique)
        origin = self._apply_origin(str(retained["nextOriginId"]))
        memories = self._apply_memories(list(retained["nextMemories"]), remembered_rumors)
        self.data["resources"]["copper"] = self.resource("copper") + int(self.data["metaUpgrades"].get("merchant_debt", 0)) * 45
        self.save()
        suffix = f" Рождение: {origin.name}." if origin.definition_id != "pauper" else ""
        if memories:
            suffix += " Помнит: " + ", ".join(memories) + "."
        return True, f"Новая жизнь началась. Душа сохранила {gain} оч. Дао.{suffix}"

    def _apply_origin(self, origin_id: str):
        """Lay the starting hand of the new life.

        An origin never hands over a technique. It opens one or two early doors
        and charges for them with a weakness that lasts until death.
        """
        definitions = origin_by_id()
        origin = definitions.get(origin_id) or definitions["pauper"]
        if origin.definition_id not in self.data.get("unlockedOrigins", ["pauper"]):
            origin = definitions["pauper"]
        self.data["originId"] = origin.definition_id
        for key, value in origin.start_attributes.items():
            self.data["attributes"][key] = float(self.data["attributes"].get(key, 0.0)) + float(value)
        for key, value in origin.start_resources.items():
            self.data["resources"][key] = float(self.data["resources"].get(key, 0.0)) + float(value)
        for activity_id, level in origin.start_levels.items():
            if activity_id in self.data["activities"]:
                self.data["activities"][activity_id]["level"] = max(int(self.data["activities"][activity_id]["level"]), int(level))
        return origin

    def select_next_origin(self, origin_id: str) -> tuple[bool, str]:
        definitions = origin_by_id()
        origin = definitions.get(str(origin_id))
        if not origin:
            return False, "Неизвестное происхождение."
        if origin.definition_id not in self.data.get("unlockedOrigins", ["pauper"]):
            return False, "Это рождение ещё не открыто прожитой жизнью."
        self.data["nextOriginId"] = origin.definition_id
        self.telemetry.event("origin", id=origin.definition_id)
        self.save()
        return True, f"Следующее рождение: {origin.name}."

    def origin_options(self) -> list[dict]:
        unlocked = set(self.data.get("unlockedOrigins", ["pauper"]))
        rows = []
        for definition in ORIGINS:
            available = definition.definition_id in unlocked
            report = definition.unlock.report(self) if definition.unlock is not None else None
            rows.append({
                "id": definition.definition_id, "name": definition.name,
                "description": definition.description, "benefit": definition.benefit,
                "price": definition.price, "unlocked": available,
                "selected": str(self.data.get("nextOriginId", "pauper")) == definition.definition_id,
                "current": str(self.data.get("originId", "")) == definition.definition_id,
                "unlockText": "" if available or report is None else report.text(),
            })
        return rows

    def memory_slots(self) -> int:
        return 1 + int(self.data["metaUpgrades"].get("second_memory", 0))

    def memory_options(self) -> list[dict]:
        """Only what this life actually touched can be remembered."""
        chosen = list(self.data.get("nextMemories", []))
        rows = []
        for definition in MEMORIES:
            if definition.definition_id == "death_calm":
                available = True
            elif definition.definition_id == "technique_fragment":
                available = self.resource("fragments") >= 1 or self.data.get("techniqueId") != "broken_treatise"
            elif definition.keep_rumors:
                available = any(self.data.get("rumors", {}).values())
            else:
                available = any(self.activity_level(row) >= 1 for row in definition.start_levels)
            rows.append({
                "id": definition.definition_id, "name": definition.name,
                "description": definition.description,
                "available": bool(available), "selected": definition.definition_id in chosen,
                "unavailableText": "Эта жизнь такого не пережила.",
            })
        return rows

    def toggle_memory(self, memory_id: str) -> tuple[bool, str]:
        self.advance_to()
        definition = memory_by_id().get(str(memory_id))
        if not definition:
            return False, "Неизвестное воспоминание."
        option = next(row for row in self.memory_options() if row["id"] == definition.definition_id)
        chosen = list(self.data.get("nextMemories", []))
        if definition.definition_id in chosen:
            chosen.remove(definition.definition_id)
            self.data["nextMemories"] = chosen
            self.save()
            return True, f"{definition.name}: забыто."
        if not option["available"]:
            return False, "Нельзя помнить то, чего эта жизнь не делала."
        if len(chosen) >= self.memory_slots():
            return False, f"Душа удержит только {self.memory_slots()} {plural(self.memory_slots(), 'воспоминание', 'воспоминания', 'воспоминаний')}."
        chosen.append(definition.definition_id)
        self.data["nextMemories"] = chosen
        self.telemetry.event("memory", id=definition.definition_id)
        self.save()
        return True, f"{definition.name}: будет помниться."

    def _apply_memories(self, memory_ids, kept_rumors: dict) -> list[str]:
        applied = []
        definitions = memory_by_id()
        for memory_id in memory_ids:
            definition = definitions.get(memory_id)
            if not definition:
                continue
            for key, value in definition.start_attributes.items():
                self.data["attributes"][key] = self.attribute(key) + float(value)
            for key, value in definition.start_resources.items():
                self.data["resources"][key] = self.resource(key) + float(value)
            for activity_id, level in definition.start_levels.items():
                if activity_id in self.data["activities"]:
                    self.data["activities"][activity_id]["level"] = max(int(self.data["activities"][activity_id]["level"]), int(level))
            for flag in definition.flags:
                self.data.setdefault("lifeFlags", {})[flag] = True
            if definition.keep_rumors:
                self.data["rumors"] = dict(kept_rumors)
            applied.append(definition.name)
        return applied

    def buy_meta_upgrade(self, upgrade_id: str) -> tuple[bool, str]:
        self.advance_to()
        definition = next((row for row in META_UPGRADES if row["id"] == upgrade_id), None)
        if not definition:
            return False, "Неизвестное наследие."
        level = int(self.data["metaUpgrades"].get(upgrade_id, 0))
        if level >= int(definition["cap"]):
            return False, "Это наследие уже достигло предела."
        cost = upgrade_cost(definition, level)
        if int(self.data["daoPoints"]) < cost:
            return False, f"Нужно {cost} оч. Дао."
        self.data["daoPoints"] -= cost
        self.data["metaUpgrades"][upgrade_id] = level + 1
        self.telemetry.event("legacy", id=upgrade_id, rank=level + 1)
        self.save()
        return True, f"{definition['name']}: ранг {level + 1}."

    def reset_game(self) -> tuple[bool, str]:
        """Erase everything: the current life, Dao, legacies, chronicle, codex.

        Deliberately not a soft reset. A player who asks for this wants the
        first life again, not a faster version of the one he already played.
        """
        self.paused = False
        self.data = self._fresh(float(self.clock()))
        self.load_warning = ""
        self.migrated_from_schema = 0
        self.last_offline_seconds = 0.0
        self.offline_report = {}
        self.save()
        return True, "Всё стёрто. Шестнадцать лет, пустые руки, ни одного воспоминания."

    # ------------------------------------------------------------ projection

    @staticmethod
    def _number(value: float) -> str:
        return number(value)

    def _remember_fate(self, key: str, value: str) -> None:
        known = list(self.data.get(key, []))
        if value and value not in known:
            known.append(value)
            self.data[key] = sorted(known)

    def fates(self) -> list[dict]:
        """Известное, но не достигнутое — то, ради чего начинают следующую жизнь.

        Кодекс говорит о том, что уже понято. Здесь наоборот: силуэт результата,
        которого у души ещё не было, и одна строка о том, из чего он собирается.
        Пустые клетки не показываются вовсе — дразнить можно только тем, о чём
        игрок уже что-то знает.
        """
        attained_cells = set(self.data.get("attainedCells", []))
        attained_techniques = set(self.data.get("attainedTechniques", []))
        known_paths = set(self.data.get("discoveredPaths", []))
        if self.data.get("pathId"):
            known_paths.add(self.data["pathId"])
        rows = []
        for (path_id, column), cell in MATRIX.items():
            if path_id not in known_paths:
                continue
            reached = cell.definition_id in attained_cells
            rows.append({
                "id": cell.definition_id, "kind": "cell", "name": cell.name,
                "reached": reached,
                "hint": f"{PATHS[path_id]['name']} и ремесло: {COLUMN_TITLES[column]}",
                "strength": cell.strength if reached else "…",
                "weakness": cell.weakness if reached else "…",
            })
        for technique in TECHNIQUES:
            if technique.definition_id == BROKEN_TREATISE.definition_id:
                continue
            clues = HYBRID_DISCOVERY.get(technique.definition_id, ())
            if clues:
                if not any(self.has_rumor(clue) or self.has_discovery(clue)
                           or self.data.get("codex", {}).get(clue) for clue in clues):
                    continue
                found = sum(1 for clue in clues if self.has_discovery(clue))
                hint = f"улик собрано {found} из {len(clues)}"
            else:
                family = next((key for key, value in FAMILY_TECHNIQUE.items()
                               if value == technique.definition_id), "")
                if family not in known_paths:
                    continue
                hint = f"{technique.fragments} фрагментов смысла на пути «{PATHS[family]['name']}»"
            reached = technique.definition_id in attained_techniques
            rows.append({
                "id": technique.definition_id, "kind": "technique", "name": technique.name,
                "reached": reached, "hint": hint,
                "strength": technique.strength if reached else "…",
                "weakness": technique.weakness if reached else "…",
            })
        rows.sort(key=lambda row: (row["reached"], row["kind"], row["name"]))
        return rows

    def codex_entries(self) -> list[dict]:
        """Everything the soul knows, including hints it has not solved yet."""
        rows = []
        for definition in self.discoveries:
            key = definition.definition_id
            remembered = self.data.get("codex", {}).get(key, "")
            if self.has_discovery(key) or remembered == "understood":
                level, text = "understood", definition.understood_text
            elif self.has_rumor(key) or remembered == "rumor":
                level, text = "rumor", definition.rumor_text
            else:
                continue
            condition = definition.understood_condition.report(self)
            rows.append({
                "id": key, "name": definition.name, "group": definition.codex_group,
                "level": level, "text": text,
                "conditionText": condition.text() if level == "understood" else "…",
                "active": self.has_discovery(key),
            })
        return rows

    def reveal(self) -> dict:
        """Что игрок уже имеет право видеть.

        Игра знает о себе всё с первой секунды, и раньше вываливала это разом:
        на первой ступени Закалки тела панель сообщала про Золотое ядро,
        качество достижений и вспомогательные искусства. Знание, полученное
        до того, как оно на что-то влияет, — не глубина, а шум. Каждый признак
        включается ровно там, где им можно воспользоваться.
        """
        realm = self.realm_index()
        life_started = bool(self.data.get("activeActivityId")) or realm > 0
        return {
            # Техника существует с рождения, но её потолок — вопрос Ядра.
            "technique": realm >= 1 or self.resource("fragments") > 0,
            "techniqueCeiling": realm >= 2 or self.technique().definition_id != "broken_treatise",
            # Ремесло решает доктрину в момент Основания — знать об этом надо
            # заранее, но не в первую минуту.
            "doctrine": realm >= 1,
            # Наследия и воспоминания — язык второй жизни, не первой.
            "legacy": int(self.data.get("rebirths", 0)) > 0 or realm >= 1,
            "memories": int(self.data.get("rebirths", 0)) > 0 or bool(self.data.get("dead")),
            "origins": len(self.data.get("unlockedOrigins", [])) > 1,
            "codex": bool(self.codex_entries()),
            "fates": bool(self.fates()),
            "started": life_started,
        }

    def visual_scene(self) -> dict:
        return visuals.scene(
            self.data.get("pathId", ""), self.realm_index(), self.age_years(),
            self.lifespan_years(), STARTING_AGE, bool(self.data.get("dead")),
            str(self.data.get("matrixCellId", "")),
        )

    def presentation(self) -> dict:
        realm_index = self.realm_index()
        active_id = str(self.data.get("activeActivityId", ""))
        activities = []
        for definition in self.activities:
            state = self._activity_state(definition.definition_id)
            status = self.activity_status(definition)
            if status["status"] == STATUS_HIDDEN:
                continue
            active = active_id == definition.definition_id
            unlocked = status["status"] in (STATUS_AVAILABLE, STATUS_BLOCKED)
            progress = float(self.data["activeProgressSeconds"]) / definition.base_seconds if active else 0
            mastered = int(state["level"]) >= MAX_ACTIVITY_LEVEL
            required_xp = xp_required(int(state["level"]))
            gain_parts = [f"+{self._number(value)} {LABELS.get(key, key)}" for key, value in definition.gains.items()]
            gain_parts += [f"−{self._number(value)} {LABELS.get(key, key)}" for key, value in definition.costs.items()]
            # Обещать «открывает стойку», когда стойка доступна с рождения, —
            # значит учить игрока не верить подписям.
            unlocks = [self.activity_by_id[row].name for row in definition.unlocks
                       if row in self.activity_by_id and not self._is_unlocked(self.activity_by_id[row])]
            activities.append({
                "id": definition.definition_id, "category": definition.category,
                "categoryTitle": CATEGORY_TITLES.get(definition.category, ""),
                "tab": definition.tab, "name": definition.name,
                "description": definition.description, "effect": definition.effect,
                "gainText": "  ·  ".join(gain_parts), "unlocked": unlocked,
                "status": status["status"], "unlockText": status["unlockText"],
                "unlockParts": status["unlockParts"], "missingCosts": status["missingCosts"],
                "blockedText": status["blockedText"],
                "resourceSources": "  ".join(status["resourceSources"]),
                # Полоса говорит, что она даёт и чем это грозит. Куда она ведёт,
                # игрок узнаёт, когда сам туда сходит: карта, нарисованная до
                # первого шага, отменяет само открытие.
                "opensText": ("Открывает: " + ", ".join(unlocks)) if unlocks and int(state["level"]) >= 1 else "",
                "effectVisible": int(state["level"]) >= 1 or int(state.get("cycles", 0)) > 0,
                "priceText": definition.price, "rumorText": definition.rumor,
                "active": active, "progress": min(1.0, progress),
                "level": int(state["level"]), "cycles": int(state.get("cycles", 0)),
                "xpProgress": 1.0 if mastered else min(1.0, float(state["xp"]) / required_xp),
                "mastered": mastered,
                "cycleSeconds": definition.base_seconds / self.activity_speed(definition),
            })
        upgrades = []
        for definition in META_UPGRADES:
            level = int(self.data["metaUpgrades"].get(definition["id"], 0))
            cost = upgrade_cost(definition, level)
            upgrades.append({**definition, "level": level, "cost": cost, "atCap": level >= definition["cap"], "affordable": level < definition["cap"] and int(self.data["daoPoints"]) >= cost})
        age, lifespan = self.age_years(), self.lifespan_years()
        path = PATHS.get(self.data.get("pathId"), {})
        art_id, art_depth = self.support_art()
        art = support_art_by_id(art_id)
        cell = self.cell()
        # Only counters the current content can actually produce are shown, so
        # the header does not advertise systems that do not exist yet.
        # A counter belongs in the header as soon as the player can *see* where it
        # comes from — a locked bar is a goal, not a secret. Waiting until the bar
        # is unlocked made spirit stones vanish from a life that clearly needs them.
        reachable = {key for row in self.activities for key in row.gains
                     if self.activity_status(row)["status"] != STATUS_HIDDEN}
        visible_resources = [key for key, _ in RESOURCE_DISPLAY
                             if key in reachable or float(self.data["resources"].get(key, 0)) > 0]
        return {
            "realmIndex": realm_index, "realmName": REALMS[realm_index][0],
            "sublevel": self.sublevel(),
            "realmDisplay": f"{REALMS[realm_index][0]} · {self.data['sublevel']}-я ступень",
            "imageName": REALMS[realm_index][1],
            "accent": path.get("color", REALMS[realm_index][2]),
            "resources": [{"id": key, "name": name, "glyph": glyph(key), "value": number(self.data["resources"].get(key, 0.0))} for key, name in RESOURCE_DISPLAY if key in visible_resources],
            "attributes": [{"id": key, "name": name, "glyph": glyph(key), "value": number(self.data["attributes"][key])} for key, name in ATTRIBUTE_DISPLAY],
            "activities": activities, "breakthrough": self.breakthrough_requirements(),
            "daoPoints": int(self.data["daoPoints"]), "rebirths": int(self.data["rebirths"]),
            "reincarnationGain": self.reincarnation_gain(), "daoBreakdown": self.dao_breakdown(),
            "metaUpgrades": upgrades, "activeActivityId": active_id,
            "activeName": self.activity_by_id[active_id].name if active_id in self.activity_by_id else "",
            "cultivationMultiplier": self.cultivation_speed(),
            "livelihoodMultiplier": self.livelihood_yield(),
            "xpMultiplier": self.activity_xp_multiplier(),
            "age": age, "ageText": format_years(age), "lifespan": lifespan,
            "lifespanText": format_years(lifespan), "yearsRemaining": self.years_remaining(),
            "yearsRemainingText": format_years(self.years_remaining()),
            "lifeProgress": min(1.0, max(0.0, (age - STARTING_AGE) / max(1.0, lifespan - STARTING_AGE))),
            "dead": bool(self.data.get("dead")), "deathCause": self.data.get("deathCause", ""),
            "soundEnabled": self.sound_enabled(),
            "paused": bool(self.paused),
            "lifeSummary": self._life_summary(self.reincarnation_gain()),
            "pathId": self.data.get("pathId", ""),
            "pathName": path.get("name", "Путь ещё не сформирован"),
            "pathDescription": path.get("description", "Занятия этой жизни определят доступные варианты Основания."),
            "attainments": list(self.data.get("attainments", {}).values()),
            "chronicle": list(self.data.get("chronicle", [])),
            "codex": self.codex_entries(), "fates": self.fates(), "reveal": self.reveal(),
            "forecast": self.breakthrough_forecast(),
            "origins": self.origin_options(),
            "memories": self.memory_options(), "memorySlots": self.memory_slots(),
            "technique": self.technique_options(),
            "cellName": cell.name if cell else "", "cellStrength": cell.strength if cell else "",
            "cellWeakness": cell.weakness if cell else "",
            "cellLocked": bool(self.data.get("matrixCellId")),
            "cellColumn": COLUMN_TITLES.get(ART_COLUMNS.get(art_id, "pure"), ""),
            "canDevour": self.technique().definition_id == "empty_pill" and not self.data.get("usedDevour") and bool(self.data.get("attainments", {}).get("foundation")),
            "originName": origin_by_id().get(self.data.get("originId", ""), origin_by_id()["pauper"]).name,
            "nextOriginId": str(self.data.get("nextOriginId", "pauper")),
            "supportArtId": art_id, "supportArtName": art.name,
            "supportArtDescription": art.description, "supportArtDepth": art_depth,
            "visual": self.visual_scene(),
            "offlineAppliedSeconds": self.last_offline_seconds,
            "offlineReport": getattr(self, "offline_report", {}),
            "loadWarning": self.load_warning, "migratedFromSchema": self.migrated_from_schema,
        }
