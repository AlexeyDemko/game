"""World-state tasks backed by the M4 economy ledger."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from core.ids import new_instance_id


@dataclass(frozen=True)
class TaskTemplate:
    definition_id: str
    name: str
    name_ru: str
    description: str
    description_ru: str
    cause: str
    reward_resource_id: str
    reward_quantity: int
    reward_stones: int
    target_kind: str
    approaches: tuple[tuple[str, str, str], ...]
    giver_definition_id: str = ""
    target_definition_id: str = ""


TASK_TEMPLATES = (
    TaskTemplate(
        "task.reedbank.broken_gate", "The Broken Irrigation Gate", "Сломанный оросительный шлюз",
        "Reedbank's lower fields are drying while two families dispute the last brace timber.",
        "Нижние поля Тростниковой Заводи сохнут, пока две семьи спорят за последние распорные брёвна.",
        "The quarry imbalance lowered the river and exposed a gate already weakened by neglect.", "resource.brace_timber", 2, 5, "settlement",
        (("rescue", "Track and rescue", "Face the route threat; restore production quickly."),
         ("escort", "Arrange an escort", "Spend influence on a safer delayed recovery."),
         ("investigate", "Trace the pressure", "Accept delay to reveal the regional cause.")),
        "place.reedbank_hamlet", "place.siltwood_marsh",
    ),
    TaskTemplate(
        "task.siltwood.missing_harvest", "The Missing Night Harvest", "Пропавший ночной урожай",
        "A Moon Dew harvest promised to Mei and the sect vanished with its two gatherers.",
        "Урожай лунной росы, обещанный Мэй и секте, исчез вместе с двумя сборщиками.",
        "Beast migration crossed a harvest route whose ownership was already disputed.", "resource.moon_dew", 1, 7, "danger",
        (("rescue", "Find the gatherers", "Save lives before following the stolen lot."),
         ("escort", "Protect the next harvest", "Lose this lot but preserve recurring supply."),
         ("investigate", "Follow the divided tracks", "Learn who moved beasts across the route.")),
        "place.reedbank_hamlet", "place.siltwood_marsh",
    ),
    TaskTemplate(
        "task.quarry.north_shaft", "Heat in the North Shaft", "Жар в северной шахте",
        "Extraction exposed elemental pressure and the shaft braces are failing. Production will fall if nobody intervenes.",
        "Добыча вскрыла стихийное давление, а крепи шахты ослабевают. Без вмешательства производство рухнет.",
        "The iron producer's condition is deteriorating under Fire/Earth pressure.", "resource.refined_iron_sand", 1, 7, "danger",
        (("brace", "Brace the shaft", "Restore output but allow risky extraction to continue."),
         ("close", "Force a closure", "Protect workers; suspend production for an inspection."),
         ("study", "Map the pressure", "Take cultivation risk to expose a deeper cause.")),
        "place.jadebridge_city", "place.hollow_iron_quarry",
    ),
    TaskTemplate(
        "task.siltwood.lot_seventeen", "Escort Lot Seventeen", "Сопровождение семнадцатой партии",
        "A real Moon Dew lot has an owner, a destination and a threatened route. Decide how it should travel.",
        "У партии лунной росы уже есть владелец, получатель и опасный маршрут. Решите, как доставить её.",
        "A produced Moon Dew lot is waiting behind a threatened trade route.", "resource.moon_dew", 1, 8, "landmark",
        (("open", "Escort openly", "Deter an ambush and keep the promised delivery time."),
         ("detour", "Take a hidden detour", "Lower combat risk but accept spoilage and delay."),
         ("decoy", "Leak a decoy", "Manipulate the thieves; failure creates legal evidence.")),
        "place.jadebridge_city", "place.siltwood_marsh",
    ),
    TaskTemplate(
        "task.siltwood.wolf_without_pack", "The Wolf Without a Pack", "Волк без стаи",
        "An injured marsh wolf circles the clinic path, driven out by something stronger than hunger.",
        "Раненый болотный волк кружит у тропы к лекарю: его вытеснило нечто сильнее голода.",
        "Pressure migration broke one animal from its pack and pushed it toward people.", "resource.burrow_beast_hide", 1, 6, "danger",
        (("repair", "Treat and mark it", "Risk proximity to learn where the pack fled."),
         ("salvage", "Drive it into the reeds", "Protect the road but move danger elsewhere."),
         ("invert", "Kill it cleanly", "Gain material and erase one clue.")),
        "place.reedbank_hamlet", "place.siltwood_marsh",
    ),
    TaskTemplate(
        "task.jadebridge.forged_seal", "The Forged Entry Seal", "Поддельная входная печать",
        "A perfect sect gate seal was used by someone the registry swears has never existed.",
        "Безупречную печать врат секты предъявил человек, которого, по словам регистра, никогда не существовало.",
        "A city clerk sold institutional access into a divided sect.", "resource.array_ink", 1, 5, "sect",
        (("harvest", "Expose the ink batch", "Follow workshop ownership instead of the bearer."),
         ("ward", "Return the seal quietly", "Gain private access while leaving the trade alive."),
         ("observe", "Use it once", "Risk a legal trace to learn what the seal opens.")),
        "place.jadebridge_city", "place.verdant_reed_sect",
    ),
    TaskTemplate(
        "task.reedbank.promised_dose", "The Dose Already Promised", "Уже обещанная доза",
        "Mei has one cooling dose and two patients whose patrons both claim it was promised to them.",
        "У Мэй одна охлаждающая доза и двое больных; покровители каждого уверяют, что лекарство обещано им.",
        "The shortage was produced by a missed route and competing ownership, not by player need.", "resource.cooling_moss", 1, 5, "city",
        (("restore", "Treat the fevered child", "Honor the first promise and alienate the caravan patron."),
         ("ration", "Divide the dose", "Treat both patients imperfectly and risk losing the medicine."),
         ("reroute", "Treat the caravan guard", "Protect the shipment and make the village remember the refusal.")),
        "place.reedbank_hamlet", "place.jadebridge_city",
    ),
    TaskTemplate(
        "task.verdant.three_proofs", "Trial of Three Proofs", "Испытание трёх доказательств",
        "The outer court will hear a pauper only after proof of service, restraint and truthful provenance.",
        "Внешний двор выслушает голодранца лишь после доказательств службы, сдержанности и честного происхождения добычи.",
        "Sect access is institutional and cannot be bought by realm alone.", "resource.five_color_essence", 1, 9, "sect",
        (("repair", "Present service", "Spend a completed public obligation."),
         ("salvage", "Present restraint", "Name a reward you deliberately refused."),
         ("invert", "Present provenance", "Submit an owner-traceable rare lot.")),
        "place.verdant_reed_sect", "place.verdant_reed_sect",
    ),
    TaskTemplate(
        "task.dawnspine.diagram_debt", "The Dusk Diagram Debt", "Долг за сумеречную диаграмму",
        "A dead surveyor's storm diagram is split between a city creditor and a ridge shrine.",
        "Грозовая диаграмма погибшего землемера разделена между городским кредитором и святилищем на хребте.",
        "Knowledge has owners, debts and a place where it remains true.", "resource.storm_glass", 1, 8, "landmark",
        (("open", "Pay the creditor", "Secure legal ownership but close the shrine's trust."),
         ("detour", "Return it to the ridge", "Preserve meaning while accepting the debt."),
         ("decoy", "Copy both halves", "Gain knowledge and create a discoverable forgery.")),
        "place.jadebridge_city", "place.dawnspine_ridge",
    ),
    TaskTemplate(
        "task.observatory.reed_breach_oath", "Oath at the Reed Breach", "Клятва у Тростникового Разлома",
        "Three powers agree the breach must close and disagree on who should own the restored regulator.",
        "Три силы согласны закрыть разлом и спорят о том, кому будет принадлежать восстановленный регулятор.",
        "The regional climax is political before it becomes technical.", "resource.five_color_essence", 1, 10, "landmark",
        (("repair", "Bind an orthodox oath", "Give the sect custody and public obligations."),
         ("salvage", "Bind a civic charter", "Give the city and workers shared oversight."),
         ("invert", "Refuse ownership", "Preserve no monopoly and accept a less stable seal.")),
        "place.verdant_reed_sect", "place.drowned_observatory",
    ),
    TaskTemplate(
        "task.observatory.old_weir_bones", "Bones Beneath the Old Weir", "Кости под старой плотиной",
        "Floodwater exposed workers buried during the first failed sealing, including an unreported sect disciple.",
        "Вода обнажила останки рабочих, погибших при первой неудачной печати, и незаявленного ученика секты.",
        "The province's founding account omitted the people who paid for it.", "resource.deepwater_pearl", 1, 7, "landmark",
        (("rescue", "Name every dead worker", "Create a public claim that institutions must answer."),
         ("escort", "Return the disciple privately", "Gain sect trust and erase part of the record."),
         ("investigate", "Read the burial array", "Delay rites to recover the true sequence.")),
        "place.reedbank_hamlet", "place.drowned_observatory",
    ),
    TaskTemplate(
        "task.quarry.price_of_quiet", "The Price of Quiet", "Цена тишины",
        "Quarry foreman Gao offers enough stones to suppress a pressure reading until the next caravan leaves.",
        "Старшина Гао предлагает достаточно камней, чтобы скрыть замер давления до ухода следующего каравана.",
        "A profitable institution can purchase delay, never erase the cause.", "resource.refined_iron_sand", 1, 9, "danger",
        (("restore", "Take the payment", "Fund survival now and make the later collapse yours too."),
         ("ration", "Warn only the workers", "Protect people while letting the market continue."),
         ("reroute", "Publish the reading", "Crash production and create evidence no faction controls.")),
        "place.jadebridge_city", "place.hollow_iron_quarry",
    ),
)


APPROACH_RU = {
    "rescue": ("Выследить и спасти", "Встретить угрозу на пути и быстро восстановить поставки."),
    "escort": ("Организовать охрану", "Добиться безопасного, но запоздалого возвращения партии."),
    "investigate": ("Изучить следы миграции", "Пожертвовать временем, чтобы раскрыть корень беды."),
    "brace": ("Укрепить шахту", "Восстановить добычу, сохранив опасный темп работ."),
    "close": ("Добиться закрытия", "Защитить рабочих и остановить добычу до проверки."),
    "study": ("Составить карту давления", "Рискнуть совершенствованием ради глубинной причины."),
    "open": ("Открыто сопровождать", "Отпугнуть засаду и соблюсти обещанный срок."),
    "detour": ("Пойти скрытым путём", "Снизить риск боя ценой задержки и порчи."),
    "decoy": ("Подбросить ложный след", "Обмануть воров; ошибка оставит улику против вас."),
    "repair": ("Стабилизировать цикл", "Сохранить старую формацию и восстановить её службу."),
    "salvage": ("Разобрать одну линию", "Получить знание сейчас, навсегда ослабив место."),
    "invert": ("Обратить регулятор", "Создать рискованный источник с иными стихиями."),
    "harvest": ("Собрать досрочно", "Спасти меньший урожай и истощить часть зарослей."),
    "ward": ("Защитить заросли", "Потратить время ради сохранения будущих урожаев."),
    "observe": ("Наблюдать за туманом", "Рискнуть урожаем, чтобы понять движение давления."),
    "restore": ("Восстановить оберег", "Сохранить безопасный путь для обычных путников."),
    "ration": ("Ограничить переправу", "Сберечь тушь ценой очередей и недовольства."),
    "reroute": ("Разметить обход", "Увести поток через опасность и снизить нагрузку на переправу."),
}


# Approach identifiers intentionally belong to a small resolver vocabulary, but
# their player-facing language must remain situated.  Without this table the
# same mechanical verb made an injured wolf sound like an ancient array and a
# disputed medicine dose sound like a road ward.
APPROACH_RU_BY_TASK = {
    "task.reedbank.broken_gate": {
        "rescue": ("Починить шлюз силой", "Рискнуть телом и быстро вернуть воду на поля."),
        "escort": ("Договориться о брёвнах", "Потратить влияние на медленный, но безопасный ремонт."),
        "investigate": ("Измерить течение", "Оставить поля без воды ещё на день, но отыскать причину обмеления."),
    },
    "task.siltwood.missing_harvest": {
        "rescue": ("Найти сборщиков", "Сначала спасти людей, а уже потом искать пропавшую партию."),
        "escort": ("Защитить следующий сбор", "Отказаться от этой партии, но сохранить будущие поставки."),
        "investigate": ("Пойти по разделившимся следам", "Выяснить, кто направил зверей на тропу сборщиков."),
    },
    "task.siltwood.wolf_without_pack": {
        "repair": ("Вылечить и пометить", "Подойти к зверю и узнать, откуда бежала его стая."),
        "salvage": ("Загнать в камыши", "Освободить дорогу, перенеся опасность в другое место."),
        "invert": ("Убить без мучений", "Получить материал и уничтожить одну из улик."),
    },
    "task.jadebridge.forged_seal": {
        "harvest": ("Раскрыть партию туши", "Искать владельца мастерской, а не того, кто предъявил печать."),
        "ward": ("Тихо вернуть печать", "Получить частный доступ, но оставить подпольную торговлю нетронутой."),
        "observe": ("Использовать один раз", "Оставить законный след ради знания о запертых вратах."),
    },
    "task.reedbank.promised_dose": {
        "restore": ("Отдать ребёнку в жару", "Исполнить первое обещание и нажить врага в лице покровителя каравана."),
        "ration": ("Разделить дозу", "Попытаться помочь обоим и рискнуть потерять всё лекарство."),
        "reroute": ("Отдать стражнику каравана", "Спасти груз и заставить деревню запомнить ваш отказ."),
    },
    "task.verdant.three_proofs": {
        "repair": ("Предъявить заслугу", "Истратить завершённое публичное обязательство."),
        "salvage": ("Предъявить сдержанность", "Назвать награду, от которой вы сознательно отказались."),
        "invert": ("Предъявить происхождение", "Отдать редкую партию, чья цепочка владельцев проверяема."),
    },
    "task.dawnspine.diagram_debt": {
        "open": ("Заплатить кредитору", "Закрепить законное право и потерять доверие святилища."),
        "detour": ("Вернуть на хребет", "Сохранить смысл диаграммы и принять чужой долг."),
        "decoy": ("Скопировать обе половины", "Получить знание и создать подделку, которую можно раскрыть."),
    },
    "task.observatory.reed_breach_oath": {
        "repair": ("Связать ортодоксальной клятвой", "Отдать опеку секте и принять публичные обязательства."),
        "salvage": ("Скрепить городской хартией", "Разделить надзор между городом и рабочими."),
        "invert": ("Отвергнуть право владения", "Не дать никому монополии и принять менее устойчивую печать."),
    },
    "task.observatory.old_weir_bones": {
        "rescue": ("Назвать каждого погибшего", "Создать публичное требование, на которое придётся ответить учреждениям."),
        "escort": ("Тайно вернуть ученика", "Приобрести доверие секты и стереть часть записи."),
        "investigate": ("Прочесть погребальную формацию", "Отложить обряды, чтобы восстановить подлинную цепь событий."),
    },
    "task.quarry.price_of_quiet": {
        "restore": ("Взять плату", "Оплатить выживание сегодня и принять вину за будущий обвал."),
        "ration": ("Предупредить только рабочих", "Защитить людей, не останавливая рынок."),
        "reroute": ("Опубликовать замер", "Обрушить добычу и создать улику, которая не принадлежит ни одной фракции."),
    },
}


class TaskSystem:
    def __init__(self, economy):
        self.economy = economy
        self.tasks: list[dict] = []
        self.completed_ids: set[str] = set()

    def initialize(self, world, current_tick: int = 0) -> None:
        self.tasks = []
        self.completed_ids = set()
        if not world or not world.places:
            return
        givers = [p for p in world.places if p.kind in {"city", "settlement"} and "Quest Board" in p.services]
        if not givers:
            givers = [p for p in world.places if p.kind in {"city", "settlement"}]
        for index, template in enumerate(TASK_TEMPLATES):
            giver = next((p for p in world.places if p.definition_id == template.giver_definition_id), None)
            giver = giver or givers[index % len(givers)]
            candidates = [p for p in world.places if p.definition_id == template.target_definition_id]
            if not candidates:
                candidates = [p for p in world.places if p.kind == template.target_kind]
            if not candidates:
                candidates = [p for p in world.places if p.kind in {"danger", "landmark", "settlement"}]
            target = min(candidates, key=lambda p: (p.region_id != giver.region_id, abs(p.map_x - giver.map_x) + abs(p.map_y - giver.map_y)))
            reservation_id = f"reward:{template.definition_id}:{giver.stable_id}"
            self.tasks.append({
                "id": template.definition_id, "stable_id": new_instance_id("task"),
                "definition_id": template.definition_id, "name": template.name, "name_ru": template.name_ru,
                "description": template.description, "description_ru": template.description_ru,
                "cause": template.cause, "giver_place_id": giver.id, "target_place_id": target.id,
                "reward_resource_id": template.reward_resource_id, "reward_quantity": template.reward_quantity,
                "reward_stones": template.reward_stones, "reservation_id": reservation_id,
                "deadline_tick": current_tick + (18 + index * 3) * 24, "state": "offered",
                "approaches": [{
                    "id": row[0], "name": row[1], "description": row[2],
                    "name_ru": APPROACH_RU_BY_TASK.get(template.definition_id, {}).get(row[0], APPROACH_RU[row[0]])[0],
                    "description_ru": APPROACH_RU_BY_TASK.get(template.definition_id, {}).get(row[0], APPROACH_RU[row[0]])[1],
                } for row in template.approaches],
                "world_changes": [], "resolution": "",
            })

    def offer_at(self, place_id: int, active_ids: set[str]) -> Optional[dict]:
        for task in self.tasks:
            if task["giver_place_id"] != int(place_id) or task["id"] in active_ids or task["id"] in self.completed_ids:
                continue
            if task["state"] == "offered" and self.economy.free_quantity(task["reward_resource_id"]) >= task["reward_quantity"]:
                return task
        return None

    def accept(self, task_id: str, current_place_id: int, current_tick: int) -> tuple[bool, str, Optional[dict]]:
        task = next((row for row in self.tasks if row["id"] == task_id), None)
        if not task or task["state"] != "offered" or task["giver_place_id"] != int(current_place_id):
            return False, "That commission is not available here.", None
        if current_tick >= task["deadline_tick"]:
            return False, "The commission has already resolved without you.", None
        if not self.economy.reserve_resource(task["reward_resource_id"], task["reward_quantity"], task["reservation_id"]):
            return False, "The promised reward lot is no longer free; the board cannot make a false promise.", None
        treasury = self.economy.market_treasury.get(task["giver_place_id"], 0)
        if treasury < task["reward_stones"]:
            self.economy.release_reservation(task["reservation_id"])
            return False, "The giver cannot place the promised payment in escrow.", None
        self.economy.market_treasury[task["giver_place_id"]] = treasury - task["reward_stones"]
        task["state"] = "active"
        task["accepted_tick"] = current_tick
        task["description"] = f"{task['description']} Travel to the marked source and choose an approach."
        task["description_ru"] = f"{task['description_ru']} Доберитесь до отмеченного источника и выберите подход."
        return True, f"Accepted {task['name']}; its existing reward lot is now reserved.", task

    def arrive(self, place_id: int, active_tasks: list[dict]) -> None:
        for active in active_tasks:
            task = next((row for row in self.tasks if row["id"] == active.get("id")), None)
            if task and task["state"] == "active" and task["target_place_id"] == int(place_id):
                task["state"] = "decision"
                active.update(task)
                active["description"] = "You reached the cause. Choose an approach; arrival alone completes nothing."
                active["description_ru"] = "Вы добрались до причины. Выберите подход: само прибытие ничего не решает."

    def resolve(self, task_id: str, approach_id: str, place_id: int, active_tasks: list[dict], current_tick: int) -> tuple[bool, str]:
        task = next((row for row in self.tasks if row["id"] == task_id), None)
        active = next((row for row in active_tasks if row.get("id") == task_id), None)
        if not task or not active or task["state"] != "decision" or task["target_place_id"] != int(place_id):
            return False, "Reach the real cause before choosing an approach."
        approach = next((row for row in task["approaches"] if row["id"] == approach_id), None)
        if not approach:
            return False, "Unknown approach."
        producer = self.economy.producer_for(task["reward_resource_id"])
        # Each option changes the state differently. No option is a renamed
        # success button: preserve, delay, or extract knowledge at a cost.
        option_index = next(i for i, row in enumerate(task["approaches"]) if row["id"] == approach_id)
        if producer:
            if option_index == 0:
                producer.condition = min(1.15, producer.condition + 0.12)
                world_change = "Production stabilized; extraction pressure remains."
                world_change_ru = "Производство стабилизировано, но давление добычи сохранилось."
            elif option_index == 1:
                producer.condition = min(1.0, producer.condition + 0.04)
                producer.next_tick += 2 * 24
                world_change = "The immediate danger fell, but the next production cycle was delayed."
                world_change_ru = "Ближайшая угроза ослабла, но следующий производственный цикл задержан."
            else:
                producer.condition = max(0.55, producer.condition - 0.08)
                world_change = "A deeper cause was recorded while the local source lost condition."
                world_change_ru = "Глубинная причина раскрыта, но состояние местного источника ухудшилось."
        else:
            world_change = "The local pressure changed according to the chosen approach."
            world_change_ru = "Местное давление изменилось вследствие выбранного подхода."
        task["resolution"] = approach_id
        task["world_changes"].append({"tick": current_tick, "approach": approach_id, "description": world_change})
        task["state"] = "return"
        active.update(task)
        active["description"] = f"{approach['name']}: {world_change} Return to the giver."
        active["description_ru"] = f"{approach['name_ru']}: {world_change_ru} Вернитесь к заказчику."
        return True, f"{approach['name']}: {world_change}"

    def claim(self, task_id: str, place_id: int, active_tasks: list[dict], player_owner_id: str, current_tick: int) -> tuple[bool, str, list, int]:
        task = next((row for row in self.tasks if row["id"] == task_id), None)
        active = next((row for row in active_tasks if row.get("id") == task_id), None)
        if not task or not active or task["state"] != "return" or task["giver_place_id"] != int(place_id):
            return False, "The commission is not ready to turn in.", [], 0
        lots = self.economy.claim_reservation(task["reservation_id"], player_owner_id, current_tick)
        if sum(row.quantity for row in lots) < task["reward_quantity"]:
            return False, "The reserved lot failed its ownership audit; nothing virtual was issued.", [], 0
        task["state"] = "complete"
        active_tasks.remove(active)
        self.completed_ids.add(task_id)
        return True, f"Commission complete: transferred reserved stock and {task['reward_stones']} spirit stones.", lots, task["reward_stones"]

    def update_day(self, tick: int, active_tasks: list[dict]) -> list[dict]:
        events = []
        for task in self.tasks:
            if task["state"] not in {"offered", "active", "decision"} or tick < task["deadline_tick"]:
                continue
            if task["state"] in {"active", "decision"}:
                self.economy.release_reservation(task["reservation_id"])
                self.economy.market_treasury[task["giver_place_id"]] = self.economy.market_treasury.get(task["giver_place_id"], 0) + task["reward_stones"]
                active = next((row for row in active_tasks if row.get("id") == task["id"]), None)
                if active:
                    active_tasks.remove(active)
            task["state"] = "failed"
            producer = self.economy.producer_for(task["reward_resource_id"])
            if producer:
                producer.condition = max(0.45, producer.condition - 0.1)
            events.append({"type": "task_expired", "taskId": task["id"], "name": task["name"]})
        return events
