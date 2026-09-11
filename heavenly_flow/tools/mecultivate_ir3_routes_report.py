"""IR3: two different routes from the real start to the first Tempering.

Both routes use the public commands of the running game: activities, jobs,
map orders, technique study, vessel choice and the breakthrough.  There is no
teleport, no granted technique, no debug supply and no disabled upkeep.  Map
orders go to coordinates the player can see: the centre of a verified rumour
and then the settlement marker that the walk revealed.

* ``body`` — the life starts at home: stance, the training duel and Block,
  the flaw diagnosis, bones and stone carrying; then the road to the city and
  paid work there feed the trial.
* ``mentor`` — work first: the road to the city, the porter's job, the
  physician's examination and a vessel he names; the job itself opens a way to
  learn Dodge.  The vessel is the one that answers the flaw.

``home`` is the diagnostic route Codex measured first: bones at home with
foraging as the only income.  It reaches Tempering too, and shows why the
paid work matters: about half of its active days only gather food.

Neither route touches the Bell or the fishing jobs.  Known IR4 decisions are
answered by an explicit table; any other decision stops the report.
"""
from __future__ import annotations

import copy
import json
from statistics import mean

from core.mecultivate import breakthroughs, combat, encounters
from core.mecultivate import prototype_content as content
from core.mecultivate.savegame import decode_state, encode_state
from tools.mecultivate_ir3_report import start

FLAWS = ("empty_qi_sea", "torn_meridians", "devouring_blood")
# The only decisions a route may meet, with the answer written down.  An
# unknown decision is a failure of the report, not a coin toss.
KNOWN_CHOICES = {"choice_teacher_regime": "regime_keep", "road_washed_ford": "ford_wait"}
FOOD_MARGIN = 4
FISHING_JOBS = ("reed_job_nets", "reed_job_night", "reed_job_wharf", "reed_job_salting")


def definition(activity_id: str):
    return next(row for row in content.ACTIVITIES if row.definition_id == activity_id)


