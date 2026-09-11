"""The whole simulated world of the prototype: position, time, knowledge, world.

Plain Python, no Qt. The bridge asks for presentation() and calls the commands
below; QML never owns the hero's position, because the moment it does, time
stops being the simulation's property and becomes the frame rate's.

The rule that shapes this file: the state knows where everything is, the player
does not. Nothing about an undiscovered place reaches presentation().
"""

from __future__ import annotations

import math

from core.mecultivate import prototype_content as content
from core.mecultivate import actors as actor_system
from core.mecultivate import (activities as activity_schema, breakthroughs,
                              buildings, codex, combat as combat_adapter,
                              crafting, definitions, economy, encounters, endings, factions,
                              jobs, shops, situations, technique_progress)
from core.mecultivate.province import ProvinceMap, assemble as assemble_province
from core.mecultivate.cultivation import BuildRuntime, CommandResult
from core.mecultivate.relationships import RelationshipLedger
from core.mecultivate.vessel_loops import LoopContext, preparation_limit
from core.mecultivate import prototype_rules as rules
from core.mecultivate.prototype_world import (
    CHANGED,
    DISCOVERED,
    HIDDEN,
    RESOLVED,
    RUMORED,
    TRUTH_AVAILABLE,
    TRUTH_CLAIMED,
    KnowledgeState,
    WorldTruth,
)
from core.rng_streams import RngStreamRegistry

EXPLORE_GRID = 64
TRAIL_STEP = 0.008
# Пустой запас режет плату вдвое: работа остаётся, доход падает.
EMPTY_STORE_PAY = 0.5

# Сколько припасов герой способен нести.
#
# Прежние 220 делали верхние ступени лестницы бессмысленными: мешок набивался
# на средней работе, и дальше работать было незачем. Настоящий сток припасов —
# дорога: самый дальний переход из курируемых начал стоит 479. Мешок должен
# вмещать дорогу с запасом, иначе уезд не покупается вообще ничем.
SUPPLY_CAP = 360

# Во сколько раз можно ускорить ход. Это средство проверки: жизнь в тридцать
# шесть минут нельзя пройти десять раз подряд, а проверять её надо целиком.
TIME_SCALES: tuple[float, ...] = (1.0, 3.0, 10.0)
LOG_LIMIT = 60

