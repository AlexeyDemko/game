"""What the scene should look like for the current life.

The model decides *what* is shown; QML decides *how*. Keeping the keys here
means new art can be added by dropping files into ``ui/assets/ascension`` — the
resolver already looks for them and falls back to the shipped portraits.

Ageing is expressed twice on purpose:

* ``stage`` is discrete and swaps the portrait file with a slow cross-fade;
* ``tone`` is continuous and drives desaturation, sepia and vignette every tick.

Together the hero visibly grows old without the player ever catching a jump.
"""

from __future__ import annotations

from core.ascension.paths import PATHS, REALM_KEYS, REALMS
from core.ascension.techniques import CELL_COLUMN

# Fraction of the mortal span at which the portrait changes. Because the
# fraction is measured against the *current* lifespan, a cultivator who extended
# his years also ages more slowly on screen — immortality without a tooltip.
AGE_STAGES = (
    ("young", .18, "юность"),
    ("mature", .42, "зрелость"),
    ("late", .66, "поздние годы"),
    ("old", .88, "старость"),
    ("ancient", 1.01, "ветхость"),
)

LEGACY_PORTRAITS = "companion/"
PORTRAIT_ROOT = "ascension/portraits/"


def life_fraction(age: float, lifespan: float, starting_age: float) -> float:
    span = max(1.0, lifespan - starting_age)
    return max(0.0, min(1.0, (age - starting_age) / span))


def age_stage(fraction: float) -> str:
    for key, limit, _ in AGE_STAGES:
        if fraction < limit:
            return key
    return AGE_STAGES[-1][0]


def age_stage_title(stage: str) -> str:
    return next((title for key, _, title in AGE_STAGES if key == stage), "")


def age_tone(fraction: float) -> float:
    """0 at birth, 1 at the very end; eased so the middle years drift slowly."""
    return round(min(1.0, max(0.0, fraction ** 1.35)), 4)


def portrait_candidates(path_id: str, realm_index: int, stage: str) -> tuple[str, ...]:
    """Ordered list of image paths relative to ``ui/assets``.

    QML walks the list and keeps the first file that actually loads, so a
    partially filled art folder degrades gracefully instead of showing a hole.
    """
    realm_key = REALM_KEYS[max(0, min(len(REALM_KEYS) - 1, realm_index))]
    candidates: list[str] = []
    if path_id:
        candidates.append(f"{PORTRAIT_ROOT}{path_id}/{realm_key}_{stage}.png")
        candidates.append(f"{PORTRAIT_ROOT}{path_id}/{realm_key}.png")
    candidates.append(f"{PORTRAIT_ROOT}{realm_key}/{stage}.png")
    candidates.append(f"{PORTRAIT_ROOT}{realm_key}.png")
    candidates.append(f"{PORTRAIT_ROOT}mortal/{stage}.png")
    candidates.append(LEGACY_PORTRAITS + REALMS[max(0, min(len(REALMS) - 1, realm_index))][1])
    # Deduplicate while preserving order.
    seen: set[str] = set()
    return tuple(row for row in candidates if not (row in seen or seen.add(row)))


# Форму печати задаёт путь, а ремесло — всё остальное: чем обведена, чем горит и
# как дышит. Иначе Кровавая печь и Пять кругов Нефрита — одна и та же картинка,
# хотя это два разных обещания игроку.
#
# * mark — что дорисовано поверх базовой формы;
# * tint — во что уводится цвет печати;
# * aura — во что уводится второе пятно ауры;
# * breath — множитель периода: алхимия дышит чаще, Инь медленнее;
# * drift — множитель скорости вращения.
CRAFT_MARKS = {
    "pure": {"mark": "", "tint": "", "aura": "", "breath": 1.0, "drift": 1.0},
    "alchemy": {"mark": "embers", "tint": "#c07a3a", "aura": "#b9793f", "breath": .72, "drift": 1.15},
    "scripts": {"mark": "glyphs", "tint": "#8d7bb0", "aura": "#7d6a8f", "breath": 1.0, "drift": .85},
    "yin": {"mark": "broken", "tint": "#7e8b93", "aura": "#6f7a80", "breath": 1.45, "drift": .6},
}


def craft_mark(cell_id: str) -> dict:
    return CRAFT_MARKS.get(CELL_COLUMN.get(cell_id, "pure"), CRAFT_MARKS["pure"])


def blend(base: str, target: str, amount: float) -> str:
    """Смешать два цвета: ремесло уводит оттенок пути, а не заменяет его."""
    if not target:
        return base
    def parts(value: str) -> tuple[int, int, int]:
        value = value.lstrip("#")
        return tuple(int(value[i:i + 2], 16) for i in (0, 2, 4))
    left, right = parts(base), parts(target)
    mixed = tuple(int(round(l + (r - l) * amount)) for l, r in zip(left, right))
    return "#" + "".join(f"{value:02x}" for value in mixed)


def aura_colors(path_id: str, realm_index: int) -> tuple[str, str]:
    path = PATHS.get(path_id)
    if path:
        return tuple(path["aura"])
    return (REALMS[max(0, min(len(REALMS) - 1, realm_index))][2], "#c6bda6")


def core_sigil(path_id: str, realm_index: int) -> str:
    """Which procedural sigil to draw under the portrait, if any."""
    if realm_index < 3 or not path_id:
        return ""
    return PATHS.get(path_id, {}).get("sigil", "")


def scene(path_id: str, realm_index: int, age: float, lifespan: float, starting_age: float, dead: bool,
          cell_id: str = "") -> dict:
    fraction = life_fraction(age, lifespan, starting_age)
    stage = age_stage(fraction)
    primary, secondary = aura_colors(path_id, realm_index)
    craft = craft_mark(cell_id)
    # Учение читается в картинке с самого Основания, когда клетка закрепилась,
    # а не только с Ядра, когда появляется печать.
    if cell_id:
        secondary = blend(secondary, craft["aura"], .55)
    return {
        "craftMark": craft["mark"],
        "sigilTone": blend(primary, craft["tint"], .34) if cell_id else primary,
        "auraBreath": craft["breath"],
        "auraDrift": craft["drift"],
        "portraitCandidates": list(portrait_candidates(path_id, realm_index, stage)),
        "ageStage": stage,
        "ageStageTitle": age_stage_title(stage),
        "ageTone": age_tone(fraction),
        "auraPrimary": primary,
        "auraSecondary": secondary,
        "coreSigil": core_sigil(path_id, realm_index),
        "monochrome": bool(dead),
        "realmKey": REALM_KEYS[max(0, min(len(REALM_KEYS) - 1, realm_index))],
    }
