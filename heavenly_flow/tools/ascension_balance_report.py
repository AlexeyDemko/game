"""Deterministic balance probe for the three Path of Ascension strategies.

This is intentionally not an optimal bot. It greedily trains whatever the next
visible breakthrough or chosen foundation asks for, making it useful for
detecting impossible gates and one overwhelmingly dominant route.
"""

from __future__ import annotations

import argparse
import tempfile
from pathlib import Path

from core.ascension.origins import SUPPORT_ART_THRESHOLD, SUPPORT_ARTS
from core.ascension.techniques import ART_COLUMNS, COLUMN_TITLES, matrix_cell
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


# Which activities a bot trains to land in a given column of the matrix. The
# bot is not optimal; it only has to prove the cell is reachable and to measure
# how long it takes, so that no column can quietly dominate the others.
COLUMN_TRAINING = {
    "pure": (),
    "alchemy": ("sweep_clinic", "gather_herbs", "herb_lore", "refine_pill", "tend_furnace"),
    "scripts": ("copy_scriptures", "collate_chapters", "seal_reading", "grind_ink", "array_stakes"),
    "yin": ("graveyard_watch", "read_names", "grave_lamp", "listen_silence", "bone_washing"),
}


def pursue_craft(model: AscensionIncrementalState, column: str, step: int) -> str | None:
    """Train the craft that decides the doctrine, but only until it is decided.

    The bot commits instead of hedging: a doctrine other than pure practice is
    bought with the early part of a life, because the cell locks at the
    Foundation and a craft learned afterwards only changes the *next* life. A
    bot that split its ticks between craft and cultivation measured neither —
    it just proved that half-hearted training reaches nothing, which is the
    design working, not a balance problem.
    """
    if column == "pure" or model.data.get("matrixCellId"):
        return None
    art, depth = model.support_art()
    if ART_COLUMNS.get(art, "pure") == column and depth >= SUPPORT_ART_THRESHOLD:
        return None
    # Walk the chain in order rather than picking the least trained bar. A craft
    # chain is gated by discoveries on its own early links, so spreading effort
    # evenly starves it: nobody ever reaches level four of gathering, the
    # apprenticeship never fires, and the whole column looks unreachable.
    chosen = None
    for activity_id in COLUMN_TRAINING[column]:
        definition = model.activity_by_id.get(activity_id)
        if not definition or not model._is_unlocked(definition):
            continue
        pool = {**model.data["resources"], **model.data["attributes"]}
        if any(pool.get(key, 0) < amount for key, amount in definition.costs.items()):
            continue
        chosen = activity_id          # самое глубокое из доступных
    return chosen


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


# The memory a life carries when it is chasing a doctrine. Craft levels die with
# the body, so without one of these the craft column is a catch-22: the cell
# locks at the Foundation, and a life deep enough in a craft to change the cell
# has no years left to reach the Foundation. The memory is how the design
# resolves it — one life learns the trade, the next is born already knowing it.
ART_COLUMNS_INVERSE = {"pure": "pure", "alchemy": "alchemy", "scripts": "scripts", "yin": "yin"}

COLUMN_MEMORY = {
    "pure": (),
    "alchemy": ("herb_knowledge", "furnace_hand"),
    "scripts": ("ink_memory",),
    "yin": ("grave_familiarity",),
}


def keep_memory(model: AscensionIncrementalState, column: str) -> None:
    for memory_id in COLUMN_MEMORY.get(column, ()):
        option = next((row for row in model.memory_options() if row["id"] == memory_id), None)
        if option and option["available"] and not option["selected"]:
            if model.toggle_memory(memory_id)[0]:
                return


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


def simulate(path_id: str, lives: int = 6, tick_seconds: float = 2.0, telemetry_path=None,
             column: str = "pure") -> list[dict]:
    clock = Clock()
    with tempfile.TemporaryDirectory() as folder:
        telemetry = None
        if telemetry_path is not None:
            from core.ascension.telemetry import SessionTelemetry
            telemetry = SessionTelemetry(Path(telemetry_path), clock=clock)
        model = AscensionIncrementalState(Path(folder) / "balance.json", clock=clock, telemetry=telemetry)
        results = []
        step = 0
        while len(results) < lives:
            # Пик Зарождающейся Души — конец пути, а не начало трёхсот лет
            # ожидания смерти. Игрок здесь перерождается, и бот обязан вести
            # себя так же: иначе отчёт о сессии показывает часовые промежутки
            # без решений, которых в живой игре не бывает.
            if not model.data["dead"] and model.breakthrough_requirements().get("atPeak"):
                model.data["dead"] = True
            if model.data["dead"]:
                summary = model.presentation()["lifeSummary"]
                contract = model.breakthrough_requirements()
                summary["blocked"] = [row["id"] for row in contract.get("requirements", []) if not row["ready"]]
                summary["cell"] = str(model.data.get("matrixCellId", ""))
                summary["realmIndex"] = model.realm_index()
                summary["elapsed"] = clock.value - 10_000.0
                results.append(summary)
                keep_memory(model, column)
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
            step += 1
            activity_id = pursue_craft(model, column, step) or choose_activity(model, path_id)
            if model.data["activeActivityId"] != activity_id:
                model.select_activity(activity_id)
            clock.value += tick_seconds
            model.advance_to()
        if telemetry is not None:
            telemetry.event("session_end")
            telemetry.flush()
        return results


def matrix_probe(lives: int) -> int:
    """How long each of the twelve cells takes, and whether any is unreachable.

    A cell is not a difficulty setting: the report prints game seconds to the
    moment the doctrine locks, so a column that is quietly three lives behind
    the others cannot hide behind the fact that it eventually arrives.
    """
    print("\nМатрица «Путь × Ремесло» — когда учение закрепляется")
    failures = 0
    for path_id, definition in PATHS.items():
        print(f"\n{definition['name']}")
        for column in ("pure", "alchemy", "scripts", "yin"):
            rows = simulate(path_id, lives=lives, column=column)
            hit = next((row for row in rows if row.get("cell")), None)
            title = COLUMN_TITLES.get(column, column)
            if hit is None:
                failures += 1
                print(f"  {title:22s} не достигнуто за {lives} жизней")
                continue
            cell = matrix_cell(path_id, ART_COLUMNS_INVERSE.get(column, "pure"))
            print(f"  {title:22s} жизнь {hit['life']}, {round(hit['elapsed']):>6} с игрового времени"
                  f"  · {cell.name if cell else hit['cell']}")
    return failures


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--lives", type=int, default=6)
    parser.add_argument("--telemetry", help="записать телеметрию прогона в этот файл")
    parser.add_argument("--matrix", action="store_true",
                        help="прогнать двенадцать клеток матрицы вместо трёх путей")
    args = parser.parse_args()
    if args.matrix:
        return 1 if matrix_probe(args.lives) else 0
    print("Path of Ascension deterministic balance probe")
    for path_id, definition in PATHS.items():
        rows = simulate(path_id, lives=args.lives, telemetry_path=args.telemetry)
        print(f"\n{definition['name']}")
        for row in rows:
            blocked = ",".join(row.get("blocked", [])) or "ready"
            print(f"  life {row['life']}: {row['realm']}, {row['path']}, age {row['age']:.1f}, Dao +{row['dao']}, blocked: {blocked}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