class PrototypeState:
    """One life, one map, one clock.

    ``lifespan_years`` is an argument rather than a constant read at call sites
    so that raising the hero's outlook after the first live run is one number in
    one place.

    ``upkeep_per_day`` — цена дня жизни в припасах. Тоже аргумент, а не
    константа: сценарий, который меряет мир — смену времён года, срок чужого
    решения, длину дороги, — не обязан заодно кормить героя, и такому сценарию
    честнее объявить содержание нулевым, чем подкладывать ему припасы.
    """

    def __init__(self, seed: str = "mecultivate-p0", lifespan_years: int | None = None,
                 *, province_mode: bool = False,
                 upkeep_per_day: float | None = None) -> None:
        self.seed = str(seed)
        self.lifespan_years = int(lifespan_years or content.EXPECTED_LIFESPAN_YEARS)
        self.base_upkeep_per_day = (content.UPKEEP_PER_DAY if upkeep_per_day is None
                                    else max(0.0, float(upkeep_per_day)))
        # P0–B3 regression scenarios keep the authored Reedfall coordinates.
        # The actual QML mode opts into B4 assembly through the bridge.
        self.province_mode = bool(province_mode)
        self.reset(self.seed)

    def reset(self, seed: str | None = None) -> None:
        self.seed = str(seed or self.seed)
        self.rng = RngStreamRegistry(self.seed)
        self.province: ProvinceMap | None = (
            assemble_province(self.seed) if self.province_mode else None)
        self.map_places = self.province.places if self.province else content.PLACES
        self.map_opportunities = self.province.opportunities if self.province else content.OPPORTUNITIES
        self.map_rumors = self.province.rumors if self.province else content.RUMORS
        self.map_clues = self.province.clues if self.province else content.CLUES
        self.map_waypoints = self.province.waypoints if self.province else content.WAYPOINTS
        self.map_pressures = self.province.pressures if self.province else content.WORLD_PRESSURES
        self.map_roads = self.province.roads if self.province else content.ROADS
        self.map_terrain_areas = (
            self.province.terrain_areas if self.province else content.TERRAIN_AREAS)
        self.map_start_position = (
            self.province.start_position if self.province else content.START_POSITION)
        self.map_encounter_position = (
            self.province.encounter_position if self.province else content.ENCOUNTER_POSITION)
        self.day = 0.0
        self.tick_remainder = 0.0
        self.time_scale = 1.0
        self.paused = True
        self.expired = False
        self.season = rules.season_name(0.0)

        self.x, self.y = self.map_start_position
        self.destination: tuple[float, float] | None = None
        self.route_waypoints: list[tuple[float, float]] = []
        self.moving = False
        self.arrival_serial = 0
        self.arrival_feedback: dict = {}

        self.start_age_days = float(content.START_AGE_YEARS * content.DAYS_PER_YEAR)
        self.age_days = self.start_age_days
        self.lifespan_expectation_days = float(self.lifespan_years * content.DAYS_PER_YEAR)
        self.starting_remaining_days = self.lifespan_expectation_days - self.start_age_days
        self.body = 100
        self.supplies = content.STARTING_SUPPLIES
        # Дробный остаток содержания. Целые припасы уходят, копейки копятся.
        self.upkeep_owed = 0.0
        self.hungry_days = 0.0
        self.hungry_days_total = 0.0
        # Дорожный запас: купленные короба поднимают потолок переносимого.
        self.pack_bonus = 0
        self.bought_goods: set[str] = set()
        self.journey_experience_days = 0.0
        self.injury_days = 0.0
        self.mount = False
        self._vessel_speed = 1.0
        # Локальные действия показываются только у выбранного места, а не
        # постоянным списком мира. Это долг B1, закрытый в B2c.
        self.selected_place_id = ""
        self.known_places: set[str] = {
            row.definition_id for row in self.map_places if row.known_at_start
        }
        self.breakthrough = breakthroughs.BreakthroughState()
        # Справочник ничего не дублирует: хранится только то, что уже прочитано.
        self.codex_seen: set[str] = set()

        # Build runtime. The flaw the prototype content is written around stays
        # the provisional choice, so a run is playable without a menu; the offer
        # and `choose_flaw` make it a real decision before the first step.
        self.build = BuildRuntime(flaw_id=content.FLAW_ID)
        self.flaw_offer_order = self._flaw_offer_order()

        self.explored_cells: set[tuple[int, int]] = set()
        self.trail: list[tuple[float, float]] = [(self.x, self.y)]
        self.seen_waypoints: set[str] = set()
        self.personal_log: list[tuple[int, str]] = []

        opportunity_ids = [row.definition_id for row in self.map_opportunities]
        self.world_truth = WorldTruth.create(opportunity_ids, self.map_pressures)
        self.knowledge = KnowledgeState.create(opportunity_ids)
        self.actors = actor_system.ActorRoster.spawn(
            self.map_pressures, self.rng.stream("actors.spawn"))
        self.relationships = RelationshipLedger()
        self.actor_encounter_count = 0
        self.actor_travel_legs = 0
        self.actor_competitions = 0
        self.actor_competitions_won = 0
        self.actor_debts_honored = 0
        self.actor_debts_broken = 0
        self.actor_debts_released = 0
        self.actor_pursuit_events = 0
        # Свободные ситуации живут отдельным директором: у них свои бюджеты и
        # свой поток случайности, и они не имеют права спорить с B5b-событиями.
        self.factions = factions.FactionLedger()
        # Хозяйство трёх мест. Оно работало до прихода героя, поэтому сараи и
        # дворы не пусты: пустой мир читался бы как поломка, а не как дефицит.
        self.economy = economy.EconomyLedger()
        self.economy.initialize(0.0)
        self.economy_day = 0
        self.economy_shares = 0
        self.economy_share_units = 0
        self.economy_purchases = 0
        self.economy_deliveries = 0
        self.economy_order_units = 0
        # Ремесло. Знание рецепта приходит только из настоящего источника,
        # поэтому на старте пусто: заход начинается без единого рецепта.
        self.crafting = crafting.CraftLedger()
        self.craft_road_days = 0.0
        self.craft_road_quality = 0.0
        # Сколько жизней уже прожито в этом мире и что каждая передала дальше.
        self.lives = endings.LifeLedger()
        # Работа места идёт сама и не кончается. Прежние дела на двадцать
        # четыре дня остались в содержимом, но там, где есть работы, их не
        # показывают: одно и то же нельзя предлагать двумя способами.
        self.jobs = jobs.JobLedger()
        self.faction_contexts_opened = 0
        self.faction_standing_changes = 0
        self.faction_situations = 0
        self.situations = situations.SituationDirector()
        situations.arm(self)

        self.activity: dict | None = None
        self.activity_progress: dict[str, float] = {}
        self.completed_activities: set[str] = set()
        self.paid_activities: set[str] = set()
        self.activity_mastery_xp: dict[str, float] = {}
        self.activity_completion_counts: dict[str, int] = {}
        self.activity_milestones_claimed: set[str] = set()
        # Устойчивые результаты пройденных фаз. Отдельно от `milestones_claimed`:
        # там учёт выплаченного опыта за цикл, здесь — то, что игрок унёс
        # насовсем и что переживает прерывание.
        self.activity_effects: set[str] = set()
        # Квитанции выплаченных кругов. Жизнь считает свои запуски, круг внутри
        # запуска нумеруется, и выплата ищет себя по этому ключу. Загрузка на
        # границе награды не может выплатить один круг во второй раз.
        self.activity_runs_started = 0
        self.activity_receipts: set[str] = set()
        # Уровень стойки. Единственное постоянное развитие тела, доступное до
        # выбора вместилища; входит в общий расчёт характеристик и упирается в
        # предел ступени.
        self.conditioning_level = 0
        self.sect_admitted = False
        self.spring_reserve = False

        # Cultivation and the flaw
        self.meditation_attempts = 0
        self.flaw_understood = False
        self.body_tempering = 0
        self.body_answer_found = False

        self.encounters = encounters.EncounterLedger()
        self.encounter_warned = False
        self.encounter_resolved = self.map_encounter_position is None
        self.encounter_choice = ""
        self.combat_result = ""
        self.combat_phase = ""
        self.combat_record: dict = {}
        self.combat_seed = ""
        self.combat_aftermath_applied = False
        self.notice: dict | None = None
        self.ending = ""
        self.summary: list[str] = []

        # Telemetry of one run. Counted here because only the state knows what
        # actually happened; the bridge only forwards seconds.
        self.real_seconds = 0.0
        self.real_seconds_moving = 0.0
        self.real_seconds_activity = 0.0
        self.real_seconds_paused = 0.0
        self.routes_set = 0
        self.routes_changed = 0
        self.days_since_note = 0.0
        self.longest_quiet_days = 0.0
        self.first_rumor_id = ""
        self.first_rumor_day = -1

        self._seed_actor_agendas()

        self._explore_around(self.x, self.y)
        start_place = next((row for row in self.map_places if row.known_at_start), None)
        start_name = start_place.name if start_place else "Неизвестная провинция"
        self._note(f"Начало пути: {start_name}. Возраст 18 лет, ожидаемый срок жизни — 24 года.")
        if start_place is not None and start_place.definition_id != "reed_bay":
            intro_title = f"{start_name} · 18 лет"
            intro_text = (
                f"{start_place.note}\n\n"
                "Это исходная точка текущей жизни. Сначала нужно получить припасы, "
                "собрать сведения или выбрать известное направление."
            )
        else:
            intro_title = content.INTRO_TITLE
            intro_text = content.INTRO_TEXT
        self.notice = {"kind": "intro", "title": intro_title,
                       "text": intro_text + "\n\n" + content.INTRO_HINT, "choices": []}

    @property
    def flaw_id(self) -> str:
        return self.build.flaw_id

    def _flaw_offer_order(self) -> list[str]:
        """Seeded display order. Which flaw is provisional never depends on it."""
        ids = [row.definition_id for row in definitions.FLAWS]
        stream = self.rng.stream("run.flaw_offer")
        rest = [row for row in ids if row != self.build.flaw_id]
        stream.shuffle(rest)
        return [self.build.flaw_id] + rest

    # ---------------------------------------------------------------- build

    def choose_flaw(self, flaw_id: str) -> CommandResult:
        """Available until the run starts moving: after that it is his life."""
        result = self.build.choose_flaw(flaw_id)
        if result.ok and "flaw_chosen" in result.events:
            self._note(f"Изъян принят: {definitions.flaw(flaw_id).name.lower()}.")
        return result

    def choose_vessel(self, vessel_id: str) -> CommandResult:
        result = self.build.choose_vessel(vessel_id)
        if result.ok:
            self._note(f"Основание найдено: {definitions.vessel(vessel_id).name.lower()}.")
        return result

    def accept_principle(self, principle_id: str) -> CommandResult:
        result = self.build.accept_principle(principle_id)
        if result.ok:
            self._note(f"Принцип принят: «{definitions.principle(principle_id).name}».")
            if "conflict_created" in result.events:
                self._note(result.text)
        return result

    def select_place(self, place_id: str) -> CommandResult:
        """Выбрать известное место: только тогда появляются его действия."""
        known = {row["id"] for row in self.known_place_views()}
        if place_id and place_id not in known:
            return CommandResult(False, "unknown_place", "Такого места ты не знаешь.")
        self.selected_place_id = place_id
        return CommandResult(True, "ok", events=("place_selected",))

    def reveal_vessel(self, vessel_id: str, reason: str = "") -> bool:
        """Мир показал основание: до этого выбрать его нельзя."""
        if not self.build.reveal_vessel(vessel_id):
            return False
        note = content.VESSEL_HINT_NOTE.get(vessel_id, "")
        if reason:
            note = f"{reason} {note}".strip()
        if note:
            self._note(note)
        return True

    def gain_insight(self, amount: int, reason: str) -> None:
        if amount <= 0:
            return
        self.build.insight += amount
        self._note(f"Прозрение: {reason} (+{amount}).")

    def derive_technique(self, recipe_id: str) -> CommandResult:
        """Вывести технику самому: стоит прозрения, дней и риска."""
        verdict = self.build.can_derive(recipe_id)
        if not verdict.ok:
            return CommandResult(False, verdict.reason_code, verdict.detail)
        definition = definitions.recipe(recipe_id)
        self.build.insight -= definition.insight_cost
        self._spend_days(definition.days)
        flawed = self.rng.stream("run.derivation").random() < definition.flawed_chance
        self.build.learn_technique(definition.technique_id, flawed=flawed)
        name = definitions.technique(definition.technique_id).name
        if flawed:
            self._note(f"Выведена несовершенная техника «{name}»: её правило пока не даёт полного эффекта.")
            return CommandResult(True, "technique_flawed",
                                 f"Техника «{name}» выведена с изъяном.", events=("technique_derived",))
        self._note(f"Техника «{name}» выведена самостоятельно.")
        return CommandResult(True, "ok", events=("technique_derived",))

    def _observe_technique_sources(self, trigger_kind: str,
                                   trigger_id: str) -> tuple[str, ...]:
        """Expose only sources the hero has actually encountered."""
        found = self.build.technique_progress.observe_trigger(trigger_kind, trigger_id)
        for source_id in found:
            source = technique_progress.source(source_id)
            if source is not None:
                self._note(f"Открыт способ изучения: «{source.title}».")
        return found

    def technique_source_views(self) -> list[dict]:
        """Observed study offers; the rest of the catalogue stays hidden."""
        rows = []
        for source_id in sorted(self.build.technique_progress.observed_sources):
            source = technique_progress.source(source_id)
            if source is None or source.technique_id in self.build.technique_ids:
                continue
            definition = definitions.technique(source.technique_id)
            if definition is None:
                continue
            available = True
            reason_code = "ok"
            reason = ""
            if self.activity is not None or self.moving or self.combat_phase:
                available = False
                reason_code = "action_running"
                reason = "Сначала закончи текущее действие."
            elif definition.vessel_id and definition.vessel_id != self.build.vessel_id:
                available = False
                reason_code = "technique_vessel_mismatch"
                reason = ("Нужно основание «"
                          f"{definitions.vessel(definition.vessel_id).name}».")
            elif self.build.insight < source.insight:
                available = False
                reason_code = "not_enough_insight"
                reason = f"Нужно {source.insight} прозрения, есть {self.build.insight}."
            rows.append({
                "id": source.definition_id,
                "techniqueId": source.technique_id,
                "techniqueName": definition.name,
                "title": source.title,
                "description": source.description,
                "kind": source.kind,
                "days": source.days,
                "insight": source.insight,
                "rare": source.rare,
                "available": available,
                "reasonCode": reason_code,
                "reason": reason,
            })
        return rows

    def study_technique_source(self, source_id: str) -> CommandResult:
        """Pay the explicit cost of one already observed technique source."""
        source = technique_progress.source(source_id)
        if (source is None or
                source_id not in self.build.technique_progress.observed_sources):
            return CommandResult(False, "unknown_technique_source",
                                 "Этот способ изучения ещё не найден.")
        definition = definitions.technique(source.technique_id)
        if definition is None:
            return CommandResult(False, "unknown_definition")
        if source.technique_id in self.build.technique_ids:
            return CommandResult(False, "technique_already_known")
        if self.activity is not None or self.moving or self.combat_phase:
            return CommandResult(False, "action_running",
                                 "Сначала закончи текущее действие.")
        if definition.vessel_id and definition.vessel_id != self.build.vessel_id:
            return CommandResult(False, "technique_vessel_mismatch",
                                 "Техника требует другого основания.")
        if self.build.insight < source.insight:
            return CommandResult(
                False, "not_enough_insight",
                f"Нужно {source.insight} прозрения, есть {self.build.insight}.")
        self.build.insight -= source.insight
        self._spend_days(source.days)
        learned = self.build.learn_technique(
            source.technique_id, source_id=source.definition_id)
        if not learned.ok:
            # The command validated the same conditions, so this is defensive.
            self.build.insight += source.insight
            return learned
        self._note(f"Изучена техника «{definition.name}»: "
                   f"{source.days} дней, {source.insight} прозрения.")
        return CommandResult(True, "ok", events=("technique_studied",))

    def practice_technique(self, technique_id: str) -> CommandResult:
        """Отработать известный приём до первой ступени, но не глубже боя."""
        if technique_id not in self.build.technique_ids:
            return CommandResult(False, "unknown_technique",
                                 "Сначала найди и изучи этот приём.")
        if self.activity is not None or self.moving or self.blocked_by_event():
            return CommandResult(False, "action_running",
                                 "Сначала закончи текущее действие.")
        row = self.build.technique_progress.records.get(technique_id)
        if row is None or row.level >= technique_progress.STUDENT_LEVEL:
            return CommandResult(False, "practice_limit_reached",
                                 "Дальше приём развивается только настоящим применением в бою.")
        definition = definitions.technique(technique_id)
        self._spend_days(technique_progress.STUDENT_PRACTICE_DAYS)
        gain = self.build.technique_progress.practice_to_student(technique_id)
        if gain is None:
            return CommandResult(False, "practice_limit_reached")
        self._note(
            f"«{definition.name}» отработана до учебного уровня: "
            f"{technique_progress.STUDENT_PRACTICE_DAYS} дней. "
            "Дальше нужен бой.")
        return CommandResult(True, "ok", events=("technique_practiced",))

    def choose_technique_upgrade(self, technique_id: str,
                                 upgrade_id: str) -> CommandResult:
        result = self.build.choose_technique_upgrade(technique_id, upgrade_id)
        if result.ok:
            progress = self.build.technique_progress.records.get(technique_id)
            option = next((row for row in self.build.technique_progress.upgrade_views(
                technique_id) if row["id"] == upgrade_id), None)
            name = definitions.technique(technique_id).name
            option_name = option["name"] if option else upgrade_id
            self._note(f"Техника «{name}»: выбрано улучшение «{option_name}».")
            if progress is not None:
                self._note(f"Освоение техники: {progress.experience} опыта.")
        return result

    def resolved_opportunities(self) -> list[str]:
        """Возможности, которые герой сам довёл до конца."""
        return [key for key, value in self.opportunity_state.items() if value == RESOLVED]

    def breakthrough_view(self) -> dict:
        return breakthroughs.view(self)

    def codex_view(self) -> dict:
        return codex.view(self)

    def mark_codex_read(self) -> int:
        return codex.mark_read(self)

    def begin_breakthrough(self, aid_ids: tuple[str, ...] = ()) -> CommandResult:
        """Начать подготовленное испытание. Подготовка тратится сразу."""
        aid_ids = tuple(aid_ids)
        can, code, text = breakthroughs.can_begin(self, aid_ids)
        if not can:
            return CommandResult(False, code, text)
        self.stop_travel()
        attempt = breakthroughs.begin(self, aid_ids)
        definition = definitions.stages.stage_by_index(attempt.stage_index)
        self.set_paused(False)
        self._note(f"Начато испытание: {definition.name.lower()}. "
                   f"Известный риск {int(attempt.known_risk * 100)}%.")
        return CommandResult(True, "ok", events=("breakthrough_started",))

    def retreat_breakthrough(self) -> CommandResult:
        if self.breakthrough.attempt is None:
            return CommandResult(False, "no_attempt", "Отступать не с чего.")
        breakthroughs.retreat(self)
        return CommandResult(True, "ok", events=("breakthrough_retreated",))

    def resolve_decision(self, choice_id: str) -> bool:
        """Один вход для всех карточек с выбором: встреча или фаза испытания."""
        kind = (self.notice or {}).get("kind", "")
        if kind == "breakthrough":
            return breakthroughs.resolve_phase(self, choice_id)
        if kind == "actor_meeting":
            return self.resolve_actor_meeting(choice_id)
        if kind == "actor_pursuit":
            return self.resolve_actor_pursuit(choice_id)
        if kind == "situation":
            return situations.resolve(self, choice_id)
        if kind == "ending":
            return self.choose_transfer(choice_id)
        return self.resolve_encounter(choice_id)

    def stoke_blood(self) -> CommandResult:
        """Кровь: превратить припасы и здоровье в короткий жар."""
        loop = self.build.loop
        if loop is None or loop.definition_id != "blood":
            return CommandResult(False, "vessel_mismatch", "Разжигать нечего: кровь не твоё основание.")
        effect, ok = loop.stoke(int(self.supplies), int(self.body))
        self._apply_loop_effect(effect)
        if ok and self.build.rule is not None:
            # Самопожирающая кровь берёт счёт за сам жар, а не только за удар:
            # тело уже заплатило, когда его разожгли.
            self.build.rule.on_resource_spent(loop.stored)
        if not ok:
            return CommandResult(False, "not_enough_fuel", effect.notes[0] if effect.notes else "")
        return CommandResult(True, "ok", events=("blood_stoked",))

    def channel_qi(self) -> CommandResult:
        """Даньтянь: пустить запас в текущее занятие вместо дней."""
        loop = self.build.loop
        if loop is None or loop.definition_id != "dantian":
            return CommandResult(False, "vessel_mismatch", "Пускать в работу нечего.")
        if self.activity is None:
            return CommandResult(False, "no_activity", "Ци некуда направить: занятия нет.")
        days, note = loop.channel()
        if not days:
            return CommandResult(False, "not_enough_qi", "Запаса не хватает даже на один толчок.")
        self.activity["days_done"] += days
        self._note(note)
        return CommandResult(True, "ok", events=("qi_channelled",))

    def lock_build(self) -> None:
        """The first step of the run fixes what cannot be re-rolled later."""
        self.build.locked = True

    # Compatibility reads for the P0–P2 report and tests.  Authoritative
    # ownership is still explicit: world facts live in ``world_truth`` and
    # player facts in ``knowledge``.
    @property
    def known_rumors(self) -> list[str]:
        return self.knowledge.known_rumors

    @property
    def found_clues(self) -> set[str]:
        return self.knowledge.found_clues

    @property
    def finished_talks(self) -> set[str]:
        return self.knowledge.finished_talks

    @property
    def opportunity_state(self) -> dict[str, str]:
        return self.knowledge.opportunity_state

    @property
    def discovery_source(self) -> dict[str, str]:
        return self.knowledge.discovery_source

    # ------------------------------------------------------------------ commands

    def set_destination(self, x: float, y: float) -> bool:
        """A click is an order: it applies mid-route and interrupts an activity."""
        return self.set_route(((x, y),))

    def set_route(self, waypoints) -> bool:
        """Confirm up to four player-authored legs and start the first one.

        Отказ обязан быть слышен. Живой прогон нашёл худший случай: у героя
        кончились припасы посреди дороги, приказ идти молча возвращал ложь, и
        щелчок по месту переставал делать что бы то ни было — навсегда и без
        единого слова. Молчаливый отказ выглядит как сломанная игра, потому
        что от сломанной игры он ничем не отличается.
        """
        if self.expired:
            return False
        if self.blocked_by_event():
            self._note("Сначала ответь на то, что уже случилось.")
            return False
        if self.supplies <= 0:
            self._raise_notice(
                "travel", "В дорогу нечего взять",
                "Припасов нет, и дорога не начнётся. Возьми работу в поселении "
                "или найди пропитание у дороги — «Искать пропитание» кормит само "
                "себя и всегда доступно.")
            return False
        targets: list[tuple[float, float]] = []
        previous = (self.x, self.y)
        for raw in list(waypoints)[:content.MAX_ROUTE_WAYPOINTS]:
            if isinstance(raw, dict):
                x, y = raw.get("x", previous[0]), raw.get("y", previous[1])
            else:
                x, y = raw
            target = (rules.clamp01(float(x)), rules.clamp01(float(y)))
            if rules.distance(previous[0], previous[1], target[0], target[1]) <= content.ARRIVAL_EPSILON:
                continue
            targets.append(target)
            previous = target
        if not targets:
            # Щелчок пришёлся туда, где герой и так стоит. Это не приказ идти,
            # и молчать об этом нельзя: игрок видит только то, что ничего не
            # произошло.
            self._note("Ты уже здесь. Выбери другое место или открой это.")
            return False
        if self.activity is not None:
            self.stop_activity()
        if self.moving:
            self.routes_changed += 1
        self.routes_set += 1
        self.selected_place_id = ""
        self.lock_build()
        self.route_waypoints = targets
        self.destination = targets[0]
        self.moving = True
        self.arrival_feedback = {}
        return True

    def stop_travel(self) -> None:
        self.destination = None
        self.route_waypoints = []
        self.moving = False
        self.build.on_action_changed()

    def set_paused(self, value: bool) -> None:
        if not self.expired and not (self.blocked_by_event() and not value):
            self.paused = bool(value)

    def toggle_paused(self) -> None:
        self.set_paused(not self.paused)

    def blocked_by_event(self) -> bool:
        """An encounter holds the world until the player answers it."""
        return bool((self.notice and self.notice.get("choices")) or self.combat_phase)

    def inspect_rumor(self, rumor_id: str) -> dict:
        """Centres the map on an approximate area. Never on the truth."""
        for row in self.rumor_views():
            if row["id"] == rumor_id:
                return row
        return {}

    def start_activity(self, activity_id: str) -> bool:
        """Начать занятие. Отказ называет причину.

        IR1: раньше отказ был молчаливым `False`. Для игрока это неотличимо от
        промаха мимо кнопки — он нажимает снова и снова, а игра не отвечает.
        Причина уже вычислена вердиктом; её надо просто сказать.
        """
        if self.expired or self.ending:
            return False
        if self.blocked_by_event():
            self._note("Сначала ответь на то, что уже случилось.")
            return False
        definition = _activity(activity_id)
        verdict = self._activity_verdict(definition)
        if not verdict.ok:
            if verdict.text:
                self._note(f"{definition.name if definition else activity_id}: "
                           f"{verdict.text}")
            return False
        if self.activity is not None and self.activity["id"] == activity_id:
            # Второе нажатие по идущему делу не платит второй раз и не
            # начинает круг заново.
            return False
        if self.activity is not None:
            # Смена дела — это откладывание прежнего, а не его потеря.
            # Раньше новое занятие просто затирало старое вместе с прожитыми
            # днями, и игрок терял их молча.
            self.stop_activity()
        self.stop_travel()
        self.lock_build()
        self.build.on_action_changed()
        cost = self.activity_supply_cost(activity_id)
        if cost and activity_id not in self.paid_activities:
            self.supplies -= cost
            self.paid_activities.add(activity_id)
            self._note(f"Плата за занятие: {cost} припасов.")
        self.activity_runs_started += 1
        self.activity = {
            "id": activity_id,
            "place_id": definition.place_id,
            "days_done": self.activity_progress.get(activity_id, 0.0),
            # Запуск и круг внутри него. Ключ квитанции строится из них, а не
            # из дня: день у сохранения и у продолжения может совпасть.
            "run_id": f"{self.lives.index}:{activity_id}:{self.activity_runs_started}",
            "cycle": 0,
            "watch": self._repeat_measure(activity_id),
        }
        self._note(f"Начато занятие: {definition.name.lower()}.")
        policy = activity_schema.repeat_policy(activity_id)
        if policy.mode != activity_schema.REPEAT_ONCE and policy.note:
            self._note(policy.note)
        return True

    def _activity_available(self, definition) -> bool:
        return self._activity_verdict(definition).ok

    def _activity_verdict(self, definition) -> CommandResult:
        """Availability and a sentence suitable for a disabled activity card."""
        if definition is None:
            return CommandResult(False, "unknown_activity", "Такого занятия нет.")
        activity_id = definition.definition_id
        if (activity_id == "body_conditioning"
                and self.conditioning_level >= self.conditioning_cap()):
            return CommandResult(False, "conditioning_capped",
                                 "Стойка достигла предела ступени. Проверь её в учебном бою; новый предел даст прорыв.")
        if activity_id == "stone_carry" and self.build.vessel_id == "bones":
            stored, capacity = self._preparation("bones")
            if stored >= capacity:
                return CommandResult(False, "practice_capped",
                                     "Кости достигли предела этой ступени. Дальше: Развитие → Ступень.")
        if (activity_id in self.completed_activities or
                activity_id in self.finished_talks) and not definition.repeatable:
            return CommandResult(False, "activity_completed",
                                 "Это уже завершено; повторять здесь нечего.")

        faction = factions.faction_for_activity(activity_id)
        if faction is not None and activity_id in faction.gated_activities:
            row = self.factions.get(faction.definition_id)
            if row is not None and row.standing <= factions.HOSTILE:
                return CommandResult(
                    False, "faction_refused",
                    f"{faction.name}: {row.stance()}. Это дело дают своим.")

        if definition.mastery_id and definition.requires_mastery:
            current_level = self.activity_mastery_level(definition.mastery_id)
            if current_level < definition.requires_mastery:
                mastery = self._activity_mastery(definition.mastery_id)
                return CommandResult(
                    False, "activity_mastery_required",
                    f"Нужно: {mastery.name}, уровень {definition.requires_mastery}. "
                    f"Сейчас уровень {current_level}.")

        if definition.place_id:
            opportunity = next((row for row in self.map_opportunities
                                if row.definition_id == definition.place_id), None)
            if opportunity is not None:
                if self.opportunity_state.get(opportunity.definition_id) != DISCOVERED:
                    return CommandResult(False, "place_not_available",
                                         "Место ещё не найдено или уже изменилось.")
                if self.world_truth.opportunity_status.get(
                        opportunity.definition_id) != TRUTH_AVAILABLE:
                    return CommandResult(False, "place_not_available",
                                         "Возможность в этом месте уже ушла.")
                if rules.distance(self.x, self.y, opportunity.x, opportunity.y) > self.place_interaction_radius(definition.place_id):
                    return CommandResult(False, "not_here", "Сначала доберись до этого места.")
            else:
                place = next((row for row in self.map_places
                              if row.definition_id == definition.place_id), None)
                if place is None or place.definition_id not in self.known_places:
                    return CommandResult(False, "unknown_place", "Такого места ты пока не знаешь.")
                if rules.distance(self.x, self.y, place.x, place.y) > self.place_interaction_radius(definition.place_id):
                    return CommandResult(False, "not_here", "Сначала доберись до этого места.")

        if activity_id in content.ACTIVITY_REQUIRES_SECT_ENTRY and not self.sect_admitted:
            return CommandResult(False, "sect_entry_required",
                                 "Сначала добейся места во внешнем дворе.")
        allowed_vessels = content.ACTIVITY_ALLOWED_VESSELS.get(activity_id, ())
        if allowed_vessels:
            if not self.build.vessel_id:
                return CommandResult(False, "vessel_not_chosen",
                                     "Сначала выбери вместилище: без основания этот способ не повторить.")
            if self.build.vessel_id not in allowed_vessels:
                current = definitions.vessel(self.build.vessel_id)
                names = ", ".join(definitions.vessel(row).name.lower()
                                  for row in allowed_vessels)
                return CommandResult(
                    False, "activity_vessel_mismatch",
                    f"Твоё основание — {current.name.lower()}; занятие требует: {names}.")
        technique_id = content.ACTIVITY_TECHNIQUE_GRANTS.get(activity_id, "")
        if technique_id and technique_id in self.build.technique_ids:
            return CommandResult(False, "technique_already_known",
                                 "Эта техника уже понята.")
        cost = self.activity_supply_cost(activity_id)
        if cost and activity_id not in self.paid_activities and self.supplies < cost:
            return CommandResult(False, "not_enough_supplies",
                                 f"Нужно {cost} припасов, у тебя {self.supplies}.")
        return CommandResult(True, "ok")

    def stop_activity(self) -> None:
        """Interrupting keeps the days already spent — they were really lived."""
        if self.activity is None:
            return
        definition = _activity(self.activity["id"])
        self.build.on_action_changed()
        self.activity_progress[self.activity["id"]] = self.activity["days_done"]
        note = (f"Занятие прервано: {definition.name.lower()}. "
                f"Потрачено {int(self.activity['days_done'])} д.")
        if (activity_schema.keeps_milestones(definition.definition_id)
                and self._kept_effects(definition.definition_id)):
            note += " Пройденное остаётся с тобой."
        cycles = int(self.activity.get("cycle", 0))
        if cycles and activity_schema.repeats(definition.definition_id):
            note += f" Пройдено кругов: {cycles}."
        self._note(note)
        self.activity = None

    def _kept_effects(self, activity_id: str) -> list[str]:
        """Устойчивые фазы этого занятия, уже начисленные герою."""
        return [row.definition_id
                for row in activity_schema.milestone_effects(activity_id)
                if row.definition_id in self.activity_effects]

    # ------------------------------------------------------------- повтор

    def _preparation(self, vessel_id: str) -> tuple[float, float]:
        """Сколько запаса лежит в вместилище и сколько оно вообще принимает."""
        loop = self.build.loop
        if loop is None or loop.definition_id != vessel_id:
            return 0.0, 0.0
        return (float(loop.stored),
                preparation_limit(vessel_id, self.breakthrough.stage_index))

    def _track_level(self, track_id: str) -> int:
        """Уровень выучки: общий Путь или местное мастерство."""
        if track_id == activity_schema.JOURNEY_TRACK:
            return self.journey_level()
        return self.activity_mastery_level(track_id)

    def _repeat_measure(self, activity_id: str) -> float:
        """Величина, по которой видно, дал ли круг прибавку.

        Повтор без прибавки — это не выбор игрока, а забытая полоса. Поэтому
        исполнитель меряет то, ради чего повтор объявлен, и останавливается,
        если круг прошёл впустую.
        """
        policy = activity_schema.repeat_policy(activity_id)
        if policy.mode == activity_schema.REPEAT_UNTIL_LIMIT:
            return self._preparation(policy.ref)[0]
        if policy.mode == activity_schema.REPEAT_UNTIL_MASTERY:
            if policy.ref == activity_schema.JOURNEY_TRACK:
                return float(self.journey_experience_days)
            return float(self.activity_mastery_xp.get(policy.ref, 0.0))
        if policy.mode == activity_schema.REPEAT_UNTIL_PHASE:
            return 1.0 if policy.ref in self.activity_effects else 0.0
        if policy.mode == activity_schema.REPEAT_UNTIL_CONDITIONING:
            return float(self.conditioning_level)
        if policy.mode == activity_schema.REPEAT_UNTIL_WHOLE:
            # Отдых виден сразу двумя способами: телом и остатком раны.
            return float(self.body) - float(self.injury_days)
        return 0.0

    def _cycle_upkeep(self, definition) -> float:
        """Во сколько припасов обойдётся прокорм следующего круга."""
        if definition.definition_id in content.FEEDING_ACTIVITIES:
            return 0.0
        return self.upkeep_per_day() * self.activity_days(definition)

    def _repeat_stop_reason(self, definition, watch: float) -> str:
        """Почему следующего круга не будет. Пусто — круг будет."""
        activity_id = definition.definition_id
        policy = activity_schema.repeat_policy(activity_id)
        if policy.mode == activity_schema.REPEAT_ONCE:
            return activity_schema.STOP_INTERRUPTED
        if policy.mode == activity_schema.REPEAT_UNTIL_PHASE:
            if policy.ref in self.activity_effects:
                return activity_schema.STOP_PHASE
        elif policy.mode == activity_schema.REPEAT_UNTIL_LIMIT:
            stored, capacity = self._preparation(policy.ref)
            if capacity <= 0.0 or stored >= capacity - 1e-9:
                return activity_schema.STOP_LIMIT
        elif policy.mode == activity_schema.REPEAT_UNTIL_MASTERY:
            if self._track_level(policy.ref) >= policy.amount:
                return activity_schema.STOP_MASTERY
        elif policy.mode == activity_schema.REPEAT_UNTIL_CONDITIONING:
            if self.conditioning_level >= self.conditioning_cap():
                return activity_schema.STOP_CONDITIONING
        elif policy.mode == activity_schema.REPEAT_UNTIL_WHOLE:
            if self.body >= 100 and self.injury_days <= 0:
                return activity_schema.STOP_WHOLE
        if self._repeat_measure(activity_id) <= watch + 1e-9:
            return activity_schema.STOP_NO_PROGRESS
        if self.body <= activity_schema.REPEAT_BODY_FLOOR:
            return activity_schema.STOP_BODY
        cost = self.activity_supply_cost(activity_id)
        if cost and activity_id not in self.paid_activities and self.supplies < cost:
            return activity_schema.STOP_SUPPLIES
        # Круг стоит не только платы за дело: герой ест каждый его день.
        # Повтор, который доводит до голода, — это не выбор игрока, а забытая
        # полоса, поэтому следующий круг начинается только на свою еду.
        if self.supplies < self._cycle_upkeep(definition):
            return activity_schema.STOP_SUPPLIES
        if not self._activity_verdict(definition).ok:
            return activity_schema.STOP_UNAVAILABLE
        if self.expired or self.ending or self.blocked_by_event():
            return activity_schema.STOP_INTERRUPTED
        return ""

    def _continue_repeat(self, definition, run_id: str, cycle: int,
                         watch: float, result_line: str = "") -> None:
        """Следующий круг того же запуска — или честная остановка с причиной.

        Смены рода занятия здесь нет: герой продолжает то же самое, поэтому
        `on_action_changed` не вызывается и непрерывная нагрузка копится. Для
        разорванных меридианов это и есть цена повтора без перерыва.
        """
        activity_id = definition.definition_id
        if not activity_schema.repeats(activity_id):
            return
        reason = self._repeat_stop_reason(definition, watch)
        if reason:
            note = activity_schema.stop_note(reason)
            self._note(note)
            # Once the requested repetition ends there is no active action to
            # protect the lifespan from an unattended clock. Return control in
            # a compact message instead of opening another modal window.
            self.paused = True
            detail = f"{result_line} · {note}" if result_line else note
            self._show_feedback("Занятие завершено", detail)
            return
        cost = self.activity_supply_cost(activity_id)
        if cost and activity_id not in self.paid_activities:
            self.supplies -= cost
            self.paid_activities.add(activity_id)
            self._note(f"Плата за круг: {cost} припасов.")
        self.activity = {
            "id": activity_id,
            "place_id": definition.place_id,
            "days_done": self.activity_progress.get(activity_id, 0.0),
            "run_id": run_id,
            "cycle": cycle + 1,
            "watch": self._repeat_measure(activity_id),
        }

    def available_encounter_views(self) -> list[dict]:
        """Local repeatable fights; undiscovered world placements stay absent."""
        place = self.current_place_view()
        if not place:
            return []
        definition = encounters.encounter("training_duel")
        available, next_day = self.encounters.availability(
            definition.definition_id, place["id"], self.day)
        combat_known = any(
            self.build.combat_form(row) is not None for row in self.build.technique_ids)
        reason = ""
        if self.activity is not None or self.moving or self.blocked_by_event():
            available, reason = False, "Сначала закончи текущее действие."
        elif not combat_known and self.conditioning_level < 1:
            available, reason = False, "Держать стойку: один круг в Практике. Или изучи боевой приём."
        elif not available:
            reason = f"Новый поединок возможен с {int(math.ceil(next_day))}-го дня."
        profile = encounters.profile(definition.profile_id)
        return [{
            "id": definition.definition_id,
            "title": definition.title,
            "description": definition.description,
            "opponent": profile.name,
            "safe": definition.safe_training,
            "cost": f"{definition.fight_days} день · без потери тела и припасов",
            "reward": ("Первая победа: прозрение +1 и доступ к изучению «Блока» (8 дней, 1 прозрение)."
                       if not self._training_reward_claimed() else
                       "Награда первой победы получена. Применённые приёмы растут только до учебного уровня."),
            "repeatNote": f"Повтор через {definition.cooldown_days} дней. Прозрение и источник — один раз за жизнь.",
            "available": bool(available),
            "reason": reason,
        }]

    def _training_reward_claimed(self) -> bool:
        return any(row.definition_id == "training_duel" and row.reward_claimed
                   for row in self.encounters.instances.values())

    # Existing road lesson remains an optional entry and is referenced by IR4's content gate.
    FIRST_FIGHT_ROUTE = (("road_training", "source_road_dodge", "dodge"),)

    def first_fight_view(self) -> dict:
        """A suggested next command, not a mandatory tutorial or a second gate."""
        rows = self.available_encounter_views()
        row = rows[0] if rows else {}
        known = [tid for tid in self.build.technique_ids
                 if self.build.combat_form(tid) is not None]
        steps = [
            {"id": "body_conditioning", "kind": "activity", "title": "Держать стойку",
             "where": "Практика", "line": "Один круг открывает учебный бой обычными ударами.",
             "done": self.conditioning_level >= 1 or bool(known)},
            {"id": "training_duel", "kind": "encounter", "title": "Учебный поединок",
             "where": "Место · Бои", "line": row.get("reward", ""),
             "done": self._training_reward_claimed()},
            {"id": "source_block", "kind": "source", "title": "Изучить Блок",
             "where": "Развитие · Приёмы", "line": "8 дней и 1 прозрение из первой победы.",
             "done": "block" in self.build.technique_ids},
        ]
        next_step = next((step for step in steps if not step["done"]), steps[1])
        # Keep the already discovered road lesson useful without making it a gate.
        if (not steps[0]["done"] and
                "source_road_dodge" in self.build.technique_progress.observed_sources):
            next_step = {"id": "source_road_dodge", "kind": "source",
                         "title": "Изучить Уворот", "where": "Развитие · Приёмы"}
        busy = bool(self.activity is not None or self.moving or self.blocked_by_event())
        if next_step["kind"] == "encounter":
            enabled = bool(row.get("available"))
            line = ("Учебный бой доступен: обычные удары работают без изученной техники."
                    if enabled else row.get("reason") or "Учебные бои доступны в поселениях.")
        elif next_step["kind"] == "source":
            source_row = next((r for r in self.technique_source_views()
                               if r["id"] == next_step["id"]), {})
            enabled = bool(source_row.get("available")) and not busy
            line = (f"{next_step['title']}: {source_row.get('days', 0)} д · "
                    f"{source_row.get('insight', 0)} прозрения. " + source_row.get("reason", ""))
        else:
            enabled = self._activity_verdict(_activity(next_step["id"])).ok and not busy
            definition = _activity(next_step["id"])
            line = (f"Держать стойку: {self.activity_days(definition)} д за круг, "
                    f"тело −{content.CONDITIONING_BODY_COST}, еда {self._cycle_upkeep(definition):.1f} припаса. "
                    "Первый уровень открывает учебный бой.")
        return {
            "ready": bool(row.get("available")), "opponent": row.get("opponent", ""),
            "reason": row.get("reason", ""), "known": known, "steps": steps,
            "nextId": next_step["id"], "nextKind": next_step["kind"],
            "nextTitle": next_step["title"], "nextWhere": next_step["where"],
            "nextAvailable": enabled, "line": line,
        }

    def begin_encounter(self, definition_id: str) -> CommandResult:
        """Open a local encounter through the same preparation as the road fight."""
        definition = encounters.encounter(definition_id)
        place = self.current_place_view()
        if definition is None or definition.location_kind != "settlement" or not place:
            return CommandResult(False, "encounter_not_here",
                                 "Здесь такой встречи нет.")
        view = next((row for row in self.available_encounter_views()
                     if row["id"] == definition_id), None)
        if view is None or not view["available"]:
            return CommandResult(False, "encounter_unavailable",
                                 view["reason"] if view else "Встреча недоступна.")
        seed = combat_adapter.reserve_combat_seed(
            self.rng.stream("mecultivate.combat.instances"))
        instance = self.encounters.open(definition_id, place["id"], self.day, seed)
        if instance is None:
            return CommandResult(False, "encounter_unavailable")
        self.stop_travel()
        self.build.on_action_changed()
        self.combat_seed = instance.seed
        self.combat_record = {}
        self.combat_result = ""
        self.combat_aftermath_applied = False
        self.combat_phase = "prepare"
        self.paused = True
        opponent = encounters.profile(definition.profile_id)
        self._note(f"Начат {definition.title.lower()}: {opponent.name}.")
        return CommandResult(True, "ok", events=("encounter_started",))

    def _active_encounter(self):
        row = self.encounters.active()
        if row is not None:
            return row, encounters.encounter(row.definition_id)
        return None, encounters.encounter("road_bandits")

    def resolve_encounter(self, choice_id: str) -> bool:
        if not self.blocked_by_event():
            return False
        if choice_id not in {row["id"] for row in content.ENCOUNTER_CHOICES}:
            return False
        self.encounter_choice = choice_id
        self.encounter_resolved = True
        self.notice = None
        stream = self.rng.stream("mecultivate.encounter")

        instance = self.encounters.active()
        if instance is None:
            instance = self.encounters.open(
                "road_bandits", "north_road", self.day,
                combat_adapter.reserve_combat_seed(
                    self.rng.stream("mecultivate.combat")))

        if choice_id == "avoid":
            self._spend_days(content.ENCOUNTER_AVOID_DAYS)
            self._note(f"Засада обойдена через холмы. Потрачено {content.ENCOUNTER_AVOID_DAYS} дней, повреждений нет.")
        elif choice_id == "push":
            self._spend_days(content.ENCOUNTER_PUSH_DAYS)
            self.supplies = max(0, self.supplies - 15)
            if stream.random() < 0.45:
                self._injure("Герой прорвался через заслон и получил рану.")
            else:
                self._note("Герой прорвался через заслон. Потрачено 8 дней и 15 припасов, повреждений нет.")
        else:
            self.moving = False
            self.build.on_action_changed()
            self.combat_seed = instance.seed
            self.combat_aftermath_applied = False
            self.combat_phase = "prepare"
            self.paused = True

        if choice_id != "fight":
            if instance is not None:
                instance.result_id = choice_id
                self.encounters.claim_outcome(self.day)
                self.encounters.close_active()
            self.moving = self.destination is not None
        return True

    def start_combat(self, stance_id: str, objective_id: str,
                     technique_ids: tuple[str, ...]) -> bool:
        """Lock preparation, resolve once, then expose an immutable replay."""
        if self.combat_phase != "prepare":
            return False
        instance, encounter_definition = self._active_encounter()
        if instance is None and encounter_definition is not None:
            if not self.combat_seed:
                self.combat_seed = combat_adapter.reserve_combat_seed(
                    self.rng.stream("mecultivate.combat"))
            instance = self.encounters.open(
                "road_bandits", "north_road", self.day, self.combat_seed)
        if instance is None or encounter_definition is None:
            return False
        enemy_profile = encounters.profile(encounter_definition.profile_id)
        if enemy_profile is None:
            return False
        try:
            if not self.combat_seed:
                self.combat_seed = combat_adapter.reserve_combat_seed(
                    self.rng.stream("mecultivate.combat"))
            record, resolution, _spent, _note = combat_adapter.resolve_fight(
                seed=self.combat_seed,
                build=self.build,
                hero_stats=self.hero_stats(),
                enemy_profile=enemy_profile,
                encounter_id=instance.instance_id,
                stance_id=stance_id,
                objective_id=objective_id,
                prepared_ids=technique_ids,
                safe_training=encounter_definition.safe_training,
            )
        except ValueError:
            return False
        self._spend_days(encounter_definition.fight_days)
        self.combat_record = record
        self.combat_phase = "replay"
        experience_limit = (technique_progress.LEVEL_THRESHOLDS[0]
                            if encounter_definition.safe_training else None)
        for gain in self.build.technique_progress.gain_from_record(
                record, set(self.build.technique_ids),
                experience_limit=experience_limit):
            definition = definitions.technique(gain["techniqueId"])
            if definition is None:
                continue
            self._note(
                f"«{definition.name}»: {gain['uses']} примен., "
                f"опыт +{gain['experience']}.")
            if gain["levelAfter"] > gain["levelBefore"]:
                level_name = self.build.technique_progress.view(
                    gain["techniqueId"])["levelName"]
                self._note(f"«{definition.name}»: ступень «{level_name.lower()}».")
            if gain["upgradeReady"]:
                self._note(f"«{definition.name}»: доступен выбор улучшения.")
        self.encounters.mark_fought(resolution.result_id)
        self._apply_combat_aftermath(
            resolution, objective_id, encounter_definition=encounter_definition)
        return True

    def complete_combat_replay(self) -> bool:
        if self.combat_phase != "replay":
            return False
        self.combat_phase = "result"
        return True

    def close_combat(self) -> bool:
        if self.combat_phase != "result":
            return False
        self.combat_phase = ""
        self.encounters.close_active()
        self.moving = self.destination is not None
        self.paused = True
        return True

    def combat_checkpoint(self) -> dict:
        return combat_adapter.combat_checkpoint(
            phase=self.combat_phase,
            record=self.combat_record,
            aftermath_applied=self.combat_aftermath_applied,
            result=self.combat_result,
            seed=self.combat_seed,
        )

    def restore_combat_checkpoint(self, payload: dict | None) -> bool:
        try:
            checkpoint = combat_adapter.migrate_combat_checkpoint(payload)
        except (TypeError, ValueError):
            return False
        self.combat_phase = checkpoint["phase"]
        self.combat_record = dict(checkpoint["record"])
        self.combat_aftermath_applied = bool(checkpoint["aftermathApplied"])
        self.combat_result = checkpoint["result"]
        self.combat_seed = checkpoint["seed"]
        if self.combat_phase:
            if self.encounters.active() is None:
                instance = self.encounters.open(
                    "road_bandits", "north_road", self.day, self.combat_seed)
                if instance is not None and self.combat_phase in {"replay", "result"}:
                    instance.combats = 1
                    instance.result_id = str(self.combat_record.get("result", ""))
            self.moving = False
            self.paused = True
        return True

    def resolve_actor_meeting(self, choice_id: str) -> bool:
        """Resolve one observed person without exposing their private agenda."""
        notice = self.notice or {}
        if notice.get("kind") != "actor_meeting":
            return False
        actor = self.actors.actors.get(str(notice.get("actorId", "")))
        if actor is None or actor.meeting_resolved:
            return False
        phase = str(notice.get("meetingPhase", "first"))
        choices = (self._actor_debt_choices() if phase == "debt_call"
                   else (self._actor_competition_choices()
                         if phase == "competition" else self._actor_meeting_choices()))
        allowed = {row["id"] for row in choices if row.get("enabled", True)}
        if choice_id not in allowed:
            return False

        relation = self.relationships.for_actor(actor.actor_id)
        cause_target_id = actor.current_place_id or actor.target_id
        cause_id = f"actor-meeting:{actor.actor_id}:{cause_target_id}"
        # Знакомство открывает и группу человека: знак на рукаве виден раньше,
        # чем его намерения.
        owner = factions.faction_for_actor(actor.actor_id)
        if owner is not None:
            # Знак на рукаве виден сразу, ссоры группы — нет. Конфликт
            # открывается столкновением или достаточно сильным отношением.
            self.reveal_faction(
                owner.definition_id, "sign",
                factions.cause_id("person", owner.definition_id, actor.actor_id),
                f"{actor.definition.name} носит их знак.")
        if phase == "debt_call":
            obligation = relation.called_obligation()
            if obligation is None:
                return False
            if choice_id == "actor_honor_debt":
                self.supplies -= 20
                self._spend_days(12)
                relation.transition_obligation(obligation, "honored")
                relation.remember(
                    f"{cause_id}:debt-honored", self.day,
                    "Ты вернул услугу: потрачены 20 припасов и 12 дней.", 6,
                    trust=18, respect=10,
                )
                self.gain_insight(1, f"общее дело с {actor.definition.name}")
                if owner is not None:
                    self.shift_faction(
                        owner.definition_id, 2,
                        f"debt-honored:{obligation.obligation_id}",
                        f"Ты вернул услугу человеку из группы «{owner.name}».")
            else:
                relation.transition_obligation(obligation, "broken")
                relation.start_pursuit(self.day)
                self.actor_debts_broken += 1
                relation.remember(
                    f"{cause_id}:debt-broken", self.day,
                    "Ты отказался вернуть услугу. Обязательство нарушено, началось преследование.", -7,
                    trust=-30, respect=-18,
                )
                if owner is not None:
                    self.shift_faction(
                        owner.definition_id, -3,
                        f"debt-broken:{obligation.obligation_id}",
                        f"Ты нарушил слово человеку из группы «{owner.name}».")
            if choice_id == "actor_honor_debt":
                self.actor_debts_honored += 1
        elif phase == "competition":
            target_id = actor.current_place_id
            if choice_id == "actor_cooperate":
                self.supplies -= 15
                self._spend_days(8)
                self.world_truth.resolve(target_id)
                if self.opportunity_state.get(target_id) != HIDDEN:
                    self.opportunity_state[target_id] = RESOLVED
                relation.remember(
                    f"{cause_id}:cooperate", self.day,
                    "Вы совместно оплатили работу и разделили результат находки.", 6,
                    trust=14, respect=8,
                )
                self._grant_actor_share(target_id, actor.definition.name)
            elif choice_id == "actor_contest":
                self.supplies -= 10
                self._spend_days(10)
                self.world_truth.opportunity_status[target_id] = TRUTH_AVAILABLE
                if self.opportunity_state.get(target_id) != HIDDEN:
                    self.opportunity_state[target_id] = DISCOVERED
                self.knowledge.known_world_changes.discard(target_id)
                self.actor_competitions_won += 1
                relation.remember(
                    f"{cause_id}:contested", self.day,
                    "Ты заплатил 10 припасов и потратил 10 дней, чтобы продолжить поиск самостоятельно.", 3,
                    trust=-10, respect=12,
                )
            else:
                self.world_truth.resolve(target_id)
                if self.opportunity_state.get(target_id) != HIDDEN:
                    self.opportunity_state[target_id] = CHANGED
                relation.remember(
                    f"{cause_id}:yielded", self.day,
                    "Ты уступил находку. Возможность больше недоступна.", 1,
                    trust=3, respect=-2,
                )
        elif choice_id == "actor_bargain":
            self.supplies -= 30
            relation.remember(
                cause_id, self.day, "Ты отдал 30 припасов за долю находки и пообещал ответную услугу.", 5,
                trust=16, respect=6,
            )
            start_place = next((row for row in self.map_places if row.known_at_start), None)
            relation.add_obligation(
                self.day, f"Ты должен {actor.definition.name} ответную услугу.",
                start_place.definition_id if start_place is not None else "")
            self._grant_actor_share(actor.target_id, actor.definition.name)
        elif choice_id == "actor_ask":
            self._spend_days(6)
            relation.remember(
                cause_id, self.day, "За 6 дней вы обменялись сведениями о дороге без обязательств.", 2,
                trust=4, respect=8,
            )
            self._grant_actor_rumor(actor.definition.name)
        else:
            relation.remember(
                cause_id, self.day, "Ты отказался от сделки и не вмешался в цель искателя.", 1,
                respect=3,
            )

        actor.meeting_choice = choice_id
        actor.meeting_resolved = True
        actor.leave_presence()
        if phase == "debt_call":
            actor.known_where = actor.known_where.replace(
                "ждёт у места", "последняя встреча —")
        actor.meeting_phase = "first"
        self.actor_encounter_count += 1
        self.notice = None
        self.moving = self.destination is not None
        self._note(f"{actor.definition.name}: {relation.stance()}.")
        self._schedule_actor_agenda(actor)
        return True

    def _actor_meeting_choices(self) -> list[dict]:
        can_pay = self.supplies >= 30
        return [
            {
                "id": "actor_bargain",
                "label": "Предложить обмен",
                "hint": ("30 припасов · возникнет долг ответной услуги" if can_pay
                         else f"нужно 30 припасов, у тебя {self.supplies}"),
                "enabled": can_pay,
            },
            {
                "id": "actor_ask",
                "label": "Расспросить о дороге",
                "hint": "6 дней · новый слух или прозрение +1",
                "enabled": True,
            },
            {
                "id": "actor_leave",
                "label": "Запомнить и уйти",
                "hint": "без расхода · обязательств не будет",
                "enabled": True,
            },
        ]

    def _actor_debt_choices(self) -> list[dict]:
        can_pay = self.supplies >= 20
        return [
            {
                "id": "actor_honor_debt",
                "label": "Вернуть услугу",
                "hint": ("20 припасов · 12 дней · долг будет закрыт" if can_pay
                         else f"нужно 20 припасов, у тебя {self.supplies}"),
                "enabled": can_pay,
            },
            {
                "id": "actor_break_debt",
                "label": "Отказаться",
                "hint": "обязательство будет нарушено · начнётся преследование",
                "enabled": True,
            },
        ]

    def _actor_competition_choices(self) -> list[dict]:
        can_share = self.supplies >= 15
        can_contest = self.supplies >= 10
        return [
            {
                "id": "actor_cooperate",
                "label": "Разделить работу",
                "hint": ("15 припасов · 8 дней · общий результат" if can_share
                         else f"нужно 15 припасов, у тебя {self.supplies}"),
                "enabled": can_share,
            },
            {
                "id": "actor_contest",
                "label": "Отстоять находку",
                "hint": ("10 припасов · 10 дней · возможность снова доступна" if can_contest
                         else f"нужно 10 припасов, у тебя {self.supplies}"),
                "enabled": can_contest,
            },
            {
                "id": "actor_yield",
                "label": "Уступить",
                "hint": "без расхода · возможность станет недоступна",
                "enabled": True,
            },
        ]

    def _actor_pursuit_choices(self) -> list[dict]:
        can_pay = self.supplies >= 35
        can_detour = self.supplies >= 10
        defy_cost = 8 if self.body_tempering else 18
        return [
            {
                "id": "pursuit_pay",
                "label": "Закрыть цену",
                "hint": ("35 припасов · преследование закончится" if can_pay
                         else f"нужно 35 припасов, у тебя {self.supplies}"),
                "enabled": can_pay,
            },
            {
                "id": "pursuit_detour",
                "label": "Уйти обходом",
                "hint": ("10 припасов · 14 дней · преследование отложено" if can_detour
                         else f"нужно 10 припасов, у тебя {self.supplies}"),
                "enabled": can_detour,
            },
            {
                "id": "pursuit_defy",
                "label": "Продавить заслон",
                "hint": f"тело −{defy_cost} · преследование отложено · вражда останется",
                "enabled": True,
            },
        ]

    def resolve_actor_pursuit(self, choice_id: str) -> bool:
        notice = self.notice or {}
        if notice.get("kind") != "actor_pursuit":
            return False
        actor = self.actors.actors.get(str(notice.get("actorId", "")))
        relation = self.relationships.known(actor.actor_id) if actor is not None else None
        if relation is None or relation.pursuit_state != "active":
            return False
        allowed = {row["id"] for row in self._actor_pursuit_choices()
                   if row.get("enabled", True)}
        if choice_id not in allowed:
            return False
        cause_id = f"actor-pursuit:{actor.actor_id}:{relation.pursuit_events + 1}"
        if choice_id == "pursuit_pay":
            self.supplies -= 35
            relation.pursuit_events += 1
            relation.settle_pursuit()
            relation.remember(
                cause_id, self.day,
                "Ты выплатил 35 припасов. Преследование прекращено.", -1,
                trust=5, respect=-2,
            )
        elif choice_id == "pursuit_detour":
            self.supplies -= 10
            self._spend_days(14)
            relation.postpone_pursuit(self.day)
            relation.remember(
                cause_id, self.day,
                "Ты потратил 10 припасов и 14 дней на обход. Преследование отложено.", -2,
                respect=-3,
            )
        else:
            body_cost = 8 if self.body_tempering else 18
            self.body = max(1, self.body - body_cost)
            if not self.body_tempering:
                self.injury_days = max(self.injury_days, 45.0)
            relation.postpone_pursuit(self.day)
            relation.remember(
                cause_id, self.day,
                f"Ты прорвался через заслон. Тело −{body_cost}, преследование отложено.", -3,
                trust=-5, respect=8, fear=8,
            )
        self.actor_pursuit_events += 1
        self.notice = None
        self.moving = self.destination is not None
        self._note(f"Преследование {actor.definition.name}: {relation.stance()}.")
        return True

    def _grant_actor_share(self, target_id: str, actor_name: str) -> None:
        if target_id == "spirit_spring":
            self.spring_reserve = True
            self._note(
                f"{actor_name} передал долю воды источника. Испытание колокола сократится с 220 до 160 дней.")
            return
        if target_id == "mirror_pond":
            self.flaw_understood = True
            self.gain_insight(2, f"разговор с {actor_name}")
            self._note("Совместное наблюдение подтвердило задержку отражения. Устройство изъяна уточнено.")

    def _grant_actor_rumor(self, actor_name: str) -> None:
        rumor = next((row for row in self.map_rumors
                      if row.definition_id not in self.known_rumors), None)
        if rumor is not None and self.learn_rumor(rumor.definition_id):
            self._note(f"{actor_name} сообщил направление и ориентир. На карте отмечен район поиска.")
        else:
            self.gain_insight(1, f"наблюдение {actor_name}")

    # ----------------------------------------------------------- seeker agendas

    def _world_location(self, place_id: str):
        """Internal lookup for authored settlements and hidden opportunities."""
        return next((row for row in (*self.map_places, *self.map_opportunities)
                     if row.definition_id == place_id), None)

    def _actor_travel_days(self, from_place_id: str, destination_id: str) -> int:
        start = self._world_location(from_place_id)
        destination = self._world_location(destination_id)
        if start is None or destination is None:
            return 1
        return max(1, int(math.ceil(rules.estimate_travel_days(
            start.x, start.y, destination.x, destination.y, False,
            roads=self.map_roads, terrain_areas=self.map_terrain_areas))))

    def _place_name(self, place_id: str) -> str:
        place = self._world_location(place_id)
        return place.name if place is not None else "неизвестного места"

    def _schedule_actor_leg(self, actor, purpose: str, destination_id: str,
                            depart_day: float, arrive_day: float) -> None:
        origin = actor.current_place_id or actor.last_place_id or actor.home_place_id
        leg = actor.schedule_leg(
            purpose, origin, destination_id, depart_day, arrive_day)
        self.actor_travel_legs += 1
        if not actor.met:
            return
        destination_name = self._place_name(destination_id)
        if purpose == "debt_call":
            actor.known_agenda = (
                f"направляется к месту «{destination_name}», чтобы потребовать долг; "
                f"ожидаемое прибытие — день {leg.arrive_day}")
        else:
            actor.known_agenda = (
                f"собирается к месту «{destination_name}»; "
                f"ожидаемое прибытие — день {leg.arrive_day}")

    def _seed_actor_agendas(self) -> None:
        """Give every pressure a real map journey ending on its authored day."""
        for actor in self.actors.actors.values():
            travel_days = self._actor_travel_days(
                actor.home_place_id, actor.target_id)
            depart_day = max(0, actor.arrival_day - travel_days)
            self._schedule_actor_leg(
                actor, "first_claim", actor.target_id,
                depart_day, actor.arrival_day)

    def _next_actor_competition(self, actor) -> str:
        targets = actor.definition.agenda_targets
        for offset in range(len(targets)):
            index = (actor.agenda_cursor + offset) % len(targets)
            target_id = targets[index]
            if (target_id != actor.target_id and
                    self.world_truth.opportunity_status.get(target_id) == TRUTH_AVAILABLE):
                actor.agenda_cursor = (index + 1) % len(targets)
                return target_id
        return ""

    def _schedule_actor_agenda(self, actor) -> None:
        """Choose one bounded next commitment; debts always outrank ambition."""
        if not actor.active or actor.current_place_id:
            return
        if actor.leg is not None and actor.leg.status in {"waiting", "travelling"}:
            return
        relation = self.relationships.known(actor.actor_id)
        obligation = relation.owed_obligation() if relation is not None else None
        if obligation is not None:
            if not obligation.call_place_id:
                relation.transition_obligation(obligation, "released")
                self.actor_debts_released += 1
                return
            origin = actor.last_place_id or actor.home_place_id
            travel_days = self._actor_travel_days(origin, obligation.call_place_id)
            depart_day = max(int(self.day) + actor_system.ACTOR_REST_DAYS,
                             obligation.due_day - travel_days)
            self._schedule_actor_leg(
                actor, "debt_call", obligation.call_place_id,
                depart_day, depart_day + travel_days)
            return
        if actor.competition_count >= 1:
            actor.known_agenda = "снова ушёл своей дорогой" if actor.met else ""
            return
        target_id = self._next_actor_competition(actor)
        if not target_id:
            return
        actor.competition_count += 1
        origin = actor.last_place_id or actor.home_place_id
        travel_days = self._actor_travel_days(origin, target_id)
        depart_day = int(self.day) + actor_system.ACTOR_REST_DAYS
        self._schedule_actor_leg(
            actor, "competition", target_id,
            depart_day, depart_day + travel_days)

    def dismiss_notice(self) -> None:
        if not self.blocked_by_event():
            self.notice = None

    def set_time_scale(self, scale: float) -> CommandResult:
        """Ускорение хода времени. Инструмент проверки, а не механика.

        Мир от этого не меняется: ускоряется только то, сколько секунд реального
        времени тратится на день. Ход по-прежнему считается целыми четвертями
        дня, поэтому тот же посев даёт тот же мир на любой скорости.
        """
        allowed = min(TIME_SCALES, key=lambda row: abs(row - float(scale)))
        self.time_scale = float(allowed)
        return CommandResult(True, "ok", f"×{allowed:g}")

    def advance(self, real_seconds: float) -> None:
        """Accumulate real time, spend it only in whole ticks.

        A variable frame step would make the same seed produce different worlds,
        which quietly destroys every reproducibility check downstream.
        """
        if real_seconds <= 0.0:
            return
        real_seconds = float(real_seconds) * self.time_scale
        self.real_seconds += float(real_seconds)
        if self.paused or self.expired or self.ending or self.blocked_by_event():
            self.real_seconds_paused += float(real_seconds)
            return
        if self.activity is not None or self.breakthrough.attempt is not None:
            self.real_seconds_activity += float(real_seconds)
        elif self.moving:
            self.real_seconds_moving += float(real_seconds)
        # Испытание прорыва — такое же долгое дело, как занятие: смотреть на него
        # по секунде за день нечестно к игроку, а паузы фаз всё равно остановят мир.
        long_work = (self.activity is not None or self.breakthrough.attempt is not None
                     or self.jobs.current
                     or (self.crafting.process is not None
                         and self.crafting.process.personal))
        rate = (content.ACTIVITY_DAYS_PER_REAL_SECOND if long_work
                else content.DAYS_PER_REAL_SECOND)
        self.tick_remainder += float(real_seconds) * rate
        while self.tick_remainder >= content.TICK_DAYS - 1e-9:
            self.tick_remainder -= content.TICK_DAYS
            arrival_before = self.arrival_serial
            self._tick(content.TICK_DAYS)
            if (self.arrival_serial != arrival_before or self.expired or self.ending
                    or self.blocked_by_event()):
                self.tick_remainder = 0.0
                return

    # --------------------------------------------------------------------- tick

    def loop_context(self) -> LoopContext:
        """Всё, что циклам разрешено знать о текущем дне."""
        definition = _activity(self.activity["id"]) if self.activity is not None else None
        return LoopContext(
            terrain=rules.terrain_at(self.x, self.y, self.map_roads, self.map_terrain_areas),
            moving=bool(self.moving),
            activity_kind=self.activity_kind(definition),
            at_power_site=self.at_power_site(),
            injured=self.injury_days > 0,
            supplies=int(self.supplies),
            body=int(self.body),
            stage_index=int(self.breakthrough.stage_index),
        )

    def activity_kind(self, definition) -> str:
        """Культивация — это занятие, а не разговор и не дорожное дело."""
        if definition is None:
            return ""
        if definition.definition_id in content.CULTIVATION_ACTIVITIES:
            return "cultivation"
        return definition.kind

    def at_power_site(self) -> bool:
        """Стоит ли герой в найденном месте силы."""
        for place in self.map_opportunities:
            if self.opportunity_state.get(place.definition_id) in (DISCOVERED, RESOLVED):
                if rules.distance(self.x, self.y, place.x, place.y) <= place.direct_radius + 0.01:
                    return True
        return False

    def _apply_loop_effect(self, effect) -> None:
        if effect.body_delta:
            self.body = max(1, self.body + effect.body_delta)
        if effect.supplies_delta:
            self.supplies = max(0, self.supplies + effect.supplies_delta)
        for note in effect.notes:
            self._note(note)
        pending_injury = self.build.rule.injury_days() if self.build.rule is not None else 0
        if pending_injury:
            self.injury_days = float(pending_injury)
        self._vessel_speed = effect.speed_factor

    def _tick(self, days: float) -> None:
        self.lock_build()
        self.day += days
        self.age_days += days
        self._consume_upkeep(days)
        self._advance_economy()
        self._advance_job(days)
        self._advance_crafting(days)
        was_injured = self.injury_days > 0
        self.injury_days = max(0.0, self.injury_days - days)
        if self.craft_road_days > 0:
            self.craft_road_days = max(0.0, self.craft_road_days - days)
        if was_injured and self.injury_days <= 0:
            # Зажившая рана — это событие, а не ноль в поле.
            self._apply_loop_effect(
                self.build.on_wound_healed(self.breakthrough.stage_index))
        self._apply_loop_effect(self.build.advance_loops(self.loop_context(), days))
        self.days_since_note += days
        self.longest_quiet_days = max(self.longest_quiet_days, self.days_since_note)

        previous_season = self.season
        self.season = rules.season_name(self.day)
        if self.season != previous_season:
            notes = content.SEASON_NOTES[self.season]
            self._note(f"{self.season}. " + self.rng.stream("mecultivate.season").choice(notes))

        if self.breakthrough.attempt is not None:
            breakthroughs.advance(self, days)
        elif self.activity is not None:
            self._advance_activity(days)
        elif self.moving and self.destination is not None:
            self._advance_travel(days)

        self._check_clues()
        self._check_discoveries()
        self._check_encounter()
        self._check_actor_agendas()
        self._check_world_changes()
        self._check_actor_callbacks()
        self._check_actor_pursuit()
        self._check_actor_meetings()
        # Ситуации проверяются последними намеренно: находка, мир, долг,
        # преследование и встреча — это уже начатые истории, а свободный случай
        # обязан им уступать. Любая из проверок выше поднимает notice, и тогда
        # `_check_situations` просто не сработает.
        self._check_situations()

        if self.remaining_days() <= 0:
            self.expired = True
            self.moving = False
            self.paused = True
            self.activity = None
            self._note("Срок вышел. Тело больше не поднимается на дорогу.")
            self._finish(endings.PATH_FORMED if self.path_formed() else endings.EXPIRED)
        else:
            self._check_ending()

    def _advance_activity(self, days: float) -> None:
        definition = _activity(self.activity["id"])
        needed = self.activity_days(definition)
        before = self.activity["days_done"]
        self.activity["days_done"] += days
        self._check_activity_information(definition, before, self.activity["days_done"], needed)
        self._check_activity_milestones(definition, before, self.activity["days_done"], needed)
        self._check_activity_effects(definition, before, self.activity["days_done"], needed)
        self._activity_beat(definition, before, self.activity["days_done"], needed)
        if self.activity["days_done"] < needed:
            return
        run_id = str(self.activity.get("run_id", ""))
        cycle = int(self.activity.get("cycle", 0))
        watch = float(self.activity.get("watch", 0.0))
        self.activity_progress[definition.definition_id] = float(needed)
        self.activity = None
        comparison = self._apply_activity_result(
            definition, run_id=run_id, cycle=cycle)
        self._continue_repeat(definition, run_id, cycle, watch, comparison)

    def _check_activity_information(self, definition, before: float, after: float,
                                    needed: int) -> None:
        milestone = content.ACTIVITY_RUMOR_PROGRESS.get(definition.definition_id)
        if milestone is None:
            return
        fraction, rumor_id = milestone
        threshold = needed * fraction
        if before < threshold <= after and self.learn_rumor(rumor_id):
            rumor = next(row for row in self.map_rumors if row.definition_id == rumor_id)
            self._note(
                f"Первые сходящиеся сведения: {rumor.title.lower()}. "
                "Это ещё широкий район; продолжение занятия уточнит рассказ.")

    def _check_activity_effects(self, definition, before: float, after: float,
                                needed: int) -> None:
        """Устойчивый результат смысловой фазы.

        Он начисляется один раз за жизнь и не отменяется прерыванием: игрок,
        остановившийся на середине, заплатил днями и обязан унести то, что
        уже понял.
        """
        for effect in activity_schema.milestone_effects(definition.definition_id):
            if effect.definition_id in self.activity_effects:
                continue
            # Порог сравнивается только с достигнутым: занятие, восстановленное
            # из сохранения уже за серединой, обязано выдать пройденную фазу,
            # а не пропустить её потому, что «шага через порог» не случилось.
            if after < needed * effect.fraction:
                continue
            if not self._apply_activity_effect(effect):
                continue
            self.activity_effects.add(effect.definition_id)
            if effect.note:
                self._note(effect.note)

    def _apply_activity_effect(self, effect) -> bool:
        """Применить эффект фазы. Ложь — состояние уже знало это раньше."""
        if effect.effect == activity_schema.EFFECT_KNOWLEDGE:
            if effect.ref == activity_schema.KNOWLEDGE_FLAW:
                if self.flaw_understood:
                    return False
                self.flaw_understood = True
                return True
            return False
        if effect.effect == activity_schema.EFFECT_RUMOR:
            return self.learn_rumor(effect.ref)
        return False

    def activity_state_snapshot(self) -> dict:
        """Текущее занятие в сохраняемом виде. Пусто — герой ничем не занят."""
        if self.activity is None:
            return {}
        return {
            "id": self.activity["id"],
            "placeId": self.activity.get("place_id", ""),
            "daysDone": round(float(self.activity["days_done"]), 6),
            "runId": str(self.activity.get("run_id", "")),
            "cycle": int(self.activity.get("cycle", 0)),
            "watch": round(float(self.activity.get("watch", 0.0)), 6),
        }

    def restore_activity_state(self, payload: dict | None) -> bool:
        """Вернуть прерванное занятие из снимка.

        Отдельная точка восстановления, а не общий загрузчик: у прототипа его
        нет, а текущее занятие — единственное живое состояние, которое обязано
        переживать сохранение уже сейчас.
        """
        if not payload:
            self.activity = None
            return False
        definition = _activity(payload.get("id", ""))
        if definition is None:
            self.activity = None
            return False
        self.activity = {
            "id": definition.definition_id,
            "place_id": payload.get("placeId", definition.place_id),
            "days_done": float(payload.get("daysDone", 0.0)),
            # Запуск восстанавливается вместе с занятием: без него загруженный
            # круг получил бы новую квитанцию и заплатил бы второй раз.
            "run_id": str(payload.get("runId", "")
                          or f"{self.lives.index}:{definition.definition_id}:"
                             f"{self.activity_runs_started}"),
            "cycle": int(payload.get("cycle", 0)),
            "watch": float(payload.get("watch", 0.0)),
        }
        return True

    def _check_activity_milestones(self, definition, before: float, after: float,
                                   needed: int) -> None:
        """Pay out visible partial mastery once per stage and completion cycle."""
        if not definition.milestones:
            return
        cycle = self.activity_completion_counts.get(definition.definition_id, 0)
        phase_xp = self._activity_phase_mastery_xp(definition)
        for index, milestone in enumerate(definition.milestones):
            threshold = needed * milestone.fraction
            claim_id = f"{definition.definition_id}:{cycle}:{index}"
            if claim_id in self.activity_milestones_claimed:
                continue
            if before < threshold <= after:
                self.activity_milestones_claimed.add(claim_id)
                if phase_xp:
                    self._gain_activity_mastery(
                        definition.mastery_id, phase_xp,
                        f"этап «{milestone.title.lower()}»")
                self._note(f"{definition.name} · {milestone.title}. {milestone.note}")

    def _activity_beat(self, definition, before: float, after: float, needed: int) -> None:
        step = content.ACTIVITY_BEAT_DAYS
        if needed <= step:
            return
        index = int(after // step) - 1
        if int(before // step) == int(after // step) or after >= needed:
            return
        beats = content.ACTIVITY_BEATS.get(definition.definition_id, ())
        if 0 <= index < len(beats):
            self._note(beats[index])
        else:
            self._note(f"{definition.name}: {int(after)} из {needed} дней.")

    def activity_days(self, definition) -> int:
        """The bell trial is the one activity the world can shorten."""
        if definition.definition_id == "bell_trial":
            return self.bell_trial_days()
        practice_factor = (rules.cultivation_time_factor(self.breakthrough.stage_index)
                           if definition.definition_id in content.CULTIVATION_ACTIVITIES
                           else 1.0)
        if not definition.mastery_id:
            return max(1, int(round(definition.days * practice_factor)))
        level = self.activity_mastery_level(definition.mastery_id)
        factor = 1.0 - level * content.ACTIVITY_MASTERY_TIME_DISCOUNT_PER_LEVEL
        return max(1, int(round(definition.days * max(0.75, factor) * practice_factor)))

    def _pay_plan_outputs(self, definition) -> None:
        """Выходы и цена мигрированного занятия — по объявленному плану.

        Это и есть «единый исполнитель» SB3. До него один и тот же выход мог
        начисляться и веткой `elif`, и таблицей содержания; проверка плана
        теперь не пропускает выход, оставшийся у двух владельцев.

        Здесь платится только то, что план объявил своим (`OWNER_PLAN`). Фаза
        платит сама на своей доле, общий механизм — сам по дням; исполнитель
        их не дублирует.
        """
        activity_id = definition.definition_id
        plan = activity_schema.plan(activity_id)
        if plan is None:
            return

        for gain in activity_schema.owned_gains(activity_id, activity_schema.OWNER_PLAN):
            if gain.kind == activity_schema.GAIN_INSIGHT:
                self.gain_insight(gain.amount, gain.note.lower().rstrip(".")
                                  or "занятие объяснило себя")
            elif gain.kind == activity_schema.GAIN_JOURNEY:
                self._gain_journey_experience(gain.amount, "дорожная подготовка")
            elif gain.kind == activity_schema.GAIN_SUPPLIES:
                self.supplies = min(self.supply_cap(), self.supplies + gain.amount)
                self._note(f"Получено припасов: {gain.amount}.")
            elif gain.kind == activity_schema.GAIN_BODY:
                self.body = max(1, min(100, self.body + gain.amount))
            elif gain.kind == activity_schema.GAIN_RUMOR:
                self.learn_rumor(gain.ref)
            elif gain.kind == activity_schema.GAIN_KNOWLEDGE:
                if gain.ref == activity_schema.KNOWLEDGE_FLAW:
                    self.flaw_understood = True
                    self._note(f"{self._flaw_definition().name}: {self._flaw_definition().line}")
            elif gain.kind == activity_schema.GAIN_PREPARATION:
                self._add_preparation(gain.ref, gain.amount)
            elif gain.kind == activity_schema.GAIN_CONDITIONING:
                self._add_conditioning(gain.amount)
            elif gain.kind == activity_schema.GAIN_INJURY_RELIEF:
                if self.injury_days > 0:
                    healed = min(float(self.injury_days), float(gain.amount))
                    self.injury_days = max(0.0, self.injury_days - healed)
                    self._note(f"Рана короче на {int(healed)} дней.")

        for cost in activity_schema.costs(activity_id):
            # Дни списаны самим занятием, припасы — при запуске круга. Здесь
            # остаётся то, чем занятие платит по итогу.
            if cost.kind == activity_schema.COST_BODY:
                self.body = max(20, self.body - cost.amount)
            elif cost.kind == activity_schema.COST_INJURY:
                self.injury_days = float(cost.amount)

        for unlock in activity_schema.unlocks(activity_id):
            if unlock.kind == activity_schema.UNLOCK_RUMOR:
                self.learn_rumor(unlock.ref)
                if unlock.ref not in self.knowledge.verified_rumors:
                    self.knowledge.verified_rumors.add(unlock.ref)
                    if unlock.note:
                        self._note(unlock.note)

    def _declared_journey_xp(self, activity_id: str) -> int:
        """Сколько опыта Пути обещано. Один источник числа, не два."""
        for gain in activity_schema.owned_gains(activity_id,
                                                activity_schema.OWNER_PLAN):
            if gain.kind == activity_schema.GAIN_JOURNEY:
                return int(gain.amount)
        return int(content.ACTIVITY_JOURNEY_XP_REWARD.get(activity_id, 0))

    def conditioning_cap(self) -> int:
        """Предел стойки на нынешней ступени. Прорыв его раздвигает."""
        return (content.CONDITIONING_BASE_CAP
                + content.CONDITIONING_CAP_PER_STAGE
                * max(0, int(self.breakthrough.stage_index)))

    def conditioning_bonus(self) -> dict:
        """Что стойка добавляет в единственный расчёт характеристик."""
        level = max(0, int(self.conditioning_level))
        if not level:
            return {}
        return {
            "hp": level * content.CONDITIONING_HP_PER_LEVEL,
            "attack": level * content.CONDITIONING_ATTACK_PER_LEVEL,
            "defense": level * content.CONDITIONING_DEFENSE_PER_LEVEL,
        }

    def _add_conditioning(self, amount: int) -> None:
        cap = self.conditioning_cap()
        before = int(self.conditioning_level)
        after = min(cap, before + max(0, int(amount)))
        if after <= before:
            return
        self.conditioning_level = after
        self._note(f"Стойка · уровень {after} из {cap}. "
                   f"Тело в бою +{content.CONDITIONING_HP_PER_LEVEL}, "
                   f"удар +{content.CONDITIONING_ATTACK_PER_LEVEL}, "
                   f"защита +{content.CONDITIONING_DEFENSE_PER_LEVEL}.")

    def conditioning_reward_line(self) -> str:
        return (f"За уровень: тело в бою +{content.CONDITIONING_HP_PER_LEVEL}, "
                f"удар +{content.CONDITIONING_ATTACK_PER_LEVEL}, "
                f"защита +{content.CONDITIONING_DEFENSE_PER_LEVEL}. Усталость учитывается отдельно.")

    def conditioning_result_line(self) -> str:
        stats = self.hero_stats()
        return (f"Сейчас в бою: тело {int(stats['hp'])}, удар {stats['attack']}, "
                f"защита {stats['defense']}. Стойка {self.conditioning_level}/{self.conditioning_cap()}.")

    def _add_preparation(self, vessel_id: str, amount: int) -> None:
        """Положить запас в вместилище, не переступая предел ступени."""
        stored, capacity = self._preparation(vessel_id)
        if capacity <= 0.0:
            return
        loop = self.build.loop
        after = min(capacity, stored + float(amount))
        if after <= stored:
            return
        loop.stored = after
        loop.produced_days += 1.0
        self._note(f"{loop.resource_name.capitalize()}: {int(after)} "
                   f"из {int(capacity)}.")

    def _activity_result_snapshot(self, definition) -> dict:
        """Small semantic before/after sample for completion feedback.

        This is deliberately not persistent state.  It is taken immediately
        before the single result owner pays a receipt, then compared with the
        resulting world.  QML therefore never guesses what an activity gave.
        """
        vessel_id = self.build.vessel_id
        reserve = self._preparation(vessel_id)[0] if vessel_id else 0.0
        mastery_id = definition.mastery_id
        return {
            "supplies": int(self.supplies),
            "body": int(self.body),
            "combatStats": self.hero_stats() if definition.definition_id == "body_conditioning" else {},
            "insight": int(self.build.insight),
            "journey": int(self.journey_experience_days),
            "reserve": int(reserve),
            "mastery": int(self.activity_mastery_xp.get(mastery_id, 0.0)),
            "techniques": set(self.build.technique_ids),
            "vessels": set(self.build.found_vessels),
            "rumors": set(self.known_rumors),
            "recipes": set(self.crafting.known),
        }

    def _activity_result_comparison(self, definition, before: dict) -> str:
        """Describe at most three actual changes made by the result owner."""
        if definition.definition_id == "body_conditioning":
            after = self.hero_stats()
            return "В бою: " + " · ".join(
                f"{label} {int(before['combatStats'][key])} → {int(after[key])}"
                for key, label in (("hp", "тело"), ("attack", "удар"), ("defense", "защита")))
        vessel_id = self.build.vessel_id
        reserve = int(self._preparation(vessel_id)[0]) if vessel_id else 0
        mastery = int(self.activity_mastery_xp.get(definition.mastery_id, 0.0))
        lines: list[str] = []

        learned = [definitions.technique(row).name
                   for row in self.build.technique_ids
                   if row not in before["techniques"] and definitions.technique(row)]
        if learned:
            lines.append("Освоено: " + ", ".join(learned))
        found = [definitions.vessel(row).name
                 for row in self.build.found_vessels
                 if row not in before["vessels"] and definitions.vessel(row)]
        if found:
            lines.append("Найдено основание: " + ", ".join(found))
        new_recipes = [crafting.recipe(row).name
                       for row in self.crafting.known
                       if row not in before["recipes"] and crafting.recipe(row)]
        if new_recipes:
            lines.append("Понятен рецепт: " + ", ".join(new_recipes))
        rumor_gain = len(set(self.known_rumors) - before["rumors"])
        if rumor_gain:
            lines.append(f"Новых сведений: +{rumor_gain}")

        for label, old, new in (
                ("Запас основания", before["reserve"], reserve),
                ("Прозрение", before["insight"], int(self.build.insight)),
                ("Опыт Пути", before["journey"], int(self.journey_experience_days)),
                ("Местная выучка", before["mastery"], mastery),
                ("Припасы", before["supplies"], int(self.supplies)),
                ("Тело", before["body"], int(self.body))):
            if old != new:
                lines.append(f"{label}: {old} → {new}")
        if definition.definition_id == "study_body_limits":
            # Диагноз ценен не прозрением, а ответом «что мне подходит».
            return " · ".join(lines[:2] + [self.flaw_guide_line()])
        return " · ".join(lines[:3]) or definition.result_note

    def _apply_activity_result(self, definition, *, run_id: str = "",
                               cycle: int = 0) -> str:
        activity_id = definition.definition_id
        # Квитанция круга. Один запуск, один круг — одна выплата. Сохранение,
        # сделанное на границе награды, после загрузки находит свою квитанцию
        # и не платит второй раз.
        #
        # Без запуска квитанции нет: так занятие вызывают только напрямую из
        # проверки одной фазы. Ставить туда общий ключ нельзя — он молча
        # проглотил бы второй честный круг повторяемого дела.
        if run_id:
            receipt = f"{run_id}#{cycle}"
            if receipt in self.activity_receipts:
                return ""
            self.activity_receipts.add(receipt)
        before = self._activity_result_snapshot(definition)
        text = definition.result_note
        completion_index = self.activity_completion_counts.get(activity_id, 0)

        if definition.repeatable:
            # A shift is a fresh piece of life, not a permanently full bar.
            self.activity_progress.pop(activity_id, None)
            self.paid_activities.discard(activity_id)
        else:
            self.completed_activities.add(activity_id)

        if definition.kind == "talk":
            self.finished_talks.add(activity_id)
            hinted = content.TALK_REVEALS_VESSEL.get(activity_id, "")
            if hinted:
                self.reveal_vessel(hinted, "Разговор показал:")
            for rumor_id in content.ACTIVITY_RUMOR_GRANTS.get(activity_id, ()):
                self.learn_rumor(rumor_id)
                self.knowledge.verified_rumors.add(rumor_id)
            if activity_id == "talk_ford":
                self.encounter_warned = True

        elif activity_id == "absorb_spring":
            self.spring_reserve = True
            self.opportunity_state["spirit_spring"] = RESOLVED
            self.world_truth.resolve("spirit_spring")

        elif activity_id == "qi_meditation":
            # The flaw is a rule, not a die roll: the same attempt always ends
            # the same way, and the explanation is the reward.
            #
            # Начислений здесь больше нет: знание платит устойчивая фаза,
            # прозрение, тело и рану — исполнитель плана. Осталось то, что
            # никто кроме этой ветки не делает: счёт попыток и рассказ.
            self.meditation_attempts += 1
            self._note(content.FLAW_FAILURE_NOTE)
            self._note(content.FLAW_HINT_NOTE)
            text = definition.result_note + "\n\n" + content.FLAW_FAILURE_NOTE

        elif activity_id in ("bell_trial", "iron_bark_trial"):
            self.body_tempering = 1
            self.body_answer_found = True
            place_id = definition.place_id
            self.opportunity_state[place_id] = RESOLVED
            self.world_truth.resolve(place_id)
            self._note(content.BODY_TEMPERING_NOTE)
            text = definition.result_note + "\n\n" + content.BODY_TEMPERING_NOTE

        elif activity_id == "study_mirror_pond":
            self.flaw_understood = True
            self.opportunity_state["mirror_pond"] = RESOLVED
            self.world_truth.resolve("mirror_pond")

        elif activity_id == "search_kiln":
            self.supplies = min(180, self.supplies + 60)
            self.opportunity_state["abandoned_kiln"] = RESOLVED
            self.world_truth.resolve("abandoned_kiln")

        elif activity_id == "read_hermit_notes":
            for rumor_id in content.ACTIVITY_RUMOR_GRANTS.get(activity_id, ()):
                self.learn_rumor(rumor_id)
            self.opportunity_state["hermit_court"] = RESOLVED
            self.world_truth.resolve("hermit_court")

        # Единственная точка, где начисляются выходы мигрированного занятия.
        # Всё, что план объявил своим, платится здесь и больше нигде.
        self._pay_plan_outputs(definition)

        share = self._economy_activity_share(activity_id, definition)
        if share is not None:
            if share["supplies"]:
                self.supplies = min(self.supply_cap(), self.supplies + share["supplies"])
            self._note(share["note"])
        else:
            reward = content.ACTIVITY_SUPPLY_REWARD.get(activity_id, 0)
            if reward:
                reward = self.activity_supply_reward(activity_id)
                self.supplies = min(self.supply_cap(), self.supplies + reward)
                self._note(f"Получено припасов: {reward}.")

        if activity_id == "sect_request_entry":
            self.sect_admitted = True
            self._note("Внешний двор открыт. Это ещё не ученичество, но уже доступ.")

        learned_recipe = crafting.recipe_for_activity(activity_id)
        if learned_recipe is not None and self.crafting.learn(learned_recipe.definition_id):
            self._note(f"Понятно, как это делается: «{learned_recipe.name.lower()}». "
                       f"{learned_recipe.knowledge_source}")

        for vessel_id in content.ACTIVITY_VESSEL_REVEALS.get(activity_id, ()):
            self.reveal_vessel(vessel_id, "Занятие показало:")

        technique_id = content.ACTIVITY_TECHNIQUE_GRANTS.get(activity_id, "")
        if technique_id:
            learned = self.build.learn_technique(technique_id)
            if learned.ok:
                self._note(f"Техника понята: «{definitions.technique(technique_id).name}».")

        self._observe_technique_sources("activity", activity_id)

        insight = content.ACTIVITY_INSIGHT_REWARD.get(activity_id, 0)
        if insight:
            self.gain_insight(insight, "разбор каменных наставлений")

        journey_xp = content.ACTIVITY_JOURNEY_XP_REWARD.get(activity_id, 0)
        if journey_xp:
            self._gain_journey_experience(journey_xp, "дорожная подготовка")

        final_mastery_xp = self._activity_final_mastery_xp(definition)
        if final_mastery_xp:
            self._gain_activity_mastery(
                definition.mastery_id, final_mastery_xp,
                f"завершено «{definition.name.lower()}»")

        owner = factions.faction_for_activity(activity_id)
        if owner is not None:
            # Группа узнаётся работой, а не списком: ты был у них и видел,
            # чем они живут.
            self.reveal_faction(owner.definition_id, "interest",
                                factions.cause_id("work", owner.definition_id, activity_id),
                                "Здесь понятно, чего они добиваются.")
            if completion_index == 0:
                self.shift_faction(
                    owner.definition_id, 1, f"work:{activity_id}",
                    f"Ты отработал у них: {definition.name.lower()}.")

        self.activity_completion_counts[activity_id] = completion_index + 1

        self._note(definition.result_note)
        # A repeating practice is one decision, not a sequence of modal
        # confirmations. The strip remains visible while its next cycle starts.
        comparison = self._activity_result_comparison(definition, before)
        if run_id and not activity_schema.repeats(activity_id):
            # Completion returns control, but does not open another full-screen
            # card.  The compact receipt states what really changed.
            self.paused = True
            self._show_feedback(f"Завершено · {definition.name}", comparison)
        return comparison

    def learn_rumor(self, rumor_id: str) -> bool:
        """A rumour enters the world through a person, with a day attached."""
        rumor = next((row for row in self.map_rumors if row.definition_id == rumor_id), None)
        if rumor is None or rumor_id in self.known_rumors:
            return False
        self.known_rumors.append(rumor_id)
        if (rumor.target_kind == "opportunity" and
                self.opportunity_state.get(rumor.opportunity_id) == HIDDEN):
            self.opportunity_state[rumor.opportunity_id] = RUMORED
        if not self.first_rumor_id:
            self.first_rumor_id = rumor_id
            self.first_rumor_day = int(self.day)
        self._note(f"Слух: {rumor.title.lower()}. Источник: {rumor.source}.")
        return True

    def _advance_travel(self, days: float) -> None:
        target_x, target_y = self.destination
        step = (rules.units_per_day(self.x, self.y, self.mount,
                                    self.map_roads, self.map_terrain_areas)
                * self.travel_speed_factor() * days)
        left = rules.distance(self.x, self.y, target_x, target_y)
        if step >= left:
            self.x, self.y = target_x, target_y
            if self.route_waypoints:
                self.route_waypoints.pop(0)
            if self.route_waypoints:
                self.destination = self.route_waypoints[0]
            else:
                self.destination = None
                self.moving = False
                self._complete_route()
        else:
            self.x += (target_x - self.x) / left * step
            self.y += (target_y - self.y) / left * step

        self._explore_around(self.x, self.y)
        if rules.distance(self.x, self.y, *self.trail[-1]) >= TRAIL_STEP:
            self.trail.append((self.x, self.y))
        self._check_waypoints()
        self._gain_journey_experience(days, "дорога", announce=False)

    def _complete_route(self) -> None:
        """A completed order returns control before another game-day can pass."""
        self.paused = True
        place = self.current_place_view()
        if place:
            title = f"Прибытие · {place['name']}"
            text = "Время остановлено. Можно открыть занятия этого места или построить следующий маршрут."
        else:
            title = "Путь завершён"
            text = "Время остановлено. Здесь доступны походные занятия и выбор нового маршрута."
        self._show_feedback(title, text)
        self._note(title + ".")

    def _show_feedback(self, title: str, text: str) -> None:
        """Publish a compact non-modal map message with a unique token."""
        self.arrival_serial += 1
        self.arrival_feedback = {
            "token": self.arrival_serial,
            "title": title,
            "text": text,
        }

    def _consume_upkeep(self, days: float) -> None:
        """Герой ест каждый день. Это единственный постоянный расход припасов.

        Дробный остаток копится, целые припасы уходят. Неоплаченный день не
        превращается в долг: он превращается в голод, а голод берёт своё не
        припасами, а сроком.
        """
        self.upkeep_owed += days * self.upkeep_per_day()
        whole = int(self.upkeep_owed)
        if whole <= 0:
            return
        self.upkeep_owed -= whole
        paid = min(whole, int(self.supplies))
        self.supplies -= paid
        if paid >= whole:
            self.hungry_days = 0.0
            return
        self._go_hungry(whole - paid)

    def _go_hungry(self, short: int) -> None:
        """Голодный день сгорает вдвое: срок идёт, а взамен не идёт ничего."""
        self.hungry_days += short
        self.age_days += short * content.HUNGER_LIFE_FACTOR
        self.hungry_days_total += short
        if self.moving:
            self.stop_travel()
            text = ("Запас кончился в дороге. Движение остановлено: дальше идти "
                    "не на чем.")
            self._note(text)
            self._raise_notice("travel", "Припасы кончились", text)
        elif self.hungry_days <= short:
            text = ("Есть нечего. Голодный день уходит из срока вдвое: он идёт, "
                    "а взамен не идёт ничего. Нужна работа или находка.")
            self._note(text)
            self._raise_notice("travel", "Голод", text)

    def supply_cap(self) -> int:
        """Сколько герой способен унести. Короба поднимают потолок."""
        return SUPPLY_CAP + int(self.pack_bonus)

    def upkeep_per_day(self) -> float:
        """Во что обходится день. В дороге дороже: своё несёшь с собой.

        Сбор пропитания кормит сам себя: пока он идёт, содержание не берётся,
        а награда в конце — то, что удалось унести сверх съеденного.
        """
        if self.activity and self.activity.get("id") in content.FEEDING_ACTIVITIES:
            return 0.0
        return (self.road_upkeep_per_day() if self.moving
                else self.base_upkeep_per_day)

    def _gain_journey_experience(self, days: float, reason: str,
                                 *, announce: bool = True) -> None:
        before = self.journey_level()
        self.journey_experience_days += max(0.0, float(days))
        after = self.journey_level()
        if announce and after > before:
            self._note(
                f"Путь · уровень {after}. Причина: {reason}. Скорость переходов увеличена "
                f"на {after * int(content.JOURNEY_SPEED_PER_LEVEL * 100)}%.")
        elif after > before:
            self._note(
                f"Путь · уровень {after}. Скорость переходов увеличена "
                f"на {after * int(content.JOURNEY_SPEED_PER_LEVEL * 100)}%.")

    # ---------------------------------------------------------------- knowledge

    def _check_waypoints(self) -> None:
        for waypoint in self.map_waypoints:
            if waypoint.definition_id in self.seen_waypoints:
                continue
            if rules.distance(self.x, self.y, waypoint.x, waypoint.y) <= waypoint.radius:
                self.seen_waypoints.add(waypoint.definition_id)
                self._note(waypoint.text)

    def _check_clues(self) -> None:
        for clue in self.map_clues:
            if clue.definition_id in self.found_clues:
                continue
            if self.opportunity_state.get(clue.opportunity_id) not in (HIDDEN, RUMORED):
                continue
            if rules.distance(self.x, self.y, clue.x, clue.y) <= clue.radius:
                self.found_clues.add(clue.definition_id)
                self._note(clue.text)
                self._raise_notice("clue", "След", clue.text)

    def _check_discoveries(self) -> None:
        # Ordinary authored places obey the same knowledge boundary as special
        # opportunities. They are found in space before their label or art is
        # allowed into the player projection.
        rumored = {row.opportunity_id for row in self.map_rumors
                   if row.target_kind == "place" and row.definition_id in self.known_rumors}
        for known_place in self.map_places:
            if known_place.definition_id in self.known_places:
                continue
            sight = (content.RUMORED_SETTLEMENT_SIGHT
                     if known_place.definition_id in rumored else content.VISION_RADIUS)
            if rules.distance(self.x, self.y, known_place.x, known_place.y) > sight:
                continue
            self.known_places.add(known_place.definition_id)
            self._note(f"Найдено место: {known_place.name}. {known_place.note}")
            if known_place.kind in {"city", "sect"}:
                self._raise_notice("discovery", known_place.name, known_place.note)

        for place in self.map_opportunities:
            state = self.opportunity_state.get(place.definition_id)
            if state not in (HIDDEN, RUMORED):
                continue
            radius = self._discovery_radius(place)
            if rules.distance(self.x, self.y, place.x, place.y) > radius:
                continue
            truth_status = self.world_truth.opportunity_status.get(place.definition_id, TRUTH_AVAILABLE)
            discovered_state = CHANGED if truth_status == TRUTH_CLAIMED else DISCOVERED
            self.opportunity_state[place.definition_id] = discovered_state
            self.discovery_source[place.definition_id] = (
                "по следу" if self._clue_found_for(place.definition_id)
                else ("прямым исследованием" if state == RUMORED else "без всякого слуха")
            )
            note = place.changed_note if discovered_state == CHANGED else place.note
            title = place.change_title if discovered_state == CHANGED else place.name
            self._note(f"Обнаружено: {place.name}. {note}")
            self.gain_insight(content.INSIGHT_FOR_DISCOVERY, "новое место")
            hinted = content.VESSEL_HINTS.get(place.definition_id, "")
            if hinted:
                self.reveal_vessel(hinted, f"{place.name}:")
            taught = content.PLACE_TEACHES.get(place.definition_id, "")
            if taught and self.build.vessel_id == definitions.technique(taught).vessel_id:
                if self.build.learn_technique(taught).ok:
                    self._note(f"По следам прежней практики изучена техника «{definitions.technique(taught).name}».")
            if discovered_state == CHANGED:
                self._show_feedback(
                    f"Место уже изменилось · {place.name}",
                    note + " Эта возможность больше недоступна.")
            else:
                self._raise_notice("discovery", title or place.name, note)
            if discovered_state == DISCOVERED:
                self._apply_discovery_effect(place)
            else:
                self.knowledge.known_world_changes.add(place.definition_id)

    def _apply_discovery_effect(self, place) -> None:
        """Some finds are the reward themselves; the rest open an activity."""
        if place.definition_id == "quarry_mount":
            self.mount = True
            self.opportunity_state[place.definition_id] = RESOLVED
            self.world_truth.resolve(place.definition_id)
            self._note("Каменоломня передала списанного мула без платы. Скорость на дороге ×1,45, на открытой земле ×1,15; в холмах прибавки нет.")
        elif place.definition_id == "road_cache":
            self.supplies = min(160, self.supplies + 40)
            self.opportunity_state[place.definition_id] = RESOLVED
            self.world_truth.resolve(place.definition_id)
            self._note("В тайнике найдены крупа и вяленое мясо. Припасы +40; тайник исчерпан.")

    def _discovery_radius(self, place) -> float:
        """The closer the trail got, the sooner the place gives itself away."""
        found = [row for row in self.map_clues
                 if row.opportunity_id == place.definition_id and row.definition_id in self.found_clues]
        if not found:
            return place.direct_radius
        return max(row.grants_discovery for row in found)

    def _clue_found_for(self, opportunity_id: str) -> bool:
        return any(row.opportunity_id == opportunity_id and row.definition_id in self.found_clues
                   for row in self.map_clues)

    # -------------------------------------------------------------- world & road

    def _check_encounter(self) -> None:
        if self.encounter_resolved:
            return
        if self.map_encounter_position is None:
            return
        distance = rules.distance(self.x, self.y, *self.map_encounter_position)
        if not self.encounter_warned and distance <= content.ENCOUNTER_WARNING_RADIUS:
            self.encounter_warned = True
            self._note(content.ENCOUNTER_WARNING)
        if distance <= content.ENCOUNTER_RADIUS:
            self.moving = False
            if self.encounters.active() is None:
                self.encounters.open(
                    "road_bandits", "north_road", self.day,
                    combat_adapter.reserve_combat_seed(
                        self.rng.stream("mecultivate.combat")))
            self._raise_notice("encounter", content.ENCOUNTER_TITLE,
                               content.ENCOUNTER_TEXT + "\n\nСравнение сил: " + self.force_comparison(),
                               list(content.ENCOUNTER_CHOICES))
            self._note("Засада перекрыла текущий маршрут. Движение остановлено до выбора.")

    def _check_world_changes(self) -> None:
        """Advance actor truth while keeping identity out of indirect news."""
        for pressure in self.world_truth.advance_to(self.day):
            self.actors.on_pressure_result(pressure, self.day)
            if pressure.result != "claimed":
                actor = self.actors.actor_for_pressure(pressure.definition_id)
                if actor is not None:
                    self._schedule_actor_agenda(actor)
                continue
            place = self._opportunity(pressure.target_id)
            known_state = self.opportunity_state.get(place.definition_id, HIDDEN)
            if self.activity is not None and self.activity.get("place_id") == place.definition_id:
                self.stop_activity()
            if known_state == HIDDEN:
                continue
            self.knowledge.known_world_changes.add(place.definition_id)
            if known_state == DISCOVERED:
                self.opportunity_state[place.definition_id] = CHANGED
            # A rumour may become stale without revealing the exact point.  The
            # change appears in knowledge and hides the search area, but the map
            # gains coordinates only after direct discovery.
            self._note(f"{place.name}: {place.changed_note}")
            self._show_feedback(
                f"Место изменилось · {place.name}",
                place.changed_note + " Возможность больше недоступна.")

    def _actor_arrive_competition(self, actor) -> None:
        target_id = actor.leg.destination_id
        if self.world_truth.opportunity_status.get(target_id) != TRUTH_AVAILABLE:
            actor.leg.status = "missed"
            actor.leave_presence()
            if actor.met:
                actor.known_agenda = (
                    f"не успел к месту «{self._place_name(target_id)}» и сменил путь")
                self._note(
                    f"{actor.definition.name} не успел к месту «{self._place_name(target_id)}».")
            self._schedule_actor_agenda(actor)
            return
        self.world_truth.opportunity_status[target_id] = TRUTH_CLAIMED
        actor.arrive_for_meeting(target_id, self.day, "competition")
        actor.known_where = f"сейчас у места «{self._place_name(target_id)}»" if actor.met else ""
        actor.known_agenda = actor.definition.competition_line if actor.met else ""
        self.actor_competitions += 1
        known_state = self.opportunity_state.get(target_id, HIDDEN)
        if known_state == HIDDEN:
            return
        self.knowledge.known_world_changes.add(target_id)
        if known_state == DISCOVERED:
            self.opportunity_state[target_id] = CHANGED
        if actor.met:
            self._note(
                f"{actor.definition.name} добрался до места «{self._place_name(target_id)}» раньше тебя.")

    def _break_actor_obligation(self, actor, relation, obligation,
                                memory_text: str) -> None:
        if not relation.transition_obligation(obligation, "broken"):
            return
        relation.start_pursuit(self.day)
        relation.remember(
            f"obligation-missed:{obligation.obligation_id}", self.day,
            memory_text, -8, trust=-28, respect=-15,
        )
        self.actor_debts_broken += 1
        owner = factions.faction_for_actor(actor.actor_id)
        if owner is not None:
            self.shift_faction(
                owner.definition_id, -3,
                f"debt-broken:{obligation.obligation_id}",
                f"Ты не пришёл к человеку из группы «{owner.name}».")
        actor.known_where = "ушёл, не дождавшись ответа"
        actor.known_agenda = "послал людей перекрывать известные дороги и занятия"
        self._note(f"Долг перед {actor.definition.name} просрочен; началось преследование.")

    def _check_actor_agendas(self) -> None:
        """Move seekers and close their finite presence windows."""
        for actor, event in self.actors.advance(self.day):
            leg = actor.leg
            if event == "departed":
                if actor.met:
                    actor.known_where = (
                        f"в дороге к месту «{self._place_name(leg.destination_id)}»")
                continue
            if leg.purpose == "competition":
                self._actor_arrive_competition(actor)
                continue
            if leg.purpose != "debt_call":
                continue
            relation = self.relationships.known(actor.actor_id)
            obligation = relation.owed_obligation() if relation is not None else None
            if obligation is None:
                actor.leave_presence()
                continue
            relation.transition_obligation(
                obligation, "called", day=self.day,
                window_days=actor_system.DEBT_CALL_PRESENCE_DAYS)
            actor.schedule_debt_call(
                leg.destination_id, self._place_name(leg.destination_id), self.day)
            text = (
                f"{actor.definition.name} пришёл к месту «{self._place_name(leg.destination_id)}». "
                f"Он будет ждать до дня {obligation.expires_day}: долг теперь можно вернуть "
                "только личной встречей."
            )
            self._note(
                f"Весточка от {actor.definition.name}: прибыл требовать обещанную услугу.")
            if self.notice is None:
                self._raise_notice("world", f"Долг потребован · {actor.definition.name}", text)

        for actor in self.actors.actors.values():
            if not actor.current_place_id or actor.present_until_day < 0:
                continue
            if self.day <= actor.present_until_day:
                continue
            phase = actor.meeting_phase
            target_id = actor.current_place_id
            relation = self.relationships.known(actor.actor_id)
            if phase == "debt_call" and relation is not None:
                obligation = relation.called_obligation()
                if obligation is not None:
                    self._break_actor_obligation(
                        actor, relation, obligation,
                        "Ты не пришёл вернуть услугу, пока тебя ждали.")
            elif phase == "competition":
                self.world_truth.resolve(target_id)
                if self.opportunity_state.get(target_id) != HIDDEN:
                    self.opportunity_state[target_id] = CHANGED
                if actor.met:
                    actor.known_agenda = "закончил дело и ушёл"
                    self._note(
                        f"{actor.definition.name} закончил дело у места «{self._place_name(target_id)}».")
            actor.meeting_resolved = True
            actor.leave_presence()
            actor.meeting_phase = "first"
            self._schedule_actor_agenda(actor)

    def _check_actor_callbacks(self) -> None:
        """Put owed favours onto an actor's route, or release impossible ones."""
        for actor in self.actors.actors.values():
            if not actor.met or not actor.meeting_resolved:
                continue
            relation = self.relationships.known(actor.actor_id)
            if relation is None:
                continue
            obligation = relation.owed_obligation()
            if obligation is None:
                continue
            if not actor.active or self._world_location(obligation.call_place_id) is None:
                if relation.transition_obligation(obligation, "released"):
                    self.actor_debts_released += 1
                    actor.known_agenda = "обязательство снято, потому что встреча стала невозможна"
                continue
            self._schedule_actor_agenda(actor)

    # ------------------------------------------------------------- фракции

    def reveal_faction(self, faction_id: str, fact_id: str, cause: str,
                       note: str = "") -> bool:
        """Группа входит в знание через настоящее место, дело или человека."""
        row = self.factions.get(faction_id)
        if row is None:
            return False
        first = not row.known
        if first:
            row.known = True
            self.faction_contexts_opened += 1
            row.learn_fact("sign")
            row.learn_fact("trade")
            self._note(f"{row.definition.name}: {row.definition.public_sign}")
        learned = row.learn_fact(fact_id)
        if learned and not first and note:
            self._note(f"{row.definition.name}. {note}")
        if first and cause:
            row.remember(cause, self.day, "Ты впервые вступил в дело с этой группой.", 0)
        return first or learned

    def shift_faction(self, faction_id: str, delta: int, key: str,
                      text: str) -> bool:
        """Отношение двигается только с причиной, и причина остаётся видимой."""
        row = self.factions.get(faction_id)
        if row is None or not delta:
            return False
        if not row.known:
            self.reveal_faction(faction_id, "interest",
                                factions.cause_id("first", faction_id, key), "")
            row = self.factions.get(faction_id)
        before = row.standing
        row.remember(factions.cause_id("deed", faction_id, key), self.day, text, delta)
        if row.standing != before:
            self.faction_standing_changes += 1
            row.learn_fact("interest")
            if abs(row.standing) >= factions.TRUSTED:
                row.learn_fact("conflict")
            self._note(f"{row.definition.name}: {row.stance()}.")
        return True

    def faction_standing(self, faction_id: str) -> int:
        row = self.factions.get(faction_id)
        return row.standing if row is not None else 0

    def faction_views(self) -> list[dict]:
        return self.factions.known_views()

    def _faction_for_activity(self, activity_id: str):
        return factions.faction_for_activity(activity_id)

    def _check_situations(self) -> None:
        """Свободный случай. Всё, что уже началось, имеет приоритет над ним."""
        if self.notice is not None or self.expired or self.ending:
            return
        if self.situations.pending_id or self.breakthrough.attempt is not None:
            return
        if self._pursuit_pending():
            # Преследование и ситуация не имеют права открыться вместе: игрок
            # должен видеть одну причину остановки, а не две наложенные.
            return
        if not situations.due(self):
            return
        # Бюджет прерываний проверяет сам директор и только для формы,
        # которая останавливает мир: запись и открытая возможность занятию не
        # мешают. Если модальных кандидатов не осталось, отбор вернёт None и
        # редкое расписание отодвинется ниже — как и раньше.
        blocked = situations.blocked_by_budget(self)
        definition = situations.pick(self)
        # Спор групп не о том, что герой сейчас делает: он вправе ждать, пока
        # начатая практика или работа кончится. Дорожные и местные случаи —
        # вправе прерывать: они про место, в котором герой стоит.
        if (definition is not None and self.activity is not None
                and definition.definition_id.startswith("faction_")):
            self.situations.next_day = self.day + situations.RETRY_DELAY_DAYS
            return
        if definition is None:
            for row in blocked:
                self.situations.blocked_ids.add(row.definition_id)
            self.situations.next_day = self.day + situations.RETRY_DELAY_DAYS
            return
        situations.raise_situation(self, definition)
        if definition.definition_id.startswith("faction_"):
            self.faction_situations += 1

    def _pursuit_pending(self) -> bool:
        """Есть ли преследование, которое вот-вот прервёт дорогу или занятие."""
        for actor in self.actors.actors.values():
            relation = self.relationships.known(actor.actor_id)
            if (relation is not None and relation.pursuit_state == "active"
                    and self.day >= relation.pursuit_due_day):
                return True
        return False

    def situation_view(self) -> dict:
        return situations.view(self)

    def take_situation_offer(self, offer_id: str) -> CommandResult:
        """Взять открытую возможность. Отказ называет причину.

        Возможность ничего не отменяет и не торопит: она лежит открытой
        объявленное число дней, и цена берётся здесь — в день согласия.
        """
        row = next((item for item in situations.open_offers(self)
                    if item["id"] == offer_id), None)
        if row is None:
            return CommandResult(False, "offer_closed",
                                 "Эта возможность уже закрыта.")
        if not row["available"]:
            return CommandResult(False, "offer_unaffordable", row["hint"])
        if not situations.take_offer(self, offer_id):
            return CommandResult(False, "offer_refused",
                                 "Возможность не открылась.")
        return CommandResult(True, "ok", events=("situation_offer_taken",))

    def _check_actor_pursuit(self) -> None:
        """A hostile contact interrupts an actual route or occupation at most twice."""
        if self.notice is not None or not (self.moving or self.activity is not None):
            return
        for actor in self.actors.actors.values():
            relation = self.relationships.known(actor.actor_id)
            if (relation is None or relation.pursuit_state != "active" or
                    self.day < relation.pursuit_due_day):
                continue
            action = "дорогу" if self.moving else "занятие"
            text = (
                f"Люди, связанные с {actor.definition.name}, перекрыли {action}. "
                "Причина — нарушенное обязательство. Можно заплатить 35 припасов, "
                "потратить 10 припасов и 14 дней на обход либо прорваться с потерей тела."
            )
            self.moving = False
            self._raise_notice(
                "actor_pursuit", f"Чужой заслон · {actor.definition.name}",
                text, self._actor_pursuit_choices())
            self.notice["actorId"] = actor.actor_id
            self._note(f"Преследование {actor.definition.name} настигло тебя за делом.")
            return

    def _check_actor_meetings(self) -> None:
        """A person becomes known only while sharing an observed place."""
        if self.notice is not None:
            return
        for actor in self.actors.actors.values():
            if not actor.available_for_meeting(self.day):
                continue
            place = next((row for row in self.map_opportunities
                          if row.definition_id == actor.current_place_id), None)
            radius = place.direct_radius + 0.01 if place is not None else content.PLACE_TALK_RADIUS + 0.01
            if place is None:
                place = next((row for row in self.map_places
                              if row.definition_id == actor.current_place_id), None)
            if place is None or rules.distance(self.x, self.y, place.x, place.y) > radius:
                continue
            actor.reveal_meeting_facets()
            self.relationships.for_actor(actor.actor_id)
            self.moving = False
            if actor.meeting_phase == "debt_call":
                text = (
                    f"{actor.definition.name} ждёт у места «{place.name}» и требует обещанную услугу. "
                    "Возврат стоит 20 припасов и 12 дней. Отказ нарушит обязательство и начнёт преследование."
                )
                choices = self._actor_debt_choices()
            elif actor.meeting_phase == "competition":
                actor.known_where = f"сейчас у места «{place.name}»"
                text = (
                    f"У места «{place.name}» находится {actor.definition.name}. "
                    f"Вы претендуете на одну возможность. "
                    f"{actor.definition.competition_line}\n\n"
                    "Можно разделить расходы и результат, заплатить за право продолжить поиск или уступить возможность."
                )
                choices = self._actor_competition_choices()
            else:
                actor.known_where = f"встречен у места «{place.name}»"
                text = (
                    f"У места «{place.name}» находится человек, пришедший раньше тебя. "
                    f"{actor.definition.first_impression}\n\n"
                    f"Это {actor.definition.name}, {actor.definition.role}. "
                    f"{actor.definition.voice} Часть возможности уже использована; можно предложить обмен, запросить сведения или уйти."
                )
                choices = self._actor_meeting_choices()
            self._raise_notice(
                "actor_meeting", actor.definition.name, text, choices)
            self.notice["actorId"] = actor.actor_id
            self.notice["meetingPhase"] = actor.meeting_phase
            self._note(f"Встречен человек: {actor.definition.name}, {actor.definition.role}.")
            return

    def _apply_combat_aftermath(self, resolution, objective_id: str, *,
                                encounter_definition=None) -> bool:
        """Apply the already resolved result once; replay has no authority."""
        if self.combat_aftermath_applied:
            return False
        instance = self.encounters.active()
        encounter_definition = (encounter_definition or
                                (encounters.encounter(instance.definition_id)
                                 if instance is not None else
                                 encounters.encounter("road_bandits")))
        prior_training_reward = self._training_reward_claimed()
        if not self.encounters.claim_outcome(self.day):
            return False
        objective = combat_adapter.objective(objective_id)
        hero_escaped = resolution.hero_escaped
        success = resolution.success
        if hero_escaped:
            self.combat_result = "отступление"
        elif success:
            self.combat_result = "победа"
        else:
            self.combat_result = "поражение"
        if encounter_definition.safe_training:
            if success and not prior_training_reward:
                self.gain_insight(1, "разбор первого учебного поединка")
                self._observe_technique_sources("combat", "first_victory")
                if instance is not None:
                    instance.reward_claimed = True
            if hero_escaped:
                aftermath = (f"Учебный отход занял {resolution.turns} обменов. "
                             "Тело и припасы не изменились.")
            elif success:
                aftermath = (f"Учебный поединок выигран за {resolution.turns} обменов. "
                             "Тело и припасы не изменились.")
            else:
                aftermath = (f"Учебный поединок закончен за {resolution.turns} обменов. "
                             "Тело и припасы не изменились.")
            if success and not prior_training_reward:
                aftermath += " Награда: прозрение +1. Открыто изучение «Блока»: 8 дней и 1 прозрение."
            elif success:
                aftermath += " Одноразовая награда уже получена."
            self._note(aftermath)
            self.combat_record["aftermath"] = aftermath
            self.combat_aftermath_applied = True
            return True

        self.gain_insight(content.INSIGHT_FOR_FIGHT, "наблюдение за действиями противников в бою")
        if instance is not None:
            instance.reward_claimed = True
        self.reveal_vessel(content.FIGHT_REVEALS_VESSEL, "Бой показал:")

        if hero_escaped:
            aftermath = f"Отход занял {resolution.turns} обменов. Добычи нет; тело сохранено."
            self._note(aftermath)
        elif success:
            reward = objective.supplies_on_success
            self.supplies = min(160, self.supplies + reward)
            aftermath = f"Цель достигнута за {resolution.turns} обменов. Припасы +{reward}."
            self._note(aftermath)
            self._observe_technique_sources("combat", "first_victory")
            if resolution.hero_hp <= resolution.hero_max_hp * 0.5:
                self._injure("После победы осталось меньше половины здоровья; получена рана.")
                aftermath += f" Получена рана на {content.INJURY_DAYS} дней."
        else:
            self.supplies = max(0, self.supplies - 25)
            aftermath = f"Заслон не пройден за {resolution.turns} обменов. Припасы −25."
            self._injure(aftermath + " Получена рана.")
            aftermath += f" Получена рана на {content.INJURY_DAYS} дней."
        self.combat_record["aftermath"] = aftermath
        self.combat_aftermath_applied = True
        return True

    def combat_view(self) -> dict:
        if not self.combat_phase:
            return {}
        instance, encounter_definition = self._active_encounter()
        enemy_profile = (encounters.profile(encounter_definition.profile_id)
                         if encounter_definition is not None else None)
        return {
            "phase": self.combat_phase,
            "preparation": combat_adapter.preparation_view(
                self.build,
                hero_stats=self.hero_stats(),
                supplies=self.supplies,
                injured=self.injury_days > 0,
                enemy_name=enemy_profile.name if enemy_profile else content.BANDIT_NAME,
                enemy_stage=enemy_profile.stage if enemy_profile else content.BANDIT_STAGE,
                comparison=self.force_comparison(enemy_profile),
                enemy_profile=enemy_profile,
                safe_training=bool(encounter_definition.safe_training),
            ),
            "record": dict(self.combat_record),
            "encounterId": instance.instance_id if instance is not None else "",
        }

    def hero_stats(self) -> dict:
        """Canonical world snapshot used by preview and actual resolution."""
        legacy = (breakthroughs.LEGACY_BODY_TEMPERING_RECEIPT
                  in self.breakthrough.benefit_receipts)
        return rules.effective_combat_stats(
            self.build, self.breakthrough.stage_index, self.body, self.supplies,
            self.injury_days > 0, legacy_body_bonus=legacy,
            conditioning_bonus=self.conditioning_bonus())

    def force_comparison(self, enemy_profile=None) -> str:
        stats = (dict(enemy_profile.stats) if enemy_profile is not None
                 else dict(content.BANDIT_STATS))
        return rules.force_comparison(self.hero_stats(), stats)

    # ------------------------------------------------------------------ финал

    def _check_ending(self) -> None:
        # Веха билда больше не обрывает живого героя: сложенный Путь — это не
        # конец жизни, а причина, по которой её можно отпустить самому.
        return

    def path_formed(self) -> bool:
        return self.breakthrough.stage_index >= endings.PATH_STAGE

    def can_release_life(self) -> CommandResult:
        """Отпустить можно только то, что уже держится без тебя."""
        if self.ending:
            return CommandResult(False, "life_over", "Эта жизнь уже кончилась.")
        if not self.path_formed():
            stage = definitions.stages.stage_by_index(endings.PATH_STAGE)
            return CommandResult(
                False, "path_not_formed",
                f"Отпускать нечего: ступень «{stage.name.lower()}» не пройдена.")
        if self.breakthrough.attempt is not None:
            return CommandResult(False, "trial_running",
                                 "Испытание идёт: сначала доведи его.")
        return CommandResult(True, "ok", "Путь останется работать без тебя.")

    def release_life(self) -> CommandResult:
        verdict = self.can_release_life()
        if not verdict.ok:
            return verdict
        self._note("Ты отпустил собранное. Оно продолжит работать без тебя.")
        self._finish(endings.RELEASED)
        return CommandResult(True, "ok", "Отпущено.")

    def _finish(self, reason: str) -> None:
        """Demo ends on the first of three conditions, plus an expired lifespan.

        The third condition exists so that refusing every rumour also ends in a
        result instead of hanging.
        """
        if self.ending:
            return
        self.ending = reason
        self.moving = False
        self.activity = None
        self.crafting.process = None
        self.paused = True
        self.summary = self.build_summary()
        definition = endings.ending(reason)
        self.lives.pending_ending = reason
        self.notice = {
            "kind": "ending",
            "title": definition.title,
            "text": "\n".join(self.summary),
            "choices": [{"id": row["id"],
                         "label": row["name"],
                         "hint": row["fact"]} for row in endings.offers(self)],
        }


    # -------------------------------------------------------- итог и перенос

    def principle_name(self, principle_id: str) -> str:
        row = definitions.principle(principle_id)
        return row.name if row is not None else principle_id

    def recipe_name(self, recipe_id: str) -> str:
        row = crafting.recipe(recipe_id)
        return row.name if row is not None else recipe_id

    def transfer_offers(self) -> list[dict]:
        return endings.offers(self) if self.ending else []

    def choose_transfer(self, transfer_id: str) -> bool:
        """Выбрать ровно один перенос и начать новую жизнь в том же мире."""
        if not self.ending:
            return False
        offered = {row["id"]: row for row in endings.offers(self)}
        chosen = offered.get(transfer_id)
        if chosen is None:
            return False
        self.lives.history.append(endings.LifeRecord(
            index=self.lives.index,
            ending_id=self.ending,
            days=int(self.day),
            stage_index=int(self.breakthrough.stage_index),
            vessel_id=self.build.vessel_id,
            principles=list(self.build.principle_ids),
            transfer_id=transfer_id))
        self._begin_second_life(chosen)
        return True

    def _begin_second_life(self, chosen: dict) -> None:
        """Мир не пересобирается. Меняется только тот, кто по нему идёт.

        День продолжает идти: душа переходит в тело, которое уже живёт, а не
        отматывает уезд назад. Поэтому знакомые стали старше, долг созрел, а
        хозяйство всё это время работало без героя.
        """
        carried = endings.transfer(chosen["id"])
        keep_places = set(self.known_places) if chosen["id"] == "transfer_roads" else set()
        keep_principle = chosen["ref"] if chosen["id"] == "transfer_principle" else ""
        keep_bond = chosen["ref"] if chosen["id"] == "transfer_bond" else ""
        keep_group = chosen["ref"] if chosen["id"] == "transfer_standing" else ""
        keep_recipe = chosen["ref"] if chosen["id"] == "transfer_hands" else ""
        recipe_level = self.crafting.level(keep_recipe) if keep_recipe else 0

        self.lives.index += 1
        self.lives.pending_ending = ""
        self.lives.carried = chosen["id"]
        self.lives.carried_note = chosen["fact"]

        self.ending = ""
        self.summary = []
        self.notice = None
        self.expired = False
        self.paused = True
        self.moving = False
        self.destination = None
        self.route_waypoints = []

        self.age_days = float(endings.SECOND_LIFE_AGE_YEARS * content.DAYS_PER_YEAR)
        self.lifespan_expectation_days = float(
            content.EXPECTED_LIFESPAN_YEARS * content.DAYS_PER_YEAR)
        self.body = 100
        self.supplies = content.STARTING_SUPPLIES
        self.injury_days = 0.0
        self.mount = False
        self.spring_reserve = False
        self.body_tempering = 0
        self.meditation_attempts = 0
        self.flaw_understood = False
        self.body_answer_found = False
        self.x, self.y = self.map_start_position
        self.trail = [(self.x, self.y)]

        self.build = BuildRuntime(flaw_id=content.FLAW_ID)
        self.flaw_offer_order = self._flaw_offer_order()
        self.breakthrough = breakthroughs.BreakthroughState()

        self.activity = None
        self.activity_progress = {}
        self.completed_activities = set()
        self.paid_activities = set()
        self.activity_mastery_xp = {}
        self.activity_completion_counts = {}
        self.activity_milestones_claimed = set()
        self.activity_effects = set()
        self.activity_runs_started = 0
        self.activity_receipts = set()
        self.conditioning_level = 0
        self.journey_experience_days = 0.0
        self.sect_admitted = False

        # Истина мира остаётся: места силы уже исчерпаны или ещё нет, и это
        # не зависит от того, кто по уезду ходит. Знание сбрасывается целиком —
        # новый человек не помнит чужих разговоров и чужих следов.
        self.knowledge = KnowledgeState.create(
            [row.definition_id for row in self.map_opportunities])
        self.known_places = keep_places or {
            row.definition_id for row in self.map_places if row.known_at_start}
        self.seen_waypoints = set()
        self.codex_seen = set()
        if not keep_places:
            self.explored_cells = set()

        # Новый человек никого не знает. Мир помнит своих людей, но они не
        # помнят его: узнаёт только тот, кого он выбрал унести с собой.
        self.relationships = RelationshipLedger()
        for actor in self.actors.actors.values():
            actor.met = False
            actor.meeting_resolved = False
            actor.known_facets = set()
            actor.known_where = ""
            actor.known_agenda = ""
        self.factions = factions.FactionLedger()
        self.crafting = crafting.CraftLedger()
        self.craft_road_days = 0.0
        self.craft_road_quality = 0.0
        self.jobs = jobs.JobLedger()
        self.situations = situations.SituationDirector()

        note = f"Новая жизнь в том же уезде. Перенесено: {carried.name.lower()}."
        if keep_principle:
            self.build.principle_ids = [keep_principle]
            note += f" Принцип «{self.principle_name(keep_principle)}» усвоен заново."
        if keep_bond:
            actor = self.actors.actors.get(keep_bond)
            if actor is not None:
                actor.met = True
                actor.reveal_meeting_facets()
                relation = self.relationships.for_actor(keep_bond)
                relation.remember(
                    "transfer:bond", self.day,
                    "Этот человек смотрит на тебя так, будто уже знает.",
                    2, trust=endings.BOND_TRUST)
                note += f" {actor.definition.name} узнаёт тебя."
        if keep_group:
            self.reveal_faction(keep_group, "trade", "transfer:standing",
                                "Твоё имя здесь уже слышали.")
            self.shift_faction(keep_group, endings.STANDING_KEPT, "transfer",
                               "Имя, оставленное прежней жизнью.")
            row = self.factions.get(keep_group)
            if row is not None:
                note += f" {row.definition.name} помнит имя."
        if keep_recipe:
            self.crafting.learn(keep_recipe)
            level = max(1, int(recipe_level * endings.HANDS_SHARE))
            self.crafting.understanding[keep_recipe] = level
            note += f" Руки помнят «{self.recipe_name(keep_recipe)}»."
        self._note(note)
        self._raise_notice("intro", f"Жизнь {self.lives.index}", note)

    def lives_view(self) -> dict:
        """Что игрок знает о прожитом. Только свои жизни, без чужой истины."""
        release = self.can_release_life()
        return {
            "index": int(self.lives.index),
            "carried": self.lives.carried,
            "carriedNote": self.lives.carried_note,
            "pathFormed": self.path_formed(),
            "canRelease": release.ok,
            "releaseReason": "" if release.ok else release.text,
            "history": [{
                "index": row.index,
                "ending": (endings.ending(row.ending_id).title
                           if endings.ending(row.ending_id) else row.ending_id),
                "won": endings.won(row.ending_id),
                "days": row.days,
                "stage": row.stage_index,
                "transfer": (endings.transfer(row.transfer_id).name
                             if endings.transfer(row.transfer_id) else ""),
            } for row in self.lives.history],
            "offers": self.transfer_offers(),
        }

    def build_summary(self) -> list[str]:
        """Only the personal chain of causes: where he went and what it cost."""
        lines = [
            f"Прожито {int(self.day)} {rules.days_word(int(self.day))}. "
            f"Осталось {rules.format_span(self.remaining_days())}",
        ]
        if self.first_rumor_id:
            rumor = next(row for row in self.map_rumors if row.definition_id == self.first_rumor_id)
            lines.append(f"Первый слух — «{rumor.title}», получен на {self.first_rumor_day}-й день.")
        else:
            lines.append("Сведения о скрытых местах не собраны; поиск шёл без отмеченного района.")

        monastery = self.opportunity_state.get("ruined_monastery")
        if monastery in (DISCOVERED, RESOLVED):
            lines.append(f"Монастырь найден {self.discovery_source.get('ruined_monastery', '')}.")
        else:
            lines.append("Разрушенный монастырь не найден.")

        if self.spring_reserve:
            lines.append("Источник найден и использован до прихода другого искателя.")
        elif "spirit_spring" in self.knowledge.known_world_changes:
            lines.append("Источник исчерпан до прибытия героя.")
        else:
            lines.append("Духовный источник не найден.")

        if self.opportunity_state.get("iron_grove") in (DISCOVERED, RESOLVED):
            lines.append(f"Роща железной коры найдена {self.discovery_source.get('iron_grove', '')}.")

        if self.encounter_resolved:
            choice = next(row for row in content.ENCOUNTER_CHOICES if row["id"] == self.encounter_choice)
            lines.append(f"На северной дороге: {choice['label'].lower()}.")

        if self.meditation_attempts:
            times = self.meditation_attempts
            word = "раз" if times == 1 else ("раза" if times < 5 else "раз")
            tail = "Изъян подтвердился." if times == 1 else "Каждая попытка подтвердила изъян."
            lines.append(f"Обычная медитация завершена {times} {word}. {tail}")
        else:
            lines.append("Обычная медитация не проверена.")

        if self.body_answer_found:
            lines.append("Телесное основание закреплено; пустой даньтянь больше не определяет срок жизни.")
        else:
            lines.append("Рабочий ответ на Пустое море Ци не найден.")

        if self.mount:
            lines.append("Получен мул каменоломни; наземные переходы ускорены.")
        lines.extend(self._path_summary())
        lines.extend(self._people_summary())
        lines.extend(self._work_summary())
        definition = endings.ending(self.ending) if self.ending else None
        if definition is not None:
            lines.append("")
            lines.append(definition.closing)
        return lines

    def _path_summary(self) -> list[str]:
        """Чем герой держал силу и как далеко это довело."""
        lines = [""]
        if not self.build.vessel_id:
            lines.append("Основание так и не выбрано: сила не получила формы, "
                         "в которой её можно удержать.")
        else:
            vessel = definitions.vessel(self.build.vessel_id)
            lines.append(f"Основание — {vessel.name.lower()}.")
        if self.build.principle_ids:
            names = ", ".join(self.principle_name(row).lower()
                              for row in self.build.principle_ids)
            lines.append(f"Принято принципов: {len(self.build.principle_ids)} — {names}.")
        else:
            lines.append("Ни один принцип не принят: правил, по которым "
                         "работает сила, герой себе не поставил.")
        conflicts = self.build.conflicts()
        if conflicts:
            lines.append(f"Противоречий между принципами: {len(conflicts)}. "
                         f"Каждое поднимало известный риск ступени.")
        passed = int(self.breakthrough.stage_index)
        total = len(definitions.stages.PLAYER_STAGES)
        if passed <= 0:
            lines.append(f"Ступеней пройдено: ни одной из {total}.")
        else:
            names = ", ".join(
                definitions.stages.stage_by_index(index).name.lower()
                for index in range(1, passed + 1))
            lines.append(f"Ступеней пройдено: {passed} из {total} — {names}.")
        failures = [row for row in self.breakthrough.history
                    if not row.get("passed", True)]
        if failures:
            lines.append(f"Сорванных испытаний: {len(failures)}. "
                         f"Каждое стоило тела, дней и рубца.")
        if self.build.technique_ids:
            lines.append(f"Изучено техник: {len(self.build.technique_ids)}.")
        return lines

    def _people_summary(self) -> list[str]:
        """Кто помог и кому герой помешал. Только те, кого он действительно знал."""
        lines = [""]
        friends, wary = [], []
        for actor in self.actors.actors.values():
            if not actor.met:
                continue
            relation = self.relationships.known(actor.actor_id)
            trust = relation.trust if relation is not None else 0
            if trust >= endings.BOND_TRUST:
                friends.append(actor.definition.name)
            elif trust < 0:
                wary.append(actor.definition.name)
        if friends:
            lines.append("Помнят добром: " + ", ".join(friends) + ".")
        if wary:
            lines.append("Помнят иначе: " + ", ".join(wary) + ".")
        if not friends and not wary:
            lines.append("Никто в уезде не запомнил его настолько, чтобы это "
                         "что-то меняло.")
        for row in self.factions.all():
            if not row.known:
                continue
            last = row.memories[-1]["text"] if row.memories else ""
            lines.append(f"{row.definition.name}: {row.stance()}."
                         + (f" {last}" if last else ""))
        obligations = self.relationships.obligation_count()
        if obligations:
            lines.append(f"Взятых обязательств: {obligations}.")
        return lines

    def _work_summary(self) -> list[str]:
        """Что он вынул из уезда и что оставил в нём."""
        lines = [""]
        telemetry = self.economy.snapshot()["telemetry"]
        if self.economy_share_units or self.economy_purchases or self.economy_deliveries:
            lines.append(
                f"Из хозяйства взято долей: {self.economy_share_units}; "
                f"куплено мер: {self.economy_purchases}; "
                f"привезено туда, где не хватало: {self.economy_deliveries}.")
            lines.append(f"Голодных циклов у здешних едоков за это время: "
                         f"{telemetry['shortages']}.")
        else:
            lines.append("В здешнее хозяйство он не вмешивался.")
        if self.crafting.finished or self.crafting.spoiled:
            lines.append(
                f"Сделано вещей: {self.crafting.finished}"
                + (f" (с изъяном {self.crafting.flawed})" if self.crafting.flawed else "")
                + f"; сорвано работ: {self.crafting.spoiled}.")
        if self.crafting.known:
            lines.append(f"Ремёсел понято: {len(self.crafting.known)}.")
        return lines

    def telemetry(self) -> dict:
        """One run, flat and comparable between playthroughs."""
        total = max(0.001, self.real_seconds)
        return {
            "seed": self.seed,
            "ending": self.ending,
            "endingLabel": (endings.ending(self.ending).title
                            if endings.ending(self.ending) else ""),
            "lifeIndex": int(self.lives.index),
            "carried": self.lives.carried,
            "gameDays": int(self.day),
            "realSeconds": round(self.real_seconds, 1),
            "remainingDays": int(self.remaining_days()),
            "shareMoving": round(self.real_seconds_moving / total, 3),
            "shareActivity": round(self.real_seconds_activity / total, 3),
            "sharePaused": round(self.real_seconds_paused / total, 3),
            "routesSet": self.routes_set,
            "routesChanged": self.routes_changed,
            "longestQuietDays": int(self.longest_quiet_days),
            "firstRumor": self.first_rumor_id,
            "firstRumorDay": self.first_rumor_day,
            "monasterySource": self.discovery_source.get("ruined_monastery", ""),
            "clueFound": "clue_ribbons" in self.found_clues,
            "encounterChoice": self.encounter_choice,
            "combatResult": self.combat_result,
            "meditationAttempts": self.meditation_attempts,
            "bodyAnswer": self.body_answer_found,
            "springReserve": self.spring_reserve,
            "actorMeetings": self.actor_encounter_count,
            "actorTravelLegs": self.actor_travel_legs,
            "actorCompetitions": self.actor_competitions,
            "actorCompetitionsWon": self.actor_competitions_won,
            "actorDebtsHonored": self.actor_debts_honored,
            "actorDebtsBroken": self.actor_debts_broken,
            "actorDebtsReleased": self.actor_debts_released,
            "actorPursuitEvents": self.actor_pursuit_events,
            **situations.telemetry(self),
            "factionContextsOpened": self.faction_contexts_opened,
            "factionStandingChanges": self.faction_standing_changes,
            "factionSituations": self.faction_situations,
            "factionsKnown": [row["id"] for row in self.factions.known_views()],
            "factionStanding": {row.definition_id: row.standing
                                for row in self.factions.all() if row.known},
            "knownPeople": [row["id"] for row in self.actors.known_views(self.relationships)],
            "obligations": self.relationships.obligation_count(),
            "worldChanges": sorted(self.knowledge.known_world_changes),
            "truthChanges": sorted(key for key, value in self.world_truth.opportunity_status.items()
                                   if value == TRUTH_CLAIMED),
            "discoveredOpportunities": sum(
                state in (DISCOVERED, CHANGED, RESOLVED) for state in self.opportunity_state.values()),
            "resolvedOpportunities": sum(state == RESOLVED for state in self.opportunity_state.values()),
            "mount": self.mount,
            "talks": sorted(self.finished_talks),
            "summary": list(self.summary),
        }

    def _spend_days(self, days: float) -> None:
        """Days skipped by a decision, not lived second by second.

        The quiet counter is reset because it measures real seconds without new
        information, and a detour costs the player one click, not 70 seconds.
        """
        self.day += days
        self.age_days += days
        self.days_since_note = 0.0

    def _injure(self, text: str) -> None:
        self.injury_days = float(content.INJURY_DAYS)
        self.body = max(20, self.body - 25)
        self._note(text + f" Тело слушается хуже {content.INJURY_DAYS} дней.")

    def _raise_notice(self, kind: str, title: str, text: str, choices: list | None = None) -> None:
        """Anything worth a notice is worth stopping time for."""
        self.notice = {"kind": kind, "title": title, "text": text, "choices": choices or []}
        self.paused = True

    def _explore_around(self, x: float, y: float) -> None:
        radius = content.VISION_RADIUS
        span = max(1, int(math.ceil(radius * EXPLORE_GRID)))
        col = int(x * EXPLORE_GRID)
        row = int(y * EXPLORE_GRID)
        for dc in range(-span, span + 1):
            for dr in range(-span, span + 1):
                cell = (col + dc, row + dr)
                if not (0 <= cell[0] < EXPLORE_GRID and 0 <= cell[1] < EXPLORE_GRID):
                    continue
                cx = (cell[0] + 0.5) / EXPLORE_GRID
                cy = (cell[1] + 0.5) / EXPLORE_GRID
                if rules.distance(x, y, cx, cy) <= radius + 0.5 / EXPLORE_GRID:
                    self.explored_cells.add(cell)

    def _note(self, text: str) -> None:
        self.days_since_note = 0.0
        self.personal_log.append((int(self.day), text))
        del self.personal_log[:-LOG_LIMIT]

    # -------------------------------------------------------------------- reads

    def _activity_mastery(self, mastery_id: str):
        return next((row for row in content.ACTIVITY_MASTERIES
                     if row.definition_id == mastery_id), None)

    def activity_mastery_level(self, mastery_id: str) -> int:
        mastery = self._activity_mastery(mastery_id)
        if mastery is None:
            return 0
        experience = self.activity_mastery_xp.get(mastery_id, 0.0)
        return sum(experience >= threshold for threshold in mastery.thresholds)

    def activity_mastery_view(self, mastery_id: str) -> dict:
        mastery = self._activity_mastery(mastery_id)
        if mastery is None:
            return {}
        level = self.activity_mastery_level(mastery_id)
        experience = self.activity_mastery_xp.get(mastery_id, 0.0)
        previous = 0 if level == 0 else mastery.thresholds[level - 1]
        target = (mastery.thresholds[level]
                  if level < len(mastery.thresholds) else mastery.thresholds[-1])
        progress = (1.0 if level >= len(mastery.thresholds) else
                    (experience - previous) / max(1, target - previous))
        return {
            "id": mastery.definition_id,
            "name": mastery.name,
            "summary": mastery.summary,
            "perk": mastery.perk,
            "level": int(level),
            "experience": int(experience),
            "nextAt": int(target),
            "progress": round(max(0.0, min(1.0, progress)), 4),
            "atMax": level >= len(mastery.thresholds),
        }

    def _activity_mastery_factor(self, definition) -> float:
        if not definition.repeatable:
            return 1.0
        count = self.activity_completion_counts.get(definition.definition_id, 0)
        factors = content.ACTIVITY_MASTERY_REPEAT_FACTORS
        return factors[min(count, len(factors) - 1)]

    def _activity_phase_mastery_xp(self, definition) -> int:
        if not definition.mastery_id or not definition.mastery_xp or not definition.milestones:
            return 0
        total = int(round(definition.mastery_xp * self._activity_mastery_factor(definition)))
        return total // (len(definition.milestones) + 1)

    def _activity_final_mastery_xp(self, definition) -> int:
        if not definition.mastery_id or not definition.mastery_xp:
            return 0
        total = int(round(definition.mastery_xp * self._activity_mastery_factor(definition)))
        return total - self._activity_phase_mastery_xp(definition) * len(definition.milestones)

    def _gain_activity_mastery(self, mastery_id: str, amount: int, reason: str) -> None:
        if not mastery_id or amount <= 0:
            return
        before = self.activity_mastery_level(mastery_id)
        self.activity_mastery_xp[mastery_id] = (
            self.activity_mastery_xp.get(mastery_id, 0.0) + amount)
        after = self.activity_mastery_level(mastery_id)
        if after > before:
            mastery = self._activity_mastery(mastery_id)
            self._note(
                f"{mastery.name} · уровень {after}. {reason.capitalize()}. "
                f"{mastery.perk}")

    def activity_supply_reward(self, activity_id: str) -> int:
        sequence = content.ACTIVITY_SUPPLY_REWARD_SEQUENCE.get(activity_id)
        if sequence:
            count = self.activity_completion_counts.get(activity_id, 0)
            reward = sequence[min(count, len(sequence) - 1)]
        else:
            reward = content.ACTIVITY_SUPPLY_REWARD.get(activity_id, 0)
        definition = _activity(activity_id)
        if definition is not None and definition.mastery_id == "riverwork":
            reward = int(round(reward * (
                1.0 + 0.10 * self.activity_mastery_level("riverwork"))))
        owner = factions.faction_for_activity(activity_id)
        if owner is not None and self.faction_standing(owner.definition_id) >= factions.TRUSTED:
            # Своим платят иначе. Это второе решение, в котором участвует
            # отношение: не только доступ, но и смысл здесь работать.
            reward = int(round(reward * (1.0 + factions.TRUSTED_SUPPLY_BONUS)))
        return int(reward)

    def activity_supply_cost(self, activity_id: str) -> int:
        cost = content.ACTIVITY_SUPPLY_COST.get(activity_id, 0)
        definition = _activity(activity_id)
        if cost and definition is not None and definition.place_id == "rivergate_city":
            cost = max(1, cost - 5 * self.activity_mastery_level("city_contacts"))
        owner = factions.faction_for_activity(activity_id)
        if cost and owner is not None and self.faction_standing(owner.definition_id) >= factions.TRUSTED:
            cost = max(1, cost - factions.TRUSTED_COST_DISCOUNT)
        return int(cost)


    # ------------------------------------------------------------- хозяйство

    def _advance_economy(self) -> None:
        """Хозяйство считается целыми днями, а не каждый тик в четверть дня.

        Крупный шаг здесь не оптимизация, а правило: цикл производства длиной
        в десять дней не должен дробиться на сорок неразличимых движений.
        """
        whole = int(self.day)
        if whole <= self.economy_day:
            return
        stream = self.rng.stream(economy.RNG_STREAM)
        for value in range(self.economy_day + 1, whole + 1):
            day = float(value)
            events = self.economy.advance_day(day, rules.season_name(day), stream)
            self._note_economy(events)
        self.economy_day = whole

    def _note_economy(self, events: list) -> None:
        """Герой узнаёт о хозяйстве только там, где стоит сам."""
        here = self.economy_place_id()
        if not here:
            return
        for row in events:
            if row.get("place", "") == here and row["kind"] in ("shortage", "recovered"):
                resource = economy.resource(row["resource"])
                if row["kind"] == "shortage":
                    self._note(f"{resource.shortage_note} {resource.alternative}")
                else:
                    self._note(f"{resource.name}: снова возят как прежде.")
                continue
            producer_id = row.get("producer", "")
            definition = economy.producer(producer_id) if producer_id else None
            if definition is None or definition.place_id != here:
                continue
            if row["kind"] == "idle" and row.get("reason") == "no_input":
                need = economy.resource(definition.needs_id)
                self._note(f"{definition.name} стоит: кончился {need.name.lower()}.")

    def economy_place_id(self) -> str:
        place = self.current_place_view()
        return place.get("id", "") if place else ""

    def worked_at_place(self, place_id: str) -> bool:
        """Ритм пополнения знает тот, кто здесь работал, а не проходил мимо."""
        for definition in content.ACTIVITIES:
            if definition.place_id != place_id:
                continue
            if self.activity_completion_counts.get(definition.definition_id, 0) > 0:
                return True
        return False

    def carried_units(self, resource_id: str) -> int:
        free, _ = self.economy.stock_at("hero", resource_id)
        return free

    def _economy_activity_share(self, activity_id: str, definition) -> dict | None:
        """Доля уходит из настоящего запаса, а не появляется вместе с делом."""
        producer_id = economy.ACTIVITY_SHARE.get(activity_id)
        if producer_id is None:
            return None
        source = economy.producer(producer_id)
        row = economy.resource(source.resource_id)
        want = economy.HAND_SHARE_UNITS
        if source.owner_id and self.faction_standing(source.owner_id) >= factions.TRUSTED:
            want += economy.TRUSTED_EXTRA_UNIT
        units, quality = self.economy.take_free(
            source.resource_id, source.place_id, want, "hero", self.day,
            f"доля за «{definition.name.lower()}»")
        if not units:
            return {"units": 0, "supplies": 0,
                    "note": (f"{source.name}: делить нечего. {row.shortage_note} "
                             f"{row.alternative}")}
        supplies = max(1, int(round(units * row.supplies_per_unit * (0.8 + 0.4 * quality))))
        self.economy_shares += 1
        self.economy_share_units += units
        unit_word = row.unit if units == 1 else row.unit + "и"
        return {"units": units, "supplies": supplies,
                "note": (f"{source.name} отдали долю: {units} {unit_word} "
                         f"({row.name.lower()}). Припасов: {supplies}.")}

    def _economy_market_rows(self, place_id: str) -> list:
        return [economy.resource(row) for row in economy.MARKET_PLACES.get(place_id, ())]

    def economy_owner_name(self, definition) -> str:
        if not definition.owner_id:
            return definition.owner_name
        row = self.factions.get(definition.owner_id)
        if row is None or not row.known:
            return "здешние хозяева"
        return row.definition.name

    def _economy_source_for(self, place_id: str, resource_id: str):
        """Чей это запас здесь: местный производитель или тот, кто привёз."""
        for definition in economy.producers_at(place_id):
            if definition.resource_id == resource_id:
                return definition
        for route in economy.routes_into(place_id):
            if route.resource_id != resource_id:
                continue
            for definition in economy.producers_at(route.from_place_id):
                if definition.resource_id == resource_id:
                    return definition
        return None

    def economy_quote(self, place_id: str, resource_id: str) -> dict:
        source = self._economy_source_for(place_id, resource_id)
        if source is None:
            return {}
        standing = self.faction_standing(source.owner_id) if source.owner_id else 0
        row = economy.quote(self.economy, source, place_id, standing)
        row["producerId"] = source.definition_id
        return row

    # -------------------------------------------------------------------- лавка

    def shop_view(self) -> dict:
        """Полки лавки этого места. Строка про товар и цена, без сводок."""
        here = self.economy_place_id()
        shop = shops.shop_at(here) if here else None
        if shop is None:
            return {}
        rows = []
        for good in shop.goods:
            bought = good.definition_id in self.bought_goods
            rows.append({
                "id": good.definition_id,
                "shelf": good.shelf,
                "name": good.name,
                "line": good.line,
                "price": int(good.price),
                "bought": bool(good.once and bought),
                "afford": bool(self.supplies >= good.price),
            })
        return {
            "placeId": here,
            "name": shop.name,
            "line": shop.line,
            "shelves": shops.shelves(shop),
            "goods": rows,
            "supplies": int(self.supplies),
        }

    def buy_good(self, good_id: str) -> CommandResult:
        """Купить с полки. Платят припасами: другой валюты здесь нет."""
        here = self.economy_place_id()
        shop = shops.shop_at(here) if here else None
        good = shops.good(good_id)
        if good is None or shop is None or good not in shop.goods:
            return CommandResult(False, "shop_not_sold", "Здесь этим не торгуют.")
        if good.once and good_id in self.bought_goods:
            return CommandResult(False, "shop_already_bought",
                                 "Такое покупают один раз.")
        if self.supplies < good.price:
            return CommandResult(False, "shop_no_supplies",
                                 f"Просят {good.price} припасов, есть {int(self.supplies)}.")
        if good.kind == shops.KIND_RECIPE and self.crafting.knows(good.payload):
            return CommandResult(False, "shop_already_known", "Это ты уже умеешь.")
        if good.kind == shops.KIND_RESOURCE:
            if self.carried_units(good.payload) + good.amount > economy.CARRY_CAP:
                return CommandResult(False, "shop_carry_full",
                                     "Больше в руках не унести.")
            taken, _ = self.economy.take_free(good.payload, here, good.amount,
                                              "hero", self.day,
                                              f"куплено: {good.name.lower()}")
            if taken < good.amount:
                row = economy.resource(good.payload)
                return CommandResult(False, "shop_out_of_stock",
                                     f"{row.shortage_note} {row.alternative}")

        self.supplies -= good.price
        self.bought_goods.add(good_id)
        if good.kind == shops.KIND_PACK:
            self.pack_bonus += int(good.amount)
            self._note(f"{good.name}: теперь можно нести на {good.amount} "
                       f"припасов больше.")
        elif good.kind == shops.KIND_RECIPE:
            recipe = crafting.recipe(good.payload)
            self.crafting.learn(good.payload)
            self._note(f"Записи разобраны. Понятно, как делается "
                       f"«{recipe.name.lower()}».")
        else:
            self._note(f"Куплено: {good.name.lower()}.")
        return CommandResult(True, "ok", good.name)

    def buy_resource(self, resource_id: str, units: int = 1) -> CommandResult:
        """Купить меру запаса. Платят припасами: другой валюты здесь нет."""
        here = self.economy_place_id()
        if not here:
            return CommandResult(False, "economy_not_here",
                                 "Торговать можно только в самом месте.")
        if resource_id not in economy.MARKET_PLACES.get(here, ()):
            return CommandResult(False, "economy_not_sold",
                                 "Здесь этим не торгуют.")
        source = self._economy_source_for(here, resource_id)
        if source is None:
            return CommandResult(False, "economy_no_source",
                                 "У этого товара здесь нет хозяина.")
        row = economy.resource(resource_id)
        if source.owner_id and self.faction_standing(source.owner_id) <= factions.HOSTILE:
            holder = self.factions.get(source.owner_id)
            name = holder.definition.name if holder is not None else source.owner_name
            return CommandResult(False, "economy_refused",
                                 f"{name}: тебе здесь не продадут.")
        units = max(1, int(units))
        free, _ = self.economy.stock_at(here, resource_id)
        if free < units:
            return CommandResult(False, "economy_out_of_stock",
                                 f"{row.shortage_note} {row.alternative}")
        if self.carried_units(resource_id) + units > economy.CARRY_CAP:
            return CommandResult(False, "economy_carry_full",
                                 f"Больше {economy.CARRY_CAP} на себе не унести.")
        quote = self.economy_quote(here, resource_id)
        price = int(quote["price"]) * units
        if self.supplies < price:
            return CommandResult(False, "economy_no_supplies",
                                 f"Просят {price} припасов, есть {int(self.supplies)}.")
        taken, quality = self.economy.take_free(resource_id, here, units, "hero",
                                                self.day, "куплено героем", sink="")
        if not taken:
            return CommandResult(False, "economy_out_of_stock",
                                 f"{row.shortage_note} {row.alternative}")
        self.supplies -= price
        self.economy.carry(resource_id, taken, quality, here, source.definition_id, self.day)
        self.economy_purchases += taken
        self._note(f"Куплено: {taken} × {row.name.lower()} за {price} припасов.")
        return CommandResult(True, "ok",
                             f"{row.name}: {taken}. Отдано припасов: {price}.")

    def deliver_resource(self, resource_id: str) -> CommandResult:
        """Отдать привезённое туда, где оно нужно. Это и есть участие в маршруте."""
        here = self.economy_place_id()
        if not here:
            return CommandResult(False, "economy_not_here",
                                 "Отдавать некому: рядом нет места.")
        carried = self.carried_units(resource_id)
        if carried <= 0:
            return CommandResult(False, "economy_nothing_carried",
                                 "Этого у тебя с собой нет.")
        target = None
        for definition in economy.producers_at(here):
            if definition.needs_id == resource_id:
                target = definition
                break
        if target is None:
            return CommandResult(False, "economy_not_needed",
                                 "Здесь это не нужно: возить незачем.")
        was_idle = self.economy.stock_at(here, resource_id)[0] < target.needs_per_cycle
        row = economy.resource(resource_id)
        moved = self.economy.hand_over(resource_id, carried, here, target, self.day)
        if not moved:
            return CommandResult(False, "economy_nothing_carried",
                                 "Этого у тебя с собой нет.")
        self.economy_deliveries += moved
        self._note(f"{target.name}: отдано {moved} × {row.name.lower()}.")
        if was_idle and target.owner_id:
            self.shift_faction(
                target.owner_id, 1, f"supply:{target.definition_id}",
                f"Ты привёз то, без чего {target.name.lower()} стоял.")
        return CommandResult(True, "ok", f"Отдано: {moved}.")

    def standing_order_offer(self) -> dict:
        """Можно ли отдать доказанную работу на сторону — и почему нет."""
        producer_id = ""
        activity_id = ""
        for key, value in economy.ACTIVITY_SHARE.items():
            activity_id, producer_id = key, value
            break
        definition = economy.producer(producer_id)
        activity = _activity(activity_id)
        done = self.activity_completion_counts.get(activity_id, 0)
        offer = {
            "producerId": producer_id,
            "producerName": definition.name,
            "placeId": definition.place_id,
            "activityName": activity.name if activity is not None else "",
            "unitsPerCycle": economy.STANDING_ORDER_UNITS,
            "cycleDays": definition.cycle_days,
            "cap": economy.STANDING_ORDER_CAP,
            "available": False,
            "reason": "",
        }
        if self.economy.order is not None:
            offer["reason"] = "Один подряд за раз: сначала откажись от прежнего."
            return offer
        if self.breakthrough.stage_index < economy.STANDING_ORDER_STAGE:
            stage = definitions.stages.stage_by_index(economy.STANDING_ORDER_STAGE)
            offer["reason"] = (f"За тебя не станут работать, пока ты сам не прошёл "
                               f"ступень «{stage.name.lower()}».")
            return offer
        if done < economy.STANDING_ORDER_PROOF:
            offer["reason"] = (f"Сначала докажи руками: {done} из "
                               f"{economy.STANDING_ORDER_PROOF} раз.")
            return offer
        if definition.owner_id and self.faction_standing(definition.owner_id) <= factions.HOSTILE:
            offer["reason"] = "С тобой не станут договариваться."
            return offer
        offer["available"] = True
        return offer

    def place_standing_order(self, producer_id: str = "") -> CommandResult:
        offer = self.standing_order_offer()
        if producer_id and producer_id != offer["producerId"]:
            return CommandResult(False, "economy_no_order",
                                 "Такой подряд здесь не берут.")
        if not offer["available"]:
            return CommandResult(False, "economy_order_refused", offer["reason"])
        definition = economy.producer(offer["producerId"])
        self.economy.order = economy.StandingOrder(
            producer_id=definition.definition_id,
            units_per_cycle=economy.STANDING_ORDER_UNITS,
            placed_day=self.day, last_cycle_day=self.day)
        if definition.owner_id:
            self.reveal_faction(
                definition.owner_id, "interest",
                factions.cause_id("order", definition.owner_id, definition.definition_id),
                "Договор о доле — тоже способ узнать, чем они живут.")
        self._note(f"{definition.name}: договорено откладывать долю без тебя.")
        return CommandResult(True, "ok",
                             f"{definition.name} будет откладывать "
                             f"{economy.STANDING_ORDER_UNITS} за цикл.")

    def collect_standing_order(self) -> CommandResult:
        order = self.economy.order
        if order is None:
            return CommandResult(False, "economy_no_order", "Подряда нет.")
        definition = economy.producer(order.producer_id)
        if self.economy_place_id() != definition.place_id:
            return CommandResult(False, "economy_not_here",
                                 f"Отложенное лежит здесь: {definition.name.lower()}.")
        if order.accrued <= 0:
            return CommandResult(False, "economy_order_empty",
                                 "Отложить пока было нечего.")
        units = self.economy.claim(order.reservation_id, "hero", self.day)
        order.accrued = max(0, order.accrued - units)
        row = economy.resource(definition.resource_id)
        supplies = max(1, units * row.supplies_per_unit)
        self.supplies = min(self.supply_cap(), self.supplies + supplies)
        self.economy_order_units += units
        self._note(f"{definition.name}: забрано отложенное — {units}. "
                   f"Припасов: {supplies}.")
        return CommandResult(True, "ok", f"Забрано: {units}.")

    def cancel_standing_order(self) -> CommandResult:
        order = self.economy.order
        if order is None:
            return CommandResult(False, "economy_no_order", "Подряда нет.")
        self.economy.release(order.reservation_id)
        self.economy.order = None
        self._note("Договор о доле расторгнут.")
        return CommandResult(True, "ok", "Подряд отменён.")

    def economy_view(self) -> dict:
        """Карточка хозяйства одного места. Глобальной таблицы рынка нет.

        Показывается только то, что герой может увидеть отсюда: чужие сараи в
        другом конце уезда в проекцию не попадают.
        """
        here = self.economy_place_id()
        if not here or here not in self.known_places:
            return {}
        knows_rhythm = self.worked_at_place(here)
        rows = []
        seen = []
        for definition in economy.producers_at(here):
            seen.append(definition)
        for route in economy.routes_into(here):
            source = self._economy_source_for(here, route.resource_id)
            if source is not None and source not in seen:
                seen.append(source)
        for definition in seen:
            resource = economy.resource(definition.resource_id)
            free, reserved = self.economy.stock_at(here, definition.resource_id)
            quote = self.economy_quote(here, definition.resource_id)
            local = definition.place_id == here
            due = self.economy.next_production.get(definition.definition_id, 0.0)
            standing = (self.faction_standing(definition.owner_id)
                        if definition.owner_id else 0)
            refused = bool(definition.owner_id) and standing <= factions.HOSTILE
            rows.append({
                "resourceId": definition.resource_id,
                "name": resource.name,
                "unit": resource.unit,
                "unitAcc": resource.unit_acc,
                "freeLabel": f"{int(free)} {economy.unit_word(resource, int(free))}",
                "reservedLabel": f"{int(reserved)} {economy.unit_word(resource, int(reserved))}",
                "summary": resource.summary,
                "source": definition.name if local else
                          f"{definition.name} · привозят из другого места",
                "owner": self.economy_owner_name(definition),
                "free": int(free),
                "reserved": int(reserved),
                "carried": self.carried_units(definition.resource_id),
                "restockDay": int(due) if (local and knows_rhythm) else -1,
                "restockIn": (max(0, int(due - self.day)) if (local and knows_rhythm) else -1),
                "price": int(quote.get("price", resource.base_value)),
                "basePrice": resource.base_value,
                "priceReasons": quote.get("reasons", []),
                "shortage": free <= 0,
                "shortageNote": resource.shortage_note if free <= 0 else "",
                "alternative": resource.alternative,
                "forSale": definition.resource_id in economy.MARKET_PLACES.get(here, ()),
                "refused": refused,
                "needsHere": any(row.needs_id == definition.resource_id
                                 for row in economy.producers_at(here)),
            })
        order = self.economy.order
        order_view = {}
        if order is not None:
            source = economy.producer(order.producer_id)
            order_view = {
                "producerId": order.producer_id,
                "producerName": source.name,
                "placeId": source.place_id,
                "here": source.place_id == here,
                "accrued": int(order.accrued),
                "cap": economy.STANDING_ORDER_CAP,
                "unitsPerCycle": int(order.units_per_cycle),
                "cycleDays": source.cycle_days,
            }
        return {
            "placeId": here,
            "placeName": (self.current_place_view() or {}).get("name", ""),
            "knowsRhythm": bool(knows_rhythm),
            "rows": rows,
            "order": order_view,
            "orderOffer": self.standing_order_offer(),
            "supplies": int(self.supplies),
        }


    # --------------------------------------------------------------- ремесло

    def craft_place_id(self) -> str:
        return self.economy_place_id()

    def craft_specialist(self, definition) -> dict:
        """Мастер существует не всегда: люди приходят в мир по своим причинам."""
        if not definition.specialist_id:
            return {}
        actor = self.actors.actors.get(definition.specialist_id)
        if actor is None or not actor.met:
            return {}
        relation = self.relationships.known(definition.specialist_id)
        trust = int(relation.trust) if relation is not None else 0
        here = actor.current_place_id == self.craft_place_id()
        return {
            "id": definition.specialist_id,
            "name": definition.specialist_name,
            "note": definition.specialist_note,
            "trust": trust,
            "here": bool(here),
            "willing": trust >= crafting.COMMISSION_TRUST,
            "need": crafting.COMMISSION_TRUST,
            "fee": crafting.COMMISSION_FEE,
        }

    def craft_forms(self, definition) -> list[dict]:
        """Какие формы работы открыты и почему остальные — нет."""
        clean = self.crafting.clean(definition.definition_id)
        stage_index = self.breakthrough.stage_index
        specialist = self.craft_specialist(definition)
        rows = [{"id": crafting.FORM_HAND, "name": "Своими руками",
                 "available": True, "reason": "",
                 "note": "Понимание растёт только так."}]
        if definition.specialist_id:
            rows.append({
                "id": crafting.FORM_COMMISSION, "name": "Заказать мастеру",
                "available": bool(specialist and specialist["willing"]
                                  and specialist["here"]),
                "reason": ("" if specialist and specialist["willing"] and specialist["here"]
                           else ("Мастера здесь нет." if not (specialist and specialist["here"])
                                 else "Мастер вас недостаточно знает.")),
                "note": f"Плата {crafting.COMMISSION_FEE} припасов. Вещь будет, "
                        f"понимания не будет.",
            })
        remote_ok = crafting.remote_ready(stage_index, clean)
        rows.append({
            "id": crafting.FORM_REMOTE, "name": "Оставить заказ и уйти",
            "available": bool(remote_ok and specialist and specialist["willing"]
                              and specialist["here"]),
            "reason": ("" if remote_ok else
                       f"Нужна ступень {crafting.REMOTE_STAGE} и "
                       f"{crafting.REMOTE_PROOF} чистых работы своими руками "
                       f"(есть {clean})."),
            "note": "Работа идёт без тебя: заберёшь, когда вернёшься.",
        })
        batch_ok = crafting.batch_ready(stage_index, clean)
        rows.append({
            "id": crafting.FORM_BATCH, "name": f"Партия из {crafting.BATCH_UNITS}",
            "available": bool(batch_ok),
            "reason": ("" if batch_ok else
                       f"Нужна ступень {crafting.BATCH_STAGE} и "
                       f"{crafting.BATCH_PROOF} чистых работы (есть {clean})."),
            "note": f"Сырья втрое, дней — в {crafting.BATCH_DAY_FACTOR} раза, "
                    f"а не втрое.",
        })
        return rows

    def _craft_sourcing(self, definition, substitutes: tuple[str, ...],
                        units: int) -> dict:
        """Откуда возьмётся сырьё и во что это обойдётся. Считается заранее."""
        here = self.craft_place_id()
        rows = []
        cost = 0
        blocked = ""
        for ingredient in definition.inputs:
            if ingredient.resource_id in substitutes:
                rows.append({
                    "resourceId": ingredient.resource_id,
                    "name": ingredient.substitute_name,
                    "role": ingredient.role,
                    "need": 0, "carried": 0, "buy": 0, "price": 0,
                    "substituted": True,
                    "owner": "подручное",
                    "note": ingredient.substitute_note,
                })
                continue
            need = ingredient.units * max(1, units)
            resource = economy.resource(ingredient.resource_id)
            carried = self.carried_units(ingredient.resource_id)
            from_carry = min(carried, need)
            to_buy = need - from_carry
            price = 0
            owner = "с собой" if from_carry else ""
            if to_buy:
                source = self._economy_source_for(here, ingredient.resource_id)
                sold_here = ingredient.resource_id in economy.MARKET_PLACES.get(here, ())
                free = self.economy.stock_at(here, ingredient.resource_id)[0] if source else 0
                if source is None or not sold_here or free < to_buy:
                    owner = "здесь не продают"
                    blocked = blocked or (
                        f"{resource.name}: не хватает {to_buy}. Здесь этого не купить — "
                        f"придётся привезти с собой.")
                else:
                    quote = self.economy_quote(here, ingredient.resource_id)
                    price = int(quote["price"]) * to_buy
                    cost += price
                    owner = self.economy_owner_name(source)
            rows.append({
                "resourceId": ingredient.resource_id,
                "name": resource.name,
                "role": ingredient.role,
                "need": need, "carried": from_carry, "buy": to_buy, "price": price,
                "substituted": False,
                "owner": owner,
                "note": "",
            })
        return {"rows": rows, "cost": cost, "blocked": blocked}

    def craft_plan(self, recipe_id: str, mode: str = crafting.MODE_STANDARD,
                   substitutes: tuple[str, ...] = (),
                   form: str = crafting.FORM_HAND) -> dict:
        """Досье до подтверждения: цена, срок, риск, мастер, замена, правило."""
        definition = crafting.recipe(recipe_id)
        if definition is None:
            return {}
        substitutes = tuple(row for row in substitutes
                            if any(item.resource_id == row and item.can_substitute
                                   for item in definition.inputs))
        units = crafting.BATCH_UNITS if form == crafting.FORM_BATCH else 1
        sourcing = self._craft_sourcing(definition, substitutes, units)
        specialist = self.craft_specialist(definition)
        commissioned = form in (crafting.FORM_COMMISSION, crafting.FORM_REMOTE)
        understanding = 0 if commissioned else self.crafting.level(recipe_id)
        at_station = self.craft_place_id() == definition.place_id
        input_quality = self._craft_input_quality(definition, substitutes)
        control = crafting.control_of(
            definition, understanding=understanding, at_station=at_station,
            specialist=bool(commissioned and specialist),
            input_quality=input_quality)
        complexity = crafting.complexity_of(definition, mode, list(substitutes))
        margin = control - complexity
        days = definition.days * (crafting.BATCH_DAY_FACTOR if units > 1 else 1.0)
        for resource_id in substitutes:
            row = next(item for item in definition.inputs
                       if item.resource_id == resource_id)
            days += row.substitute_days
        fee = crafting.COMMISSION_FEE if commissioned else 0
        return {
            "recipeId": recipe_id,
            "name": definition.name,
            "line": definition.line,
            "station": definition.station,
            "placeId": definition.place_id,
            "atStation": at_station,
            "known": self.crafting.knows(recipe_id),
            "knowledgeSource": definition.knowledge_source,
            "understanding": self.crafting.level(recipe_id),
            "understandingCap": crafting.UNDERSTANDING_CAP,
            "cleanDone": self.crafting.clean(recipe_id),
            "inputs": sourcing["rows"],
            "cost": sourcing["cost"] + fee,
            "materials": sourcing["cost"],
            "fee": fee,
            "blocked": sourcing["blocked"],
            "substitutes": [{
                "resourceId": row.resource_id,
                "name": row.substitute_name,
                "note": row.substitute_note,
                "days": row.substitute_days,
                "chosen": row.resource_id in substitutes,
            } for row in definition.inputs if row.can_substitute],
            "mode": mode,
            "modes": [{"id": row, "name": crafting.MODE_NAME[row],
                       "line": crafting.MODE_LINE[row],
                       "ceiling": crafting.MODE_CEILING[row]} for row in crafting.MODES],
            "form": form,
            "forms": self.craft_forms(definition),
            "units": units,
            "days": int(round(days)),
            "risk": crafting.risk_view(margin, mode),
            "riskCauses": self._craft_risk_causes(definition, mode, substitutes,
                                                  at_station, commissioned, specialist),
            "specialist": specialist,
            "result": definition.item_name,
            "resultNote": definition.effect_note,
            "resultOwner": "герой",
            "flawName": definition.flaw_name,
            "flawNote": definition.flaw_note,
            "combatContract": definition.combat_contract,
            "inputQuality": round(input_quality, 3),
        }

    def _craft_input_quality(self, definition, substitutes) -> float:
        here = self.craft_place_id()
        total = 0.0
        count = 0
        for ingredient in definition.inputs:
            if ingredient.resource_id in substitutes:
                continue
            quality = self.economy.average_quality(ingredient.resource_id, "hero")
            if not quality:
                quality = self.economy.average_quality(ingredient.resource_id, here)
            total += quality or 0.5
            count += 1
        return total / count if count else 0.5

    def _craft_risk_causes(self, definition, mode, substitutes,
                           at_station, commissioned, specialist) -> list[dict]:
        rows = [{"key": "recipe", "text": f"Сложность рецепта",
                 "delta": int(round(definition.base_difficulty * 100))}]
        if crafting.MODE_COMPLEXITY.get(mode):
            rows.append({"key": "mode",
                         "text": f"Цель качества: {crafting.MODE_NAME[mode]}",
                         "delta": int(round(crafting.MODE_COMPLEXITY[mode] * 100))})
        for resource_id in substitutes:
            row = next(item for item in definition.inputs
                       if item.resource_id == resource_id)
            rows.append({"key": "substitute", "text": f"Замена: {row.substitute_name}",
                         "delta": int(round(row.substitute_complexity * 100))})
        if at_station:
            rows.append({"key": "station", "text": f"Станция: {definition.station}",
                         "delta": -int(round(crafting.STATION_CONTROL * 100))})
        else:
            rows.append({"key": "no_station", "text": "Не на своей станции",
                         "delta": 0})
        level = self.crafting.level(definition.definition_id)
        if level and not commissioned:
            rows.append({"key": "hands", "text": f"Руки помнят: {level}",
                         "delta": -int(round(crafting.UNDERSTANDING_STEP * level * 100))})
        if commissioned and specialist:
            rows.append({"key": "specialist", "text": f"Работает {specialist['name']}",
                         "delta": -int(round(crafting.SPECIALIST_CONTROL * 100))})
        return rows

    def begin_craft(self, recipe_id: str, mode: str = crafting.MODE_STANDARD,
                    substitutes: tuple[str, ...] = (),
                    form: str = crafting.FORM_HAND) -> CommandResult:
        if self.expired or self.ending or self.blocked_by_event():
            return CommandResult(False, "craft_busy", "Сейчас не до работы.")
        definition = crafting.recipe(recipe_id)
        if definition is None:
            return CommandResult(False, "craft_unknown_recipe", "Такого рецепта нет.")
        if not self.crafting.knows(recipe_id):
            return CommandResult(False, "craft_not_learned",
                                 f"Рецепт неизвестен. {definition.knowledge_source}")
        if self.crafting.process is not None:
            return CommandResult(False, "craft_in_progress",
                                 "Одна работа за раз: доведи начатое или брось.")
        if not definition.portable and self.craft_place_id() != definition.place_id:
            return CommandResult(False, "craft_wrong_place",
                                 f"Это делают на месте: {definition.station.lower()}.")
        if mode not in crafting.MODES:
            return CommandResult(False, "craft_unknown_mode", "Такого режима нет.")
        plan = self.craft_plan(recipe_id, mode, substitutes, form)
        chosen = next((row for row in plan["forms"] if row["id"] == form), None)
        if chosen is None or not chosen["available"]:
            return CommandResult(False, "craft_form_locked",
                                 chosen["reason"] if chosen else "Так работать нельзя.")
        if plan["blocked"]:
            return CommandResult(False, "craft_no_inputs", plan["blocked"])
        if self.supplies < plan["cost"]:
            return CommandResult(False, "craft_no_supplies",
                                 f"Просят {plan['cost']} припасов, есть {int(self.supplies)}.")

        substitutes = tuple(row["resourceId"] for row in plan["substitutes"]
                            if row["chosen"])
        reservation = crafting.cause_id("inputs", recipe_id)
        origin: list[dict] = []
        reserved: list[dict] = []
        here = definition.place_id
        for row in plan["inputs"]:
            if row["substituted"] or row["need"] <= 0:
                continue
            if row["buy"]:
                bought, quality = self.economy.take_free(
                    row["resourceId"], here, row["buy"], "hero", self.day,
                    f"куплено на {definition.station.lower()}", sink="")
                self.economy.carry(row["resourceId"], bought, quality, here,
                                   self._economy_source_for(here, row["resourceId"]).definition_id,
                                   self.day)
            taken = self.economy.reserve(row["resourceId"], "hero", row["need"], reservation)
            if taken < row["need"]:
                self.economy.release(reservation)
                return CommandResult(False, "craft_no_inputs",
                                     f"{row['name']}: не хватило сырья.")
            reserved.append({"resourceId": row["resourceId"], "units": taken})
            for lot in self.economy.lots_of(row["resourceId"], "hero"):
                held = int(lot.reservations.get(reservation, 0))
                if held:
                    origin.append({"lotId": lot.lot_id, "units": held,
                                   "quality": round(lot.quality, 3),
                                   "producer": lot.producer_id})

        self.supplies -= plan["cost"]
        commissioned = form in (crafting.FORM_COMMISSION, crafting.FORM_REMOTE)
        roll = self.rng.stream(crafting.RNG_STREAM).random()
        control = crafting.control_of(
            definition,
            understanding=0 if commissioned else self.crafting.level(recipe_id),
            at_station=self.craft_place_id() == definition.place_id,
            specialist=bool(commissioned and plan["specialist"]),
            input_quality=plan["inputQuality"])
        margin = control - crafting.complexity_of(definition, mode, list(substitutes))
        maker = (plan["specialist"].get("name", "") if commissioned else "герой")
        self.crafting.process = crafting.CraftProcess(
            recipe_id=recipe_id, mode=mode, form=form,
            days_needed=float(plan["days"]), units=int(plan["units"]),
            substituted=list(substitutes), reservation_id=reservation,
            reserved=reserved, origin=origin, roll=roll, margin=margin,
            maker=maker or "мастер", station_place_id=definition.place_id,
            paid_supplies=int(plan["cost"]))
        self.crafting.started += 1
        if commissioned:
            self.crafting.commissions += 1
        if form == crafting.FORM_BATCH:
            self.crafting.batches += 1
        if commissioned and definition.specialist_id:
            relation = self.relationships.for_actor(definition.specialist_id)
            relation.remember(
                crafting.cause_id("commission", recipe_id), self.day,
                f"Ты доверил ей работу: {definition.name.lower()}.", 1, trust=1)
        self.stop_travel()
        self._note(f"Начата работа: {definition.name.lower()} "
                   f"({crafting.MODE_NAME[mode]}). Срок: {plan['days']} дн.")
        return CommandResult(True, "ok",
                             f"{definition.name}: работа начата. "
                             f"Отдано припасов: {plan['cost']}.")

    def _advance_crafting(self, days: float) -> None:
        process = self.crafting.process
        if process is None:
            return
        if process.personal and self.craft_place_id() != process.station_place_id:
            # Личная работа не идёт без рук. Уход со станции — это прерывание,
            # а не пауза: иначе можно было бы «делать» вещь, гуляя по уезду.
            self._interrupt_craft("Работа брошена: ты ушёл со станции.")
            return
        process.days_done += days
        if process.days_done >= process.days_needed:
            self._finish_craft()

    def _release_inputs(self, process, share: float) -> int:
        """Вернуть часть сырья и списать остальное. Возврат объявлен заранее."""
        held = self.economy.reserved_quantity(process.reservation_id)
        back = int(held * share)
        spoiled = held - back
        if spoiled:
            self.economy.claim(process.reservation_id, "spoiled", self.day,
                               spoiled, sink="spoiled")
        self.economy.release(process.reservation_id)
        return back

    def _interrupt_craft(self, note: str) -> None:
        process = self.crafting.process
        if process is None:
            return
        definition = crafting.recipe(process.recipe_id)
        back = self._release_inputs(process, crafting.INTERRUPT_RETURN)
        self.crafting.process = None
        self.crafting.interruptions += 1
        self._note(f"{note} Сырья вернулось: {back}.")
        self._raise_notice("opportunity", definition.name, note)

    def interrupt_craft(self) -> CommandResult:
        if self.crafting.process is None:
            return CommandResult(False, "craft_no_process", "Ничего не начато.")
        self._interrupt_craft("Работа брошена.")
        return CommandResult(True, "ok", "Работа брошена.")

    def _finish_craft(self) -> None:
        process = self.crafting.process
        definition = crafting.recipe(process.recipe_id)
        band = crafting.band_of(process.margin, process.roll)
        self.crafting.process = None
        if band in (crafting.CLEAN, crafting.FLAWED, crafting.LOST):
            self.economy.claim(process.reservation_id, "craft", self.day,
                               sink="craft")
        else:
            self._release_inputs(process, crafting.INTERRUPT_RETURN)

        if band == crafting.SPOILED:
            self.crafting.spoiled += 1
            self._note(f"{definition.name}: не вышло. Часть сырья цела.")
            self._raise_notice("opportunity", definition.name,
                               f"{definition.name}: работа сорвалась, часть сырья цела.")
            return
        if band == crafting.LOST:
            self.crafting.spoiled += 1
            self._note(f"{definition.name}: пропало всё, что было положено.")
            self._raise_notice("opportunity", definition.name,
                               f"{definition.name}: сырьё ушло впустую.")
            return

        flawed = band == crafting.FLAWED
        quality = crafting.quality_of(process.margin, process.mode, process.roll)
        for _ in range(max(1, process.units)):
            self.crafting.add_item(definition, quality, flawed, self.day,
                                   process.maker, process.origin)
        self.crafting.finished += process.units
        if flawed:
            self.crafting.flawed += process.units
        if process.personal:
            # Понимание даёт работа руками. Заказ даёт вещь и ничего больше.
            level = self.crafting.level(process.recipe_id)
            if level < crafting.UNDERSTANDING_CAP:
                self.crafting.understanding[process.recipe_id] = level + 1
        if not flawed:
            self.crafting.clean_counts[process.recipe_id] = (
                self.crafting.clean(process.recipe_id) + 1)
        text = (f"{definition.item_name}: готово"
                + (f" · {definition.flaw_name}" if flawed else "")
                + f" · качество {int(round(quality * 100))}%")
        self._note(text)
        self._raise_notice("opportunity", definition.item_name,
                           f"{text}. {definition.effect_note}")

    def use_crafted(self, item_id: str) -> CommandResult:
        definition = crafting.recipe_for_item(item_id)
        if definition is None:
            return CommandResult(False, "craft_unknown_item", "Такой вещи нет.")
        if item_id == "mecu.item.stone_seat":
            return CommandResult(False, "craft_item_is_aid",
                                 "Помост не тратится в руках: его ставят под испытание.")
        item = self.crafting.take_item(item_id)
        if item is None:
            return CommandResult(False, "craft_no_item",
                                 f"{definition.item_name}: у тебя такого нет.")
        factor = item.quality * (crafting.FLAW_FACTOR if item.flawed else 1.0)
        if item_id == "mecu.item.reed_salve":
            healed = crafting.SALVE_INJURY_DAYS * factor
            before = self.injury_days
            self.injury_days = max(0.0, self.injury_days - healed)
            self.body = min(100, self.body + int(round(crafting.SALVE_BODY * factor)))
            self._note(f"{definition.item_name}: рана закрывается. "
                       f"Дней раны {int(before)} → {int(self.injury_days)}.")
            return CommandResult(True, "ok", "Притирка использована.")
        if item_id == "mecu.item.road_cordage":
            self.craft_road_days = crafting.CORDAGE_DAYS * (
                crafting.FLAW_FACTOR if item.flawed else 1.0)
            self.craft_road_quality = item.quality
            self._note(f"{definition.item_name}: снасть собрана. "
                       f"Дорога легче {int(self.craft_road_days)} дн.")
            return CommandResult(True, "ok", "Снасть в деле.")
        return CommandResult(False, "craft_no_effect", "Пока ни на что не влияет.")

    def craft_road_factor(self) -> float:
        return self.craft_road_quality if self.craft_road_days > 0 else 0.0

    def crafting_view(self) -> dict:
        """Досье ремесла для сцены места. Один интерфейс на три ремесла."""
        here = self.craft_place_id()
        if not here or here not in self.known_places:
            return {}
        rows = [row for row in crafting.recipes_at(here)
                if self.crafting.knows(row.definition_id)]
        process = self.crafting.process
        process_view = {}
        if process is not None:
            definition = crafting.recipe(process.recipe_id)
            process_view = {
                "recipeId": process.recipe_id,
                "name": definition.name,
                "station": definition.station,
                "placeId": process.station_place_id,
                "here": process.station_place_id == here,
                "mode": process.mode,
                "modeName": crafting.MODE_NAME[process.mode],
                "form": process.form,
                "units": process.units,
                "maker": process.maker,
                "daysLeft": max(0, int(round(process.days_needed - process.days_done))),
                "progress": round(process.progress, 3),
                "personal": process.personal,
                "returnShare": int(crafting.INTERRUPT_RETURN * 100),
            }
        return {
            "placeId": here,
            "recipes": [self.craft_plan(row.definition_id) for row in rows],
            "unknownHere": [{
                "name": row.name,
                "source": row.knowledge_source,
            } for row in crafting.recipes_at(here)
                if not self.crafting.knows(row.definition_id)],
            "process": process_view,
            "items": [{
                "itemUid": row.item_uid,
                "itemId": row.item_id,
                "name": crafting.recipe_for_item(row.item_id).item_name,
                "quality": int(round(row.quality * 100)),
                "flawed": row.flawed,
                "flawName": crafting.recipe_for_item(row.item_id).flaw_name,
                "maker": row.maker,
                "station": row.station,
                "madeDay": int(row.made_day),
                "origin": row.origin,
            } for row in self.crafting.items],
            "roadDaysLeft": int(self.craft_road_days),
            "supplies": int(self.supplies),
        }


    # ----------------------------------------------------------------- работа

    def job_place_id(self) -> str:
        return self.economy_place_id()

    def _job_stock(self, definition):
        """Из какого запаса кормится работа. Пусто — работа платит вполсилы."""
        source = economy.producer("mecu.prod.reed_salting")
        if definition.place_id != "reed_bay" or source is None:
            return None
        return source

    def _advance_job(self, days: float) -> None:
        job_id = self.jobs.current
        if not job_id:
            return
        definition = jobs.job(job_id)
        if definition is None:
            self.jobs.current = ""
            return
        # Работа идёт только там, где её делают. Шаг с места — не прерывание:
        # уровень остаётся, а доход просто перестаёт капать.
        if self.moving or self.job_place_id() != definition.place_id:
            return
        if self.activity is not None or self.breakthrough.attempt is not None:
            return
        before = self.jobs.level(job_id)
        taken = self.jobs.advance(definition, days, self._job_income_factor(definition))
        whole = self.jobs.take_supplies()
        if whole:
            self._pay_job(definition, whole)
        self._take_job_gains(definition, days)
        for row in taken:
            level = row["level"]
            self._note(f"{definition.name} · уровень {level}.")
            opened = self._job_opened_by(job_id, level)
            if opened is not None:
                self._note(f"Теперь берут на другую работу: {opened.name.lower()}.")
            self._observe_technique_sources("job", f"{job_id}:{level}")
            if job_id == "reed_job_salting" and level >= 1:
                learned = crafting.recipe("mecu.craft.reed_salve")
                if self.crafting.learn(learned.definition_id):
                    self._note(f"В сараях показывают, как топить жир. "
                               f"Понятно, как делается «{learned.name.lower()}».")
        if before != self.jobs.level(job_id) and definition.mastery_id:
            self._gain_activity_mastery(definition.mastery_id, 12,
                                        f"работа на месте: {definition.name.lower()}")
        if taken:
            self._job_earns_standing(definition, before)
            after = self.jobs.level(job_id)
            old_income = round(jobs.income_of(definition, before), 1)
            new_income = round(jobs.income_of(definition, after), 1)
            opened = [self._job_opened_by(job_id, row["level"]) for row in taken]
            opened = [row.name for row in opened if row is not None]
            comparison = (f"Уровень: {before} → {after} · "
                          f"Плата: {old_income} → {new_income} припаса в день")
            if opened:
                comparison += " · Открыто: " + ", ".join(opened)
            self._show_feedback(definition.name, comparison)

    def _job_earns_standing(self, definition, level_before: int) -> None:
        """Работа на месте узнаётся его хозяевами.

        Раньше отношение с артелью двигал завершённый подряд. Подряда больше
        нет, а работа осталась — значит, счёт должен вести она, иначе в Заводи
        можно проработать всю жизнь и остаться для артели чужим.
        """
        owner = factions.faction_for_place(definition.place_id)
        if owner is None:
            return
        self.reveal_faction(
            owner.definition_id, "interest",
            factions.cause_id("work", owner.definition_id, definition.definition_id),
            "Здесь понятно, чего они добиваются.")
        if level_before == 0:
            self.shift_faction(
                owner.definition_id, 1, f"job:{definition.definition_id}",
                f"Ты у них работаешь: {definition.name.lower()}.")

    def _take_job_gains(self, definition, days: float) -> None:
        """Работа даёт не только припасы, и разные работы дают разное."""
        for key, amount in self.jobs.take_gains(definition, days).items():
            if key == "insight":
                self.gain_insight(amount, f"работа: {definition.name.lower()}")
            elif key == "standing":
                owner = factions.faction_for_place(definition.place_id)
                if owner is not None:
                    self.shift_faction(
                        owner.definition_id, amount,
                        f"job:{definition.definition_id}",
                        f"Ты у них давно и на виду: {definition.name.lower()}.")

    def _job_income_factor(self, definition) -> float:
        """Пустой запас не отменяет работу, но платят тем, что поймано сегодня."""
        source = self._job_stock(definition)
        if source is None:
            return 1.0
        free, _ = self.economy.stock_at(source.place_id, source.resource_id)
        return 1.0 if free > 0 else EMPTY_STORE_PAY

    def _pay_job(self, definition, whole: int) -> None:
        """Плата идёт из настоящего запаса: мера уходит, когда набрана."""
        source = self._job_stock(definition)
        if source is not None:
            row = economy.resource(source.resource_id)
            units = self.jobs.units_owed(row.supplies_per_unit, whole)
            if units:
                self.economy.take_free(source.resource_id, source.place_id, units,
                                       "hero", self.day,
                                       f"плата за работу: {definition.name.lower()}")
        self.supplies = min(self.supply_cap(), self.supplies + whole)

    _GAIN_WORDS = {"insight": "прозрение", "standing": "вес у артели"}

    def _job_gains_line(self, definition) -> str:
        """Что работа даёт сверх припасов — словами и без дробей."""
        parts = []
        for key, rate in definition.gains:
            word = self._GAIN_WORDS.get(key, key)
            parts.append(f"{word} раз в {int(round(1.0 / rate))} дн.")
        return " · ".join(parts)

    def job_net_per_day(self, definition, level: int) -> float:
        """Сколько работа оставляет сверх еды за тот же день."""
        return (jobs.income_of(definition, level) * self._job_income_factor(definition)
                - self.base_upkeep_per_day)

    def job_income_line(self, definition, level: int) -> str:
        income = jobs.income_of(definition, level) * self._job_income_factor(definition)
        net = income - self.base_upkeep_per_day
        return f"{income:.1f} припаса в день · чистыми {net:+.1f} после еды"

    def _job_exits(self, definition) -> list[tuple[int, str]]:
        """Что откроют следующие уровни этой работы: работы и способы изучения.

        Только то, что действительно откроется: способ изучения уже известного
        приёма или уже замеченный источник на доске не обещают.
        """
        job_id = definition.definition_id
        rows = [(row.requires_level, row.name) for row in jobs.jobs_at(definition.place_id)
                if row.requires_job == job_id]
        known = set(self.build.technique_ids)
        observed = self.build.technique_progress.observed_sources
        for source in technique_progress.SOURCES:
            if source.trigger_kind != "job" or source.definition_id in observed:
                continue
            owner, _, level = source.trigger_id.partition(":")
            if owner != job_id or source.technique_id in known:
                continue
            technique = definitions.technique(source.technique_id)
            rows.append((int(level), f"способ изучить «{technique.name}»"))
        return sorted(rows)

    def _job_opened_by(self, job_id: str, level: int):
        for row in jobs.jobs_at(jobs.job(job_id).place_id):
            if row.requires_job == job_id and row.requires_level == level:
                return row
        return None

    def start_job(self, job_id: str) -> CommandResult:
        definition = jobs.job(job_id)
        if definition is None:
            return CommandResult(False, "job_unknown", "Такой работы нет.")
        if self.job_place_id() != definition.place_id:
            return CommandResult(False, "job_wrong_place",
                                 "Эту работу делают в другом месте.")
        if not self.jobs.unlocked(definition):
            need = jobs.job(definition.requires_job)
            return CommandResult(
                False, "job_locked",
                f"{need.name}: нужен уровень {definition.requires_level}, "
                f"есть {self.jobs.level(definition.requires_job)}.")
        if self.activity is not None:
            self.stop_activity()
        self.stop_travel()
        self.jobs.current = job_id
        self._note(f"Ты встал на работу: {definition.name.lower()}.")
        return CommandResult(True, "ok", definition.name)

    def stop_job(self) -> CommandResult:
        if not self.jobs.current:
            return CommandResult(False, "job_none", "Ты и так ничем не занят.")
        definition = jobs.job(self.jobs.current)
        self.jobs.current = ""
        self._note(f"Ты оставил работу: {definition.name.lower()}.")
        return CommandResult(True, "ok", "Работа оставлена.")

    def jobs_view(self) -> dict:
        """Список работ места: уровень, полоса, плата в день и что откроется."""
        here = self.job_place_id()
        if not here or not jobs.has_jobs(here):
            return {}
        # Работа, до которой ещё нельзя дотянуться, на доску не попадает.
        # Перечень будущих ступеней с ценниками — это не глубина, а список
        # того, чего у игрока нет. Что откроется дальше, говорит открытая
        # работа строкой «откроет».
        rows = []
        for definition in jobs.jobs_at(here):
            level = self.jobs.level(definition.definition_id)
            unlocked = self.jobs.unlocked(definition)
            if not unlocked:
                continue
            need = jobs.job(definition.requires_job) if definition.requires_job else None
            exits = [row for row in self._job_exits(definition) if row[0] > level]
            rows.append({
                "id": definition.definition_id,
                "name": definition.name,
                "line": definition.line,
                "level": level,
                "progress": round(self.jobs.progress(definition.definition_id), 4),
                "income": round(jobs.income_of(definition, level), 1),
                "net": round(self.job_net_per_day(definition, level), 1),
                "incomeLine": self.job_income_line(definition, level),
                "unlocked": True,
                "current": self.jobs.current == definition.definition_id,
                "perk": definition.perk,
                "requirement": "",
                "opens": "; ".join(f"{name} · с уровня {at}" for at, name in exits),
                "opensAt": exits[0][0] if exits else 0,
                "gives": self._job_gains_line(definition),
            })
        current = jobs.job(self.jobs.current) if self.jobs.current else None
        working = bool(current is not None and current.place_id == here
                       and not self.moving and self.activity is None)
        short = False
        if current is not None:
            source = self._job_stock(current)
            if source is not None:
                short = self.economy.stock_at(source.place_id, source.resource_id)[0] <= 0
        return {
            "placeId": here,
            "rows": rows,
            "current": self.jobs.current,
            "working": working,
            "short": short,
            "shortNote": ("Сараи пусты: платят тем, что поймано сегодня."
                          if short else ""),
            "full": bool(self.supplies >= self.supply_cap()),
            "fullNote": ("Больше не унести: плата уходит впустую."
                         if self.supplies >= self.supply_cap() else ""),
            "earned": int(self.jobs.earned),
            "daysWorked": int(self.jobs.days_worked),
        }

    def road_upkeep_per_day(self) -> float:
        """Цена дня в дороге со всеми послаблениями. Для сметы маршрута.

        Знание переправ и хорошая снасть удешевляют дорогу, а не жизнь вообще:
        герой ест столько же, просто несёт меньше лишнего.
        """
        if self.base_upkeep_per_day <= 0.0:
            return 0.0
        relief = (content.ROAD_RELIEF_PER_FORDCRAFT_LEVEL
                  * self.activity_mastery_level("fordcraft")
                  + crafting.CORDAGE_ROAD_RELIEF * self.craft_road_factor())
        return (self.base_upkeep_per_day * content.ROAD_UPKEEP_FACTOR
                * max(content.ROAD_RELIEF_FLOOR, 1.0 - relief))

    def speed_factor(self) -> float:
        if self.injury_days <= 0:
            return 1.0
        # Stone work does not heal a wound; it only teaches the body to move
        # around it without losing quite as much of the day.
        return min(0.95, content.INJURY_SPEED_FACTOR
                   + 0.05 * self.activity_mastery_level("stonework"))

    def journey_level(self) -> int:
        return sum(self.journey_experience_days >= threshold
                   for threshold in content.JOURNEY_LEVEL_THRESHOLDS)

    def journey_speed_factor(self) -> float:
        return 1.0 + self.journey_level() * content.JOURNEY_SPEED_PER_LEVEL

    def travel_speed_factor(self) -> float:
        return (self.speed_factor() * self._vessel_speed * self.journey_speed_factor()
                * (1.0 + crafting.CORDAGE_SPEED * self.craft_road_factor()))

    def journey_view(self) -> dict:
        level = self.journey_level()
        thresholds = content.JOURNEY_LEVEL_THRESHOLDS
        previous = 0 if level == 0 else thresholds[level - 1]
        target = thresholds[level] if level < len(thresholds) else thresholds[-1]
        progress = 1.0 if level >= len(thresholds) else (
            (self.journey_experience_days - previous) / max(1, target - previous))
        return {
            "level": int(level),
            "experience": int(self.journey_experience_days),
            "nextAt": int(target),
            "progress": round(max(0.0, min(1.0, progress)), 4),
            "speedBonus": int(round((self.journey_speed_factor() - 1.0) * 100)),
            "roadCost": round(self.road_upkeep_per_day(), 2),
        }

    def remaining_days(self) -> float:
        """What the hero expects to have left, not what fate has decided."""
        return self.lifespan_expectation_days - self.age_days

    def bell_trial_days(self) -> int:
        return rules.bell_trial_days(self.spring_reserve)

    def planned_days(self) -> float:
        return float(self.estimate_route(self.route_waypoints)["days"])

    def estimate_days_to(self, x: float, y: float) -> float:
        return rules.estimate_travel_days(self.x, self.y, rules.clamp01(x), rules.clamp01(y),
                                          self.mount, factor=self.travel_speed_factor(),
                                          roads=self.map_roads,
                                          terrain_areas=self.map_terrain_areas)

    def estimate_supplies_to(self, x: float, y: float) -> int:
        days = self.estimate_days_to(x, y)
        return int(math.ceil(days * self.road_upkeep_per_day()))

    def estimate_route(self, waypoints) -> dict:
        """Preview a polyline without changing time, position or selected place."""
        total_days = 0.0
        start_x, start_y = self.x, self.y
        accepted = 0
        for raw in list(waypoints)[:content.MAX_ROUTE_WAYPOINTS]:
            if isinstance(raw, dict):
                x, y = raw.get("x", start_x), raw.get("y", start_y)
            else:
                x, y = raw
            target_x, target_y = rules.clamp01(float(x)), rules.clamp01(float(y))
            if rules.distance(start_x, start_y, target_x, target_y) <= content.ARRIVAL_EPSILON:
                continue
            total_days += rules.estimate_travel_days(
                start_x, start_y, target_x, target_y, self.mount,
                factor=self.travel_speed_factor(), roads=self.map_roads,
                terrain_areas=self.map_terrain_areas)
            start_x, start_y = target_x, target_y
            accepted += 1
        supplies = int(math.ceil(total_days * self.road_upkeep_per_day())) if accepted else 0
        return {
            "days": int(round(total_days)),
            "supplies": supplies,
            "waypoints": accepted,
            "suppliesEnough": supplies <= int(self.supplies),
        }

    def rumor_views(self) -> list[dict]:
        """A rumour gives an area, a source and a question — never a marker."""
        views = []
        for rumor in self.map_rumors:
            if rumor.definition_id not in self.known_rumors:
                continue
            if rumor.target_kind == "place":
                resolved = rumor.opportunity_id in self.known_places
                state = DISCOVERED if resolved else RUMORED
                changed = False
                found = []
            else:
                state = self.opportunity_state.get(rumor.opportunity_id, HIDDEN)
                changed = rumor.opportunity_id in self.knowledge.known_world_changes
                resolved = changed or state in (DISCOVERED, CHANGED, RESOLVED)
                found = [row for row in self.map_clues
                         if (row.opportunity_id == rumor.opportunity_id and
                             row.definition_id in self.found_clues)]
            narrowed = bool(found)
            area_x, area_y, radius = rumor.area_x, rumor.area_y, rumor.area_radius
            verified = rumor.definition_id in self.knowledge.verified_rumors
            if verified and not narrowed:
                radius = min(radius, content.VERIFIED_RUMOR_RADIUS)
            if narrowed:
                place = self._opportunity(rumor.opportunity_id)
                radius = min(row.narrows_to for row in found)
                # Offset on purpose: a circle centred on the truth is a marker
                # with extra steps. The tighter the area, the smaller the offset
                # it can carry without pointing straight at the place.
                shift = min(0.018, radius * 0.4)
                area_x, area_y = place.x + shift, place.y + shift * 1.2
                radius = round(radius, 4)
            views.append({
                "id": rumor.definition_id,
                "title": rumor.title,
                "text": rumor.text,
                "source": rumor.source,
                "areaX": round(area_x, 4),
                "areaY": round(area_y, 4),
                "areaRadius": round(radius, 4),
                "narrowed": bool(narrowed),
                "verified": bool(verified),
                "state": CHANGED if changed else state,
                "changed": bool(changed),
                "resolved": bool(resolved),
            })
        return views

    def known_place_views(self) -> list[dict]:
        views = [{"id": place.definition_id, "name": place.name, "x": place.x, "y": place.y,
                  "note": place.note, "kind": "known", "placeType": place.kind,
                  "subtitle": place.subtitle,
                  "state": "known"}
                 for place in self.map_places if place.definition_id in self.known_places]
        for place in self.map_opportunities:
            state = self.opportunity_state.get(place.definition_id, HIDDEN)
            if state in (HIDDEN, RUMORED):
                continue  # the map may not leak what the hero has not found
            views.append({"id": place.definition_id, "name": place.name, "x": place.x,
                          "y": place.y,
                          "note": place.changed_note if state == CHANGED else place.note,
                          "kind": "found", "placeType": "opportunity",
                          "subtitle": "Найденная возможность",
                          "state": state})
        return views

    def landmark_views(self) -> list[dict]:
        """Project illustrations only after their place has been identified."""
        if self.province is None:
            return []
        views: list[dict] = []
        for instance in self.province.landmarks:
            definition = instance.definition
            if definition.content_kind == "place":
                visible = definition.content_id in self.known_places
            else:
                visible = self.opportunity_state.get(
                    definition.content_id, HIDDEN) not in (HIDDEN, RUMORED)
            if not visible:
                continue
            views.append({
                "asset": definition.asset_filename,
                "contentId": definition.content_id,
                "contentKind": definition.content_kind,
                "x": round(instance.x, 5),
                "y": round(instance.y, 5),
                "width": round(definition.width_fraction, 5),
                "anchorY": round(definition.anchor_y, 5),
            })
        return views

    def world_change_views(self) -> list[dict]:
        views = []
        for opportunity_id in sorted(self.knowledge.known_world_changes):
            place = self._opportunity(opportunity_id)
            views.append({"id": f"change:{opportunity_id}",
                          "title": place.change_title or "Мир изменился",
                          "text": place.changed_note})
        return views

    def zone_views(self) -> list[dict]:
        """Geographic names are knowledge; the painted land itself is not."""
        if self.province is None:
            return [{"id": zone.definition_id, "name": zone.name,
                     "x": zone.x, "y": zone.y} for zone in content.ZONES]
        views = []
        for instance in self.province.chunks:
            if not any(rules.distance(x, y, instance.x, instance.y) <= 0.17
                       for x, y in self.trail):
                continue
            views.append({
                "id": instance.instance_id,
                "name": instance.definition.name,
                "x": instance.x,
                "y": instance.y,
            })
        return views

    def known_road_lines(self) -> list[tuple[tuple[float, float], ...]]:
        """Only explored fragments of roads belong in the player projection.

        Roads still exist in world truth and affect travel before they are
        understood. Sending the complete network to QML recreated the visual
        cage B1 removed, even when every landmark name stayed hidden.
        """
        visible: list[tuple[tuple[float, float], ...]] = []
        for line in self.map_roads:
            samples: list[tuple[float, float]] = []
            for segment_index in range(len(line) - 1):
                ax, ay = line[segment_index]
                bx, by = line[segment_index + 1]
                steps = max(1, int(math.ceil(rules.distance(ax, ay, bx, by)
                                             / TRAIL_STEP)))
                for step_index in range(steps + 1):
                    if segment_index and step_index == 0:
                        continue
                    t = step_index / steps
                    samples.append((ax + (bx - ax) * t, ay + (by - ay) * t))

            fragment: list[tuple[float, float]] = []
            for point in samples:
                x = min(1.0 - 1e-9, max(0.0, point[0]))
                y = min(1.0 - 1e-9, max(0.0, point[1]))
                cell = (int(x * EXPLORE_GRID), int(y * EXPLORE_GRID))
                if cell in self.explored_cells:
                    fragment.append(point)
                    continue
                if len(fragment) >= 2:
                    visible.append(tuple(fragment))
                fragment = []
            if len(fragment) >= 2:
                visible.append(tuple(fragment))
        return visible

    def _opportunity(self, opportunity_id: str):
        place = next((row for row in self.map_opportunities
                      if row.definition_id == opportunity_id), None)
        if place is None:
            raise KeyError(opportunity_id)
        return place

    def _flaw_definition(self):
        return definitions.flaw(self.build.flaw_id)

    def build_view(self) -> dict:
        """Only what the hero carries.

        The vessel candidates and the unaccepted principles are deliberately
        absent: they become visible when they are found in the world, which is
        B2c work. A projection that lists the whole catalogue is the button menu
        this game is trying to stop being.
        """
        current_vessel = definitions.vessel(self.build.vessel_id)
        technique_rows = self.build.technique_views()
        combat_cards = {row["id"]: row for row in
                        combat_adapter.preparation_view(self.build)["techniques"]}
        action_free = not (self.activity is not None or self.moving or self.blocked_by_event())
        for row in technique_rows:
            # Mechanical numbers come from the same adapter used by the real
            # fight preparation, never from labels authored in QML.
            row["combatCard"] = dict(combat_cards.get(row["id"], {}))
            can_practice = (row.get("combat", False)
                            and int(row.get("level", 0)) < technique_progress.STUDENT_LEVEL)
            row["practiceAvailable"] = bool(can_practice and action_free)
            row["practiceDays"] = technique_progress.STUDENT_PRACTICE_DAYS
            row["practiceReason"] = (
                "" if row["practiceAvailable"] else
                ("Дальше приём развивается только в бою."
                 if not can_practice else "Сначала закончи текущее действие."))
        return {
            "flawId": self.build.flaw_id,
            "flawName": self._flaw_definition().name,
            "flawLine": self._flaw_definition().line,
            "vesselId": self.build.vessel_id,
            "vesselName": current_vessel.name if current_vessel is not None else "",
            "principles": self.build.accepted_principle_views(),
            "vesselCandidates": self.build.vessel_candidates(),
            "techniques": technique_rows,
            "techniqueSources": self.technique_source_views(),
            "recipes": self.build.recipe_offer(),
            "insight": int(self.build.insight),
            "principleCap": int(self.build.principle_cap),
            # Конфликт показывается, но ничего не отменяет: игрок должен видеть,
            # за что заплатит на прорыве.
            "conflicts": [{"first": first, "second": second,
                           "firstName": definitions.principle(first).name,
                           "secondName": definitions.principle(second).name}
                          for first, second in self.build.conflicts()],
            "locked": bool(self.build.locked),
        }

    def local_activities(self) -> list[dict]:
        """Cards of one selected place, including honest disabled reasons."""
        if not self.selected_place_id:
            return []
        return [self._activity_view(definition)
                for definition in content.ACTIVITIES
                if (definition.surface == "local" and
                    definition.place_id == self.selected_place_id and
                    not self._activity_retired(definition.definition_id))]

    def place_interaction_radius(self, place_id: str) -> float:
        """One physical entry boundary for the page and its local commands."""
        opportunity = next((row for row in self.map_opportunities
                            if row.definition_id == place_id), None)
        return (opportunity.direct_radius if opportunity is not None
                else content.PLACE_TALK_RADIUS) + 0.01

    def current_place_view(self) -> dict:
        """Physical location for the Activities tab, independent of map selection."""
        candidates = []
        for place in self.known_place_views():
            distance = rules.distance(self.x, self.y, place["x"], place["y"])
            if distance <= self.place_interaction_radius(place["id"]):
                candidates.append((distance, place))
        if not candidates:
            return {}
        place = min(candidates, key=lambda row: row[0])[1]
        return {key: value for key, value in place.items() if key not in {"x", "y"}}

    def _activity_retired(self, activity_id: str) -> bool:
        """Снято с поверхности: заменено работой или потеряло роль совсем."""
        return bool(jobs.superseded_by(activity_id)
                    or activity_id in content.RETIRED_ACTIVITIES)

    def current_activities(self) -> list[dict]:
        place = self.current_place_view()
        if not place:
            return []
        # Повторяемый подряд заменён доской работ. Разовая подготовка —
        # засолить запас, договориться, изучить — остаётся делом места: она
        # кончается, и в этом её смысл.
        return [self._activity_view(definition)
                for definition in content.ACTIVITIES
                if definition.surface == "local" and definition.place_id == place["id"]
                and not self._activity_retired(definition.definition_id)]

    def buildings_view(self) -> list[dict]:
        """Дома места: имя, строка о том, что это, и что внутри.

        Дом всегда виден целиком. Закрытая дверь — это не пустое место, а
        дверь с названной причиной: игрок должен знать, что здесь вообще
        бывает, ещё до того, как ему это станет доступно.
        """
        place = self.current_place_view()
        if not place:
            return []
        rows = []
        for definition in buildings.buildings_at(place["id"]):
            cards = [self._activity_view(row) for row in content.ACTIVITIES
                     if row.definition_id in definition.activity_ids
                     and not self._activity_retired(row.definition_id)]
            open_now = sum(1 for row in cards if row["available"])
            rows.append({
                "id": definition.definition_id,
                "name": definition.name,
                "line": definition.line,
                "panel": definition.panel,
                "activities": cards,
                "open": open_now,
                "closed": len(cards) - open_now,
            })
        return rows

    def current_masteries(self) -> list[dict]:
        mastery_ids = []
        for row in self.current_activities():
            mastery_id = row.get("masteryId", "")
            if mastery_id and mastery_id not in mastery_ids:
                mastery_ids.append(mastery_id)
        return [self.activity_mastery_view(mastery_id) for mastery_id in mastery_ids]

    def path_activities(self) -> list[dict]:
        """Личные практики во вкладке занятий, не каталог действий мира."""
        # A reached limit stays in its original slot, with the reason and result.
        return [self._activity_view(definition) for definition in content.ACTIVITIES
                if definition.surface == "path"
                and (definition.definition_id in ("body_conditioning", "study_body_limits")
                     or (definition.definition_id == "stone_carry" and self.build.vessel_id == "bones")
                     or (self._activity_available(definition)
                         and not self._activity_retired(definition.definition_id)))]

    _PREPARATION_HINTS = {
        "body_whole": "Практика: укрепить тело или дать ему восстановиться.",
        "no_injury": "Дождаться заживления или использовать лечебную притирку.",
        "supplies_for_trial": "Место: заработать припасы; Практика: искать пропитание.",
        "vessel_chosen": "Путь: выбрать одно из уже найденных оснований.",
        "vessel_not_blocked": "Сначала понять изъян и выбрать совместимое основание.",
        "body_steady": "Практика: укрепить тело и не начинать испытание раненым.",
        "vessel_charged": "Практика: наполнять выбранное основание подходящим способом.",
        "two_principles": "Искать наставления в известных местах и принять два принципа.",
        "body_rested": "Восстановить тело и дождаться закрытия раны.",
        "working_technique": "Путь: изучить источник и отработать известный приём.",
        "world_evidence": "Мир: добраться до известного места силы.",
        "world_mark": "Место: пройти учебный бой или завершить возможность мира.",
    }

    def development_view(self) -> dict:
        """One honest summary of what this hero is building toward.

        The view reuses breakthrough and combat definition projections.  It
        contains no copied balance constants and consumes no randomness.
        """
        board = self.breakthrough_view()
        stage_index = int(self.breakthrough.stage_index)
        current = breakthroughs.stage_by_index(stage_index) if stage_index else None
        next_stage = board.get("next", {})
        benefits = next_stage.get("benefits", {})
        stats = benefits.get("stats", [])
        benefit_parts = []
        if benefits.get("lifespanYears"):
            benefit_parts.append(f"срок жизни +{benefits['lifespanYears']} лет")
        benefit_parts.extend(row["line"] for row in stats[:2])
        if benefits.get("practiceTimePercent"):
            benefit_parts.append(
                f"практика быстрее на {benefits['practiceTimePercent']}%")

        unmet = []
        for group in board.get("groups", []):
            for requirement in group.get("requirements", []):
                if requirement.get("met"):
                    continue
                row = dict(requirement)
                row["group"] = group.get("title", "")
                row["preparation"] = self._PREPARATION_HINTS.get(
                    requirement.get("id", ""), requirement.get("detail", ""))
                unmet.append(row)

        techniques = self.build.technique_views()
        by_id = {row["id"]: row for row in techniques}
        last_ids = [str(row) for row in self.combat_record.get(
            "preparedTechniqueIds", []) if str(row) in by_id]
        if last_ids:
            loadout_ids = last_ids[:combat_adapter.MAX_PREPARED_TECHNIQUES]
            loadout_source = "Последняя проверенная в бою связка."
        else:
            loadout_ids = [row["id"] for row in techniques
                           if row.get("combat") and not row.get("flawed")][
                               :combat_adapter.MAX_PREPARED_TECHNIQUES]
            loadout_source = ("Приёмы готовы к первой проверке."
                              if loadout_ids else
                              "Рабочих приёмов пока нет: найди источник и изучи его.")
        loadout = [by_id[row] for row in loadout_ids]
        encounters_here = self.available_encounter_views()
        test = dict(encounters_here[0]) if encounters_here else {}

        return {
            "stageIndex": stage_index,
            "stageName": current.name if current is not None else "Мирское тело",
            "direction": (definitions.vessel(self.build.vessel_id).name
                          if self.build.vessel_id else "Основание не выбрано"),
            "nextStage": next_stage.get("stageName", ""),
            "nextQuestion": next_stage.get("question", ""),
            "benefitLine": " · ".join(benefit_parts),
            "unmet": unmet,
            "metCount": sum(1 for group in board.get("groups", [])
                            for row in group.get("requirements", []) if row.get("met")),
            "requirementCount": sum(len(group.get("requirements", []))
                                    for group in board.get("groups", [])),
            "loadout": loadout,
            "loadoutSource": loadout_source,
            "test": test,
        }

    def phase_key(self) -> str:
        """Ключ визуальной фазы полосы: смена ключа сбрасывает её без отката.

        IR1: полоса повторяемого дела на границе круга откатывалась с полного
        до нуля анимацией — как будто сделанное отняли. Круг — это не то же
        самое действие, продолженное назад, а новый круг, и рисовать его надо
        с нуля мгновенно. Ключ строится из того, что уже есть в состоянии:
        какое дело идёт и какой это круг.
        """
        if self.breakthrough.attempt is not None:
            attempt = self.breakthrough.attempt
            return f"breakthrough:{getattr(attempt, 'stage_index', 0)}:" \
                   f"{getattr(attempt, 'phase', 0)}"
        if self.activity is not None:
            # `run_id` уже содержит жизнь, дело и номер запуска; к нему
            # добавляется круг — этого достаточно, чтобы фаза была уникальной.
            return (f"activity:{self.activity.get('run_id', '')}:"
                    f"{int(self.activity.get('cycle', 0))}")
        if self.jobs.current and not self.moving:
            return (f"job:{self.jobs.current}:"
                    f"{self.jobs.level(self.jobs.current)}")
        if self.moving:
            return f"travel:{self.routes_set}"
        return ""

    def active_action_view(self) -> dict:
        """Единственное дело переднего плана на любой небоевой поверхности.

        Помимо величин действия проекция отдаёт то, что нужно рисовальщику для
        честного движения: ключ фазы и состояние паузы. Награды рисовальщик не
        начисляет никогда — он показывает только подтверждённое выполнение.
        """
        row = self._active_action_row()
        if not row:
            return {}
        row["phaseKey"] = self.phase_key()
        row["paused"] = bool(self.paused or self.blocked_by_event())
        # Доля выполнения всегда в пределах круга и никогда не идёт назад
        # внутри одной фазы: за это отвечает состояние, а не анимация.
        row["progress"] = max(0.0, min(1.0, float(row.get("progress", 0.0))))
        return row

    def _active_action_row(self) -> dict:
        """The single foreground action shown on every non-combat surface."""
        if self.breakthrough.attempt is not None:
            attempt = self.breakthrough_view().get("attempt", {})
            left = max(0, int(attempt.get("days", 0)) - int(attempt.get("daysDone", 0)))
            return {
                "id": "breakthrough",
                "type": "breakthrough",
                "name": attempt.get("stageName", "Испытание ступени"),
                "category": "Ступень",
                "progress": attempt.get("progress", 0.0),
                "progressLabel": (f"Фаза {attempt.get('phase', 0)} из "
                                  f"{attempt.get('phases', 0)}"),
                "remainingLabel": f"{left} дн. осталось",
                "nextResult": "Следующая фаза остановит время для решения.",
                "costLine": f"Известный риск {round(attempt.get('knownRisk', 0) * 100)}%",
                "stopLabel": "ОТСТУПИТЬ",
                "showProgress": True,
            }
        if self.activity is not None:
            definition = _activity(self.activity["id"])
            card = self._activity_view(definition)
            needed = self.activity_days(definition)
            done = float(self.activity["days_done"])
            left = max(0, int(math.ceil(needed - done)))
            upkeep = (0 if definition.definition_id in content.FEEDING_ACTIVITIES else
                      int(math.ceil(left * self.upkeep_per_day())))
            next_result = card.get("stageHint") or card.get("rewardPreview") \
                or definition.reward
            return {
                "id": definition.definition_id,
                "type": "activity",
                "name": definition.name,
                "category": definition.category,
                "progress": round(done / max(1, needed), 4),
                "progressLabel": f"{int(done)} из {needed} дней",
                "remainingLabel": f"{left} дн. осталось",
                "nextResult": next_result,
                "costLine": ("Во время занятия кормит себя."
                             if not upkeep else f"До результата: примерно {upkeep} припасов на жизнь."),
                "stopLabel": "ОТЛОЖИТЬ",
                "showProgress": True,
            }
        job = jobs.job(self.jobs.current) if self.jobs.current else None
        if (job is not None and not self.moving
                and self.job_place_id() == job.place_id):
            level = self.jobs.level(job.definition_id)
            experience = self.jobs.experience_of(job.definition_id)
            need = jobs.xp_for_level(level)
            speed = jobs.speed_of(job, level)
            left = max(0, int(math.ceil((need - experience) / max(0.01, speed))))
            opened = [name for at, name in self._job_exits(job) if at == level + 1]
            next_result = (f"Уровень {level + 1} откроет: {', '.join(opened)}." if opened else
                           f"Уровень {level + 1}: выше скорость и плата.")
            return {
                "id": job.definition_id,
                "type": "job",
                "name": job.name,
                "category": "Работа",
                "progress": round(self.jobs.progress(job.definition_id), 4),
                "progressLabel": f"Уровень {level} · {int(experience)} из {int(need)} опыта",
                "remainingLabel": f"примерно {left} дн. до уровня",
                "nextResult": next_result,
                "costLine": f"Плата сейчас: {self.job_income_line(job, level)}.",
                "stopLabel": "ОСТАВИТЬ",
                "showProgress": True,
            }
        if self.moving and self.destination is not None:
            return {
                "id": "travel",
                "type": "travel",
                "name": f"Путь: {self.destination_name()}",
                "category": "Мир",
                "progress": 0.0,
                # Ни процента, ни слова «выполняется»: у дороги честная
                # величина — сколько ещё идти, и она уже стоит рядом.
                "progressLabel": "",
                "remainingLabel": f"идти примерно {rules.format_span(self.planned_days())}",
                "nextResult": "По прибытии время остановится.",
                "costLine": f"Расход в дороге: {self.road_upkeep_per_day():.1f} припаса в день.",
                "stopLabel": "СТОП",
                "showProgress": False,
            }
        return {}

    def destination_name(self) -> str:
        """Куда герой на самом деле идёт.

        Раньше строка бралась из выбранного на карте места, а не из маршрута:
        стоило выбрать одно место и пойти в другое — и полоса называла чужое
        имя. Имя места ставится, только если конец маршрута действительно в
        нём; произвольная точка так и называется точкой.
        """
        target = self.route_waypoints[-1] if self.route_waypoints else self.destination
        if target is None:
            return "выбранная точка"
        for place in self.known_place_views():
            if rules.distance(target[0], target[1], place["x"], place["y"]) <= (
                    content.PLACE_TALK_RADIUS + 0.01):
                return place["name"]
        legs = len(self.route_waypoints)
        if legs > 1:
            return f"выбранная точка, {legs} перехода"
        return "выбранная точка на карте"

    def selected_place_view(self) -> dict:
        """Карточка выбранного места: имя, описание и его действия."""
        if not self.selected_place_id:
            return {}
        place = next((row for row in self.known_place_views()
                      if row["id"] == self.selected_place_id), None)
        if place is None:
            return {}
        actions = self.local_activities()
        here = (rules.distance(self.x, self.y, place["x"], place["y"])
                <= self.place_interaction_radius(place["id"]))
        days = int(round(self.estimate_days_to(place["x"], place["y"])))
        supplies = self.estimate_supplies_to(place["x"], place["y"])
        return {
            "id": place["id"],
            "name": place["name"],
            "note": place["note"],
            "kind": place.get("placeType", "opportunity"),
            "subtitle": place.get("subtitle", "Найденное место"),
            "state": place["state"],
            "here": bool(here),
            "days": days,
            "supplies": supplies,
            "suppliesEnough": self.supplies >= supplies,
            # Координаты известного места — то, что герой и так знает: он его
            # нашёл. Без них выбранное место нельзя сделать целью пути.
            "x": place["x"],
            "y": place["y"],
            "actions": actions,
        }

    def road_effects(self) -> list[dict]:
        """Что уже работает само, без кнопки. Долг B1: мула не было видно."""
        rows = []
        if self.mount:
            rows.append({
                "id": "mount",
                "name": "Мул каменоломни",
                "effect": "дорога ×1.45, открытая земля ×1.15, в холмах без разницы",
                "automatic": True,
            })
        if self.injury_days > 0:
            rows.append({
                "id": "injury",
                "name": "Рана",
                "effect": f"скорость ×{content.INJURY_SPEED_FACTOR} ещё {int(self.injury_days)} дн.",
                "automatic": True,
            })
        if self._vessel_speed != 1.0:
            rows.append({
                "id": "vessel",
                "name": "Основание",
                "effect": f"скорость ×{round(self._vessel_speed, 2)} пока держится",
                "automatic": True,
            })
        return rows

    def available_activities(self) -> list[dict]:
        """Всё, что герою сейчас доступно, независимо от того, где показано."""
        rows = []
        for definition in content.ACTIVITIES:
            if not self._activity_available(definition):
                continue
            if self._activity_retired(definition.definition_id):
                continue
            rows.append(self._activity_view(definition))
        return rows

    def _activity_view(self, definition) -> dict:
        verdict = self._activity_verdict(definition)
        cost = self.activity_supply_cost(definition.definition_id)
        information = content.ACTIVITY_RUMOR_PROGRESS.get(definition.definition_id)
        progress_hint = ""
        if information is not None:
            fraction, rumor_id = information
            threshold = int(round(self.activity_days(definition) * fraction))
            if rumor_id not in self.known_rumors:
                progress_hint = f"Первые сведения появятся примерно после {threshold} дней."
            elif rumor_id not in self.knowledge.verified_rumors:
                progress_hint = "Слух уже услышан; продолжение уточнит район поиска."
            else:
                progress_hint = "Рассказ сверен по нескольким источникам."
        days_done = float(self.activity_progress.get(definition.definition_id, 0.0))
        if self.activity is not None and self.activity["id"] == definition.definition_id:
            days_done = float(self.activity["days_done"])
        mastery = (self.activity_mastery_view(definition.mastery_id)
                   if definition.mastery_id else {})
        next_stage = self._next_activity_stage(definition, days_done)
        reward_parts = []
        supply_reward = self.activity_supply_reward(definition.definition_id)
        if supply_reward:
            reward_parts.append(f"+{supply_reward} припасов")
        # Обещание читается там же, где живёт начисление. Для мигрированного
        # занятия это план, для остальных — прежние таблицы; двух источников
        # одного числа больше нет.
        journey_xp = self._declared_journey_xp(definition.definition_id)
        if journey_xp:
            reward_parts.append(f"+{journey_xp} опыта Пути")
        plan = activity_schema.plan(definition.definition_id)
        for gain in (plan.gains if plan is not None else ()):
            if gain.kind == activity_schema.GAIN_PREPARATION:
                stored, capacity = self._preparation(gain.ref)
                name = definitions.vessel(gain.ref).name.lower()
                reward_parts.append(
                    f"+{gain.amount} запаса ({int(stored)} из {int(capacity)})"
                    if capacity > 0 else f"+{gain.amount} запаса · нужно основание «{name}»")
            elif gain.kind == activity_schema.GAIN_INSIGHT:
                reward_parts.append(f"+{gain.amount} прозрения")
            elif gain.kind == activity_schema.GAIN_KNOWLEDGE:
                reward_parts.append("изъян объяснён")
            elif gain.kind == activity_schema.GAIN_VESSEL:
                reward_parts.append(f"откроется основание «{definitions.vessel(gain.ref).name}»")
        if definition.mastery_id and definition.mastery_xp:
            effective_xp = int(round(
                definition.mastery_xp * self._activity_mastery_factor(definition)))
            if effective_xp:
                reward_parts.append(f"+{effective_xp} местного опыта")
            elif definition.repeatable:
                reward_parts.append("местное мастерство здесь больше не растёт")
        return {
            "id": definition.definition_id,
            "placeId": definition.place_id,
            "kind": definition.kind,
            "surface": definition.surface,
            "category": definition.category,
            "name": definition.name,
            "summary": definition.summary,
            "reward": (self.conditioning_reward_line() if definition.definition_id == "body_conditioning"
                       else definition.reward),
            "costLine": self._activity_cost_line(definition),
            "currentResult": self._activity_current_result(definition),
            "days": self.activity_days(definition),
            "daysDone": int(days_done),
            "cost": int(cost),
            "repeatable": bool(definition.repeatable),
            "available": bool(verdict.ok),
            "reasonCode": verdict.reason_code,
            "reason": verdict.text,
            "warning": (content.FLAW_NAME
                        if definition.definition_id == content.FLAW_BLOCKS_ACTIVITY else ""),
            "progressHint": progress_hint,
            "stageHint": next_stage,
            "rewardPreview": (self.conditioning_reward_line() if definition.definition_id == "body_conditioning"
                              else " · ".join(reward_parts)),
            "masteryId": definition.mastery_id,
            "masteryName": mastery.get("name", ""),
            "masteryLevel": mastery.get("level", 0),
            "masteryProgress": mastery.get("progress", 0.0),
            "masteryExperience": mastery.get("experience", 0),
            "masteryNextAt": mastery.get("nextAt", 0),
            "requiredMastery": int(definition.requires_mastery),
            # Карточка обязана знать, идёт ли это дело прямо сейчас: кнопка
            # становится «Остановить», и полоса рисуется в самой карточке.
            "running": bool(self.activity is not None
                            and self.activity["id"] == definition.definition_id),
            "repeats": activity_schema.repeats(definition.definition_id),
            "repeatNote": (f"Стойка {self.conditioning_level}/{self.conditioning_cap()}. "
                           "Повтор до предела или нехватки еды; остановить можно после любого круга."
                           if definition.definition_id == "body_conditioning" else
                           activity_schema.repeat_policy(definition.definition_id).note),
        }

    def _activity_cost_line(self, definition) -> str:
        """Цена следующего круга или единственного раза — по фактическому исполнителю.

        Дни, тело и рана берутся из плана занятия, плата за дело — из той же
        таблицы, что списывает её при запуске, еда — из содержания на эти дни.
        Второго описания цены рядом с начислением нет.
        """
        activity_id = definition.definition_id
        days = self.activity_days(definition)
        parts = [f"Круг: {days} д" if definition.repeatable else f"{days} д"]
        for cost in activity_schema.costs(activity_id):
            if cost.kind == activity_schema.COST_BODY:
                parts.append(f"тело −{cost.amount}")
            elif cost.kind == activity_schema.COST_INJURY:
                parts.append(f"рана на {cost.amount} д")
        fee = self.activity_supply_cost(activity_id)
        if fee:
            parts.append(f"плата {fee} припасов")
        if activity_id in content.FEEDING_ACTIVITIES:
            parts.append("кормит сам себя")
        else:
            parts.append(f"еда {self._cycle_upkeep(definition):.1f} припаса")
        if not definition.repeatable:
            parts.append("один раз за жизнь")
        return " · ".join(parts) + "."

    def flaw_vessel_guide(self) -> list[dict]:
        """Какие основания отвечают нынешнему изъяну и где их называют.

        Источник — ответы самого изъяна и та же таблица открытий, по которой
        основание действительно становится выбираемым. Подсказка поэтому не
        может послать туда, где основание на самом деле не покажут.
        """
        flaw = self._flaw_definition()
        if flaw is None:
            return []
        rows = []
        for vessel_definition in definitions.VESSELS:
            vessel_id = vessel_definition.definition_id
            answer = next((row for row in flaw.answers
                           if row.kind == "vessel" and row.ref_id == vessel_id), None)
            blocked = vessel_id in flaw.blocked_vessels
            if answer is None and not blocked:
                continue
            where = ""
            for source_id, revealed in content.ACTIVITY_VESSEL_REVEALS.items():
                source = _activity(source_id)
                if vessel_id in revealed and source is not None and source.place_id:
                    place = next((row for row in self.map_places
                                  if row.definition_id == source.place_id), None)
                    where = (f"{source.name.lower()} ({place.name})"
                             if place is not None else source.name.lower())
                    break
            rows.append({
                "vesselId": vessel_id,
                "name": vessel_definition.name,
                "status": ("closed" if blocked else
                           "found" if vessel_id in self.build.found_vessels else "named"),
                "strained": vessel_id in flaw.strained_vessels,
                "line": flaw.closed_path if blocked else answer.summary,
                "where": where,
            })
        return rows

    def flaw_guide_line(self) -> str:
        """Одна-две фразы: что подходит изъяну и где это взять."""
        guide = self.flaw_vessel_guide()
        found = [row["name"] for row in guide if row["status"] == "found"]
        by_place: dict[str, list[str]] = {}
        for row in guide:
            if row["status"] == "named" and row["where"]:
                by_place.setdefault(row["where"], []).append(
                    row["name"].lower() + (" (с оговоркой)" if row["strained"] else ""))
        named = [", ".join(names) + " — " + where for where, names in by_place.items()]
        closed = [row["name"].lower() for row in guide if row["status"] == "closed"]
        parts = []
        if found:
            parts.append("Подходит и уже доступно: " + ", ".join(found) + ".")
        if named:
            parts.append("Ещё подходит: " + "; ".join(named) + ".")
        if closed:
            parts.append("Закрыто изъяном: " + ", ".join(closed) + ".")
        return " ".join(parts)

    def _vessel_next_step(self, vessel_id: str) -> str:
        """Первое, что делать с только что выбранным или найденным основанием."""
        practice = {"bones": "«Носить камни»", "dantian": "«Держать ровное дыхание» в месте силы",
                    "blood": "разжечь жар в Развитии перед боем"}.get(vessel_id, "")
        return practice

    def _activity_current_result(self, definition) -> str:
        """Что уже есть и что делать дальше — для практик Пути.

        Числа берутся из того же расчёта, что и бой, и из того же предела,
        который останавливает повтор. Местным делам хватает награды и этапов.
        """
        activity_id = definition.definition_id
        if activity_id == "body_conditioning":
            return self.conditioning_result_line()
        if activity_id == "study_body_limits":
            flaw = self._flaw_definition()
            if activity_id not in self.completed_activities or flaw is None:
                return ("Изъян ещё не объяснён. Диагноз покажет, какие основания "
                        "ему подходят и где о них узнают.")
            vessel_id = self.build.vessel_id
            if vessel_id:
                step = self._vessel_next_step(vessel_id)
                tail = (f"Основание «{definitions.vessel(vessel_id).name}» выбрано"
                        + (f"; дальше {step}." if step else "."))
            elif "bones" in self.build.found_vessels:
                tail = "Дальше: Развитие → основание «Кости», затем «Носить камни»."
            else:
                tail = "Дальше: Развитие → основание."
            return f"{flaw.name}: {flaw.line} {self.flaw_guide_line()} {tail}"
        if activity_id in ("stone_carry", "still_breath"):
            vessel_id = "bones" if activity_id == "stone_carry" else "dantian"
            stored, capacity = self._preparation(vessel_id)
            if capacity <= 0:
                return ""
            bonus = self.build.combat_bonus(self.breakthrough.stage_index) if self.build.loop else {}
            fight = " · ".join(f"{label} +{int(bonus[key])}"
                               for key, label in (("hp", "тело"), ("attack", "удар"),
                                                  ("defense", "защита"))
                               if int(bonus.get(key, 0)))
            name = self.build.loop.resource_name.capitalize()
            line = f"{name}: {int(stored)}/{int(capacity)}." + (f" В бою сейчас: {fight}." if fight else "")
            if activity_id == "still_breath" and not self.at_power_site():
                return line + " Здесь нет места силы: круг ничего не добавит."
            if stored >= capacity - 1e-9:
                return line + " Предел ступени. Дальше: Развитие → Ступень."
            return line + " Предел раздвинет следующая ступень."
        if activity_id == "city_physician":
            # Лекарь называет два основания; до осмотра видно, чем каждое
            # обернётся для этого изъяна, а не после выбора.
            flaw = self._flaw_definition()
            if flaw is None:
                return ""
            parts = []
            for vessel_id in content.ACTIVITY_VESSEL_REVEALS.get(activity_id, ()):
                pair = self.build.describe_pair(flaw.definition_id, vessel_id)
                name = definitions.vessel(vessel_id).name.lower()
                verdict = ("закрыт изъяном" if not pair["allowed"] else
                           "ответ на изъян" if pair["answersFlaw"] else "совместим")
                if pair["allowed"] and pair["strained"]:
                    verdict += ", с оговоркой"
                parts.append(f"{name} — {verdict}")
            return f"Для «{flaw.name}»: " + "; ".join(parts) + "."
        if activity_id == "tend_wounds":
            wound = f", рана ещё {int(self.injury_days)} д" if self.injury_days > 0 else ", ран нет"
            return f"Тело {int(self.body)}/100{wound}."
        if activity_id == "forage_roadside":
            return (f"Припасы {int(self.supplies)}/{self.supply_cap()}. Чистыми "
                    f"+{self.activity_supply_reward(activity_id)} за {self.activity_days(definition)} д. "
                    f"Работа выгоднее, если платит больше {self.base_upkeep_per_day:.1f} в день.")
        if activity_id == "road_training":
            line = f"Путь: уровень {self.journey_level()} из {content.ROAD_TRAINING_TARGET_LEVEL}."
            if ("dodge" not in self.build.technique_ids and "source_road_dodge"
                    not in self.build.technique_progress.observed_sources):
                line += " Первый круг откроет способ изучить «Уворот»."
            return line
        if activity_id == content.FLAW_BLOCKS_ACTIVITY and self.flaw_understood:
            return "Изъян уже объяснён: повтор этой практики ничего не добавит."
        return ""

    def preparation_view(self) -> dict:
        """Три разные вещи, которые раньше читались как одна «сила».

        * **тело** — здоровье: его тратят практики и раны, оно восстановимо;
        * **выучка** — что герой умеет: уровни Пути и местного мастерства,
          они не тратятся никогда;
        * **запас** — оперативный ресурс вместилища: он и копится, и тратится
          в бою, и у него есть предел ступени.

        Панель, которая смешивает их в один столбец, заставляет игрока гадать,
        что именно вырастет от следующего круга практики.
        """
        vessel_id = self.build.vessel_id
        stored, capacity = self._preparation(vessel_id) if vessel_id else (0.0, 0.0)
        loop = self.build.loop
        masteries = [self.activity_mastery_view(row.definition_id)
                     for row in content.ACTIVITY_MASTERIES
                     if self.activity_mastery_xp.get(row.definition_id, 0.0) > 0]
        return {
            "body": {"name": "Тело", "value": int(self.body), "max": 100,
                     "injuryDays": int(self.injury_days),
                     "line": "Здоровье. Практика и раны берут отсюда."},
            "training": {"name": "Выучка",
                         "journeyLevel": int(self.journey_level()),
                         "masteries": masteries,
                         "line": "Что уже умеешь. Это не тратится."},
            "reserve": {"name": (loop.resource_name.capitalize()
                                 if loop is not None else "Запас"),
                        "vesselId": vessel_id,
                        "value": int(stored), "max": int(capacity),
                        "line": ("Оперативный запас вместилища: копится практикой, "
                                 "тратится в бою." if loop is not None
                                 else "Основание ещё не выбрано; запас держать негде.")},
        }

    def _next_activity_stage(self, definition, days_done: float) -> str:
        needed = self.activity_days(definition)
        for milestone in definition.milestones:
            threshold = needed * milestone.fraction
            if days_done < threshold - 1e-9:
                return f"Следующий этап на {int(round(threshold))}-й день: {milestone.title}."
        if definition.milestones and days_done < needed:
            return "Все промежуточные этапы пройдены; осталось завершить дело."
        return ""

    def presentation(self) -> dict:
        """Serializable snapshot for QML. No objects, no tuples, no None."""
        remaining = self.remaining_days()
        destination = self.destination or (self.x, self.y)
        activity = {}
        if self.activity is not None:
            definition = _activity(self.activity["id"])
            needed = self.activity_days(definition)
            policy = activity_schema.repeat_policy(definition.definition_id)
            activity = {"id": definition.definition_id, "name": definition.name,
                        "category": definition.category,
                        "days": needed, "daysDone": int(self.activity["days_done"]),
                        "progress": round(self.activity["days_done"] / needed, 4),
                        "nextStage": self._next_activity_stage(
                            definition, self.activity["days_done"]),
                        # Повтор виден игроку: сколько кругов пройдено и до чего
                        # практика идёт. Полоса без этого выглядит бесконечной.
                        "repeats": policy.mode != activity_schema.REPEAT_ONCE,
                        "cycle": int(self.activity.get("cycle", 0)) + 1,
                        "repeatNote": policy.note}
        return {
            "seed": self.seed,
            "day": int(self.day),
            "season": self.season,
            "paused": bool(self.paused),
            "moving": bool(self.moving),
            "expired": bool(self.expired),
            "blocked": self.blocked_by_event(),
            "ageDays": int(self.age_days),
            "ageLabel": rules.format_span(self.age_days),
            "remainingDays": int(remaining),
            "remainingLabel": rules.format_span(remaining),
            "lifespanYears": int(self.lifespan_years),
            "lifeFraction": round(max(0.0, remaining) / self.starting_remaining_days, 4),
            "player": {"x": round(self.x, 5), "y": round(self.y, 5)},
            "destination": {"x": round(destination[0], 5), "y": round(destination[1], 5),
                            "set": self.destination is not None},
            "routeWaypoints": [
                {"x": round(point[0], 5), "y": round(point[1], 5)}
                for point in self.route_waypoints
            ],
            "plannedDays": int(round(self.planned_days())),
            "plannedLabel": rules.format_span(self.planned_days()),
            "terrainKind": rules.terrain_at(
                self.x, self.y, self.map_roads, self.map_terrain_areas),
            "terrain": content.TERRAIN_LABEL[rules.terrain_at(
                self.x, self.y, self.map_roads, self.map_terrain_areas)],
            "goal": content.GOAL_LINE,
            "flawName": self._flaw_definition().name,
            "flawLine": self._flaw_definition().line,
            "build": self.build_view(),
            "development": self.development_view(),
            "vessel": self.build.vessel_view(self.breakthrough.stage_index),
            "flawRule": self.build.flaw_view(),
            "flawOffer": self.build.flaw_offer(self.flaw_offer_order),
            "body": int(self.body),
            "preparation": self.preparation_view(),
            "supplies": int(self.supplies),
            "supplyCap": int(self.supply_cap()),
            "upkeepPerDay": round(self.upkeep_per_day(), 2),
            "journey": self.journey_view(),
            "mount": bool(self.mount),
            "injuryDays": int(self.injury_days),
            "springReserve": bool(self.spring_reserve),
            "bellTrialDays": self.bell_trial_days(),
            "places": self.known_place_views(),
            "landmarks": self.landmark_views(),
            "rumors": self.rumor_views(),
            "worldChanges": self.world_change_views(),
            "people": self.actors.known_views(self.relationships),
            # Только те группы, которые герой встретил в деле, и только те
            # факты о них, которые он наблюдал сам.
            "factions": self.factions.known_views(),
            # Только уже случившееся: каталог возможных ситуаций и их
            # eligibility в проекцию не попадают никогда.
            "situations": self.situation_view(),
            "clues": [{"id": row.definition_id, "x": row.x, "y": row.y, "text": row.text}
                      for row in self.map_clues if row.definition_id in self.found_clues],
            "activity": activity,
            "activeAction": self.active_action_view(),
            "ending": self.ending,
            "endingLabel": (endings.ending(self.ending).title
                            if endings.ending(self.ending) else ""),
            "lives": self.lives_view(),
            "summary": list(self.summary),
            "bodyTempering": int(self.body_tempering),
            "meditationAttempts": int(self.meditation_attempts),
            "flawUnderstood": bool(self.flaw_understood),
            "forceComparison": self.force_comparison(),
            "combat": self.combat_view(),
            "encounters": self.available_encounter_views(),
            # Путь до первого боя целиком: шагами, с указанием, где каждый
            # лежит. Пустой список источников больше не остаётся без объяснения.
            "firstFight": self.first_fight_view(),
            "activities": self.local_activities(),
            "currentPlace": self.current_place_view(),
            "currentActivities": self.current_activities(),
            "currentMasteries": self.current_masteries(),
            "pathActivities": self.path_activities(),
            "selectedPlace": self.selected_place_view(),
            "roadEffects": self.road_effects(),
            "breakthrough": self.breakthrough_view(),
            "economy": self.economy_view(),
            "jobs": self.jobs_view(),
            "timeScale": self.time_scale,
            "buildings": self.buildings_view(),
            "shop": self.shop_view(),
            "crafting": self.crafting_view(),
            "codex": self.codex_view(),
            "notice": self.notice or {},
            "travelFeedback": dict(self.arrival_feedback),
            "zones": self.zone_views(),
            "province": self.province.view() if self.province else {},
            "visionRadius": content.VISION_RADIUS,
            "roads": [[{"x": round(point[0], 5), "y": round(point[1], 5)}
                       for point in line] for line in self.known_road_lines()],
            "trail": [{"x": round(point[0], 4), "y": round(point[1], 4)} for point in self.trail],
            "log": [f"День {day} · {text}" for day, text in self.personal_log[-8:]],
            "seenWaypoints": len(self.seen_waypoints),
            "exploredFraction": round(len(self.explored_cells) / float(EXPLORE_GRID * EXPLORE_GRID), 4),
        }

    def snapshot(self) -> dict:
        """Debug-only state dump for `.artifacts`. Never a save file."""
        return {
            "seed": self.seed,
            "day": round(self.day, 6),
            "tick_remainder": round(self.tick_remainder, 6),
            "position": [round(self.x, 6), round(self.y, 6)],
            "destination": list(self.destination) if self.destination else [],
            "age_days": round(self.age_days, 6),
            "lifespan_expectation_days": self.lifespan_expectation_days,
            "explored": len(self.explored_cells),
            "waypoints": sorted(self.seen_waypoints),
            "clues": sorted(self.found_clues),
            "opportunities": dict(self.opportunity_state),
            "world_truth": dict(self.world_truth.opportunity_status),
            "pressures": {key: row.result for key, row in self.world_truth.pressures.items()},
            "actors": self.actors.snapshot(),
            "relationships": self.relationships.snapshot(),
            "actor_telemetry": {
                "travelLegs": self.actor_travel_legs,
                "competitions": self.actor_competitions,
                "competitionsWon": self.actor_competitions_won,
                "debtsHonored": self.actor_debts_honored,
                "debtsBroken": self.actor_debts_broken,
                "debtsReleased": self.actor_debts_released,
                "pursuitEvents": self.actor_pursuit_events,
            },
            "situations": self.situations.snapshot(),
            "factions": self.factions.snapshot(),
            "economy": self.economy.snapshot(),
            "crafting": self.crafting.snapshot(),
            "jobs": self.jobs.snapshot(),
            "bought_goods": sorted(self.bought_goods),
            "pack_bonus": int(self.pack_bonus),
            "lives": self.lives.snapshot(),
            "craft_road_days": round(self.craft_road_days, 3),
            "craft_road_quality": round(self.craft_road_quality, 3),
            "economy_telemetry": {
                "day": self.economy_day,
                "shares": self.economy_shares,
                "shareUnits": self.economy_share_units,
                "purchases": self.economy_purchases,
                "deliveries": self.economy_deliveries,
                "orderUnits": self.economy_order_units,
            },
            "known_world_changes": sorted(self.knowledge.known_world_changes),
            "encounter": [self.encounter_resolved, self.encounter_choice],
            "supplies": self.supplies,
            "mount": self.mount,
            "injury_days": round(self.injury_days, 6),
            "spring_reserve": self.spring_reserve,
            "build": self.build.snapshot(),
            "breakthrough": self.breakthrough.snapshot(),
            "codexSeen": sorted(self.codex_seen),
            "known_rumors": list(self.known_rumors),
            "known_places": sorted(self.known_places),
            "finished_talks": sorted(self.finished_talks),
            "completed_activities": sorted(self.completed_activities),
            "activity_mastery_xp": {
                key: round(value, 6) for key, value in self.activity_mastery_xp.items()
            },
            "activity_completion_counts": dict(self.activity_completion_counts),
            "activity_milestones_claimed": sorted(self.activity_milestones_claimed),
            "activity_effects": sorted(self.activity_effects),
            "activity": self.activity_state_snapshot(),
            "sect_admitted": bool(self.sect_admitted),
            "meditation_attempts": self.meditation_attempts,
            "body_tempering": self.body_tempering,
            "ending": self.ending,
            "combat_result": self.combat_result,
            "combat": self.combat_checkpoint(),
            "activity_progress": {key: round(value, 6) for key, value in self.activity_progress.items()},
            "province": {
                "revision": self.province.revision,
                "layout": self.province.layout_id,
                "chunks": [row.definition.definition_id for row in self.province.chunks],
            } if self.province else {},
            "log": [list(row) for row in self.personal_log],
        }


def _activity(activity_id: str):
    return next((row for row in content.ACTIVITIES if row.definition_id == activity_id), None)
