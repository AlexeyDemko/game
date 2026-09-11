"""Headless content report for the MeCultivate build core.

    python -m tools.mecultivate_content_report

Prints the validator verdict, the first-hour local mastery chains, the first B5
actor pool, the full flaw × vessel matrix with the real reason for every refusal,
and the principle table. It needs neither Qt nor a save, so
it is the cheapest way to see whether the 3×6×3 core is still coherent after a
content edit.  Exit code 1 means the content set is not usable.
"""

from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from core.mecultivate import activities as activity_schema  # noqa: E402
from core.mecultivate import definitions  # noqa: E402
from core.mecultivate import prototype_content as prototype  # noqa: E402
from core.mecultivate import crafting
from core.mecultivate import economy
from core.mecultivate import encounters  # noqa: E402
from core.mecultivate import factions  # noqa: E402
from core.mecultivate import situations  # noqa: E402
from core.mecultivate.cultivation import BuildRuntime, REASON_TEXT  # noqa: E402
from core.mecultivate.validation import validate_definitions  # noqa: E402
from tools import mecultivate_text_report  # noqa: E402

MARK = {True: "да", False: "нет"}


def _validate_activity_progression() -> list[str]:
    problems = []
    mastery_ids = {row.definition_id for row in prototype.ACTIVITY_MASTERIES}
    if len(mastery_ids) != len(prototype.ACTIVITY_MASTERIES):
        problems.append("activity mastery ids are not unique")
    activity_ids = {row.definition_id for row in prototype.ACTIVITIES}
    if len(activity_ids) != len(prototype.ACTIVITIES):
        problems.append("activity ids are not unique")
    for activity in prototype.ACTIVITIES:
        if activity.mastery_id and activity.mastery_id not in mastery_ids:
            problems.append(
                f"{activity.definition_id}: unknown mastery {activity.mastery_id}")
        if activity.mastery_id and activity.mastery_xp <= 0:
            problems.append(f"{activity.definition_id}: mastery activity gives no xp")
        fractions = [row.fraction for row in activity.milestones]
        if fractions != sorted(fractions) or any(not 0 < row < 1 for row in fractions):
            problems.append(f"{activity.definition_id}: invalid milestone order")
    # План занятия обязан описывать то же занятие, а не второе поведение рядом.
    # Старые таблицы передаются нарочно: если выход объявлен планом и остался в
    # таблице, у него два владельца, и он начислялся бы дважды.
    problems.extend(activity_schema.validate(
        prototype.ACTIVITIES, prototype.ACTIVITY_MASTERIES, prototype.RUMORS,
        side_tables={
            activity_schema.GAIN_INSIGHT: prototype.ACTIVITY_INSIGHT_REWARD,
            activity_schema.GAIN_JOURNEY: prototype.ACTIVITY_JOURNEY_XP_REWARD,
            activity_schema.GAIN_SUPPLIES: prototype.ACTIVITY_SUPPLY_REWARD,
            activity_schema.GAIN_RUMOR: prototype.ACTIVITY_RUMOR_GRANTS,
        },
        allowed_vessels=prototype.ACTIVITY_ALLOWED_VESSELS))
    return problems


