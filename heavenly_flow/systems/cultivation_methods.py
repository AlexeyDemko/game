"""Authored primary cultivation methods and their behavioral state machines.

M3 deliberately keeps cultivation methods separate from combat manuals.  A
method owns a way of living: its schedule, places, internal resources, risks and
breakthrough proof.  Nodes therefore describe commands/rules/eligibility and
consequences; a supporting number is never the whole effect of an option.
"""

from __future__ import annotations

import copy
import random
from dataclasses import dataclass, field
from typing import Iterable

from core.ids import new_instance_id


FIVE_ELEMENTS = ("Wood", "Fire", "Earth", "Metal", "Water")
BODY_PARTS = ("skin", "sinew", "bone", "organs", "marrow")

STARTER_SCRIPTURES = {
    "method.five_elements.fragmented": ("scripture.scrap.cracked_five_phases", "Cracked Five-Phase Beggar Cycle", "Треснувший нищенский круг Пяти Фаз"),
    "method.yin_yang.faded_turning": ("scripture.scrap.faded_yin_yang", "Faded Yin–Yang Grave Leaf", "Выцветший могильный лист Инь-Ян"),
    "method.precious_body.tarnished": ("scripture.scrap.tarnished_body", "Tarnished Body-Tempering Notes", "Потускневшие записи закалки тела"),
}


@dataclass(frozen=True)
class MethodNodeOption:
    option_id: str
    name: str
    effect: str
    tradeoff: str
    unlocks: tuple[str, ...]
    behavior_types: tuple[str, ...]
    connections: tuple[str, ...]

    def to_dict(self, chosen: bool = False) -> dict:
        return {
            "id": self.option_id,
            "name": self.name,
            "effect": self.effect,
            "tradeoff": self.tradeoff,
            "unlocks": list(self.unlocks),
            "behaviorTypes": list(self.behavior_types),
            "connections": list(self.connections),
            "chosen": chosen,
        }


@dataclass(frozen=True)
class MethodNodeDefinition:
    node_id: str
    index: int
    name: str
    description: str
    options: tuple[MethodNodeOption, ...]
    proof_required: int
    future_realm: int = 1


@dataclass(frozen=True)
class MethodActionDefinition:
    action_id: str
    name: str
    focus: str
    description: str
    place_hint: str
    schedule_hint: str
    produces: tuple[str, ...]
    consumes: tuple[str, ...] = ()
    requires_option: str = ""


@dataclass(frozen=True)
class MethodFlawDefinition:
    flaw_id: str
    name: str
    kind: str
    trigger: str
    beneficial_exception: str
    cost: str


@dataclass(frozen=True)
class MethodDefinition:
    definition_id: str
    name: str
    archetype: str
    principle: str
    flaw: str
    resource_name: str
    resource_per_refinement: int
    nodes: tuple[MethodNodeDefinition, ...]
    actions: tuple[MethodActionDefinition, ...]
    combat_technique_ids: tuple[str, ...]
    flaws: tuple[MethodFlawDefinition, ...] = ()


def _option(
    option_id: str,
    name: str,
    effect: str,
    tradeoff: str,
    unlocks: Iterable[str],
    behavior_types: Iterable[str] = ("command", "rule"),
    connections: Iterable[str] = ("places", "combat"),
) -> MethodNodeOption:
    return MethodNodeOption(
        option_id, name, effect, tradeoff, tuple(unlocks),
        tuple(behavior_types), tuple(connections),
    )


def _node(prefix: str, index: int, name: str, description: str, options, future_realm: int = 1):
    return MethodNodeDefinition(
        f"node.{prefix}.{index}", index, name, description, tuple(options),
        proof_required=max(0, index - 1), future_realm=future_realm,
    )


