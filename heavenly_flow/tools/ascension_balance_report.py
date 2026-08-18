"""Deterministic balance probe for the three Path of Ascension strategies.

This is intentionally not an optimal bot. It greedily trains whatever the next
visible breakthrough or chosen foundation asks for, making it useful for
detecting impossible gates and one overwhelmingly dominant route.
"""

from __future__ import annotations

import argparse
import tempfile
from pathlib import Path

from core.ascension_incremental import PATHS, AscensionIncrementalState


class Clock:
    def __init__(self) -> None:
        self.value = 10_000.0

    def __call__(self) -> float:
        return self.value


ATTRIBUTE_ACTIVITIES = {
    "body": ("horse_stance", "carry_water", "marrow_tempering", "blood_furnace", "undying_embryo"),
    "qi": ("dawn_breath", "meridian_cycle", "foundation_weaving", "five_phase_circuit", "core_refining", "nascent_breath"),
    "insight": ("copy_scriptures", "five_phase_contemplation", "foundation_weaving", "mirror_meditation", "dream_soul_forge", "soul_awakening"),
    "spirit": ("five_phase_contemplation", "foundation_weaving", "mirror_meditation", "dream_soul_forge", "soul_awakening"),
}

PATH_LEVELS = {
    "adamant_body": ("horse_stance", "caravan_guard"),
    "jade_current": ("dawn_breath", "meridian_cycle"),
    "silent_mirror": ("copy_scriptures", "five_phase_contemplation"),
}


def _path_deficits(model: AscensionIncrementalState, path_id: str) -> dict[str, float]:
    option = next(row for row in model.path_options() if row["id"] == path_id)
    label_to_id = {
        "Тело": "body", "Ци": "qi", "Постижение": "insight", "Дух": "spirit",
        "Стойка": "horse_stance", "Караван": "caravan_guard", "Дыхание": "dawn_breath",
        "Меридианы": "meridian_cycle", "Сутры": "copy_scriptures", "Пять фаз": "five_phase_contemplation",
    }
    return {label_to_id[row["name"]]: max(0.0, row["required"] - row["current"]) for row in option["requirements"]}


def pursue_fragments(model: AscensionIncrementalState) -> str:
    """The Torn Treatise stops at Golden Core, so a life has to buy meaning."""
    for activity_id in ("swamp_cache", "collate_chapters", "copy_scriptures"):
        definition = model.activity_by_id.get(activity_id)
        if definition and model._is_unlocked(definition):
            return activity_id
    return "copy_scriptures"


def choose_activity(model: AscensionIncrementalState, path_id: str) -> str:
    contract = model.breakthrough_requirements()
    if contract.get("cappedByTechnique"):
        return pursue_fragments(model)
    deficits = {row["id"]: max(0.0, row["required"] - row["current"]) for row in contract["requirements"]}
    if contract.get("needsPath"):
        deficits.update(_path_deficits(model, path_id))
    if deficits.get("spirit_stones", 0) > 0:
        return "trade_herbs" if model.data["resources"]["herbs"] >= 3 else "gather_herbs"
    for activity_id in PATH_LEVELS[path_id]:
        if deficits.get(activity_id, 0) > 0:
            definition = model.activity_by_id[activity_id]
            if model._is_unlocked(definition):
                return activity_id
    candidates = []
    for definition in model.activities:
        if not model._is_unlocked(definition):
            continue
        pool = {**model.data["resources"], **model.data["attributes"]}
        if any(pool.get(key, 0) < amount for key, amount in definition.costs.items()):
            continue
        score = 0.0
        for key, amount in definition.gains.items():
            missing = deficits.get(key, 0.0)
            if missing > 0:
                score += min(1.0, amount / missing) + amount / max(1.0, missing)
        if definition.definition_id in PATH_LEVELS[path_id]:
            score += .08
        candidates.append((score, definition.definition_id))
    if candidates:
        candidates.sort(reverse=True)
        if candidates[-1][0] == candidates[0][0] == 0:
            return PATH_LEVELS[path_id][0]
        return candidates[0][1]
    return "carry_water"


def spend_dao(model: AscensionIncrementalState, path_id: str) -> None:
    preferred = {
        "adamant_body": ("body_memory", "meridian_memory", "borrowed_years", "patient_soul"),
        "jade_current": ("qi_memory", "meridian_memory", "borrowed_years", "patient_soul"),
        "silent_mirror": ("spirit_memory", "meridian_memory", "borrowed_years", "patient_soul"),
    }[path_id]
    changed = True
    while changed:
        changed = False
        projection = {row["id"]: row for row in model.presentation()["metaUpgrades"]}
        affordable = [row for row in preferred if projection[row]["affordable"]]
        if affordable:
            affordable.sort(key=lambda row: projection[row]["cost"])
            changed = model.buy_meta_upgrade(affordable[0])[0]


def simulate(path_id: str, lives: int = 6, tick_seconds: float = 2.0) -> list[dict]:
    clock = Clock()
    with tempfile.TemporaryDirectory() as folder:
        model = AscensionIncrementalState(Path(folder) / "balance.json", clock=clock)
        results = []
        while len(results) < lives:
            if model.data["dead"]:
                summary = model.presentation()["lifeSummary"]
                contract = model.breakthrough_requirements()
                summary["blocked"] = [row["id"] for row in contract.get("requirements", []) if not row["ready"]]
                results.append(summary)
                model.reincarnate()
                spend_dao(model, path_id)
                continue
            contract = model.breakthrough_requirements()
            if contract.get("cappedByTechnique") and model.technique_options()["canRestore"]:
                model.restore_technique()
                contract = model.breakthrough_requirements()
            if contract.get("needsPath"):
                option = next(row for row in contract["options"] if row["id"] == path_id)
                if option["eligible"]:
                    model.select_path(path_id)
                    contract = model.breakthrough_requirements()
            if contract["ready"]:
                model.attempt_breakthrough()
                continue
            activity_id = choose_activity(model, path_id)
            if model.data["activeActivityId"] != activity_id:
                model.select_activity(activity_id)
            clock.value += tick_seconds
            model.advance_to()
        return results


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--lives", type=int, default=6)
    args = parser.parse_args()
    print("Path of Ascension deterministic balance probe")
    for path_id, definition in PATHS.items():
        rows = simulate(path_id, lives=args.lives)
        print(f"\n{definition['name']}")
        for row in rows:
            blocked = ",".join(row.get("blocked", [])) or "ready"
            print(f"  life {row['life']}: {row['realm']}, {row['path']}, age {row['age']:.1f}, Dao +{row['dao']}, blocked: {blocked}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