def _validate_situations() -> list[str]:
    """Контент ситуаций годен, если ни одна не молчит и ни одна не безысходна."""
    problems = []
    seen = set()
    seen_choices = set()
    for definition in situations.SITUATIONS:
        row = definition.definition_id
        if row in seen:
            problems.append(f"situation id {row} is not unique")
        seen.add(row)
        # Форма решает, сколько исходов имеет смысл. Настоящий выбор без
        # второго исхода — не выбор, а запись с паузой; запись с двумя
        # исходами — выбор, который никто не показал игроку.
        if definition.form == situations.FORM_CHOICE:
            if not 2 <= len(definition.choices) <= 3:
                problems.append(f"{row}: situation needs two or three choices")
            if sum(choice.fallback for choice in definition.choices) != 1:
                problems.append(f"{row}: exactly one default outcome is required")
        elif definition.form == situations.FORM_RECORD:
            if len(definition.choices) != 1:
                problems.append(f"{row}: a record has exactly one outcome")
            if not all(choice.fallback for choice in definition.choices):
                problems.append(f"{row}: a record outcome is what the world does")
            if any(choice.days for choice in definition.choices):
                problems.append(f"{row}: a record must not spend days")
            if any(choice.ends_activity for choice in definition.choices):
                problems.append(f"{row}: a record must not end the occupation")
        elif definition.form == situations.FORM_OPPORTUNITY:
            if len(definition.choices) != 1:
                problems.append(f"{row}: an opportunity offers exactly one deal")
            if definition.offer_days <= 0:
                problems.append(f"{row}: an opportunity must stay open for days")
            if any(choice.ends_activity for choice in definition.choices):
                problems.append(f"{row}: an opportunity must not end the occupation")
        else:
            problems.append(f"{row}: unknown delivery form {definition.form}")
        if definition.cooldown_days <= 0 or definition.max_occurrences <= 0:
            problems.append(f"{row}: repetition budget is not bounded")
        for name in definition.requires + definition.forbids:
            if name not in situations.FACTS:
                problems.append(f"{row}: unknown eligibility fact {name}")
        for choice in definition.choices:
            if choice.choice_id in seen_choices:
                problems.append(f"situation choice id {choice.choice_id} is not unique")
            seen_choices.add(choice.choice_id)
            if not choice.hint:
                problems.append(f"{row}/{choice.choice_id}: price is not written on the button")
            if not choice.note:
                problems.append(f"{row}/{choice.choice_id}: outcome leaves no record")
    contexts = {definition.context for definition in situations.SITUATIONS}
    for required in (situations.CONTEXT_ROAD, situations.CONTEXT_LOCAL,
                     situations.CONTEXT_PEOPLE, situations.CONTEXT_BODY,
                     situations.CONTEXT_TECHNIQUE, situations.CONTEXT_CULTIVATION,
                     situations.CONTEXT_EXPLORE):
        if required not in contexts:
            problems.append(f"no situation in context {required}")
    # Дорога — только один из шести контекстов. Если она займёт больше
    # четверти набора, «жизнь во время занятий» снова станет дорожной.
    road = sum(1 for row in situations.SITUATIONS
               if row.context == situations.CONTEXT_ROAD)
    if road * 4 > len(situations.SITUATIONS):
        problems.append(
            f"road holds {road} of {len(situations.SITUATIONS)} situations: "
            "more than a quarter")
    # Тексты сухие и конечные: длинную притчу игрок не прочитает во время
    # занятия, а слишком короткая ничего не сообщает. Здесь стоит общий потолок
    # каталога; более строгий бюджет пакета IR4 (20–50 слов) проверяет тест
    # этого пакета, где перечислены сами события.
    for definition in situations.SITUATIONS:
        words = len(definition.text.split())
        if not 12 <= words <= 50:
            problems.append(f"{definition.definition_id}: text is {words} words, "
                            "the budget is 12 to 50")
    return problems


