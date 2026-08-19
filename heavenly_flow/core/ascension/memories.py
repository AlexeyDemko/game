"""Memories carried across the gate of death.

A memory is not a multiplier. It is one specific thing the soul refused to
forget, and you may keep exactly one of them (two once the legacy allows it).
That cap is the point: a new life starts faster but keeps a *direction*, so the
next run is a different route rather than the same route at higher speed.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class MemoryDefinition:
    definition_id: str
    name: str
    description: str
    start_levels: dict[str, int] = field(default_factory=dict)
    start_resources: dict[str, float] = field(default_factory=dict)
    start_attributes: dict[str, float] = field(default_factory=dict)
    # Rumours the soul keeps: the clue text is already in the codex at birth.
    keep_rumors: bool = False
    # Flags that other systems read (e.g. the first breakthrough cannot fail).
    flags: tuple[str, ...] = ()


MEMORIES = (
    MemoryDefinition(
        "remembered_labour", "Помнить ремесло",
        "Руки сами делают то, чему учились в прошлый раз: тяжёлый труд и вода идут с третьего уровня.",
        start_levels={"carry_water": 3, "dock_work": 1},
    ),
    MemoryDefinition(
        "herb_knowledge", "Знать свойства трав",
        "Горькое от ядовитого отличается по запаху — это уже не забудется.",
        start_levels={"gather_herbs": 2, "herb_lore": 2},
    ),
    MemoryDefinition(
        "technique_fragment", "Начать с фрагментом",
        "Два обрывка смысла всплывают в памяти сами, ещё до первой прочитанной строки.",
        start_resources={"fragments": 2},
    ),
    MemoryDefinition(
        "kept_rumor", "Сохранить слух",
        "Однажды услышанное возвращается вместе с душой: кодекс не начинается с пустого листа.",
        keep_rumors=True,
    ),
    MemoryDefinition(
        "merchant_contact", "Помнить торговца",
        "Лицо у третьего прилавка знакомо, и счёт товара идёт сразу.",
        start_levels={"unload_caravans": 2, "count_goods": 2},
        start_resources={"copper": 60},
    ),
    MemoryDefinition(
        "open_meridian", "Помнить открытый меридиан",
        "Один проход остался открыт. Ци идёт по нему с первого дыхания.",
        start_attributes={"qi": 14},
        start_levels={"dawn_breath": 2},
    ),
    MemoryDefinition(
        "furnace_hand", "Рука у печи",
        "Пламя читается без слов: печь и пилюли начинаются со второго уровня.",
        start_levels={"refine_pill": 2, "tend_furnace": 1},
    ),
    MemoryDefinition(
        "grave_familiarity", "Тишина за оградой",
        "Кладбище больше не пугает, и имена читаются с первой ночи.",
        start_levels={"graveyard_watch": 2, "read_names": 2},
        start_attributes={"spirit": 6},
    ),
    MemoryDefinition(
        "ink_memory", "Помнить руку писца",
        "Знак ложится ровно с первой попытки: сутры и сверка идут с разгона.",
        start_levels={"copy_scriptures": 3, "collate_chapters": 1},
    ),
    MemoryDefinition(
        "death_calm", "Спокойствие перед смертью",
        "Смерть уже была однажды и больше не удивляет: первый большой прорыв этой жизни не выйдет хуже второго качества.",
        flags=("calm_first_breakthrough",),
    ),
)


def memory_by_id(memories=MEMORIES) -> dict[str, MemoryDefinition]:
    return {row.definition_id: row for row in memories}
