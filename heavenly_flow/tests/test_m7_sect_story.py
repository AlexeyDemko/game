import tempfile
import unittest
from pathlib import Path

from core.engine import GameEngine
from core.save_game import GameStateCodec, SAVE_SCHEMA_VERSION
from core.time_system import TimeSpeed
from systems.factions import SCRIPTURES, SectRank
from systems.story_runtime import STORIES


def _offer(engine, story_id, beat_index=0):
    for state in engine.story_system.states.values():
        state.status = "completed"
        state.pending_id = ""
    engine.story_system.pending_story_id = ""
    state = engine.story_system.states[story_id]
    state.status = "active"
    state.beat_index = beat_index
    state.due_tick = engine.current_tick
    beat = STORIES[story_id].beats[beat_index]
    if beat.place_kind:
        place = next(row for row in engine.world.places if row.kind == beat.place_kind and row.sect_id == engine.sect_system.verdant_id)
        engine.player.current_place_id = place.id
        engine.player.region_id = place.region_id
    engine.story_system.tick(engine.current_tick, engine)
    return engine.get_pending_story("en")


class SectStateContracts(unittest.TestCase):
    def setUp(self):
        self.engine = GameEngine()
        self.assertTrue(self.engine.initialize(seed="m7-sect", selected_bonuses=[], db_path=":memory:"))

    def tearDown(self):
        self.engine.shutdown()

    def test_one_authoritative_verdant_reed_state_and_permission_gate(self):
        state = self.engine.sect_system.verdant
        self.assertEqual("Verdant Reed Sect", state.name)
        self.assertEqual(state.name, self.engine.world.sects[0]["name"])
        self.assertEqual(SectRank.OUTSIDER, self.engine.sect_system.membership(0).rank)
        self.assertTrue(self.engine.can_enter_place(next(row for row in self.engine.world.places if row.kind == "sect" and row.sect_id == state.sect_id)))
        self.assertFalse(self.engine.sect_system.has_permission(0, "scripture_outer"))
        # The retired random world path can no longer invent a war.
        for tick in range(0, 1000, 10):
            self.engine.world.simulate_faction_layer(tick, engine=None)
        self.assertEqual(set(), self.engine.world.active_wars)

    def test_trial_duties_cost_time_record_proofs_and_admit(self):
        self.assertTrue(self.engine.petition_verdant_reed()[0])
        for duty_id in ("duty.garden_shift", "duty.clinic_watch", "duty.reed_route"):
            accepted, _ = self.engine.accept_sect_duty(duty_id)
            self.assertTrue(accepted)
            assignment = self.engine.sect_system.membership(0).active_duty
            self.engine.time_system._current_tick = assignment["workUntilTick"]
            self.engine.time_system._game_hours = assignment["workUntilTick"]
            self.assertTrue(self.engine.complete_sect_duty()[0])
        member = self.engine.sect_system.membership(0)
        self.assertEqual({"root", "bend", "clear_water"}, set(member.proofs))
        self.assertEqual(36, member.contribution)
        self.assertTrue(self.engine.evaluate_sect_admission()[0])
        self.assertEqual(SectRank.OUTER, member.rank)
        self.assertEqual(self.engine.sect_system.verdant_id, self.engine.player.sect_id)
        self.assertTrue(member.oath_liability)

    def test_failed_duty_changes_reputation_and_is_covered_by_world(self):
        self.engine.petition_verdant_reed()
        self.engine.accept_sect_duty("duty.clinic_watch")
        member = self.engine.sect_system.membership(0)
        events = self.engine.sect_system.update(member.active_duty["dueTick"] + 1, self.engine.world)
        self.assertEqual(-4, member.reputation)  # petition +2, broken duty -6
        self.assertFalse(member.active_duty)
        self.assertEqual("failed", member.duty_history[-1]["status"])
        self.assertEqual("sect_duty_failed", events[0]["event_type"])

    def test_scripture_restoration_requires_rank_contribution_and_teacher(self):
        compatible = next(row for row in SCRIPTURES.values() if row.family_method_id == self.engine.player.cultivation_method.definition_id)
        self.assertFalse(next(row for row in self.engine.get_scripture_hall() if row["id"] == compatible.scripture_id)["eligible"])
        member = self.engine.sect_system.membership(0)
        member.rank, member.contribution = SectRank.OUTER, compatible.cost
        teacher = next(npc for npc in self.engine.world.npcs if npc.authored_core_id in compatible.teacher_cores)
        self.engine.relationship_manager.get_or_create_relationship(0, teacher.id).adjust_axes({"trust": 20, "respect": 20})
        member.sponsor_id = teacher.id
        self.assertTrue(self.engine.choose_sect_mentor(teacher.id)[0])
        old_method_id = self.engine.player.cultivation_method.method_id
        old_choices = dict(self.engine.player.cultivation_method.node_choices)
        self.assertTrue(self.engine.study_sect_scripture(compatible.scripture_id)[0])
        method = self.engine.player.cultivation_method
        self.assertEqual(old_method_id, method.method_id)
        self.assertEqual(old_choices, method.node_choices)
        self.assertEqual(1.0, method.scripture_integrity)
        self.assertGreater(method.realm_ceiling, 1)
        self.assertEqual(0, member.contribution)
        self.assertTrue(method.previous_scriptures)

    def test_three_positions_and_persistent_council_transformations(self):
        outcomes = {}
        for outcome in ("reform", "orthodox", "split"):
            engine = GameEngine()
            self.assertTrue(engine.initialize(seed=f"m7-{outcome}", db_path=":memory:"))
            try:
                success, _ = engine.sect_system.apply_council_outcome(outcome, ["evidence:garden"], 100)
                self.assertTrue(success)
                state = engine.sect_system.verdant
                outcomes[outcome] = (state.transformation, state.public_clinic, state.garden_draw)
            finally:
                engine.shutdown()
        self.assertEqual(3, len(set(outcomes.values())))


