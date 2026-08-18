"""Soul legacies bought with Dao, and the memories carried into a new life.

Buying one branch makes one route faster. Nothing here accelerates everything,
because a universal multiplier is exactly what turns a series of lives into a
single optimal one.
"""

from __future__ import annotations

META_UPGRADES = (
    {"id": "meridian_memory", "name": "Память меридианов", "description": "Небольшое общее ускорение культивации.", "cap": 8, "baseCost": 2, "group": "universal"},
    {"id": "artisan_memory", "name": "Рука прошлой жизни", "description": "Повышает добычу от мирского труда.", "cap": 8, "baseCost": 2, "group": "universal"},
    {"id": "patient_soul", "name": "Неподвижная душа", "description": "Ускоряет освоение всех занятий.", "cap": 8, "baseCost": 2, "group": "universal"},
    {"id": "body_memory", "name": "Отзвук плоти", "description": "Ускоряет получение Тела.", "cap": 6, "baseCost": 3, "group": "special"},
    {"id": "qi_memory", "name": "Отзвук дыхания", "description": "Ускоряет получение Ци.", "cap": 6, "baseCost": 3, "group": "special"},
    {"id": "spirit_memory", "name": "Отзвук зеркала", "description": "Ускоряет Постижение и Дух.", "cap": 6, "baseCost": 3, "group": "special"},
    {"id": "borrowed_years", "name": "Украденные у Неба годы", "description": "+5 лет к каждой новой жизни.", "cap": 6, "baseCost": 4, "group": "universal"},
    {"id": "mortal_dowry", "name": "Узелок прошлой жизни", "description": "Новая жизнь начинается с медью и травами.", "cap": 5, "baseCost": 3, "group": "universal"},
    # Buying one branch makes one route faster; nothing here accelerates all of
    # them, because a universal multiplier is what collapses a series of lives
    # back into a single optimal one.
    {"id": "second_memory", "name": "Вторая память", "description": "Перед рождением можно взять два воспоминания вместо одного.", "cap": 1, "baseCost": 12, "group": "universal"},
    {"id": "seal_tongue", "name": "Язык печатей", "description": "Формации и печати осваиваются быстрее.", "cap": 5, "baseCost": 4, "group": "special"},
    {"id": "grave_shadow", "name": "Тень у могилы", "description": "Обряды Инь дают Дух без раннего штрафа к Ци.", "cap": 5, "baseCost": 4, "group": "special"},
    {"id": "merchant_debt", "name": "Долг торговца", "description": "Каждая новая жизнь начинается с запасом меди в кредит.", "cap": 5, "baseCost": 3, "group": "special"},
    {"id": "furnace_ash", "name": "Пепел печи", "description": "Пилюля на первом большом прорыве не расходуется.", "cap": 1, "baseCost": 8, "group": "special"},
    {"id": "hollow_stem", "name": "Полый стебель", "description": "Тростник и вода дают немного Ци сверх обычного.", "cap": 5, "baseCost": 4, "group": "special"},
)


def upgrade_cost(definition: dict, level: int) -> int:
    return int(definition["baseCost"]) + level * (level + 2)
