"""Раскадровка: позы, ключевые кадры и длительности.

Это данные, а не рисование. Их читают оба показа — страница в браузере и окно
на QML, — поэтому бой в них выглядит одинаково, и правка позы правит оба сразу.

Скелет: таз → грудь → голова, две руки, две ноги. Углы в градусах. Ноль — «вниз»
для конечностей и «вверх» для корпуса. Передняя рука та, что ближе к противнику.
"""

from __future__ import annotations

# Полоса боя: где земля, какого роста боец, насколько длинен шаг вперёд.
GEOMETRY = {
    "scale": 1.55,          # рост бойца на полосе
    "leg": 52,              # от таза до пятки в местных единицах
    "reach": 3.2,           # во сколько раз шаг вперёд длиннее, чем в позе
    "groundFromBottom": 52,
    "leftAt": 0.34,         # доли ширины полосы
    "rightAt": 0.66,
}

IDLE = {"lean": 5, "head": -2, "shF": 26, "elF": 34, "shB": -18, "elB": 38,
        "hipF": 17, "knF": 8, "hipB": -21, "knB": 13, "slide": 0, "crouch": 0}


def _pose(**over) -> dict:
    row = dict(IDLE)
    row.update(over)
    return row


POSES = {
    "idle": _pose(),
    "breathe": _pose(lean=7, head=0, shF=22, elF=40, shB=-14, elB=44, crouch=2),
    "windup": _pose(lean=-13, head=6, shF=-34, elF=104, shB=44, elB=26,
                    hipF=-6, knF=16, hipB=16, knB=8, slide=-7),
    "palm": _pose(lean=19, head=3, shF=94, elF=4, shB=-46, elB=34,
                  hipF=26, knF=8, hipB=-24, knB=18, slide=12),
    "root": _pose(lean=2, head=0, shF=62, elF=78, shB=-62, elB=78,
                  hipF=30, knF=34, hipB=-30, knB=34, crouch=13),
    "lock": _pose(lean=26, head=8, shF=84, elF=40, shB=70, elB=46,
                  hipF=22, knF=26, hipB=-20, knB=26, slide=9, crouch=6),
    "fall": _pose(lean=12, head=10, shF=168, elF=-8, shB=156, elB=-6,
                  hipF=16, knF=30, hipB=-18, knB=30, crouch=-12),
    "fallHit": _pose(lean=34, head=2, shF=40, elF=6, shB=28, elB=8,
                     hipF=34, knF=40, hipB=-30, knB=40, crouch=20, slide=8),
    "needle": _pose(lean=9, head=0, shF=88, elF=2, shB=-36, elB=52,
                    hipF=14, knF=10, hipB=-14, knB=14, slide=6),
    "barrier": _pose(lean=0, head=0, shF=96, elF=34, shB=84, elB=40,
                     hipF=16, knF=20, hipB=-16, knB=22, crouch=5),
    "wind": _pose(lean=12, head=0, shF=106, elF=-12, shB=52, elB=66,
                  hipF=22, knF=10, hipB=-20, knB=16, slide=9),
    "gate": _pose(lean=3, head=-6, shF=90, elF=0, shB=90, elB=0,
                  hipF=18, knF=16, hipB=-18, knB=16, crouch=-4),
    "claw": _pose(lean=21, head=5, shF=76, elF=44, shB=-40, elB=30,
                  hipF=30, knF=12, hipB=-26, knB=20, slide=13),
    "dash": _pose(lean=30, head=8, shF=58, elF=60, shB=-66, elB=22,
                  hipF=44, knF=8, hipB=-40, knB=24, slide=22, crouch=6),
    "lash": _pose(lean=16, head=2, shF=132, elF=-34, shB=-30, elB=40,
                  hipF=24, knF=12, hipB=-22, knB=18, slide=10),
    "verdict": _pose(lean=27, head=6, shF=148, elF=-30, shB=120, elB=-18,
                     hipF=38, knF=10, hipB=-34, knB=22, slide=17),
    "rest": _pose(lean=13, head=8, shF=34, elF=62, shB=-24, elB=58,
                  hipF=4, knF=22, hipB=-14, knB=24, slide=-9, crouch=8),
    "hurt": _pose(lean=-16, head=-12, shF=-8, elF=62, shB=-34, elB=58,
                  hipF=-8, knF=22, hipB=12, knB=18, slide=-8, crouch=5),
    "down": _pose(lean=74, head=26, shF=30, elF=20, shB=10, elB=24,
                  hipF=66, knF=62, hipB=54, knB=66, crouch=40, slide=-6),
}

