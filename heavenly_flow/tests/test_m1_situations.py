import unittest

from core.engine import GameEngine
from core.ids import InstanceIdFactory, use_instance_id_factory
from core.rng_streams import RngStreamRegistry
from core.situations import (
    ActorProvenance,
    BEAST_INCIDENT_SPEC,
    EligibilityReason,
    PlaceContext,
    SituationCandidate,
    SituationSpec,
    SituationValidator,
    SourceType,
)
from systems.random_events import EventImportance, EventType, GameEvent, RandomEventsGenerator
from systems.situation_director import CausalGraph, InterruptionBudget, SituationDirector


def place_context(kind: str, place_id: str = "place_m1_fixture") -> dict:
    definitions = {
        "city": {
            "tags": ["city", "civilized", "inhabited", "lawful", "public"],
            "law": 8,
            "security": 8,
            "witness_policy": "public",
        },
        "danger": {
            "tags": ["danger", "wild", "dangerous", "remote", "beast_habitat"],
            "law": 0,
            "security": 1,
            "witness_policy": "actors_only",
        },
        "sect": {
            "tags": ["sect", "civilized", "inhabited", "lawful", "restricted"],
            "law": 9,
            "security": 9,
            "witness_policy": "sect_members",
        },
        "landmark": {
            "tags": ["landmark", "wild", "spiritual", "remote"],
            "law": 1,
            "security": 1,
            "witness_policy": "actors_only",
        },
    }
    row = definitions[kind]
    return {
        "actor_id": 0,
        "actor_stable_id": "actor_player",
        "region_name": "M1 Test Region",
        "region_stable_id": "region_m1",
        "place_stable_id": place_id,
        "place_name": f"Test {kind}",
        "place_kind": kind,
        "place_tags": row["tags"],
        "law_level": row["law"],
        "security": row["security"],
        "witness_policy": row["witness_policy"],
        "witness_ids": ["public:test"] if kind == "city" else [],
        "nearby_npcs": [],
        "danger": 8 if kind == "danger" else 3,
        "qi_density": 6,
        "situation_sources": [],
    }


def source(source_type: str, place_id: str, actor_id: str, version: int = 0, **extra) -> dict:
    return {
        "actor_id": actor_id,
        "current_place_id": place_id,
        "source_type": source_type,
        "source_id": extra.pop("source_id", f"source:{actor_id}"),
        "source_state_version": version,
        "verified": True,
        **extra,
    }


def event_for(event_type: EventType, context: dict, tick: int, **data) -> GameEvent:
    payload = {
        **context,
        "sources": [dict(row) for row in context.get("situation_sources", [])],
        "cause_ids": [f"cause:{tick}"],
        "stakes": "a concrete M1 test stake",
        "consequences": ["fixture_result"],
        **data,
    }
    return GameEvent(
        event_type,
        f"Fixture {event_type.value}",
        "A situated fixture was evaluated.",
        "M1 tests",
        EventImportance.IMPORTANT,
        tick,
        payload,
    )


