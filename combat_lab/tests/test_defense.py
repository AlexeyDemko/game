"""Prices, defensive reactions and concrete counters, without Qt or the world."""

import json
import unittest

from combat_lab.duel import engine, replay, schools
from combat_lab.duel.setup import Side


class Exchange:
    """Resolve chosen actions in isolation; the public duel tests cover scheduling."""

    def __init__(self, attack="body", defense="body", seed="contact"):
        self.attacker = engine.make_fighter("left", "А", attack, (), resource_bonus=100)
        self.defender = engine.make_fighter("right", "Б", defense, (), resource_bonus=100)
        self.rolls = engine._Rolls(seed)
        self.events = []

    def add(self, kind, actor, **extra):
        self.events.append(dict(type=kind, actor=actor.fighter_id if actor else "", **extra))

    def attack(self, move):
        engine._perform(self.attacker, self.defender, schools.move(move), self.rolls, self.add)

    def defend(self, move):
        engine._perform(self.defender, self.attacker, schools.move(move), self.rolls, self.add)

    def end(self):
        for fighter in (self.attacker, self.defender):
            engine._end_of_exchange(fighter, 1, self.add)

    def impacts(self):
        return [e for e in self.events if e["type"] in {"hit", "block", "dodge"} and e["actor"] == "left"]


class DefenseRulesTests(unittest.TestCase):
    def test_block_reduces_two_hits_after_armor_and_pays_per_contact(self):
        normal, protected = Exchange(), Exchange()
        protected.defend("block")
        protected.attack("triple_fist")
        normal.attack("triple_fist")
        hits = protected.impacts()
        self.assertEqual([e["type"] for e in hits], ["block", "block", "hit"])
        for at in range(2):
            self.assertAlmostEqual(hits[at]["damage"], normal.impacts()[at]["damage"] * 0.3, delta=0.1)
            self.assertGreater(hits[at]["blockAbsorbed"], 0)
        self.assertEqual(hits[2]["damage"], normal.impacts()[2]["damage"])
        self.assertEqual(protected.defender.breath, protected.defender.max_breath - 6 - 12 - 12)
        self.assertEqual(protected.defender.defense_charges, 0)

    def test_dodge_avoids_damage_guard_spending_and_grapple_debuff(self):
        ex = Exchange()
        ex.defend("dodge")
        before = ex.defender.guard
        ex.attack("bone_lock")
        self.assertEqual(ex.impacts()[0]["type"], "dodge")
        self.assertEqual(ex.defender.hp, ex.defender.max_hp)
        self.assertEqual(ex.defender.guard, before)
        self.assertEqual(ex.defender.stun, 0)
        self.assertEqual(ex.defender.breath, ex.defender.max_breath - 8 - 6)
        self.assertFalse(any(e["type"] == "breath" for e in ex.events))

    def test_dodge_only_avoids_first_of_three_fists(self):
        ex = Exchange()
        ex.defend("dodge")
        ex.attack("triple_fist")
        self.assertEqual([e["type"] for e in ex.impacts()], ["dodge", "hit", "hit"])
        self.assertEqual(sum(e.get("breathDamage", 0) for e in ex.impacts()), 8)

    def test_homing_swords_ignore_but_do_not_consume_a_dodge(self):
        ex = Exchange(attack="qi")
        ex.defend("dodge")
        ex.attack("sword_fan")
        self.assertEqual([e["type"] for e in ex.impacts()], ["hit"] * 3)
        self.assertEqual(ex.defender.defense_charges, 1)
        ex.attack("jade_needle")
        self.assertEqual(ex.impacts()[-1]["type"], "dodge")

    def test_homing_swords_can_still_be_blocked(self):
        ex = Exchange(attack="qi")
        ex.defend("block")
        ex.attack("sword_fan")
        self.assertEqual([e["type"] for e in ex.impacts()], ["block", "block", "hit"])

    def test_guard_break_also_breaks_block_but_dodge_avoids_it(self):
        for defense in ("block", "dodge"):
            with self.subTest(defense=defense):
                ex = Exchange(attack="blood")
                ex.defend(defense)
                before = ex.defender.guard
                ex.attack("boiling_step")
                if defense == "block":
                    self.assertEqual(ex.impacts()[0]["type"], "hit")
                    self.assertTrue(any(e["type"] == "defense_break" for e in ex.events))
                    self.assertLess(ex.defender.guard, before)
                else:
                    self.assertEqual(ex.impacts()[0]["type"], "dodge")
                    self.assertEqual(ex.defender.guard, before)

    def test_exhausted_or_stunned_fighter_cannot_react(self):
        for defense in ("block", "dodge"):
            for state in ("exhausted", "stunned"):
                with self.subTest(defense=defense, state=state):
                    ex = Exchange()
                    ex.defend(defense)
                    if state == "exhausted":
                        ex.defender.breath = 5
                    else:
                        ex.defender.stun = 1
                    ex.attack("iron_palm")
                    self.assertEqual(ex.impacts()[0]["type"], "hit")
                    self.assertEqual(ex.defender.defense_charges, 0)
                    self.assertGreaterEqual(ex.defender.breath, 0)

    def test_defense_expires_after_two_exchanges_and_cannot_stack(self):
        for move in ("block", "dodge"):
            ex = Exchange()
            ex.defend(move)
            self.assertFalse(engine._usable(ex.defender, schools.BLOCK, ex.attacker))
            self.assertFalse(engine._usable(ex.defender, schools.DODGE, ex.attacker))
            ex.end()
            self.assertGreater(ex.defender.defense_charges, 0)
            ex.end()
            self.assertEqual(ex.defender.defense_charges, 0)
            self.assertEqual(ex.defender.defense, "")


