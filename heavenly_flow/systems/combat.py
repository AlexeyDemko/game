"""
Боевая система - расчет силы, логика боя, навыки и артефакты
GDD: Разделы 8 (Боевая система), 9 (Навыки), 10 (Артефакты)
"""

from enum import Enum
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, field
import random
import math

from ..core.config import Config
from ..utils.random_gen import RandomGen


class CombatAction(Enum):
    """Действие в бою"""
    ATTACK = "Attack"  # Обычная атака
    DEFEND = "Defend"  # Защита
    SKILL = "Use Skill"  # Использовать навык
    ITEM = "Use Item"  # Использовать предмет
    FLEE = "Flee"  # Попытка бегства
    SPECIAL = "Special"  # Особое действие (путь культивации)


class CombatResult(Enum):
    """Результат боя"""
    VICTORY = "Victory"
    DEFEAT = "Defeat"
    DRAW = "Draw"
    FLED = "Fled"
    INTERRUPTED = "Interrupted"


@dataclass
class CombatSkill:
    """Боевой навык"""
    id: int
    name: str
    description: str
    base_power: int  # Базовая сила
    qi_cost: int  # Стоимость Ци
    cooldown: int  # Перезарядка в тиках
    current_cooldown: int = 0
    mastery: int = 0  # Мастерство 0-100
    
    def get_effective_power(self) -> int:
        """Получить эффективную силу с учетом мастерства"""
        bonus = self.mastery * 0.5  # +0.5 за каждое очко мастерства
        return int(self.base_power + bonus)
    
    def tick(self):
        """Уменьшить перезарядку"""
        if self.current_cooldown > 0:
            self.current_cooldown -= 1
    
    def can_use(self, current_qi: int) -> bool:
        """Можно ли использовать навык"""
        return self.current_cooldown == 0 and current_qi >= self.qi_cost


@dataclass
class CombatItem:
    """Предмет для боя"""
    id: int
    name: str
    item_type: str  # "pill", "artifact", "talisman", "weapon"
    effect_type: str  # "heal", "damage", "buff", "debuff"
    power: int  # Сила эффекта
    duration: int = 0  # Длительность в тиках (для баффов)
    quantity: int = 1


