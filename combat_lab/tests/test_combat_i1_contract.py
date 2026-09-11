"""Golden contract for the production MeCultivate resolver used by Combat Lab."""

from __future__ import annotations

import hashlib
import inspect
import json
import unittest

from combat_lab.duel import engine as lab_engine
from combat_lab.duel import schools as lab_schools
from combat_lab.duel.combinations import compare
from combat_lab.duel.setup import Side
from heavenly_flow.core.mecultivate import combat_resolver
from heavenly_flow.core.mecultivate.definitions import combat_forms


MATRIX_DIGEST = "17b0586c25bfa78543efa33ba3baeddbfd05636f331e5651cfa3a05e60cca109"
PRESET_DIGESTS = {
    "blood/defense": "35f32663a4edc67da08dabe49cac946aab9c0a5a2d8c4f6a58de7e122a7a4e16",
    "blood/original": "7abec8370f5a019eb05103afc9c2a435a1954210d896178dbb01db8e56087c03",
    "blood/pressure": "beba4a2613f026ee876bf92df8ebe82137bbabe93e497152d0ea903683ef1303",
    "body/defense": "d89c0805594922f5a0ef576b7edde39f703f76511e0fbee8e312c4a41da6da94",
    "body/original": "276d6da8a296d963525016e0fac22d5caef107ee9191dfe99327dc5757d5c303",
    "body/pressure": "56201c661309b61575f47149af3f6a79ec8ae2cffa3f1ca52e32d244404d3286",
    "qi/defense": "b7e3779acf7c0046da8b2b67c5cec87de9caa5fd88888b35c205d2347e384a6b",
    "qi/original": "d83dda9fdd6098806e81b1c233161d834339960587883412e174024bc4798ea0",
    "qi/pressure": "61db6053b37253106bcfece6a6232fd95019ec1f3c880227c678079724b46774",
}
CASE_DIGESTS = {
    "bell": "752fb7c4c080fe90d5ebcf3c5f3985956b1a6d576bf2b62bb74b5b6111104451",
    "block": "9122a756d24b2c4ab2d9c5d19eeeefe2b8d829050e37f9ef5c9aaee180a4e53a",
    "dodge": "be924f1161d9088e437209a37d1c14d12a28fa905a3273919c188e7047f454eb",
    "early_knockout": "85fa8e6b6e03474b8d100cc89642bddccae8412d722e9e0ae2d8427be02b6d2b",
    "pierce": "f0785807826d4cd0e02414b1b5535a667431a91b886487145310f1bb3e281022",
    "series": "4740e30cb04ebac5b20976740177e9a906c4c2729ca0f03e0f4ac833ab91fdbe",
}
EXPECTED_BUILD_LOADOUTS = {
    "body/original": ["mountain_fall", "bone_lock", "stone_root", "iron_palm"],
    "body/pressure": ["triple_fist", "bone_lock", "stone_root", "iron_palm"],
    "body/defense": ["spirit_bell", "bone_lock", "block", "iron_palm"],
    "qi/original": ["empty_gate", "five_step_wind", "still_barrier", "jade_needle"],
    "qi/pressure": ["sword_fan", "still_barrier", "five_step_wind", "jade_needle"],
    "qi/defense": ["dodge", "still_barrier", "sword_fan", "jade_needle"],
    "blood/original": ["crimson_verdict", "blood_lash", "boiling_step", "red_claw"],
    "blood/pressure": ["crimson_verdict", "blood_lash", "boiling_step", "red_claw"],
    "blood/defense": ["blood_lash", "boiling_step", "dodge", "red_claw"],
}