class BellRulesTests(unittest.TestCase):
    def test_bell_gains_real_guard_then_replies_once_after_the_whole_attack(self):
        ex = Exchange()
        ex.defend("spirit_bell")
        self.assertEqual(ex.defender.guard, ex.defender.definition.guard + 14)
        self.assertEqual(ex.defender.bell_power, 8)
        ex.attack("triple_fist")
        counters = [e for e in ex.events if e["type"] == "counter_start"]
        self.assertEqual(len(counters), 1)
        last_hit = ex.events.index(ex.impacts()[-1])
        self.assertGreater(ex.events.index(counters[0]), last_hit)
        self.assertLess(ex.attacker.hp, ex.attacker.max_hp)
        self.assertEqual(ex.defender.bell_power, 0)
        ex.attack("iron_palm")
        self.assertEqual(sum(e["type"] == "counter_start" for e in ex.events), 1)

    def test_broken_or_expired_bell_cannot_reply(self):
        for expired in (True, False):
            ex = Exchange()
            ex.defend("spirit_bell")
            if expired:
                ex.end()
                ex.end()
            else:
                ex.attack("mountain_fall")  # 12 guard break, then the hit consumes the shell.
            ex.attack("iron_palm")
            self.assertFalse(any(e["type"] == "counter_start" for e in ex.events))
            self.assertEqual(ex.defender.bell_power, 0)

    def test_dead_bell_owner_does_not_retaliate(self):
        ex = Exchange()
        ex.defend("spirit_bell")
        ex.defender.hp = 1
        ex.attack("iron_palm")
        self.assertFalse(any(e["type"] == "counter_start" for e in ex.events))
        self.assertEqual(sum(e["type"] == "down" for e in ex.events), 1)

    def test_two_bells_never_recurse(self):
        ex = Exchange()
        ex.defend("spirit_bell")
        ex.attack("spirit_bell")
        ex.attack("iron_palm")
        self.assertEqual(sum(e["type"] == "counter_start" for e in ex.events), 1)

    def test_bell_reply_can_be_dodged_or_blocked(self):
        for defense in ("block", "dodge"):
            ex = Exchange()
            ex.defend("spirit_bell")
            ex.attack(defense)
            ex.attack("iron_palm")
            reply = [e for e in ex.events if e.get("moveId") == "spirit_bell"
                     and e["type"] in {"hit", "block", "dodge"}]
            self.assertEqual([e["type"] for e in reply], [defense])


