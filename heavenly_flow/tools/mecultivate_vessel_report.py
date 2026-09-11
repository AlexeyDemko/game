"""Three deterministic vessel scenarios, without Qt and without a human.

    python -m tools.mecultivate_vessel_report
    python -m tools.mecultivate_vessel_report --scenario bones

Each scenario plays one pair from the B2 manual list — Пустое море + кости,
Разорванные меридианы + даньтянь, Самопожирающая кровь + кровь — and records
**what the player did**, not how large a number became.  The comparison table at
the end exists to answer the stop gate of B2: if the three builds differ only by
a coefficient, the profiles would be identical in kind and different only in
magnitude, and that is visible here at a glance.
"""

from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass, field
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from core.mecultivate import prototype_content as content  # noqa: E402
from core.mecultivate import situations  # noqa: E402
from core.mecultivate.prototype_state import PrototypeState  # noqa: E402

STEP = 1.0
SAFETY_DAYS = 900.0


@dataclass
class Profile:
    """Счётчик действий игрока, а не результатов."""

    name: str
    flaw: str
    vessel: str
    travel_days_road: int = 0
    travel_days_offroad: int = 0
    cultivation_days: int = 0
    talks: int = 0
    interrupts: int = 0
    stokes: int = 0
    qi_channels: int = 0
    fights: int = 0
    notes: list[str] = field(default_factory=list)

    def signature(self) -> tuple[str, ...]:
        """Какие роды действий вообще были. Это и есть «различие действиями»."""
        used = []
        for key in ("travel_days_road", "travel_days_offroad", "cultivation_days",
                    "talks", "interrupts", "stokes", "qi_channels", "fights"):
            if getattr(self, key):
                used.append(key)
        return tuple(used)


def _clear(state: PrototypeState) -> None:
    # Свободный случай тоже останавливает мир. Сценарий отвечает исходом по
    # умолчанию: он измеряет разницу оснований, а не мастерство решений.
    notice = state.notice or {}
    if notice.get("kind") == "situation":
        definition = situations.situation(notice.get("situationId", ""))
        if definition is not None:
            state.resolve_decision(situations.fallback_choice(definition, state).choice_id)
    state.dismiss_notice()
    state.set_paused(False)


def _step(state: PrototypeState, profile: Profile) -> None:
    from core.mecultivate import prototype_rules as rules

    if state.moving:
        if rules.terrain_at(state.x, state.y) == "road":
            profile.travel_days_road += 1
        else:
            profile.travel_days_offroad += 1
    elif state.activity is not None:
        definition = next(row for row in content.ACTIVITIES
                          if row.definition_id == state.activity["id"])
        if state.activity_kind(definition) == "cultivation":
            profile.cultivation_days += 1
    state.advance(STEP)


def _travel(state: PrototypeState, profile: Profile, x: float, y: float) -> None:
    _clear(state)
    state.set_destination(x, y)
    while state.moving and state.day < SAFETY_DAYS:
        if state.blocked_by_event():
            if (state.notice or {}).get("kind") != "situation":
                return
            _clear(state)
        if state.paused:
            _clear(state)
        _step(state, profile)


def _work(state: PrototypeState, profile: Profile, activity_id: str,
          days: float | None = None) -> None:
    _clear(state)
    if not state.start_activity(activity_id):
        profile.notes.append(f"занятие {activity_id} недоступно на {int(state.day)}-й день")
        return
    spent = 0.0
    while state.activity is not None and state.day < SAFETY_DAYS:
        if state.blocked_by_event():
            if (state.notice or {}).get("kind") != "situation":
                return
            _clear(state)
        if state.paused:
            _clear(state)
        _step(state, profile)
        spent += STEP
        if days is not None and spent >= days:
            state.stop_activity()
            profile.interrupts += 1
            return


def _work_board(state: PrototypeState, profile: Profile, job_id: str,
                level: int) -> None:
    """Отстоять на доске работ до уровня. Работу не прерывают — с неё уходят."""
    _clear(state)
    if not state.start_job(job_id).ok:
        profile.notes.append(f"работа {job_id} недоступна на {int(state.day)}-й день")
        return
    while state.jobs.level(job_id) < level and state.day < SAFETY_DAYS:
        if state.blocked_by_event():
            if (state.notice or {}).get("kind") != "situation":
                break
            _clear(state)
        if state.paused:
            _clear(state)
        _step(state, profile)
    state.stop_job()


def _prepare(seed: str, flaw_id: str) -> PrototypeState:
    """Изъян выбирается сразу, основание — только когда мир его покажет.

    Содержание объявлено нулевым. Отчёт меряет, по-разному ли играются три
    сборки, а не на что герой живёт: с настоящим содержанием каждый сценарий
    большую часть длины стоял бы на доске работ, и разницу между костями,
    даньтянем и кровью стало бы не видно за одинаковой работой.
    """
    state = PrototypeState(seed=seed, upkeep_per_day=0.0)
    state.choose_flaw(flaw_id)
    _clear(state)
    return state


def _take_vessel(state: PrototypeState, profile: Profile, vessel_id: str) -> None:
    result = state.choose_vessel(vessel_id)
    if not result.ok:
        profile.notes.append(f"основание {vessel_id} недоступно: {result.reason_code}")


def _resolve_fight(state: PrototypeState, profile: Profile) -> None:
    if not state.resolve_encounter("fight"):
        return
    if not state.start_combat("balanced", "defeat", ()):
        profile.notes.append("подготовка к бою не завершена")
        return
    state.complete_combat_replay()
    state.close_combat()
    profile.fights += 1


