import math
import unittest

from core.engine import GameEngine
from systems.cultivation_localization import localize_method_projection
from systems.cultivation_methods import METHOD_DEFINITIONS, CultivationMethod
from systems.npc_intent import AUTHORED_NPC_CORES
from systems.relationships import RelationshipManager


class M5EngineCase(unittest.TestCase):
    def setUp(self):
        self.engine = GameEngine()
        self.assertTrue(self.engine.initialize(seed="m5-purpose", selected_bonuses=[], db_path=":memory:"))

    def tearDown(self):
        self.engine.shutdown()


class AuthoredCastAndScriptures(M5EngineCase):
    def test_ten_distinct_authored_cores_have_roles_goals_and_primary_scriptures(self):
        cast = self.engine.world.npcs[:10]
        self.assertEqual(10, len(AUTHORED_NPC_CORES))
        self.assertEqual(10, len({npc.authored_core_id for npc in cast}))
        self.assertEqual({core.name for core in AUTHORED_NPC_CORES}, {npc.name for npc in cast})
        self.assertTrue(all(npc.narrative_role and npc.goals for npc in cast))
        self.assertTrue(all({"grade", "name", "realmCeiling", "provenance"} <= set(npc.primary_scripture) for npc in cast))
        self.assertGreaterEqual(len({npc.primary_scripture["grade"] for npc in cast}), 4)
        self.assertLessEqual(sum(npc.is_fated for npc in cast), 2)