FIVE_PHASE_NODES = (
    _node("five", 1, "Anchor Phase", "Choose the element through which the broken cycle first touches the world", [
        _option(f"five.anchor.{element.lower()}", element, f"Unlock Draw {element} at matching places and attune the first combat form", "The suppressing element becomes harder to store", (f"draw_{element.lower()}", f"affinity_{element.lower()}"), ("command", "eligibility"), ("places", "combat", "sects"))
        for element in FIVE_ELEMENTS
    ]),
    _node("five", 2, "Missing First Link", "Decide what the missing circulation diagram means", (
        _option("five.link.orthodox", "Orthodox Diagram", "Restore standard generation links and reveal safe conversion previews", "Requires scripture access; reverse conversion closes", ("orthodox_generation",), ("rule", "eligibility"), ("sects", "resources", "cultivation")),
        _option("five.link.graft", "Local Graft", "A place resonance may substitute one absent element", "The method now depends on living ecology", ("graft_element",), ("command", "eligibility"), ("places", "ecology", "resources")),
        _option("five.link.severed", "Severed Cycle", "Unlock Vent: spend an imbalance as an immediate burst or escape", "Vent creates impurity and may alarm witnesses", ("vent",), ("command", "consequence"), ("combat", "law", "wounds")),
    )),
    _node("five", 3, "Vessel Shape", "Choose how five reservoirs exchange pressure", (
        _option("five.vessel.lakes", "Five Lakes", "Each reservoir can be isolated, sealed and answered independently", "Every element must be managed by hand", ("seal_reservoir",), ("command", "rule"), ("cultivation", "combat", "resources")),
        _option("five.vessel.river", "Single River", "Overflow automatically enters the next generation link", "A blocked link stops the whole circulation", ("automatic_overflow",), ("rule", "consequence"), ("meridians", "combat", "cultivation")),
        _option("five.vessel.wheel", "Furnace Wheel", "Unlock Cycle Burn, consuming a complete cycle for a prepared combat charge", "Every use spends all five essences", ("cycle_burn",), ("command", "consequence"), ("combat", "resources", "wounds")),
    )),
    _node("five", 4, "Control Excess", "Give surplus Qi somewhere meaningful to go", (
        _option("five.excess.seal", "Suppression Seal", "Unlock a scouted counter-element seal", "Occupies the stance reaction and needs enemy knowledge", ("suppression_seal",), ("command", "eligibility"), ("combat", "knowledge", "techniques")),
        _option("five.excess.gift", "Gift to Land", "Return a reservoir to a place, changing its elemental state and local regard", "The invested essence leaves the player", ("gift_to_land",), ("command", "consequence"), ("places", "relationships", "ecology")),
        _option("five.excess.mutation", "Embrace Mutation", "Transform an imbalance into a named hybrid reservoir", "Deviation becomes visible to orthodox witnesses", ("hybrid_reservoir",), ("rule", "consequence"), ("wounds", "sects", "combat")),
    )),
    _node("five", 5, "Seasonal Concord", "Choose how the method acquires the right element at the right time", (
        _option("five.season.calendar", "Pilgrim Calendar", "Reveal seasonal windows and unlock a site pilgrimage proof", "Travel consumes the best hours elsewhere", ("season_forecast", "pilgrimage"), ("command", "eligibility"), ("time", "travel", "places")),
        _option("five.season.array", "Portable Array", "Deploy a limited matching environment away from its source", "Array components require upkeep", ("deploy_array",), ("command", "consequence"), ("crafting", "places", "resources")),
        _option("five.season.predatory", "Predatory Harvest", "Steal an exposed element from an actor or incident", "Creates ecological damage or hostility", ("predatory_harvest",), ("command", "consequence"), ("events", "ecology", "law")),
    )),
    _node("five", 6, "Combat Expression", "Lock the stance identity of the cycle", (
        _option("five.combat.generating", "Generating Stance", "Produced element tags reduce the next valid generation cost", "Suppression and interruption break the chain", ("stance_generating",), ("rule", "eligibility"), ("combat", "techniques", "resources")),
        _option("five.combat.conquering", "Conquering Stance", "Known elemental tells unlock suppression counters", "Unknown or false tells waste the prepared answer", ("stance_conquering",), ("rule", "eligibility"), ("combat", "knowledge", "techniques")),
        _option("five.combat.empty", "Empty Phase Feint", "Once per fight omit one phase to evade, then inherit instability", "The missing phase raises post-fight imbalance", ("stance_empty_phase",), ("command", "consequence"), ("combat", "wounds", "cultivation")),
    )),
    _node("five", 7, "Foundation Blueprint", "Define what will support Qi Condensation", (
        _option("five.foundation.pillars", "Five Pillars", "Require five distinct world proofs; each becomes a foundation pillar", "Breadth demands travel and diplomacy", ("foundation_five_pillars",), ("eligibility", "consequence"), ("breakthrough", "places", "relationships")),
        _option("five.foundation.sovereign", "Sovereign Element", "One dominant element may replace two proofs and shapes a domain", "Suppression of that element threatens the whole foundation", ("foundation_sovereign",), ("rule", "consequence"), ("breakthrough", "combat", "sects")),
        _option("five.foundation.landscape", "Living Landscape", "Bind one changed place as a living foundation pillar", "Damage to the place becomes a personal weakness", ("foundation_landscape",), ("eligibility", "consequence"), ("breakthrough", "places", "stories")),
    )),
    _node("five", 8, "Lower World Completion", "Preview the lineage this method may become", (
        _option("five.completion.perfect", "Perfect Cycle", "Every element converts safely and the lineage becomes orthodox", "All missing chapters and proofs are required", ("completion_perfect_cycle",), ("rule", "eligibility"), ("sects", "breakthrough", "ecology")),
        _option("five.completion.broken", "Heaven-Defying Broken Cycle", "Reverse one link as a permanent law exception", "The contradiction attracts future tribulation", ("completion_broken_cycle",), ("rule", "consequence"), ("tribulation", "combat", "stories")),
        _option("five.completion.concord", "Province Concord", "Regional ecology participates in the cycle and future inheritance", "The lineage inherits the province's elemental debt", ("completion_province_concord",), ("rule", "consequence"), ("ecology", "legacy", "stories")),
    ), future_realm=3),
)


