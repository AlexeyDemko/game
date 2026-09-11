"""Справочник: что герой узнал и откуда.

Записи не хранятся второй копией мира — они выводятся из состояния каждый раз.
Хранится ровно одно: какие записи игрок уже читал. Поэтому справочник не может
разойтись с истиной и не может показать то, чего герой не находил.

Каждая запись отвечает на три вопроса: что известно, откуда это известно и
насколько этому можно верить. Это и есть детективная часть: слух, сузивший
область, и проверенное место лежат рядом, но помечены по-разному.
"""

from __future__ import annotations

from core.mecultivate import combat as combat_adapter
from core.mecultivate import prototype_content as content
from core.mecultivate import definitions

SECTION_TITLES: tuple[tuple[str, str], ...] = (
    ("flaw", "ИЗЪЯН"),
    ("vessel", "ОСНОВАНИЯ"),
    ("technique", "ТЕХНИКИ"),
    ("combat", "БОЙ"),
    ("faction", "ГРУППЫ"),
    ("place", "МЕСТА"),
    ("rumor", "СЛУХИ"),
    ("trace", "СЛЕДЫ"),
    ("stage", "СТУПЕНИ"),
)

# Насколько знанию можно верить. Пустая строка — проверено собственным опытом.
TRUST_SELF = ""
TRUST_HEARSAY = "со слов"
TRUST_STALE = "устарело"


def _entry(entry_id, section, title, lines, source, trust=TRUST_SELF, note=""):
    return {
        "id": entry_id,
        "section": section,
        "title": title,
        "lines": [row for row in lines if row],
        "source": source,
        "trust": trust,
        "note": note,
    }


def _flaw_entries(state) -> list[dict]:
    definition = definitions.flaw(state.build.flaw_id)
    if definition is None:
        return []
    lines = [f"Ограничение: {definition.closed_path}",
             f"Постоянная проблема: {definition.standing_problem}"]
    if state.flaw_understood:
        lines.append("Подтверждено личной практикой.")
    # Ответы не перечисляются наперёд: показывается только то, что уже найдено.
    for answer in definition.answers:
        if answer.kind == "vessel" and answer.ref_id in state.build.found_vessels:
            vessel = definitions.vessel(answer.ref_id)
            lines.append(f"Известный ответ — {vessel.name.lower()}: {answer.summary}")
    return [_entry(f"flaw:{definition.definition_id}", "flaw", definition.name,
                   lines, "наблюдение за собственным телом")]


def _vessel_entries(state) -> list[dict]:
    rows = []
    for vessel_id in state.build.found_vessels:
        definition = definitions.vessel(vessel_id)
        if definition is None:
            continue
        chosen = state.build.vessel_id == vessel_id
        rows.append(_entry(
            f"vessel:{vessel_id}", "vessel", definition.name,
            [f"Производство: {definition.production}",
             f"Преимущество: {definition.strength}",
             f"Ограничение: {definition.price}"],
            "наблюдение в мире",
            note="текущее основание" if chosen else "",
        ))
    return rows


def _technique_entries(state) -> list[dict]:
    rows = []
    for technique_id in state.build.technique_ids:
        definition = definitions.technique(technique_id)
        if definition is None:
            continue
        flawed = technique_id in state.build.flawed_techniques
        rows.append(_entry(
            f"technique:{technique_id}", "technique", definition.name,
            [f"Правило: {definition.rule}", f"Ограничение: {definition.price}"],
            "самостоятельный вывод" if flawed else "изученная техника",
            note="несовершенный вывод: правило не действует" if flawed else "",
        ))
    return rows


def _combat_source(state) -> str:
    """Откуда герой знает боевые правила. Раньше боя — только по обучению."""
    return "бой" if state.combat_record else "боевая подготовка"


def _combat_rows(state) -> list[dict]:
    """Боевые карточки уже изученных приёмов.

    Источник данных один — `combat.preparation_view`. Второй расчёт цены и
    отката в справочнике разошёлся бы с подготовкой в первый же день, а
    игрок читал бы два разных числа об одном приёме.
    """
    if not state.build.technique_ids:
        return []
    rows = combat_adapter.preparation_view(state.build)["techniques"]
    return [row for row in rows if row.get("effect")]


def _cost_line(row: dict) -> str:
    """Цена без повторов.

    Подготовка перечисляет лимит применений всегда — там это столбец. В
    справочнике «без лимита применений» не сообщает ничего, а «до 3 раз за
    бой» уже сказано строкой результата.
    """
    parts = [part for part in row["cost"].split(" · ")
             if part != "без лимита применений"]
    if len(parts) > 1 and "раз за бой" in row["effect"]:
        parts = [part for part in parts if "раз за бой" not in part]
    line = " · ".join(parts)
    return line[:1].upper() + line[1:] if line else ""


def _condition_matters(state, technique_id: str) -> bool:
    """Условие пишется только там, где оно и правда ворота.

    У половины приёмов авторское условие пересказывает цену: «доступен, пока
    хватает дыхания» ниже строки «10 дыхания» не сообщает нового факта.
    """
    if technique_id in _AUTHORED_CONDITIONS:
        return True
    form = state.build.combat_form(technique_id)
    if form is None:
        return False
    return bool(form.needs_resource or form.needs_hp_below
                or form.needs_target_hp_below or form.max_uses == 1)