def _validate_factions() -> list[str]:
    """Группа годится, если она стоит на существующем мире и что-то меняет."""
    problems = []
    place_ids = {row.definition_id for row in prototype.PLACES}
    opportunity_ids = {row.definition_id for row in prototype.OPPORTUNITIES}
    mastery_ids = {row.definition_id for row in prototype.ACTIVITY_MASTERIES}
    activity_ids = {row.definition_id for row in prototype.ACTIVITIES}
    seen = set()
    for definition in factions.FACTIONS:
        row = definition.definition_id
        if row in seen:
            problems.append(f"faction id {row} is not unique")
        seen.add(row)
        if not definition.place_ids:
            problems.append(f"{row}: faction without a real place")
        for place_id in definition.place_ids:
            if place_id not in place_ids:
                problems.append(f"{row}: unknown place {place_id}")
        for mastery_id in definition.mastery_ids:
            if mastery_id not in mastery_ids:
                problems.append(f"{row}: unknown mastery {mastery_id}")
        for activity_id in definition.gated_activities:
            if activity_id not in activity_ids:
                problems.append(f"{row}: unknown gated activity {activity_id}")
        for opportunity_id in definition.interest_opportunities:
            if opportunity_id not in opportunity_ids:
                problems.append(f"{row}: unknown opportunity {opportunity_id}")
        if not definition.gated_activities:
            problems.append(f"{row}: faction changes no activity access")
        owned = set(factions.owned_activity_ids(definition))
        if not set(definition.gated_activities) <= owned:
            problems.append(f"{row}: gated work the faction does not own")
        for activity_id in definition.owned_activities:
            if activity_id not in activity_ids:
                problems.append(f"{row}: unknown owned activity {activity_id}")
        for place_id in definition.shared_place_ids:
            if place_id not in place_ids:
                problems.append(f"{row}: unknown shared place {place_id}")
        if definition.rival_id and definition.rival_id not in {
                other.definition_id for other in factions.FACTIONS}:
            problems.append(f"{row}: unknown rival {definition.rival_id}")
    for actor_id, faction_id in factions.ACTOR_FACTIONS.items():
        if faction_id not in seen:
            problems.append(f"{actor_id}: unknown faction {faction_id}")
        if actor_id not in {row.definition_id for row in definitions.ACTORS}:
            problems.append(f"unknown actor {actor_id} in faction table")
    return problems


def _validate_economy() -> list[str]:
    """Запас годится, если у него есть место, хозяин, едок и путь к едоку."""
    problems = []
    place_ids = {row.definition_id for row in prototype.PLACES}
    activity_ids = {row.definition_id for row in prototype.ACTIVITIES}
    resource_ids = {row.definition_id for row in economy.RESOURCES}
    faction_ids = {row.definition_id for row in factions.FACTIONS}
    seen = set()

    for definition in economy.RESOURCES:
        if definition.definition_id in seen:
            problems.append(f"resource id {definition.definition_id} is not unique")
        seen.add(definition.definition_id)
        if not definition.shortage_note.strip() or not definition.alternative.strip():
            problems.append(f"{definition.definition_id}: shortage without a way round")

    produced = set()
    for definition in economy.PRODUCERS:
        row = definition.definition_id
        if row in seen:
            problems.append(f"producer id {row} is not unique")
        seen.add(row)
        produced.add(definition.resource_id)
        if definition.place_id not in place_ids:
            problems.append(f"{row}: unknown place {definition.place_id}")
        if definition.resource_id not in resource_ids:
            problems.append(f"{row}: unknown resource {definition.resource_id}")
        if definition.owner_id and definition.owner_id not in faction_ids:
            problems.append(f"{row}: unknown owner {definition.owner_id}")
        if definition.needs_id and definition.needs_id not in resource_ids:
            problems.append(f"{row}: unknown input {definition.needs_id}")
        if definition.capacity <= 0 or definition.cycle_days <= 0:
            problems.append(f"{row}: producer that cannot produce")

    for definition in economy.RESOURCES:
        if definition.definition_id not in produced:
            problems.append(f"{definition.definition_id}: resource without a producer")

    eaten = set()
    for definition in economy.CONSUMERS:
        row = definition.definition_id
        if row in seen:
            problems.append(f"consumer id {row} is not unique")
        seen.add(row)
        eaten.add(definition.resource_id)
        if definition.place_id not in place_ids:
            problems.append(f"{row}: unknown place {definition.place_id}")
        if definition.resource_id not in resource_ids:
            problems.append(f"{row}: unknown resource {definition.resource_id}")

    for definition in economy.ROUTES:
        row = definition.definition_id
        if row in seen:
            problems.append(f"route id {row} is not unique")
        seen.add(row)
        for place_id in (definition.from_place_id, definition.to_place_id):
            if place_id not in place_ids:
                problems.append(f"{row}: unknown place {place_id}")
        if definition.resource_id not in resource_ids:
            problems.append(f"{row}: unknown resource {definition.resource_id}")
        if not any(item.place_id == definition.from_place_id
                   and item.resource_id == definition.resource_id
                   for item in economy.PRODUCERS):
            problems.append(f"{row}: route from a place that does not produce this")

    # Едок или производитель-потребитель должен быть у каждого запаса, иначе
    # ресурс только копится и ни на что не влияет.
    needed = eaten | {row.needs_id for row in economy.PRODUCERS if row.needs_id}
    for definition in economy.RESOURCES:
        if definition.definition_id not in needed:
            problems.append(f"{definition.definition_id}: nobody consumes this")

    for activity_id, producer_id in economy.ACTIVITY_SHARE.items():
        if activity_id not in activity_ids:
            problems.append(f"share: unknown activity {activity_id}")
        if economy.producer(producer_id) is None:
            problems.append(f"share: unknown producer {producer_id}")

    for place_id, rows in economy.MARKET_PLACES.items():
        if place_id not in place_ids:
            problems.append(f"market: unknown place {place_id}")
        for resource_id in rows:
            if resource_id not in resource_ids:
                problems.append(f"market {place_id}: unknown resource {resource_id}")
    return problems


