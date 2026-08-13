import unittest

from characters.character import Character, CultivationState
from core.content_validation import build_core_definition_registry
from core.definitions import DefinitionRecord, DefinitionRegistry
from core.ids import InstanceIdFactory, is_definition_id, is_instance_id
from core.rng_streams import RngStreamRegistry
from core.scenario import ScenarioCommand, ScenarioHarness
from core.situations import validate_beast_incident_context
from systems.random_events import RandomEventsGenerator


class StableIdentityTests(unittest.TestCase):
    def test_instance_ids_are_seeded_namespaced_and_reproducible(self):
        first = InstanceIdFactory("same-seed")
        second = InstanceIdFactory("same-seed")

        first_ids = [first.new("actor"), first.new("actor"), first.new("item")]
        second_ids = [second.new("actor"), second.new("actor"), second.new("item")]

        self.assertEqual(first_ids, second_ids)
        self.assertEqual(len(first_ids), len(set(first_ids)))
        self.assertTrue(is_instance_id(first_ids[0], "actor"))
        self.assertTrue(is_instance_id(first_ids[2], "item"))

    def test_current_authored_definitions_pass_validation(self):
        registry = build_core_definition_registry()

        self.assertGreaterEqual(len(registry.records), 10)
        self.assertTrue(all(is_definition_id(row.definition_id) for row in registry.records))
        self.assertEqual([], registry.validate())

    def test_definition_validator_reports_duplicates_and_missing_references(self):
        registry = DefinitionRegistry()
        registry.extend([
            DefinitionRecord("item.test"),
            DefinitionRecord("item.test"),
            DefinitionRecord("method.test", references=("item.missing",)),
        ])

        codes = {issue.code for issue in registry.validate()}

        self.assertIn("definition.duplicate_id", codes)
        self.assertIn("definition.missing_reference", codes)


class DeterministicSimulationTests(unittest.TestCase):
    def test_named_streams_do_not_perturb_each_other(self):
        baseline = RngStreamRegistry("stream-isolation")
        expected = [baseline.stream("combat.test").random() for _ in range(3)]

        observed_registry = RngStreamRegistry("stream-isolation")
        observed_registry.stream("ui.cosmetic").random()
        observed_registry.stream("ui.cosmetic").random()
        observed = [observed_registry.stream("combat.test").random() for _ in range(3)]

        self.assertEqual(expected, observed)

    def test_same_seed_and_commands_produce_same_state_hash(self):
        commands = [
            ScenarioCommand("set_player_activity", ("cultivate",)),
            ScenarioCommand("advance_ticks", (12,)),
        ]

        first = ScenarioHarness().run("m0-repro", commands)
        second = ScenarioHarness().run("m0-repro", commands)

        self.assertEqual(first.command_results, second.command_results)
        self.assertEqual(first.state_hash, second.state_hash)
        self.assertEqual(first.repro_packet["rng"], second.repro_packet["rng"])

    def test_a_different_seed_changes_the_state_hash(self):
        commands = [ScenarioCommand("advance_ticks", (2,))]

        first = ScenarioHarness().run("m0-seed-a", commands)
        second = ScenarioHarness().run("m0-seed-b", commands)

        self.assertNotEqual(first.state_hash, second.state_hash)


class DomainInvariantTests(unittest.TestCase):
    def test_major_realm_boundary_is_monotonic_for_every_path(self):
        for path in ("Sword", "Body", "Soul"):
            for stage in range(1, 5):
                before = Character(
                    talent=50,
                    luck=50,
                    cultivation=CultivationState(stage=stage, sublevel=9, path=path),
                )
                after = Character(
                    talent=50,
                    luck=50,
                    cultivation=CultivationState(stage=stage + 1, sublevel=1, path=path),
                )
                before_stats = before.get_base_combat_stats()
                after_stats = after.get_base_combat_stats()
                for stat in ("attack", "defense", "speed"):
                    self.assertGreater(after_stats[stat], before_stats[stat], (path, stage, stat))
                self.assertGreater(after.get_body_stat(), before.get_body_stat(), (path, stage, "body"))

    def test_beast_requires_a_valid_location_and_present_source(self):
        city = {
            "place_stable_id": "place_11111111111111111111",
            "place_kind": "city",
            "place_tags": ["city", "civilized", "lawful"],
        }
        wilderness = {
            "place_stable_id": "place_22222222222222222222",
            "place_kind": "danger",
            "place_tags": ["danger", "wild", "beast_habitat"],
            "situation_sources": [{
                "actor_id": "wildlife:local",
                "current_place_id": "place_22222222222222222222",
                "source_type": "local_population",
            }],
        }
        escaped_menagerie = {
            **city,
            "situation_sources": [{
                "actor_id": "beast:escaped",
                "current_place_id": city["place_stable_id"],
                "source_type": "menagerie_escape",
            }],
        }

        self.assertFalse(validate_beast_incident_context(city).allowed)
        self.assertTrue(validate_beast_incident_context(wilderness).allowed)
        self.assertTrue(validate_beast_incident_context(escaped_menagerie).allowed)

    def test_city_event_generation_does_not_invent_an_unsourced_beast(self):
        context = {
            "region_name": "Test City",
            "place_stable_id": "place_33333333333333333333",
            "place_kind": "city",
            "place_tags": ["city", "civilized", "lawful"],
            "nearby_npcs": [],
            "danger": 5,
            "qi_density": 5,
        }
        registry = RngStreamRegistry("city-event-invariant")
        generator = RandomEventsGenerator()
        with registry.legacy_scope("director.test"):
            events = [
                generator.generate_event("Tester", 1, 0.5, 0.5, tick, context=context, force=True)
                for tick in range(1, 101)
            ]

        self.assertFalse(any(event and event.data.get("opponent_kind") == "beast" for event in events))


if __name__ == "__main__":
    unittest.main()