class PurposefulTravel(M5EngineCase):
    def _start_journey(self, npc):
        self.engine._known_npc_ids.add(npc.id)
        for tick in range(0, 80):
            self.engine.npc_intent_system.tick(npc, self.engine.world, self.engine, tick)
            if npc.travel_state.get("active"):
                return tick
        self.fail("NPC did not form a physical journey")

    def test_travel_preserves_origin_until_arrival_and_has_complete_contract(self):
        npc = self.engine.world.npcs[2]
        start_tick = self._start_journey(npc)
        travel = npc.travel_state
        required = {
            "originPlaceId", "originName", "destinationPlaceId", "destinationName",
            "intent", "why", "departTick", "arrivalTick", "duration", "route", "result",
        }
        self.assertTrue(required <= set(travel))
        self.assertGreater(travel["duration"], 1)
        origin_id = npc.current_place_id
        midpoint = travel["departTick"] + max(1, travel["duration"] // 2)
        position = self.engine.npc_intent_system.map_position(npc, self.engine.world, midpoint)
        self.assertEqual(origin_id, npc.current_place_id)
        self.assertGreater(math.hypot(position[0] - travel["fromX"], position[1] - travel["fromY"]), 0.0001)
        self.engine.npc_intent_system.tick(npc, self.engine.world, self.engine, travel["arrivalTick"])
        self.assertEqual(travel["destinationPlaceId"], npc.current_place_id)
        self.assertFalse(npc.travel_state["active"])
        self.assertEqual("arrived", npc.travel_state["status"])
        self.assertTrue(npc.travel_state["result"])
        self.assertEqual("executing", npc.current_task["status"])

    def test_tracked_known_and_background_lod_are_explicit(self):
        background = next(npc for npc in self.engine.world.npcs if not npc.is_fated)
        self.engine._known_npc_ids.discard(background.id)
        self.assertEqual("background", self.engine.npc_intent_system.lod_for(background, self.engine))
        self.engine._known_npc_ids.add(background.id)
        self.assertEqual("known", self.engine.npc_intent_system.lod_for(background, self.engine))
        self.assertTrue(self.engine.player.add_tracked_npc(background.id))
        self.assertEqual("tracked", self.engine.npc_intent_system.lod_for(background, self.engine))
        fated = next(npc for npc in self.engine.world.npcs[:10] if npc.is_fated)
        self.assertEqual("fated", self.engine.npc_intent_system.lod_for(fated, self.engine))

    def test_every_authored_actor_produces_explainable_history(self):
        for tick in range(0, 30 * 24):
            for npc in self.engine.world.npcs[:10]:
                self.engine.npc_intent_system.tick(npc, self.engine.world, self.engine, tick)
        for npc in self.engine.world.npcs[:10]:
            self.assertTrue(npc.task_history or npc.journey_history, npc.name)
            for journey in npc.journey_history:
                self.assertTrue(journey["originName"])
                self.assertTrue(journey["destinationName"])
                self.assertTrue(journey["intent"])
                self.assertGreater(journey["duration"], 0)
                self.assertTrue(
                    self.engine.npc_intent_system.knows(npc, "place_location", journey["destinationPlaceId"]),
                    f"{npc.name} planned a route to an unknown place",
                )


class KnowledgeAndRelationships(M5EngineCase):
    def test_revenge_requires_sourced_knowledge_of_the_killer(self):
        victim, killer, ally = self.engine.world.npcs[0:3]
        ally.known_allies = [victim.id]
        ally.known_threats.clear()
        self.engine._seed_revenge(victim, killer)
        self.assertNotIn(killer.id, ally.known_threats)
        self.engine.npc_intent_system.learn_fact(
            ally, "test:killing", "killed_by", victim.id, killer.id,
            0.9, "witnessed", "test_scene", 10,
        )
        self.engine._seed_revenge(victim, killer)
        self.assertIn(killer.id, ally.known_threats)

    def test_beliefs_keep_provenance_and_rumor_loses_confidence(self):
        speaker, listener = self.engine.world.npcs[0:2]
        listener.current_place_id = speaker.current_place_id
        speaker.beliefs = []
        listener.beliefs = []
        original = self.engine.npc_intent_system.learn_fact(
            speaker, "fact:route", "route_open", "route.17", True,
            0.9, "observed", "route_marker", 4,
        )
        self.engine.npc_intent_system._share_one_rumor(speaker, self.engine.world, 8)
        heard = next((
            self.engine.npc_intent_system.belief(row, "route_open", "route.17")
            for row in self.engine.world.npcs if row.id != speaker.id
            if self.engine.npc_intent_system.belief(row, "route_open", "route.17") is not None
        ), None)
        self.assertIsNotNone(heard)
        self.assertEqual("heard_from", heard["sourceType"])
        self.assertEqual(speaker.id, heard["sourceId"])
        self.assertLess(heard["confidence"], original["confidence"])

    def test_relationship_axes_obligation_state_and_three_payoffs(self):
        manager = RelationshipManager()
        rel = manager.adjust_axes(1, 2, {"trust": 25, "respect": 26}, "shared_proof", 5, "A witnessed proof")
        self.assertTrue(rel.payoffs()["informationAccess"])
        self.assertTrue(rel.payoffs()["teachingAccess"])
        obligation = manager.record_obligation(1, 2, "Return a saved scripture page", due_tick=90)
        self.assertTrue(rel.payoffs()["aidAccess"])
        self.assertEqual("Owed", obligation["state"])
        self.assertTrue(manager.transition_obligation(1, 2, obligation["id"], "Called"))
        self.assertTrue(manager.transition_obligation(1, 2, obligation["id"], "Honored"))
        self.assertEqual("Honored", obligation["state"])
        self.assertTrue(rel.memories[0]["causeId"])


class CultivationRussianProjection(unittest.TestCase):
    def test_all_current_method_nodes_options_actions_and_flaws_have_russian_projection(self):
        for definition_id, definition in METHOD_DEFINITIONS.items():
            method = CultivationMethod(definition_id)
            raw = {
                "name": method.name, "archetype": method.archetype, "grade": method.grade,
                "principle": method.principle, "flaw": method.flaw, "resource": method.resource_name,
                "nodes": method.node_projection(), "actions": method.available_actions(),
                "flawStates": method.flaw_projection(),
            }
            localized = localize_method_projection(definition_id, raw, "ru")
            self.assertNotEqual(raw["name"], localized["name"])
            self.assertNotEqual(raw["principle"], localized["principle"])
            self.assertEqual(len(definition.nodes), len(localized["nodes"]))
            for raw_node, ru_node in zip(raw["nodes"], localized["nodes"]):
                self.assertNotEqual(raw_node["name"], ru_node["name"])
                for raw_option, ru_option in zip(raw_node["options"], ru_node["options"]):
                    self.assertNotEqual(raw_option["name"], ru_option["name"])
                    self.assertNotEqual(raw_option["effect"], ru_option["effect"])
                    self.assertNotEqual(raw_option["tradeoff"], ru_option["tradeoff"])
            self.assertTrue(all(a["name"] != b["name"] for a, b in zip(raw["actions"], localized["actions"])))
            self.assertTrue(all(a["name"] != b["name"] for a, b in zip(raw["flawStates"], localized["flawStates"])))


if __name__ == "__main__":
    unittest.main()