class SituationEligibilityFixtures(unittest.TestCase):
    def setUp(self):
        self.validator = SituationValidator()

    def validate_beast(self, context: dict, source_data: dict | None):
        place = PlaceContext.from_mapping(context)
        provenance = None
        if source_data:
            provenance = ActorProvenance(
                actor_id=source_data["actor_id"],
                current_place_id=source_data["current_place_id"],
                source_type=source_data["source_type"],
                source_id=source_data.get("source_id", ""),
                verified=source_data.get("verified", True),
            )
        return self.validator.validate(SituationCandidate(
            BEAST_INCIDENT_SPEC,
            place,
            provenance,
            actor_id="actor_player",
            cause_ids=("cause:fixture",),
        ))

    def test_eight_authored_place_and_source_fixtures(self):
        city = place_context("city", "place_city")
        danger = place_context("danger", "place_danger")
        sect = place_context("sect", "place_sect")
        landmark = place_context("landmark", "place_landmark")

        fixtures = [
            ("crane invented in city", False, self.validate_beast(city, None)),
            ("beast tide reaches city", True, self.validate_beast(
                city, source(SourceType.BEAST_TIDE.value, "place_city", "pressure_beast_tide")
            )),
            ("local beast in habitat", True, self.validate_beast(
                danger, source(SourceType.LOCAL_POPULATION.value, "place_danger", "wildlife_danger")
            )),
            ("beast recorded elsewhere", False, self.validate_beast(
                danger, source(SourceType.LOCAL_POPULATION.value, "place_other", "wildlife_other")
            )),
            ("unverified menagerie report", False, self.validate_beast(
                city, {**source(SourceType.MENAGERIE_ESCAPE.value, "place_city", "escaped_beast"), "verified": False}
            )),
        ]

        place_source_spec = SituationSpec(
            "situation.fixture.place",
            allowed_source_types=frozenset({SourceType.PLACE_STATE.value}),
            source_required=True,
        )
        organization_spec = SituationSpec(
            "situation.fixture.sect",
            required_any_tags=frozenset({"sect"}),
            allowed_source_types=frozenset({SourceType.ORGANIZATION.value}),
            source_required=True,
        )
        fixtures.extend([
            ("landmark state supports discovery", True, self.validator.validate(SituationCandidate(
                place_source_spec,
                PlaceContext.from_mapping(landmark),
                ActorProvenance("place_landmark", "place_landmark", SourceType.PLACE_STATE.value),
                cause_ids=("cause:landmark",),
            ))),
            ("sect authority is local", True, self.validator.validate(SituationCandidate(
                organization_spec,
                PlaceContext.from_mapping(sect),
                ActorProvenance("sect_jade", "place_sect", SourceType.ORGANIZATION.value),
                cause_ids=("cause:sect",),
            ))),
            ("sect authority cannot act from another place", False, self.validator.validate(SituationCandidate(
                organization_spec,
                PlaceContext.from_mapping(sect),
                ActorProvenance("sect_jade", "place_city", SourceType.ORGANIZATION.value),
                cause_ids=("cause:sect-away",),
            ))),
        ])

        self.assertEqual(8, len(fixtures))
        for label, expected, result in fixtures:
            with self.subTest(label=label):
                self.assertEqual(expected, result.allowed, result.reason_codes)

    def test_actor_authority_must_come_from_owner_or_assignment(self):
        spec = SituationSpec(
            "situation.fixture.authority",
            allowed_source_types=frozenset({SourceType.PRESENT_ACTOR.value}),
            source_required=True,
            requires_actor_authority=True,
        )
        place = PlaceContext.from_mapping(place_context("city"))
        owned = ActorProvenance(
            "actor_guard", place.place_id, SourceType.PRESENT_ACTOR.value,
            owner_actor_id="actor_guard",
        )
        delegated = ActorProvenance(
            "actor_guard", place.place_id, SourceType.PRESENT_ACTOR.value,
            owner_actor_id="actor_guard", assigned_actor_ids=("actor_player",),
        )

        self.assertTrue(self.validator.validate(SituationCandidate(
            spec, place, owned, actor_id="actor_guard", cause_ids=("cause:1",)
        )).allowed)
        self.assertTrue(self.validator.validate(SituationCandidate(
            spec, place, delegated, actor_id="actor_player", cause_ids=("cause:2",)
        )).allowed)
        rejected = self.validator.validate(SituationCandidate(
            spec, place, owned, actor_id="actor_outsider", cause_ids=("cause:3",)
        ))
        self.assertIn(EligibilityReason.SOURCE_AUTHORITY_REQUIRED.value, rejected.reason_codes)


