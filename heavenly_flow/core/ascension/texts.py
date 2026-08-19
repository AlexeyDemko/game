"""Game text that belongs to a situation rather than to a definition.

A definition carries its own name and description. What is left over is the
prose the game says *about* a moment — and the most important such moment is
death, which until now had one sentence for every possible life.

Nothing here is a logical key: the engine picks by state, never by string.
"""

from __future__ import annotations

# Death read through the realm the life actually reached. Six lives, six ways
# for the thread to break — a beggar and a Nascent Soul should not be seen off
# by the same sentence.
DEATH_BY_REALM = {
    0: "Смертное тело износилось, так и не начав. Никто в деревне не заметил разницы.",
    1: "Собранная Ци рассеялась вместе с последним вдохом — держать её стало нечем.",
    2: "Основание выдержало. Плоть, на которой оно стояло, — нет.",
    3: "Ядро гасло медленнее, чем останавливалось сердце, и всё же погасло первым.",
    4: "Тело истончилось и отпустило душу. Она ушла целой — впервые за все жизни.",
}

# Some doctrines kill differently, и это их обещанная цена, а не случайность.
DEATH_BY_DOCTRINE = {
    "adamant_ghost": "Голод не насытился. Он просто больше не нашёл, чем питаться, и забрал носителя.",
    "jade_thunder": "Гроза, которую вели по меридианам, в последний раз пошла своим путём.",
    "mirror_lamp": "Тело кончилось, а имена остались звучать. Кто-то в темноте продолжает их читать.",
    "adamant_blood": "Печь прогорела насквозь. Крови в ней больше не было.",
}

DEATH_BY_TECHNIQUE = {
    "reed_meridian": "Полый стебель поёт и без него. Больше на этой технике не унести никого.",
    "empty_pill": "Пустота, которую он очищал столько лет, наконец очистила его.",
}

# Умереть рано — отдельная история, и она не про царство.
DEATH_YOUNG = "Жизнь оборвалась слишком рано, чтобы о ней говорили в прошедшем времени."


def death_cause(realm_index: int, cell_id: str = "", technique_id: str = "",
                age: float = 0.0, lifespan: float = 0.0) -> str:
    if lifespan and age < lifespan * 0.55:
        return DEATH_YOUNG
    if technique_id in DEATH_BY_TECHNIQUE:
        return DEATH_BY_TECHNIQUE[technique_id]
    if cell_id in DEATH_BY_DOCTRINE:
        return DEATH_BY_DOCTRINE[cell_id]
    return DEATH_BY_REALM.get(int(realm_index), DEATH_BY_REALM[0])
