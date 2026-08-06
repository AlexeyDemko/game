"""
Система сект - управление кланами, иерархией, ресурсами и влиянием
GDD: Разделы 6 (Секты), 7.4 (Иерархия), 11 (Ресурсы)
"""

from enum import Enum
from typing import Dict, List, Optional, Set
from dataclasses import dataclass, field
import random

from ..core.config import Config
from ..utils.random_gen import RandomGen


class SectTier(Enum):
    """Уровень секты"""
    MORTAL = "Mortal"  # Обычная школа боевых искусств
    LOW_SPIRIT = "Low Spirit"  # Низшая духовная секта
    MID_SPIRIT = "Mid Spirit"  # Секта среднего уровня
    HIGH_SPIRIT = "High Spirit"  # Высшая духовная секта
    IMMORTAL = "Immortal"  # Бессмертная секта (легендарная)


class SectPhilosophy(Enum):
    """Философия секты"""
    RIGHTEOUS = "Righteous"  # Праведная
    DEMONIC = "Demonic"  # Демоническая
    NEUTRAL = "Neutral"  # Нейтральная
    BEAST_TAMING = "Beast Taming"  # Приручение зверей
    ARTIFACT_FORGING = "Artifact Forging"  # Создание артефактов
    PILL_BREWING = "Pill Brewing"  # Алхимия


class SectRole(Enum):
    """Роль в секте"""
    SECT_MASTER = "Sect Master"  # Глава секты
    ELDER = "Elder"  # Старейшина
    CORE_DISCIPLE = "Core Disciple"  # Основной ученик
    INNER_DISCIPLE = "Inner Disciple"  # Внутренний ученик
    OUTER_DISCIPLE = "Outer Disciple"  # Внешний ученик
    SERVANT = "Servant"  # Слуга
    GUEST = "Guest"  # Гость


@dataclass
class SectResource:
    """Ресурс секты"""
    name: str
    quantity: int
    max_capacity: int
    regeneration_rate: float  # Восстановление в тик
    
    def add(self, amount: int) -> int:
        """Добавить ресурс, вернуть излишек"""
        old_qty = self.quantity
        self.quantity = min(self.quantity + amount, self.max_capacity)
        return max(0, old_qty + amount - self.max_capacity)
    
    def consume(self, amount: int) -> bool:
        """Потребить ресурс, вернуть успех"""
        if self.quantity >= amount:
            self.quantity -= amount
            return True
        return False
    
    def tick(self):
        """Восстановление ресурса"""
        if self.quantity < self.max_capacity:
            self.quantity = min(
                self.quantity + int(self.regeneration_rate),
                self.max_capacity
            )


@dataclass
class SectTerritory:
    """Территория секты"""
    region_id: int
    control_level: float  # 0.0-1.0 уровень контроля
    spirit_vein_quality: int  # 1-10 качество духовной жилы
    buildings: Dict[str, int] = field(default_factory=dict)
    
    def get_contribution(self) -> float:
        """Получить вклад территории в секту"""
        base = self.control_level * self.spirit_vein_quality * 10
        building_bonus = sum(self.buildings.values()) * 0.5
        return base + building_bonus


@dataclass
class Sect:
    """Секта"""
    id: int
    name: str
    tier: SectTier
    philosophy: SectPhilosophy
    founder_id: Optional[int]  # ID основателя
    established_year: int
    
    # Ресурсы
    resources: Dict[str, SectResource] = field(default_factory=dict)
    
    # Территории
    territories: Dict[int, SectTerritory] = field(default_factory=dict)
    
    # Члены
    members: Set[int] = field(default_factory=set)  # IDs персонажей
    member_roles: Dict[int, SectRole] = field(default_factory=dict)
    
    # Отношения
    alliances: Set[int] = field(default_factory=set)  # IDs союзных сект
    enemies: Set[int] = field(default_factory=set)  # IDs вражеских сект
    
    # Статистика
    prestige: int = 0  # Престиж 0-10000
    influence: int = 0  # Влияние 0-10000
    treasury: int = 0  # Казна (spirit stones)
    
    # История
    history: List[str] = field(default_factory=list)
    
    def __post_init__(self):
        """Инициализация ресурсов по умолчанию"""
        if not self.resources:
            self.resources = {
                "spirit_stones": SectResource("Spirit Stones", 1000, 100000, 10),
                "contribution_points": SectResource("Contribution Points", 0, 1000000, 0),
                "sect_favor": SectResource("Sect Favor", 0, 100000, 0),
            }
        
        if not self.resources.get("cultivation_methods"):
            self.resources["cultivation_methods"] = SectResource("Cultivation Methods", 3, 100, 0)
    
    def add_member(self, character_id: int, role: SectRole = SectRole.OUTER_DISCIPLE):
        """Добавить члена"""
        self.members.add(character_id)
        self.member_roles[character_id] = role
        self.history.append(f"Member {character_id} joined as {role.value}")
    
    def remove_member(self, character_id: int):
        """Удалить члена"""
        self.members.discard(character_id)
        if character_id in self.member_roles:
            del self.member_roles[character_id]
        self.history.append(f"Member {character_id} left the sect")
    
    def promote_member(self, character_id: int, new_role: SectRole):
        """Повысить члена"""
        if character_id in self.members:
            old_role = self.member_roles.get(character_id)
            self.member_roles[character_id] = new_role
            self.history.append(f"Member {character_id} promoted from {old_role} to {new_role}")
    
    def add_territory(self, territory: SectTerritory):
        """Добавить территорию"""
        self.territories[territory.region_id] = territory
    
    def remove_territory(self, region_id: int):
        """Удалить территорию"""
        if region_id in self.territories:
            del self.territories[region_id]
    
    def get_total_power(self) -> int:
        """Получить общую силу секты"""
        territory_power = sum(t.get_contribution() for t in self.territories.values())
        resource_power = self.treasury // 100
        member_power = len(self.members) * 10  # Упрощенно
        
        tier_multiplier = {
            SectTier.MORTAL: 1.0,
            SectTier.LOW_SPIRIT: 2.0,
            SectTier.MID_SPIRIT: 5.0,
            SectTier.HIGH_SPIRIT: 10.0,
            SectTier.IMMORTAL: 20.0,
        }
        
        return int((territory_power + resource_power + member_power) * tier_multiplier[self.tier])
    
    def tick(self):
        """Обновление состояния секты"""
        # Восстановление ресурсов
        for resource in self.resources.values():
            resource.tick()
        
        # Доход от территорий
        income = sum(int(t.get_contribution()) for t in self.territories.values())
        self.treasury += income
        
        # Расходы на содержание членов
        upkeep = len(self.members) * Config.SECT_MEMBER_UPKEEP
        self.treasury = max(0, self.treasury - upkeep)


