"""IR4: измеренная трасса событий от обычного старта.

Отчёт отвечает на один вопрос: случается ли жизнь во время занятий сама, из
обычной игры, и какой ценой. Он ведёт героя теми же публичными командами, что
и игрок — работа места, закалка тела, практика, дорога, разбор места — и
записывает каждое событие: в какой день, в какой форме, что оно дало и
остановило ли оно мир.

Трасса падает, если:

* за весь заход не случилось ни одной короткой записи или ни одной
  возможности — значит, содержание объявлено, но игроку не досталось;
* короткая запись или открытая возможность остановила мир;
* модальных прерываний занятия оказалось больше объявленного бюджета;
* открытая возможность после сохранения перестала быть доступной.

Отчёт не доказывает, что события приятны: это видно только в живой игре. Он
доказывает, что они происходят, стоят названного и не мешают выбранному делу.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from core.mecultivate import prototype_content as content  # noqa: E402
from core.mecultivate import savegame, situations  # noqa: E402
from core.mecultivate.prototype_state import PrototypeState  # noqa: E402

SEED = "mecultivate-static-lowland"

FORM_NAMES = {
    situations.FORM_RECORD: "запись",
    situations.FORM_OPPORTUNITY: "возможность",
    situations.FORM_CHOICE: "выбор",
}

# Возможности стоят за настоящим прогрессом: за выучкой каменотёса, за
# изученным приёмом, за дорогой в город. Поэтому трасса идёт не по кругу
# одинаковых дней, а по тем же вехам, что и игрок.
QUARRY_MASTERY_LEVEL = 2
FIRST_TECHNIQUE_SOURCE = "source_road_dodge"

# Дела, которые сами открывают способ изучения приёма. Трасса их обходит не
# из вредности: показ каменотёса существует ровно для того, кто до этого
# движения сам не дошёл, и проверять его нужно на таком герое.
SELF_TAUGHT = frozenset({"quarry_wedge_rhythm", "quarry_resonance_drill"})

class TraceError(RuntimeError):
    """Шаг трассы не дал того, что обещал."""


class Trace:
    """Один заход: ведёт героя, отвечает миру и записывает каждое событие."""

    def __init__(self, state: PrototypeState) -> None:
        self.state = state
        self.seen = len(state.situations.history)
        self.timeline: list[dict] = []
        self.taken: list[str] = []

    # --------------------------------------------------------------- мир

    def clear(self) -> None:
        self.state.dismiss_notice()
        self.state.set_paused(False)

    def answer(self) -> None:
        """Ответить на модальную карточку исходом по умолчанию."""
        state = self.state
        notice = state.notice or {}
        if notice.get("kind") == "situation":
            definition = situations.situation(notice.get("situationId", ""))
            if definition is not None:
                state.resolve_decision(
                    situations.fallback_choice(definition, state).choice_id)
        elif notice.get("kind") == "encounter":
            state.resolve_encounter("avoid")
        elif notice.get("choices"):
            enabled = [row for row in notice["choices"] if row.get("enabled", True)]
            if enabled:
                state.resolve_decision(enabled[0]["id"])
        self.clear()

    def collect(self) -> None:
        """Записать новые события и проверить, что тихие формы никого не держат."""
        state = self.state
        for row in state.situations.history[self.seen:]:
            definition = situations.situation(row["situation"])
            if definition is None:
                continue
            if definition.form in situations.QUIET_FORMS and state.notice is not None:
                raise TraceError(
                    f"{definition.definition_id}: тихая форма остановила мир")
            self.timeline.append({
                "day": row["day"],
                "id": definition.definition_id,
                "form": definition.form,
                "context": definition.context,
                "result": row["result"],
                "title": definition.title,
            })
        self.seen = len(state.situations.history)

    def take_ripe_offers(self) -> None:
        """Игрок берёт возможность не в тот же миг, а когда дошли руки."""
        for row in situations.open_offers(self.state):
            if row["available"] and self.state.day - row["day"] >= 5:
                if situations.take_offer(self.state, row["id"]):
                    self.taken.append(row["id"])

    def step(self) -> None:
        state = self.state
        if state.blocked_by_event() or state.paused:
            self.answer()
        self.take_ripe_offers()
        state.advance(1.0)
        self.collect()

    def until(self, condition, *, limit: int = 4_000) -> None:
        steps = 0
        while not condition() and steps < limit and not self.state.expired:
            self.step()
            steps += 1
        if not condition():
            raise TraceError("трасса не дошла до следующего условия")

    # ------------------------------------------------------------- места

    def go(self, place_id: str) -> None:
        """Дойти до места обычной дорогой, а не переносом."""
        state = self.state
        place = next(row for row in content.PLACES
                     if row.definition_id == place_id)
        self.clear()
        state.set_destination(place.x, place.y)
        for _ in range(40):
            self.until(lambda: not state.moving or state.expired, limit=4_000)
            if state.current_place_view().get("id") == place_id:
                return
            self.clear()
            state.set_destination(place.x, place.y)
        raise TraceError(f"дорога до {place_id} не кончилась")

    def work(self, place_id: str, activity_id: str, *, times: int = 1) -> None:
        state = self.state
        for _ in range(times):
            self.clear()
            state.select_place(place_id)
            if not state.start_activity(activity_id):
                raise TraceError(f"занятие {activity_id} недоступно: "
                                 f"{state.arrival_feedback.get('text') or 'причина не названа'}")
            self.until(lambda: state.activity is None)

    def earn(self, target: int) -> None:
        """Заработать припасы работой места — трасса себе их не выдаёт."""
        state = self.state
        target = min(int(target), state.supply_cap())
        if state.supplies >= target:
            return
        rows = state.jobs_view().get("rows", [])
        if rows:
            best = max(rows, key=lambda row: row["income"])["id"]
            if not state.start_job(best).ok:
                raise TraceError(f"работа {best} не началась")
            self.until(lambda: state.supplies >= target)
            state.stop_job()
            return
        # Доска работ бывает не везде. Там, где её нет, честный источник
        # один — сбор у дороги; трасса платит за это днями, а не выдачей.
        for _ in range(30):
            if state.supplies >= target:
                return
            self.clear()
            if not state.start_activity("forage_roadside"):
                raise TraceError("сбор у дороги недоступен, а припасы нужны")
            self.until(lambda: state.activity is None)
        raise TraceError(f"не удалось набрать {target} припасов")


def _local_level(state, mastery_id: str) -> int:
    return state.activity_mastery_level(mastery_id)


def _local_xp(row: dict) -> int:
    """Сколько местного опыта карточка обещает прямо сейчас.

    Повторный подряд платит опытом всё меньше, поэтому трасса каждый раз
    берёт лучшую из открытых карточек, а не держится одной.
    """
    for part in row.get("rewardPreview", "").split(" · "):
        if part.endswith("местного опыта"):
            return int(part.split()[0].lstrip("+"))
    return 0


def run() -> tuple[PrototypeState, dict]:
    state = PrototypeState(seed=SEED)
    trace = Trace(state)
    trace.clear()

    # 1. Место и его выучка. Показ каменотёса стоит за вторым уровнем: до
    #    него герою нечего показывать.
    trace.go("grey_quarry")
    trace.earn(90)
    for _ in range(40):
        if _local_level(state, "stonework") >= QUARRY_MASTERY_LEVEL:
            break
        trace.clear()
        state.select_place("grey_quarry")
        rows = [row for row in state.current_activities()
                if row["available"] and row["masteryId"] == "stonework"
                and row["id"] not in SELF_TAUGHT]
        best = max(rows, key=_local_xp, default=None)
        if best is None or _local_xp(best) <= 0:
            raise TraceError("на каменоломне не осталось дел выучки")
        trace.work("grey_quarry", best["id"])
    if _local_level(state, "stonework") < QUARRY_MASTERY_LEVEL:
        raise TraceError("выучка каменотёса не дошла до второго уровня")
    trace.work("grey_quarry", "quarry_shift", times=2)

    # 1a. Закалка: у наставника появляется, о чём говорить.
    # One command already repeats to the stage cap; IR3 refuses empty restarts.
    trace.work("grey_quarry", "body_conditioning")
    if state.conditioning_level != state.conditioning_cap():
        raise TraceError("стойка не дошла до предела ступени")

    # 2. Подготовка к первому бою: закалка ног, потом изучение приёма. После
    #    этого разбор во дворе становится осмысленным предложением.
    trace.work("grey_quarry", "road_training")
    trace.clear()
    result = state.study_technique_source(FIRST_TECHNIQUE_SOURCE)
    if not result.ok:
        raise TraceError(f"приём не изучен: {result.text}")
    trace.until(lambda: state.activity is None)

    # 3. Поселение и люди.
    trace.go("reed_bay")
    trace.earn(60)
    trace.work("reed_bay", "mend_reed_nets", times=3)

    # 4. Дорога в город длинная, и запас на неё зарабатывается заранее:
    #    трасса не выдаёт себе еду посреди пути.
    trace.earn(220)

    # 5. Дыхание: тихая форма имеет право случиться и в практике. Обычная
    #    медитация оставляет героя разбитым — с этим он и придёт к лекарю.
    trace.work("reed_bay", "qi_meditation")

    # 6. Город: наставник лекарей смотрит то, что уже болит.
    trace.go("rivergate_city")
    trace.work("rivergate_city", "city_courier_rounds", times=3)

    forms = {name: sum(1 for row in trace.timeline if row["form"] == name)
             for name in FORM_NAMES}
    if not forms[situations.FORM_RECORD]:
        raise TraceError("за весь заход не случилось ни одной короткой записи")
    if not forms[situations.FORM_OPPORTUNITY]:
        raise TraceError("за весь заход не открылось ни одной возможности")
    if state.situations.interruptions > situations.INTERRUPTION_BUDGET:
        raise TraceError(
            f"прерываний занятия {state.situations.interruptions} при бюджете "
            f"{situations.INTERRUPTION_BUDGET}")

    # Возможность обязана пережить запись мира: иначе «можно позже» означает
    # «можно, пока не сохранился».
    twin = savegame.decode_state(json.loads(json.dumps(
        savegame.encode_state(state), ensure_ascii=False)))
    live = [row["id"] for row in situations.open_offers(state)]
    saved = [row["id"] for row in situations.open_offers(twin)]
    if live != saved:
        raise TraceError(f"после загрузки открытые возможности разошлись: "
                         f"{live} против {saved}")

    # Доступ, открытый возможностью, должен существовать после неё: иначе
    # «открывает способ изучения» — это строка на кнопке и ничего больше.
    if "offer_old_cutter" in trace.taken:
        if "source_bone_lock" not in state.build.technique_progress.observed_sources:
            raise TraceError("показ каменотёса взят, но способ изучения не открыт")

    package = [row.definition_id for row in situations.SITUATIONS
               if row.form in situations.QUIET_FORMS or row.definition_id.startswith("choice_")]
    return state, {
        "unseen": [row for row in package
                   if row not in state.situations.occurrences],
        "timeline": trace.timeline,
        "forms": forms,
        "taken": trace.taken,
        "openNow": live,
        "missed": situations.missed_offers(state),
    }


def main() -> int:
    try:
        state, row = run()
    except (TraceError, RuntimeError) as exc:
        print(f"IR4 TRACE FAILED: {exc}")
        return 1

    timeline = row["timeline"]
    print("MeCultivate · IR4 · события во время занятий")
    print(f"посев: {state.seed} · прожито дней: {int(state.day)} · "
          f"событий: {len(timeline)}")
    print()
    print("Что случилось")
    for item in timeline:
        mark = "·" if item["result"] == situations.RESOLVED else "…"
        print(f"  день {item['day']:>4} {mark} [{FORM_NAMES[item['form']]:<11}]"
              f" {item['context']:<11} {item['title']}")
    print()
    print("По формам")
    for name, count in row["forms"].items():
        print(f"  {FORM_NAMES[name]:<11} {count}")
    print()
    print("Возможности")
    print(f"  взято: {', '.join(row['taken']) or '—'}")
    print(f"  открыто сейчас: {', '.join(row['openNow']) or '—'}")
    print(f"  истекло без ответа: {', '.join(row['missed']) or '—'}")
    print()
    print("Не случилось в этом заходе")
    print(f"  {', '.join(row['unseen']) or '—'}")
    print("  Один заход не обязан показать весь пакет: у событий свои условия,"
          " и это не отчёт о неудаче.")
    print()
    print("Цена внимания")
    print(f"  прерываний занятия модальной карточкой: "
          f"{state.situations.interruptions} из {situations.INTERRUPTION_BUDGET}")
    print(f"  голодных дней за заход: {int(state.hungry_days_total)}")
    print()
    print("Записи из личной хроники")
    for day, text in state.personal_log:
        if "Начислений нет" in text or "Возможность:" in text:
            print(f"  день {int(day):>4} · {text}")
    print()
    print("Готово: события случаются из обычной игры и не отменяют выбранного дела.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
