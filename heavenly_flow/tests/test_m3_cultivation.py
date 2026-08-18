import unittest

from characters.character import Character, CharacterType, CultivationState
from core.engine import GameEngine
from systems.combat import CombatAction, CombatSkill, Combatant
from systems.cultivation import CultivationSystem
from systems.cultivation_methods import CultivationMethod, METHOD_DEFINITIONS
from systems.techniques import create_slice_techniques
from systems.power_budget import cultivation_stat_budget
from tools.m3_report import FixedRng, _context, _ready_breakthrough, build_report


class MethodDefinitionContracts(unittest.TestCase):
    def test_exact_three_methods_and_twenty_four_behavioral_nodes(self):
        definitions = list(METHOD_DEFINITIONS.values())
        nodes = [node for definition in definitions for node in definition.nodes]
        self.assertEqual(3, len(definitions))
        self.assertEqual(24, len(nodes))
        self.assertEqual(9, sum(len(row.flaws) for row in definitions))
        self.assertTrue(all(len(definition.nodes) == 8 for definition in definitions))
        for node in nodes:
            self.assertGreaterEqual(len(node.options), 2)
            self.assertEqual(len(node.options), len({row.option_id for row in node.options}))
            for option in node.options:
                self.assertTrue(set(option.behavior_types).intersection({"command", "rule", "eligibility", "consequence"}))
                self.assertGreaterEqual(len(option.connections), 2)
                self.assertTrue(option.unlocks)
                self.assertFalse("%" in option.effect and not option.unlocks)

    def test_runtime_state_and_irreversible_choice_survive_round_trip(self):
        method = CultivationMethod("method.yin_yang.faded_turning")
        node = method.definition.nodes[0]
        success, _ = method.choose_node(node.node_id, "yin.first.yang")
        self.assertTrue(success)
        method.state["turbulence"] = 37.5
        restored = CultivationMethod.from_dict(method.to_dict())
        self.assertEqual(method.node_choices, restored.node_choices)
        self.assertEqual(37.5, restored.state["turbulence"])
        repeated, _ = restored.choose_node(node.node_id, "yin.first.yin")
        self.assertFalse(repeated)

    def test_every_node_option_changes_the_machine_readable_rule_set(self):
        for definition_id, definition in METHOD_DEFINITIONS.items():
            for node in definition.nodes:
                signatures = set()
                for option in node.options:
                    method = CultivationMethod(definition_id)
                    method.node_choices[node.node_id] = option.option_id
                    rules = method.active_rule_set()
                    chosen = rules["chosenOptions"][0]
                    signatures.add((
                        chosen["optionId"], tuple(chosen["unlocks"]),
                        tuple(chosen["behaviorTypes"]), tuple(chosen["connections"]),
                    ))
                self.assertEqual(len(node.options), len(signatures), f"facade options in {node.node_id}")

    def test_character_internal_anatomy_survives_round_trip(self):
        character = Character(
            id=8, stable_id="actor_m3_roundtrip", name="Body Record",
            char_type=CharacterType.PLAYER,
            cultivation=CultivationState(),
        )
        character.cultivation.vessel["bone"] = 71.0
        character.cultivation.meridians["opened"] = ["bone_gate"]
        character.cultivation.deviations.append({"definition_id": "deviation.test", "recoverable": True})
        restored = Character.from_dict(character.to_dict())
        self.assertEqual(71.0, restored.cultivation.vessel["bone"])
        self.assertEqual(["bone_gate"], restored.cultivation.meridians["opened"])
        self.assertEqual("deviation.test", restored.cultivation.deviations[0]["definition_id"])