class SectManager:
    """Менеджер сект"""
    
    def __init__(self, rng: RandomGen):
        self.rng = rng
        self.sects: Dict[int, Sect] = {}
        self.next_id = 1
    
    def create_sect(
        self,
        name: str,
        tier: SectTier,
        philosophy: SectPhilosophy,
        founder_id: Optional[int] = None,
        game_year: int = 0
    ) -> Sect:
        """Создать новую секту"""
        sect = Sect(
            id=self.next_id,
            name=name,
            tier=tier,
            philosophy=philosophy,
            founder_id=founder_id,
            established_year=game_year
        )
        self.sects[self.next_id] = sect
        self.next_id += 1
        return sect
    
    def get_sect(self, sect_id: int) -> Optional[Sect]:
        """Получить секту по ID"""
        return self.sects.get(sect_id)
    
    def get_all_sects(self) -> List[Sect]:
        """Получить все секты"""
        return list(self.sects.values())
    
    def get_sects_by_philosophy(self, philosophy: SectPhilosophy) -> List[Sect]:
        """Получить секты по философии"""
        return [s for s in self.sects.values() if s.philosophy == philosophy]
    
    def get_sects_in_region(self, region_id: int) -> List[Sect]:
        """Получить секты с территорией в регионе"""
        return [s for s in self.sects.values() if region_id in s.territories]
    
    def create_alliance(self, sect1_id: int, sect2_id: int) -> bool:
        """Создать альянс между сектами"""
        sect1 = self.get_sect(sect1_id)
        sect2 = self.get_sect(sect2_id)
        
        if not sect1 or not sect2:
            return False
        
        # Проверка на существующую вражду
        if sect2_id in sect1.enemies or sect1_id in sect2.enemies:
            return False
        
        sect1.alliances.add(sect2_id)
        sect2.alliances.add(sect1_id)
        
        sect1.history.append(f"Alliance formed with {sect2.name}")
        sect2.history.append(f"Alliance formed with {sect1.name}")
        
        return True
    
    def declare_war(self, sect1_id: int, sect2_id: int, reason: str = ""):
        """Объявить войну между сектами"""
        sect1 = self.get_sect(sect1_id)
        sect2 = self.get_sect(sect2_id)
        
        if not sect1 or not sect2:
            return
        
        # Удалить из альянсов
        sect1.alliances.discard(sect2_id)
        sect2.alliances.discard(sect1_id)
        
        # Добавить во враги
        sect1.enemies.add(sect2_id)
        sect2.enemies.add(sect1_id)
        
        reason_str = f" ({reason})" if reason else ""
        sect1.history.append(f"War declared against {sect2.name}{reason_str}")
        sect2.history.append(f"War declared by {sect1.name}{reason_str}")
    
    def make_peace(self, sect1_id: int, sect2_id: int):
        """Заключить мир между сектами"""
        sect1 = self.get_sect(sect1_id)
        sect2 = self.get_sect(sect2_id)
        
        if not sect1 or not sect2:
            return
        
        sect1.enemies.discard(sect2_id)
        sect2.enemies.discard(sect1_id)
        
        sect1.history.append(f"Peace treaty signed with {sect2.name}")
        sect2.history.append(f"Peace treaty signed with {sect1.name}")
    
    def tick(self):
        """Обновить все секты"""
        for sect in self.sects.values():
            sect.tick()