class Route:
    """One life driven by commands, with an optional save/load mid-way."""

    def __init__(self, flaw: str, clone_at_day: float | None = None):
        self.state = start(flaw)
        self.flaw = flaw
        self.clone_at_day = clone_at_day
        self.cloned = False
        self.steps: list[dict] = []
        self.days: dict[str, float] = {}
        self.choices: list[str] = []

    # ----------------------------------------------------------------- time
    def _maybe_clone(self) -> None:
        if (self.clone_at_day is not None and not self.cloned
                and self.state.day >= self.clone_at_day):
            self.state = decode_state(copy.deepcopy(encode_state(self.state)))
            self.cloned = True

    def run(self, predicate, limit: int = 12000) -> None:
        for _ in range(limit):
            self._maybe_clone()
            state = self.state
            if predicate():
                return
            if state.blocked_by_event():
                notice = state.notice or {}
                situation = notice.get("situationId", "")
                if notice.get("kind") == "breakthrough":
                    assert state.resolve_decision(breakthroughs.PHASE_CONTINUE)
                elif situation in KNOWN_CHOICES:
                    assert state.resolve_decision(KNOWN_CHOICES[situation]), notice
                    self.choices.append(situation)
                elif not notice.get("choices"):
                    state.dismiss_notice()
                else:
                    raise AssertionError(f"Unscripted decision on day {state.day}: {notice}")
            state.set_paused(False)
            state.advance(.25)
        raise AssertionError("Route exceeded its time budget")

    def note(self, step: str, detail: str = "") -> None:
        state = self.state
        self.steps.append({"day": round(state.day, 2), "step": step, "detail": detail,
                           "supplies": int(state.supplies), "body": int(state.body)})

    # ------------------------------------------------------------- commands
    def activity(self, activity_id: str, until=None) -> None:
        before = self.state.day
        assert self.state.start_activity(activity_id), (
            activity_id, self.state._activity_verdict(definition(activity_id)).text)
        self.run(lambda: self.state.activity is None or (until is not None and until()))
        if self.state.activity is not None:
            self.state.stop_activity()
        self.days[activity_id] = self.days.get(activity_id, 0.0) + self.state.day - before

    def travel(self, x: float, y: float) -> None:
        before = self.state.day
        assert self.state.set_destination(x, y)
        self.run(lambda: not self.state.moving)
        self.days["road"] = self.days.get("road", 0.0) + self.state.day - before

    def go_to_city(self) -> None:
        state = self.state
        if "rumor_rivergate_city" not in state.knowledge.verified_rumors:
            self.activity("ask_city_reed")
        rumor = next(row for row in state.rumor_views() if row["id"] == "rumor_rivergate_city")
        # Road food is the game's own estimate for this order, plus a margin.
        while self.state.supplies < self.state.estimate_supplies_to(
                rumor["areaX"], rumor["areaY"]) + 2 * FOOD_MARGIN:
            self.activity("forage_roadside")
        self.note("в дорогу", "припасы на дорогу собраны")
        self.travel(rumor["areaX"], rumor["areaY"])
        place = next(row for row in self.state.known_place_views()
                     if row["id"] == "rivergate_city")
        self.travel(place["x"], place["y"])
        assert self.state.current_place_view().get("id") == "rivergate_city"
        self.note("город", "Нефритовая Переправа найдена по слуху")

    def work(self, job_id: str, until) -> None:
        before = self.state.day
        assert self.state.start_job(job_id).ok
        self.run(until)
        self.state.stop_job()
        self.days["job"] = self.days.get("job", 0.0) + self.state.day - before

    def feed_trial_by_work(self) -> None:
        need = breakthroughs.trial_food(self.state)
        self.work("city_job_porter", lambda: self.state.supplies >= need + FOOD_MARGIN)
        self.note("еда на испытание", f"нужно {need}, есть {self.state.supplies}")

    def temper(self) -> dict:
        state = self.state
        if state.body < 70:
            self.activity("tend_wounds")
        readiness = [(row["id"], row["met"], row["evidence"])
                     for group in breakthroughs.readiness(state) for row in group["requirements"]]
        assert all(met for _, met, _ in readiness), readiness
        aids = tuple(row["id"] for row in breakthroughs.available_aids(state)
                     if row["available"] and row["id"] == "aid_insight")
        before = state.hero_stats()
        lifespan = state.lifespan_expectation_days
        start_day = state.day
        result = state.begin_breakthrough(aids)
        assert result.ok, result.text
        self.run(lambda: self.state.breakthrough.attempt is None)
        state = self.state
        assert state.breakthrough.stage_index == 1, state.breakthrough.history
        self.days["trial"] = state.day - start_day
        self.note("Закалка", "ступень пройдена")
        return {"before": before, "after": state.hero_stats(), "aids": list(aids),
                "extraLifeDays": round(state.lifespan_expectation_days - lifespan),
                "knownRisk": state.breakthrough.history[-1]["knownRisk"]}

    # -------------------------------------------------------------- summary
    def summary(self, tempering: dict) -> dict:
        state = self.state
        active = max(1.0, state.day)
        assert state.hungry_days_total == 0, state.hungry_days_total
        assert "bell_trial" not in state.activity_completion_counts
        assert all(state.jobs.level(job_id) == 0 for job_id in FISHING_JOBS)
        return {
            "flaw": self.flaw,
            "vessel": state.build.vessel_id,
            "techniques": list(state.build.technique_ids),
            "temperingDay": round(state.day, 2),
            "supplies": int(state.supplies),
            "hungryDays": state.hungry_days_total,
            "days": {key: round(value, 1) for key, value in sorted(self.days.items())},
            "forageShare": round(self.days.get("forage_roadside", 0.0) / active, 3),
            "workShare": round(self.days.get("job", 0.0) / active, 3),
            "choices": self.choices,
            "tempering": tempering,
            "steps": self.steps,
        }


def mentor_vessel(state) -> str:
    """The physician's vessel that answers this flaw; else one that is allowed."""
    flaw = state.build.flaw_id
    rows = [state.build.describe_pair(flaw, vessel_id) for vessel_id in ("dantian", "blood")]
    allowed = [row for row in rows if row["allowed"] and row["vessel"] in state.build.found_vessels]
    allowed.sort(key=lambda row: (not row["answersFlaw"], row["strained"]))
    return allowed[0]["vessel"]


