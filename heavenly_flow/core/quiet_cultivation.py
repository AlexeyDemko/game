"""Small real-time cultivation loop used by the desktop companion mode.

This deliberately does not instantiate :class:`GameEngine`.  The mode is a
calm, immortal desk companion with its own tiny save, while campaign saves keep
their full simulation contract untouched.
"""

from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Callable, Iterable


SAVE_SCHEMA = 1
JOURNAL_LIMIT = 80


@dataclass(frozen=True)
class QuietRealm:
    definition_id: str
    name_ru: str
    short_ru: str
    sublevels: int
    seconds_per_sublevel: float
    image_name: str
    accent: str


DEFAULT_REALMS = (
    QuietRealm(
        "body_refinement", "Закалка тела", "Закалка", 9, 2 * 60 * 60,
        "cultivator-mortal.png", "#8fb8ab",
    ),
    QuietRealm(
        "qi_condensation", "Собирание Ци", "Собирание Ци", 9, 3 * 60 * 60,
        "cultivator-mortal.png", "#78b8b2",
    ),
    QuietRealm(
        "foundation_establishment", "Возведение основания", "Основание", 9, 5 * 60 * 60,
        "cultivator-foundation.png", "#69b8ad",
    ),
    QuietRealm(
        "golden_core", "Золотое ядро", "Золотое ядро", 9, 8 * 60 * 60,
        "cultivator-golden-core.png", "#d9ad58",
    ),
)


AMBIENT_RECORDS = {
    "body_refinement": (
        "Дыхание прошло по больным меридианам. Боль осталась, но уже не распоряжалась телом.",
        "Ветер трижды качнул бамбук. Практик ни разу не сбился с ритма.",
        "Капля росы высохла на рукаве раньше, чем закончился один полный круг дыхания.",
        "Старые швы на одежде натянулись: мышцы понемногу принимают новую форму.",
        "За стеной прошёл путник. Шаги стихли, а тихая работа над телом продолжилась.",
    ),
    "qi_condensation": (
        "Тонкая нить Ци задержалась в нижнем даньтяне дольше обычного.",
        "Два встречных потока разошлись без боли. Малое, но честное достижение.",
        "Влага на камне дрогнула в такт дыханию и снова замерла.",
        "Ци рассеялась у последней заставы меридиана. Следующая попытка началась спокойнее.",
        "Внутреннее море ещё мелко, но его поверхность впервые стала ровной.",
    ),
    "foundation_establishment": (
        "Основание выдержало полный оборот Ци без единой трещины.",
        "Облака ушли ниже террасы. Практик остался неподвижен над их медленным течением.",
        "Один неверный узел был распущен и связан заново — без спешки и гордости.",
        "Духовная платформа стала плотнее; теперь на ней можно удержать более тяжёлую мысль.",
        "Сосна у павильона сбросила иглу. Она коснулась камня громче, чем дыхание практика.",
    ),
    "golden_core": (
        "Золотой свет на миг коснулся облаков и вновь собрался внутри даньтяня.",
        "Ядро вращалось медленно. В его тишине исчезло различие между вдохом и выдохом.",
        "Старая примесь поднялась из глубины и сгорела в мягком золотом свете.",
        "Далёкий гром отозвался в меридианах, но не нарушил медитацию.",
        "Свет над террасой сменился, а внутреннее солнце осталось неизменным.",
    ),
}


