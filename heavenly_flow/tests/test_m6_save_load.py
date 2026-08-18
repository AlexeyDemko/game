import json
import os
import sqlite3
import tempfile
import unittest
import zlib
from pathlib import Path

from core.engine import GameEngine
from core.save_game import (
    GameStateCodec,
    SAVE_FORMAT,
    SaveError,
    SaveRepository,
    migrate_payload,
)
from core.time_system import TimeSpeed


class M6SaveLoadContract(unittest.TestCase):
    def setUp(self):
        self.tempdir = tempfile.TemporaryDirectory()
        self.db_path = str(Path(self.tempdir.name) / "campaign.db")

    def tearDown(self):
        self.tempdir.cleanup()

    def new_engine(self, seed="m6-roundtrip"):
        engine = GameEngine()
        self.assertTrue(engine.initialize(seed=seed, selected_bonuses=[], db_path=self.db_path))
        for choice in ("save_slate", "warn_lines", "continue", "method.five_elements.fragmented"):
            self.assertTrue(engine.respond_to_prologue(choice)[0])
        return engine

    def reload(self, slot="manual_1"):
        engine = GameEngine()
        self.assertTrue(engine.initialize_from_save(slot, self.db_path), engine.last_save_status)
        return engine

    def test_complete_aggregate_round_trip_has_identical_state_hash(self):
        engine = self.new_engine()
        try:
            engine.time_system._current_tick = 37
            engine.time_system._game_hours = 37
            engine._player_travel = {
                "origin_place_id": engine.player.current_place_id,
                "target_place_id": engine.world.places[-1].id,
                "depart_tick": 30,
                "arrive_tick": 50,
            }
            engine._pending_cultivation_session = {"plan": {"hours": 12}, "preview": {"riskTier": "high"}}
            engine._pause_tokens["cultivation"] = "x4"
            engine.start(TimeSpeed.X4)
            before = GameStateCodec.state_hash(GameStateCodec.snapshot(engine))
            self.assertTrue(engine.save_game("manual_1")[0])
        finally:
            engine.shutdown()

        loaded = self.reload()
        try:
            after = GameStateCodec.state_hash(GameStateCodec.snapshot(loaded))
            self.assertEqual(before, after)
            self.assertEqual(37, loaded.current_tick)
            self.assertEqual(50, loaded._player_travel["arrive_tick"])
            self.assertEqual("high", loaded._pending_cultivation_session["preview"]["riskTier"])
            self.assertEqual(TimeSpeed.PAUSED, loaded.time_system.speed)
        finally:
            loaded.shutdown()

    def test_mid_combat_and_rebirth_contracts_survive(self):
        engine = self.new_engine("m6-boundaries")
        try:
            danger = next(place for place in engine.world.places if place.kind == "danger")
            engine.player.current_place_id = danger.id
            engine.player.region_id = danger.region_id
            engine.start(TimeSpeed.X8)
            accepted, _ = engine.debug_force_combat_incident()
            self.assertTrue(accepted)
            engine._rebirth_pending = {
                "deathTick": engine.current_tick,
                "epitaph": "A deliberately suspended first life.",
                "options": ["rebirth"],
            }
            pending_id = engine._pending_combat.incident_id
            self.assertTrue(engine.save_game("boundary")[0])
        finally:
            engine.shutdown()

        loaded = self.reload("boundary")
        try:
            self.assertEqual(pending_id, loaded._pending_combat.incident_id)
            self.assertEqual("pending", loaded._pending_combat.status.value)
            self.assertEqual("A deliberately suspended first life.", loaded._rebirth_pending["epitaph"])
            self.assertTrue(loaded.time_system.is_paused)
        finally:
            loaded.shutdown()

    def test_checksum_failure_recovers_previous_generation(self):
        engine = self.new_engine("m6-backup")
        try:
            engine.time_system._current_tick = 10
            engine.time_system._game_hours = 10
            self.assertTrue(engine.save_game("autosave")[0])
            engine.time_system._current_tick = 20
            engine.time_system._game_hours = 20
            self.assertTrue(engine.save_game("autosave")[0])
            engine.database.connection.execute(
                "UPDATE save_generations SET payload=? WHERE slot_id='autosave' AND generation=2", (b"broken",)
            )
            engine.database.connection.commit()
        finally:
            engine.shutdown()

        loaded = self.reload("autosave")
        try:
            self.assertEqual(10, loaded.current_tick)
            self.assertTrue(loaded.last_save_status["recoveredFromBackup"])
        finally:
            loaded.shutdown()

    def test_legacy_world_database_is_not_a_save(self):
        engine = self.new_engine("m6-legacy-is-not-save")
        engine.shutdown()
        self.assertEqual([], GameEngine.list_save_slots(self.db_path))

    def test_clean_desktop_exit_creates_continue_autosave(self):
        engine = self.new_engine("m6-clean-exit")
        engine.time_system._current_tick = 9
        engine.time_system._game_hours = 9
        engine.shutdown(save_on_exit=True)
        slots = GameEngine.list_save_slots(self.db_path)
        self.assertEqual("autosave", slots[0]["slotId"])
        loaded = self.reload("autosave")
        try:
            self.assertEqual(9, loaded.current_tick)
        finally:
            loaded.shutdown()

    def test_explicit_golden_schema_zero_migrates_without_database_import(self):
        fixtures = Path(__file__).parent / "fixtures"
        payload = json.loads((fixtures / "save_schema_0_input.json").read_text(encoding="utf-8"))
        expected = json.loads((fixtures / "save_schema_3_expected.json").read_text(encoding="utf-8"))
        migrated = migrate_payload(payload, 0)
        self.assertEqual(expected, migrated)

    def test_periodic_reload_soak_keeps_deterministic_hash(self):
        engine = self.new_engine("m6-soak")
        try:
            for cycle in range(10):
                for _ in range(24):
                    engine.time_system.advance_tick()
                before = GameStateCodec.state_hash(GameStateCodec.snapshot(engine))
                self.assertTrue(engine.save_game("soak")[0])
                engine.shutdown()
                engine = self.reload("soak")
                self.assertEqual(before, GameStateCodec.state_hash(GameStateCodec.snapshot(engine)))
            self.assertEqual(240, engine.current_tick)
        finally:
            engine.shutdown()


if __name__ == "__main__":
    unittest.main()
