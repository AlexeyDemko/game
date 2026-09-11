"""Стенд боя: воспроизводимость, границы подготовки и осмысленность серии."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

if str(Path(__file__).resolve().parents[2]) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from combat_lab.lab_core import (  # noqa: E402
    EnemySetup, HeroSetup, Plan, batch, enemies, fight, known_techniques,
    make_build, objectives, preparation, stances, vessels,
)

BONES = HeroSetup(vessel_id="bones", body=70, stored=40, scars=2,
                  technique_ids=("iron_stance",))
DANTIAN = HeroSetup(vessel_id="dantian", body=70, stored=60,
                    technique_ids=("thread_of_qi",))
BLOOD = HeroSetup(vessel_id="blood", body=70, stored=30,
                  technique_ids=("red_rush",))


class SetupTests(unittest.TestCase):
    def test_every_vessel_can_be_assembled(self):
        for setup in (BONES, DANTIAN, BLOOD):
            with self.subTest(vessel=setup.vessel_id):
                build = make_build(setup)
                self.assertEqual(build.vessel_id, setup.vessel_id)
                self.assertEqual(build.loop.stored, setup.stored)
                self.assertEqual(build.loop.scars, setup.scars)

    def test_preparation_explains_every_refusal(self):
        cold = HeroSetup(vessel_id="blood", stored=0, technique_ids=("red_rush",))
        rows = preparation(cold)["techniques"]
        self.assertTrue(rows)
        for row in rows:
            with self.subTest(technique=row["id"]):
                if not row["available"]:
                    self.assertTrue(row["reason"])

    def test_the_bench_lists_only_real_game_content(self):
        self.assertEqual([row["id"] for row in vessels()],
                         ["dantian", "bones", "blood"])
        self.assertEqual([row["id"] for row in stances()],
                         ["cautious", "balanced", "aggressive"])
        self.assertEqual([row["id"] for row in objectives()],
                         ["defeat", "break_through", "hold_ground", "withdraw"])
        self.assertTrue(any(row["combat"] for row in known_techniques("bones")))

    def test_enemy_presets_are_complete(self):
        for row in enemies():
            with self.subTest(enemy=row["id"]):
                for key in ("hp", "attack", "defense", "speed"):
                    self.assertIn(key, row["stats"])
                self.assertTrue(row["note"])


class FightTests(unittest.TestCase):
    def test_one_seed_gives_one_fight(self):
        plan = Plan("balanced", "defeat", ("iron_stance",))
        first = fight(BONES, EnemySetup(), plan, "same")
        second = fight(BONES, EnemySetup(), plan, "same")
        self.assertEqual(first["events"], second["events"])
        self.assertEqual(first["result"], second["result"])

    def test_different_seeds_may_differ(self):
        plan = Plan("balanced", "defeat", ())
        weak = HeroSetup(vessel_id="bones", body=45, stored=0, scars=0)
        logs = {json.dumps(fight(weak, EnemySetup(), plan, f"s{index}")["events"],
                           ensure_ascii=False)
                for index in range(6)}
        self.assertGreater(len(logs), 1)

    def test_the_record_is_serializable_and_typed(self):
        record = fight(BONES, EnemySetup(), Plan(), "json")
        json.dumps(record, ensure_ascii=False)
        self.assertEqual(record["schemaVersion"], 2)
        for key in ("result", "resultTitle", "turns", "heroHp", "enemyHp", "events"):
            self.assertIn(key, record)
        for event in record["events"]:
            for key in ("sequence", "exchange", "type", "text"):
                self.assertIn(key, event)

    def test_an_unavailable_technique_is_refused_not_ignored(self):
        cold = HeroSetup(vessel_id="blood", stored=0, technique_ids=("red_rush",))
        with self.assertRaises(ValueError):
            fight(cold, EnemySetup(), Plan("balanced", "defeat", ("red_rush",)), "cold")

    def test_withdraw_never_ends_in_a_won_field(self):
        record = fight(BONES, EnemySetup(), Plan("cautious", "withdraw", ()), "run")
        self.assertIn(record["result"], {"retreat", "defeat", "draw"})

    def test_hold_ground_never_retreats(self):
        record = fight(BONES, EnemySetup(), Plan("balanced", "hold_ground", ()), "hold")
        self.assertNotEqual(record["result"], "retreat")

    def test_the_replay_ends_with_a_finish_event(self):
        record = fight(BONES, EnemySetup(), Plan(), "finish")
        self.assertEqual(record["events"][-1]["type"], "finish")
        self.assertEqual(record["events"][0]["type"], "enter")


class BatchTests(unittest.TestCase):
    def test_a_batch_counts_every_run(self):
        summary = batch(BONES, EnemySetup(), Plan(), "batch", 12).as_dict()
        self.assertEqual(summary["runs"], 12)
        self.assertEqual(sum(summary["results"].values()), 12)
        self.assertGreater(summary["avgTurns"], 0)

    def test_a_batch_is_reproducible(self):
        first = batch(BONES, EnemySetup(), Plan(), "b", 10).as_dict()
        second = batch(BONES, EnemySetup(), Plan(), "b", 10).as_dict()
        self.assertEqual(first, second)

    def test_the_bench_can_show_a_losing_matchup(self):
        """Стенд обязан уметь показать проигрыш, иначе он бесполезен."""
        weak = HeroSetup(vessel_id="bones", body=40, stored=0, scars=0, injured=True)
        summary = batch(weak, EnemySetup("sect_disciple"), Plan(), "hard", 20).as_dict()
        self.assertGreater(summary["results"].get("defeat", 0)
                           + summary["results"].get("retreat", 0), 0)


if __name__ == "__main__":
    unittest.main()