class SessionPlanContracts(unittest.TestCase):
    def _character(self):
        return Character(
            id=0, stable_id="actor_m3_session", name="Session Tester",
            char_type=CharacterType.PLAYER, cultivation=CultivationState(path="Sword"),
            talent=50, luck=50,
        )

    def test_preview_explains_environment_schedule_and_exact_outcome_range(self):
        system = CultivationSystem()
        method = CultivationMethod("method.five_elements.fragmented")
        node = method.definition.nodes[0]
        method.choose_node(node.node_id, "five.anchor.wood")
        character = self._character()
        matching = system.preview_session(character, method, {
            "hours": 4, "focus": "method_state", "action_id": "draw_wood",
        }, _context(1, {"place_kind": "landmark", "region_element": "Wood", "hour": 10}))
        hostile = system.preview_session(character, method, {
            "hours": 4, "focus": "method_state", "action_id": "draw_wood",
        }, _context(2, {"place_kind": "city", "region_element": "Metal", "hour": 10}))
        self.assertTrue(matching["eligible"])
        self.assertGreater(matching["gainMin"], hostile["gainMin"])
        self.assertLess(matching["riskScore"], hostile["riskScore"])
        self.assertTrue(any(row["id"] == "session.element_place" for row in matching["rules"]))
        result = system.resolve_session(character, method, matching, FixedRng(0.5))
        self.assertGreaterEqual(result["actualGain"], matching["gainMin"])
        self.assertLessEqual(result["actualGain"], matching["gainMax"])
        self.assertGreater(method.state["reservoirs"]["Wood"], 12.0)

    def test_engine_warning_pauses_and_stop_is_atomic(self):
        engine = GameEngine()
        try:
            self.assertTrue(engine.initialize(seed="m3-warning", selected_bonuses=[], db_path=":memory:"))
            method = engine.player.cultivation_method
            first = method.definition.nodes[0]
            method.choose_node(first.node_id, first.options[0].option_id)
            engine.player.cultivation.fatigue = 100.0
            action = next(row for row in method.available_actions() if row["eligible"])
            tick_before = engine.current_tick
            success, _message, preview = engine.start_cultivation_session({
                "hours": 12, "focus": action["focus"], "action_id": action["id"],
            })
            self.assertTrue(success)
            self.assertTrue(preview["warningRequired"])
            self.assertTrue(engine.time_system.is_paused)
            stopped, _message, result = engine.respond_to_cultivation_warning("stop")
            self.assertTrue(stopped)
            self.assertEqual("stopped", result["status"])
            self.assertEqual(tick_before, engine.current_tick)
            self.assertEqual({}, engine.get_pending_cultivation_session())
        finally:
            engine.shutdown()

    def test_method_thresholds_are_hard_rules_not_flavor_text(self):
        system = CultivationSystem()
        character = self._character()
        five = CultivationMethod("method.five_elements.fragmented")
        five.state["imbalance"] = 65.0
        blocked = system.preview_session(character, five, {
            "hours": 4, "focus": "progress", "action_id": "generate",
        }, _context(3, {"place_kind": "settlement", "region_element": "Earth", "hour": 10}))
        self.assertFalse(blocked["eligible"])
        self.assertTrue(any("blocks ordinary generation" in row for row in blocked["reasons"]))

        body = CultivationMethod("method.precious_body.tarnished")
        body.node_choices[body.definition.nodes[0].node_id] = "body.first.sinew"
        character.wounds.append({"definition_id": "wound.broken_sinew"})
        disabled = system.preview_session(character, body, {
            "hours": 4, "focus": "method_state", "action_id": "load_sinew",
        }, _context(4, {"place_kind": "danger", "region_element": "Earth", "hour": 12}))
        self.assertFalse(disabled["eligible"])
        self.assertTrue(any("torn sinew" in row.lower() for row in disabled["reasons"]))


