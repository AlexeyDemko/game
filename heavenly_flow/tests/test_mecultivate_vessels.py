"""B2b: три вместилища как три разных способа производства и хранения силы.

Проверяется не величина чисел, а поведение: чем кормится вместилище, что с ним
делает изъян и различаются ли три сборки действиями игрока.
"""

from __future__ import annotations

import unittest

from core.mecultivate import prototype_content as content
from core.mecultivate.cultivation import BuildRuntime
from core.mecultivate.flaw_rules import (
    CONTINUOUS_LIMIT_DAYS,
    DevouringBloodRule,
    EmptyQiSeaRule,
    TornMeridiansRule,
)
from core.mecultivate import situations
from core.mecultivate.prototype_state import PrototypeState
from core.mecultivate.vessel_loops import (
    HEAT_WINDOW_DAYS,
    LoopContext,
    STOKE_SUPPLIES,
    make_loop,
)
from tools.mecultivate_vessel_report import SCENARIOS


def day(loop, **kwargs):
    return loop.advance(LoopContext(**kwargs), 1.0)


def answer_situation(state) -> bool:
    """Ответить на свободный случай исходом по умолчанию (`fallback`)."""
    notice = state.notice or {}
    if notice.get("kind") != "situation":
        return False
    definition = situations.situation(notice.get("situationId", ""))
    if definition is None:
        return False
    state.resolve_decision(situations.fallback_choice(definition, state).choice_id)
    return True


class DantianLoopTests(unittest.TestCase):
    def setUp(self) -> None:
        self.loop = make_loop("dantian")

    def test_qi_grows_only_while_cultivating_in_a_place_of_power(self):
        day(self.loop, moving=True, terrain="road")
        day(self.loop, activity_kind="talk", at_power_site=True)
        day(self.loop, activity_kind="cultivation", at_power_site=False)
        self.assertEqual(self.loop.stored, 0.0)

        day(self.loop, activity_kind="cultivation", at_power_site=True)
        self.assertGreater(self.loop.stored, 0.0)

    def test_stored_qi_is_spent_deliberately(self):
        for _ in range(20):
            day(self.loop, activity_kind="cultivation", at_power_site=True)
        before = self.loop.stored
        days, note = self.loop.channel()
        self.assertGreater(days, 0)
        self.assertLess(self.loop.stored, before)
        self.assertTrue(note)

    def test_an_empty_dantian_gives_nothing_to_combat(self):
        self.assertEqual(self.loop.combat_bonus(), {})
        for _ in range(20):
            day(self.loop, activity_kind="cultivation", at_power_site=True)
        self.assertIn("attack", self.loop.combat_bonus())


class BonesLoopTests(unittest.TestCase):
    def setUp(self) -> None:
        self.loop = make_loop("bones")

    def test_the_road_grows_nothing_and_rough_ground_does(self):
        day(self.loop, moving=True, terrain="road")
        day(self.loop, activity_kind="cultivation", at_power_site=True)
        self.assertEqual(self.loop.stored, 0.0)

        day(self.loop, moving=True, terrain="hills")
        self.assertGreater(self.loop.stored, 0.0)

    def test_a_healed_wound_becomes_capacity(self):
        before = self.loop.stored
        effect = self.loop.on_wound_healed()
        self.assertEqual(self.loop.scars, 1)
        self.assertGreater(self.loop.stored, before)
        self.assertTrue(effect.notes)

    def test_bones_carry_the_body_into_combat(self):
        self.assertEqual(self.loop.combat_bonus().get("hp", 0), 0)
        for _ in range(10):
            day(self.loop, moving=True, terrain="land")
        self.assertGreater(self.loop.combat_bonus()["hp"], 0)


class BloodLoopTests(unittest.TestCase):
    def setUp(self) -> None:
        self.loop = make_loop("blood")

    def test_nothing_accumulates_by_itself(self):
        for kind in ("", "talk", "cultivation"):
            day(self.loop, activity_kind=kind, at_power_site=True, moving=True, terrain="hills")
        self.assertEqual(self.loop.stored, 0.0)

    def test_stoking_costs_supplies_and_body(self):
        effect, ok = self.loop.stoke(supplies=STOKE_SUPPLIES, body=100)
        self.assertTrue(ok)
        self.assertLess(effect.supplies_delta, 0)
        self.assertLess(effect.body_delta, 0)
        self.assertGreater(self.loop.stored, 0.0)

        poor, ok = make_loop("blood").stoke(supplies=1, body=100)
        self.assertFalse(ok)
        self.assertTrue(poor.notes)

    def test_heat_cannot_be_hoarded_and_leaves_completely(self):
        self.loop.stoke(supplies=99, body=100)
        notes = []
        for _ in range(HEAT_WINDOW_DAYS + 1):
            notes.extend(day(self.loop).notes)
        self.assertEqual(self.loop.stored, 0.0)
        self.assertTrue(notes, "остывание должно быть замечено игроком")

    def test_heat_pays_for_speed_while_it_lasts(self):
        self.loop.stoke(supplies=99, body=100)
        effect = day(self.loop, moving=True, terrain="road")
        self.assertGreater(effect.speed_factor, 1.0)
        self.assertLess(self.loop.stored, 30.0)