YIN_YANG_NODES = (
    _node("yin", 1, "First Polarity", "Choose the first half of every session and combat opening", (
        _option("yin.first.yin", "Yin-first", "Night accumulation and Moon Guard become the safe opener", "Early Yang actions create turbulence", ("yin_opener", "accumulate_yin"), ("command", "eligibility"), ("time", "combat", "places")),
        _option("yin.first.yang", "Yang-first", "Day discharge and Solar Release become the safe opener", "Early Yin storage remains shallow", ("yang_opener", "accumulate_yang"), ("command", "eligibility"), ("time", "combat", "places")),
    )),
    _node("yin", 2, "Lost Dusk", "Choose how the missing transition is crossed", (
        _option("yin.dusk.diagram", "Recover Diagram", "Dawn/dusk Turn becomes safe and exact windows are revealed", "Requires scripture or teacher access", ("safe_transition",), ("rule", "eligibility"), ("sects", "time", "cultivation")),
        _option("yin.dusk.partner", "Borrow a Partner", "Share Breath transfers turbulence to a consenting anchor", "Creates an obligation and shared vulnerability", ("share_breath",), ("command", "consequence"), ("relationships", "events", "wounds")),
        _option("yin.dusk.force", "Force the Turn", "Turn at any hour and create a powerful opposite polarity", "The forced transition can burn meridians", ("force_turn",), ("command", "consequence"), ("meridians", "combat", "wounds")),
    )),
    _node("yin", 3, "Storage", "Choose where opposed forces remember each other", (
        _option("yin.storage.seas", "Twin Seas", "Yin and Yang have independent caps and can be inspected separately", "Neither receives momentum for free", ("twin_seas",), ("rule", "command"), ("cultivation", "combat", "knowledge")),
        _option("yin.storage.pendulum", "Pendulum Heart", "Exact alternation builds momentum used by the next Turn", "Repeating a polarity collapses momentum", ("pendulum_momentum",), ("rule", "consequence"), ("time", "combat", "cultivation")),
        _option("yin.storage.mirror", "Empty Mirror", "Mirror stores the last observed external effect for one answer", "Unknown effects can crack the charge", ("mirror_effect",), ("command", "eligibility"), ("combat", "events", "knowledge")),
    )),
    _node("yin", 4, "Turbulence", "Decide whether instability is waste, insight or weapon", (
        _option("yin.turbulence.dissipate", "Dissipate", "Still removes turbulence without progress", "Time is surrendered to safety", ("deep_still",), ("command", "consequence"), ("time", "healing", "cultivation")),
        _option("yin.turbulence.refine", "Refine", "At dawn convert turbulence into transition insight", "Outside dawn the action increases risk", ("refine_turbulence",), ("command", "eligibility"), ("time", "insight", "breakthrough")),
        _option("yin.turbulence.weaponize", "Weaponize", "Spend turbulence as a combat burst", "May produce deviation and public suspicion", ("weaponize_turbulence",), ("command", "consequence"), ("combat", "wounds", "law")),
    )),
    _node("yin", 5, "Social Principle", "Choose who or what completes the other half", (
        _option("yin.social.paired", "Paired Cultivation", "Compatible partners unlock shared transitions and rescue", "Absence or betrayal destabilizes the schedule", ("paired_cultivation",), ("command", "eligibility"), ("relationships", "cultivation", "stories")),
        _option("yin.social.solitary", "Solitary Eclipse", "Rare eclipse windows replace the need for a partner", "The calendar offers few chances", ("solitary_eclipse",), ("command", "eligibility"), ("time", "places", "breakthrough")),
        _option("yin.social.reflections", "Ten-Thousand Reflections", "Meaningful meetings leave small polarity echoes usable in events", "No single bond becomes a strong anchor", ("relationship_echoes",), ("rule", "consequence"), ("relationships", "events", "knowledge")),
    )),
    _node("yin", 6, "Combat Expression", "Lock the combat rhythm of the turning art", (
        _option("yin.combat.moon", "Moon Guard", "Yin builds a barrier and delays the next release", "Light-breaking attacks consume it", ("stance_moon_guard",), ("rule", "eligibility"), ("combat", "techniques", "resources")),
        _option("yin.combat.solar", "Solar Release", "Stored Yang fuels an exposed finisher after a transition", "Recovery leaves the user open", ("stance_solar_release",), ("command", "consequence"), ("combat", "techniques", "wounds")),
        _option("yin.combat.turning", "Turning Counter", "An observed heavy hit permits a polarity switch reaction", "Feints can spend the reaction", ("stance_turning_counter",), ("rule", "eligibility"), ("combat", "knowledge", "techniques")),
    )),
    _node("yin", 7, "Foundation", "Decide what remains stable when both poles become Qi", (
        _option("yin.foundation.balanced", "Balanced Gates", "Two equal polarity meridians become separate pillars", "Both proofs must be maintained", ("foundation_balanced_gates",), ("eligibility", "rule"), ("breakthrough", "meridians", "cultivation")),
        _option("yin.foundation.dominant", "Dominant Sun-Moon", "A declared 70/30 polarity rewrites session requirements", "The weak pole becomes a known counter", ("foundation_dominant",), ("rule", "consequence"), ("breakthrough", "combat", "wounds")),
        _option("yin.foundation.pair", "Living Pair", "A trusted relationship becomes a foundation pillar", "Loss or estrangement directly harms coherence", ("foundation_living_pair",), ("eligibility", "consequence"), ("breakthrough", "relationships", "legacy")),
    )),
    _node("yin", 8, "Lower World Completion", "Preview the completed law of transition", (
        _option("yin.completion.revolution", "Perfect Revolution", "The cycle turns autonomously without dusk turbulence", "Peak burst becomes gentler", ("completion_revolution",), ("rule", "consequence"), ("cultivation", "combat", "legacy")),
        _option("yin.completion.eclipse", "Eternal Eclipse", "Create a permanent twilight rule around the lineage", "The world treats it as an anomaly", ("completion_eclipse",), ("rule", "consequence"), ("places", "sects", "stories")),
        _option("yin.completion.concord", "Human Concord", "Share a breakthrough and lineage with another person", "Both fates remain intertwined", ("completion_human_concord",), ("command", "consequence"), ("relationships", "legacy", "breakthrough")),
    ), future_realm=3),
)


