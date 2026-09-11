"""SB1: a save resumes one world; it is not merely a diagnostic snapshot."""

from __future__ import annotations

import copy
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from core.mecultivate import (
    actors, breakthroughs, economy, endings, prototype_content as content,
)
from core.mecultivate.prototype_state import PrototypeState
from core.mecultivate.savegame import (
    CONTENT_VERSION, SCHEMA_VERSION, SaveGameError, SaveVersionError,
    decode_state, encode_state, registry,
)
from ui.mecultivate_save_store import SaveStore


def clear(state: PrototypeState) -> None:
    state.dismiss_notice()
    state.set_paused(False)


def place(state: PrototypeState, place_id: str) -> None:
    definition = next(row for row in content.PLACES
                      if row.definition_id == place_id)
    state.x, state.y = definition.x, definition.y
    state.known_places.add(place_id)


def clone(state: PrototypeState) -> PrototypeState:
    return decode_state(copy.deepcopy(encode_state(state)))


def assert_same(test: unittest.TestCase, first: PrototypeState,
                second: PrototypeState) -> None:
    test.assertEqual(encode_state(first), encode_state(second))


def resolve_pending_in_lockstep(first: PrototypeState,
                                second: PrototypeState) -> None:
    if not first.blocked_by_event():
        return
    assert second.blocked_by_event()
    choices = (first.notice or {}).get("choices", [])
    if choices:
        choice_id = choices[0]["id"]
        assert first.resolve_decision(choice_id)
        assert second.resolve_decision(choice_id)
    else:
        first.dismiss_notice()
        second.dismiss_notice()


def advance_in_lockstep(test: unittest.TestCase, first: PrototypeState,
                        second: PrototypeState, steps: int) -> None:
    for _ in range(steps):
        resolve_pending_in_lockstep(first, second)
        first.set_paused(False)
        second.set_paused(False)
        first.advance(1.0)
        second.advance(1.0)
        assert_same(test, first, second)


def ready_for_breakthrough(seed: str) -> PrototypeState:
    state = PrototypeState(seed=seed, upkeep_per_day=0)
    clear(state)
    assert state.choose_flaw("empty_qi_sea").ok
    state.reveal_vessel("bones")
    assert state.choose_vessel("bones").ok
    return state


def begin_fight(state: PrototypeState) -> None:
    clear(state)
    state.x, state.y = state.map_encounter_position
    state.advance(1.0)
    assert state.resolve_encounter("fight")