def _digest(value: object) -> str:
    payload = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _preset_records() -> tuple[dict[str, list[str]], dict[str, dict]]:
    builds: dict[str, list[str]] = {}
    records: dict[str, dict] = {}
    for school_id in (combat_forms.BODY, combat_forms.QI, combat_forms.BLOOD):
        for preset in ("original", "pressure", "defense"):
            key = f"{school_id}/{preset}"
            side = Side.fresh(school_id)
            side.preset(preset)
            builds[key] = list(side.loadout())
            records[key] = combat_resolver.duel(
                combat_resolver.make_fighter("left", "Л", school_id, side.loadout()),
                combat_resolver.make_fighter("right", "П", school_id, side.loadout()),
                f"golden-preset-{key}",
            )
    return builds, records


def _case_records() -> dict[str, dict]:
    make = combat_resolver.make_fighter
    duel = combat_resolver.duel
    cases = {
        "series": duel(
            make("left", "Л", "body", ("triple_fist", "iron_palm"), resource_bonus=100),
            make("right", "П", "body", ("iron_palm",), hp_bonus=100),
            "golden-series",
        ),
        "block": duel(
            make("left", "Л", "qi", ("sword_fan", "jade_needle"), resource_bonus=100),
            make("right", "П", "body", ("block", "iron_palm"), resource_bonus=100),
            "golden-block",
        ),
        "dodge": duel(
            make("left", "Л", "qi", ("sword_fan", "jade_needle"), resource_bonus=100),
            make("right", "П", "body", ("dodge", "iron_palm"), resource_bonus=100),
            "golden-dodge",
        ),
        "pierce": duel(
            make("left", "Л", "qi", ("jade_needle",), resource_bonus=100),
            make("right", "П", "body", ("stone_root", "iron_palm"), resource_bonus=100),
            "golden-pierce",
        ),
        "bell": duel(
            make("left", "Л", "qi", ("jade_needle",), resource_bonus=100),
            make("right", "П", "body", ("spirit_bell", "iron_palm"), resource_bonus=100),
            "golden-bell",
        ),
    }
    left = make("left", "Л", "body", ("iron_palm",))
    right = make("right", "П", "blood", ("red_claw",))
    right.hp = 1
    cases["early_knockout"] = duel(left, right, "golden-early-knockout")
    return cases


class CombatI1ContractTests(unittest.TestCase):
    def test_lab_reads_production_objects_instead_of_copying_rules(self):
        self.assertIs(lab_engine.duel, combat_resolver.duel)
        self.assertIs(lab_engine.Fighter, combat_resolver.Fighter)
        self.assertIs(lab_schools.MoveDefinition, combat_forms.MoveDefinition)
        self.assertIs(lab_schools.MOVES, combat_forms.MOVES)

    def test_production_modules_do_not_depend_on_lab_or_qt(self):
        for module in (combat_forms, combat_resolver):
            source = inspect.getsource(module)
            self.assertNotIn("combat_lab", source)
            self.assertNotIn("PySide", source)

    def test_nine_reference_loadouts_and_records_are_frozen(self):
        builds, records = _preset_records()
        self.assertEqual(EXPECTED_BUILD_LOADOUTS, builds)
        self.assertEqual(PRESET_DIGESTS,
                         {key: _digest(value) for key, value in sorted(records.items())})

    def test_full_2880_fight_matrix_is_frozen(self):
        report = compare(40)
        self.assertEqual(2880, report["fights"])
        self.assertEqual(MATRIX_DIGEST, _digest(report))

    def test_key_rule_records_are_frozen(self):
        records = _case_records()
        self.assertEqual(CASE_DIGESTS,
                         {key: _digest(value) for key, value in sorted(records.items())})

    def test_every_golden_record_obeys_the_semantic_event_contract(self):
        _builds, presets = _preset_records()
        records = list(presets.values()) + list(_case_records().values())
        for record in records:
            with self.subTest(seed=record["seed"]):
                self.assertEqual((), combat_resolver.validate_record(record))
                json.dumps(record, ensure_ascii=False)
        seen = {event["type"] for record in records for event in record["events"]}
        self.assertTrue({
            "move_start", "hit", "block", "dodge", "guard", "resource",
            "move_end", "down", "finish",
        }.issubset(seen))


if __name__ == "__main__":
    unittest.main()
