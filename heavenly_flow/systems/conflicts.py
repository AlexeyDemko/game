"""
Система конфликтов - войны между сектами, осады, дуэли, последствия
GDD: Разделы 6.4-6.5 (Конфликты сект), 8.3 (Войны)
"""

from enum import Enum
from typing import Dict, List, Optional, Tuple, Set
from dataclasses import dataclass, field
import random

from ..core.config import Config
from ..utils.random_gen import RandomGen


class ConflictType(Enum):
    """Тип конфликта"""
    DUEL = "Duel"  # Дуэль 1 на 1
    SKIRMISH = "Skirmish"  # Столкновение малых групп
    RAID = "Raid"  # Рейд за ресурсы
    SIEGE = "Siege"  # Осада территории
    WAR = "War"  # Полномасштабная война
    SECT_ANNIHILATION = "Sect Annihilation"  # Уничтожение секты


class ConflictStatus(Enum):
    """Статус конфликта"""
    INITIATED = "Initiated"  # Инициирован
    ACTIVE = "Active"  # Активен
    NEGOTIATING = "Negotiating"  # Переговоры
    RESOLVED = "Resolved"  # Разрешен
    ABANDONED = "Abandoned"  # Заброшен


class ConflictReason(Enum):
    """Причина конфликта"""
    TERRITORY = "Territory Dispute"  # Спор о территории
    RESOURCES = "Resource Competition"  # Борьба за ресурсы
    REPUTATION = "Reputation Damage"  # Урон репутации
    PHILOSOPHY = "Philosophical Difference"  # Философские разногласия
    RETALIATION = "Retaliation"  # Месть
    EXPANSION = "Expansion"  # Экспансия
    TREASURE = "Treasure Hunt"  # Борьба за сокровище
    DISCIPLE_AFFAIR = "Disciple Affair"  # Инцидент с учениками


@dataclass
class ConflictParty:
    """Сторона конфликта"""
    sect_id: int
    sect_name: str
    participants: List[int]  # IDs персонажей
    leader_id: Optional[int]  # ID лидера в конфликте
    power_contribution: float  # Вклад силы 0.0-1.0
    motivation: int  # Мотивация 1-100
    casualties: int = 0  # Потери
    resources_spent: int = 0  # Потраченные ресурсы
    
    def get_effective_power(self) -> int:
        """Получить эффективную силу"""
        base = len(self.participants) * 100 * self.power_contribution
        motivation_bonus = self.motivation / 100
        return int(base * motivation_bonus)


@dataclass
class Conflict:
    """Конфликт между сектами"""
    id: int
    conflict_type: ConflictType
    status: ConflictStatus
    reason: ConflictReason
    
    # Стороны
    aggressor: ConflictParty
    defender: ConflictParty
    
    # Параметры
    start_year: int
    start_tick: int
    expected_duration: int  # Ожидаемая длительность в тиках
    
    # Территория/Ресурсы (если применимо)
    contested_region_id: Optional[int] = None
    contested_resource: Optional[str] = None
    stake_amount: int = 0  # Размер ставки
    
    # Прогресс
    progress: float = 0.0  # 0.0-1.0 прогресс разрешения
    turn_count: int = 0
    
    # История
    events: List[str] = field(default_factory=list)
    
    def add_event(self, event: str):
        """Добавить событие в историю"""
        self.events.append(f"[Tick {self.start_tick + self.turn_count}] {event}")
    
    def is_resolved(self) -> bool:
        """Проверить, разрешен ли конфликт"""
        return self.status in [ConflictStatus.RESOLVED, ConflictStatus.ABANDONED]
    
    def get_winner(self) -> Optional[ConflictParty]:
        """Получить победителя (если разрешен)"""
        if self.status != ConflictStatus.RESOLVED:
            return None
        
        # Победитель определяется по прогрессу
        if self.progress >= 1.0:
            return self.aggressor
        elif self.progress <= 0.0:
            return self.defender
        return None


@dataclass
class WarState:
    """Состояние войны между двумя сектами"""
    sect1_id: int
    sect2_id: int
    start_year: int
    intensity: float  # 0.0-1.0 интенсивность войны
    battles_fought: int = 0
    territories_changed: int = 0
    total_casualties: int = 0


