"""M5 purposeful NPC simulation: intent, knowledge, travel and LOD.

This system deliberately owns plans instead of asking an NPC to roll a new
action every hour.  Travel is a persistent domain state; map presentation only
reads it.  Beliefs carry provenance so reactions cannot use omniscient facts.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Optional

from characters.character import PersonalityTrait
from characters.npc import AIAction


LOD_INTERVALS = {"background": 24, "known": 6, "tracked": 1, "fated": 1}


@dataclass(frozen=True)
class AuthoredNpcCore:
    core_id: str
    name: str
    role: str
    role_ru: str
    goal: str
    goal_ru: str
    risk_tolerance: float
    traits: tuple[PersonalityTrait, ...]
    plans: tuple[tuple[str, str, str, str, str], ...]
    # plan tuple: task type, English label, Russian label, destination kind, why
    scripture_grade: str
    scripture_name: str
    scripture_ceiling: str


AUTHORED_NPC_CORES = (
    AuthoredNpcCore(
        "npc.mei_an", "Mei An", "healer", "лекарь",
        "Keep Reedfall patients alive without surrendering the Moon Dew reserve.",
        "Сохранить жизнь больным Тростникового края, не растратив запас Лунной росы.",
        0.24, (PersonalityTrait.KIND, PersonalityTrait.CAUTIOUS, PersonalityTrait.PRAGMATIC),
        (("heal", "Treat waiting patients", "Лечить ожидающих больных", "settlement", "Patients depend on her rounds."),
         ("gather", "Inspect the Moon Dew harvest", "Проверить сбор Лунной росы", "landmark", "Her clinic owns a reservation in the next harvest."),
         ("report", "Petition for infirmary supplies", "Просить припасы для лечебницы", "sect", "The infirmary cannot live on goodwill alone.")),
        "mortal", "Quiet Reed Breath Canon", "foundation",
    ),
    AuthoredNpcCore(
        "npc.lin_shuo", "Lin Shuo", "quarry guard", "страж каменоломни",
        "Protect his younger sister and the workers who cannot survive another route raid.",
        "Защитить младшую сестру и рабочих, которым не пережить ещё одного налёта.",
        0.46, (PersonalityTrait.CAUTIOUS, PersonalityTrait.GENEROUS, PersonalityTrait.PRAGMATIC),
        (("guard", "Guard the quarry shift", "Охранять смену в каменоломне", "landmark", "A missed watch exposes ordinary workers."),
         ("escort", "Escort braces to the settlement", "Сопроводить крепи в поселение", "settlement", "The timber contract must arrive intact."),
         ("recover", "Tend old impact wounds", "Лечить старые ударные раны", "city", "A guard who ignores his ribs becomes another burden.")),
        "mortal", "Mountain Gate Breathing", "foundation",
    ),
    AuthoredNpcCore(
        "npc.qiao_fen", "Qiao Fen", "sect applicant", "претендентка в секту",
        "Earn admission without becoming another disposable outer disciple.",
        "Добиться вступления в секту и не стать очередной расходной внешней ученицей.",
        0.62, (PersonalityTrait.AMBITIOUS, PersonalityTrait.CURIOUS, PersonalityTrait.PRAGMATIC),
        (("petition", "Present herself at the mountain gate", "Предстать у горных врат", "sect", "Admission is the shortest path to a complete chapter."),
         ("train", "Seek a Five-Phase proof", "Искать доказательство Пяти Фаз", "landmark", "A visible proof strengthens her application."),
         ("trade", "Price an illicit scripture copy", "Узнать цену запретной копии писания", "city", "She refuses to let one elder decide her whole future.")),
        "scrap", "Smudged Five-Phase Primer", "qi_condensation",
    ),
    AuthoredNpcCore(
        "npc.shen_ru", "Elder Shen Ru", "admissions elder", "старейшина приёмного двора",
        "Protect the sect's name while recruiting people able to bear its future duties.",
        "Беречь имя секты и принимать тех, кто способен нести её будущие обязанности.",
        0.38, (PersonalityTrait.CAUTIOUS, PersonalityTrait.PRAGMATIC, PersonalityTrait.AMBITIOUS),
        (("judge", "Review admission petitions", "Рассматривать прошения о вступлении", "sect", "The next outer cohort cannot be chosen by talent alone."),
         ("inspect", "Inspect public sect conduct", "Проверить поведение учеников среди людей", "city", "Reputation is a resource the sect can exhaust."),
         ("recruit", "Observe unaffiliated prospects", "Наблюдать за вольными претендентами", "settlement", "Promising wanderers reveal themselves away from ceremony.")),
        "spirit", "Verdant Reed Returning Canon", "golden_core",
    ),
    AuthoredNpcCore(
        "npc.wei_nuo", "Wei Nuo", "Moonwell gardener", "садовник Лунного колодца",
        "Keep the Moonwell alive and conceal how badly its gathering array is straining.",
        "Сохранить Лунный колодец и скрыть, насколько истощена его собирающая формация.",
        0.31, (PersonalityTrait.CAUTIOUS, PersonalityTrait.CURIOUS, PersonalityTrait.PRAGMATIC),
        (("tend", "Tend the Moonwell beds", "Ухаживать за грядами Лунного колодца", "landmark", "The next living harvest depends on daily care."),
         ("repair", "Seek array ink quietly", "Тайно искать тушь для формации", "city", "An official request would expose the array strain."),
         ("report", "Deliver a partial harvest report", "Передать неполный отчёт об урожае", "sect", "Silence would be more suspicious than a careful half-truth.")),
        "mortal", "Dew-Nourishing Lesser Manual", "foundation",
    ),
    AuthoredNpcCore(
        "npc.yan_bo", "Yan Bo", "Jadebridge smith", "кузнец Нефритового моста",
        "Keep the quarry contract profitable without sending workers into a collapsing face.",
        "Сохранить выгоду от контракта, не отправляя рабочих под обвал.",
        0.49, (PersonalityTrait.PRAGMATIC, PersonalityTrait.GENEROUS, PersonalityTrait.AMBITIOUS),
        (("craft", "Fulfil the brace contract", "Выполнять заказ на крепи", "city", "Paid work keeps the forge and its apprentices fed."),
         ("inspect", "Inspect the quarry face", "Осмотреть забой каменоломни", "landmark", "Bad ore and bad supports leave the same corpses."),
         ("trade", "Negotiate for refined iron sand", "Торговаться за очищенный железный песок", "settlement", "His next body-tempering commission needs traceable material.")),
        "mortal", "Iron Sinew Furnace Book", "foundation",
    ),
    AuthoredNpcCore(
        "npc.cao_lian", "Magistrate Cao Lian", "city magistrate", "городской магистрат",
        "Prevent panic and keep trade moving without allowing sect interests to replace public law.",
        "Не допустить паники и остановки торговли, не позволив интересам секты подменить закон.",
        0.35, (PersonalityTrait.CAUTIOUS, PersonalityTrait.PRAGMATIC, PersonalityTrait.AMBITIOUS),
        (("judge", "Hear disputes under city law", "Разбирать споры по городскому закону", "city", "Unanswered disputes become private violence."),
         ("inspect", "Inspect the reed route", "Проверить тростниковый путь", "settlement", "Trade reports no longer agree with guard testimony."),
         ("negotiate", "Meet the sect representative", "Встретиться с представителем секты", "sect", "Public order requires cooperation without surrender.")),
        "mortal", "Clear Ledger Heart Method", "golden_core_flawed",
    ),
    AuthoredNpcCore(
        "npc.su_nian", "Su Nian", "route merchant", "хозяйка торгового пути",
        "Keep Lot Seventeen moving and turn privileged route knowledge into lasting leverage.",
        "Провести Семнадцатую партию и превратить знание путей в долговременное влияние.",
        0.57, (PersonalityTrait.PRAGMATIC, PersonalityTrait.CURIOUS, PersonalityTrait.AMBITIOUS),
        (("trade", "Open the market ledger", "Открыть рыночную книгу", "city", "Prices mean nothing until stock and buyers meet."),
         ("escort", "Follow Lot Seventeen", "Сопроводить Семнадцатую партию", "settlement", "A delayed lot can bankrupt three promises at once."),
         ("source", "Inspect a producer claim", "Проверить обещания поставщика", "landmark", "A merchant who trusts labels buys somebody else's loss.")),
        "scrap", "Counting-Breath Traveller's Leaf", "qi_condensation",
    ),
    AuthoredNpcCore(
        "npc.luo_sen", "Luo Sen", "Dawnspine hermit", "отшельник Рассветного хребта",
        "Observe the missing dusk transition before the solstice forces him to leave Reedfall.",
        "Постичь утраченный сумеречный переход до солнцестояния, когда придётся покинуть край.",
        0.52, (PersonalityTrait.CURIOUS, PersonalityTrait.CAUTIOUS, PersonalityTrait.PRAGMATIC),
        (("study", "Observe the dusk horizon", "Наблюдать сумеречный горизонт", "landmark", "Only a real transition can correct a copied diagram."),
         ("teach", "Test a possible student", "Испытать возможного ученика", "settlement", "A teaching without compatibility would only spread the flaw."),
         ("trade", "Acquire preserved Moon Dew", "Добыть сохранённую Лунную росу", "city", "The final observation cannot rely on a dry vessel.")),
        "earth", "Twin Horizons Turning Scripture", "nascent_soul",
    ),
    AuthoredNpcCore(
        "npc.gao_rui", "Gao Rui", "young courier", "юный посыльный",
        "Prove useful enough to be taught before one reckless route leaves him crippled.",
        "Доказать свою полезность и заслужить обучение, прежде чем опасный путь искалечит его.",
        0.66, (PersonalityTrait.AMBITIOUS, PersonalityTrait.GENEROUS, PersonalityTrait.CURIOUS),
        (("deliver", "Carry the morning dispatch", "Доставить утреннее послание", "settlement", "Someone is waiting on the other end of every seal."),
         ("deliver", "Carry a sealed sect reply", "Доставить запечатанный ответ секты", "sect", "A sealed reply is worth more than a dramatic rumor."),
         ("learn", "Ask for route instruction", "Просить наставления о дорогах", "city", "Speed without survival will not earn a teacher.")),
        "scrap", "Three-Step Breath Scrap", "qi_condensation",
    ),
)


SCRIPTURE_RU = {
    "npc.mei_an": ("Канон Тихого Тростникового Дыхания", "смертное", "Основание"),
    "npc.lin_shuo": ("Дыхание Горных Врат", "смертное", "Основание"),
    "npc.qiao_fen": ("Затёртая Азбука Пяти Фаз", "обрезок", "Конденсация Ци"),
    "npc.shen_ru": ("Канон Возвращающегося Зелёного Тростника", "духовное", "Золотое Ядро"),
    "npc.wei_nuo": ("Малое Руководство Вскармливания Росы", "смертное", "Основание"),
    "npc.yan_bo": ("Книга Горнила Железных Сухожилий", "смертное", "Основание"),
    "npc.cao_lian": ("Метод Сердца Чистой Книги", "смертное", "дефектное Золотое Ядро"),
    "npc.su_nian": ("Лист Счётного Дыхания Странника", "обрезок", "Конденсация Ци"),
    "npc.luo_sen": ("Писание Обращения Двух Горизонтов", "земное", "Зарождающаяся Душа"),
    "npc.gao_rui": ("Обрывок Дыхания Трёх Шагов", "обрезок", "Конденсация Ци"),
}


class NpcIntentSystem:
    """Scheduled planner and physical travel state machine."""

    def initialize_world(self, world, engine, tick: int = 0) -> None:
        for index, npc in enumerate(world.npcs):
            self.initialize_npc(npc, world, tick=tick, authored_index=index)
        self._seed_authored_relationships(engine)

    def initialize_npc(self, npc, world, tick: int = 0, authored_index: Optional[int] = None) -> None:
        core = AUTHORED_NPC_CORES[authored_index] if authored_index is not None and authored_index < len(AUTHORED_NPC_CORES) else None
        if core:
            npc.name = core.name
            npc.personality_traits = list(core.traits)
            npc.goals = [core.goal]
            # Only two of the authored cast receive Fated simulation priority;
            # importance for the other eight comes from relationships and roles,
            # not hidden plot armor.
            npc.is_fated = core.core_id in {"npc.shen_ru", "npc.luo_sen"}
            if npc.is_fated:
                npc.assign_fate_profile(force_fated=True)
        npc.authored_core_id = core.core_id if core else ""
        npc.narrative_role = core.role if core else "wandering cultivator"
        npc.narrative_role_ru = core.role_ru if core else "странствующий культиватор"
        npc.primary_scripture = {
            "grade": core.scripture_grade if core else "scrap",
            "name": core.scripture_name if core else "Uncatalogued Breathing Scrap",
            "realmCeiling": core.scripture_ceiling if core else "qi_condensation",
            "provenance": "authored possession" if core else "unverified travelling copy",
        }
        if core and core.core_id in SCRIPTURE_RU:
            name_ru, grade_ru, ceiling_ru = SCRIPTURE_RU[core.core_id]
            npc.primary_scripture.update({"nameRu": name_ru, "gradeRu": grade_ru, "realmCeilingRu": ceiling_ru})
        npc.needs = {
            "safety": round(max(0.0, 1.0 - npc.hp / max(1.0, npc.max_hp)), 3),
            "recovery": 0.0, "resources": 0.45, "belonging": 0.25 if npc.sect_id else 0.6,
            "status": 0.55 if core and PersonalityTrait.AMBITIOUS in core.traits else 0.3,
            "knowledge": 0.6 if core and PersonalityTrait.CURIOUS in core.traits else 0.25,
        }
        npc.risk_tolerance = core.risk_tolerance if core else self._trait_risk(npc)
        npc.beliefs = []
        npc.relationship_memories = []
        npc.obligations = []
        npc.current_task = {}
        npc.travel_state = {}
        npc.journey_history = []
        npc.task_history = []
        npc.simulation_tier = "background"
        npc.next_plan_tick = int(tick) + (npc.id % 5)
        npc.schedule = {"duty": "06–18", "personal": "18–22", "rest": "22–06"}
        npc.planner_explanation = "No plan has been formed yet."
        npc.intent_confidence = 0.0
        npc.owned_resource_ids = []
        home = world.get_place(npc.current_place_id) if npc.current_place_id is not None else None
        if home:
            self.learn_fact(npc, f"place:{home.id}:location", "place_location", home.id, home.id, 1.0, "observed", home.stable_id, tick)
            self.learn_fact(npc, f"place:{home.id}:danger", "place_danger", home.id, int(home.danger), 0.95, "observed", home.stable_id, tick)
        if core:
            for plan in core.plans:
                target = self._find_place(world, plan[3], npc, prefer_other=False, allow_unknown=True)
                if target:
                    self.learn_fact(npc, f"place:{target.id}:location", "place_location", target.id, target.id, 0.9, "prior_experience", core.core_id, tick)
                    self.learn_fact(npc, f"place:{target.id}:danger", "place_danger", target.id, int(target.danger), 0.72, "prior_experience", core.core_id, tick)
        else:
            # A procedural local knows the public geography of their home
            # region, not the complete world registry.
            for target in [place for place in world.places if place.region_id == npc.region_id]:
                self.learn_fact(npc, f"place:{target.id}:location", "place_location", target.id, target.id, 0.82, "prior_experience", npc.stable_id, tick)
                self.learn_fact(npc, f"place:{target.id}:danger", "place_danger", target.id, int(target.danger), 0.68, "prior_experience", npc.stable_id, tick)

    @staticmethod
    def _trait_risk(npc) -> float:
        value = 0.46
        if PersonalityTrait.CAUTIOUS in npc.personality_traits:
            value -= 0.18
        if PersonalityTrait.AMBITIOUS in npc.personality_traits:
            value += 0.12
        if PersonalityTrait.CRUEL in npc.personality_traits or PersonalityTrait.VENGEFUL in npc.personality_traits:
            value += 0.12
        return max(0.12, min(0.82, value))

    def _seed_authored_relationships(self, engine) -> None:
        by_core = {getattr(npc, "authored_core_id", ""): npc for npc in engine.world.npcs}
        links = (
            ("npc.mei_an", "npc.wei_nuo", {"trust": 24, "respect": 18}, "Shared responsibility for the Moon Dew reserve"),
            ("npc.lin_shuo", "npc.yan_bo", {"trust": 16, "obligation": 28}, "Yan Bo supplied braces during a quarry collapse"),
            ("npc.qiao_fen", "npc.shen_ru", {"respect": 22, "fear": 11}, "An admission judgment remains unresolved"),
            ("npc.cao_lian", "npc.su_nian", {"trust": 12, "respect": 15}, "Route testimony kept a false panic from spreading"),
            ("npc.luo_sen", "npc.gao_rui", {"affection": 10, "respect": 8}, "A courier once returned a lost observation scroll"),
        )
        for left_id, right_id, axes, detail in links:
            left, right = by_core.get(left_id), by_core.get(right_id)
            if not left or not right:
                continue
            engine.relationship_manager.adjust_axes(left.id, right.id, axes, "authored_history", 0, detail)
        left, right = by_core.get("npc.lin_shuo"), by_core.get("npc.yan_bo")
        if left and right:
            engine.relationship_manager.record_obligation(left.id, right.id, "Repay the emergency brace shipment", due_tick=45 * 24)

    @staticmethod
    def learn_fact(
        npc, fact_id: str, predicate: str, subject_id: Any, value: Any,
        confidence: float, source_type: str, source_id: Any, tick: int,
    ) -> dict:
        belief = {
            "factId": str(fact_id), "predicate": predicate, "subjectId": subject_id,
            "value": value, "confidence": round(max(0.0, min(1.0, confidence)), 3),
            "sourceType": source_type, "sourceId": source_id, "learnedTick": int(tick),
        }
        existing = next((row for row in getattr(npc, "beliefs", []) if row.get("factId") == belief["factId"]), None)
        if existing:
            if belief["confidence"] >= float(existing.get("confidence", 0.0)):
                existing.update(belief)
            return existing
        npc.beliefs.append(belief)
        npc.beliefs = npc.beliefs[-80:]
        return belief

    @staticmethod
    def belief(npc, predicate: str, subject_id: Any = None) -> Optional[dict]:
        rows = [
            row for row in getattr(npc, "beliefs", [])
            if row.get("predicate") == predicate and (subject_id is None or row.get("subjectId") == subject_id)
        ]
        return max(rows, key=lambda row: (float(row.get("confidence", 0.0)), int(row.get("learnedTick", 0))), default=None)

    def publish_observed_fact(self, world, predicate: str, subject_id: Any, value: Any, place_id: Any, tick: int, source_id: Any) -> list[int]:
        observers = []
        for npc in world.npcs:
            if npc.is_alive and not getattr(npc, "travel_state", {}).get("active") and npc.current_place_id == place_id:
                self.learn_fact(npc, f"{predicate}:{subject_id}:{tick}", predicate, subject_id, value, 1.0, "witnessed", source_id, tick)
                observers.append(npc.id)
        return observers

    def knows(self, npc, predicate: str, subject_id: Any = None, min_confidence: float = 0.55) -> bool:
        row = self.belief(npc, predicate, subject_id)
        return bool(row and float(row.get("confidence", 0.0)) >= min_confidence)

    def lod_for(self, npc, engine) -> str:
        if npc.is_fated:
            return "fated"
        if engine.player and npc.id in engine.player.tracked_npcs:
            return "tracked"
        if engine.is_npc_known(npc.id):
            return "known"
        return "background"

    def tick(self, npc, world, engine, tick: int) -> dict:
        if not npc.is_alive:
            return {"action": "dead", "events": []}
        npc.simulation_tier = self.lod_for(npc, engine)
        events: list[dict] = []
        self._update_needs(npc, world)
        if getattr(npc, "travel_state", {}).get("active"):
            events.extend(self._advance_travel(npc, world, engine, tick))
            return {"action": "travel", "events": events}
        if getattr(npc, "current_task", {}).get("status") == "executing":
            if tick >= int(npc.current_task.get("endTick", tick)):
                events.extend(self._complete_task(npc, world, engine, tick))
            return {"action": npc.current_task.get("type", "task") if npc.current_task else "idle", "events": events}
        if tick < int(getattr(npc, "next_plan_tick", 0)):
            return {"action": "idle", "events": []}
        interval = LOD_INTERVALS.get(npc.simulation_tier, 24)
        npc.next_plan_tick = int(tick) + interval
        events.extend(self._form_plan(npc, world, engine, tick))
        return {"action": npc.current_task.get("type", "idle") if npc.current_task else "idle", "events": events}

    def _update_needs(self, npc, world) -> None:
        place = world.get_place(npc.current_place_id) if npc.current_place_id is not None else None
        danger = int(getattr(place, "danger", 4))
        npc.needs["safety"] = round(max(0.0, 1.0 - npc.hp / max(1.0, npc.max_hp)) + danger / 24.0, 3)
        npc.needs["recovery"] = round(max(0.0, 1.0 - npc.hp / max(1.0, npc.max_hp)) + len(npc.wounds) * 0.15, 3)
        npc.needs["resources"] = min(1.0, float(npc.needs.get("resources", 0.3)) + 0.01)

    def _core_for(self, npc) -> Optional[AuthoredNpcCore]:
        return next((core for core in AUTHORED_NPC_CORES if core.core_id == getattr(npc, "authored_core_id", "")), None)

    def _form_plan(self, npc, world, engine, tick: int) -> list[dict]:
        core = self._core_for(npc)
        hour = tick % 24
        if npc.needs.get("recovery", 0.0) >= 0.42:
            plan = ("recover", "Recover from wounds", "Восстановиться после ран", "settlement", "Continuing while wounded risks every other goal.")
        elif core:
            day = tick // 24
            plan = core.plans[(day + npc.id) % len(core.plans)]
        else:
            plan = self._procedural_plan(npc, hour)
        task_type, label, label_ru, destination_kind, why = plan
        target = self._find_place(world, destination_kind, npc, prefer_other=task_type in {"deliver", "escort", "trade", "inspect", "source"})
        if not target:
            npc.planner_explanation = f"Could not identify a known place for: {label}."
            return []
        risk, risk_source = self._estimate_risk(npc, target)
        if risk > npc.risk_tolerance + 0.26 and task_type not in {"guard", "inspect", "study"}:
            safer = self._find_place(world, "settlement", npc, prefer_other=False)
            if safer:
                target = safer
                task_type, label, label_ru = "prepare", "Prepare a safer route", "Подготовить более безопасный путь"
                why = f"Known risk exceeded tolerance ({risk:.2f} > {npc.risk_tolerance:.2f})."
                risk, risk_source = self._estimate_risk(npc, target)
        utility = self._utility(npc, task_type, risk)
        task = {
            "taskId": f"task:{npc.id}:{tick}", "type": task_type,
            "intent": label, "intentRu": label_ru, "why": why,
            "source": "authored role" if core else "needs and known opportunities",
            "targetPlaceId": target.id, "targetPlaceName": target.name,
            "riskEstimate": round(risk, 3), "riskSource": risk_source,
            "utility": round(utility, 3), "status": "reserved",
            "plannedTick": int(tick), "scheduleWindow": self._schedule_window(hour),
        }
        npc.current_task = task
        npc.planner_explanation = f"{label}: {why} Utility {utility:.2f}; risk {risk:.2f} from {risk_source}."
        npc.intent_confidence = 1.0
        if npc.current_place_id != target.id:
            return self._start_travel(npc, world, engine, target, tick)
        self._begin_task(npc, tick)
        return []

    @staticmethod
    def _procedural_plan(npc, hour: int) -> tuple[str, str, str, str, str]:
        if hour >= 22 or hour < 6:
            return "recover", "Rest under shelter", "Отдыхать под защитой", "settlement", "The night schedule reserves time for recovery."
        if npc.needs.get("resources", 0.0) > 0.65:
            return "trade", "Seek provisions", "Искать припасы", "city", "Current possessions do not support the next cultivation cycle."
        if npc.needs.get("knowledge", 0.0) > 0.5:
            return "study", "Investigate a known landmark", "Исследовать известное место", "landmark", "A known clue may answer the current bottleneck."
        return "cultivate", "Cultivate in safety", "Совершенствоваться в безопасности", "settlement", "No urgent duty outweighs steady cultivation."

    @staticmethod
    def _schedule_window(hour: int) -> str:
        return "duty" if 6 <= hour < 18 else "personal" if 18 <= hour < 22 else "rest"

    def _find_place(self, world, kind: str, npc, prefer_other: bool, allow_unknown: bool = False) -> Any:
        candidates = [place for place in world.places if place.kind == kind]
        known_ids = {
            int(row.get("subjectId")) for row in getattr(npc, "beliefs", [])
            if row.get("predicate") == "place_location" and str(row.get("subjectId", "")).isdigit()
        }
        known = [place for place in candidates if place.id in known_ids]
        if known:
            candidates = known
        elif not allow_unknown:
            current = world.get_place(npc.current_place_id) if npc.current_place_id is not None else None
            return current if current and current.kind == kind else None
        if prefer_other:
            other = [place for place in candidates if place.id != npc.current_place_id]
            if other:
                candidates = other
        if not candidates:
            return world.get_place(npc.current_place_id) if npc.current_place_id is not None else None
        # Stable selection gives a recurring personal geography without random teleportation.
        return sorted(candidates, key=lambda place: (place.region_id != npc.region_id, place.id))[npc.id % len(candidates)]

    def _estimate_risk(self, npc, target) -> tuple[float, str]:
        belief = self.belief(npc, "place_danger", target.id)
        if belief:
            return min(1.0, int(belief.get("value", 5)) / 10.0), f"{belief.get('sourceType')}:{belief.get('sourceId')}"
        return 0.5, "unknown-place prior"

    @staticmethod
    def _utility(npc, task_type: str, risk: float) -> float:
        relief = {
            "recover": npc.needs.get("recovery", 0.0) * 1.4,
            "trade": npc.needs.get("resources", 0.0),
            "gather": npc.needs.get("resources", 0.0),
            "study": npc.needs.get("knowledge", 0.0),
            "learn": npc.needs.get("knowledge", 0.0),
        }.get(task_type, 0.55)
        duty = 0.5 if task_type in {"heal", "guard", "craft", "judge", "deliver", "report", "tend"} else 0.1
        return relief + duty + 0.2 - risk * (1.0 - npc.risk_tolerance)

    def _start_travel(self, npc, world, engine, target, tick: int) -> list[dict]:
        origin = world.get_place(npc.current_place_id) if npc.current_place_id is not None else None
        if origin:
            from_x, from_y = origin.map_x, origin.map_y
            origin_name = origin.name
        else:
            region = next((row for row in world.regions if row.id == npc.region_id), world.regions[0])
            from_x, from_y, origin_name = region.map_x, region.map_y, region.name
        distance = math.hypot(target.map_x - from_x, target.map_y - from_y)
        realm_speed = 1.0 + max(0, npc.cultivation.stage - 1) * 0.24 + max(0, npc.cultivation.sublevel - 1) * 0.018
        duration = max(3, int(math.ceil((5.0 + distance * 54.0) / realm_speed)))
        travel = {
            "journeyId": f"journey:{npc.id}:{tick}", "active": True, "status": "en_route",
            "originPlaceId": getattr(origin, "id", None), "originName": origin_name,
            "destinationPlaceId": target.id, "destinationName": target.name,
            "originRegionId": npc.region_id, "destinationRegionId": target.region_id,
            "fromX": from_x, "fromY": from_y, "toX": target.map_x, "toY": target.map_y,
            "intent": npc.current_task["intent"], "intentRu": npc.current_task["intentRu"],
            "why": npc.current_task["why"], "departTick": int(tick),
            "arrivalTick": int(tick) + duration, "duration": duration,
            "progress": 0.0, "route": f"{origin_name} → {target.name}",
            "riskEstimate": npc.current_task["riskEstimate"], "result": "",
        }
        npc.travel_state = travel
        npc.current_task["status"] = "reserved_for_arrival"
        npc.current_action = AIAction.EXPLORE
        npc.journey_history.append(dict(travel))
        npc.journey_history = npc.journey_history[-20:]
        if self._visible(npc, engine):
            return [{
                "type": "npc_journey_departure",
                "message": f"{npc.name} departed {origin_name} for {target.name}: {travel['intent']}.",
                "data": {"character_id": npc.id, **self._public_journey(travel)},
            }]
        return []

    def _advance_travel(self, npc, world, engine, tick: int) -> list[dict]:
        travel = npc.travel_state
        duration = max(1, int(travel["duration"]))
        travel["progress"] = round(max(0.0, min(1.0, (tick - int(travel["departTick"])) / duration)), 4)
        if tick < int(travel["arrivalTick"]):
            return []
        target = world.get_place(travel["destinationPlaceId"])
        if not target:
            travel.update({"active": False, "status": "failed", "result": "Destination no longer exists."})
            npc.current_task = {}
            return []
        npc.current_place_id = target.id
        npc.region_id = target.region_id
        travel.update({"active": False, "status": "arrived", "progress": 1.0, "result": f"Arrived at {target.name} and began the intended task."})
        if npc.journey_history:
            npc.journey_history[-1].update(travel)
        self.learn_fact(npc, f"place:{target.id}:danger", "place_danger", target.id, int(target.danger), 1.0, "observed", target.stable_id, tick)
        self._begin_task(npc, tick)
        if self._visible(npc, engine):
            return [{
                "type": "npc_journey_arrival",
                "message": f"{npc.name} arrived at {target.name} and began: {travel['intent']}.",
                "data": {"character_id": npc.id, **self._public_journey(travel)},
            }]
        return []

    def _begin_task(self, npc, tick: int) -> None:
        duration = {
            "heal": 8, "guard": 10, "craft": 10, "judge": 8, "study": 7,
            "cultivate": 8, "recover": 8, "deliver": 4, "escort": 8,
        }.get(npc.current_task.get("type"), 6)
        npc.current_task.update({"status": "executing", "startTick": int(tick), "endTick": int(tick) + duration})
        action_map = {
            "cultivate": AIAction.CULTIVATE, "study": AIAction.SEEK_MENTOR,
            "learn": AIAction.SEEK_MENTOR, "recover": AIAction.REST,
            "guard": AIAction.FIGHT,
        }
        npc.current_action = action_map.get(npc.current_task.get("type"), AIAction.EXPLORE)

    def _complete_task(self, npc, world, engine, tick: int) -> list[dict]:
        task = npc.current_task
        task_type = task.get("type")
        place = world.get_place(npc.current_place_id)
        result = "The intended work was completed."
        if task_type == "cultivate":
            region = next((row for row in world.regions if row.id == npc.region_id), None)
            gain = npc.cultivate(qi_density=getattr(region, "qi_density", 5), current_tick=tick)
            result = f"Cultivation advanced by {gain:.2f}."
        elif task_type == "recover":
            healed = npc.heal(npc.max_hp * 0.22)
            result = f"Recovered {healed:.1f} health."
        elif task_type in {"trade", "source", "gather", "craft"}:
            npc.needs["resources"] = max(0.05, npc.needs.get("resources", 0.5) - 0.35)
            result = "The material obligation advanced through real local work."
        elif task_type in {"study", "learn", "inspect"} and place:
            self.learn_fact(npc, f"place:{place.id}:condition:{tick // 24}", "place_condition", place.id, "personally inspected", 1.0, "observed", place.stable_id, tick)
            npc.needs["knowledge"] = max(0.05, npc.needs.get("knowledge", 0.4) - 0.3)
            result = "A personally observed place fact entered memory."
        elif task_type in {"heal", "guard", "judge", "deliver", "report", "tend", "repair", "petition", "recruit", "negotiate", "teach", "train", "escort"}:
            result = "The duty reached its scheduled end without being replaced by a random action."
        completed = {**task, "status": "completed", "completedTick": int(tick), "result": result}
        npc.task_history.append(completed)
        npc.task_history = npc.task_history[-24:]
        npc.current_task = {}
        npc.current_action = None
        npc.next_plan_tick = int(tick) + LOD_INTERVALS.get(npc.simulation_tier, 24)
        self._share_one_rumor(npc, world, tick)
        if self._visible(npc, engine) and task_type in {"heal", "guard", "judge", "study", "deliver", "petition", "teach", "inspect"}:
            return [{
                "type": "npc_task_complete", "message": f"{npc.name} completed: {task.get('intent')}. {result}",
                "data": {"character_id": npc.id, "task": completed},
            }]
        return []

    def _share_one_rumor(self, speaker, world, tick: int) -> None:
        if not speaker.beliefs:
            return
        listeners = [
            npc for npc in world.npcs if npc.is_alive and npc.id != speaker.id
            and npc.current_place_id == speaker.current_place_id and not getattr(npc, "travel_state", {}).get("active")
        ]
        if not listeners:
            return
        belief = max(speaker.beliefs, key=lambda row: (float(row.get("confidence", 0)), int(row.get("learnedTick", 0))))
        listener = sorted(listeners, key=lambda npc: npc.id)[(tick + speaker.id) % len(listeners)]
        self.learn_fact(
            listener, belief["factId"], belief["predicate"], belief["subjectId"], belief["value"],
            float(belief.get("confidence", 0.5)) * 0.72, "heard_from", speaker.id, tick,
        )

    @staticmethod
    def _visible(npc, engine) -> bool:
        return bool(engine.is_npc_known(npc.id) or (engine.player and npc.id in engine.player.tracked_npcs))

    @staticmethod
    def _public_journey(travel: dict) -> dict:
        return {
            key: travel.get(key) for key in (
                "journeyId", "status", "originPlaceId", "originName", "destinationPlaceId",
                "destinationName", "intent", "intentRu", "why", "departTick", "arrivalTick",
                "duration", "progress", "route", "riskEstimate", "result",
            )
        }

    @staticmethod
    def map_position(npc, world, tick: int) -> Optional[tuple[float, float, int]]:
        travel = getattr(npc, "travel_state", {})
        if travel.get("active"):
            duration = max(1, int(travel.get("duration", 1)))
            progress = max(0.0, min(1.0, (tick - int(travel.get("departTick", tick))) / duration))
            x = float(travel["fromX"]) + (float(travel["toX"]) - float(travel["fromX"])) * progress
            y = float(travel["fromY"]) + (float(travel["toY"]) - float(travel["fromY"])) * progress
            region_id = int(travel["originRegionId"] if progress < 0.5 else travel["destinationRegionId"])
            return x, y, region_id
        place = world.get_place(npc.current_place_id) if npc.current_place_id is not None else None
        if place:
            return place.map_x, place.map_y, place.region_id
        return None