# Ключевые кадры приёма: доля времени → поза. Замах, касание, возврат.
MOVE_FRAMES = {
    "block": [[0, "idle"], [.3, "barrier"], [1, "barrier"]],
    "dodge": [[0, "idle"], [.4, "hurt"], [1, "idle"]],
    "palm":    [[0, "windup"], [.42, "windup"], [.56, "palm"], [1, "idle"]],
    "root":    [[0, "idle"], [.3, "root"], [1, "root"]],
    "lock":    [[0, "windup"], [.4, "lock"], [.85, "lock"], [1, "idle"]],
    "fall":    [[0, "windup"], [.3, "fall"], [.62, "fall"], [.72, "fallHit"], [1, "idle"]],
    "needle":  [[0, "idle"], [.36, "windup"], [.48, "needle"], [1, "idle"]],
    "barrier": [[0, "idle"], [.28, "barrier"], [1, "barrier"]],
    "wind":    [[0, "windup"], [.24, "wind"], [.8, "wind"], [1, "idle"]],
    "gate":    [[0, "idle"], [.42, "gate"], [.72, "gate"], [1, "idle"]],
    "claw":    [[0, "windup"], [.38, "claw"], [1, "idle"]],
    "dash":    [[0, "windup"], [.26, "dash"], [.62, "dash"], [1, "idle"]],
    "lash":    [[0, "windup"], [.3, "lash"], [.8, "lash"], [1, "idle"]],
    "verdict": [[0, "windup"], [.44, "windup"], [.58, "verdict"], [1, "idle"]],
    "rest":    [[0, "idle"], [.3, "rest"], [.8, "rest"], [1, "breathe"]],
    "strike":  [[0, "windup"], [.45, "windup"], [.58, "palm"], [1, "idle"]],
}

# Сколько держится каждое событие журнала. Подобрано так, чтобы успевало
# прочитаться имя приёма, а не так, чтобы было быстро.
DURATION = {
    "enter": 0, "move_start": 360, "hit": 210, "guard": 220, "guard_break": 210,
    "heal": 210, "breath": 220, "recoil": 210, "resource": 160, "burn": 210,
    "stunned": 340, "shrug": 220, "winded": 260, "down": 620, "finish": 1100,
    "exchange_end": 80,
    "move_end": 100, "defense_ready": 120, "block": 300, "dodge": 320,
    "defense_break": 150, "interrupted": 160, "counter_start": 620,
}
DEFAULT_DURATION = 210
PROJECTILE_CAST_MS = 520
PROJECTILE_MOVES = frozenset({"jade_needle", "iron_palm"})
FORMATION_MOVES = frozenset({"triple_fist", "sword_fan"})
FORMATION_CAST_MS = 780
FORMATION_HIT_MS = 260
# Presentation timing only: these values never enter the combat calculation.
TECHNIQUE_VISUALS = {
    "iron_palm": "fist", "stone_root": "shield", "bone_lock": "binding",
    "mountain_fall": "mountain", "jade_needle": "sword", "still_barrier": "shield",
    "five_step_wind": "lightning", "empty_gate": "gate", "red_claw": "claw",
    "boiling_step": "blood_dash", "blood_lash": "blood_lash", "crimson_verdict": "verdict",
    "triple_fist": "triple_fist", "sword_fan": "sword_fan", "spirit_bell": "bell",
}
MARTIAL_CAST_MS = {"binding": 520, "mountain": 720, "gate": 680,
                   "claw": 420, "blood_dash": 460, "blood_lash": 580, "verdict": 760}
VFX_PREVIEWS = (
    {"kind": "sword", "name": "Меч"},
    {"kind": "fist", "name": "Кулак"},
    {"kind": "lightning", "name": "Молния"},
    {"kind": "shield", "name": "Щит +14"},
    {"kind": "triple_fist", "name": "Три кулака"},
    {"kind": "sword_fan", "name": "Веер мечей"},
    {"kind": "bell", "name": "Духовный колокол"},
    {"kind": "binding", "name": "Костяной захват"},
    {"kind": "mountain", "name": "Обвал"},
    {"kind": "gate", "name": "Пустые врата"},
    {"kind": "claw", "name": "Красный коготь"},
    {"kind": "blood_dash", "name": "Кипящий шаг"},
    {"kind": "blood_lash", "name": "Кровавый хлыст"},
    {"kind": "verdict", "name": "Багровый приговор"},
)
MOVE_SPAN = 520          # сколько длится сама анимация приёма
HURT_SPAN = 250          # отдача от попадания

