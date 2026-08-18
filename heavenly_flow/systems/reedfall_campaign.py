"""M8 authored vertical-slice campaign for Reedfall Basin.

This aggregate owns onboarding, province causality, finite situated events,
regional resolution and cross-life reports. It deliberately does not replace
the economy, sect or story systems: it connects their state into one campaign.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class CampaignEventDefinition:
    event_id: str
    name: str
    name_ru: str
    place_definition_id: str
    cause: str
    cause_ru: str
    effect: str


@dataclass(frozen=True)
class ScriptureTrailDefinition:
    scripture_id: str
    name: str
    name_ru: str
    tier: str
    owner: str
    provenance: str
    ceiling: str
    acquisition_arc: str
    method_family: str


# Three damaged beginnings, three attainable replacements, two distant trails.
# None of the latter five can be rolled from the Heavenly Eye.
SCRIPTURE_TRAILS: tuple[ScriptureTrailDefinition, ...] = (
    ScriptureTrailDefinition("scripture.scrap.cracked_five_phases", "Cracked Five-Phase Beggar Cycle", "Треснувший нищенский круг Пяти Фаз", "damaged", "Mei An", "copied from a flood-rotted clinic ledger", "Qi Condensation", "diagnosis in Reedbank", "five_elements"),
    ScriptureTrailDefinition("scripture.scrap.faded_yin_yang", "Faded Yin-Yang Grave Leaf", "Выцветший могильный лист Инь-Ян", "damaged", "Reedbank mortuary", "taken from an unnamed pauper grave", "Qi Condensation", "diagnosis in Reedbank", "yin_yang"),
    ScriptureTrailDefinition("scripture.scrap.tarnished_body", "Tarnished Body-Tempering Notes", "Потускневшие записи закалки тела", "damaged", "Lin Shuo", "a quarry safety copy with the tempering order reversed", "Qi Condensation", "diagnosis in Reedbank", "precious_body"),
    ScriptureTrailDefinition("scripture.verdant_reed.returning_canon", "Verdant Reed Returning Canon", "Канон Возвращающегося Зелёного Тростника", "spirit", "Verdant Reed Scripture Hall", "copied under council seal; taught by Shen Ru", "Golden Core", "membership, service and the Trial of Three Proofs", "five_elements"),
    ScriptureTrailDefinition("scripture.verdant_reed.quiet_moon", "Quiet Moon Reed Turning", "Обращение Тихого Лунного Тростника", "mortal", "Mei An and Luo Sen", "medical leaves split between clinic and mortuary", "Foundation Establishment", "resolve the promised dose and dusk diagram debts", "yin_yang"),
    ScriptureTrailDefinition("scripture.verdant_reed.rooted_sinew", "Rooted Reed Sinew Record", "Запись Укоренённых Тростниковых Сухожилий", "mortal", "Wei Nuo", "worker testimony corrected the sect's damaged copy", "Foundation Establishment", "quarry service, wound recovery and sect contribution", "precious_body"),
    ScriptureTrailDefinition("scripture.trail.heaven_river_concordance", "Heaven-River Concordance", "Согласование Небесной Реки", "high_trail", "the absent Surveyor Court", "only the Drowned Observatory's restored ledger names its last custodian", "Nascent Soul trail", "stabilize the basin without privatizing the array; follow the court beyond Reedfall", "five_elements"),
    ScriptureTrailDefinition("scripture.trail.black_sun_bone_altar", "Black-Sun Bone Altar Scripture", "Писание Костяного Алтаря Чёрного Солнца", "high_trail", "a sealed demonic lineage", "bones beneath the old weir carry a partial oath-mark", "Nascent Soul trail", "publish the dead, survive the inverted regulator and pursue the oath's owner", "body_yin"),
)


CAMPAIGN_EVENTS: tuple[CampaignEventDefinition, ...] = (
    CampaignEventDefinition("event.reedbank.dry_lower_field", "Dry Lower Field", "Высохшее нижнее поле", "place.reedbank_hamlet", "The river fell after the Metal line was cut.", "Река обмелела после разрыва жилы Металла.", "water_pressure"),
    CampaignEventDefinition("event.reedbank.clinic_queue", "Clinic Queue at Dawn", "Очередь у лекаря на рассвете", "place.reedbank_hamlet", "The missed Moon Dew lot left Mei choosing between named patients.", "Пропавшая партия лунной росы заставила Мэй выбирать между конкретными больными.", "medicine_pressure"),
    CampaignEventDefinition("event.reedbank.brace_dispute", "Two Families, One Brace", "Две семьи и одна распорка", "place.reedbank_hamlet", "The irrigation gate and a roof require the same timber.", "Шлюзу и крыше нужна одна и та же древесина.", "settlement_split"),
    CampaignEventDefinition("event.reedbank.frog_silence", "The Frogs Fall Silent", "Лягушки умолкли", "place.reedbank_hamlet", "Migrating predators reached the clinic road.", "Вытесненные хищники добрались до дороги к лекарю.", "beast_pressure"),
    CampaignEventDefinition("event.jadebridge.toll_ration", "Rationed Bridge Passes", "Ограниченные пропуска", "place.jadebridge_city", "The magistrate priced delay into every caravan permit.", "Управитель включил задержку в цену каждого караванного пропуска.", "city_pressure"),
    CampaignEventDefinition("event.jadebridge.seal_market", "A Perfect False Seal", "Безупречная фальшивая печать", "place.jadebridge_city", "A clerk sold sect access using legitimate array ink.", "Писец продал доступ в секту, использовав настоящую тушь формаций.", "legal_evidence"),
    CampaignEventDefinition("event.jadebridge.quarry_contract", "Contract Without a Mine", "Договор без шахты", "place.jadebridge_city", "Iron was sold before the north shaft was declared safe.", "Железо продали до признания северной шахты безопасной.", "mine_pressure"),
    CampaignEventDefinition("event.jadebridge.empty_tavern", "The Empty Caravan Table", "Пустой караванный стол", "place.jadebridge_city", "A route closed; the tavern knows who failed to arrive.", "Маршрут закрылся; в таверне знают, кто не прибыл.", "route_rumor"),
    CampaignEventDefinition("event.verdant.garden_draw", "Moonwell Draw Increases", "Расход Лунного колодца растёт", "place.verdant_reed_sect", "The sect protected its garden by pulling more Water and Wood Qi.", "Секта защищает сад, вытягивая больше ци Воды и Дерева.", "garden_pressure"),
    CampaignEventDefinition("event.verdant.open_clinic_vote", "Vote on the Outer Clinic", "Голосование об открытой лечебнице", "place.verdant_reed_sect", "Reformers demand public medicine while elders count sect reserves.", "Реформаторы требуют открыть лекарства, а старейшины считают запасы.", "sect_split"),
    CampaignEventDefinition("event.verdant.applicant_duel", "Witnesses Before the Duel", "Свидетели до поединка", "place.verdant_reed_sect", "An applicant arranged rules before drawing a blade.", "Претендент сперва обеспечил правила и свидетелей, а затем обнажил клинок.", "institutional_threat"),
    CampaignEventDefinition("event.verdant.missing_leaf", "A Missing Scripture Leaf", "Пропавший лист писания", "place.verdant_reed_sect", "A hall copy vanished through a seal the registry accepts.", "Копия из зала исчезла по печати, которую регистр считает настоящей.", "scripture_trail"),
    CampaignEventDefinition("event.siltwood.wolf_tracks", "One Wolf's Crooked Tracks", "Кривой след одинокого волка", "place.siltwood_marsh", "The animal circles people because its old den is occupied.", "Зверь кружит у людей, потому что его прежнее логово занято.", "beast_pressure"),
    CampaignEventDefinition("event.siltwood.promised_dew", "Dew Already Promised", "Уже обещанная роса", "place.siltwood_marsh", "Every drop has two owners before it is gathered.", "У каждой капли два владельца ещё до сбора.", "medicine_pressure"),
    CampaignEventDefinition("event.siltwood.red_mist_front", "Red Mist Moves North", "Красный туман движется на север", "place.siltwood_marsh", "Fire pressure follows the broken elemental circulation.", "Давление Огня идёт по следу разрушенного стихийного цикла.", "ley_knowledge"),
    CampaignEventDefinition("event.siltwood.smuggler_boat", "Boat Without Lanterns", "Лодка без фонарей", "place.siltwood_marsh", "A disputed harvest travels outside city and sect records.", "Спорный урожай идёт в обход городских и сектантских записей.", "ownership_evidence"),
    CampaignEventDefinition("event.dawnspine.reverse_rain", "Rain Climbs the Ridge", "Дождь поднимается на хребет", "place.dawnspine_ridge", "The Observatory draws Water uphill through a damaged line.", "Обсерватория тянет Воду вверх по повреждённой жиле.", "ley_knowledge"),
    CampaignEventDefinition("event.dawnspine.storm_glass", "A New Crack in Storm Glass", "Новая трещина в грозовом стекле", "place.dawnspine_ridge", "Pressure changed after the quarry's latest extraction.", "Давление изменилось после последней выработки каменоломни.", "mine_evidence"),
    CampaignEventDefinition("event.dawnspine.shrine_debt", "The Surveyor's Unpaid Incense", "Неоплаченные благовония землемера", "place.dawnspine_ridge", "A dead surveyor pledged a diagram to the ridge shrine.", "Погибший землемер обещал диаграмму святилищу хребта.", "diagram_trail"),
    CampaignEventDefinition("event.quarry.hot_brace", "A Brace Too Hot to Touch", "Раскалённая распорка", "place.hollow_iron_quarry", "Earth and Fire pressure occupy the void left by Metal.", "Давление Земли и Огня заполняет пустоту после Металла.", "mine_pressure"),
    CampaignEventDefinition("event.quarry.quiet_offer", "Foreman Gao's Quiet Offer", "Тихое предложение старшины Гао", "place.hollow_iron_quarry", "The next caravan is worth more than an honest warning.", "Следующий караван стоит дороже честного предупреждения.", "corruption_evidence"),
    CampaignEventDefinition("event.quarry.worker_cough", "Iron Dust in the Clinic Cloth", "Железная пыль на ткани лекаря", "place.hollow_iron_quarry", "Workers carry the mine's hidden condition into Reedbank.", "Рабочие приносят скрытое состояние шахты в Тростниковую Заводь.", "worker_pressure"),
    CampaignEventDefinition("event.observatory.five_shadows", "Five Shadows at Noon", "Пять теней в полдень", "place.drowned_observatory", "The regulator cycles five incompatible states at once.", "Регулятор одновременно проходит пять несовместимых состояний.", "climax_pressure"),
    CampaignEventDefinition("event.observatory.weir_bones", "Names Beneath the Weir", "Имена под плотиной", "place.drowned_observatory", "The first sealing buried its labor and its testimony.", "Первая печать похоронила и рабочих, и их свидетельства.", "legacy_evidence"),
)


PROLOGUE_SCENES = (
    {
        "title": "Чужая смерть", "subtitle": "Девять лет назад · первый разлом",
        "body": "Небо над Тростниковой котловиной стало красным. Это тело уже не спасти, но одна вещь ещё может пережить ночь.",
        "choices": (
            ("save_slate", "Спасти мерную пластину", "Будущие землемеры получат истинную запись пяти жил."),
            ("save_herbalist", "Вытащить раненую травницу", "Мэй будет помнить неизвестного, который отдал ей последние минуты."),
            ("save_brace", "Удержать шахтную распорку", "Несколько рабочих уйдут живыми, но причина обвала останется скрыта."),
        ),
    },
    {
        "title": "Последний свидетель", "subtitle": "Вода уже выше груди",
        "body": "Рядом остался один человек. Можно передать только одно — предупреждение, имя погибших или вещь без объяснения.",
        "choices": (
            ("warn_lines", "Предупредить о пяти жилах", "Свидетель запомнит причину, но не ваше имя."),
            ("name_dead", "Назвать погибших", "У катастрофы появятся имена и будущие требования."),
            ("carry_token", "Передать треснувший жетон", "Предмет сохранит происхождение, но его смысл придётся раскрыть."),
        ),
    },
    {
        "title": "Эпитафия без награды", "subtitle": "Это была не ваша жизнь",
        "body": "Тело умерло из-за разлома, незакреплённой шахты и решения остаться. Никаких очков Дао: только изменившийся мир.",
        "choices": (("continue", "Пусть пройдёт девять лет", "Мир продолжит жить без героя."),),
    },
    {
        "title": "Заимствованное утро", "subtitle": "Тростниковая Заводь · новая жизнь",
        "body": "Мэй говорит, что чужое дыхание в ваших меридианах продержится около ста двадцати дней. Хорошей техники у вас нет — только один из трёх позорных обрывков.",
        "choices": (
            ("method.five_elements.fragmented", "Нищенский круг Пяти Фаз", "Гибкий, но неполный цикл; дисбаланс калечит меридианы."),
            ("method.yin_yang.faded_turning", "Могильный лист Инь-Ян", "Сильнее на переходах, но утрачена безопасная сумеречная схема."),
            ("method.precious_body.tarnished", "Потускневшая закалка тела", "Дешёвая копия закаляет части в опасном порядке."),
        ),
    },
)


class ReedfallCampaignSystem:
    """Persistent M8 campaign state and its single mutation path."""

    def __init__(self):
        self.version = "m8"
        self.prologue_stage = 0
        self.prologue_status = "pending"
        self.prologue_facts: list[str] = []
        self.method_confirmed = False
        self.onboarding_stage = 0
        self.place_states: dict[str, str] = {}
        self.preparation = {
            "ley_knowledge": 0, "mine_stability": 0, "garden_draw": 0,
            "city_cooperation": 0, "beast_pressure": 2, "sect_split": 2,
            "trusted_actors": 0, "observatory_access": 0,
            "player_foundation": 0, "method_completion": 0,
        }
        self.event_history: list[dict] = []
        self.next_event_index = 0
        self.last_event_tick = -9999
        self.climax_status = "locked"
        self.climax_outcome = ""
        self.legacy_claims: list[dict] = []
        self.second_life_report: dict = {}
        self.life_index = 0

    def initialize(self, world, player, engine, new_life: bool = False) -> None:
        if not world or not player:
            return
        for place in world.places:
            self.place_states.setdefault(place.definition_id, place.province_state)
        if new_life:
            self.prologue_status = "complete"
            self.method_confirmed = True
            self.onboarding_stage = 4
            self._set_nav_unlocks(player, fully_open=True)
            return
        # Only Reedbank, Jadebridge and the road between them are initially known.
        for place in world.places:
            place.discovered = place.definition_id in {"place.reedbank_hamlet", "place.jadebridge_city"}
        for route in world.routes:
            route.discovered = route.route_id == "route.reedbank_jadebridge"
        self._set_nav_unlocks(player, fully_open=False)
        previous_speed = engine.time_system.speed.value
        engine._acquire_pause_token("campaign:prologue", previous_speed)

    @staticmethod
    def _set_nav_unlocks(player, fully_open: bool) -> None:
        defaults = {
            "nav_world": True, "nav_cultivator": True,
            "nav_fates": fully_open, "nav_inventory": fully_open,
            "nav_battles": fully_open, "nav_sects": fully_open,
            "nav_chronicle": fully_open, "method_intro": fully_open,
            "session_planner": fully_open,
        }
        player.feature_unlocks.update(defaults)

    def pending_projection(self, language: str = "ru") -> dict:
        if self.prologue_status != "pending":
            return {}
        scene = PROLOGUE_SCENES[min(self.prologue_stage, len(PROLOGUE_SCENES) - 1)]
        return {
            "pending": True, "stage": self.prologue_stage, "title": scene["title"],
            "subtitle": scene["subtitle"], "body": scene["body"],
            "canSkip": self.prologue_stage == 0,
            "choices": [{"id": row[0], "label": row[1], "description": row[2]} for row in scene["choices"]],
        }

    def resolve_prologue(self, choice_id: str, engine) -> tuple[bool, str]:
        if self.prologue_status != "pending":
            return False, "The prologue is already complete."
        scene = PROLOGUE_SCENES[self.prologue_stage]
        if choice_id not in {row[0] for row in scene["choices"]}:
            return False, "Unknown prologue choice."
        self.prologue_facts.append(choice_id)
        if self.prologue_stage == 0:
            self._apply_first_breach_fact(choice_id, engine)
        if self.prologue_stage == len(PROLOGUE_SCENES) - 1:
            self._choose_starter_method(choice_id, engine)
            self._finish_prologue(engine)
            return True, "A borrowed life begins in Reedbank."
        self.prologue_stage += 1
        return True, "The remembered death continues."

    def skip_prologue(self, fact_id: str, engine) -> tuple[bool, str]:
        if self.prologue_status != "pending" or fact_id not in {"save_slate", "save_herbalist", "save_brace"}:
            return False, "Choose what survived the first breach."
        self.prologue_facts.extend([fact_id, "warn_lines", "prologue_skipped"])
        self._apply_first_breach_fact(fact_id, engine)
        self.prologue_stage = len(PROLOGUE_SCENES) - 1
        return True, "The death was skipped; choose the damaged scripture that begins this life."

    def _apply_first_breach_fact(self, fact_id: str, engine) -> None:
        if fact_id == "save_slate":
            self.preparation["ley_knowledge"] += 1
        elif fact_id == "save_herbalist":
            self.preparation["trusted_actors"] += 1
        else:
            self.preparation["mine_stability"] += 1
        engine.add_event("prologue_fact", "The first breach left a fact in the world, not a stat bonus.", {"fact": fact_id, "significance": "turning_point"})

    @staticmethod
    def _choose_starter_method(definition_id: str, engine) -> None:
        from systems.cultivation_methods import CultivationMethod
        from systems.techniques import create_starter_techniques

        engine.player.cultivation_method = CultivationMethod(definition_id)
        path = {
            "method.five_elements.fragmented": "Sword",
            "method.yin_yang.faded_turning": "Soul",
            "method.precious_body.tarnished": "Body",
        }[definition_id]
        engine.player.cultivation.path = path
        engine.player.techniques = []
        engine.player.active_techniques = []
        starter = next(row for row in create_starter_techniques() if path in row.paths)
        engine.player.add_technique(starter, auto_activate=True)
        engine._configure_default_stance(engine.player)

    def _finish_prologue(self, engine) -> None:
        self.prologue_status = "complete"
        self.method_confirmed = True
        self.onboarding_stage = 1
        engine.player.feature_unlocks.update({"method_intro": True, "session_planner": True})
        if "campaign:prologue" in engine._pause_tokens:
            engine._release_pause_token("campaign:prologue")
        engine.add_event("life_beginning", "Nine years after the first breach, a borrowed life began in Reedbank.", {"facts": list(self.prologue_facts), "significance": "turning_point"})

    def discover_for_task(self, task: dict, world, player) -> None:
        target = world.get_place(task.get("target_place_id"))
        origin = world.get_place(task.get("giver_place_id"))
        if target:
            target.discovered = True
        if origin and target:
            path = world.route_plan(origin.id, target.id, discovered_only=False)
            for route in path:
                route.discovered = True
                for place_id in (route.from_place_id, route.to_place_id):
                    place = world.get_place(place_id)
                    if place:
                        place.discovered = True
        player.feature_unlocks["nav_inventory"] = True
        player.feature_unlocks["nav_chronicle"] = True
        self.onboarding_stage = max(self.onboarding_stage, 2)

    def on_task_resolved(self, task: dict, approach_id: str, engine) -> None:
        mapping = {
            "task.reedbank.broken_gate": "city_cooperation",
            "task.siltwood.missing_harvest": "beast_pressure",
            "task.quarry.north_shaft": "mine_stability",
            "task.siltwood.lot_seventeen": "city_cooperation",
            "task.siltwood.wolf_without_pack": "beast_pressure",
            "task.jadebridge.forged_seal": "sect_split",
            "task.reedbank.promised_dose": "trusted_actors",
            "task.verdant.three_proofs": "trusted_actors",
            "task.dawnspine.diagram_debt": "ley_knowledge",
            "task.observatory.reed_breach_oath": "observatory_access",
            "task.observatory.old_weir_bones": "ley_knowledge",
            "task.quarry.price_of_quiet": "mine_stability",
        }
        key = mapping.get(task.get("definition_id"))
        if key:
            delta = -1 if key in {"beast_pressure", "sect_split"} and approach_id in {"rescue", "repair", "restore"} else 1
            self.preparation[key] = max(0, self.preparation.get(key, 0) + delta)
        target = engine.get_place(task.get("target_place_id"))
        if target:
            target.province_state = "altered_by_" + approach_id
            self.place_states[target.definition_id] = target.province_state
        engine.player.feature_unlocks.update({"nav_fates": True, "nav_sects": True})
        self.onboarding_stage = max(self.onboarding_stage, 3)

    def on_task_failed(self, task_id: str, engine) -> None:
        task = next((row for row in engine.task_system.tasks if row.get("id") == task_id), None)
        if not task:
            return
        target = engine.get_place(task.get("target_place_id"))
        if target:
            target.province_state = "worsened_without_player"
            self.place_states[target.definition_id] = target.province_state
        if "quarry" in task_id:
            self.preparation["mine_stability"] = max(0, self.preparation["mine_stability"] - 1)
        if "siltwood" in task_id:
            self.preparation["beast_pressure"] += 1
        if "verdant" in task_id:
            self.preparation["sect_split"] += 1

    def tick(self, tick: int, engine) -> None:
        if self.prologue_status != "complete" or not engine.player or not engine.player.is_alive:
            return
        # One finite authored observation every two days. Never repeat an
        # archetype within a life; after 24 the simulation relies on consequences.
        if tick - self.last_event_tick >= 48 and self.next_event_index < len(CAMPAIGN_EVENTS):
            current = engine.current_place
            candidates = [row for row in CAMPAIGN_EVENTS[self.next_event_index:] if current and row.place_definition_id == current.definition_id]
            definition = candidates[0] if candidates else CAMPAIGN_EVENTS[self.next_event_index]
            index = CAMPAIGN_EVENTS.index(definition)
            self.next_event_index = max(self.next_event_index + 1, index + 1)
            self.last_event_tick = tick
            record = {"eventId": definition.event_id, "tick": tick, "placeId": definition.place_definition_id, "cause": definition.cause, "effect": definition.effect}
            self.event_history.append(record)
            engine.add_event("reedfall_event", f"{definition.name}: {definition.cause}", {**record, "nameRu": definition.name_ru, "causeRu": definition.cause_ru, "significance": "ordinary"})
        condition = next((row for row in engine.player.cultivation.conditions if row.get("definition_id") == "condition.borrowed_breath"), None)
        if condition and int(condition.get("daysRemaining", 1)) <= 0:
            engine._handle_player_death("Borrowed Breath ended before a cure was found")
        if self._climax_ready(engine):
            self.climax_status = "available"

    def _climax_ready(self, engine) -> bool:
        return (
            self.climax_status == "locked"
            and self.preparation["ley_knowledge"] >= 2
            and self.preparation["observatory_access"] >= 1
            and sum(1 for value in self.preparation.values() if value >= 1) >= 6
            and bool(engine.player.cultivation_method)
        )

    def climax_projection(self, language: str = "ru") -> dict:
        return {
            "status": self.climax_status, "outcome": self.climax_outcome,
            "preparation": dict(self.preparation),
            "solutions": [
                {"id": "orthodox", "name": "Передать регулятор секте", "cost": "garden_draw, sect_split"},
                {"id": "civic", "name": "Городская инженерная хартия", "cost": "city_cooperation, mine_stability"},
                {"id": "living_concord", "name": "Живое согласие людей, зверей и земли", "cost": "beast_pressure, trusted_actors"},
                {"id": "exploit", "name": "Использовать разлом", "cost": "permanent regional scar"},
                {"id": "abstain", "name": "Отказаться и позволить другим решить", "cost": "continuation through failure"},
            ],
        }

    def resolve_climax(self, solution_id: str, method_action: str, engine) -> tuple[bool, str]:
        if self.climax_status != "available":
            return False, "The Reed Breach is not ready for resolution."
        valid = {"orthodox", "civic", "living_concord", "exploit", "abstain"}
        if solution_id not in valid or method_action not in {"redirect", "timed_release", "body_anchor"}:
            return False, "Choose both a political solution and a method action."
        family = engine.player.cultivation_method.definition_id
        required = {
            "method.five_elements.fragmented": "redirect",
            "method.yin_yang.faded_turning": "timed_release",
            "method.precious_body.tarnished": "body_anchor",
        }[family]
        coherent = method_action == required
        outcome = solution_id if coherent and solution_id != "abstain" else "scarred_continuation"
        self.climax_status = "resolved"
        self.climax_outcome = outcome
        states = {
            "orthodox": ("recovering", "open", "fortified", "protected", "open", "closed", "restored"),
            "civic": ("recovering", "open", "reformed", "thriving", "open", "worker_run", "public_array"),
            "living_concord": ("clinic", "rationed", "split", "protected", "pilgrimage", "closed", "restored"),
            "exploit": ("recovering", "open", "fortified", "blighted", "storm_locked", "stable", "inverted"),
            "scarred_continuation": ("abandoned", "rationed", "split", "blighted", "storm_locked", "collapsed", "inverted"),
        }[outcome]
        for place, state in zip(engine.world.places, states):
            place.province_state = state
            self.place_states[place.definition_id] = state
        if engine.sect_system.verdant:
            engine.sect_system.verdant.transformation = outcome
        engine.add_event("regional_climax", f"Reedfall Basin became {outcome}; the decision changed every place.", {"solution": solution_id, "methodAction": method_action, "coherent": coherent, "placeStates": dict(self.place_states), "significance": "turning_point"})
        return True, f"Reedfall continues as {outcome}."

    def build_epitaph(self, player, cause: str, engine) -> dict:
        current = engine.current_place
        method = player.cultivation_method
        people = []
        for rel in engine.relationship_manager.get_all_relationships_for(engine.PLAYER_ID):
            other = rel.char_b_id if rel.char_a_id == engine.PLAYER_ID else rel.char_a_id
            npc = engine.get_npc_by_id(other)
            if npc and abs(rel.value) >= 10:
                people.append(npc.name)
        return {
            "epitaph": f"{player.name} died at {current.name if current else 'an unnamed road'} because {cause}.",
            "causalChain": [cause, f"province outcome: {self.climax_outcome or 'unresolved'}", f"method: {method.scripture_name if method else 'none'}"],
            "vows": [row for row in self.prologue_facts if row in {"warn_lines", "name_dead", "carry_token"}],
            "people": people[:6], "placeChanges": dict(self.place_states),
            "methodTrajectory": method.to_dict() if method else {},
        }

    def register_legacy(self, old_player, technique, item, world) -> dict:
        holder = next((place for place in world.places if place.definition_id == "place.reedbank_hamlet"), world.places[0])
        claim = {
            "claimId": f"legacy.{self.life_index + 1}.{len(self.legacy_claims) + 1}",
            "pastName": old_player.name, "holderPlaceId": holder.id, "holderPlace": holder.name,
            "technique": getattr(technique, "name", ""), "item": getattr(item, "name", ""),
            "status": "discoverable", "automaticallyOwned": False,
        }
        self.legacy_claims.append(claim)
        return claim

    def begin_second_life(self, engine, skipped_years: int) -> dict:
        self.life_index += 1
        context = "Reedbank relative"
        start = engine.world.get_place_by_definition("place.reedbank_hamlet")
        if self.climax_outcome == "civic":
            context, start = "Jadebridge foundling", engine.world.get_place_by_definition("place.jadebridge_city")
        elif self.climax_outcome == "orthodox":
            context, start = "sect-sponsored orphan", engine.world.get_place_by_definition("place.verdant_reed_sect")
        elif self.climax_outcome in {"exploit", "scarred_continuation"}:
            context = "wandering refugee"
        if start:
            start.discovered = True
            engine.player.current_place_id = start.id
            engine.player.region_id = start.region_id
        changes = [
            {"heading": "Time", "text": f"{skipped_years} years passed without the player."},
            {"heading": "Province", "text": self.climax_outcome or "The Reed Breach remains unresolved."},
            {"heading": "Places", "text": ", ".join(f"{key.split('.')[-1]}={value}" for key, value in self.place_states.items())},
            {"heading": "People", "text": "Old NPCs aged, died or changed office during the skip."},
            {"heading": "Institutions", "text": engine.sect_system.verdant.transformation if engine.sect_system.verdant else "No surviving sect record."},
            {"heading": "Legacy", "text": "Chosen echoes remain with owners in the world and must be found."},
            {"heading": "New context", "text": context},
        ]
        self.second_life_report = {"pending": True, "years": skipped_years, "context": context, "changes": changes}
        self.initialize(engine.world, engine.player, engine, new_life=True)
        return self.second_life_report

    def acknowledge_second_life_report(self) -> None:
        self.second_life_report["pending"] = False
