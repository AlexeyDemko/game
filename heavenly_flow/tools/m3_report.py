"""Deterministic M3 cultivation-method, technique and breakthrough evidence."""

from __future__ import annotations

import copy
import json

from characters.character import Character, CharacterType, CultivationState
from systems.cultivation import CultivationSystem
from systems.cultivation_methods import CultivationMethod, METHOD_DEFINITIONS
from systems.techniques import create_slice_techniques
from systems.power_budget import cultivation_stat_budget


class FixedRng:
    def __init__(self, value: float = 0.0):
        self.value = value

    def random(self) -> float:
        return self.value

    def uniform(self, low: float, high: float) -> float:
        return low + (high - low) * self.value


def _character(path: str = "Sword") -> Character:
    return Character(
        id=0, stable_id="actor_m3_evidence", name="Trace Cultivator",
        char_type=CharacterType.PLAYER,
        cultivation=CultivationState(stage=1, sublevel=1, progress=0.0, path=path),
        talent=50, luck=50, hp=100, max_hp=100, qi=100, max_qi=100,
    )


TRACE_PLANS = {
    "method.five_elements.fragmented": {
        "path": "Sword", "option": "five.anchor.wood",
        "actions": ("draw_wood", "generate", "resonate_place"),
        "contexts": (
            {"place_kind": "landmark", "region_element": "Wood", "hour": 10},
            {"place_kind": "settlement", "region_element": "Earth", "hour": 13},
            {"place_kind": "danger", "region_element": "Metal", "hour": 16},
        ),
        "socialPlan": "seek a sect diagram or change a spiritually distinct place",
    },
    "method.yin_yang.faded_turning": {
        "path": "Soul", "option": "yin.first.yin",
        "actions": ("accumulate_yin", "turn", "still"),
        "contexts": (
            {"place_kind": "landmark", "region_element": "Water", "hour": 23},
            {"place_kind": "landmark", "region_element": "Earth", "hour": 5},
            {"place_kind": "settlement", "region_element": "Wood", "hour": 7},
        ),
        "socialPlan": "find a consenting breath partner or accept solitary transition limits",
    },
    "method.precious_body.tarnished": {
        "path": "Body", "option": "body.first.bone",
        "actions": ("load_bone", "heat", "quench"),
        "contexts": (
            {"place_kind": "danger", "region_element": "Earth", "hour": 12},
            {"place_kind": "city", "region_element": "Fire", "hour": 14},
            {"place_kind": "landmark", "region_element": "Water", "hour": 19},
        ),
        "socialPlan": "secure a forge, healer and controlled labor rather than scripture",
    },
}


def _context(index: int, extra: dict) -> dict:
    return {
        "place_stable_id": f"place_m3_trace_{index}", "place_name": f"Trace Site {index}",
        "place_tags": [], "services": [], "place_known": True,
        "method_resource_owned": 3, "current_tick": index * 10, "witness_count": 1,
        **extra,
    }


def _run_trace(definition_id: str) -> dict:
    spec = TRACE_PLANS[definition_id]
    method = CultivationMethod(definition_id)
    character = _character(spec["path"])
    first = method.definition.nodes[0]
    success, _message = method.choose_node(first.node_id, spec["option"])
    assert success
    system = CultivationSystem()
    records = []
    signature = set()
    for index, (action_id, context_data) in enumerate(zip(spec["actions"], spec["contexts"]), start=1):
        context = _context(index, context_data)
        preview = system.preview_session(character, method, {
            "hours": 4, "focus": next(row.focus for row in method.definition.actions if row.action_id == action_id),
            "action_id": action_id,
        }, context)
        result = system.resolve_session(character, method, preview, FixedRng(0.25), "continue")
        records.append({
            "action": action_id, "placeKind": context["place_kind"], "hour": context["hour"],
            "risk": preview["riskTier"], "gain": result.get("actualGain", 0),
            "stateDelta": result.get("deltas", {}).get("method", {}),
        })
        signature.update({f"action:{action_id}", f"place:{context['place_kind']}", f"hourBand:{context['hour'] // 6}"})
    signature.add("social:" + spec["socialPlan"])
    signature.update("combat:" + row for row in method.definition.combat_technique_ids)
    return {
        "method": method.name, "methodDefinitionId": definition_id,
        "nodeChoice": spec["option"], "sessions": records,
        "socialPlan": spec["socialPlan"],
        "combatPlan": list(method.definition.combat_technique_ids),
        "finalState": copy.deepcopy(method.state),
        "signature": sorted(signature),
    }


def _divergence(left: dict, right: dict) -> float:
    a, b = set(left["signature"]), set(right["signature"])
    return round(1.0 - len(a & b) / max(1, len(a | b)), 4)


