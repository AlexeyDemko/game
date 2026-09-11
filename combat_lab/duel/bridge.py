"""Мост поединка. Единственный файл поединка, который знает про Qt.

Он не считает бой: расчёт целиком в `engine`, раскадровка в `replay`. Мост
собирает бойцов из того, что нажали, отдаёт снимок в QML и выдаёт события
журнала по одному — с той же длительностью, с какой их показывает страница.
"""

from __future__ import annotations

import sys
from dataclasses import dataclass, field
from pathlib import Path

from PySide6.QtCore import Property, QObject, QTimer, Qt, Signal, Slot

if str(Path(__file__).resolve().parents[2]) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from combat_lab.duel import replay  # noqa: E402
from combat_lab.duel.setup import SIDES, Side, school_rows, side_view  # noqa: E402
from heavenly_flow.core.mecultivate.definitions import combat_forms as schools  # noqa: E402
from heavenly_flow.core.mecultivate.combat_resolver import duel, make_fighter  # noqa: E402

class DuelBridge(QObject):
    stateChanged = Signal()
    fightStarted = Signal("QVariant")
    eventFired = Signal("QVariant")
    setupChanged = Signal()

    def __init__(self) -> None:
        super().__init__()
        self.sides = {"left": Side.fresh(schools.BODY),
                      "right": Side.fresh(schools.BLOOD)}
        self.seed = "стенд"
        self.record: dict = {}
        self.batch: dict = {}
        self.playing = False
        self.pace = 1.0
        self.cursor = -1
        self.error = ""

        self._rows: list[dict] = []
        self._timer = QTimer(self)
        self._timer.setTimerType(Qt.PreciseTimer)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self._advance)

    # ------------------------------------------------------------- состояние

    def _side_view(self, side: str) -> dict:
        return side_view(side, self.sides[side])

    def snapshot(self) -> dict:
        return {
            "schools": school_rows(),
            "left": self._side_view("left"),
            "right": self._side_view("right"),
            "replay": replay.as_dict(),
            "record": self.record,
            "batch": self.batch,
            "playing": self.playing,
            "pace": self.pace,
            "seed": self.seed,
            "cursor": self.cursor,
            "total": len(self._rows),
            "error": self.error,
        }

    @Property("QVariant", notify=stateChanged)
    def state(self) -> dict:
        return self.snapshot()

    # ------------------------------------------------------------- настройка

    @Slot(str, str)
    def setSchool(self, side: str, school_id: str) -> None:
        if side not in SIDES or schools.school(school_id) is None:
            return
        self.sides[side] = Side.fresh(school_id)
        self._invalidate_setup()

    def _invalidate_setup(self) -> None:
        """Old outcomes and animation no longer describe the edited loadout."""
        self._stop()
        self.record = {}
        self.batch = {}
        self._rows = []
        self.cursor = -1
        self.error = ""
        self.stateChanged.emit()
        self.setupChanged.emit()

    @Slot(str, int)
    def raiseMove(self, side: str, index: int) -> None:
        self._shift_equipped(side, index, -1)

    @Slot(str, int)
    def lowerMove(self, side: str, index: int) -> None:
        self._shift_equipped(side, index, 1)

    def _shift_equipped(self, side: str, index: int, direction: int) -> None:
        if side not in SIDES:
            return
        setup = self.sides[side]
        if not 0 <= index < len(setup.order) or setup.order[index] not in setup.used:
            return
        other = index + direction
        while 0 <= other < len(setup.order):
            if setup.order[other] in setup.used:
                self._swap(side, index, other)
                return
            other += direction

    def _swap(self, side: str, first: int, second: int) -> None:
        if side not in SIDES:
            return
        if self.sides[side].swap(first, second):
            self._invalidate_setup()

    @Slot(str, int)
    def toggleMove(self, side: str, index: int) -> None:
        if side not in SIDES:
            return
        if self.sides[side].toggle(index):
            self._invalidate_setup()

    @Slot(str)
    def resetSide(self, side: str) -> None:
        if side in SIDES:
            self.setSchool(side, self.sides[side].school_id)

    @Slot(str, str)
    def setPreset(self, side: str, key: str) -> None:
        if side not in SIDES or not self.sides[side].preset(key):
            return
        self._invalidate_setup()

    @Slot(str)
    def setSeed(self, seed: str) -> None:
        self.seed = seed.strip() or "стенд"
        self.stateChanged.emit()

    @Slot(float)
    def setPace(self, pace: float) -> None:
        self.pace = max(0.25, min(4.0, pace))
        self.stateChanged.emit()

    # ------------------------------------------------------------------- бой

    def _fighters(self, seed_suffix: str = ""):
        rows = []
        for side in SIDES:
            setup = self.sides[side]
            rows.append(make_fighter(side, setup.name(side),
                                     setup.school_id, setup.loadout()))
        return rows

    @Slot()
    def start(self) -> None:
        self._stop()
        try:
            self.error = ""
            left, right = self._fighters()
            self.record = duel(left, right, self.seed)
        except ValueError as failure:
            self.error = str(failure)
            self.record = {}
            self._rows = []
            self.cursor = -1
            self.stateChanged.emit()
            return
        self._rows = [row for row in self.record["events"] if row["type"] != "enter"]
        self.cursor = -1
        self.playing = True
        self.fightStarted.emit(self.record)
        self.stateChanged.emit()
        self._schedule(0)

    @Slot()
    def playPause(self) -> None:
        if not self._rows:
            self.start()
            return
        if self.cursor >= len(self._rows) - 1:
            self.start()
            return
        self.playing = not self.playing
        if self.playing:
            self._schedule(0)
        else:
            self._timer.stop()
        self.stateChanged.emit()

    @Slot()
    def pausePlayback(self) -> None:
        """The visual bench can pause without starting/restarting a finished fight."""
        self._stop()
        self.stateChanged.emit()

    @Slot()
    def stepExchange(self) -> None:
        """Один обмен целиком: до тех пор, пока не сменится его номер."""
        if not self._rows:
            self.start()
            return
        self.playing = False
        self._timer.stop()
        if self.cursor >= len(self._rows) - 1:
            self.stateChanged.emit()
            return
        started = self._rows[max(0, self.cursor)]["exchange"]
        while self.cursor < len(self._rows) - 1:
            self.cursor += 1
            self.eventFired.emit(self._rows[self.cursor])
            nxt = self.cursor + 1
            if nxt >= len(self._rows) or self._rows[nxt]["exchange"] > started:
                break
        self.stateChanged.emit()

    @Slot(int)
    def runBatch(self, runs: int) -> None:
        runs = max(1, min(400, runs))
        wins = {"left": 0, "right": 0, "draw": 0}
        exchanges = 0
        try:
            for index in range(runs):
                left, right = self._fighters()
                record = duel(left, right, f"{self.seed}-{index:03d}")
                wins[record["winner"] or "draw"] += 1
                exchanges += record["exchanges"]
        except ValueError as failure:
            self.error = str(failure)
            self.stateChanged.emit()
            return
        decided = wins["left"] + wins["right"]
        self.batch = {
            "runs": runs,
            "left": wins["left"], "right": wins["right"], "draw": wins["draw"],
            "leftShare": round(100 * wins["left"] / decided) if decided else 0,
            "avgExchanges": round(exchanges / runs, 1),
        }
        self.stateChanged.emit()

    # -------------------------------------------------------------- проигрыш

    def _stop(self) -> None:
        self._timer.stop()
        self.playing = False

    def _schedule(self, delay: int) -> None:
        self._timer.start(max(1, int(delay)))

    def _advance(self) -> None:
        if not self.playing or self.cursor >= len(self._rows) - 1:
            self.playing = False
            self.stateChanged.emit()
            return
        self.cursor += 1
        event = self._rows[self.cursor]
        self.eventFired.emit(event)
        if self.cursor >= len(self._rows) - 1:
            self.playing = False
            self.stateChanged.emit()
            return
        self._schedule(replay.duration_of(event["type"], event.get("moveId", "")) / max(0.25, self.pace))