BODY_NODES = (
    _node("body", 1, "First Temper", "Choose the first part trusted to bear true load", (
        _option("body.first.skin", "Skin", "Unlock Skin Load and a visible impact guard", "Transferred stress reaches sinew and organs", ("temper_skin", "skin_guard"), ("command", "consequence"), ("combat", "wounds", "healing")),
        _option("body.first.sinew", "Sinew", "Unlock Sinew Load and momentum movement", "Skin remains vulnerable to cutting force", ("temper_sinew", "sinew_step"), ("command", "consequence"), ("combat", "travel", "wounds")),
        _option("body.first.bone", "Bone", "Unlock Bone Load and guard-breaking leverage", "Slow recovery transfers shock to organs", ("temper_bone", "bone_break"), ("command", "consequence"), ("combat", "resources", "wounds")),
    )),
    _node("body", 2, "Crooked Order", "Answer the copied manual's dangerous tempering sequence", (
        _option("body.order.correct", "Correct Manual", "Reveal the safe part order and prevent transferred stress when followed", "Requires a teacher or recovered chapter", ("safe_temper_order",), ("rule", "eligibility"), ("relationships", "sects", "healing")),
        _option("body.order.counter", "Counter-Temper", "Opposite temperature may rebalance an overworked part", "Needs a matching heat/quench facility", ("counter_temper",), ("command", "eligibility"), ("places", "crafting", "wounds")),
        _option("body.order.error", "Keep the Error", "Overhardened skin reflects the first impact", "The reflected load injures organs", ("overhardened_reflection",), ("rule", "consequence"), ("combat", "organs", "wounds")),
    )),
    _node("body", 3, "Material Doctrine", "Choose what the body is allowed to resemble", (
        _option("body.material.metal", "Metal", "Mine and forge infusion unlocks weighted guard and conductivity", "Weight slows delicate movement", ("infuse_metal",), ("command", "consequence"), ("mines", "crafting", "combat")),
        _option("body.material.jade", "Jade", "Pure jade infusion can isolate fractures before quenching", "Impure jade preserves hidden cracks", ("infuse_jade",), ("command", "eligibility"), ("resources", "healing", "knowledge")),
        _option("body.material.beast", "Beast", "Trophies graft instinct and a creature-specific proof", "Beasts and orthodox law react to the graft", ("infuse_beast",), ("command", "consequence"), ("ecology", "law", "combat")),
    )),
    _node("body", 4, "Pain", "Decide what warnings mean", (
        _option("body.pain.anesthetize", "Anesthetize", "Medicine permits a longer safe session", "Pain no longer reveals exact stress", ("anesthetized_session",), ("rule", "consequence"), ("healing", "resources", "wounds")),
        _option("body.pain.read", "Read Pain", "Warnings reveal the exact threatened part and safe reduction", "Progress slows while attention remains inward", ("read_pain",), ("rule", "eligibility"), ("knowledge", "wounds", "cultivation")),
        _option("body.pain.feed", "Feed on Pain", "Stress may become temporary combat fuel", "Repeated self-harm creates scars and recovery debt", ("pain_fuel",), ("command", "consequence"), ("combat", "wounds", "healing")),
    )),
    _node("body", 5, "Recovery", "Choose how tempered matter repairs itself", (
        _option("body.recovery.baths", "Medicinal Baths", "Consume treatment to remove targeted stress and damage", "Depends on alchemy stock and access", ("medicinal_bath",), ("command", "eligibility"), ("healing", "economy", "places")),
        _option("body.recovery.active", "Active Recovery", "Labor and travel can heal the prepared part", "Resting still no longer gives full recovery", ("active_recovery",), ("rule", "consequence"), ("travel", "tasks", "wounds")),
        _option("body.recovery.molting", "Molting", "Long downtime sheds a damaged outer layer", "The new layer is temporarily vulnerable", ("molt",), ("command", "consequence"), ("time", "wounds", "combat")),
    )),
    _node("body", 6, "Combat Expression", "Lock the doctrine that turns the vessel into a weapon", (
        _option("body.combat.guard", "Mountain Guard", "Intercept behind bone and transfer impact into measured stress", "Movement is restricted while guarding", ("stance_mountain_guard",), ("rule", "consequence"), ("combat", "wounds", "relationships")),
        _option("body.combat.step", "Breaking Step", "Movement momentum breaks a stance", "High sinew stress disables or injures the step", ("stance_breaking_step",), ("command", "eligibility"), ("combat", "travel", "wounds")),
        _option("body.combat.weapon", "Living Weapon", "A chosen tempered part becomes an attack form", "Injury to that part disables the form", ("stance_living_weapon",), ("rule", "eligibility"), ("combat", "wounds", "techniques")),
    )),
    _node("body", 7, "Foundation", "Choose what the perfected vessel promises", (
        _option("body.foundation.fivefold", "Fivefold Vessel", "All five parts must pass their own load proof", "Breadth consumes time and materials", ("foundation_fivefold",), ("eligibility", "consequence"), ("breakthrough", "resources", "wounds")),
        _option("body.foundation.bone", "Immortal Bone", "Bone becomes an artifact-bonding pillar", "Organ and sinew weakness remain exploitable", ("foundation_immortal_bone",), ("rule", "consequence"), ("breakthrough", "artifacts", "combat")),
        _option("body.foundation.scars", "Hundred Scars", "Named recovered scars become abilities and proofs", "The body and reputation permanently display their price", ("foundation_hundred_scars",), ("rule", "consequence"), ("breakthrough", "stories", "sects")),
    )),
    _node("body", 8, "Lower World Completion", "Preview the final doctrine of the mortal vessel", (
        _option("body.completion.vessel", "Precious Vessel", "Restore the orthodox artifact-body sequence", "Rare material and precise facilities are mandatory", ("completion_precious_vessel",), ("rule", "eligibility"), ("crafting", "breakthrough", "sects")),
        _option("body.completion.chimera", "Beast-Jade Chimera", "Combine beast instinct with a jade vessel", "Identity and beast law become hostile", ("completion_chimera",), ("rule", "consequence"), ("ecology", "law", "legacy")),
        _option("body.completion.mortal", "Unbroken Mortal", "Reject shortcuts and resist realm suppression", "Cultivation remains slower and physically costly", ("completion_unbroken_mortal",), ("rule", "consequence"), ("combat", "legacy", "cultivation")),
    ), future_realm=3),
)