def _validate_crafting() -> list[str]:
    """Рецепт годится, если он стоит на настоящем сырье, месте и источнике."""
    problems = []
    place_ids = {row.definition_id for row in prototype.PLACES}
    activity_ids = {row.definition_id for row in prototype.ACTIVITIES}
    actor_ids = {row.definition_id for row in definitions.ACTORS}
    resource_ids = {row.definition_id for row in economy.RESOURCES}
    seen = set()
    for definition in crafting.RECIPES:
        row = definition.definition_id
        if row in seen:
            problems.append(f"recipe id {row} is not unique")
        seen.add(row)
        if definition.item_id in seen:
            problems.append(f"item id {definition.item_id} is not unique")
        seen.add(definition.item_id)
        if definition.place_id not in place_ids:
            problems.append(f"{row}: unknown place {definition.place_id}")
        if definition.knowledge_activity not in activity_ids:
            problems.append(f"{row}: unknown teaching activity "
                            f"{definition.knowledge_activity}")
        if not definition.knowledge_source.strip():
            problems.append(f"{row}: recipe without a known source")
        if definition.specialist_id and definition.specialist_id not in actor_ids:
            problems.append(f"{row}: unknown specialist {definition.specialist_id}")
        if not definition.inputs:
            problems.append(f"{row}: recipe without inputs")
        for ingredient in definition.inputs:
            if ingredient.resource_id not in resource_ids:
                problems.append(f"{row}: unknown input {ingredient.resource_id}")
            if ingredient.units <= 0:
                problems.append(f"{row}: input {ingredient.resource_id} with no amount")
            if ingredient.can_substitute and ingredient.substitute_complexity <= 0:
                problems.append(f"{row}: substitution without a cost")
        if definition.days <= 0:
            problems.append(f"{row}: recipe that takes no time")
        if not definition.flaw_name.strip() or not definition.flaw_note.strip():
            problems.append(f"{row}: outcome without a named flaw")

    # Помощь прорыву и рецепт, из которого она берётся, обязаны совпадать.
    seat = definitions.stages.aid("aid_stone_seat")
    if seat is None:
        problems.append("aid_stone_seat is missing from the stage aids")
    elif abs(seat.risk_drop - crafting.SEAT_RISK_DROP) > 0.001:
        problems.append("aid_stone_seat risk drop disagrees with crafting.SEAT_RISK_DROP")

    # Учатся там же, где потом работают: рецепт, показанный в одном месте и
    # применимый в другом, читается как задание, а не как ремесло.
    for definition in crafting.RECIPES:
        activity = next((row for row in prototype.ACTIVITIES
                         if row.definition_id == definition.knowledge_activity), None)
        if activity is not None and activity.place_id != definition.place_id:
            problems.append(f"{definition.definition_id}: taught at "
                            f"{activity.place_id}, made at {definition.place_id}")
    return problems


