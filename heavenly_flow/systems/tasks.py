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


TASK_TEMPLATES = (
    TaskTemplate(
        "task.reedbank.missing_gatherer", "The Gatherer Who Missed Dawn", "Сборщица, не вернувшаяся к рассвету",
        "A Bitter Reed lot never arrived after a trail was blocked. Find the cause; the healer's stock is already tightening.",
        "Партия горького тростника не пришла: путь перекрыт. Выясните причину, пока запас лекаря не иссяк.",
        "A producer-owned reed lot missed its route window.", "resource.bitter_reed", 2, 5, "danger",
        (("rescue", "Track and rescue", "Face the route threat; restore production quickly."),
         ("escort", "Arrange an escort", "Spend influence on a safer delayed recovery."),
         ("investigate", "Trace the migration", "Accept delay to reveal the regional cause.")),
    ),
    TaskTemplate(
        "task.quarry.north_shaft", "Heat in the North Shaft", "Жар в северной шахте",
        "Extraction exposed elemental pressure and the shaft braces are failing. Production will fall if nobody intervenes.",
        "Добыча вскрыла стихийное давление, а крепи шахты ослабевают. Без вмешательства производство рухнет.",
        "The iron producer's condition is deteriorating under Fire/Earth pressure.", "resource.refined_iron_sand", 1, 7, "danger",
        (("brace", "Brace the shaft", "Restore output but allow risky extraction to continue."),
         ("close", "Force a closure", "Protect workers; suspend production for an inspection."),
         ("study", "Map the pressure", "Take cultivation risk to expose a deeper cause.")),
    ),
    TaskTemplate(
        "task.moonwell.escort", "Escort Lot Seventeen", "Сопровождение семнадцатой партии",
        "A real Moon Dew lot has an owner, a destination and a threatened route. Decide how it should travel.",
        "У партии лунной росы уже есть владелец, получатель и опасный маршрут. Решите, как доставить её.",
        "A produced Moon Dew lot is waiting behind a threatened trade route.", "resource.moon_dew", 1, 8, "landmark",
        (("open", "Escort openly", "Deter an ambush and keep the promised delivery time."),
         ("detour", "Take a hidden detour", "Lower combat risk but accept spoilage and delay."),
         ("decoy", "Leak a decoy", "Manipulate the thieves; failure creates legal evidence.")),
    ),
    TaskTemplate(
        "task.observatory.regulator", "The Silent Regulator", "Безмолвный регулятор",
        "A broken five-line regulator is consuming diagnostic material and distorting nearby Qi.",
        "Сломанный регулятор пяти стихий пожирает диагностический материал и искажает ци вокруг.",
        "The Observatory has an existing repair claim on Five-Color material.", "resource.five_color_essence", 1, 6, "landmark",
        (("repair", "Stabilize the cycle", "Preserve the old array and reopen its service."),
         ("salvage", "Salvage one line", "Gain knowledge now but permanently weaken the place."),
         ("invert", "Invert the regulator", "Create a risky future source with altered elements.")),
    ),
    TaskTemplate(
        "task.reedfall.cooling_moss", "Moss Below the Red Mist", "Мох под красным туманом",
        "Cooling Moss grows where a known pressure front is advancing. The next harvest may be lost.",
        "Охлаждающий мох растёт на пути известного фронта давления. Следующий урожай может погибнуть.",
        "A medicinal producer is inside an advancing ecological pressure.", "resource.cooling_moss", 2, 5, "danger",
        (("harvest", "Harvest early", "Secure less medicine now and exhaust part of the node."),
         ("ward", "Ward the bed", "Spend time to preserve recurring production."),
         ("observe", "Observe the mist", "Risk the crop to learn what drives the pressure.")),
    ),
    TaskTemplate(
        "task.route.ward_ink", "Ink for the Reed Ferry", "Тушь для тростниковой переправы",
        "The ferry ward is fading because Array Ink demand overtook the last workshop cycle.",
        "Оберег переправы гаснет: спрос на тушь для формаций превысил выпуск мастерской.",
        "A consumer demand is unmet while an ink producer is between cycles.", "resource.array_ink", 1, 5, "settlement",
        (("restore", "Restore the ward", "Keep the safe route open for ordinary travelers."),
         ("ration", "Ration crossings", "Preserve ink but create a queue and local resentment."),
         ("reroute", "Mark a rough path", "Move traffic through danger and reduce ferry demand.")),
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
            giver = givers[index % len(givers)]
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
                    "name_ru": APPROACH_RU[row[0]][0], "description_ru": APPROACH_RU[row[0]][1],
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