# Средний тон ветки должен читаться и на бумажном фоне, и на тёмном силуэте.
# Светлые блики конкретной техники рисуются отдельно поверх этого цвета.
SCHOOL_TINT = {"body": "#a8732e", "qi": "#2f8f86", "blood": "#a43b3d"}

# Внешность отделена от школы и от анимации. Любая голова, одежда и ноги
# садятся на один скелет, поэтому новый облик не требует нового листа приёмов.
APPEARANCE_PARTS = {
    "heads": (
        {"id": "topknot", "name": "Узел"},
        {"id": "shaved", "name": "Бритая"},
        {"id": "loose", "name": "Распущенные"},
    ),
    "torsos": (
        {"id": "wanderer", "name": "Роба"},
        {"id": "monk", "name": "Куртка"},
        {"id": "adept", "name": "Одеяние"},
    ),
    "legs": (
        {"id": "wrapped", "name": "Обмотки"},
        {"id": "wide", "name": "Шаровары"},
        {"id": "boots", "name": "Сапоги"},
    ),
}

OPPONENT_APPEARANCES = (
    {"id": "shadow", "name": "Тень"},
    {"id": "beast", "name": "Зверь"},
    {"id": "fighter", "name": "Боец"},
    {"id": "stranger", "name": "Странник"},
)

BACKGROUNDS = (
    {"id": "courtyard", "name": "Двор", "file": "mountain_courtyard_v1.png", "dark": False},
    {"id": "gorge", "name": "Ущелье", "file": "moon_gorge_v1.png", "dark": True},
    {"id": "paper", "name": "Бумага", "file": "", "dark": False},
    {"id": "bamboo", "name": "Бамбук", "file": "bamboo_road_v1.png", "dark": True},
    {"id": "temple", "name": "Храм", "file": "abandoned_temple_v1.png", "dark": True},
)

# Цвета полосы: бумага, тушь, земля.
COLOURS = {
    "paperTop": "#f7f2e8", "paperBottom": "#e9e0cf", "ground": "#c6b99f",
    "ink": "#221f1b", "inkBack": "#514a41", "label": "#6b6154",
}


def duration_of(kind: str, move_id: str = "") -> int:
    visual = TECHNIQUE_VISUALS.get(move_id, "")
    if kind == "move_start" and visual in MARTIAL_CAST_MS:
        return MARTIAL_CAST_MS[visual]
    if move_id in FORMATION_MOVES:
        if kind == "move_start":
            return FORMATION_CAST_MS
        if kind in {"hit", "block", "dodge"}:
            return FORMATION_HIT_MS
    if kind == "move_start" and move_id in PROJECTILE_MOVES:
        return PROJECTILE_CAST_MS
    return max(60, DURATION.get(kind, DEFAULT_DURATION))


def as_dict() -> dict:
    """Всё, что нужно показу, одним куском — и странице, и окну."""
    return {
        "geometry": GEOMETRY, "idle": IDLE, "poses": POSES,
        "frames": MOVE_FRAMES, "duration": DURATION,
        "defaultDuration": DEFAULT_DURATION, "moveSpan": MOVE_SPAN,
        "hurtSpan": HURT_SPAN, "tint": SCHOOL_TINT, "colours": COLOURS,
        "appearance": APPEARANCE_PARTS,
        "opponents": list(OPPONENT_APPEARANCES),
        "projectileCastMs": PROJECTILE_CAST_MS,
        "projectileMoves": sorted(PROJECTILE_MOVES),
        "formationMoves": sorted(FORMATION_MOVES),
        "formationCastMs": FORMATION_CAST_MS, "formationHitMs": FORMATION_HIT_MS,
        "vfxPreviews": list(VFX_PREVIEWS),
        "techniqueVisuals": dict(TECHNIQUE_VISUALS), "martialCastMs": dict(MARTIAL_CAST_MS),
        "backgrounds": list(BACKGROUNDS),
    }