def _combat_entries(state) -> list[dict]:
    rows = _combat_rows(state)
    if not rows and not state.combat_record:
        return []

    source = _combat_source(state)
    entries = []

    basics = ["Тело — сколько ты выдержишь; на нуле бой кончен.",
              "Дыхание тратится на каждый приём и понемногу возвращается за обмен.",
              "Защита гасит часть попадания и расходуется на входящих ударах."]
    loop = state.build.loop
    if loop is not None and state.build.vessel_id:
        basics.append(f"Ресурс основания — {loop.resource_name.lower()}: "
                      f"на нём работают приёмы твоего Пути.")
    entries.append(_entry("combat:basics", "combat", "Что решает бой",
                          basics, source))

    if rows:
        prepared = combat_adapter.preparation_view(state.build)
        fallback = prepared["fallback"]
        entries.append(_entry(
            "combat:order", "combat", "Порядок связки",
            [prepared["orderRule"],
             "Приём на откате пропускается и ждёт назначенное число обменов.",
             f"Когда недоступен ни один выбранный приём, идёт {fallback['name'].lower()}."],
            source))

    known = {row["id"] for row in rows}
    if known & {"block", "dodge"}:
        entries.append(_entry(
            "combat:defense", "combat", "Блок и уворот",
            ["Блок ослабляет два ближайших попадания, уворот отменяет одно.",
             "Оба занимают место в связке и держатся два обмена.",
             "Против неизбежных попаданий уворот не работает."],
            source))

    for row in rows:
        lines = [row["effect"], _cost_line(row)]
        if _condition_matters(state, row["id"]):
            lines.append(row["condition"])
        lines.append(f"Освоение: {row['masteryName'].lower()}.")
        upgrades = row.get("chosenUpgrades") or []
        if upgrades:
            lines.append("Выбрано: "
                         + ", ".join(name.lower() for name in upgrades) + ".")
        entries.append(_entry(f"combat:move:{row['id']}", "combat", row["name"],
                              lines, source))
    return entries


def _faction_entries(state) -> list[dict]:
    """Группы, с которыми герой имел дело. Незнакомые сюда не попадают."""
    rows = []
    for view in state.factions.known_views():
        lines = [f"{row['title']}: {row['text']}" for row in view["facts"]]
        lines.append(f"Текущее отношение: {view['stance']}.")
        if view["lastCause"]:
            # Игрок должен видеть причину там же, где видит отношение, а не в
            # служебном поле, которое панель не показывает.
            lines.append(f"Последняя причина изменения: {view['lastCause']}")
        rows.append(_entry(
            f"faction:{view['id']}", "faction", view["name"], lines,
            "личное взаимодействие с группой",
        ))
    return rows


def _place_entries(state) -> list[dict]:
    rows = []
    for place in state.known_place_views():
        note = ""
        trust = TRUST_SELF
        if place["state"] == "changed":
            note, trust = "состояние места изменилось", TRUST_STALE
        elif place["state"] == "resolved":
            note = "возможность использована"
        rows.append(_entry(
            f"place:{place['id']}", "place", place["name"], [place["note"]],
            "известно с детства" if place["kind"] == "known" else "личное обнаружение",
            trust=trust, note=note,
        ))
    return rows


def _rumor_entries(state) -> list[dict]:
    rows = []
    for rumor in state.rumor_views():
        note = ("район поиска уточнён следами" if rumor["narrowed"]
                else "известен только примерный район")
        trust = TRUST_STALE if rumor["state"] == "changed" else TRUST_HEARSAY
        rows.append(_entry(
            f"rumor:{rumor['id']}", "rumor", rumor["title"], [rumor["text"]],
            rumor["source"], trust=trust, note=note,
        ))
    return rows


def _trace_entries(state) -> list[dict]:
    rows = []
    for clue in content.CLUES:
        if clue.definition_id not in state.found_clues:
            continue
        rows.append(_entry(
            f"trace:{clue.definition_id}", "trace", "След", [clue.text],
            "личное наблюдение в пути",
            note="район поиска уточнён",
        ))
    return rows


def _stage_entries(state) -> list[dict]:
    rows = []
    for record in state.breakthrough.history:
        if record.get("result") != "passed":
            continue
        index = record.get("stage", 0)
        definition = definitions.stage_by_index(index)
        if definition is None:
            continue
        rows.append(_entry(
            f"stage:{index}", "stage", definition.name,
            [definition.question], f"пройдена на {record.get('day', 0)}-й день",
        ))
    return rows


# Три техники мира несут авторское условие, которое механика не выражает
# числом: запас в даньтяне, заживший рубец и разожжённый жар.
_AUTHORED_CONDITIONS = frozenset({"thread_of_qi", "iron_stance", "red_rush"})

_BUILDERS = (_flaw_entries, _vessel_entries, _technique_entries,
             _combat_entries, _faction_entries, _place_entries, _rumor_entries,
             _trace_entries, _stage_entries)


def entries(state) -> list[dict]:
    """Все записи справочника в порядке разделов."""
    rows = []
    for builder in _BUILDERS:
        rows.extend(builder(state))
    for row in rows:
        row["fresh"] = row["id"] not in state.codex_seen
    return rows


def fresh_count(state) -> int:
    return sum(1 for row in entries(state) if row["fresh"])


def view(state) -> dict:
    """Разделы с записями. Пустой раздел не показывается вовсе."""
    rows = entries(state)
    sections = []
    for section_id, title in SECTION_TITLES:
        found = [row for row in rows if row["section"] == section_id]
        if not found:
            continue
        sections.append({
            "id": section_id,
            "title": title,
            "fresh": sum(1 for row in found if row["fresh"]),
            "entries": found,
        })
    return {"sections": sections, "fresh": sum(1 for row in rows if row["fresh"]),
            "total": len(rows)}


def mark_read(state) -> int:
    """Открытый справочник перестаёт быть новым. Возвращает, сколько погасло."""
    unread = [row["id"] for row in entries(state) if row["fresh"]]
    state.codex_seen.update(unread)
    return len(unread)
