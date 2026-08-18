"""Counters, attributes and the labels every other module renders through.

There is no grid inventory. A resource earns its place only when it has at
least one obvious source and two useful sinks (or one critical sink), and the
UI can always answer "where do I get this?" from the definitions themselves.
"""

from __future__ import annotations

RESOURCE_IDS = ("copper", "herbs", "spirit_stones", "beast_blood", "spirit_ink", "pills", "talismans", "fragments")
ATTRIBUTE_IDS = ("body", "qi", "insight", "spirit")

# Only the counters the current content actually produces are shown in the
# header; the rest appear the moment their first source is unlocked.
RESOURCE_DISPLAY = (
    ("copper", "Медь"),
    ("herbs", "Травы"),
    ("spirit_stones", "Дух. камни"),
    ("beast_blood", "Кровь зверя"),
    ("spirit_ink", "Духовная тушь"),
    ("pills", "Пилюли"),
    ("talismans", "Талисманы"),
    ("fragments", "Фрагменты"),
)

ATTRIBUTE_DISPLAY = (
    ("body", "Тело"),
    ("qi", "Ци"),
    ("insight", "Постижение"),
    ("spirit", "Дух"),
)

LABELS = {
    "copper": "медь", "herbs": "травы", "spirit_stones": "духовные камни",
    "beast_blood": "звериная кровь", "spirit_ink": "духовная тушь",
    "pills": "пилюли", "talismans": "талисманы", "fragments": "фрагменты смысла",
    "body": "Тело", "qi": "Ци", "insight": "Постижение", "spirit": "Дух",
    "without:pills": "жизнь без пилюль", "without:talismans": "жизнь без талисманов",
    "attainment:foundation": "Основание", "attainment:core": "Золотое ядро", "attainment:soul": "Зарождающаяся Душа",
}

# A single Chinese character per counter. Cheaper than icon art, impossible to
# make look like clip-art, and it belongs to the same ink palette as the rest of
# the window. Drawn as a faint watermark behind the number, never as a badge.
GLYPHS = {
    "copper": "銅", "herbs": "草", "spirit_stones": "玉", "beast_blood": "血",
    "spirit_ink": "墨", "pills": "丹", "talismans": "符", "fragments": "片",
    "body": "體", "qi": "氣", "insight": "悟", "spirit": "神",
}

GENITIVE = {
    "copper": "меди", "herbs": "трав", "spirit_stones": "духовных камней",
    "beast_blood": "звериной крови", "spirit_ink": "духовной туши",
    "pills": "пилюль", "talismans": "талисманов", "fragments": "фрагментов смысла",
}


def resource_sources(activities, key: str) -> tuple[str, ...]:
    """Names of the activities that produce ``key``.

    A blocked bar uses this to tell the player where the missing counter comes
    from instead of leaving them to guess.
    """
    return tuple(row.name for row in activities if key in row.gains and row.gains[key] > 0)


def shortage_hint(activities, key: str) -> str:
    sources = resource_sources(activities, key)
    if not sources:
        return f"Источник {GENITIVE.get(key, key)} ещё не открыт."
    return f"Источник {GENITIVE.get(key, key)}: {', '.join(sources[:3])}."


def glyph(key: str) -> str:
    return GLYPHS.get(key, "")