def _table(rows: list[list[str]], headers: list[str]) -> str:
    widths = [max(len(str(row[index])) for row in [headers] + rows) for index in range(len(headers))]
    line = "  ".join(str(headers[index]).ljust(widths[index]) for index in range(len(headers)))
    out = [line, "  ".join("-" * widths[index] for index in range(len(headers)))]
    for row in rows:
        out.append("  ".join(str(row[index]).ljust(widths[index]) for index in range(len(headers))))
    return "\n".join(out)


def main() -> int:
    print("MeCultivate · отчёт по определениям билда\n")
    print(f"изъяны {len(definitions.FLAWS)} · вместилища {len(definitions.VESSELS)} · "
          f"принципы {len(definitions.PRINCIPLES)} · люди {len(definitions.ACTORS)} · "
          f"местные навыки {len(prototype.ACTIVITY_MASTERIES)}\n")

    problems = validate_definitions()
    problems.extend(_validate_activity_progression())
    problems.extend(_validate_situations())
    problems.extend(_validate_factions())
    problems.extend(_validate_economy())
    problems.extend(_validate_crafting())
    problems.extend(encounters.validate())
    text_entries = mecultivate_text_report.collect_entries()
    problems.extend(f"text: {row}" for row in
                    mecultivate_text_report.validate_text(text_entries))
    if problems:
        print("ПРОБЛЕМЫ КОНТЕНТА:")
        for row in problems:
            print(f"  - {row}")
        print()
    else:
        print(f"Валидация: проблем не найдено. Текстовых строк: {len(text_entries)}.\n")

    print("Первый пул людей B5")
    print(_table([
        [row.name, row.archetype, row.role, row.first_impression]
        for row in definitions.ACTORS
    ], ["имя", "архетип", "роль", "первое наблюдение"]))
    print()

    print("Местные контуры первого часа")
    rows = []
    for mastery in prototype.ACTIVITY_MASTERIES:
        activities = [row for row in prototype.ACTIVITIES
                      if row.mastery_id == mastery.definition_id]
        rows.append([
            mastery.name,
            ", ".join(row.name for row in activities if row.requires_mastery == 0),
            ", ".join(row.name for row in activities if row.requires_mastery == 1),
            ", ".join(row.name for row in activities if row.requires_mastery >= 2),
            mastery.perk,
        ])
    print(_table(rows, ["навык", "сразу", "уровень 1", "уровень 2", "эффект"]))
    print()

    print("Фракционные контексты")
    print(_table([
        [
            definition.definition_id,
            definition.name,
            ", ".join(definition.place_ids),
            ", ".join(definition.shared_place_ids) or "—",
            f"{len(factions.owned_activity_ids(definition))}",
            ", ".join(definition.gated_activities),
            definition.rival_id or "—",
            ", ".join(sorted(actor for actor, row in factions.ACTOR_FACTIONS.items()
                             if row == definition.definition_id)) or "—",
        ]
        for definition in factions.FACTIONS
    ], ["фракция", "название", "свои места", "общие места", "своих дел",
        "закрывает дела", "соперник", "люди"]))
    print()

    # Принадлежность в общих местах — источник самых дорогих ошибок B5d, поэтому
    # она печатается поимённо, а не выводится из мастерства.
    print("Принадлежность дел в общих местах")
    shared = sorted({place_id for definition in factions.FACTIONS
                     for place_id in definition.shared_place_ids})
    rows = []
    for activity in prototype.ACTIVITIES:
        if activity.place_id not in shared:
            continue
        owner = factions.faction_for_activity(activity.definition_id)
        rows.append([activity.definition_id, activity.place_id,
                     owner.definition_id if owner else "нейтрально",
                     "да" if owner is not None
                     and activity.definition_id in owner.gated_activities else ""])
    print(_table(rows, ["дело", "место", "хозяин", "закрыто при вражде"]))
    print()

    print("Свободные ситуации")
    print(_table([
        [
            definition.definition_id,
            definition.context,
            definition.trigger,
            ", ".join(definition.requires) or "—",
            ", ".join(definition.forbids) or "—",
            f"{definition.max_occurrences}",
            f"{definition.cooldown_days}",
            ", ".join(row.choice_id for row in definition.choices),
        ]
        for definition in situations.SITUATIONS
    ], ["ситуация", "контекст", "когда", "требует", "запрещает", "повторов",
        "остывание", "исходы"]))
    print()

    runtime = BuildRuntime(flaw_id=definitions.FLAWS[0].definition_id)

    print("Матрица «изъян × вместилище»")
    rows = []
    for row in runtime.vessel_matrix():
        flaw = definitions.flaw(row["flaw"])
        vessel = definitions.vessel(row["vessel"])
        rows.append([
            flaw.name, vessel.name,
            MARK[row["allowed"]],
            "цена" if row["strained"] else "",
            MARK[row["answersFlaw"]],
            MARK[row["runtimeReady"]],
            row["reasonCode"] if row["reasonCode"] != "ok" else "",
        ])
    # «разрешает изъян» — это правило контента; «в коде» — есть ли уже цикл
    # ресурсов. Пара может быть разрешена по смыслу и всё ещё не играться.
    print(_table(rows, ["изъян", "вместилище", "разрешает изъян", "нагрузка",
                        "ответ", "в коде", "причина"]))
    print()

    # Не все коды — отказы: principle_conflict сопровождает принятый принцип,
    # потому что противоречие по разделу 4.6 плана является ценой, а не запретом.
    print("Коды исходов и то, что читает игрок")
    print(_table([[code, text] for code, text in REASON_TEXT.items() if text],
                 ["код", "текст"]))
    print()

    print("Принципы")
    rows = []
    for principle in definitions.PRINCIPLES:
        rows.append([
            principle.name,
            ", ".join(principle.affected_systems),
            ", ".join(definitions.vessel(row).name for row in principle.eligible_vessels),
            ", ".join(definitions.principle(row).name for row in principle.conflict_principles) or "—",
        ])
    print(_table(rows, ["принцип", "системы", "подходит вместилищам", "конфликты"]))
    print()

    print("Хозяйство: кто производит, кто ест, кто везёт")
    rows = []
    for definition in economy.PRODUCERS:
        resource = economy.resource(definition.resource_id)
        eaters = [row.name for row in economy.CONSUMERS
                  if row.resource_id == definition.resource_id]
        eaters += [f"{row.name} (сырьё)" for row in economy.PRODUCERS
                   if row.needs_id == definition.resource_id]
        rows.append([
            resource.name,
            definition.name,
            definition.place_id,
            definition.owner_name,
            f"{definition.capacity}/{definition.cycle_days}д",
            str(definition.shelf),
            ", ".join(eaters) or "—",
        ])
    print(_table(rows, ["запас", "источник", "место", "владелец",
                        "выход", "полка", "кто ест"]))
    print()

    print("Маршруты поставки")
    rows = []
    for definition in economy.ROUTES:
        rows.append([
            definition.name,
            economy.resource(definition.resource_id).name,
            f"{definition.from_place_id} → {definition.to_place_id}",
            f"{definition.per_trip}/{definition.cycle_days}д",
            f"{int(definition.risk * 100)}%",
        ])
    print(_table(rows, ["маршрут", "запас", "куда", "рейс", "риск дороги"]))
    print()
    print("Ремесло: из чего, где и чьими руками")
    rows = []
    for definition in crafting.RECIPES:
        inputs = " + ".join(
            f"{economy.resource(row.resource_id).name} ×{row.units}"
            for row in definition.inputs)
        rows.append([
            definition.name,
            definition.knowledge_activity,
            definition.place_id,
            definition.station,
            f"{definition.days}д",
            inputs,
            definition.specialist_name or "—",
            ", ".join(row.substitute_name for row in definition.inputs
                      if row.can_substitute) or "—",
        ])
    print(_table(rows, ["рецепт", "учит дело", "место", "станция", "срок",
                        "сырьё", "мастер", "замена"]))
    print()
    print("Ответы на изъян")
    rows = []
    for flaw in definitions.FLAWS:
        for answer in flaw.answers:
            rows.append([flaw.name, answer.kind, answer.ref_id or "—", answer.summary])
    print(_table(rows, ["изъян", "вид", "ссылка", "ответ"]))

    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