class FlawRuleTests(unittest.TestCase):
    def test_the_empty_sea_never_lets_qi_stay(self):
        loop = make_loop("dantian")
        for _ in range(10):
            day(loop, activity_kind="cultivation", at_power_site=True)
        self.assertGreater(loop.stored, 0)

        rule = EmptyQiSeaRule()
        effect = rule.advance(LoopContext(), 1.0, loop)
        self.assertEqual(loop.stored, 0.0)
        self.assertTrue(effect.notes)

    def test_torn_meridians_tear_on_continuity_and_forgive_a_break(self):
        rule = TornMeridiansRule()
        context = LoopContext(moving=True)
        cost = 0
        notes = []
        for _ in range(int(CONTINUOUS_LIMIT_DAYS) + 1):
            effect = rule.advance(context, 1.0)
            cost += effect.body_delta
            notes.extend(effect.notes)
        self.assertEqual(rule.tears, 1)
        self.assertLess(cost, 0)
        self.assertTrue(notes)
        self.assertGreater(rule.injury_days(), 0)

        patient = TornMeridiansRule()
        for _ in range(int(CONTINUOUS_LIMIT_DAYS) * 3):
            patient.advance(context, 1.0)
            patient.on_action_changed()
        self.assertEqual(patient.tears, 0)

    def test_devouring_blood_charges_for_every_spent_heat(self):
        rule = DevouringBloodRule()
        rule.on_resource_spent(30.0)
        self.assertGreater(rule.debt, 0)

        fed = rule.advance(LoopContext(supplies=50), 1.0)
        self.assertLess(fed.supplies_delta, 0)
        self.assertEqual(fed.body_delta, 0)

        starving = DevouringBloodRule()
        starving.on_resource_spent(30.0)
        bitten = starving.advance(LoopContext(supplies=0), 1.0)
        self.assertLess(bitten.body_delta, 0)
        self.assertTrue(bitten.notes)


class VesselInRunTests(unittest.TestCase):
    def test_the_vessel_reaches_combat_stats_and_the_flaw_takes_its_cut(self):
        state = PrototypeState(seed="b2b-combat")
        state.choose_flaw("devouring_blood")
        state.reveal_vessel("blood")
        state.choose_vessel("blood")
        plain = state.hero_stats()["attack"]

        state.stoke_blood()
        hot = state.hero_stats()["attack"]
        self.assertGreater(hot, plain)

        spent, note = state.build.spend_for_combat()
        self.assertGreater(spent, 0)
        self.assertTrue(note)
        self.assertGreater(state.build.rule.debt, 0)

    def test_a_run_without_a_vessel_is_unchanged(self):
        state = PrototypeState(seed="b2b-none")
        self.assertEqual(state.build.combat_bonus(), {})
        self.assertEqual(state.build.vessel_view(), {})

    def test_bones_grow_from_the_hard_road_inside_a_real_run(self):
        state = PrototypeState(seed="b2b-bones-run")
        state.reveal_vessel("bones")
        state.choose_vessel("bones")
        state.dismiss_notice()
        state.set_paused(False)
        state.set_destination(0.300, 0.480)          # прочь с дороги
        for _ in range(40):
            state.advance(1.0)
            if state.paused:
                state.dismiss_notice()
                state.set_paused(False)
        self.assertGreater(state.build.loop.stored, 0.0)
        self.assertIn("stored", state.presentation()["vessel"])


class ScenarioTests(unittest.TestCase):
    """Три коротких сценария различаются действиями, а не коэффициентом."""

    def test_the_three_builds_act_differently(self):
        signatures = {}
        for name, scenario in SCENARIOS.items():
            state, profile = scenario()
            signatures[name] = set(profile.signature())
            self.assertLess(state.day, 900, name)

        self.assertEqual(len(signatures), 3)
        for first in signatures:
            for second in signatures:
                if first < second:
                    self.assertNotEqual(signatures[first], signatures[second],
                                        f"{first} и {second} играются одинаково")

        self.assertIn("stokes", signatures["blood"])
        self.assertNotIn("stokes", signatures["bones"])
        self.assertIn("travel_days_offroad", signatures["bones"])
        self.assertNotIn("travel_days_offroad", signatures["blood"])
        self.assertIn("qi_channels", signatures["dantian"])

    def test_every_scenario_produces_its_own_resource(self):
        resources = {}
        for name, scenario in SCENARIOS.items():
            state, _ = scenario()
            view = state.build.vessel_view()
            resources[name] = view["resource"]
            self.assertGreater(view["producedDays"], 0, name)
        self.assertEqual(len(set(resources.values())), 3)

    def test_scenarios_are_deterministic(self):
        for name, scenario in SCENARIOS.items():
            first, _ = scenario()
            second, _ = scenario()
            self.assertEqual(first.snapshot(), second.snapshot(), name)


class ContentTests(unittest.TestCase):
    def test_cultivation_activities_are_a_named_set_not_a_guess(self):
        known = {row.definition_id for row in content.ACTIVITIES}
        for activity_id in content.CULTIVATION_ACTIVITIES:
            self.assertIn(activity_id, known, activity_id)

    def test_every_slice_vessel_has_a_loop(self):
        from core.mecultivate import definitions
        for vessel in definitions.VESSELS:
            runtime = BuildRuntime(flaw_id="empty_qi_sea")
            runtime.reveal_vessel(vessel.definition_id)
            self.assertIsNotNone(make_loop(vessel.definition_id), vessel.definition_id)


if __name__ == "__main__":
    unittest.main()