class CodecTests(unittest.TestCase):
    def test_registry_covers_every_root_field_and_round_trip_is_canonical(self):
        state = PrototypeState(seed="sb1-registry", province_mode=True)
        declared = set(registry()["runtime"]) | set(registry()["constructed"])
        self.assertEqual(set(vars(state)), declared)

        payload = encode_state(state)
        restored = decode_state(copy.deepcopy(payload))

        self.assertEqual(payload, encode_state(restored))
        self.assertTrue(restored.paused)
        self.assertEqual(SCHEMA_VERSION, payload["schemaVersion"])
        self.assertEqual(CONTENT_VERSION, payload["contentVersion"])

    def test_named_rng_streams_continue_at_the_exact_next_draw(self):
        state = PrototypeState(seed="sb1-rng", province_mode=True)
        state.rng.stream("test.alpha").random()
        state.rng.stream("test.beta").randint(1, 99)
        restored = clone(state)

        for name in ("test.alpha", "test.beta", "new.after.load"):
            self.assertEqual(state.rng.stream(name).random(),
                             restored.rng.stream(name).random())
            self.assertEqual(state.rng.stream(name).operation_count,
                             restored.rng.stream(name).operation_count)

    def test_future_old_and_corrupt_payloads_are_rejected(self):
        payload = encode_state(PrototypeState(seed="sb1-invalid"))
        future = copy.deepcopy(payload)
        future["schemaVersion"] = SCHEMA_VERSION + 1
        with self.assertRaises(SaveVersionError):
            decode_state(future)
        old = copy.deepcopy(payload)
        old["schemaVersion"] = SCHEMA_VERSION - 1
        with self.assertRaises(SaveVersionError):
            decode_state(old)
        corrupt = copy.deepcopy(payload)
        corrupt["runtime"].pop("economy")
        with self.assertRaises(SaveGameError):
            decode_state(corrupt)
        wrong_type = copy.deepcopy(payload)
        wrong_type["configuration"]["lifespanYears"] = True
        with self.assertRaises(SaveGameError):
            decode_state(wrong_type)

    def test_unregistered_runtime_change_fails_loudly(self):
        state = PrototypeState(seed="sb1-drift")
        state.future_field_without_migration = 1
        with self.assertRaisesRegex(SaveGameError, "корневой контракт"):
            encode_state(state)

    def test_people_debts_agenda_economy_and_life_memory_are_not_flattened(self):
        state = PrototypeState(seed="sb1-social-life", province_mode=True)
        actor = next(iter(state.actors.actors.values()))
        relation = state.relationships.for_actor(actor.actor_id)
        relation.remember("met:road", 8, "Он помнит встречу на дороге.", 4,
                          trust=12, respect=3)
        relation.add_obligation(8, "Вернуть услугу", actor.home_place_id, due_in=30)
        relation.start_pursuit(8)
        actor.leg = actors.ActorLeg(
            "leg:test", "trade", actor.home_place_id, "rivergate_city",
            8.0, 20.0, "moving")
        state.economy.order = economy.StandingOrder(
            "mecu.prod.reed_salting", 2, 1, 8.0, 8.0)
        state.lives.history.append(endings.LifeRecord(
            1, endings.EXPIRED, 700, 1, "bones", ["endure"],
            "transfer_roads"))
        state.lives.index = 2
        state.lives.carried = "transfer_roads"

        restored = clone(state)

        assert_same(self, state, restored)
        copied = restored.relationships.known(actor.actor_id)
        self.assertEqual("Вернуть услугу", copied.obligations[0].description)
        self.assertEqual("active", copied.pursuit_state)
        self.assertEqual("leg:test", restored.actors.actors[actor.actor_id].leg.leg_id)
        self.assertEqual("transfer_roads", restored.lives.history[0].transfer_id)