class StoryRuntimeContracts(unittest.TestCase):
    def setUp(self):
        self.engine = GameEngine()
        self.assertTrue(self.engine.initialize(seed="m7-story", selected_bonuses=[], db_path=":memory:"))

    def tearDown(self):
        self.engine.shutdown()

    def test_exact_four_authored_chains_and_twenty_six_beats(self):
        self.assertEqual(4, len(STORIES))
        self.assertEqual(26, sum(len(row.beats) for row in STORIES.values()))
        self.assertEqual({6, 5, 7, 8}, {len(row.beats) for row in STORIES.values()})

    def test_borrowed_breath_choice_changes_trust_knowledge_and_persists(self):
        pending = _offer(self.engine, "story.borrowed_breath", 0)
        self.assertEqual("borrowed.symptoms", pending["beatId"])
        self.assertTrue(self.engine.respond_to_story(pending["decisionId"], "tell_mei")[0])
        state = self.engine.story_system.states["story.borrowed_breath"]
        mei = next(npc for npc in self.engine.world.npcs if npc.authored_core_id == "npc.mei_an")
        self.assertIn(mei.id, state.flags["whoKnows"])
        self.assertGreaterEqual(self.engine.relationship_manager.get_relationship(0, mei.id).axes["trust"], 12)
        self.assertEqual(1, state.beat_index)
        self.assertTrue(any(row["type"] == "story_beat" for row in self.engine.get_npc_events(mei.id)))

    def test_promised_dose_transfers_an_existing_reserved_lot(self):
        before = self.engine.economy_system.reserved_quantity("need.reedfall_healer")
        self.assertEqual(1, before)
        pending = _offer(self.engine, "story.promised_dose", 1)
        self.assertTrue(self.engine.respond_to_story(pending["decisionId"], "dose_patients")[0])
        self.assertEqual(0, self.engine.economy_system.reserved_quantity("need.reedfall_healer"))
        claimed = [row for row in self.engine.economy_system.lots if row.owner_id == "clinic.patients"]
        self.assertEqual(1, sum(row.quantity for row in claimed))

    def test_story_continues_when_named_actor_dies_and_player_is_absent(self):
        mei = next(npc for npc in self.engine.world.npcs if npc.authored_core_id == "npc.mei_an")
        self.engine.story_system.on_actor_death(mei.id, self.engine)
        pending = _offer(self.engine, "story.promised_dose", 0)
        state = self.engine.story_system.states["story.promised_dose"]
        state.cast["npc.mei_an"] = None
        success, _message, _ = self.engine.story_system.resolve(pending["decisionId"], "", self.engine, offscreen=True)
        self.assertTrue(success)
        self.assertTrue(state.history[-1]["offscreen"])
        self.assertEqual("ignore_shortage", state.history[-1]["choiceId"])

    def test_pending_choice_timeout_uses_actor_priority_and_unpauses(self):
        pending = _offer(self.engine, "story.promised_dose", 1)
        state = self.engine.story_system.states["story.promised_dose"]
        self.engine.time_system._current_tick = pending["deadlineTick"]
        self.engine.time_system._game_hours = pending["deadlineTick"]
        events = self.engine.story_system.tick(pending["deadlineTick"], self.engine)
        self.assertFalse(self.engine.get_pending_story("en"))
        self.assertTrue(state.history[-1]["offscreen"])
        self.assertEqual("dose_patients", state.history[-1]["choiceId"])
        self.assertEqual("story_resolved", events[0]["type"])

    def test_place_bound_story_continues_after_player_ignores_it(self):
        for state in self.engine.story_system.states.values():
            state.status = "completed"
            state.pending_id = ""
        self.engine.story_system.pending_story_id = ""
        state = self.engine.story_system.states["story.green_water_iron_root"]
        state.status, state.beat_index, state.due_tick = "active", 0, 0
        elsewhere = next(place for place in self.engine.world.places if place.kind == "city")
        self.engine.player.current_place_id = elsewhere.id
        self.engine.player.region_id = elsewhere.region_id
        self.engine.time_system._current_tick = 72
        self.engine.time_system._game_hours = 72
        events = self.engine.story_system.tick(72, self.engine)
        self.assertEqual(1, state.beat_index)
        self.assertTrue(state.history[-1]["offscreen"])
        self.assertEqual("reject_sect", state.history[-1]["choiceId"])
        self.assertEqual("story_resolved", events[0]["type"])

    def test_fates_collapses_routine_spam_but_keeps_turning_point(self):
        events = [
            {"id": index, "tick": index * 2, "type": "npc_travel", "message": "went to duty", "data": {"intentRu": "нести караул"}}
            for index in range(12)
        ] + [{"id": 99, "tick": 25, "type": "story_beat", "message": "refused the elder", "data": {"significance": "turning_point"}}]
        filtered = self.engine.story_system.filter_fate_events(events, "x8")
        self.assertEqual(2, len(filtered))
        self.assertEqual({"routine_summary", "story_beat"}, {row["type"] for row in filtered})
        summary = next(row for row in filtered if row["type"] == "routine_summary")
        self.assertEqual(12, summary["data"]["count"])
        self.assertEqual(72, summary["data"]["windowHours"])

    def test_pending_story_save_round_trip_keeps_exact_hash(self):
        with tempfile.TemporaryDirectory() as folder:
            path = str(Path(folder) / "m7.db")
            first = GameEngine()
            self.assertTrue(first.initialize(seed="m7-story-save", db_path=path))
            try:
                first.start(TimeSpeed.X4)
                for _ in range(4):
                    first.time_system.advance_tick()
                self.assertTrue(first.get_pending_story("en"))
                before = GameStateCodec.state_hash(GameStateCodec.snapshot(first))
                self.assertTrue(first.save_game("pending")[0])
            finally:
                first.shutdown()
            loaded = GameEngine()
            self.assertTrue(loaded.initialize_from_save("pending", path), loaded.last_save_status)
            try:
                self.assertEqual(SAVE_SCHEMA_VERSION, 3)
                self.assertEqual(before, GameStateCodec.state_hash(GameStateCodec.snapshot(loaded)))
                self.assertEqual("borrowed.symptoms", loaded.get_pending_story("en")["beatId"])
                self.assertTrue(loaded.time_system.is_paused)
            finally:
                loaded.shutdown()


if __name__ == "__main__":
    unittest.main()