class ConflictManager:
    """Менеджер конфликтов"""
    
    def __init__(self, rng: RandomGen):
        self.rng = rng
        self.conflicts: Dict[int, Conflict] = {}
        self.wars: Dict[Tuple[int, int], WarState] = {}
        self.next_id = 1
    
    def create_conflict(
        self,
        conflict_type: ConflictType,
        reason: ConflictReason,
        aggressor_sect_id: int,
        aggressor_sect_name: str,
        aggressor_participants: List[int],
        aggressor_leader: Optional[int],
        defender_sect_id: int,
        defender_sect_name: str,
        defender_participants: List[int],
        defender_leader: Optional[int],
        game_year: int,
        current_tick: int,
        contested_region_id: Optional[int] = None,
        contested_resource: Optional[str] = None,
        stake_amount: int = 0
    ) -> Conflict:
        """Создать новый конфликт"""
        
        # Расчет силы сторон
        aggressor_power = len(aggressor_participants) * 100
        defender_power = len(defender_participants) * 100
        total_power = aggressor_power + defender_power
        
        aggressor_party = ConflictParty(
            sect_id=aggressor_sect_id,
            sect_name=aggressor_sect_name,
            participants=aggressor_participants,
            leader_id=aggressor_leader,
            power_contribution=aggressor_power / total_power if total_power > 0 else 0.5,
            motivation=self._calculate_motivation(reason, True)
        )
        
        defender_party = ConflictParty(
            sect_id=defender_sect_id,
            sect_name=defender_sect_name,
            participants=defender_participants,
            leader_id=defender_leader,
            power_contribution=defender_power / total_power if total_power > 0 else 0.5,
            motivation=self._calculate_motivation(reason, False)
        )
        
        # Ожидаемая длительность зависит от типа
        duration_map = {
            ConflictType.DUEL: 1,
            ConflictType.SKIRMISH: 3,
            ConflictType.RAID: 5,
            ConflictType.SIEGE: 10,
            ConflictType.WAR: 20,
            ConflictType.SECT_ANNIHILATION: 30,
        }
        expected_duration = duration_map.get(conflict_type, 5)
        
        conflict = Conflict(
            id=self.next_id,
            conflict_type=conflict_type,
            status=ConflictStatus.ACTIVE,
            reason=reason,
            aggressor=aggressor_party,
            defender=defender_party,
            start_year=game_year,
            start_tick=current_tick,
            expected_duration=expected_duration,
            contested_region_id=contested_region_id,
            contested_resource=contested_resource,
            stake_amount=stake_amount
        )
        
        conflict.add_event(f"Conflict initiated: {aggressor_sect_name} vs {defender_sect_name}")
        conflict.add_event(f"Reason: {reason.value}")
        
        self.conflicts[self.next_id] = conflict
        self.next_id += 1
        
        # Если это война, создать состояние войны
        if conflict_type == ConflictType.WAR:
            war_key = tuple(sorted([aggressor_sect_id, defender_sect_id]))
            self.wars[war_key] = WarState(
                sect1_id=aggressor_sect_id,
                sect2_id=defender_sect_id,
                start_year=game_year,
                intensity=0.5
            )
        
        return conflict
    
    def _calculate_motivation(self, reason: ConflictReason, is_aggressor: bool) -> int:
        """Рассчитать мотивацию стороны"""
        base_motivation = 50
        
        # Агрессор обычно более мотивирован
        if is_aggressor:
            base_motivation += 10
        
        # Бонусы/штрафы от причины
        motivation_mods = {
            ConflictReason.TERRITORY: 20,
            ConflictReason.RESOURCES: 15,
            ConflictReason.REPUTATION: 25,
            ConflictReason.PHILOSOPHY: 30,
            ConflictReason.RETALIATION: 35,
            ConflictReason.EXPANSION: 10,
            ConflictReason.TREASURE: 20,
            ConflictReason.DISCIPLE_AFFAIR: 40,
        }
        
        # Защита родной территории дает бонус
        if not is_aggressor and reason == ConflictReason.TERRITORY:
            base_motivation += 20
        
        return min(100, max(1, base_motivation + motivation_mods.get(reason, 0)))
    
    def resolve_conflict_step(self, conflict_id: int, battle_result: Optional[bool] = None) -> bool:
        """
        Сделать шаг разрешения конфликта.
        battle_result: True = победа агрессора, False = победа защитника, None = ничья
        Возвращает True если конфликт разрешен
        """
        conflict = self.conflicts.get(conflict_id)
        if not conflict or conflict.is_resolved():
            return False
        
        conflict.turn_count += 1
        
        # Расчет изменения прогресса
        aggressor_power = conflict.aggressor.get_effective_power()
        defender_power = conflict.defender.get_effective_power()
        
        if battle_result is not None:
            # Явный результат боя
            if battle_result:
                delta = 0.3  # Агрессор победил
            else:
                delta = -0.3  # Защитник победил
        else:
            # Автоматический расчет на основе силы
            power_ratio = aggressor_power / (defender_power + 1)
            base_delta = (power_ratio - 1) * 0.1
            variance = self.rng.random() * 0.2 - 0.1
            delta = base_delta + variance
        
        conflict.progress += delta
        conflict.progress = max(0.0, min(1.0, conflict.progress))
        
        # Обновление потерь
        casualties = self.rng.randint(1, len(conflict.aggressor.participants) + len(conflict.defender.participants))
        conflict.aggressor.casualties += casualties // 2
        conflict.defender.casualties += casualties - casualties // 2
        
        conflict.add_event(f"Turn {conflict.turn_count}: Progress={conflict.progress:.2f}, Casualties={casualties}")
        
        # Проверка условия завершения
        if conflict.progress >= 1.0:
            conflict.status = ConflictStatus.RESOLVED
            conflict.add_event("Conflict resolved: Aggressor victory!")
            return True
        elif conflict.progress <= 0.0:
            conflict.status = ConflictStatus.RESOLVED
            conflict.add_event("Conflict resolved: Defender victory!")
            return True
        elif conflict.turn_count >= conflict.expected_duration * 2:
            # Затяжной конфликт - ничья
            conflict.status = ConflictStatus.RESOLVED
            conflict.add_event("Conflict ended in stalemate")
            return True
        
        return False
    
    def resolve_all_active_conflicts(self, battle_results: Dict[int, bool] = None) -> List[Conflict]:
        """Разрешить все активные конфликты на один шаг"""
        battle_results = battle_results or {}
        resolved = []
        
        for conflict_id, conflict in list(self.conflicts.items()):
            if conflict.is_resolved():
                continue
            
            battle_result = battle_results.get(conflict_id)
            if self.resolve_conflict_step(conflict_id, battle_result):
                resolved.append(conflict)
        
        return resolved
    
    def apply_conflict_consequences(self, conflict: Conflict, sect_manager) -> Dict:
        """Применить последствия разрешенного конфликта"""
        consequences = {
            "winner": None,
            "loser": None,
            "territory_changes": [],
            "resource_changes": [],
            "reputation_changes": {},
            "casualties": {}
        }
        
        if conflict.status != ConflictStatus.RESOLVED:
            return consequences
        
        winner = conflict.get_winner()
        if not winner:
            return consequences
        
        loser = conflict.defender if winner == conflict.aggressor else conflict.aggressor
        
        consequences["winner"] = winner.sect_id
        consequences["loser"] = loser.sect_id
        consequences["casualties"] = {
            winner.sect_id: winner.casualties,
            loser.sect_id: loser.casualties
        }
        
        # Изменения репутации
        consequences["reputation_changes"] = {
            winner.sect_id: 50,  # Победитель получает престиж
            loser.sect_id: -30  # Проигравший теряет престиж
        }
        
        # Передача территории
        if conflict.contested_region_id and winner:
            winner_sect = sect_manager.get_sect(winner.sect_id)
            loser_sect = sect_manager.get_sect(loser.sect_id)
            
            if winner_sect and loser_sect:
                # Удалить территорию у проигравшего
                if conflict.contested_region_id in loser_sect.territories:
                    territory = loser_sect.territories.pop(conflict.contested_region_id)
                    territory.control_level = 0.5  # Сниженный контроль
                    
                    # Добавить победителю
                    winner_sect.add_territory(territory)
                    consequences["territory_changes"].append(conflict.contested_region_id)
        
        # Передача ресурсов
        if conflict.stake_amount > 0 and winner:
            winner_sect = sect_manager.get_sect(winner.sect_id)
            if winner_sect:
                transfer = min(conflict.stake_amount, loser_sect.treasury if loser_sect else 0)
                if loser_sect:
                    loser_sect.treasury -= transfer
                winner_sect.treasury += transfer
                consequences["resource_changes"].append(("spirit_stones", transfer))
        
        # Обновление состояния войны
        if conflict.conflict_type == ConflictType.WAR:
            war_key = tuple(sorted([conflict.aggressor.sect_id, conflict.defender.sect_id]))
            if war_key in self.wars:
                del self.wars[war_key]
        
        return consequences
    
    def get_active_conflicts_for_sect(self, sect_id: int) -> List[Conflict]:
        """Получить активные конфликты для секты"""
        return [
            c for c in self.conflicts.values()
            if not c.is_resolved() and (c.aggressor.sect_id == sect_id or c.defender.sect_id == sect_id)
        ]
    
    def get_war_between(self, sect1_id: int, sect2_id: int) -> Optional[WarState]:
        """Получить состояние войны между сектами"""
        war_key = tuple(sorted([sect1_id, sect2_id]))
        return self.wars.get(war_key)
    
    def tick(self):
        """Ежедневное обновление конфликтов"""
        # Авто-разрешение затяжных конфликтов
        for conflict in list(self.conflicts.values()):
            if not conflict.is_resolved() and conflict.turn_count >= conflict.expected_duration * 3:
                conflict.status = ConflictStatus.ABANDONED
                conflict.add_event("Conflict abandoned due to lack of progress")
