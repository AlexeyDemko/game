"""M7 authoritative sect state: access, duties, politics and scripture custody."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional

from core.ids import new_instance_id


class SectRank(str, Enum):
    OUTSIDER = "outsider"
    GUEST = "guest"
    APPLICANT = "applicant"
    OUTER = "outer_disciple"
    INNER = "inner_disciple"


RANK_ORDER = {SectRank.OUTSIDER: 0, SectRank.GUEST: 1, SectRank.APPLICANT: 1, SectRank.OUTER: 2, SectRank.INNER: 3}
RANK_NAMES = {
    SectRank.OUTSIDER: ("Outsider", "Посторонний"), SectRank.GUEST: ("Guest", "Гость"),
    SectRank.APPLICANT: ("Applicant", "Претендент"), SectRank.OUTER: ("Outer Disciple", "Внешний ученик"),
    SectRank.INNER: ("Inner Disciple", "Внутренний ученик"),
}
RANK_PERMISSIONS = {
    SectRank.OUTSIDER: ("gate_petition", "public_healer", "public_rumors"),
    SectRank.GUEST: ("outer_yard", "guest_market", "supervised_fragment"),
    SectRank.APPLICANT: ("outer_yard", "trial_teaching", "dormitory"),
    SectRank.OUTER: ("outer_yard", "outer_library", "outer_market", "garden", "mentor_petition", "scripture_outer"),
    SectRank.INNER: ("outer_yard", "outer_library", "outer_market", "garden", "mentor_petition", "scripture_outer", "inner_library", "council_testimony"),
}


@dataclass(frozen=True)
class DutyDefinition:
    duty_id: str
    name: str
    name_ru: str
    description: str
    description_ru: str
    contribution: int
    duration_hours: int
    proof_category: str


DUTIES = {row.duty_id: row for row in (
    DutyDefinition("duty.garden_shift", "Moonwell garden shift", "Смена в саду Лунного колодца", "Tend a finite harvest and record the array draw.", "Ухаживать за конечным урожаем и записать расход формации.", 12, 8, "root"),
    DutyDefinition("duty.clinic_watch", "Infirmary watch", "Дежурство в лечебнице", "Put patients before private cultivation for one watch.", "На одну смену поставить больных выше личного совершенствования.", 10, 8, "clear_water"),
    DutyDefinition("duty.reed_route", "Reed-route patrol", "Дозор тростникового пути", "Protect the route and adapt if violence would worsen the shortage.", "Защитить путь и отступить от насилия, если оно усугубит нехватку.", 14, 12, "bend"),
)}


@dataclass(frozen=True)
class ScriptureDefinition:
    scripture_id: str
    name: str
    name_ru: str
    family_method_id: str
    grade: str
    grade_ru: str
    realm_ceiling: int
    ceiling: str
    ceiling_ru: str
    cost: int
    teacher_cores: tuple[str, ...]
    description: str
    description_ru: str


SCRIPTURES = {row.scripture_id: row for row in (
    ScriptureDefinition("scripture.verdant_reed.returning_canon", "Verdant Reed Returning Canon", "Канон Возвращающегося Зелёного Тростника", "method.five_elements.fragmented", "spirit", "духовное", 3, "Golden Core", "Золотое Ядро", 36, ("npc.shen_ru", "npc.wei_nuo"), "A complete Wood–Water cycle that restores a damaged Five-Phase root.", "Полный круг Дерева и Воды, восстанавливающий повреждённый корень Пяти Фаз."),
    ScriptureDefinition("scripture.verdant_reed.quiet_moon", "Quiet Moon Reed Turning", "Обращение Тихого Лунного Тростника", "method.yin_yang.faded_turning", "mortal", "смертное", 2, "Foundation Establishment", "Основание", 24, ("npc.mei_an", "npc.luo_sen"), "A stable medical turning, limited but safer than the faded starter leaf.", "Устойчивое лекарское обращение: ограниченное, но надёжнее стартового обрывка."),
    ScriptureDefinition("scripture.verdant_reed.rooted_sinew", "Rooted Reed Sinew Record", "Запись Укоренённых Тростниковых Сухожилий", "method.precious_body.tarnished", "mortal", "смертное", 2, "Foundation Establishment", "Основание", 24, ("npc.wei_nuo", "npc.lin_shuo"), "A Wood-aspected body record that repairs the tarnished sequence.", "Телесная запись Дерева, восстанавливающая ущербную последовательность."),
)}


@dataclass
class MembershipState:
    actor_id: int
    rank: SectRank = SectRank.OUTSIDER
    status: str = "active"
    sponsor_id: Optional[int] = None
    mentor_id: Optional[int] = None
    proofs: dict[str, dict] = field(default_factory=dict)
    contribution: int = 0
    contribution_history: list[dict] = field(default_factory=list)
    active_duty: dict = field(default_factory=dict)
    duty_history: list[dict] = field(default_factory=list)
    reputation: int = 0
    probation_until: int = 0
    joined_tick: Optional[int] = None
    oath_liability: bool = False

    @property
    def permissions(self) -> tuple[str, ...]:
        return RANK_PERMISSIONS[self.rank]


@dataclass
class DisciplineCase:
    case_id: str
    actor_id: int
    charge: str
    evidence_ids: list[str]
    status: str = "accusation"
    outcome: str = ""
    created_tick: int = 0


@dataclass
class SectFaction:
    faction_id: str
    name: str
    name_ru: str
    agenda: str
    agenda_ru: str
    support: int
    evidence_ids: list[str] = field(default_factory=list)


@dataclass
class SectState:
    sect_id: int
    stable_id: str
    name: str
    name_ru: str
    region_id: int
    philosophy: str
    doctrine: str
    transformation: str = "unresolved"
    treasury: int = 0
    facilities: dict[str, dict] = field(default_factory=dict)
    memberships: dict[int, MembershipState] = field(default_factory=dict)
    factions: dict[str, SectFaction] = field(default_factory=dict)
    discipline_cases: list[DisciplineCase] = field(default_factory=list)
    council_ids: list[int] = field(default_factory=list)
    leader_id: Optional[int] = None
    history: list[dict] = field(default_factory=list)
    garden_draw: int = 72
    public_clinic: bool = False


class SectSystem:
    """Single mutable path for membership, access, internal conflict and succession."""

    def __init__(self):
        self.states: dict[int, SectState] = {}
        self.verdant_id: Optional[int] = None
        self.last_update_tick = -1

    @property
    def verdant(self) -> Optional[SectState]:
        return self.states.get(self.verdant_id) if self.verdant_id is not None else None

    def initialize(self, world, tick: int = 0) -> None:
        if not world or not world.sects:
            return
        self.states = {}
        for index, legacy in enumerate(world.sects):
            sect_id, authored = int(legacy["id"]), index == 0
            if authored:
                legacy.update({"name": "Verdant Reed Sect", "philosophy": "Living Reed Doctrine", "speciality": "Wood/Water cultivation and healing", "character": "Orthodox"})
                self.verdant_id = sect_id
                for place in world.places:
                    if place.sect_id == sect_id:
                        place.name = "Verdant Reed Sect"
                        place.description = "A living institution divided between protection, healing duty and Reedfall's ecological cost."
                        place.access_realm = 99
            self.states[sect_id] = SectState(
                sect_id, str(legacy.get("stable_id") or new_instance_id("sect")), str(legacy.get("name")),
                "Секта Зелёного Тростника" if authored else str(legacy.get("name")), int(legacy.get("region_id", 0)),
                str(legacy.get("philosophy")), "Survive by bending, grow by rooting, repay water taken from the world." if authored else "Unstudied doctrine.",
                treasury=int(legacy.get("resources_spirit_stones", 0)),
                facilities={
                    "outer_yard": {"name": "Outer Yard", "nameRu": "Внешний двор", "available": True, "permission": "outer_yard"},
                    "infirmary": {"name": "Infirmary", "nameRu": "Лечебница", "available": True, "permission": "public_healer"},
                    "scripture_hall": {"name": "Scripture Hall", "nameRu": "Зал писаний", "available": True, "permission": "scripture_outer"},
                    "moonwell": {"name": "Moonwell Garden", "nameRu": "Сад Лунного колодца", "available": True, "permission": "garden"},
                } if authored else {},
                factions={
                    "orthodox": SectFaction("orthodox", "Orthodox Continuity", "Ортодоксальная преемственность", "Preserve array and authority.", "Сохранить формацию и власть.", 50),
                    "reform": SectFaction("reform", "Living Reed Reform", "Реформа Живого Тростника", "Reduce extraction; open clinic stocks.", "Сократить изъятие; открыть лечебные запасы.", 42),
                    "applicants": SectFaction("applicants", "Applicant Bloc", "Круг претендентов", "Use shortage politics to gain access.", "Использовать нехватку ради доступа.", 24),
                } if authored else {},
            )
        self._seed_cast(world)
        self.sync_world(world)
        self.last_update_tick = int(tick)

    def _seed_cast(self, world) -> None:
        state = self.verdant
        if not state:
            return
        cast = {getattr(npc, "authored_core_id", ""): npc for npc in world.npcs}
        for core, rank, contribution in (("npc.shen_ru", SectRank.INNER, 80), ("npc.wei_nuo", SectRank.OUTER, 28)):
            npc = cast.get(core)
            if npc:
                npc.sect_id = state.sect_id
                state.memberships[npc.id] = MembershipState(npc.id, rank, contribution=contribution, joined_tick=0)
        qiao = cast.get("npc.qiao_fen")
        shen, wei = cast.get("npc.shen_ru"), cast.get("npc.wei_nuo")
        if qiao:
            qiao.sect_id = None
            state.memberships[qiao.id] = MembershipState(qiao.id, SectRank.APPLICANT, sponsor_id=shen.id if shen else None)
        state.leader_id = shen.id if shen else None
        state.council_ids = [npc.id for npc in (shen, wei) if npc]

    def membership(self, actor_id: int, sect_id: Optional[int] = None) -> MembershipState:
        state = self.states.get(sect_id or self.verdant_id or -1)
        return state.memberships.setdefault(int(actor_id), MembershipState(int(actor_id))) if state else MembershipState(int(actor_id))

    def has_permission(self, actor_id: int, permission: str, sect_id: Optional[int] = None) -> bool:
        return permission in self.membership(actor_id, sect_id).permissions

    def petition(self, actor_id: int, tick: int, sponsor_id: Optional[int] = None) -> tuple[bool, str]:
        member = self.membership(actor_id)
        if member.rank != SectRank.OUTSIDER:
            return False, "A petition is already recorded."
        member.rank, member.sponsor_id, member.reputation = SectRank.APPLICANT, sponsor_id, member.reputation + 2
        self.verdant.history.append({"tick": tick, "type": "petition", "actorId": actor_id})
        return True, "The Trial of Three Proofs has begun; talent alone will not decide admission."

    def record_proof(self, actor_id: int, category: str, evidence_id: str, summary: str, tick: int) -> bool:
        member = self.membership(actor_id)
        if category not in {"root", "bend", "clear_water"} or member.rank not in {SectRank.APPLICANT, SectRank.GUEST} or category in member.proofs:
            return False
        member.proofs[category] = {"evidenceId": evidence_id, "summary": summary, "tick": int(tick)}
        return True

    def evaluate_admission(self, actor_id: int, tick: int) -> tuple[bool, str]:
        member = self.membership(actor_id)
        if member.rank not in {SectRank.APPLICANT, SectRank.GUEST} or set(member.proofs) != {"root", "bend", "clear_water"}:
            return False, "The council still lacks Root, Bend and Clear Water proofs."
        open_cases = [row for row in self.verdant.discipline_cases if row.actor_id == actor_id and row.status != "closed"]
        score = 30 + member.reputation + (8 if member.sponsor_id else 0) - 20 * len(open_cases)
        member.rank = SectRank.OUTER if score >= 25 else SectRank.GUEST
        member.joined_tick, member.oath_liability = int(tick), member.rank == SectRank.OUTER
        self.verdant.history.append({"tick": tick, "type": "admission", "actorId": actor_id, "rank": member.rank.value, "score": score})
        return True, "Admitted as an Outer Disciple." if member.rank == SectRank.OUTER else "Granted supervised Guest status."

    def available_duties(self, actor_id: int) -> list[dict]:
        member = self.membership(actor_id)
        return [{
            "id": duty.duty_id, "name": duty.name, "nameRu": duty.name_ru, "description": duty.description,
            "descriptionRu": duty.description_ru, "contribution": duty.contribution, "hours": duty.duration_hours,
            "eligible": RANK_ORDER[member.rank] >= 1 and not member.active_duty,
            "reason": "" if RANK_ORDER[member.rank] >= 1 and not member.active_duty else "Applicant status and no active duty required.",
        } for duty in DUTIES.values()]

    def accept_duty(self, actor_id: int, duty_id: str, tick: int) -> tuple[bool, str]:
        member, duty = self.membership(actor_id), DUTIES.get(duty_id)
        if not duty or member.active_duty or RANK_ORDER[member.rank] < 1:
            return False, "That duty is unavailable at the current rank or schedule."
        member.active_duty = {"dutyId": duty_id, "acceptedTick": tick, "workUntilTick": tick + duty.duration_hours, "dueTick": tick + duty.duration_hours + 24, "status": "active"}
        return True, f"Accepted {duty.name}; private cultivation time is committed."

    def complete_duty(self, actor_id: int, tick: int) -> tuple[bool, str]:
        member, assignment = self.membership(actor_id), self.membership(actor_id).active_duty
        if not assignment:
            return False, "No active sect duty."
        if tick < assignment["workUntilTick"]:
            return False, f"The duty still requires {assignment['workUntilTick'] - tick} hours."
        duty = DUTIES[assignment["dutyId"]]
        member.duty_history.append({**assignment, "status": "completed", "completedTick": tick, "contribution": duty.contribution})
        member.active_duty, member.contribution = {}, member.contribution + duty.contribution
        member.contribution_history.append({"tick": tick, "type": "duty", "amount": duty.contribution, "source": duty.duty_id})
        self.record_proof(actor_id, duty.proof_category, f"proof:{duty.duty_id}:{tick}", duty.name, tick)
        return True, f"Duty completed; {duty.contribution} contribution recorded against a real need."

    def choose_mentor(self, actor_id: int, mentor, relationships, tick: int) -> tuple[bool, str]:
        member = self.membership(actor_id)
        if "mentor_petition" not in member.permissions or not mentor or not mentor.is_alive:
            return False, "Outer access and a living teacher are required."
        relation = relationships.get_relationship(actor_id, mentor.id)
        trusted = relation and (relation.axes.get("trust", 0) >= 12 or relation.axes.get("respect", 0) >= 15)
        if not trusted and not (mentor.authored_core_id == "npc.shen_ru" and (member.reputation >= 5 or member.sponsor_id == mentor.id)):
            return False, "The teacher requires trust, respect or institutional sponsorship."
        member.mentor_id = mentor.id
        member.contribution_history.append({"tick": tick, "type": "mentor", "mentorId": mentor.id, "amount": 0})
        return True, f"{mentor.name} accepted a conditional teaching relationship."

    def scripture_projection(self, actor_id: int, engine) -> list[dict]:
        member = self.membership(actor_id)
        mentor = engine.get_npc_by_id(member.mentor_id) if member.mentor_id else None
        result = []
        for row in SCRIPTURES.values():
            reasons = []
            if row.family_method_id != engine.player.cultivation_method.definition_id: reasons.append("Cultivation family mismatch.")
            if "scripture_outer" not in member.permissions: reasons.append("Outer-library permission required.")
            if not mentor or mentor.authored_core_id not in row.teacher_cores: reasons.append("A compatible accepted teacher is required.")
            if member.contribution < row.cost: reasons.append(f"Requires {row.cost} contribution.")
            result.append({"id": row.scripture_id, "name": row.name, "nameRu": row.name_ru, "grade": row.grade, "gradeRu": row.grade_ru, "ceiling": row.ceiling, "ceilingRu": row.ceiling_ru, "description": row.description, "descriptionRu": row.description_ru, "cost": row.cost, "compatible": row.family_method_id == engine.player.cultivation_method.definition_id, "eligible": not reasons, "reasons": reasons})
        return result

    def study_scripture(self, actor_id: int, scripture_id: str, engine, tick: int) -> tuple[bool, str]:
        definition = SCRIPTURES.get(scripture_id)
        row = next((item for item in self.scripture_projection(actor_id, engine) if item["id"] == scripture_id), None)
        if not definition or not row or not row["eligible"]:
            return False, "; ".join((row or {}).get("reasons", [])) or "Unknown scripture."
        member, method = self.membership(actor_id), engine.player.cultivation_method
        method.previous_scriptures.append({"scriptureId": method.scripture_id, "name": method.scripture_name, "grade": method.scripture_grade, "ceiling": method.realm_ceiling, "leftTick": tick})
        method.scripture_id, method.scripture_name, method.scripture_name_ru = definition.scripture_id, definition.name, definition.name_ru
        method.scripture_grade, method.realm_ceiling = definition.grade, definition.realm_ceiling
        method.realm_ceiling_name, method.realm_ceiling_name_ru = definition.ceiling, definition.ceiling_ru
        method.scripture_integrity, method.scripture_provenance = 1.0, f"Supervised Scripture Hall copy at tick {tick}."
        method.chapter_states["sect_restoration"] = "integrated"
        member.contribution -= definition.cost
        member.contribution_history.append({"tick": tick, "type": "scripture_copy", "amount": -definition.cost, "scriptureId": scripture_id})
        return True, f"The damaged root was safely restored as {definition.name}; previous choices remain yours."

    def open_discipline_case(self, actor_id: int, charge: str, evidence_ids: list[str], tick: int) -> DisciplineCase:
        case = DisciplineCase(new_instance_id("case"), actor_id, charge, list(evidence_ids), created_tick=tick)
        self.verdant.discipline_cases.append(case)
        return case

    def resolve_discipline_case(self, case_id: str, outcome: str, tick: int) -> bool:
        case = next((row for row in self.verdant.discipline_cases if row.case_id == case_id), None)
        if not case or not case.evidence_ids or case.status == "closed": return False
        case.status, case.outcome = "closed", outcome
        member = self.membership(case.actor_id)
        if outcome == "expulsion": member.rank, member.status, member.oath_liability = SectRank.OUTSIDER, "expelled", True
        elif outcome == "probation": member.probation_until, member.reputation = tick + 720, member.reputation - 12
        elif outcome == "restitution": member.contribution = max(0, member.contribution - 10)
        return True

    def apply_council_outcome(self, outcome: str, evidence_ids: list[str], tick: int) -> tuple[bool, str]:
        state = self.verdant
        if state.transformation != "unresolved": return False, "The council outcome is already part of the world."
        if outcome == "reform": state.transformation, state.public_clinic, state.garden_draw = "reformed", True, 48
        elif outcome == "orthodox": state.transformation, state.public_clinic, state.garden_draw = "fortified", False, 82
        elif outcome == "split": state.transformation, state.public_clinic, state.garden_draw = "divided", True, 34
        else: return False, "Unknown council outcome."
        state.history.append({"tick": tick, "type": "council_outcome", "outcome": outcome, "evidenceIds": list(evidence_ids)})
        return True, f"Verdant Reed became {state.transformation}; extraction, access and loyalties changed."

    def leave(self, actor_id: int, tick: int) -> tuple[bool, str]:
        member = self.membership(actor_id)
        member.rank, member.status, member.oath_liability, member.active_duty = SectRank.OUTSIDER, "withdrawn" if RANK_ORDER[member.rank] < 2 else "left", RANK_ORDER[member.rank] >= 2, {}
        self.verdant.history.append({"tick": tick, "type": "departure", "actorId": actor_id})
        return True, "You left; relationships and knowledge remain, while sect property and oath restrictions do not vanish."

    def update(self, tick: int, world) -> list[dict]:
        if tick <= self.last_update_tick: return []
        self.last_update_tick, events, state = tick, [], self.verdant
        if not state: return events
        for member in state.memberships.values():
            duty = member.active_duty
            if duty and tick > duty["dueTick"]:
                definition = DUTIES[duty["dutyId"]]
                member.duty_history.append({**duty, "status": "failed", "resolvedTick": tick})
                member.active_duty, member.reputation = {}, member.reputation - 6
                events.append({"event_type": "sect_duty_failed", "message": f"A promised {definition.name} passed unresolved; another disciple covered it at a cost.", "data": {"actor_id": member.actor_id, "sect_id": state.sect_id, "cause_ids": [duty["dutyId"]]}})
        leader = next((npc for npc in world.npcs if npc.id == state.leader_id and npc.is_alive), None)
        if not leader:
            candidates = [npc for npc in world.npcs if npc.is_alive and npc.id in state.council_ids]
            successor = max(candidates, key=lambda npc: self.membership(npc.id).reputation + self.membership(npc.id).contribution, default=None)
            old_id, state.leader_id = state.leader_id, successor.id if successor else None
            if old_id is not None:
                events.append({"event_type": "sect_succession", "message": f"Verdant Reed's living council named {successor.name if successor else 'no successor'} after a recorded vacancy.", "data": {"sect_id": state.sect_id, "leader_id": state.leader_id, "cause_ids": [f"leader_absent:{old_id}"]}})
        self.sync_world(world)
        return events

    def sync_world(self, world) -> None:
        for legacy in world.sects:
            state = self.states.get(int(legacy["id"]))
            if state:
                legacy.update({"name": state.name, "stable_id": state.stable_id, "philosophy": state.philosophy, "resources_spirit_stones": state.treasury, "leader_id": state.leader_id, "leader_name": next((npc.name for npc in world.npcs if npc.id == state.leader_id), "Vacant"), "transformation": state.transformation})

    def projection(self, actor_id: int, world, language: str = "ru") -> dict:
        state, member, ru = self.verdant, self.membership(actor_id), language == "ru"
        if not state: return {}
        mentor = next((npc for npc in world.npcs if npc.id == member.mentor_id), None)
        proof_names = {"root": "Корень", "bend": "Изгиб", "clear_water": "Чистая вода"}
        return {
            "id": state.sect_id, "name": state.name_ru if ru else state.name, "philosophy": state.doctrine,
            "transformation": state.transformation, "rank": member.rank.value, "rankName": RANK_NAMES[member.rank][1 if ru else 0],
            "status": member.status, "permissions": list(member.permissions), "contribution": member.contribution,
            "reputation": member.reputation, "proofs": [{"id": key, "name": proof_names.get(key, key) if ru else key.replace("_", " ").title(), **value} for key, value in member.proofs.items()],
            "proofCount": len(member.proofs), "mentor": mentor.name if mentor else "", "activeDuty": dict(member.active_duty),
            "duties": self.available_duties(actor_id), "facilities": [dict(value, id=key) for key, value in state.facilities.items()],
            "factions": [{"id": row.faction_id, "name": row.name_ru if ru else row.name, "agenda": row.agenda_ru if ru else row.agenda, "knownEvidence": len(row.evidence_ids)} for row in state.factions.values()],
            "disciplineCases": len([row for row in state.discipline_cases if row.status != "closed"]), "publicClinic": state.public_clinic,
            "gardenDraw": state.garden_draw, "canPetition": member.rank == SectRank.OUTSIDER,
            "canEvaluate": member.rank in {SectRank.APPLICANT, SectRank.GUEST} and len(member.proofs) == 3,
            "canLeave": member.rank != SectRank.OUTSIDER,
        }