class SituationBudgetsAndContracts(unittest.TestCase):
    def setUp(self):
        self.registry = RngStreamRegistry("m1-director-tests")
        self.director = SituationDirector(self.registry.stream("director.schedule"))
        self.ids = InstanceIdFactory("m1-director-tests")

    def discovery_context(self, version: int = 0) -> dict:
        context = place_context("landmark", "place_repeat")
        context["situation_sources"] = [source(
            SourceType.PLACE_STATE.value,
            context["place_stable_id"],
            context["place_stable_id"],
            version=version,
        )]
        return context

    def test_repetition_exhausts_same_source_but_state_change_resets_it(self):
        accepted = []
        with use_instance_id_factory(self.ids):
            for tick in (0, 10, 20, 30):
                record, allowed = self.director.consider_event(
                    event_for(EventType.DISCOVERY, self.discovery_context(), tick),
                    tick,
                    bypass_repetition_decay=True,
                )
                accepted.append(allowed)
        self.assertEqual([True, True, True, False], accepted)
        self.assertIn(EligibilityReason.REPETITION_EXHAUSTED.value, record.eligibility.reason_codes)

        with use_instance_id_factory(self.ids):
            _, changed_source_allowed = self.director.consider_event(
                event_for(EventType.DISCOVERY, self.discovery_context(version=1), 40),
                40,
                bypass_repetition_decay=True,
            )
        self.assertTrue(changed_source_allowed)

    def test_interruption_budget_caps_four_claims_per_day(self):
        budget = InterruptionBudget(maximum=4, window_ticks=24)
        self.assertEqual([True, True, True, True, False], [budget.claim(tick) for tick in range(5)])
        self.assertTrue(budget.claim(25))

    def test_causal_graph_rejects_cycles(self):
        graph = CausalGraph()
        self.assertTrue(graph.add("situation:a", ()))
        self.assertTrue(graph.add("situation:b", ("situation:a",)))
        self.assertTrue(graph.add("situation:c", ("situation:b",)))
        self.assertFalse(graph.add("situation:a", ("situation:c",)))

    def test_important_situation_has_complete_contract_after_resolution(self):
        context = self.discovery_context()
        with use_instance_id_factory(self.ids):
            event = event_for(EventType.DISCOVERY, context, 10)
            record, accepted = self.director.consider_event(event, 10)
            self.assertTrue(accepted)
            self.director.resolve_event(record, event)

        self.assertTrue(record.contract_complete)
        self.assertEqual(1, self.director.metrics()["important_contract_complete"])
        self.assertTrue(event.data["situation_contract"]["contract_complete"])

    def test_two_hundred_forced_candidates_never_accept_incompatible_place(self):
        generator = RandomEventsGenerator()
        city = place_context("city", "place_stress_city")
        danger = place_context("danger", "place_stress_danger")
        for context in (city, danger):
            place_id = context["place_stable_id"]
            context["situation_sources"] = [source(
                SourceType.PLACE_STATE.value, place_id, place_id
            )]
            if context["place_kind"] == "danger":
                context["situation_sources"].append(source(
                    SourceType.LOCAL_POPULATION.value, place_id, "wildlife:stress"
                ))
            context["nearby_npcs"] = [{
                "id": 7,
                "stable_id": "actor_nearby",
                "name": "Nearby Cultivator",
                "current_place_id": place_id,
                "relationship": "neutral",
                "relationship_value": 0,
                "relationship_memory": "",
            }]
            context["situation_sources"].append(source(
                SourceType.PRESENT_ACTOR.value, place_id, "actor_nearby"
            ))

        candidates = []
        with self.registry.legacy_scope("m1.stress"), use_instance_id_factory(self.ids):
            for index in range(200):
                context = city if index < 100 else danger
                event = generator.generate_event(
                    "Tester", 2, 0.5, 0.5, index * 20,
                    context=context, force=True,
                )
                self.assertIsNotNone(event)
                record, accepted = self.director.consider_event(
                    event, index * 20, bypass_repetition_decay=True,
                )
                candidates.append((event, record, accepted))
                if accepted:
                    self.director.resolve_event(record, event)

        self.assertEqual(200, len(candidates))
        self.assertEqual(0, self.director.metrics()["incompatible_place_accepted"])
        accepted_beasts_in_city = [
            row for event, row, accepted in candidates
            if accepted and event.data.get("opponent_kind") == "beast" and row.place.kind == "city"
        ]
        self.assertEqual([], accepted_beasts_in_city)
        important = [record for _, record, accepted in candidates if accepted and record.importance >= 4]
        self.assertTrue(important)
        self.assertTrue(all(record.contract_complete for record in important))


class EngineSituationIntegration(unittest.TestCase):
    def setUp(self):
        self.engine = GameEngine()
        self.assertTrue(self.engine.initialize(seed="m1-engine-integration", selected_bonuses=[], db_path=":memory:"))

    def tearDown(self):
        self.engine.shutdown()

    def test_current_place_is_propagated_to_candidates_and_present_actors(self):
        _, context = self.engine._get_player_region_context()
        place_id = self.engine.current_place.stable_id

        self.assertEqual(place_id, context["place_stable_id"])
        self.assertEqual(
            {place_id},
            {row["current_place_id"] for row in context["situation_sources"]},
        )
        self.assertTrue(all(
            row["current_place_id"] == self.engine.player.current_place_id
            for row in context["nearby_npcs"]
        ))

    def test_engine_publishes_ui_ready_incident_contract(self):
        _, context = self.engine._get_player_region_context()
        event = event_for(EventType.CULTIVATION, context, self.engine.current_tick)
        with self.engine.domain_scope("test.m1.publish"):
            self.assertTrue(self.engine._publish_procedural_event(event, allow_chain_start=False))

        projection = self.engine.get_latest_situation()
        self.assertEqual(event.situation_id, projection["situationId"])
        for field in ("what", "whyHere", "source", "place", "stakes", "ruleBreakdown"):
            self.assertTrue(projection[field], field)
        self.assertTrue(event.data["situation_contract"]["contract_complete"])


if __name__ == "__main__":
    unittest.main()