class TechniqueAndStanceContracts(unittest.TestCase):
    def test_exact_fifteen_authored_forms_have_effects_tells_counters_and_links(self):
        techniques = create_slice_techniques()
        self.assertEqual(15, len(techniques))
        self.assertEqual(15, len({row.definition_id for row in techniques}))
        for technique in techniques:
            move = technique.move
            self.assertTrue(move.roles)
            self.assertTrue(move.effect_modules)
            self.assertTrue(move.tells)
            self.assertTrue(move.counters)
            self.assertTrue(move.produces_tags or move.consumes_tags)

    def test_method_flow_uses_opener_then_a_valid_chain(self):
        opener = CombatSkill(
            1, "Setup", "", 1, 1, 1, definition_id="technique.setup", instance_id="setup-1",
            roles=["opener"], produces_tags=["growing"], consumes_tags=[],
        )
        chain = CombatSkill(
            2, "Relay", "", 10, 1, 1, definition_id="technique.relay", instance_id="relay-1",
            roles=["chain"], produces_tags=["seeded_earth"], consumes_tags=["growing"],
        )
        actor = Combatant(1, "Actor", 1, "Sword", 100, 100, 100, 100, 20, 10, 10, 0, 1.5,
                          skills=[opener, chain], combat_policy={"policy": "method_flow", "opener": "setup-1", "core": ["relay-1"]})
        target = Combatant(2, "Target", 1, "Body", 100, 100, 100, 100, 10, 10, 10, 0, 1.5)
        action, chosen = actor.choose_action(target)
        self.assertEqual(CombatAction.SKILL, action)
        self.assertIs(opener, chosen)
        actor.status_tags.add("growing")
        action, chosen = actor.choose_action(target)
        self.assertEqual(CombatAction.SKILL, action)
        self.assertIs(chain, chosen)

    def test_sinew_injury_disables_the_associated_body_form(self):
        engine = GameEngine()
        try:
            self.assertTrue(engine.initialize(seed="m3-injury-form", selected_bonuses=[], db_path=":memory:"))
            engine.player.techniques = []
            engine.player.active_technique_ids = []
            form = next(row for row in create_slice_techniques() if row.definition_id == "technique.breaking_step")
            engine.player.add_technique(form, auto_activate=True)
            self.assertEqual(1, len(engine._skills_for_character(engine.player)))
            engine.player.wounds.append({"definition_id": "wound.broken_sinew", "remaining_ticks": 20})
            self.assertEqual([], engine._skills_for_character(engine.player))
        finally:
            engine.shutdown()


class PreparedBreakthroughContracts(unittest.TestCase):
    def test_all_three_body_to_qi_routes_share_exact_predicates_and_never_regress(self):
        system = CultivationSystem()
        context = _context(20, {"place_kind": "landmark", "region_element": "Earth", "hour": 6})
        for definition_id in METHOD_DEFINITIONS:
            with self.subTest(method=definition_id):
                character, method = _ready_breakthrough(definition_id)
                before = cultivation_stat_budget(1, 9, character.talent, character.luck, character.cultivation.path)
                prepared, preview, _ = system.prepare_breakthrough(character, method, "safe", context)
                self.assertTrue(prepared)
                self.assertTrue(all(row["met"] for row in preview["requirements"]))
                success, _message, evidence = system.attempt_prepared_breakthrough(character, method, context, FixedRng(0.0))
                self.assertTrue(success)
                self.assertTrue(evidence["success"])
                self.assertEqual((2, 1), (character.cultivation.stage, character.cultivation.sublevel))
                after = cultivation_stat_budget(2, 1, character.talent, character.luck, character.cultivation.path)
                for stat in ("attack", "defense", "speed", "body", "soul"):
                    self.assertGreaterEqual(after[stat], before[stat])

    def test_failed_prepared_breakthrough_keeps_progress_and_adds_recovery_state(self):
        character, method = _ready_breakthrough("method.five_elements.fragmented")
        system = CultivationSystem()
        context = _context(21, {"place_kind": "landmark", "region_element": "Wood", "hour": 6})
        prepared, _preview, _ = system.prepare_breakthrough(character, method, "safe", context)
        self.assertTrue(prepared)
        success, _message, _evidence = system.attempt_prepared_breakthrough(character, method, context, FixedRng(0.999))
        self.assertFalse(success)
        self.assertEqual(100.0, character.cultivation.progress)
        self.assertTrue(character.cultivation.conditions)
        self.assertTrue(character.cultivation.conditions[-1]["recoverable"])

    def test_deterministic_m3_evidence_meets_dod(self):
        report = build_report()
        self.assertEqual(24, report["methodAudit"]["nodes"])
        self.assertEqual(0, report["methodAudit"]["purePercentageNodes"])
        self.assertEqual(15, report["techniqueAudit"]["sliceTechniques"])
        self.assertGreaterEqual(report["minimumTraceDivergence"], 0.45)
        self.assertTrue(all(row["noStatRegression"] for row in report["breakthroughMatrix"]))


if __name__ == "__main__":
    unittest.main()