class QuietCultivationState:
    """Deterministic real-time progression with bounded setbacks and journaling."""

    def __init__(
        self,
        save_path: Path,
        *,
        realms: Iterable[QuietRealm] = DEFAULT_REALMS,
        journal_interval_seconds: float = 20 * 60,
        clock: Callable[[], float] = time.time,
    ) -> None:
        self.save_path = Path(save_path)
        self.realms = tuple(realms)
        if not self.realms or any(row.sublevels < 1 or row.seconds_per_sublevel <= 0 for row in self.realms):
            raise ValueError("Quiet cultivation requires positive realm definitions.")
        self.journal_interval_seconds = max(1.0, float(journal_interval_seconds))
        self.clock = clock
        self.load_warning = ""
        self.data = self._fresh_data(self.clock())
        self._load()
        # Closed time is genuine cultivation time. It is not a speed-up and has
        # no cap because the mode is explicitly a slow background companion.
        self.advance_to(self.clock(), record_breakthroughs=True)
        self.save()

    @property
    def total_steps(self) -> int:
        return sum(row.sublevels for row in self.realms)

    def _fresh_data(self, now: float) -> dict:
        stamp = float(now)
        return {
            "schemaVersion": SAVE_SCHEMA,
            "stageIndex": 0,
            "stageElapsedSeconds": 0.0,
            "journalElapsedSeconds": 0.0,
            "lastUpdatedUtc": stamp,
            "startedAtUtc": stamp,
            "totalRealSeconds": 0.0,
            "eventCounter": 0,
            "journal": [self._entry(
                "beginning",
                "Первый вдох",
                "Путь начался без громких клятв. Достаточно не прерывать дыхание.",
                stamp,
            )],
        }

    @staticmethod
    def _entry(kind: str, title: str, text: str, stamp: float) -> dict:
        return {
            "kind": kind,
            "title": title,
            "text": text,
            "timestamp": float(stamp),
            "stamp": datetime.fromtimestamp(float(stamp)).strftime("%d.%m · %H:%M"),
        }

    def _load(self) -> None:
        if not self.save_path.exists():
            return
        try:
            payload = json.loads(self.save_path.read_text(encoding="utf-8"))
            self._validate(payload)
            self.data = payload
        except (OSError, ValueError, TypeError, json.JSONDecodeError) as exc:
            self.load_warning = f"Сохранение тихого режима не прочитано: {exc}"

    def _validate(self, payload: dict) -> None:
        if not isinstance(payload, dict) or int(payload.get("schemaVersion", 0)) != SAVE_SCHEMA:
            raise ValueError("unsupported schema")
        stage_index = int(payload.get("stageIndex", -1))
        if stage_index < 0 or stage_index > self.total_steps:
            raise ValueError("invalid stage index")
        if float(payload.get("stageElapsedSeconds", -1)) < 0:
            raise ValueError("invalid stage progress")
        if not isinstance(payload.get("journal"), list):
            raise ValueError("invalid journal")
        payload.setdefault("journalElapsedSeconds", 0.0)
        payload.setdefault("totalRealSeconds", 0.0)
        payload.setdefault("eventCounter", 0)
        payload.setdefault("startedAtUtc", payload.get("lastUpdatedUtc", self.clock()))

    def save(self) -> None:
        self.save_path.parent.mkdir(parents=True, exist_ok=True)
        temp_path = self.save_path.with_suffix(self.save_path.suffix + ".tmp")
        temp_path.write_text(
            json.dumps(self.data, ensure_ascii=False, indent=2, sort_keys=True),
            encoding="utf-8",
        )
        os.replace(temp_path, self.save_path)

    def _step_definition(self, stage_index: int | None = None) -> tuple[QuietRealm, int]:
        index = int(self.data["stageIndex"] if stage_index is None else stage_index)
        cursor = 0
        for realm in self.realms:
            if index < cursor + realm.sublevels:
                return realm, index - cursor + 1
            cursor += realm.sublevels
        return self.realms[-1], self.realms[-1].sublevels

    def _append_journal(self, entry: dict) -> None:
        self.data["journal"].insert(0, entry)
        del self.data["journal"][JOURNAL_LIMIT:]

    def _ambient_entry(self, now: float) -> None:
        realm, _ = self._step_definition()
        counter = int(self.data["eventCounter"])
        records = AMBIENT_RECORDS[realm.definition_id]
        text = records[counter % len(records)]
        title = "Запись медитации"
        # A rare, tiny setback makes the bar breathe rather than behave as an
        # idle-game conveyor belt. Completed minor stages can never regress.
        if self.data["stageIndex"] < self.total_steps and counter % 11 == 7:
            setback = 60.0 + (counter % 3) * 45.0
            self.data["stageElapsedSeconds"] = max(0.0, float(self.data["stageElapsedSeconds"]) - setback)
            title = "Ци рассеялась"
            text = f"{text} Часть накопленного пришлось провести заново."
        self._append_journal(self._entry("setback" if title != "Запись медитации" else "ambient", title, text, now))
        self.data["eventCounter"] = counter + 1

    def _complete_step(self, now: float) -> dict:
        old_realm, old_sublevel = self._step_definition()
        self.data["stageIndex"] = min(self.total_steps, int(self.data["stageIndex"]) + 1)
        self.data["stageElapsedSeconds"] = 0.0
        if self.data["stageIndex"] >= self.total_steps:
            title = "Вершина Золотого ядра"
            detail = "Девятая ступень завершена. Дальнейший путь пока скрыт за облаками."
            kind = "realm"
        else:
            new_realm, new_sublevel = self._step_definition()
            if new_realm.definition_id != old_realm.definition_id:
                title = f"Великий прорыв · {new_realm.name_ru}"
                detail = f"Основание выдержало испытание. Открыта первая ступень сферы «{new_realm.name_ru}»."
                kind = "realm"
            else:
                title = f"Малая ступень · {new_sublevel}"
                detail = f"Завершена {old_sublevel}-я ступень сферы «{old_realm.name_ru}». Дыхание продолжилось само."
                kind = "stage"
        event = {"kind": kind, "title": title, "detail": detail, "timestamp": float(now)}
        self._append_journal(self._entry("breakthrough", title, detail, now))
        return event

    def advance_to(self, now: float | None = None, *, record_breakthroughs: bool = True) -> list[dict]:
        target = float(self.clock() if now is None else now)
        previous = float(self.data.get("lastUpdatedUtc", target))
        remaining = max(0.0, target - previous)
        if remaining <= 0:
            self.data["lastUpdatedUtc"] = max(previous, target)
            return []

        events: list[dict] = []
        cursor_time = previous
        self.data["totalRealSeconds"] = float(self.data.get("totalRealSeconds", 0.0)) + remaining
        while remaining > 1e-6:
            journal_left = self.journal_interval_seconds - float(self.data["journalElapsedSeconds"])
            if self.data["stageIndex"] < self.total_steps:
                realm, _ = self._step_definition()
                stage_left = realm.seconds_per_sublevel - float(self.data["stageElapsedSeconds"])
            else:
                stage_left = float("inf")
            step = min(remaining, journal_left, stage_left)
            if step <= 1e-6:
                step = min(remaining, 0.001)
            remaining -= step
            cursor_time += step
            self.data["journalElapsedSeconds"] = float(self.data["journalElapsedSeconds"]) + step
            if self.data["stageIndex"] < self.total_steps:
                self.data["stageElapsedSeconds"] = float(self.data["stageElapsedSeconds"]) + step

            if self.data["stageIndex"] < self.total_steps:
                realm, _ = self._step_definition()
                if self.data["stageElapsedSeconds"] + 1e-6 >= realm.seconds_per_sublevel:
                    event = self._complete_step(cursor_time)
                    if record_breakthroughs:
                        events.append(event)

            if self.data["journalElapsedSeconds"] + 1e-6 >= self.journal_interval_seconds:
                self.data["journalElapsedSeconds"] = max(
                    0.0, float(self.data["journalElapsedSeconds"]) - self.journal_interval_seconds,
                )
                self._ambient_entry(cursor_time)

        self.data["lastUpdatedUtc"] = target
        return events

    def presentation(self) -> dict:
        realm, sublevel = self._step_definition()
        complete = int(self.data["stageIndex"]) >= self.total_steps
        duration = realm.seconds_per_sublevel
        stage_elapsed = duration if complete else min(duration, float(self.data["stageElapsedSeconds"]))
        stage_progress = stage_elapsed / duration
        path_progress = 1.0 if complete else (int(self.data["stageIndex"]) + stage_progress) / self.total_steps
        remaining = 0.0 if complete else max(0.0, duration - stage_elapsed)
        return {
            "name": "Безымянный практик",
            "realmId": realm.definition_id,
            "realmName": realm.name_ru,
            "realmShort": realm.short_ru,
            "sublevel": sublevel,
            "sublevelCount": realm.sublevels,
            "stageIndex": int(self.data["stageIndex"]),
            "totalStages": self.total_steps,
            "stageProgress": stage_progress,
            "pathProgress": path_progress,
            "remainingSeconds": remaining,
            "imageName": realm.image_name,
            "accent": realm.accent,
            "atPeak": complete,
            "immortal": True,
            "journal": list(self.data["journal"]),
            "loadWarning": self.load_warning,
        }