FIVE_ACTIONS = (
    *(MethodActionDefinition(f"draw_{element.lower()}", f"Draw {element}", "method_state", f"Draw {element} Qi from a matching region or prepared substitute", f"A {element} region, landmark or portable array", "Any hour; matching seasons improve certainty", (f"reservoir_{element.lower()}",), requires_option=f"five.anchor.{element.lower()}") for element in FIVE_ELEMENTS),
    MethodActionDefinition("generate", "Generate Next Phase", "progress", "Convert the dominant reservoir into the next phase of the cycle", "Any safe place", "After a successful draw", ("cycle_link",), ("reservoir",)),
    MethodActionDefinition("suppress", "Suppress Excess", "purification", "Spend the controlling phase to reduce the largest imbalance", "A quiet place or known enemy tell", "Before imbalance reaches deviation", ("balance",), ("reservoir",)),
    MethodActionDefinition("purge", "Purge Impurity", "healing", "Vent impure elemental Qi without pursuing progress", "Landmark, healer or calm settlement", "Short sessions are safest", ("purity",), ("impurity",)),
    MethodActionDefinition("resonate_place", "Resonate With Place", "insight", "Read the local element and record a world proof", "Any spiritually distinct place", "Once per distinct place state", ("world_proof",)),
    MethodActionDefinition("vent", "Vent Broken Link", "method_state", "Release stored imbalance as an unstable burst", "Remote or lawless place", "Only while imbalance exists", ("combat_charge", "impurity"), ("reservoir",), "five.link.severed"),
)

YIN_ACTIONS = (
    MethodActionDefinition("accumulate_yin", "Accumulate Yin", "method_state", "Store cold, hidden Qi and prepare a defensive polarity", "Shade, wetland, archive or moon landmark", "Night and pre-dawn", ("yin",)),
    MethodActionDefinition("accumulate_yang", "Accumulate Yang", "method_state", "Store active Qi and prepare an offensive polarity", "Ridge, forge, open city or sunlit landmark", "Day and dawn", ("yang",)),
    MethodActionDefinition("turn", "Turn Polarity", "insight", "Exchange the active pole inside a dawn/dusk transition", "Any place with a visible horizon", "Dawn or dusk unless Force the Turn is known", ("transition_proof",), ("active_polarity",)),
    MethodActionDefinition("discharge", "Discharge", "progress", "Spend the active polarity to circulate ordinary cultivation progress", "Any safe place", "After accumulation or a turn", ("progress",), ("active_polarity",)),
    MethodActionDefinition("still", "Still the Turbulence", "healing", "End progress and settle unstable Yin/Yang pressure", "Healer, shaded settlement or quiet landmark", "Before turbulence reaches 60", ("stability",), ("turbulence",)),
    MethodActionDefinition("share_breath", "Share Breath", "meridian", "Use a present willing actor to carry part of the transition", "Populated safe place", "Dawn or dusk", ("paired_proof",), ("turbulence",), "yin.dusk.partner"),
    MethodActionDefinition("force_turn", "Force the Turn", "method_state", "Change polarity outside the safe window", "Anywhere", "Any hour, at visible meridian risk", ("forced_transition", "turbulence"), ("active_polarity",), "yin.dusk.force"),
)

BODY_ACTIONS = (
    MethodActionDefinition("load_skin", "Load Skin", "method_state", "Temper skin under abrasion and controlled impact", "Quarry, danger route or labor site", "Day; recover before repeating", ("skin_temper", "skin_stress"), requires_option="body.first.skin"),
    MethodActionDefinition("load_sinew", "Load Sinew", "method_state", "Temper movement under distance and tension", "Route, ridge or danger place", "Day; disabled by torn sinew", ("sinew_temper", "sinew_stress"), requires_option="body.first.sinew"),
    MethodActionDefinition("load_bone", "Load Bone", "method_state", "Temper bone under weight and guard-breaking shock", "Quarry, forge or danger place", "Day; quench after heavy load", ("bone_temper", "bone_stress"), requires_option="body.first.bone"),
    MethodActionDefinition("heat", "Heat Vessel", "progress", "Raise controlled heat before infusion or quench", "City forge, sect furnace or hot danger place", "Day and furnace hours", ("heat",), ("recovery",)),
    MethodActionDefinition("quench", "Quench", "purification", "Lock recent temper while removing heat and some stress", "Wetland, spring, settlement bath or moon landmark", "After heat or true load", ("quench_proof",), ("heat",)),
    MethodActionDefinition("recover", "Recover", "healing", "Stop tempering and repay stress/recovery debt", "Settlement, healer or calm landmark", "Any hour", ("recovery",), ("stress",)),
    MethodActionDefinition("infuse", "Infuse Material", "meridian", "Consume the method material to prepare meridian boring", "Forge, mine, sect hall or controlled camp", "After heat", ("material_proof",), ("method_material",)),
)


