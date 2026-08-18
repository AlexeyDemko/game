"""Cultivation sessions, internal state and prepared breakthroughs (M3)."""

from __future__ import annotations

import copy
import random
from typing import Any, Dict, TYPE_CHECKING

from core.config import BASE_CULTIVATION_PROGRESS_PER_TICK, CULTIVATION_STAGES, CULTIVATION_SUBLEVELS
from core.ids import new_instance_id
from systems.cultivation_methods import BODY_PARTS, FIVE_ELEMENTS

if TYPE_CHECKING:
    from characters.character import Character


SESSION_HOURS = (2, 4, 8, 12)
SESSION_FOCI = ("progress", "insight", "purification", "meridian", "healing", "method_state")
RISK_TIERS = ((18, "safe"), (38, "caution"), (60, "high"), (101, "severe"))


def _risk_tier(score: float) -> str:
    return next(label for ceiling, label in RISK_TIERS if score < ceiling)


def _clamp(value: float, minimum: float = 0.0, maximum: float = 100.0) -> float:
    return max(minimum, min(maximum, float(value)))


class CultivationSystem:
    """Pure preview/resolve service; GameEngine owns time, inventory and notifications."""

    def __init__(self):
        self.path_bonuses = {
            "Sword": {"attack": 1.2, "defense": 0.9, "speed": 1.0},
            "Body": {"attack": 1.0, "defense": 1.3, "speed": 0.9},
            "Soul": {"attack": 1.1, "defense": 0.8, "speed": 1.1},
        }
        self.base_progress_per_sublevel = 100.0
        self.breakthrough_chances = {1: 0.95, 2: 0.85, 3: 0.70, 4: 0.55, 5: 0.40}

    # ------------------------------------------------------------------
    # Legacy ambient cultivation and NPC breakthroughs
    # ------------------------------------------------------------------
    def calculate_cultivation_speed(
        self, character: "Character", qi_density: int = 5,
        technique_multiplier: float = 1.0, bonuses: float = 0.0, penalties: float = 0.0,
    ) -> float:
        talent_modifier = character.cultivation_speed_multiplier
        qi_modifier = max(0.45, 0.72 + 0.056 * qi_density)
        path_modifier = self.get_path_speed_bonus(character.cultivation.path)
        realm_modifier = 1.0 / (1.0 + (character.cultivation.stage - 1) * 0.32 + (character.cultivation.sublevel - 1) * 0.035)
        flow_modifier = float(getattr(character, "cultivation_flow", 1.0))
        return BASE_CULTIVATION_PROGRESS_PER_TICK * talent_modifier * technique_multiplier * qi_modifier * path_modifier * realm_modifier * flow_modifier * max(0.0, 1.0 + bonuses - penalties)

    def get_path_speed_bonus(self, path: str) -> float:
        return self.path_bonuses.get(path, {}).get("speed", 1.0)

    def get_breakthrough_chance(self, character: "Character", items_bonus: float = 0.0) -> float:
        if not character.cultivation.can_breakthrough():
            return 0.0
        base = self.breakthrough_chances.get(character.cultivation.stage, 0.30)
        if character.cultivation.sublevel < CULTIVATION_SUBLEVELS:
            base = min(0.98, base + 0.08)
        return max(0.05, min(0.98, base + character.talent / 100.0 * 0.15 + items_bonus + float(getattr(character, "breakthrough_chance_bonus", 0.0))))

    def attempt_breakthrough(self, character: "Character", use_items: bool = False, items_bonus: float = 0.0) -> tuple[bool, str]:
        """Compatibility resolver for NPCs and minor sublevels.

        Player major-realm transitions are routed through a prepared dossier by
        GameEngine.  Background NPC simulation can still use this compact path.
        """
        if not character.is_alive:
            return False, "Cannot breakthrough: character is dead"
        if not character.cultivation.can_breakthrough():
            return False, "Not ready for breakthrough"
        chance = self.get_breakthrough_chance(character, items_bonus if use_items else 0.0)
        if random.random() < chance:
            return self._apply_successful_breakthrough(character)
        return self._apply_failed_breakthrough(character, 0.2)

    def _apply_successful_breakthrough(self, character: "Character") -> tuple[bool, str]:
        cult = character.cultivation
        if cult.sublevel < CULTIVATION_SUBLEVELS:
            cult.sublevel += 1
            cult.progress = 0.0
            return True, f"Breakthrough successful! Reached {cult.get_stage_name()} Level {cult.sublevel}."
        if cult.stage < len(CULTIVATION_STAGES):
            old_stage = cult.get_stage_name()
            cult.stage += 1
            cult.sublevel = 1
            cult.progress = 0.0
            cult.qi_pressure = min(35.0, cult.qi_pressure)
            character.heal(character.max_hp)
            return True, f"Major Breakthrough! Advanced from {old_stage} to {cult.get_stage_name()}!"
        return False, "Already at maximum cultivation realm"

    def _apply_failed_breakthrough(self, character: "Character", severity: float) -> tuple[bool, str]:
        cult = character.cultivation
        cult.qi_pressure = _clamp(cult.qi_pressure + 12 + severity * 20)
        condition = {
            "condition_id": new_instance_id("condition"),
            "definition_id": "condition.breakthrough_backlash",
            "name": "Breakthrough Backlash",
            "severity": "major" if severity >= 0.5 else "minor",
            "remaining_ticks": 36 if severity >= 0.5 else 18,
            "recoverable": True,
        }
        cult.conditions.append(condition)
        return False, "Breakthrough failed; progress remains, but a recoverable backlash now blocks another ritual."

    # ------------------------------------------------------------------
    # Session preview and resolution
    # ------------------------------------------------------------------
    @staticmethod
    def _environment_fit(method, action_id: str, context: dict) -> tuple[float, list[dict]]:
        kind = str(context.get("place_kind", ""))
        tags = set(context.get("place_tags", []))
        services = set(context.get("services", []))
        region_element = str(context.get("region_element", "None"))
        hour = int(context.get("hour", 0)) % 24
        fit = 0.72
        rules = []

        if method.definition_id == "method.five_elements.fragmented":
            if action_id.startswith("draw_"):
                element = action_id.split("_", 1)[1].title()
                matched = region_element == element or kind == "landmark" or "Cultivation" in services
                fit = 1.18 if matched else 0.55
                rules.append({"id": "session.element_place", "label": f"{element} resonance {'matches' if matched else 'is absent from'} the known environment", "impact": "gain" if matched else "risk"})
            elif action_id == "resonate_place":
                fit = 1.15 if kind in {"landmark", "danger"} else 0.88
            elif action_id in {"purge", "suppress"}:
                fit = 1.08 if kind in {"settlement", "sect", "landmark"} else 0.82
        elif method.definition_id == "method.yin_yang.faded_turning":
            is_night = hour >= 18 or hour < 6
            transition = hour in {5, 6, 17, 18}
            if action_id == "accumulate_yin":
                fit = 1.22 if is_night or kind == "landmark" else 0.58
                rules.append({"id": "session.yin_window", "label": "Night/shade supports Yin" if fit > 1 else "Daylight resists Yin storage", "impact": "gain" if fit > 1 else "risk"})
            elif action_id == "accumulate_yang":
                fit = 1.20 if not is_night or "Pill Pavilion" in services else 0.58
            elif action_id in {"turn", "share_breath"}:
                fit = 1.25 if transition else 0.52
                rules.append({"id": "session.transition_window", "label": "Known dawn/dusk transition" if transition else "Outside the safe transition window", "impact": "gain" if transition else "risk"})
            elif action_id == "still":
                fit = 1.12 if kind in {"settlement", "sect", "landmark"} else 0.78
        else:
            if action_id.startswith("load_"):
                matched = kind == "danger" or "Expedition" in services or "remote" in tags
                fit = 1.20 if matched else 0.62
            elif action_id in {"heat", "infuse"}:
                matched = kind in {"city", "sect"} or bool({"Pill Pavilion", "Sect Hall"}.intersection(services))
                fit = 1.18 if matched else 0.58
            elif action_id == "quench":
                matched = kind in {"landmark", "settlement"} or region_element == "Water"
                fit = 1.20 if matched else 0.64
            elif action_id == "recover":
                fit = 1.15 if kind in {"city", "settlement", "sect"} else 0.72
        return fit, rules

    def preview_session(self, character: "Character", method, plan: dict, context: dict) -> dict:
        hours = int(plan.get("hours", 4) or 4)
        focus = str(plan.get("focus") or "method_state")
        action_id = str(plan.get("action_id") or plan.get("actionId") or "")
        action = next((row for row in method.definition.actions if row.action_id == action_id), None)
        reasons = []
        eligible = True
        if hours not in SESSION_HOURS:
            eligible = False
            reasons.append("Session duration must be 2, 4, 8 or 12 hours.")
        if focus not in SESSION_FOCI:
            eligible = False
            reasons.append("Unknown session focus.")
        if not action:
            eligible = False
            reasons.append("Choose a method action.")
        elif action.requires_option and not method.has_option(action.requires_option):
            eligible = False
            reasons.append(f"{action.name} requires {action.requires_option}.")
        if method.definition_id == "method.five_elements.fragmented" and action_id == "generate":
            if float(method.state.get("imbalance", 0.0)) >= 60.0 and not method.has_option("five.excess.mutation"):
                eligible = False
                reasons.append("Imbalance ≥60 blocks ordinary generation until it is suppressed or transformed.")
        if method.definition_id == "method.yin_yang.faded_turning" and action_id == "turn":
            if float(method.state.get("turbulence", 0.0)) >= 90.0:
                eligible = False
                reasons.append("Turbulence ≥90 makes an ordinary turn impossible; still it or use an authored forced route.")
        if method.definition_id == "method.precious_body.tarnished":
            parts = method.state.get("parts", {})
            if hours > 4 and float(parts.get("organs", {}).get("damage", 0.0)) >= 35.0:
                eligible = False
                reasons.append("Major organ damage caps cultivation sessions at four hours until treated.")
            if action_id == "load_sinew" and any(row.get("definition_id") == "wound.broken_sinew" for row in character.wounds):
                eligible = False
                reasons.append("A torn sinew disables Sinew Load.")
            if action_id == "quench" and float(method.state.get("heat", 0.0)) < 5.0:
                eligible = False
                reasons.append("Quench requires stored tempering heat.")
            if action_id == "infuse" and float(method.state.get("heat", 0.0)) < 10.0:
                eligible = False
                reasons.append("Material infusion requires a heated vessel.")
        if action_id == "infuse" and int(context.get("method_resource_owned", 0)) < method.resource_per_refinement:
            eligible = False
            reasons.append(f"Infusion requires {method.resource_per_refinement} × {method.resource_name}.")
        if character.cultivation.progress >= 100 and focus == "progress":
            eligible = False
            reasons.append("Progress is capped by a breakthrough bottleneck; choose preparation or healing.")

        fit, environment_rules = self._environment_fit(method, action_id, context)
        injury_load = len(character.wounds) * 8.0 + len(character.cultivation.conditions) * 7.0
        duration_load = {2: 0.0, 4: 5.0, 8: 15.0, 12: 28.0}.get(hours, 28.0)
        method_risk = 10.0
        state = method.state
        if method.definition_id == "method.five_elements.fragmented":
            method_risk += float(state.get("imbalance", 0.0)) * 0.55 + float(state.get("impurity", 0.0)) * 0.22
        elif method.definition_id == "method.yin_yang.faded_turning":
            method_risk += float(state.get("turbulence", 0.0)) * 0.60
        else:
            max_stress = max(float(row.get("stress", 0.0)) for row in state.get("parts", {}).values())
            method_risk += max_stress * 0.48 + float(state.get("recovery_debt", 0.0)) * 0.25
        environment_mismatch = max(0.0, (1.0 - fit) * 42.0)
        fatigue = float(character.cultivation.fatigue) * 0.35
        risk_score = _clamp(method_risk + duration_load + injury_load + environment_mismatch + fatigue - (7.0 if focus in {"healing", "purification"} else 0.0))
        tier = _risk_tier(risk_score)

        base = hours * (2.5 + character.talent / 100.0 * 1.4) * fit
        focus_factor = {"progress": 1.0, "insight": 0.35, "purification": 0.20, "meridian": 0.28, "healing": 0.08, "method_state": 0.42}.get(focus, 0.2)
        gain = base * focus_factor
        gain_min = max(0.0, gain * (0.90 if tier in {"safe", "caution"} else 0.75))
        gain_max = max(gain_min, gain * (1.08 if tier != "severe" else 0.92))
        rules = [
            {"id": "session.duration", "label": f"{hours}h load contributes {duration_load:.0f} risk", "impact": "risk" if duration_load else "neutral"},
            {"id": "session.method_fit", "label": f"Method/environment fit ×{fit:.2f}", "impact": "gain" if fit >= 1 else "risk"},
            {"id": "session.internal_state", "label": f"Current method instability contributes {method_risk:.0f} risk", "impact": "risk"},
            *environment_rules,
        ]
        active_rules = method.active_rule_set()
        rules.extend({
            "id": f"method.node.{row['optionId']}",
            "label": f"{row['optionName']}: {row['effect']} — price: {row['tradeoff']}",
            "impact": "rule",
        } for row in active_rules["chosenOptions"])
        if method.definition_id == "method.five_elements.fragmented":
            rules.append({"id": "method.threshold.imbalance", "label": "Imbalance 35 warns; 60 blocks ordinary generation", "impact": "risk"})
        elif method.definition_id == "method.yin_yang.faded_turning":
            rules.append({"id": "method.threshold.turbulence", "label": "Turbulence 60 burns a meridian; 90 blocks ordinary turning", "impact": "risk"})
        else:
            rules.append({"id": "method.threshold.stress", "label": "Part stress 70 warns; 100 becomes damage and a named scar", "impact": "risk"})
        warning = risk_score >= 38.0
        return {
            "planId": str(plan.get("plan_id") or plan.get("planId") or new_instance_id("session")),
            "methodId": method.method_id, "methodDefinitionId": method.definition_id,
            "actionId": action_id, "actionName": action.name if action else "Unknown action",
            "focus": focus, "hours": hours, "eligible": eligible, "reasons": reasons,
            "gainMin": round(gain_min, 2), "gainMax": round(gain_max, 2),
            "riskScore": round(risk_score, 1), "riskTier": tier, "warningRequired": warning,
            "warningThreshold": 38, "environmentFit": round(fit, 3),
            "placeId": context.get("place_stable_id", ""), "placeName": context.get("place_name", "Unknown"),
            "startHour": int(context.get("hour", 0)), "rules": rules,
            "activeMethodRules": active_rules,
            "unknownFactors": [] if context.get("place_known", True) else ["local Qi character"],
        }

    def resolve_session(self, character: "Character", method, preview: dict, rng, response: str = "continue") -> dict:
        if not preview.get("eligible"):
            return {"success": False, "status": "rejected", "summary": "; ".join(preview.get("reasons", [])), "preview": preview}
        if response == "stop":
            return {"success": True, "status": "stopped", "summary": "The session ended at the warning without changing internal state.", "preview": preview, "actualGain": 0.0, "deltas": {}}

        load = 0.58 if response == "reduce" else 1.0
        hours = max(1.0, float(preview["hours"]) * load)
        focus = preview["focus"]
        action_id = preview["actionId"]
        actual_gain = rng.uniform(float(preview["gainMin"]), float(preview["gainMax"])) * load
        deltas: dict[str, Any] = {"method": {}, "vessel": {}, "foundation": {}, "meridians": []}
        state = method.state

        if method.definition_id == "method.five_elements.fragmented":
            reservoirs = state["reservoirs"]
            if action_id.startswith("draw_"):
                element = action_id.split("_", 1)[1].title()
                amount = hours * 4.2 * float(preview["environmentFit"])
                reservoirs[element] = _clamp(reservoirs.get(element, 0.0) + amount, 0, 140 if element == state.get("dominant_element") else 100)
                deltas["method"][element] = round(amount, 1)
            elif action_id == "generate":
                source = max(FIVE_ELEMENTS, key=lambda row: reservoirs.get(row, 0.0))
                target = FIVE_ELEMENTS[(FIVE_ELEMENTS.index(source) + 1) % len(FIVE_ELEMENTS)]
                amount = min(reservoirs[source], hours * 3.0)
                reservoirs[source] -= amount
                reservoirs[target] = _clamp(reservoirs[target] + amount * (0.82 if method.has_option("five.link.orthodox") else 0.68))
                state["cycle_links"] = min(5, int(state.get("cycle_links", 2)) + 1)
                deltas["method"]["conversion"] = f"{source} → {target} ({amount:.1f})"
            elif action_id == "suppress":
                before = float(state.get("imbalance", 0.0))
                state["imbalance"] = max(0.0, before - hours * 5.0)
                deltas["method"]["imbalance"] = round(state["imbalance"] - before, 1)
            elif action_id == "purge":
                before = float(state.get("impurity", 0.0))
                state["impurity"] = max(0.0, before - hours * 4.5)
                deltas["method"]["impurity"] = round(state["impurity"] - before, 1)
            elif action_id == "resonate_place":
                proof_key = preview["placeId"]
                if proof_key and proof_key not in state["world_proofs"]:
                    state["world_proofs"].append(proof_key)
                    method.proofs.append({"type": "world_resonance", "source": proof_key})
                deltas["method"]["worldProof"] = proof_key
            elif action_id == "vent":
                spent = min(max(reservoirs.values()), hours * 5.0)
                state["impurity"] = _clamp(state.get("impurity", 0.0) + spent * 0.45)
                state["imbalance"] = max(0.0, state.get("imbalance", 0.0) - spent * 0.3)
                deltas["method"]["vented"] = round(spent, 1)
            values = list(reservoirs.values())
            state["imbalance"] = round(max(values) - min(values), 2)
        elif method.definition_id == "method.yin_yang.faded_turning":
            if action_id == "accumulate_yin":
                amount = hours * 5.0 * float(preview["environmentFit"])
                state["yin"] = _clamp(state.get("yin", 0.0) + amount)
                state["polarity"] = "yin"
                state["moon_marks"] = int(state.get("moon_marks", 0)) + 1
                deltas["method"]["yin"] = round(amount, 1)
            elif action_id == "accumulate_yang":
                amount = hours * 5.0 * float(preview["environmentFit"])
                state["yang"] = _clamp(state.get("yang", 0.0) + amount)
                state["polarity"] = "yang"
                state["sun_marks"] = int(state.get("sun_marks", 0)) + 1
                deltas["method"]["yang"] = round(amount, 1)
            elif action_id in {"turn", "force_turn"}:
                state["polarity"] = "yang" if state.get("polarity") == "yin" else "yin"
                safe = float(preview["environmentFit"]) >= 1.0 or method.has_option("yin.dusk.diagram")
                turbulence = -6.0 if safe else 13.0 * load
                state["turbulence"] = _clamp(state.get("turbulence", 0.0) + turbulence)
                state["transition_count"] = int(state.get("transition_count", 0)) + 1
                context_key = f"{preview['placeId']}:{preview['startHour'] // 6}"
                if context_key not in state["transition_contexts"]:
                    state["transition_contexts"].append(context_key)
                    method.proofs.append({"type": "polarity_transition", "source": context_key})
                deltas["method"]["polarity"] = state["polarity"]
                deltas["method"]["turbulence"] = round(turbulence, 1)
            elif action_id == "discharge":
                pole = state.get("polarity", "yin")
                spent = min(state.get(pole, 0.0), hours * 4.0)
                state[pole] -= spent
                actual_gain *= 1.0 + spent / 100.0
                deltas["method"]["discharged"] = round(spent, 1)
            elif action_id == "still":
                before = state.get("turbulence", 0.0)
                state["turbulence"] = max(0.0, before - hours * 6.0)
                deltas["method"]["turbulence"] = round(state["turbulence"] - before, 1)
            elif action_id == "share_breath":
                before = state.get("turbulence", 0.0)
                state["turbulence"] = max(0.0, before - hours * 4.0)
                method.proofs.append({"type": "paired_transition", "source": preview["placeId"]})
                deltas["method"]["pairedProof"] = True
        else:
            parts = state["parts"]
            if action_id.startswith("load_"):
                part = action_id.split("_", 1)[1]
                row = parts[part]
                temper = hours * 4.1 * float(preview["environmentFit"])
                stress = hours * (3.2 if response == "reduce" else 5.2)
                row["temper"] = _clamp(row.get("temper", 0.0) + temper)
                row["stress"] = _clamp(row.get("stress", 0.0) + stress)
                state["recovery_debt"] = _clamp(state.get("recovery_debt", 0.0) + stress * 0.35)
                proof_key = f"{part}:{preview['placeId']}"
                existing_loads = {f"{row.get('part')}:{row.get('source')}" for row in method.proofs if row.get("type") == "true_load"}
                if hours >= 4 and preview["environmentFit"] >= 1.0 and proof_key not in existing_loads:
                    state["true_load_proofs"] = int(state.get("true_load_proofs", 0)) + 1
                    method.proofs.append({"type": "true_load", "part": part, "source": preview["placeId"]})
                deltas["method"][part] = {"temper": round(temper, 1), "stress": round(stress, 1)}
            elif action_id == "heat":
                amount = hours * 7.0 * float(preview["environmentFit"])
                state["heat"] = _clamp(state.get("heat", 0.0) + amount)
                deltas["method"]["heat"] = round(amount, 1)
            elif action_id == "quench":
                heat = state.get("heat", 0.0)
                removed = min(heat, hours * 9.0)
                state["heat"] = max(0.0, heat - removed)
                for row in parts.values():
                    row["stress"] = max(0.0, row.get("stress", 0.0) - removed * 0.10)
                if removed >= 10:
                    state["quench_proofs"] = int(state.get("quench_proofs", 0)) + 1
                    method.proofs.append({"type": "quench", "source": preview["placeId"]})
                deltas["method"]["quenchedHeat"] = round(removed, 1)
            elif action_id == "recover":
                removed = hours * 5.5 * float(preview["environmentFit"])
                for row in parts.values():
                    row["stress"] = max(0.0, row.get("stress", 0.0) - removed)
                    row["damage"] = max(0.0, row.get("damage", 0.0) - removed * 0.25)
                state["recovery_debt"] = max(0.0, state.get("recovery_debt", 0.0) - removed)
                deltas["method"]["recoveredStress"] = round(removed, 1)
            elif action_id == "infuse":
                state["material_proofs"] = int(state.get("material_proofs", 0)) + 1
                method.proofs.append({"type": "material_infusion", "source": preview["placeId"]})
                deltas["method"]["materialProof"] = state["material_proofs"]

        # Shared persistent anatomy/foundation effects.
        cult = character.cultivation
        if method.definition_id == "method.five_elements.fragmented" and float(state.get("imbalance", 0.0)) >= 35.0:
            if not any(row.get("definition_id") == "deviation.elemental_imbalance" for row in cult.deviations):
                cult.deviations.append({
                    "deviation_id": new_instance_id("condition"), "definition_id": "deviation.elemental_imbalance",
                    "name": "Elemental Imbalance", "severity": "major" if state["imbalance"] >= 60 else "minor",
                    "source_session_id": preview["planId"], "recoverable": True,
                })
        elif method.definition_id == "method.yin_yang.faded_turning" and float(state.get("turbulence", 0.0)) >= 60.0:
            if not any(row.get("definition_id") == "condition.meridian_burn" for row in cult.conditions):
                cult.conditions.append({
                    "condition_id": new_instance_id("condition"), "definition_id": "condition.meridian_burn",
                    "name": "Dusk Meridian Burn", "severity": "major" if state["turbulence"] >= 90 else "minor",
                    "remaining_ticks": 48, "recoverable": True,
                })
                cult.meridians.setdefault("blocked", []).append("dusk_gate")
        elif method.definition_id == "method.precious_body.tarnished":
            for part, row in state.get("parts", {}).items():
                if float(row.get("stress", 0.0)) < 100.0:
                    continue
                row["stress"] = 72.0
                row["damage"] = _clamp(row.get("damage", 0.0) + 28.0)
                if not row.get("scar"):
                    row["scar"] = f"Tempering Scar: {part.title()}"
                definition_id = f"condition.tempering_scar.{part}"
                if not any(item.get("definition_id") == definition_id for item in cult.conditions):
                    cult.conditions.append({
                        "condition_id": new_instance_id("condition"), "definition_id": definition_id,
                        "name": row["scar"], "severity": "major", "remaining_ticks": 72,
                        "recoverable": True, "body_part": part,
                    })
        if focus == "progress":
            actual_gain = cult.add_progress(actual_gain)
        elif focus == "insight":
            method.insight += actual_gain * 2.0
            actual_gain = cult.add_progress(actual_gain)
        elif focus == "purification":
            cult.foundation["purity"] = _clamp(cult.foundation.get("purity", 0.0) + hours * 2.2)
            cult.qi_pressure = _clamp(cult.qi_pressure - hours * 2.0)
            deltas["foundation"]["purity"] = round(hours * 2.2, 1)
            actual_gain = cult.add_progress(actual_gain)
        elif focus == "meridian":
            opened = cult.meridians.setdefault("opened", [])
            if len(opened) < 5:
                meridian = f"meridian.{method.archetype.lower().replace(' ', '_').replace('–', '_')}.{len(opened) + 1}"
                if meridian not in opened:
                    opened.append(meridian)
                    deltas["meridians"].append(meridian)
            cult.foundation["coherence"] = _clamp(cult.foundation.get("coherence", 0.0) + hours * 1.8)
            actual_gain = cult.add_progress(actual_gain)
        elif focus == "healing":
            cult.fatigue = _clamp(cult.fatigue - hours * 7.0)
            cult.foundation["stability"] = _clamp(cult.foundation.get("stability", 0.0) + hours * 1.7)
            actual_gain = cult.add_progress(actual_gain)
        else:
            cult.foundation["coherence"] = _clamp(cult.foundation.get("coherence", 0.0) + hours * 1.1)
            actual_gain = cult.add_progress(actual_gain)

        vessel_part = {
            "method.five_elements.fragmented": "meridians",
            "method.yin_yang.faded_turning": "organs",
            "method.precious_body.tarnished": "bone",
        }[method.definition_id]
        if vessel_part != "meridians":
            cult.vessel[vessel_part] = _clamp(cult.vessel.get(vessel_part, 0.0) + hours * (1.6 if method.definition_id.endswith("tarnished") else 0.8))
            deltas["vessel"][vessel_part] = round(hours * (1.6 if method.definition_id.endswith("tarnished") else 0.8), 1)
        else:
            for part in cult.vessel:
                cult.vessel[part] = _clamp(cult.vessel[part] + hours * 0.35)
            deltas["vessel"]["all"] = round(hours * 0.35, 1)

        cult.fatigue = _clamp(cult.fatigue + hours * (2.4 if response == "continue" else 1.2))
        cult.qi_pressure = _clamp(cult.qi_pressure + max(0.0, preview["riskScore"] - 25.0) * 0.12 * load)
        consequence = "completed"
        deviation = None
        effective_risk = float(preview["riskScore"]) * load
        if rng.random() < max(0.0, effective_risk - 42.0) / 120.0:
            consequence = "deviation"
            deviation = {
                "deviation_id": new_instance_id("condition"), "definition_id": f"deviation.{method.archetype.lower().replace(' ', '_').replace('–', '_')}",
                "name": f"{method.archetype} Deviation", "severity": "major" if effective_risk >= 70 else "minor",
                "source_session_id": preview["planId"], "recoverable": True,
            }
            cult.deviations.append(deviation)
            cult.foundation["stability"] = _clamp(cult.foundation.get("stability", 0.0) - (12 if effective_risk >= 70 else 6))

        cult.clamp_internal_state()
        method.completed_sessions += 1
        method.practice(max(0.0, actual_gain))
        record = {
            "sessionId": preview["planId"], "status": consequence, "method": method.definition_id,
            "actionId": action_id, "actionName": preview["actionName"], "focus": focus,
            "hours": round(hours, 1), "placeId": preview["placeId"], "placeName": preview["placeName"],
            "riskTier": preview["riskTier"], "riskScore": round(effective_risk, 1),
            "plannedGain": [preview["gainMin"], preview["gainMax"]], "actualGain": round(actual_gain, 2),
            "response": response, "deltas": deltas, "deviation": deviation,
            "activeMethodRules": copy.deepcopy(preview.get("activeMethodRules", {})),
            "rules": copy.deepcopy(preview["rules"]),
        }
        method.session_history.append(record)
        method.session_history = method.session_history[-40:]
        return {
            "success": True, "status": consequence,
            "summary": f"{preview['actionName']} completed over {hours:g}h: {actual_gain:.1f} cultivation progress." + (" A recoverable deviation formed." if deviation else ""),
            "actualGain": round(actual_gain, 2), "deltas": deltas, "deviation": deviation,
            "record": record, "preview": preview,
        }

    # ------------------------------------------------------------------
    # Prepared breakthrough dossier
    # ------------------------------------------------------------------
    def preview_breakthrough(self, character: "Character", method, approach: str, context: dict) -> dict:
        cult = character.cultivation
        approach = approach if approach in {"safe", "balanced", "desperate"} else "balanced"
        major = cult.is_major_breakthrough
        requirements = [{"id": "progress", "label": "Cultivation progress reached 100", "met": cult.progress >= 100.0}]
        if not major:
            chance = self.get_breakthrough_chance(character)
            return {
                "planId": new_instance_id("breakthrough"), "major": False, "approach": approach,
                "requirements": requirements, "eligible": all(row["met"] for row in requirements),
                "successMin": round(chance * 100), "successMax": round(chance * 100),
                "riskTier": "safe" if chance >= 0.9 else "caution", "consequences": ["advance one sublevel"],
                "foundationScore": self.foundation_score(character, method, context),
            }

        requirements.append({"id": "vessel", "label": "Average vessel readiness ≥65", "met": cult.vessel_readiness >= 65.0, "value": round(cult.vessel_readiness, 1)})
        opened = len(cult.meridians.get("opened", []))
        if method.definition_id == "method.five_elements.fragmented":
            requirements.extend([
                {"id": "meridians", "label": "Five opened elemental meridians", "met": opened >= 5, "value": opened},
                {"id": "links", "label": "At least two integrated cycle links", "met": int(method.state.get("cycle_links", 0)) >= 2},
                {"id": "balance", "label": "Elemental imbalance below 35", "met": float(method.state.get("imbalance", 100)) < 35, "value": round(float(method.state.get("imbalance", 0)), 1)},
                {"id": "world_proof", "label": "One distinct world resonance proof", "met": bool(method.state.get("world_proofs"))},
            ])
        elif method.definition_id == "method.yin_yang.faded_turning":
            storage_chosen = any(node_id.endswith(".3") for node_id in method.node_choices)
            requirements.extend([
                {"id": "meridians", "label": "Two opened polarity meridians", "met": opened >= 2, "value": opened},
                {"id": "transitions", "label": "Three transitions in distinct contexts", "met": len(method.state.get("transition_contexts", [])) >= 3, "value": len(method.state.get("transition_contexts", []))},
                {"id": "storage", "label": "Storage doctrine chosen", "met": storage_chosen},
                {"id": "social_or_solitary", "label": "Paired proof or solitary doctrine", "met": any(row.get("type") == "paired_transition" for row in method.proofs) or method.has_option("yin.social.solitary")},
            ])
        else:
            parts = method.state.get("parts", {})
            chosen_part = next((part for part in ("skin", "sinew", "bone") if method.has_option(f"body.first.{part}")), "bone")
            requirements.extend([
                {"id": "temper", "label": f"Chosen {chosen_part} temper ≥65", "met": float(parts.get(chosen_part, {}).get("temper", 0)) >= 65, "value": round(float(parts.get(chosen_part, {}).get("temper", 0)), 1)},
                {"id": "organ_health", "label": "No untreated major organ damage", "met": float(parts.get("organs", {}).get("damage", 0)) < 35},
                {"id": "true_load", "label": "One true load proof", "met": int(method.state.get("true_load_proofs", 0)) >= 1},
                {"id": "quench", "label": "One successful quench", "met": int(method.state.get("quench_proofs", 0)) >= 1},
                {"id": "material", "label": "One material infusion for meridian boring", "met": int(method.state.get("material_proofs", 0)) >= 1},
            ])

        missing = [row for row in requirements if not row["met"]]
        bypass = 2 if approach == "desperate" else 0
        eligible = len(missing) <= bypass and cult.progress >= 100.0
        foundation_score = self.foundation_score(character, method, context)
        base = {"safe": 0.96, "balanced": 0.90, "desperate": 0.66}[approach]
        base += (foundation_score - 65.0) / 500.0
        base -= max(0, len(missing) - bypass) * 0.20
        chance = max(0.08, min(0.98, base))
        consequences = {
            "safe": ["time-intensive stabilization", "failure creates minor recoverable backlash"],
            "balanced": ["foundation grade follows accumulated state", "failure creates a recovery task"],
            "desperate": ["up to two missing proofs may be replaced by trauma", "failure may create a permanent flaw"],
        }[approach]
        return {
            "planId": new_instance_id("breakthrough"), "major": True, "approach": approach,
            "methodDefinitionId": method.definition_id, "requirements": requirements,
            "missingCount": len(missing), "bypassCount": bypass, "eligible": eligible,
            "successMin": round(max(5, chance * 100 - 4)), "successMax": round(min(99, chance * 100 + 3)),
            "successChance": round(chance, 4),
            "riskTier": "caution" if approach == "safe" else "high" if approach == "balanced" else "severe",
            "consequences": consequences, "foundationScore": round(foundation_score, 1),
            "placeId": context.get("place_stable_id", ""), "preparedTick": context.get("current_tick", 0),
        }

    @staticmethod
    def foundation_score(character: "Character", method, context: dict) -> float:
        cult = character.cultivation
        method_integrity = min(100.0, len(method.node_choices) * 14.0 + method.completed_sessions * 2.5)
        relevant_insight = min(100.0, method.insight / max(1.0, method.insight_required) * 100.0)
        environment_fit = 75.0 if context.get("place_kind") in {"landmark", "sect"} else 55.0
        social_support = min(100.0, float(context.get("witness_count", 0)) * 18.0)
        permanent_flaw = 12.0 if "active" in method.flaw_states.values() else 4.0
        return _clamp(
            0.25 * cult.vessel_readiness + 0.25 * method_integrity
            + 0.20 * cult.meridian_coherence + 0.15 * relevant_insight
            + 0.10 * environment_fit + 0.05 * social_support - permanent_flaw
        )

    def prepare_breakthrough(self, character: "Character", method, approach: str, context: dict) -> tuple[bool, dict, str]:
        preview = self.preview_breakthrough(character, method, approach, context)
        if not preview["eligible"]:
            missing = [row["label"] for row in preview["requirements"] if not row["met"]]
            return False, preview, "Missing: " + "; ".join(missing)
        character.cultivation.breakthrough_plan = copy.deepcopy(preview)
        return True, preview, f"{approach.title()} breakthrough dossier prepared."

    def attempt_prepared_breakthrough(self, character: "Character", method, context: dict, rng) -> tuple[bool, str, dict]:
        plan = dict(character.cultivation.breakthrough_plan or {})
        if not plan:
            return False, "Prepare a breakthrough dossier first.", {}
        fresh = self.preview_breakthrough(character, method, plan.get("approach", "balanced"), context)
        # Preview and resolver share exact predicates; changed world/body state invalidates the plan.
        if not fresh["eligible"]:
            return False, "The prepared dossier is no longer valid; inspect changed requirements.", fresh
        before = {
            "stage": character.cultivation.stage, "sublevel": character.cultivation.sublevel,
            "vessel": character.cultivation.vessel_readiness,
        }
        chance = float(fresh.get("successChance", fresh.get("successMin", 0) / 100.0))
        roll = rng.random()
        if roll <= chance:
            success, message = self._apply_successful_breakthrough(character)
            score = float(fresh.get("foundationScore", 0))
            grade = "perfect" if score >= 90 else "superior" if score >= 80 else "sound" if score >= 68 else "common" if score >= 50 else "cracked"
            character.cultivation.foundation["grade"] = grade
            character.cultivation.foundation["stability"] = max(character.cultivation.foundation.get("stability", 0.0), score)
            character.cultivation.foundation["coherence"] = max(character.cultivation.foundation.get("coherence", 0.0), score * 0.9)
            character.cultivation.breakthrough_plan = {}
            method.level = max(method.level, character.cultivation.stage)
            return success, f"{message} Foundation grade: {grade}.", {
                "success": True, "roll": round(roll, 5), "chance": chance,
                "before": before, "after": {"stage": character.cultivation.stage, "sublevel": character.cultivation.sublevel},
                "grade": grade, "requirements": fresh["requirements"],
            }
        severity = 0.65 if plan.get("approach") == "desperate" else 0.30
        success, message = self._apply_failed_breakthrough(character, severity)
        if plan.get("approach") == "desperate" and rng.random() < 0.55:
            character.cultivation.deviations.append({
                "deviation_id": new_instance_id("condition"), "definition_id": "deviation.dusk_scar",
                "name": "Ritual Scar", "severity": "persistent", "recoverable": False,
                "source_plan_id": plan.get("planId"),
            })
        character.cultivation.breakthrough_plan = {}
        return success, message, {
            "success": False, "roll": round(roll, 5), "chance": chance,
            "before": before, "after": {"stage": character.cultivation.stage, "sublevel": character.cultivation.sublevel},
            "requirements": fresh["requirements"],
        }

    def can_reach_next_stage(self, character: "Character") -> bool:
        return character.cultivation.stage < len(CULTIVATION_STAGES)

    def get_requirements_for_next(self, character: "Character") -> Dict[str, Any]:
        cult = character.cultivation
        if cult.is_maximum_realm:
            return {"type": "maxed", "message": "Maximum cultivation reached"}
        return {
            "type": "stage" if cult.sublevel >= CULTIVATION_SUBLEVELS else "sublevel",
            "progress_needed": max(0.0, 100.0 - cult.progress),
            "requirements": ["Reach 100% progress", *( ["Prepare a method-specific breakthrough dossier"] if cult.sublevel >= CULTIVATION_SUBLEVELS else [] )],
            "next": cult.get_next_stage_name(), "success_chance": self.get_breakthrough_chance(character),
        }

    def estimate_time_to_breakthrough(self, character: "Character", qi_density: int = 5) -> int:
        if not character.is_alive:
            return -1
        needed = 100.0 - character.cultivation.progress
        if needed <= 0:
            return 0
        speed = self.calculate_cultivation_speed(character, qi_density=qi_density)
        return float("inf") if speed <= 0 else int(needed / speed) + 1