def _ready_breakthrough(definition_id: str) -> tuple[Character, CultivationMethod]:
    path = TRACE_PLANS[definition_id]["path"]
    character = _character(path)
    character.cultivation.stage = 1
    character.cultivation.sublevel = 9
    character.cultivation.progress = 100.0
    character.cultivation.vessel = {part: 75.0 for part in character.cultivation.vessel}
    character.cultivation.meridians["opened"] = [f"meridian_{index}" for index in range(5)]
    character.cultivation.meridians["topology_id"] = "topology.m3.prepared"
    method = CultivationMethod(definition_id)
    method.completed_sessions = 8
    method.insight = method.insight_required
    if definition_id == "method.five_elements.fragmented":
        method.state["cycle_links"] = 5
        method.state["imbalance"] = 0.0
        method.state["world_proofs"] = ["place_m3_resonance"]
    elif definition_id == "method.yin_yang.faded_turning":
        method.node_choices[method.definition.nodes[0].node_id] = "yin.first.yin"
        method.node_choices[method.definition.nodes[1].node_id] = "yin.dusk.partner"
        method.node_choices[method.definition.nodes[2].node_id] = "yin.storage.seas"
        method.state["transition_contexts"] = ["dawn:ridge", "dusk:city", "dawn:marsh"]
        method.proofs.append({"type": "paired_transition", "source": "actor_m3_partner"})
    else:
        method.node_choices[method.definition.nodes[0].node_id] = "body.first.bone"
        method.state["parts"]["bone"]["temper"] = 75.0
        method.state["parts"]["organs"]["damage"] = 0.0
        method.state["true_load_proofs"] = 1
        method.state["quench_proofs"] = 1
        method.state["material_proofs"] = 1
    return character, method


def _breakthrough_matrix() -> list[dict]:
    system = CultivationSystem()
    rows = []
    context = _context(9, {"place_kind": "landmark", "region_element": "Earth", "hour": 6})
    for definition_id in METHOD_DEFINITIONS:
        character, method = _ready_breakthrough(definition_id)
        before = cultivation_stat_budget(1, 9, character.talent, character.luck, character.cultivation.path)
        prepared, preview, _message = system.prepare_breakthrough(character, method, "safe", context)
        success, result_message, evidence = system.attempt_prepared_breakthrough(
            character, method, context, FixedRng(0.0),
        )
        after = cultivation_stat_budget(2, 1, character.talent, character.luck, character.cultivation.path)
        rows.append({
            "methodDefinitionId": definition_id, "prepared": prepared, "success": success,
            "requirementsMet": all(row["met"] for row in preview["requirements"]),
            "beforeRealm": "Body Refinement 9", "afterRealm": character.cultivation.get_stage_name(),
            "noStatRegression": all(after[key] >= before[key] for key in ("attack", "defense", "speed", "body", "soul")),
            "foundationGrade": evidence.get("grade", ""), "message": result_message,
        })
    return rows


def build_report() -> dict:
    definitions = list(METHOD_DEFINITIONS.values())
    nodes = [node for definition in definitions for node in definition.nodes]
    options = [option for node in nodes for option in node.options]
    techniques = create_slice_techniques()
    traces = [_run_trace(definition.definition_id) for definition in definitions]
    divergence = []
    for left_index, left in enumerate(traces):
        for right in traces[left_index + 1:]:
            divergence.append({
                "pair": [left["methodDefinitionId"], right["methodDefinitionId"]],
                "divergence": _divergence(left, right),
            })
    state_dimensions = sum(len(CultivationMethod(row.definition_id).state) for row in definitions)
    flaw_definitions = [flaw for definition in definitions for flaw in definition.flaws]
    return {
        "milestone": "M3",
        "methodAudit": {
            "definitions": len(definitions), "nodes": len(nodes), "options": len(options),
            "allNodesEightPerMethod": all(len(row.nodes) == 8 for row in definitions),
            "behavioralOptions": sum(bool(option.behavior_types) for option in options),
            "connectedOptions": sum(len(option.connections) >= 2 for option in options),
            "purePercentageNodes": sum(
                all("%" in option.effect and not option.unlocks for option in node.options) for node in nodes
            ),
            "methodResources": len({row.resource_name for row in definitions}),
            "methodStateDimensions": state_dimensions,
            "flawEvolutionDefinitions": len(flaw_definitions),
        },
        "techniqueAudit": {
            "sliceTechniques": len(techniques),
            "typedEffects": sum(bool(row.move and row.move.effect_modules) for row in techniques),
            "visibleTells": sum(bool(row.move and row.move.tells) for row in techniques),
            "authoredCounters": sum(bool(row.move and row.move.counters) for row in techniques),
            "chainLinked": sum(bool(row.move and (row.move.produces_tags or row.move.consumes_tags)) for row in techniques),
        },
        "traces": traces,
        "traceDivergence": divergence,
        "minimumTraceDivergence": min(row["divergence"] for row in divergence),
        "breakthroughMatrix": _breakthrough_matrix(),
    }


def main() -> None:
    print(json.dumps(build_report(), indent=2, ensure_ascii=False, sort_keys=True))


if __name__ == "__main__":
    main()
