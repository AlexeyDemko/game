import unittest
from unittest.mock import patch

from characters.character import Character
from core.engine import GameEngine
from core.situations import validate_beast_incident_context
from core.time_system import TimeSpeed
from systems.aftermath import WOUND_DEFINITIONS, apply_combat_wound
from systems.combat import CombatOutcome, CombatResult
from systems.enemies import ENEMY_ARCHETYPES, ENEMY_MOVES
from systems.random_events import EventImportance, EventType, GameEvent
from systems.power_budget import REALM_COMBAT_BANDS, realm_combat_budget
from tools.m2_report import build_report


class PowerEcologyAndSimulationGates(unittest.TestCase):
    def test_authored_m2_content_and_realm_bands(self):
        self.assertEqual(6, len(ENEMY_ARCHETYPES))
        self.assertEqual(6, len(ENEMY_MOVES))
        self.assertEqual(6, len(WOUND_DEFINITIONS))
        for stage, (lower, upper) in REALM_COMBAT_BANDS.items():
            self.assertEqual(lower, realm_combat_budget(stage, 1))
            self.assertEqual(upper, realm_combat_budget(stage, 9))
            if stage > 1:
                self.assertGreater(lower, REALM_COMBAT_BANDS[stage - 1][1])

    def test_ecological_population_does_not_scale_with_player(self):
        engine = GameEngine()
        self.assertTrue(engine.initialize(seed="m2-ecology", selected_bonuses=[], db_path=":memory:"))
        try:
            danger = next(place for place in engine.world.places if place.kind == "danger")
            population = danger.enemy_populations[0]
            before = engine._beast_combatant(population["definition_id"], population["population_id"])
            engine.player.cultivation.stage = 5
            engine.player.cultivation.sublevel = 9
            after = engine._beast_combatant(population["definition_id"], population["population_id"])

            self.assertAlmostEqual(population["budget"], before.prepared_power, places=1)
            self.assertEqual(before.prepared_power, after.prepared_power)
            self.assertEqual(before.attack, after.attack)
            self.assertEqual(before.max_hp, after.max_hp)
            self.assertEqual(before.definition_id, after.definition_id)
        finally:
            engine.shutdown()

    def test_ten_thousand_duel_gate_and_forecast_calibration(self):
        report = build_report(total_samples=10_000)
        self.assertEqual(10_000, report["combatMatrix"]["totalSamples"])
        self.assertTrue(report["combatMatrix"]["allGatesPass"], report["combatMatrix"])
        self.assertTrue(report["forecastCalibration"]["passes"], report["forecastCalibration"])
        self.assertTrue(all(report["pendingContract"].values()), report["pendingContract"])
        self.assertTrue(report["naturalEncounterReachability"]["passes"])