METHOD_FLAWS = {
    "method.five_elements.fragmented": (
        MethodFlawDefinition("flaw.five.missing_diagrams", "Missing Circulation Diagrams", "flaw", "The second node interprets the absent link", "A broken link can be restored, grafted to a place or deliberately vented", "Every solution creates sect, ecology or impurity dependence"),
        MethodFlawDefinition("flaw.five.imbalance", "Fivefold Imbalance", "mastery", "Control Excess defines what surplus becomes", "Surplus may become a counter, a gift to land or a personal mutation", "Excess above safe thresholds threatens meridians and reputation"),
        MethodFlawDefinition("evolution.five.broken_cycle", "Law of the Broken Cycle", "evolution", "Lower World Completion chooses the lineage law", "One contradiction may become a unique domain rather than an error", "The province or future tribulation inherits the contradiction"),
    ),
    "method.yin_yang.faded_turning": (
        MethodFlawDefinition("flaw.yin.lost_dusk", "Lost Dusk Diagram", "flaw", "The second node chooses how dusk is crossed", "The missing transition may become a social bond or a forced command", "Mistimed turns burn meridians or create obligation"),
        MethodFlawDefinition("flaw.yin.turbulence", "Living Turbulence", "mastery", "The fourth node defines how instability is treated", "Turbulence can be dissipated, refined into insight or weaponized", "Its value grows beside deviation and public suspicion"),
        MethodFlawDefinition("evolution.yin.eclipse", "Eternal Eclipse", "evolution", "Lower World Completion fixes the final revolution", "A failed cycle may become a twilight law or human concord", "World anomaly or intertwined fate replaces private safety"),
    ),
    "method.precious_body.tarnished": (
        MethodFlawDefinition("flaw.body.crooked_order", "Crooked Tempering Order", "flaw", "The second node answers the reversed diagrams", "The error can be corrected, counter-tempered or kept as reflection", "Transferred load reaches sinew and organs"),
        MethodFlawDefinition("flaw.body.transferred_stress", "Transferred Stress", "mastery", "Pain and recovery doctrines make stress readable", "Pain can become a warning, labor rhythm or combat fuel", "Ignoring recovery creates named scars and debt"),
        MethodFlawDefinition("evolution.body.living_vessel", "Living Artifact Vessel", "evolution", "Lower World Completion chooses what the body becomes", "The flawed copy can become precious vessel, chimera or unbroken mortal", "Materials, identity or slower cultivation remain permanent prices"),
    ),
}


METHOD_DEFINITIONS: dict[str, MethodDefinition] = {
    "method.five_elements.fragmented": MethodDefinition(
        "method.five_elements.fragmented", "Fragmented Five Phases Cycle", "Five Elements",
        "Turn Wood, Fire, Earth, Metal and Water into one circulating foundation.",
        "Two circulation diagrams are missing; imbalance reveals what the copied lineage cannot explain.",
        "Five-Color Essence", 1, FIVE_PHASE_NODES, FIVE_ACTIONS,
        ("technique.wood_draw", "technique.ember_relay", "technique.earthen_brace", "technique.metal_sever", "technique.water_mirror"),
        METHOD_FLAWS["method.five_elements.fragmented"],
    ),
    "method.yin_yang.faded_turning": MethodDefinition(
        "method.yin_yang.faded_turning", "Faded Yin-Yang Turning Art", "Yin–Yang",
        "Accumulate opposed poles and gain power from a deliberate transition rather than static balance.",
        "The dusk diagram is missing; an ill-timed turn creates turbulence and meridian burn.",
        "Moon Dew", 1, YIN_YANG_NODES, YIN_ACTIONS,
        ("technique.moon_guard", "technique.solar_release", "technique.turning_counter", "technique.eclipse_step"),
        METHOD_FLAWS["method.yin_yang.faded_turning"],
    ),
    "method.precious_body.tarnished": MethodDefinition(
        "method.precious_body.tarnished", "Tarnished Precious Body Sutra", "Precious Body",
        "Temper five body layers through load, material, heat, quench and recovery until the vessel becomes an artifact.",
        "The cheap copy hardens layers in the wrong order, transferring hidden stress into the organs.",
        "Refined Iron Sand", 1, BODY_NODES, BODY_ACTIONS,
        ("technique.bent_iron_shoulder", "technique.mountain_guard", "technique.breaking_step"),
        METHOD_FLAWS["method.precious_body.tarnished"],
    ),
}


def initial_method_state(definition_id: str) -> dict:
    if definition_id == "method.five_elements.fragmented":
        return {
            "reservoirs": {element: 12.0 for element in FIVE_ELEMENTS},
            "dominant_element": "Wood", "imbalance": 0.0, "impurity": 8.0,
            "cycle_links": 2, "suppression_marks": [], "world_proofs": [],
        }
    if definition_id == "method.yin_yang.faded_turning":
        return {
            "yin": 18.0, "yang": 18.0, "polarity": "yin", "turbulence": 12.0,
            "transition_count": 0, "transition_contexts": [], "paired_anchor_id": "",
            "momentum": 0.0, "sun_marks": 0, "moon_marks": 0,
        }
    return {
        "parts": {
            part: {"temper": 18.0, "stress": 5.0, "damage": 0.0, "scar": ""}
            for part in BODY_PARTS
        },
        "heat": 0.0, "recovery_debt": 0.0, "material_affinity": "none",
        "true_load_proofs": 0, "quench_proofs": 0, "material_proofs": 0,
    }