class ContinuationTests(unittest.TestCase):
    def test_mid_route_resumes_with_same_world_outcomes(self):
        state = PrototypeState(seed="sb1-route", province_mode=True,
                               upkeep_per_day=0)
        clear(state)
        self.assertTrue(state.set_route(((0.42, 0.61), (0.70, 0.34))))
        state.advance(0.75)
        restored = clone(state)

        self.assertTrue(restored.moving)
        self.assertEqual(state.destination, restored.destination)
        self.assertEqual(state.route_waypoints, restored.route_waypoints)
        advance_in_lockstep(self, state, restored, 8)

    def test_mid_activity_keeps_progress_and_one_completion_receipt(self):
        state = PrototypeState(seed="sb1-activity", upkeep_per_day=0)
        clear(state)
        self.assertTrue(state.start_activity("qi_meditation"))
        state.advance(3.5)
        restored = clone(state)
        before = state.activity_completion_counts.get("qi_meditation", 0)

        advance_in_lockstep(self, state, restored, 40)

        self.assertEqual(state.activity_completion_counts.get("qi_meditation", 0),
                         restored.activity_completion_counts.get("qi_meditation", 0))
        self.assertLessEqual(
            state.activity_completion_counts.get("qi_meditation", 0) - before, 1)

    def test_mid_job_keeps_paid_fraction_level_and_income(self):
        state = PrototypeState(seed="sb1-job", upkeep_per_day=0)
        clear(state)
        result = state.start_job("reed_job_nets")
        self.assertTrue(result.ok, result.reason_code)
        state.advance(4.0)
        restored = clone(state)

        self.assertEqual(state.jobs.pending_supplies,
                         restored.jobs.pending_supplies)
        self.assertEqual(state.jobs.paid_toward_unit,
                         restored.jobs.paid_toward_unit)
        advance_in_lockstep(self, state, restored, 12)
        self.assertEqual(state.jobs.earned, restored.jobs.earned)

    def test_pending_choice_survives_and_cannot_be_resolved_twice(self):
        state = PrototypeState(seed="sb1-choice")
        clear(state)
        state.x, state.y = state.map_encounter_position
        state.advance(1.0)
        self.assertTrue(state.blocked_by_event())
        restored = clone(state)
        choice_id = state.notice["choices"][0]["id"]

        self.assertTrue(state.resolve_decision(choice_id))
        self.assertTrue(restored.resolve_decision(choice_id))
        self.assertFalse(state.resolve_decision(choice_id))
        self.assertFalse(restored.resolve_decision(choice_id))
        assert_same(self, state, restored)

    def test_craft_reservation_roll_and_result_continue_once(self):
        state = PrototypeState(seed="sb1-craft", upkeep_per_day=0)
        clear(state)
        place(state, "reed_bay")
        state.supplies = 1000
        self.assertTrue(state.crafting.learn("mecu.craft.reed_salve"))
        result = state.begin_craft(
            "mecu.craft.reed_salve", substitutes=(economy.HEMP_ROPE,))
        self.assertTrue(result.ok, result.reason_code)
        state.advance(2.0)
        reservation = state.crafting.process.reservation_id
        reserved = state.economy.reserved_quantity(reservation)
        roll = state.crafting.process.roll
        restored = clone(state)

        self.assertEqual(reserved, restored.economy.reserved_quantity(reservation))
        self.assertEqual(roll, restored.crafting.process.roll)
        advance_in_lockstep(self, state, restored, 20)
        self.assertEqual(1, state.crafting.finished + state.crafting.spoiled)
        self.assertEqual(0, state.economy.reserved_quantity(reservation))

    def test_combat_checkpoint_and_aftermath_receipt_are_not_reapplied(self):
        state = PrototypeState(seed="sb1-combat", upkeep_per_day=0)
        begin_fight(state)
        self.assertTrue(state.start_combat("balanced", "defeat", ()))
        self.assertEqual("replay", state.combat_phase)
        restored = clone(state)
        body = state.body
        supplies = state.supplies
        insight = state.build.insight

        self.assertTrue(state.complete_combat_replay())
        self.assertTrue(restored.complete_combat_replay())
        self.assertFalse(state.complete_combat_replay())
        self.assertFalse(restored.complete_combat_replay())
        self.assertEqual((body, supplies, insight),
                         (state.body, state.supplies, state.build.insight))
        assert_same(self, state, restored)
        self.assertTrue(state.close_combat())
        self.assertTrue(restored.close_combat())
        assert_same(self, state, restored)

    def test_breakthrough_phase_and_paid_aids_continue_identically(self):
        state = ready_for_breakthrough("sb1-breakthrough")
        state.supplies = 100
        result = state.begin_breakthrough(("aid_supplies",))
        self.assertTrue(result.ok, result.reason_code)
        paid = state.supplies
        state.advance(2.0)
        restored = clone(state)

        self.assertEqual(paid, restored.supplies)
        self.assertEqual(state.breakthrough.used_aids,
                         restored.breakthrough.used_aids)
        advance_in_lockstep(self, state, restored, 20)


class StoreTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.path = Path(self.temporary.name) / "save.json"
        self.store = SaveStore(self.path)

    def tearDown(self):
        self.temporary.cleanup()

    def test_atomic_save_keeps_previous_valid_generation_as_backup(self):
        first = PrototypeState(seed="sb1-store")
        self.store.save(first)
        second = clone(first)
        second.day = 12.0
        self.store.save(second)

        self.assertTrue(self.store.backup_path.is_file())
        self.path.write_text("not json", encoding="utf-8")
        loaded, used_backup = self.store.load()
        self.assertTrue(used_backup)
        self.assertEqual(0.0, loaded.day)

    def test_corrupt_primary_never_replaces_last_good_backup(self):
        first = PrototypeState(seed="sb1-good-backup")
        self.store.save(first)
        second = clone(first)
        second.day = 4.0
        self.store.save(second)
        self.path.write_text("broken", encoding="utf-8")
        third = clone(second)
        third.day = 9.0
        self.store.save(third)
        self.path.write_text("broken again", encoding="utf-8")

        loaded, used_backup = self.store.load()
        self.assertTrue(used_backup)
        self.assertEqual(0.0, loaded.day)

    def test_failed_atomic_replace_leaves_current_save_readable(self):
        first = PrototypeState(seed="sb1-atomic")
        self.store.save(first)
        second = clone(first)
        second.day = 15.0
        with patch("ui.mecultivate_save_store.os.replace",
                   side_effect=OSError("disk stopped")):
            with self.assertRaises(OSError):
                self.store.save(second)

        loaded, used_backup = self.store.load()
        self.assertFalse(used_backup)
        self.assertEqual(0.0, loaded.day)

    def test_future_primary_is_not_silently_replaced_by_backup(self):
        state = PrototypeState(seed="sb1-future")
        self.store.save(state)
        state.day = 2.0
        self.store.save(state)
        payload = json.loads(self.path.read_text(encoding="utf-8"))
        payload["schemaVersion"] = SCHEMA_VERSION + 1
        self.path.write_text(json.dumps(payload), encoding="utf-8")

        with self.assertRaises(SaveVersionError):
            self.store.load()


class BridgeTests(unittest.TestCase):
    def test_unlimited_supplies_is_an_explicit_ui_session_aid(self):
        try:
            from ui.mecultivate_prototype_bridge import MeCultivatePrototypeBridge
        except ImportError as exc:  # pragma: no cover - minimal CI without Qt
            self.skipTest(str(exc))
        bridge = MeCultivatePrototypeBridge(
            model=PrototypeState(seed="ux-unlimited"), autosave=False)
        bridge._timer.stop()

        bridge.model.supplies = 1
        bridge.toggleUnlimitedSupplies()
        self.assertTrue(bridge.unlimitedSupplies)
        self.assertEqual(bridge.model.supply_cap(), bridge.model.supplies)

        bridge.model.supplies = 0
        bridge._tick()
        self.assertEqual(bridge.model.supply_cap(), bridge.model.supplies)
        bridge.toggleUnlimitedSupplies()
        self.assertFalse(bridge.unlimitedSupplies)

    def test_manual_load_swaps_only_after_success_and_opens_paused(self):
        try:
            from ui.mecultivate_prototype_bridge import MeCultivatePrototypeBridge
        except ImportError as exc:  # pragma: no cover - minimal CI without Qt
            self.skipTest(str(exc))
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "bridge.json"
            bridge = MeCultivatePrototypeBridge(
                model=PrototypeState(seed="sb1-bridge"), save_path=path,
                autosave=False)
            bridge._timer.stop()
            bridge.model.day = 7.0
            self.assertTrue(bridge.saveGame()["ok"])
            bridge.model.day = 99.0
            bridge.model.paused = False

            self.assertTrue(bridge.loadGame()["ok"])
            self.assertEqual(7.0, bridge.model.day)
            self.assertTrue(bridge.model.paused)

            live = bridge.model
            path.write_text("broken", encoding="utf-8")
            self.assertFalse(bridge.loadGame()["ok"])
            self.assertIs(live, bridge.model)

    def test_gameplay_command_creates_safe_autosave(self):
        try:
            from ui.mecultivate_prototype_bridge import MeCultivatePrototypeBridge
        except ImportError as exc:  # pragma: no cover
            self.skipTest(str(exc))
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "autosave.json"
            state = PrototypeState(seed="sb1-autosave")
            state.dismiss_notice()
            bridge = MeCultivatePrototypeBridge(
                model=state, save_path=path, autosave=True)
            bridge._timer.stop()

            bridge.setDestination(0.45, 0.55)

            self.assertTrue(path.is_file())
            restored, _ = SaveStore(path).load()
            self.assertTrue(restored.moving)
            self.assertTrue(restored.paused)


if __name__ == "__main__":
    unittest.main()
