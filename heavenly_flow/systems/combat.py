"""Structured turn combat for Heavenly Flow.

Combat is resolved entirely in Python. The UI receives CombatOutcome.log and may
play it back visually, but it never decides damage, death or rewards.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional, Tuple

from utils.random_gen import RandomGen
from core.config import (
    COMBAT_DAMAGE_MULTIPLIER,
    COMBAT_DEFEND_HP_THRESHOLD,
    COMBAT_FLEE_HP_THRESHOLD,
    COMBAT_MAX_TURNS,
)


class CombatAction(Enum):
    ATTACK = "Attack"
    DEFEND = "Defend"
    SKILL = "Use Skill"
    ITEM = "Use Item"
    FLEE = "Flee"
    SPECIAL = "Special"


class CombatResult(Enum):
    VICTORY = "Victory"
    DEFEAT = "Defeat"
    DRAW = "Draw"
    FLED = "Fled"
    INTERRUPTED = "Interrupted"
    SURRENDERED = "Surrendered"


@dataclass
class CombatSkill:
    id: int
    name: str
    description: str
    base_power: int
    qi_cost: int
    cooldown: int
    current_cooldown: int = 0
    mastery: int = 0  # 0..100, converted from Technique mastery by the engine.
    definition_id: str = ""
    instance_id: str = ""
    roles: List[str] = field(default_factory=lambda: ["attack"])
    effect_modules: List[str] = field(default_factory=lambda: ["effect.damage"])
    tells: List[str] = field(default_factory=list)
    counters: List[str] = field(default_factory=list)
    produces_tags: List[str] = field(default_factory=list)
    consumes_tags: List[str] = field(default_factory=list)
    max_uses: int = 0
    uses_spent: int = 0

    def get_effective_power(self) -> int:
        return max(1, int(self.base_power * (1.0 + self.mastery / 250.0)))

    def tick(self) -> None:
        if self.current_cooldown > 0:
            self.current_cooldown -= 1

    def can_use(self, current_qi: int) -> bool:
        has_uses = self.max_uses <= 0 or self.uses_spent < self.max_uses
        return has_uses and self.current_cooldown <= 0 and current_qi >= self.qi_cost


@dataclass
class CombatItem:
    id: int
    name: str
    item_type: str
    effect_type: str
    power: int
    duration: int = 0
    quantity: int = 1


@dataclass
class Combatant:
    character_id: int
    name: str
    cultivation_stage: int
    cultivation_path: str
    max_hp: int
    current_hp: int
    max_qi: int
    current_qi: int
    attack: int
    defense: int
    speed: int
    critical_chance: float
    critical_damage: float
    skills: List[CombatSkill] = field(default_factory=list)
    items: List[CombatItem] = field(default_factory=list)
    buffs: Dict[str, Tuple[int, int]] = field(default_factory=dict)
    is_defending: bool = False
    flee_attempts: int = 0
    can_surrender: bool = False
    surrender_threshold: float = 0.0
    defeat_threshold: float = 0.0
    prepared_power: float = 0.0
    definition_id: str = ""
    combat_policy: Dict = field(default_factory=dict)
    status_tags: set[str] = field(default_factory=set)
    actions_taken: int = 0
    retreat_below: float = COMBAT_FLEE_HP_THRESHOLD

    def get_effective_stat(self, stat_name: str) -> int:
        base_value = int(getattr(self, stat_name))
        bonus = sum(
            value for buff_name, (value, _duration) in self.buffs.items()
            if stat_name.lower() in buff_name.lower()
        )
        return max(0, base_value + bonus)

    def take_damage(self, damage: int) -> int:
        """Apply already-mitigated damage exactly once."""
        actual = min(max(0, int(damage)), self.current_hp)
        self.current_hp -= actual
        return actual

    def heal(self, amount: int) -> int:
        old = self.current_hp
        self.current_hp = min(self.max_hp, self.current_hp + max(0, int(amount)))
        return self.current_hp - old

    def use_qi(self, amount: int) -> bool:
        if self.current_qi < amount:
            return False
        self.current_qi -= amount
        return True

    def add_buff(self, name: str, value: int, duration: int) -> None:
        self.buffs[name] = (value, duration)

    def tick_buffs(self) -> None:
        expired = []
        for name, (value, duration) in list(self.buffs.items()):
            duration -= 1
            if duration <= 0:
                expired.append(name)
            else:
                self.buffs[name] = (value, duration)
        for name in expired:
            self.buffs.pop(name, None)

    def calculate_power(self) -> int:
        skill_power = sum(skill.get_effective_power() for skill in self.skills)
        return int(
            self.attack * 2 + self.defense * 1.4 + self.speed
            + self.max_hp * 0.55 + self.max_qi * 0.35 + skill_power * 0.45
        )

    def choose_action(self, opponent: "Combatant") -> Tuple[CombatAction, Optional[object]]:
        hp_ratio = self.current_hp / max(1, self.max_hp)
        if self.can_surrender and self.surrender_threshold > 0 and hp_ratio <= self.surrender_threshold:
            return CombatAction.SPECIAL, "surrender"
        # Retreat should be a dramatic last resort, not the default ending of
        # every short duel. One attempt is allowed only near collapse.
        if hp_ratio < max(0.0, min(1.01, self.retreat_below)) and self.flee_attempts < 1:
            self.flee_attempts += 1
            return CombatAction.FLEE, None
        if hp_ratio < COMBAT_DEFEND_HP_THRESHOLD and self.flee_attempts >= 1:
            return CombatAction.DEFEND, None

        usable = [
            skill for skill in self.skills
            if skill.can_use(self.current_qi)
            and all(tag == "qi" or tag in self.status_tags for tag in skill.consumes_tags)
        ]
        if usable:
            policy = str(self.combat_policy.get("policy", "balanced"))
            if self.actions_taken == 0:
                opener_id = self.combat_policy.get("opener", "")
                opener = next((row for row in usable if row.instance_id == opener_id), None)
                if opener:
                    self.actions_taken += 1
                    return CombatAction.SKILL, opener
            if hp_ratio < 0.45 or policy == "guarded":
                reaction_id = self.combat_policy.get("reaction", "")
                reaction = next((row for row in usable if row.instance_id == reaction_id), None)
                guard = reaction or next((row for row in usable if {"reaction", "guard"}.intersection(row.roles)), None)
                if guard:
                    self.actions_taken += 1
                    return CombatAction.SKILL, guard
            if policy == "method_flow":
                chained = next((
                    row for row in usable
                    if row.consumes_tags and all(tag in self.status_tags for tag in row.consumes_tags)
                ), None)
                if chained:
                    self.actions_taken += 1
                    return CombatAction.SKILL, chained
            if policy == "aggressive":
                chosen = max(usable, key=lambda skill: (("finisher" in skill.roles), skill.get_effective_power()))
            else:
                core_ids = list(self.combat_policy.get("core", []))
                chosen = next((row for wanted in core_ids for row in usable if row.instance_id == wanted), None)
                chosen = chosen or max(usable, key=lambda skill: skill.get_effective_power())
            self.actions_taken += 1
            return CombatAction.SKILL, chosen
        self.actions_taken += 1
        return CombatAction.ATTACK, None


@dataclass
class CombatLogEntry:
    turn: int
    actor: str
    action: str
    target: Optional[str]
    result: str
    damage: int = 0
    rule_id: str = ""
    breakdown: Dict = field(default_factory=dict)

    def to_dict(self) -> Dict:
        return {
            "turn": self.turn,
            "actor": self.actor,
            "action": self.action,
            "target": self.target,
            "result": self.result,
            "damage": self.damage,
            "ruleId": self.rule_id,
            "breakdown": dict(self.breakdown),
        }


@dataclass
class CombatOutcome:
    winner: Optional[int]
    result_type: CombatResult
    turns: int
    log: List[CombatLogEntry] = field(default_factory=list)
    experience_gained: Dict[int, int] = field(default_factory=dict)
    items_dropped: List[int] = field(default_factory=list)
    casualties: List[int] = field(default_factory=list)
    escaped: List[int] = field(default_factory=list)
    surrendered: List[int] = field(default_factory=list)
    objective: str = "defeat"

    def to_dict(self) -> Dict:
        return {
            "winner": self.winner,
            "result": self.result_type.value,
            "turns": self.turns,
            "log": [entry.to_dict() for entry in self.log],
            "casualties": list(self.casualties),
            "escaped": list(self.escaped),
            "surrendered": list(self.surrendered),
            "objective": self.objective,
        }


class CombatSystem:
    """Small deterministic-enough combat resolver for 1v1 and future group fights."""

    def __init__(self, rng: RandomGen):
        self.rng = rng

    def create_combatant(
        self,
        character_id: int,
        name: str,
        cultivation_stage: int,
        cultivation_path: str,
        base_stats: Dict[str, float],
        skills: Optional[List[CombatSkill]] = None,
        items: Optional[List[CombatItem]] = None,
    ) -> Combatant:
        # base_stats supplied by Character/Player are already realm-aware.
        max_hp = max(1, int(base_stats.get("hp", 100)))
        max_qi = max(0, int(base_stats.get("qi", 50)))
        return Combatant(
            character_id=character_id,
            name=name,
            cultivation_stage=cultivation_stage,
            cultivation_path=cultivation_path,
            max_hp=max_hp,
            current_hp=max_hp,
            max_qi=max_qi,
            current_qi=max_qi,
            attack=max(1, int(base_stats.get("attack", 20))),
            defense=max(0, int(base_stats.get("defense", 10))),
            speed=max(1, int(base_stats.get("speed", 15))),
            critical_chance=max(0.0, min(0.65, float(base_stats.get("crit_chance", 0.10)))),
            critical_damage=max(1.1, float(base_stats.get("crit_damage", 1.8))),
            skills=list(skills or []),
            items=list(items or []),
        )

    def calculate_damage(
        self,
        attacker: Combatant,
        defender: Combatant,
        skill: Optional[CombatSkill] = None,
    ) -> tuple[int, bool]:
        damage, critical, _breakdown = self.calculate_damage_breakdown(attacker, defender, skill)
        return damage, critical

    def calculate_damage_breakdown(
        self,
        attacker: Combatant,
        defender: Combatant,
        skill: Optional[CombatSkill] = None,
    ) -> tuple[int, bool, dict]:
        attack = attacker.get_effective_stat("attack")
        defense = defender.get_effective_stat("defense")
        if skill:
            # Skills combine personal attack and technique power so a technique
            # remains meaningful as realms grow.
            raw = attack * 0.62 + skill.get_effective_power()
        else:
            raw = attack

        mitigation = defense / (defense + 75.0)
        damage = raw * (1.0 - mitigation)
        critical = self.rng.random() < attacker.critical_chance
        if critical:
            damage *= attacker.critical_damage
        if defender.is_defending:
            damage *= 0.58
        variance = 0.90 + self.rng.random() * 0.20
        damage *= variance
        damage *= COMBAT_DAMAGE_MULTIPLIER
        final_damage = max(1, int(round(damage)))
        return final_damage, critical, {
            "attack": round(attack, 2),
            "defense": round(defense, 2),
            "skillPower": skill.get_effective_power() if skill else 0,
            "mitigation": round(mitigation, 3),
            "defending": bool(defender.is_defending),
            "critical": bool(critical),
            "variance": round(variance, 3),
            "finalDamage": final_damage,
        }

    def attempt_flee(self, fleeing: Combatant, pursuer: Combatant) -> bool:
        speed_diff = fleeing.get_effective_stat("speed") - pursuer.get_effective_stat("speed")
        chance = 0.16 + speed_diff / 150.0
        return self.rng.random() < max(0.05, min(0.55, chance))

    @staticmethod
    def _apply_typed_skill_effects(
        actor: Combatant,
        target: Combatant,
        skill: CombatSkill,
    ) -> tuple[list[str], list[str], list[str]]:
        """Resolve authored effect modules without guessing from display text."""
        effects: list[str] = []
        consumed: list[str] = []
        produced: list[str] = []
        for tag in skill.consumes_tags:
            if tag != "qi" and tag in actor.status_tags:
                actor.status_tags.remove(tag)
                consumed.append(tag)
        for tag in skill.produces_tags:
            actor.status_tags.add(tag)
            produced.append(tag)

        modules = set(skill.effect_modules)
        if modules.intersection({"effect.barrier", "effect.guard"}):
            actor.add_buff("defense technique guard", 5, 2)
            actor.is_defending = True
            effects.append("guard formed")
        if modules.intersection({"effect.evade", "effect.shift_range", "effect.conceal"}):
            actor.add_buff("speed technique movement", 4, 2)
            effects.append("position changed")
        if "effect.reveal_tell" in modules:
            actor.status_tags.add("observed")
            produced.append("observed")
            effects.append("tell read")
        if "effect.method_draw" in modules:
            effects.append("method reservoir opened")
        if "effect.convert_tag" in modules:
            effects.append("phase converted")
        if "effect.suppress_tag" in modules:
            removable = next((tag for tag in sorted(target.status_tags) if tag not in {"qi", "yin", "yang"}), "")
            if removable:
                target.status_tags.remove(removable)
                effects.append(f"suppressed {removable}")
        if "effect.resist_displacement" in modules:
            actor.status_tags.add("rooted_guard")
            produced.append("rooted_guard")
        if "effect.reflect_marked" in modules:
            actor.status_tags.add("reflection_ready")
            produced.append("reflection_ready")
        if "effect.store_yin" in modules:
            actor.status_tags.add("yin")
        if "effect.turn_polarity" in modules:
            if "yin" in actor.status_tags:
                actor.status_tags.discard("yin")
                actor.status_tags.add("yang")
            else:
                actor.status_tags.discard("yang")
                actor.status_tags.add("yin")
            effects.append("polarity turned")
        if "effect.interrupt" in modules:
            target.add_buff("speed interrupted", -4, 2)
            effects.append("intent interrupted")
        if "effect.exposed_recovery" in modules:
            actor.add_buff("defense exposed recovery", -4, 2)
            effects.append("recovery exposed")
        if "effect.guard_break" in modules:
            target.is_defending = False
            target.add_buff("defense guard broken", -5, 2)
            effects.append("guard broken")
        if modules.intersection({"effect.add_stress", "effect.transfer_stress"}):
            actor.add_buff("defense body stress", -1, 2)
            effects.append("body stress carried")
        return effects, consumed, produced

    def execute_battle(
        self,
        combatants: List[Combatant],
        team1_ids: List[int],
        team2_ids: List[int],
        max_turns: int = COMBAT_MAX_TURNS,
        objective: str = "defeat",
    ) -> CombatOutcome:
        combatant_map = {combatant.character_id: combatant for combatant in combatants}
        team1 = [combatant_map[cid] for cid in team1_ids if cid in combatant_map]
        team2 = [combatant_map[cid] for cid in team2_ids if cid in combatant_map]
        log: List[CombatLogEntry] = []
        casualties: List[int] = []
        escaped: List[int] = []
        surrendered: List[int] = []

        def active(team: List[Combatant]) -> List[Combatant]:
            return [
                c for c in team
                if c.current_hp > 0 and c.character_id not in escaped and c.character_id not in surrendered
            ]

        def finish_result(winner, turn: int) -> CombatOutcome:
            if surrendered and not casualties:
                result = CombatResult.SURRENDERED
            elif escaped and not casualties:
                result = CombatResult.FLED
            else:
                result = CombatResult.VICTORY if winner in team1_ids else CombatResult.DEFEAT
            return CombatOutcome(
                winner, result, turn, log,
                casualties=casualties,
                escaped=escaped,
                surrendered=surrendered,
                objective=objective,
            )

        for turn in range(1, max_turns + 1):
            team1_alive = active(team1)
            team2_alive = active(team2)
            if not team2_alive:
                winner = team1_alive[0].character_id if team1_alive else None
                return finish_result(winner, turn)
            if not team1_alive:
                winner = team2_alive[0].character_id if team2_alive else None
                return finish_result(winner, turn)

            actors = team1_alive + team2_alive
            # Equal-speed duels must not be decided by list order. The small
            # seeded initiative tie-break is replayable and preserves real speed
            # advantages without giving team one a hidden permanent first move.
            actors.sort(
                key=lambda c: (c.get_effective_stat("speed"), self.rng.random()),
                reverse=True,
            )
            for actor in actors:
                if actor.current_hp <= 0 or actor.character_id in escaped:
                    continue
                enemies = active(team2 if actor in team1 else team1)
                if not enemies:
                    break
                target = self.rng.choice(enemies)
                action, parameter = actor.choose_action(target)

                if action == CombatAction.FLEE:
                    if self.attempt_flee(actor, target):
                        escaped.append(actor.character_id)
                        log.append(CombatLogEntry(turn, actor.name, "flees", None, "successfully escaped"))
                        continue
                    log.append(CombatLogEntry(turn, actor.name, "tries to flee", None, "failed to escape"))

                elif action == CombatAction.DEFEND:
                    actor.is_defending = True
                    log.append(CombatLogEntry(turn, actor.name, "defends", None, "steadies their stance"))

                elif action == CombatAction.SPECIAL and parameter == "surrender":
                    surrendered.append(actor.character_id)
                    log.append(CombatLogEntry(
                        turn, actor.name, "surrenders", None,
                        "yields before the next exchange", rule_id="combat.surrender",
                    ))
                    continue

                elif action in {CombatAction.ATTACK, CombatAction.SKILL}:
                    skill = parameter if action == CombatAction.SKILL else None
                    if skill and not actor.use_qi(skill.qi_cost):
                        skill = None
                    damage, critical, breakdown = self.calculate_damage_breakdown(actor, target, skill)
                    deals_damage = not skill or "effect.damage" in skill.effect_modules
                    actual = target.take_damage(damage) if deals_damage else 0
                    effect_labels: list[str] = []
                    consumed_tags: list[str] = []
                    produced_tags: list[str] = []
                    if skill:
                        skill.current_cooldown = max(1, skill.cooldown)
                        skill.uses_spent += 1
                        action_text = f"uses {skill.name}"
                        effect_labels, consumed_tags, produced_tags = self._apply_typed_skill_effects(
                            actor, target, skill,
                        )
                        breakdown.update({
                            "techniqueDefinitionId": skill.definition_id,
                            "roles": list(skill.roles),
                            "effectModules": list(skill.effect_modules),
                            "tells": list(skill.tells),
                            "counters": list(skill.counters),
                            "consumedTags": consumed_tags,
                            "producedTags": produced_tags,
                        })
                    else:
                        action_text = "attacks"
                    result_text = f"deals {actual} damage" + (" — CRITICAL" if critical and actual else "")
                    if effect_labels:
                        result_text += " • " + ", ".join(effect_labels)
                    breakdown["finalDamage"] = actual
                    log.append(CombatLogEntry(
                        turn, actor.name, action_text, target.name, result_text, actual,
                        rule_id="combat.typed_skill" if skill else "combat.basic_damage",
                        breakdown=breakdown,
                    ))
                    if (
                        target.current_hp > 0
                        and target.defeat_threshold > 0
                        and target.current_hp / max(1, target.max_hp) <= target.defeat_threshold
                        and target.character_id not in surrendered
                    ):
                        surrendered.append(target.character_id)
                        log.append(CombatLogEntry(
                            turn, target.name, "yields first blood", None,
                            "the declared objective has been met", rule_id="combat.first_blood",
                        ))
                    if target.current_hp <= 0 and target.character_id not in casualties:
                        casualties.append(target.character_id)
                        log.append(CombatLogEntry(turn, target.name, "falls", None, "can no longer continue"))

            for combatant in combatants:
                combatant.is_defending = False
                combatant.tick_buffs()
                for skill in combatant.skills:
                    skill.tick()

        team1_alive = active(team1)
        team2_alive = active(team2)
        power1 = sum(c.current_hp + c.current_qi * 0.25 for c in team1_alive)
        power2 = sum(c.current_hp + c.current_qi * 0.25 for c in team2_alive)
        if abs(power1 - power2) < 1:
            winner = None
        elif power1 > power2:
            winner = team1_alive[0].character_id if team1_alive else None
        else:
            winner = team2_alive[0].character_id if team2_alive else None
        return CombatOutcome(
            winner, CombatResult.DRAW, max_turns, log,
            casualties=casualties,
            escaped=escaped,
            surrendered=surrendered,
            objective=objective,
        )

    def resolve_duel(self, combatant1: Combatant, combatant2: Combatant, objective: str = "defeat") -> CombatOutcome:
        return self.execute_battle(
            combatants=[combatant1, combatant2],
            team1_ids=[combatant1.character_id],
            team2_ids=[combatant2.character_id],
            objective=objective,
        )