def scenario_bones(seed: str = "b2b-bones") -> tuple[PrototypeState, Profile]:
    """Пустое море + кости: идти трудным путём и принимать удары."""
    profile = Profile("кости", "empty_qi_sea", "bones")
    state = _prepare(seed, "empty_qi_sea")

    _travel(state, profile, 0.500, 0.580)          # каменоломня по дороге
    _work(state, profile, "talk_quarry")           # каменотёсы показывают кости
    profile.talks += 1
    _work(state, profile, "quarry_shift")          # дальняя дорога требует еды
    _take_vessel(state, profile, "bones")
    _travel(state, profile, 0.432, 0.455)          # северная дорога, засада
    if state.blocked_by_event():
        _resolve_fight(state, profile)              # рана станет рубцом
    _travel(state, profile, 0.330, 0.252)          # конец дороги
    _travel(state, profile, 0.232, 0.206)          # холмы кормят закалку
    _travel(state, profile, 0.212, 0.186)          # монастырь
    _work(state, profile, "bell_trial", days=60)
    return state, profile


def scenario_dantian(seed: str = "b2b-dantian") -> tuple[PrototypeState, Profile]:
    """Разорванные меридианы + даньтянь: сидеть в месте силы и прерываться."""
    profile = Profile("даньтянь", "torn_meridians", "dantian")
    state = _prepare(seed, "torn_meridians")

    _work(state, profile, "talk_reed_bay")
    profile.talks += 1
    # Подготовить длинный восточный путь: припасы даёт доска работ Заводи.
    _work_board(state, profile, "reed_job_nets", 4)
    # Меридианы рвутся от непрерывности, поэтому дорога тоже идёт участками.
    for point in ((0.446, 0.612), (0.556, 0.534), (0.610, 0.482),
                  (0.664, 0.486), (0.716, 0.482), (0.780, 0.470)):
        _travel(state, profile, *point)
        state.stop_travel()
        profile.interrupts += 1
    _take_vessel(state, profile, "dantian")        # источник показал даньтянь
    for _ in range(3):                             # рвать непрерывность нарочно
        _clear(state)
        if not state.start_activity("absorb_spring"):
            break
        spent = 0.0
        channelled = False
        while state.activity is not None and spent < 40.0 and state.day < SAFETY_DAYS:
            if state.blocked_by_event():
                break
            if state.paused:
                _clear(state)
            _step(state, profile)
            spent += STEP
            # Запас существует, чтобы его тратить, а не смотреть на него.
            if not channelled and state.build.loop.stored >= 20:
                if state.channel_qi().ok:
                    profile.qi_channels += 1
                channelled = True
        if state.activity is not None:
            state.stop_activity()
            profile.interrupts += 1
    return state, profile


def scenario_blood(seed: str = "b2b-blood") -> tuple[PrototypeState, Profile]:
    """Самопожирающая кровь + кровь: разжечь и потратить в тот же переход."""
    profile = Profile("кровь", "devouring_blood", "blood")
    state = _prepare(seed, "devouring_blood")

    _travel(state, profile, 0.500, 0.580)          # припасы каменоломни
    _work(state, profile, "quarry_shift")
    _travel(state, profile, 0.432, 0.455)          # засада: в драке видно кровь
    if state.blocked_by_event():
        _resolve_fight(state, profile)
    _take_vessel(state, profile, "blood")
    _clear(state)
    if state.stoke_blood().ok:                     # разжечь прямо перед делом
        profile.stokes += 1
    _clear(state)
    if state.stoke_blood().ok:
        profile.stokes += 1
    _travel(state, profile, 0.410, 0.408)
    return state, profile


SCENARIOS = {
    "bones": scenario_bones,
    "dantian": scenario_dantian,
    "blood": scenario_blood,
}


def describe(state: PrototypeState, profile: Profile) -> list[str]:
    vessel = state.build.vessel_view()
    rule = state.build.flaw_view()
    return [
        f"{profile.name}: {profile.flaw} + {profile.vessel}",
        f"  дней прожито: {int(state.day)}   тело: {state.body}   припасы: {state.supplies}",
        f"  ресурс «{vessel.get('resource', '—')}»: {vessel.get('stored', 0)}"
        f"   рубцов: {vessel.get('scars', 0)}   дней производства: {vessel.get('producedDays', 0)}",
        f"  дорога/бездорожье: {profile.travel_days_road}/{profile.travel_days_offroad}"
        f"   культивация: {profile.cultivation_days}   разговоры: {profile.talks}",
        f"  прерываний: {profile.interrupts}   разжиганий: {profile.stokes}"
        f"   пусков Ци: {profile.qi_channels}   боёв: {profile.fights}",
        f"  правило изъяна: {rule}",
        f"  профиль действий: {', '.join(profile.signature())}",
    ]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--scenario", choices=sorted(SCENARIOS))
    args = parser.parse_args()

    names = [args.scenario] if args.scenario else ["bones", "dantian", "blood"]
    print("MeCultivate · три сценария вместилищ (B2b)\n")
    signatures = {}
    for name in names:
        state, profile = SCENARIOS[name]()
        print("\n".join(describe(state, profile)))
        print()
        signatures[name] = profile.signature()

    if len(signatures) > 1:
        print("Профили действий")
        for name, signature in signatures.items():
            print(f"  {name:<8} {', '.join(signature)}")
        unique = len({tuple(sorted(row)) for row in signatures.values()})
        print(f"\nразличных профилей: {unique} из {len(signatures)}")
        return 0 if unique == len(signatures) else 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