class PriceAndLoadoutTests(unittest.TestCase):
    def test_new_moves_pay_both_prices_and_reserve_the_full_cooldown(self):
        for move_id in ("triple_fist", "spirit_bell", "sword_fan", "block", "dodge"):
            move = schools.move(move_id)
            ex = Exchange(attack=move.school_id or "body")
            before = ex.attacker.resource
            ex.attack(move_id)
            self.assertEqual(ex.attacker.resource, before - move.resource)
            self.assertEqual(ex.attacker.breath, ex.attacker.max_breath - move.breath)
            self.assertEqual(ex.attacker.cooldowns[move_id], move.cooldown + 1)
            for _ in range(move.cooldown):
                ex.end()
                self.assertFalse(engine._usable(ex.attacker, move, ex.defender))
            ex.end()
            self.assertTrue(engine._usable(ex.attacker, move, ex.defender))

    def test_resource_and_breath_shortage_refuse_new_moves(self):
        for move_id in ("triple_fist", "spirit_bell", "sword_fan", "block", "dodge"):
            move = schools.move(move_id)
            ex = Exchange(attack=move.school_id or "body")
            ex.attacker.breath = move.breath - 1
            self.assertFalse(engine._usable(ex.attacker, move, ex.defender))
            ex.attacker.breath = move.breath
            if move.resource:
                ex.attacker.resource = move.resource - 1
                self.assertFalse(engine._usable(ex.attacker, move, ex.defender))

    def test_fists_drain_before_the_slower_fighter_pays_for_its_plan(self):
        left = engine.make_fighter("left", "А", "body", ("triple_fist",), resource_bonus=18)
        right = engine.make_fighter("right", "Б", "body", ("stone_root",))
        right.breath = 18  # 12 lost to fists; the slower 10-breath guard is no longer affordable.
        record = engine.duel(left, right, "drain-plan")
        first = [e for e in record["events"] if e["exchange"] == 1]
        self.assertTrue(any(e["type"] == "interrupted" and e["actor"] == "right" for e in first))
        self.assertEqual([e["moveId"] for e in first if e["type"] == "move_start" and e["actor"] == "right"],
                         ["catch_breath"])
        self.assertEqual(sum(e.get("breathDamage", 0) for e in first), 12)

    def test_common_defenses_and_presets_obey_school_and_four_slot_limit(self):
        for school in schools.SCHOOLS:
            side = Side.fresh(school.definition_id)
            for move in schools.COMMON_MOVES:
                self.assertIn(move.definition_id, side.order)
            for preset in ("original", "pressure", "defense"):
                self.assertTrue(side.preset(preset))
                self.assertEqual(len(side.loadout()), 4)
                self.assertEqual(len(set(side.order)), len(side.order))
                engine.make_fighter("left", "А", side.school_id, side.loadout())
                unused = next(i for i, m in enumerate(side.order) if m not in side.used)
                self.assertFalse(side.toggle(unused))
            before = side.loadout()
            self.assertFalse(side.preset("nonexistent"))
            self.assertEqual(side.loadout(), before)

    def test_defensive_priority_casts_before_an_attack_and_recasts_after_cooldown(self):
        left = engine.make_fighter("left", "А", "body", ("block",))
        right = engine.make_fighter("right", "Б", "qi", ("jade_needle",), hp_bonus=200)
        record = engine.duel(left, right, "block-clock")
        starts = [e for e in record["events"] if e["type"] == "move_start"]
        self.assertEqual(starts[0]["moveId"], "block")
        casts = [e["exchange"] for e in starts if e["moveId"] == "block"]
        self.assertGreaterEqual(len(casts), 2)
        self.assertEqual(casts[:2], [1, 5])

    def test_lethal_first_hit_does_not_emit_phantom_followup_contacts(self):
        ex = Exchange(attack="qi")
        ex.defender.hp = 1
        ex.attack("sword_fan")
        self.assertEqual(len(ex.impacts()), 1)
        end = next(e for e in ex.events if e["type"] == "move_end")
        self.assertEqual(end["resolved"], 1)

    def test_new_records_are_deterministic_and_replay_covers_every_event(self):
        seen = set()
        def run():
            return engine.duel(engine.make_fighter("left", "А", "body", schools.BUILD_PRESETS["body"]["defense"]),
                               engine.make_fighter("right", "Б", "qi", schools.BUILD_PRESETS["qi"]["pressure"]), "new-gate")
        first, second = run(), run()
        self.assertEqual(json.dumps(first), json.dumps(second))
        for e in first["events"]:
            seen.add(e["type"])
            for side in ("left", "right"):
                self.assertIn(side + "Defense", e)
                self.assertIn(side + "Bell", e)
                self.assertGreaterEqual(e[side + "Breath"], 0)
                self.assertGreaterEqual(e[side + "Resource"], 0)
        self.assertTrue({"block", "counter_start"}.issubset(seen))
        self.assertTrue(seen.issubset(replay.DURATION))


class CombinationGateTests(unittest.TestCase):
    def test_seeded_build_matrix_covers_new_moves_without_a_universal_winner(self):
        from combat_lab.duel.combinations import compare
        report = compare(12)
        self.assertEqual(report, compare(12))
        self.assertEqual(report["fights"], 864)
        self.assertEqual(len(report["pairs"]), 36)
        for move in ("triple_fist", "sword_fan", "spirit_bell", "block", "dodge"):
            self.assertGreater(report["moves"].get(move, 0), 0)
        for event in ("block", "dodge", "counter_start", "defense_break"):
            self.assertGreater(report["events"].get(event, 0), 0)
        for build in report["builds"]:
            losses = [p["losses"] if p["first"] == build else p["wins"]
                      for p in report["pairs"] if build in (p["first"], p["second"])]
            self.assertGreater(max(losses), 12, f"{build}: no counter among the reference builds")


if __name__ == "__main__":
    unittest.main()
