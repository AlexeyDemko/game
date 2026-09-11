"""Discovery, practice and discrete improvements for combat techniques.

Activity mastery describes a trade or a place.  This ledger describes one
specific technique and advances only when the resolver records its real use.
It is deliberately independent from Qt and from replay timing.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field, replace

from core.mecultivate.definitions import combat_forms


LEVEL_THRESHOLDS = (20, 60, 120)
UPGRADE_SLOT_LEVELS = (1, 3)
XP_PER_USE = 8
XP_CAP_PER_FIGHT = 24
STUDENT_LEVEL = 1
STUDENT_PRACTICE_DAYS = 12

SOURCE_ACTIVITY = "activity"
SOURCE_TEACHER = "teacher"
SOURCE_TROPHY = "trophy"
SOURCE_LEGACY = "legacy"


@dataclass(frozen=True)
class TechniqueSource:
    definition_id: str
    technique_id: str
    kind: str
    trigger_kind: str
    trigger_id: str
    title: str
    description: str
    days: int
    insight: int
    rare: bool = False


@dataclass(frozen=True)
class TechniqueUpgrade:
    definition_id: str
    technique_id: str
    kind: str
    name: str
    summary: str


SOURCES: tuple[TechniqueSource, ...] = (
    TechniqueSource(
        "source_road_dodge", "dodge", SOURCE_ACTIVITY,
        "activity", "road_training", "Шаг с линии",
        "Ровный дорожный шаг можно перенести в простой уход от прямого удара.", 10, 0),
    TechniqueSource(
        "source_stone_root", "stone_root", SOURCE_ACTIVITY,
        "activity", "quarry_resonance_drill", "Опора каменотёсов",
        "После упражнения с клином можно разобрать, как ставить тело под нагрузку.", 16, 1),
    TechniqueSource(
        "source_bone_lock", "bone_lock", SOURCE_ACTIVITY,
        "activity", "quarry_wedge_rhythm", "Работа плечом и локтем",
        "Ритм клина показывает захват, который сбивает дыхание и движение.", 20, 2),
    TechniqueSource(
        "source_still_barrier", "still_barrier", SOURCE_TEACHER,
        "activity", "city_observe_qi_thread", "Разбор городского урока",
        "После урока Нити Ци наставник показывает, как удержать запас перед телом.", 14, 1),
    TechniqueSource(
        "source_five_step_wind", "five_step_wind", SOURCE_ACTIVITY,
        "activity", "ford_safe_detour", "Пять точек на обходе",
        "Пройденный обход даёт пять устойчивых точек для последовательного выпуска Ци.", 20, 2),
    TechniqueSource(
        "source_boiling_step", "boiling_step", SOURCE_ACTIVITY,
        "activity", "reed_night_catch", "Рывок с острогой",
        "Ночная ловля показывает короткий рывок, в котором жар тратится до усталости.", 12, 1),
    TechniqueSource(
        "source_blood_lash", "blood_lash", SOURCE_TEACHER,
        "activity", "city_buy_red_rush_manual", "Дополнение к Красному рывку",
        "В купленных листах есть отдельная связка из трёх последовательных ударов.", 18, 2),
    # Мирская работа тоже ведёт в развитие: второй уровень носильщика на
    # переправе даёт тот же простой уход с линии, что дорога и обоз, но за
    # оплачиваемые дни, а не за сорок дней дорожной выучки.
    TechniqueSource(
        "source_porter_dodge", "dodge", SOURCE_ACTIVITY,
        "job", "city_job_porter:2", "Шаг между коробами",
        "Короба на переправе качаются на верёвках; привычка уходить с их пути годится и против удара.",
        10, 0),
    TechniqueSource(
        "source_block", "block", SOURCE_TROPHY,
        "combat", "first_victory", "Разбор первого выигранного боя",
        "После победы можно восстановить по памяти положение рук и дыхание при блоке.", 8, 1),
    TechniqueSource(
        "source_dodge", "dodge", SOURCE_ACTIVITY,
        "activity", "ford_guide_convoy", "Шаг между телегами",
        "Проведённый обоз даёт простой уход с линии одного удара.", 10, 1),
    TechniqueSource(
        "source_spirit_bell", "spirit_bell", SOURCE_LEGACY,
        "activity", "bell_trial", "Остаточный звон монастыря",
        "Завершённое испытание позволяет удержать один ответный удар в поставленном заслоне.",
        30, 3, rare=True),
)

SOURCE_BY_ID = {row.definition_id: row for row in SOURCES}


def source(definition_id: str) -> TechniqueSource | None:
    return SOURCE_BY_ID.get(definition_id)


def sources_for_trigger(trigger_kind: str, trigger_id: str) -> tuple[TechniqueSource, ...]:
    return tuple(row for row in SOURCES
                 if row.trigger_kind == trigger_kind and row.trigger_id == trigger_id)


def _upgrade_rows(technique_id: str) -> tuple[TechniqueUpgrade, ...]:
    form = combat_forms.move(technique_id)
    if form is None:
        return ()
    economy_summary = ("Расход ресурса −2." if form.resource
                       else "Подготовка: дыхание −2.")
    force_summary = ("Урон каждого попадания +2." if form.power
                     else "Получаемая защита +3.")
    return (
        TechniqueUpgrade(f"{technique_id}:economy", technique_id, "economy",
                         "Экономное исполнение", economy_summary),
        TechniqueUpgrade(f"{technique_id}:tempo", technique_id, "tempo",
                         "Короткий откат", "Откат −1 обмен, минимум 0."),
        TechniqueUpgrade(f"{technique_id}:force", technique_id, "force",
                         "Усиленный результат", force_summary),
    )


@dataclass
class TechniqueProgress:
    technique_id: str
    source_id: str = ""
    quality: str = "complete"
    experience: int = 0
    upgrades: list[str] = field(default_factory=list)

    @property
    def level(self) -> int:
        return sum(self.experience >= threshold for threshold in LEVEL_THRESHOLDS)

    @property
    def upgrade_slots(self) -> int:
        return sum(self.level >= level for level in UPGRADE_SLOT_LEVELS)

    @property
    def next_at(self) -> int:
        if self.level >= len(LEVEL_THRESHOLDS):
            return LEVEL_THRESHOLDS[-1]
        return LEVEL_THRESHOLDS[self.level]

    @property
    def progress(self) -> float:
        if self.level >= len(LEVEL_THRESHOLDS):
            return 1.0
        previous = 0 if self.level == 0 else LEVEL_THRESHOLDS[self.level - 1]
        return max(0.0, min(1.0, (self.experience - previous)
                            / max(1, self.next_at - previous)))

    def snapshot(self) -> dict:
        return {
            "techniqueId": self.technique_id,
            "sourceId": self.source_id,
            "quality": self.quality,
            "experience": self.experience,
            "upgrades": list(self.upgrades),
        }


@dataclass
class TechniqueLedger:
    records: dict[str, TechniqueProgress] = field(default_factory=dict)
    observed_sources: set[str] = field(default_factory=set)
    credited_combats: set[str] = field(default_factory=set)

    def ensure(self, technique_id: str, *, source_id: str = "",
               quality: str = "complete") -> TechniqueProgress:
        if technique_id not in self.records:
            self.records[technique_id] = TechniqueProgress(
                technique_id, source_id=source_id, quality=quality)
        return self.records[technique_id]

    def learn(self, technique_id: str, *, source_id: str = "",
              flawed: bool = False) -> TechniqueProgress:
        return self.ensure(technique_id, source_id=source_id,
                           quality="flawed" if flawed else "complete")

    def retain(self, technique_ids: set[str]) -> None:
        self.records = {key: row for key, row in self.records.items()
                        if key in technique_ids}

    def observe_trigger(self, trigger_kind: str, trigger_id: str) -> tuple[str, ...]:
        found = []
        for row in sources_for_trigger(trigger_kind, trigger_id):
            if row.definition_id not in self.observed_sources:
                self.observed_sources.add(row.definition_id)
                found.append(row.definition_id)
        return tuple(found)

    def gain_from_record(self, record: dict, known_ids: set[str], *,
                         experience_limit: int | None = None) -> tuple[dict, ...]:
        seed = str(record.get("seed", ""))
        if not seed or seed in self.credited_combats:
            return ()
        self.credited_combats.add(seed)
        uses = Counter(
            str(row.get("moveId", ""))
            for row in record.get("events", ())
            if row.get("type") == "move_start"
            and row.get("actorId", row.get("actor")) in ("hero", "left")
        )
        gains = []
        for technique_id, count in uses.items():
            if technique_id not in known_ids or technique_id not in self.records:
                continue
            progress = self.records[technique_id]
            before = progress.level
            amount = min(XP_CAP_PER_FIGHT, count * XP_PER_USE)
            if experience_limit is not None:
                amount = min(amount, max(0, int(experience_limit) - progress.experience))
            if amount <= 0:
                continue
            progress.experience += amount
            gains.append({
                "techniqueId": technique_id,
                "uses": count,
                "experience": amount,
                "levelBefore": before,
                "levelAfter": progress.level,
                "upgradeReady": len(progress.upgrades) < progress.upgrade_slots,
            })
        return tuple(gains)

    def practice_to_student(self, technique_id: str) -> dict | None:
        """One bounded drill: outside battle a move can only reach level one."""
        progress = self.records.get(technique_id)
        if progress is None or progress.level >= STUDENT_LEVEL:
            return None
        before = progress.experience
        progress.experience = LEVEL_THRESHOLDS[0]
        return {
            "techniqueId": technique_id,
            "experience": progress.experience - before,
            "levelBefore": 0,
            "levelAfter": progress.level,
        }

    def upgrade_views(self, technique_id: str) -> list[dict]:
        progress = self.records.get(technique_id)
        if progress is None:
            return []
        can_choose = len(progress.upgrades) < progress.upgrade_slots
        return [{
            "id": row.definition_id,
            "name": row.name,
            "summary": row.summary,
            "chosen": row.definition_id in progress.upgrades,
            "available": can_choose and row.definition_id not in progress.upgrades,
        } for row in _upgrade_rows(technique_id)]

    def choose_upgrade(self, technique_id: str, upgrade_id: str) -> bool:
        progress = self.records.get(technique_id)
        valid = {row.definition_id for row in _upgrade_rows(technique_id)}
        if (progress is None or upgrade_id not in valid
                or upgrade_id in progress.upgrades
                or len(progress.upgrades) >= progress.upgrade_slots):
            return False
        progress.upgrades.append(upgrade_id)
        return True

    def apply_form(self, form: combat_forms.MoveDefinition) -> combat_forms.MoveDefinition:
        progress = self.records.get(form.definition_id)
        if progress is None:
            return form
        updated = form
        kinds = {row.split(":", 1)[1] for row in progress.upgrades if ":" in row}
        if "economy" in kinds:
            if updated.resource:
                reduced = max(0, updated.resource - 2)
                updated = replace(updated, resource=reduced,
                                  needs_resource=max(0, updated.needs_resource - 2))
            else:
                updated = replace(updated, breath=max(0, updated.breath - 2))
        if "tempo" in kinds:
            updated = replace(updated, cooldown=max(0, updated.cooldown - 1))
        if "force" in kinds:
            if updated.power:
                updated = replace(updated, power=updated.power + 2)
            else:
                updated = replace(updated, guard_gain=updated.guard_gain + 3)
        return updated

    def view(self, technique_id: str) -> dict:
        row = self.ensure(technique_id)
        level_names = ("Понята", "Отработана", "Уверенная", "Освоена")
        return {
            "experience": row.experience,
            "level": row.level,
            "levelName": level_names[min(row.level, len(level_names) - 1)],
            "progress": row.progress,
            "nextAt": row.next_at,
            "atMax": row.level >= len(LEVEL_THRESHOLDS),
            "quality": row.quality,
            "sourceId": row.source_id,
            "upgradeSlots": row.upgrade_slots,
            "upgradesChosen": len(row.upgrades),
            "upgrades": self.upgrade_views(technique_id),
        }

    def snapshot(self) -> dict:
        return {
            "records": {key: row.snapshot() for key, row in sorted(self.records.items())},
            "observedSources": sorted(self.observed_sources),
            "creditedCombats": sorted(self.credited_combats),
        }

    @classmethod
    def from_snapshot(cls, payload: dict | None) -> "TechniqueLedger":
        ledger = cls()
        if not isinstance(payload, dict):
            return ledger
        ledger.observed_sources = {
            row for row in payload.get("observedSources", ()) if row in SOURCE_BY_ID}
        ledger.credited_combats = {str(row) for row in payload.get("creditedCombats", ()) if row}
        records = payload.get("records", {})
        if isinstance(records, dict):
            for technique_id, raw in records.items():
                if not isinstance(raw, dict):
                    continue
                progress = TechniqueProgress(
                    str(technique_id), source_id=str(raw.get("sourceId", "")),
                    quality=str(raw.get("quality", "complete")),
                    experience=max(0, int(raw.get("experience", 0))),
                    upgrades=[str(row) for row in raw.get("upgrades", ())],
                )
                valid = {row.definition_id for row in _upgrade_rows(progress.technique_id)}
                progress.upgrades = [row for row in progress.upgrades if row in valid]
                ledger.records[progress.technique_id] = progress
        return ledger