@dataclass
class Combatant:
    """Участник боя"""
    character_id: int
    name: str
    cultivation_stage: int  # 1-5
    cultivation_path: str  # "Sword", "Body", "Soul"
    
    # Характеристики
    max_hp: int
    current_hp: int
    max_qi: int
    current_qi: int
    
    # Статы
    attack: int
    defense: int
    speed: int
    critical_chance: float  # 0.0-1.0
    critical_damage: float  # множитель (например, 2.0 = 200%)
    
    # Навыки и предметы
    skills: List[CombatSkill] = field(default_factory=list)
    items: List[CombatItem] = field(default_factory=list)
    
    # Баффы/Дебаффы
    buffs: Dict[str, Tuple[int, int]] = field(default_factory=dict)  # name -> (value, duration)
    
    # Состояние
    is_defending: bool = False
    flee_attempts: int = 0
    
    def get_effective_stat(self, stat_name: str) -> int:
        """Получить стат с учетом баффов"""
        base_value = getattr(self, stat_name)
        
        buff_bonus = 0
        for buff_name, (value, duration) in self.buffs.items():
            if stat_name.lower() in buff_name.lower():
                buff_bonus += value
        
        return base_value + buff_bonus
    
    def take_damage(self, damage: int) -> int:
        """Получить урон, вернуть фактический урон"""
        # Расчет защиты
        defense = self.get_effective_stat("defense")
        actual_damage = max(1, damage - defense // 2)
        
        self.current_hp = max(0, self.current_hp - actual_damage)
        return actual_damage
    
    def heal(self, amount: int) -> int:
        """Полечиться, вернуть фактическое лечение"""
        old_hp = self.current_hp
        self.current_hp = min(self.max_hp, self.current_hp + amount)
        return self.current_hp - old_hp
    
    def use_qi(self, amount: int) -> bool:
        """Использовать Ци"""
        if self.current_qi >= amount:
            self.current_qi -= amount
            return True
        return False
    
    def add_buff(self, name: str, value: int, duration: int):
        """Добавить бафф"""
        self.buffs[name] = (value, duration)
    
    def tick_buffs(self):
        """Обновить баффы"""
        to_remove = []
        for name, (value, duration) in self.buffs.items():
            new_duration = duration - 1
            if new_duration <= 0:
                to_remove.append(name)
            else:
                self.buffs[name] = (value, new_duration)
        
        for name in to_remove:
            del self.buffs[name]
    
    def calculate_power(self) -> int:
        """Рассчитать общую боевую мощь"""
        base_power = (
            self.get_effective_stat("attack") * 2 +
            self.get_effective_stat("defense") +
            self.get_effective_stat("speed") +
            self.current_hp +
            self.current_qi
        )
        
        # Бонус от стадии культивации
        stage_bonus = self.cultivation_stage * 50
        
        # Бонус от навыков
        skill_bonus = sum(s.get_effective_power() for s in self.skills if s.can_use(self.current_qi))
        
        # Бонус от пути культивации
        path_multipliers = {
            "Sword": 1.2,  # Больше урона
            "Body": 1.1,   # Больше здоровья
            "Soul": 1.15,  # Больше Ци
        }
        multiplier = path_multipliers.get(self.cultivation_path, 1.0)
        
        return int((base_power + stage_bonus + skill_bonus) * multiplier)
    
    def choose_action(self, opponent: 'Combatant') -> Tuple[CombatAction, Optional[object]]:
        """Выбрать действие в бою (простой AI)"""
        # Если мало здоровья - защита или побег
        if self.current_hp < self.max_hp * 0.2:
            if self.flee_attempts < 3:
                self.flee_attempts += 1
                return (CombatAction.FLEE, None)
            else:
                self.is_defending = True
                return (CombatAction.DEFEND, None)
        
        # Если есть доступный навык - использовать
        for skill in self.skills:
            if skill.can_use(self.current_qi):
                return (CombatAction.SKILL, skill)
        
        # Иначе обычная атака
        self.is_defending = False
        return (CombatAction.ATTACK, None)


@dataclass
class CombatLogEntry:
    """Запись в журнале боя"""
    turn: int
    actor: str
    action: str
    target: Optional[str]
    result: str
    damage: int = 0


@dataclass
class CombatOutcome:
    """Результат боя"""
    winner: Optional[int]  # character_id победителя, None для ничьей
    result_type: CombatResult
    turns: int
    log: List[CombatLogEntry] = field(default_factory=list)
    
    # Награды/Потери
    experience_gained: Dict[int, int] = field(default_factory=dict)  # character_id -> exp
    items_dropped: List[int] = field(default_factory=list)  # item_ids
    casualties: List[int] = field(default_factory=list)  # character_ids погибших


class CombatSystem:
    """Система боя"""
    
    def __init__(self, rng: RandomGen):
        self.rng = rng
        self.combat_log: List[CombatLogEntry] = []
    
    def create_combatant(
        self,
        character_id: int,
        name: str,
        cultivation_stage: int,
        cultivation_path: str,
        base_stats: Dict[str, int],
        skills: List[CombatSkill] = None,
        items: List[CombatItem] = None
    ) -> Combatant:
        """Создать участника боя"""
        # Базовые статы умножаются на стадию культивации
        stage_mult = 1 + (cultivation_stage - 1) * 0.3
        
        combatant = Combatant(
            character_id=character_id,
            name=name,
            cultivation_stage=cultivation_stage,
            cultivation_path=cultivation_path,
            max_hp=int(base_stats.get("hp", 100) * stage_mult),
            current_hp=int(base_stats.get("hp", 100) * stage_mult),
            max_qi=int(base_stats.get("qi", 50) * stage_mult),
            current_qi=int(base_stats.get("qi", 50) * stage_mult),
            attack=int(base_stats.get("attack", 20) * stage_mult),
            defense=int(base_stats.get("defense", 10) * stage_mult),
            speed=int(base_stats.get("speed", 15) * stage_mult),
            critical_chance=base_stats.get("crit_chance", 0.1),
            critical_damage=base_stats.get("crit_damage", 2.0),
            skills=skills or [],
            items=items or []
        )
        
        return combatant
    
    def calculate_damage(
        self,
        attacker: Combatant,
        defender: Combatant,
        skill: Optional[CombatSkill] = None
    ) -> int:
        """Рассчитать урон"""
        # Базовый урон от атаки
        attack = attacker.get_effective_stat("attack")
        defense = defender.get_effective_stat("defense")
        
        if skill:
            base_damage = skill.get_effective_power()
        else:
            base_damage = attack
        
        # Модификатор защиты
        defense_reduction = defense / (defense + 100)  # Формула diminishing returns
        damage = base_damage * (1 - defense_reduction)
        
        # Критический удар
        is_critical = self.rng.random() < attacker.critical_chance
        if is_critical:
            damage *= attacker.critical_damage
        
        # Модификатор защиты (если защищается)
        if defender.is_defending:
            damage *= 0.5
        
        # Разброс +/- 10%
        variance = 0.9 + self.rng.random() * 0.2
        damage *= variance
        
        return max(1, int(damage))
    
    def attempt_flee(self, fleeing: Combatant, pursuer: Combatant) -> bool:
        """Попытка бегства"""
        speed_diff = fleeing.get_effective_stat("speed") - pursuer.get_effective_stat("speed")
        base_chance = 0.3 + (speed_diff / 100)  # Базовый шанс 30% + разница скорости
        
        # Увеличивается с каждой попыткой
        base_chance += fleeing.flee_attempts * 0.1
        
        return self.rng.random() < base_chance
    
    def execute_battle(
        self,
        combatants: List[Combatant],
        team1_ids: List[int],
        team2_ids: List[int],
        max_turns: int = 50
    ) -> CombatResult:
        """Провести бой"""
        # Создание словаря combatants по ID
        combatant_map = {c.character_id: c for c in combatants}
        
        team1 = [combatant_map[id] for id in team1_ids if id in combatant_map]
        team2 = [combatant_map[id] for id in team2_ids if id in combatant_map]
        
        log: List[CombatLogEntry] = []
        turn = 0
        casualties = []
        
        while turn < max_turns:
            turn += 1
            
            # Проверка условия победы
            team1_alive = [c for c in team1 if c.current_hp > 0]
            team2_alive = [c for c in team2 if c.current_hp > 0]
            
            if not team2_alive:
                # Team 1 победила
                winner_id = team1_alive[0].character_id if team1_alive else None
                exp_gain = self._calculate_experience(team2, team1_alive)
                return CombatOutcome(
                    winner=winner_id,
                    result_type=CombatResult.VICTORY,
                    turns=turn,
                    log=log,
                    experience_gained=exp_gain,
                    casualties=casualties
                )
            
            if not team1_alive:
                # Team 2 победила
                winner_id = team2_alive[0].character_id if team2_alive else None
                exp_gain = self._calculate_experience(team1, team2_alive)
                return CombatOutcome(
                    winner=winner_id,
                    result_type=CombatResult.DEFEAT,
                    turns=turn,
                    log=log,
                    experience_gained=exp_gain,
                    casualties=casualties
                )
            
            # Ход каждого живого участника (упрощенно - по очереди)
            all_alive = team1_alive + team2_alive
            all_alive.sort(key=lambda c: c.get_effective_stat("speed"), reverse=True)
            
            for combatant in all_alive:
                if combatant.current_hp <= 0:
                    continue
                
                # Выбор цели из противоположной команды
                if combatant in team1_alive:
                    targets = [c for c in team2 if c.current_hp > 0]
                else:
                    targets = [c for c in team1 if c.current_hp > 0]
                
                if not targets:
                    continue
                
                target = self.rng.choice(targets)
                action, param = combatant.choose_action(target)
                
                # Выполнение действия
                if action == CombatAction.ATTACK:
                    damage = self.calculate_damage(combatant, target)
                    actual_damage = target.take_damage(damage)
                    
                    entry = CombatLogEntry(
                        turn=turn,
                        actor=combatant.name,
                        action="attacks",
                        target=target.name,
                        result=f"deals {actual_damage} damage",
                        damage=actual_damage
                    )
                    log.append(entry)
                    
                    if target.current_hp <= 0:
                        casualties.append(target.character_id)
                
                elif action == CombatAction.DEFEND:
                    combatant.is_defending = True
                    entry = CombatLogEntry(
                        turn=turn,
                        actor=combatant.name,
                        action="defends",
                        target=None,
                        result="takes defensive stance"
                    )
                    log.append(entry)
                
                elif action == CombatAction.SKILL and param:
                    skill = param
                    if combatant.use_qi(skill.qi_cost):
                        damage = self.calculate_damage(combatant, target, skill)
                        actual_damage = target.take_damage(damage)
                        skill.current_cooldown = skill.cooldown
                        
                        entry = CombatLogEntry(
                            turn=turn,
                            actor=combatant.name,
                            action=f"uses {skill.name}",
                            target=target.name,
                            result=f"deals {actual_damage} damage",
                            damage=actual_damage
                        )
                        log.append(entry)
                        
                        if target.current_hp <= 0:
                            casualties.append(target.character_id)
                
                elif action == CombatAction.FLEE:
                    if len(targets) == 1:
                        pursuer = targets[0]
                        if self.attempt_flee(combatant, pursuer):
                            combatant.current_hp = 0  # Помечаем как выбывшего
                            entry = CombatLogEntry(
                                turn=turn,
                                actor=combatant.name,
                                action="flees",
                                target=None,
                                result="successfully escaped"
                            )
                            log.append(entry)
                        else:
                            entry = CombatLogEntry(
                                turn=turn,
                                actor=combatant.name,
                                action="tries to flee",
                                target=None,
                                result="failed to escape"
                            )
                            log.append(entry)
                
                # Обновление баффов
                combatant.tick_buffs()
                for skill in combatant.skills:
                    skill.tick()
        
        # Ничья по времени
        return CombatOutcome(
            winner=None,
            result_type=CombatResult.DRAW,
            turns=turn,
            log=log,
            casualties=casualties
        )
    
    def _calculate_experience(
        self,
        defeated: List[Combatant],
        victors: List[Combatant]
    ) -> Dict[int, int]:
        """Рассчитать опыт для победителей"""
        total_exp = sum(c.cultivation_stage * 100 for c in defeated)
        exp_per_victor = total_exp // len(victors) if victors else 0
        
        return {v.character_id: exp_per_victor for v in victors}
    
    def resolve_duel(
        self,
        combatant1: Combatant,
        combatant2: Combatant
    ) -> CombatResult:
        """Быстрое разрешение дуэли (1 на 1)"""
        return self.execute_battle(
            combatants=[combatant1, combatant2],
            team1_ids=[combatant1.character_id],
            team2_ids=[combatant2.character_id]
        )