def route_body(flaw: str, clone_at_day: float | None = None) -> tuple[Route, dict]:
    route = Route(flaw, clone_at_day)
    route.activity("body_conditioning")
    route.note("стойка", f"уровень {route.state.conditioning_level}")
    state = route.state
    assert state.begin_encounter("training_duel").ok
    assert state.start_combat("balanced", "defeat", ())
    assert state.complete_combat_replay() and state.close_combat()
    assert route.state.study_technique_source("source_block").ok
    route.note("учебный бой и Блок", route.state.combat_result)
    route.activity("study_body_limits")
    assert route.state.choose_vessel("bones").ok
    route.note("диагноз и основание", route.state.flaw_guide_line())
    # One order: the practice repeats by itself until the limit or until the
    # food for the next circle runs out, and says which of the two stopped it.
    route.activity("stone_carry")
    route.note("носить камни",
               route.state._activity_current_result(definition("stone_carry")))
    route.go_to_city()
    route.feed_trial_by_work()
    return route, route.summary(route.temper())


def route_mentor(flaw: str, clone_at_day: float | None = None) -> tuple[Route, dict]:
    route = Route(flaw, clone_at_day)
    route.go_to_city()
    route.work("city_job_porter", lambda: route.state.jobs.level("city_job_porter") >= 2)
    assert "source_porter_dodge" in route.state.build.technique_progress.observed_sources
    route.note("носильщик, уровень 2", "открыт способ изучить «Уворот»")
    route.activity("city_physician")
    vessel_id = mentor_vessel(route.state)
    assert route.state.choose_vessel(vessel_id).ok
    route.note("осмотр и основание", vessel_id)
    assert route.state.study_technique_source("source_porter_dodge").ok
    route.note("Уворот изучен", "")
    route.feed_trial_by_work()
    tempering = route.temper()
    state = route.state
    # The first fight of this life happens after Tempering and uses its stats.
    assert state.begin_encounter("training_duel").ok
    assert state.start_combat("balanced", "defeat", ("dodge",))
    assert state.complete_combat_replay() and state.close_combat()
    route.note("учебный бой после Закалки", state.combat_result)
    tempering["fightHeroMaxHp"] = state.combat_record.get("heroMaxHp")
    assert tempering["fightHeroMaxHp"] == int(tempering["after"]["hp"]), state.combat_record
    return route, route.summary(tempering)


def route_home(flaw: str, clone_at_day: float | None = None) -> tuple[Route, dict]:
    """Codex's first measurement, kept as a diagnostic: food only from foraging."""
    route = Route(flaw, clone_at_day)
    route.activity("study_body_limits")
    assert route.state.choose_vessel("bones").ok
    route.activity("stone_carry")
    need = breakthroughs.trial_food(route.state)
    while route.state.supplies < need + FOOD_MARGIN:
        route.activity("forage_roadside")
    return route, route.summary(route.temper())


def same_seed_matrix(before: dict, after: dict, seeds: int = 30) -> list[dict]:
    """The same enemy and the same 30 seeds before and after Tempering."""
    rows = []
    build = start().build
    for stats in (before, after):
        outcomes = []
        for index in range(seeds):
            _, outcome, _, _ = combat.resolve_fight(
                seed=f"ir3-routes-{index}", build=build, hero_stats=stats,
                enemy_profile=encounters.profile("defender"), encounter_id="comparison",
                stance_id="balanced", objective_id="defeat", prepared_ids=(),
                safe_training=True)
            outcomes.append(outcome)
        rows.append({"wins": sum(row.success for row in outcomes),
                     "turns": round(mean(row.turns for row in outcomes), 2),
                     "remainingHp": round(mean(row.hero_hp for row in outcomes), 2)})
    return rows


def main() -> dict:
    report = {"body": [], "mentor": [], "home": []}
    for flaw in FLAWS:
        for name, builder in (("body", route_body), ("mentor", route_mentor),
                              ("home", route_home)):
            _, row = builder(flaw)
            row["matrix"] = same_seed_matrix(row["tempering"]["before"],
                                             row["tempering"]["after"])
            report[name].append(row)
    return report


if __name__ == "__main__":
    data = main()
    for name in ("body", "mentor", "home"):
        for row in data[name]:
            print(f"{name:6} {row['flaw']:15} vessel={row['vessel']:7} "
                  f"tempering={row['temperingDay']:6} forage={row['forageShare']:.2f} "
                  f"work={row['workShare']:.2f} hungry={row['hungryDays']} "
                  f"defender wins {row['matrix'][0]['wins']}→{row['matrix'][1]['wins']}/30")
    print(json.dumps(data, ensure_ascii=False, indent=1))
    print("Трассы проходят командами игры. Интерес и ручная приёмка не проверены.")