class PendingCombatIntegration(unittest.TestCase):
    def setUp(self):
        self.engine = GameEngine()
        self.assertTrue(self.engine.initialize(seed="m2-pending-tests", selected_bonuses=[], db_path=":memory:"))
        for choice in ("save_slate", "warn_lines", "continue", "method.five_elements.fragmented"):
            self.assertTrue(self.engine.respond_to_prologue(choice)[0])

    def tearDown(self):
        self.engine.shutdown()

    def move_to_danger(self):
        danger = next(place for place in self.engine.world.places if place.kind == "danger")
        self.engine.player.current_place_id = danger.id
        self.engine.player.region_id = danger.region_id
        return danger

    def test_player_combat_pauses_before_hp_or_resolver_changes(self):
        self.move_to_danger()
        self.engine.start(TimeSpeed.X8)
        hp_before = self.engine.player.hp
        accepted, _message = self.engine.debug_force_combat_incident()

        self.assertTrue(accepted)
        self.assertTrue(self.engine.get_pending_combat())
        self.assertEqual(TimeSpeed.PAUSED, self.engine.time_system.speed)
        self.assertEqual(hp_before, self.engine.player.hp)
        self.assertEqual([], self.engine.get_player_battles())
        self.assertFalse(self.engine.set_speed(TimeSpeed.X1))

        success, _summary, battle_id = self.engine.respond_to_combat("engage")
        self.assertTrue(success)
        self.assertIsNotNone(battle_id)
        self.assertEqual({}, self.engine.get_pending_combat())
        self.assertEqual(TimeSpeed.X8, self.engine.time_system.speed)
        battle = self.engine.get_player_battle(battle_id)
        self.assertTrue(battle["incident_id"])
        self.assertTrue(battle["situation_id"])
        self.assertTrue(battle["replay_link"])
        self.assertTrue(battle["aftermath"]["topCauses"])
        self.assertIn("law", battle["aftermath"])
        self.assertTrue(all(row.get("ruleId") for row in battle["log"] if row.get("damage", 0) > 0))
        self.assertTrue(all(row.get("breakdown") for row in battle["log"] if row.get("damage", 0) > 0))
        self.assertTrue(all(row.get("incident_id") for row in self.engine.get_player_battles()))
        record = next(row for row in self.engine.situation_director.records if row.situation_id == battle["situation_id"])
        self.assertTrue(record.contract_complete)

    def test_local_beast_source_remains_valid_after_tick_zero(self):
        self.move_to_danger()
        # Set the fixture clock without running unrelated event rolls; this test
        # isolates the provenance timestamp contract itself.
        self.engine.time_system._current_tick = 30
        self.engine.time_system._game_hours = 30
        _qi, context = self.engine._get_player_region_context()

        self.assertEqual(30, context["current_tick"])
        self.assertTrue(validate_beast_incident_context(context).allowed)
        accepted, _message = self.engine.debug_force_combat_incident()
        self.assertTrue(accepted)

    def test_successful_withdrawal_resolves_without_a_hidden_battle(self):
        self.move_to_danger()
        self.engine.start(TimeSpeed.X4)
        accepted, _message = self.engine.debug_force_combat_incident()
        self.assertTrue(accepted)
        self.engine._pending_combat.escape_chance = 1.0

        success, summary, battle_id = self.engine.respond_to_combat("withdraw")

        self.assertTrue(success)
        self.assertIn("withdrew", summary)
        self.assertIsNone(battle_id)
        self.assertEqual([], self.engine.get_player_battles())
        self.assertEqual({}, self.engine.get_pending_combat())
        self.assertEqual(TimeSpeed.X4, self.engine.time_system.speed)

    def test_city_duel_is_first_blood_with_witnessed_law_aftermath(self):
        city = next(place for place in self.engine.world.places if place.kind == "city")
        target = next(npc for npc in self.engine.world.npcs if npc.is_alive)
        self.engine.player.current_place_id = city.id
        self.engine.player.region_id = city.region_id
        target.current_place_id = city.id
        target.region_id = city.region_id
        _, context = self.engine._get_player_region_context()
        payload = {
            **context,
            "sources": context["situation_sources"],
            "target_id": target.id,
            "target_stable_id": target.stable_id,
            "other_character_id": target.id,
            "opponent_kind": "cultivator",
            "resolution_system": "combat",
            "cause": "a supervised dispute under the city guard's authority",
            "cause_ids": ["cause:m2_city_duel"],
            "stakes": "public standing, not either participant's life",
            "consequences": ["relationship_change", "testimony"],
        }
        event = GameEvent(
            EventType.COMBAT,
            "Supervised Challenge",
            f"{target.name} requested a duel to first blood.",
            target.name,
            EventImportance.IMPORTANT,
            self.engine.current_tick,
            payload,
        )
        self.engine.start(TimeSpeed.X2)
        with self.engine.domain_scope("test.m2.city_duel"):
            self.assertTrue(self.engine._publish_procedural_event(event, allow_chain_start=False))
        pending = self.engine.get_pending_combat()
        self.assertEqual("first_blood", pending["objective"])
        self.assertGreater(pending["witnessCount"], 0)
        self.assertTrue(next(row for row in pending["choices"] if row["id"] == "call_aid")["eligible"])

        success, _summary, battle_id = self.engine.respond_to_combat("engage")
        self.assertTrue(success)
        battle = self.engine.get_player_battle(battle_id)
        self.assertEqual("first_blood", battle["objective"])
        self.assertEqual([], battle["casualties"])
        self.assertTrue(battle["surrendered"])
        self.assertTrue(battle["aftermath"]["law"]["supervised"])
        self.assertFalse(battle["aftermath"]["law"]["crime"])
        self.assertTrue(self.engine.player.is_alive)
        self.assertTrue(target.is_alive)

    def test_lethal_beast_casualty_closes_incident_then_enters_rebirth(self):
        self.move_to_danger()
        self.engine.start(TimeSpeed.X4)
        accepted, _message = self.engine.debug_force_combat_incident()
        self.assertTrue(accepted)

        def lethal_outcome(player, beast, objective="defeat"):
            player.current_hp = 0
            return CombatOutcome(
                winner=beast.character_id,
                result_type=CombatResult.DEFEAT,
                turns=3,
                casualties=[player.character_id],
                objective=objective,
            )

        with (
            patch.object(self.engine.combat_system, "resolve_duel", side_effect=lethal_outcome),
            patch("core.engine.PLAYER_BEAST_LETHALITY_CHANCE", 1.0),
        ):
            success, _summary, battle_id = self.engine.respond_to_combat("engage")

        self.assertTrue(success)
        self.assertIsNotNone(battle_id)
        self.assertEqual({}, self.engine.get_pending_combat())
        self.assertTrue(self.engine.get_rebirth_state()["pending"])
        self.assertFalse(self.engine.player.is_alive)
        self.assertEqual(TimeSpeed.PAUSED, self.engine.time_system.speed)
        battle = self.engine.get_player_battle(battle_id)
        self.assertFalse(battle["aftermath"]["law"]["stateChanged"])
        self.assertIn("ended the incarnation", battle["aftermath"]["summary"])


class WoundAndDamageContracts(unittest.TestCase):
    def test_wound_survives_character_round_trip_and_recovers_with_time(self):
        character = Character(id=9, stable_id="actor_wound_test", name="Tester")
        rng = __import__("random").Random(7)
        wound = apply_combat_wound(character, rng, "battle_test", 4, severity="moderate")
        restored = Character.from_dict(character.to_dict())

        self.assertEqual(wound["wound_id"], restored.wounds[0]["wound_id"])
        remaining = restored.wounds[0]["remaining_ticks"]
        restored.age_tick(remaining)
        self.assertEqual([], restored.wounds)


if __name__ == "__main__":
    unittest.main()