@dataclass
class CultivationMethod:
    """Runtime MethodInstance with a compatibility surface for prototype saves."""

    definition_id: str
    method_id: str = field(default_factory=lambda: new_instance_id("method"))
    grade: str = "Disgraced"
    level: int = 1
    insight: float = 0.0
    refinements: int = 0
    max_refinements: int = 8
    node_choices: dict[str, str] = field(default_factory=dict)
    chapter_states: dict[str, str] = field(default_factory=dict)
    flaw_states: dict[str, str] = field(default_factory=lambda: {"primary": "active"})
    insight_by_principle: dict[str, float] = field(default_factory=dict)
    resources: dict = field(default_factory=dict)
    proofs: list[dict] = field(default_factory=list)
    completed_sessions: int = 0
    session_history: list[dict] = field(default_factory=list)
    stance_policy: str = "method_flow"
    state: dict = field(default_factory=dict)
    # Primary scripture identity is separate from the mechanical family above.
    # M7 can restore/replace a manuscript without pretending Five Elements is
    # one globally unique book.
    scripture_id: str = ""
    scripture_name: str = ""
    scripture_name_ru: str = ""
    scripture_grade: str = "damaged_scrap"
    realm_ceiling: int = 1
    realm_ceiling_name: str = "Qi Condensation"
    realm_ceiling_name_ru: str = "Конденсация Ци"
    scripture_integrity: float = 0.38
    scripture_provenance: str = "A water-damaged roadside copy with missing owners and chapters."
    previous_scriptures: list[dict] = field(default_factory=list)
    # Legacy fields are accepted when importing pre-M3 payloads.
    name: str = ""
    archetype: str = ""
    principle: str = ""
    flaw: str = ""
    resource_name: str = ""
    resource_per_refinement: int = 1

    def __post_init__(self) -> None:
        definition = METHOD_DEFINITIONS.get(self.definition_id)
        if definition is None:
            definition = METHOD_DEFINITIONS["method.five_elements.fragmented"]
            self.definition_id = definition.definition_id
        self.name = definition.name
        self.archetype = definition.archetype
        self.principle = definition.principle
        self.flaw = definition.flaw
        self.resource_name = definition.resource_name
        self.resource_per_refinement = definition.resource_per_refinement
        if not self.scripture_id:
            self.scripture_id, self.scripture_name, self.scripture_name_ru = STARTER_SCRIPTURES[self.definition_id]
        self.max_refinements = len(definition.nodes)
        legacy_flaw_state = self.flaw_states.pop("primary", None)
        for index, flaw in enumerate(definition.flaws):
            self.flaw_states.setdefault(
                flaw.flaw_id,
                legacy_flaw_state if index == 0 and legacy_flaw_state else "active" if index == 0 else "dormant",
            )
        if not self.state:
            self.state = initial_method_state(self.definition_id)
        self.refinements = max(int(self.refinements), len(self.node_choices))

    @property
    def definition(self) -> MethodDefinition:
        return METHOD_DEFINITIONS[self.definition_id]

    @property
    def cultivation_multiplier(self) -> float:
        """Compatibility only; M3 progress is determined by evaluated rules."""
        return 1.0

    @property
    def insight_required(self) -> float:
        return 80.0 + self.level * 40.0

    @property
    def insight_progress(self) -> float:
        return min(100.0, self.insight / self.insight_required * 100.0)

    @property
    def next_node(self) -> MethodNodeDefinition | None:
        return next((node for node in self.definition.nodes if node.node_id not in self.node_choices), None)

    @property
    def next_condition(self) -> str:
        node = self.next_node
        if node is None:
            return "All eight authored nodes have a recorded choice"
        if node.future_realm > self.level:
            return f"{node.name} is previewed for realm {node.future_realm}"
        missing = max(0, node.proof_required - self.completed_sessions)
        if missing:
            return f"Complete {missing} more meaningful session{'s' if missing != 1 else ''} before {node.name}"
        return f"Choose one irreversible option for Node {node.index}: {node.name}"

    def practice(self, cultivation_gain: float) -> None:
        if cultivation_gain > 0:
            self.insight += cultivation_gain

    def has_option(self, option_id: str) -> bool:
        return option_id in self.node_choices.values()

    def can_choose_node(self, node: MethodNodeDefinition) -> tuple[bool, str]:
        if node.node_id in self.node_choices:
            return False, "This node already has an irreversible choice."
        previous = [row for row in self.definition.nodes if row.index < node.index]
        if any(row.node_id not in self.node_choices for row in previous):
            return False, "Integrate the preceding node first."
        if self.level < node.future_realm:
            return False, f"This trajectory belongs to cultivation realm {node.future_realm}."
        if self.completed_sessions < node.proof_required:
            return False, f"Requires {node.proof_required} completed method proofs."
        return True, ""

    def choose_node(self, node_id: str, option_id: str) -> tuple[bool, str]:
        node = next((row for row in self.definition.nodes if row.node_id == node_id), None)
        if not node:
            return False, "Unknown method node."
        option = next((row for row in node.options if row.option_id == option_id), None)
        if not option:
            return False, "That option does not belong to this node."
        allowed, reason = self.can_choose_node(node)
        if not allowed:
            return False, reason
        self.node_choices[node.node_id] = option.option_id
        self.refinements = len(self.node_choices)
        self.insight_by_principle[node.node_id] = self.insight_by_principle.get(node.node_id, 0.0) + 1.0
        if node.index == 1:
            if self.definition_id == "method.five_elements.fragmented":
                self.state["dominant_element"] = option.name
            elif self.definition_id == "method.yin_yang.faded_turning":
                self.state["polarity"] = "yin" if option.option_id.endswith("yin") else "yang"
        if node.index == 3 and self.definition_id == "method.precious_body.tarnished":
            self.state["material_affinity"] = option.name.lower()
        if self.refinements >= 2 and self.grade == "Disgraced":
            self.grade = "Flaw Understood"
        if node.index == 2 and self.definition.flaws:
            self.flaw_states[self.definition.flaws[0].flaw_id] = "mastered"
        if node.index == 4 and len(self.definition.flaws) > 1:
            self.flaw_states[self.definition.flaws[1].flaw_id] = "mastered"
        if node.index == 8 and len(self.definition.flaws) > 2:
            self.flaw_states[self.definition.flaws[2].flaw_id] = "transformed"
            self.grade = "Personal Variant"
        return True, f"Integrated {node.name}: {option.name}. {option.effect}"

    def flaw_projection(self) -> list[dict]:
        return [{
            "id": flaw.flaw_id, "name": flaw.name, "kind": flaw.kind,
            "state": self.flaw_states.get(flaw.flaw_id, "dormant"),
            "trigger": flaw.trigger, "exception": flaw.beneficial_exception, "cost": flaw.cost,
        } for flaw in self.definition.flaws]

    def active_rule_set(self) -> dict:
        """Machine-readable consequences of every irreversible node choice."""
        chosen_options = []
        commands: set[str] = set()
        behavior_types: set[str] = set()
        connections: set[str] = set()
        for node in self.definition.nodes:
            option_id = self.node_choices.get(node.node_id, "")
            option = next((row for row in node.options if row.option_id == option_id), None)
            if not option:
                continue
            commands.update(option.unlocks)
            behavior_types.update(option.behavior_types)
            connections.update(option.connections)
            chosen_options.append({
                "nodeId": node.node_id, "nodeName": node.name,
                "optionId": option.option_id, "optionName": option.name,
                "effect": option.effect, "tradeoff": option.tradeoff,
                "unlocks": list(option.unlocks), "behaviorTypes": list(option.behavior_types),
                "connections": list(option.connections),
            })
        return {
            "chosenOptions": chosen_options,
            "commands": sorted(commands),
            "behaviorTypes": sorted(behavior_types),
            "connections": sorted(connections),
        }

    def available_actions(self) -> list[dict]:
        rows = []
        chosen = set(self.node_choices.values())
        for action in self.definition.actions:
            eligible = not action.requires_option or action.requires_option in chosen
            reason = "" if eligible else f"Requires node option {action.requires_option}."
            rows.append({
                "id": action.action_id, "name": action.name, "focus": action.focus,
                "description": action.description, "placeHint": action.place_hint,
                "scheduleHint": action.schedule_hint, "produces": list(action.produces),
                "consumes": list(action.consumes), "eligible": eligible, "reason": reason,
            })
        return rows

    def node_projection(self) -> list[dict]:
        rows = []
        for node in self.definition.nodes:
            chosen_id = self.node_choices.get(node.node_id, "")
            allowed, reason = self.can_choose_node(node) if not chosen_id else (False, "Choice integrated")
            rows.append({
                "id": node.node_id, "index": node.index, "name": node.name,
                "description": node.description, "chosenId": chosen_id,
                "status": "chosen" if chosen_id else "available" if allowed else "locked",
                "reason": reason, "proofRequired": node.proof_required,
                "options": [option.to_dict(option.option_id == chosen_id) for option in node.options],
            })
        return rows

    def can_refine(self, inventory) -> bool:
        node = self.next_node
        return bool(
            node and self.can_choose_node(node)[0]
            and inventory.has_item(self.resource_name, self.resource_per_refinement)
        )

    def refine(self, inventory) -> bool:
        """Pre-M3 adapter: consume one material and choose the first legal branch."""
        node = self.next_node
        if not node or not self.can_refine(inventory):
            return False
        if not inventory.remove_item(self.resource_name, self.resource_per_refinement):
            return False
        return self.choose_node(node.node_id, node.options[0].option_id)[0]

    def to_dict(self) -> dict:
        return {
            "definition_id": self.definition_id, "method_id": self.method_id,
            "grade": self.grade, "level": self.level, "insight": self.insight,
            "refinements": self.refinements, "max_refinements": self.max_refinements,
            "node_choices": dict(self.node_choices), "chapter_states": dict(self.chapter_states),
            "flaw_states": dict(self.flaw_states), "insight_by_principle": dict(self.insight_by_principle),
            "resources": copy.deepcopy(self.resources), "proofs": copy.deepcopy(self.proofs),
            "completed_sessions": self.completed_sessions,
            "session_history": copy.deepcopy(self.session_history[-40:]),
            "stance_policy": self.stance_policy, "state": copy.deepcopy(self.state),
            "scripture_id": self.scripture_id, "scripture_name": self.scripture_name,
            "scripture_name_ru": self.scripture_name_ru, "scripture_grade": self.scripture_grade,
            "realm_ceiling": self.realm_ceiling, "realm_ceiling_name": self.realm_ceiling_name,
            "realm_ceiling_name_ru": self.realm_ceiling_name_ru,
            "scripture_integrity": self.scripture_integrity, "scripture_provenance": self.scripture_provenance,
            "previous_scriptures": copy.deepcopy(self.previous_scriptures),
            # Shape-complete compatibility fields make old save inspection honest.
            "name": self.name, "archetype": self.archetype, "principle": self.principle,
            "flaw": self.flaw, "resource_name": self.resource_name,
            "resource_per_refinement": self.resource_per_refinement,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "CultivationMethod":
        definition_id = data.get("definition_id")
        if definition_id not in METHOD_DEFINITIONS:
            archetype = str(data.get("archetype", ""))
            definition_id = {
                "Five Elements": "method.five_elements.fragmented",
                "Yin–Yang": "method.yin_yang.faded_turning",
                "Body Tempering": "method.precious_body.tarnished",
                "Precious Body": "method.precious_body.tarnished",
            }.get(archetype, "method.five_elements.fragmented")
        allowed = {key: value for key, value in data.items() if key in cls.__dataclass_fields__}
        allowed["definition_id"] = definition_id
        return cls(**allowed)


def create_starter_methods() -> list[CultivationMethod]:
    return [CultivationMethod(definition_id=definition_id) for definition_id in METHOD_DEFINITIONS]


def random_starter_method() -> CultivationMethod:
    return random.choice(create_starter_methods())
