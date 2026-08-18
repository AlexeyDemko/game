"""Realms, cultivation path families and the mastery that grades their results.

Quality is never a dice roll: it comes from the activities actually practised,
so a player can plan for a better Foundation instead of rerolling for it.
"""

from __future__ import annotations

# name, legacy portrait file, accent colour, lifespan bonus of the realm
REALMS = (
    ("Закалка тела", "cultivator-mortal.png", "#719b8f", 0),
    ("Собирание Ци", "cultivator-mortal.png", "#5b9f98", 16),
    ("Возведение основания", "cultivator-foundation.png", "#4f9d91", 70),
    ("Золотое ядро", "cultivator-golden-core.png", "#c99a43", 180),
    ("Зарождающаяся Душа", "cultivator-golden-core.png", "#9877ad", 460),
)

REALM_KEYS = ("mortal", "mortal", "foundation", "core", "soul")

PATHS = {
    "adamant_body": {
        "name": "Путь Алмазного тела", "short": "Алмазное тело",
        "description": "Кости становятся опорой Дао. Быстрая закалка и долголетие ценой медленного постижения.",
        "strength": "Телесные практики ×1.32, срок жизни +18 лет.",
        "weakness": "Постижение и духовные практики ×0.86.", "color": "#9a7045",
        "aura": ("#9a7045", "#c8a06a"), "sigil": "faceted",
        "foundation": ("Основание Железных костей", "Основание Нефритового костяка", "Безупречное Алмазное основание"),
        "core": ("Багровое ядро плоти", "Ядро Нефритовой крови", "Алмазное Золотое ядро"),
        "soul": ("Зародыш Истинной плоти", "Душа Вечного тела", "Алмазная Зарождающаяся Душа"),
    },
    "jade_current": {
        "name": "Путь Нефритового потока", "short": "Нефритовый поток",
        "description": "Чистая Ци движется без разрывов. Самый ровный путь с дорогими прорывами.",
        "strength": "Практики Ци ×1.25, прорывы требуют меньше духовных камней.",
        "weakness": "Зависит от трав и духовных камней.", "color": "#428176",
        "aura": ("#428176", "#7fbfa8"), "sigil": "rings",
        "foundation": ("Основание Текучей Ци", "Нефритовое основание", "Безупречное основание Пяти фаз"),
        "core": ("Бледное внутреннее ядро", "Нефритовое Золотое ядро", "Совершенное Ядро Пяти фаз"),
        "soul": ("Зародыш Дыхания", "Нефритовая младенческая душа", "Зарождающаяся Душа Пяти фаз"),
    },
    "silent_mirror": {
        "name": "Путь Безмолвного зеркала", "short": "Безмолвное зеркало",
        "description": "Разум отражает Небо. Постижение и дух растут быстро, но хрупкое тело ограничивает практику.",
        "strength": "Постижение и дух ×1.30, срок жизни +10 лет.",
        "weakness": "Телесные практики ×0.82.", "color": "#776b9b",
        "aura": ("#776b9b", "#a99ec6"), "sigil": "mirror",
        "foundation": ("Основание Тихой мысли", "Зеркальное основание", "Безупречное основание Пустого сердца"),
        "core": ("Призрачное ядро", "Ядро Лунного зеркала", "Совершенное Ядро Пустоты"),
        "soul": ("Зародыш Сознания", "Зеркальная младенческая душа", "Безмолвная Зарождающаяся Душа"),
    },
}

# Activities whose levels grade the quality of this path's attainments.
PATH_MASTERY = {
    "adamant_body": ("horse_stance", "caravan_guard"),
    "jade_current": ("dawn_breath", "meridian_cycle"),
    "silent_mirror": ("copy_scriptures", "five_phase_contemplation"),
}

ADVANCED_MASTERY = {
    "adamant_body": ("marrow_tempering", "blood_furnace"),
    "jade_current": ("five_phase_circuit", "core_refining"),
    "silent_mirror": ("mirror_meditation", "dream_soul_forge"),
}

# Requirements that expose a path as a Foundation candidate.
PATH_REQUIREMENTS = {
    "adamant_body": {"body": 72, "horse_stance": 4, "caravan_guard": 1},
    "jade_current": {"qi": 122, "insight": 25, "dawn_breath": 4, "meridian_cycle": 3},
    "silent_mirror": {"insight": 28, "spirit": 1, "copy_scriptures": 3, "five_phase_contemplation": 2},
}
