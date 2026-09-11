"""Мост стенда боя. Единственный файл лаборатории, который знает про Qt.

Он не считает бой и не хранит правил: всё решает `lab_core`, а мост только
отдаёт снимок в QML и принимает нажатия. Та же граница, что в игре.
"""

from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtCore import Property, QObject, QTimer, Signal, Slot

if str(Path(__file__).resolve().parents[1]) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from combat_lab import lab_core  # noqa: E402

REPLAY_STEP_MS = 420


class CombatLabBridge(QObject):
    stateChanged = Signal()

    def __init__(self) -> None:
        super().__init__()
        self.hero = lab_core.HeroSetup()
        self.enemy = lab_core.EnemySetup()
        self.plan = lab_core.Plan()
        self.seed = "lab"
        self.record: dict = {}
        self.batch: dict = {}
        self.replay_index = 0
        self.playing = False
        self.speed = 1.0
        self.error = ""

        self._timer = QTimer(self)
        self._timer.setInterval(REPLAY_STEP_MS)
        self._timer.timeout.connect(self._step)

    # ------------------------------------------------------------- состояние

    def _preparation(self) -> dict:
        try:
            self.error = ""
            return lab_core.preparation(self.hero)
        except ValueError as failure:
            self.error = str(failure)
            return {"stances": [], "objectives": [], "techniques": [],
                    "maxTechniques": 0, "resourceCommitment": "",
                    "heroStats": {}, "vesselResource": "", "stored": 0, "scars": 0}

    def snapshot(self) -> dict:
        events = self.record.get("events", [])
        shown = events[:self.replay_index]
        return {
            "hero": {
                "vesselId": self.hero.vessel_id,
                "body": self.hero.body,
                "tempering": self.hero.body_tempering,
                "supplies": self.hero.supplies,
                "injured": self.hero.injured,
                "stored": int(self.hero.stored),
                "scars": self.hero.scars,
                "techniqueIds": list(self.hero.technique_ids),
            },
            "enemyId": self.enemy.preset_id,
            "plan": {"stanceId": self.plan.stance_id,
                     "objectiveId": self.plan.objective_id,
                     "techniqueIds": list(self.plan.technique_ids)},
            "seed": self.seed,
            "vessels": lab_core.vessels(),
            "enemies": lab_core.enemies(),
            "stances": lab_core.stances(),
            "objectives": lab_core.objectives(),
            "learnable": lab_core.known_techniques(self.hero.vessel_id),
            "preparation": self._preparation(),
            "record": self.record,
            "shownEvents": shown,
            "replayIndex": self.replay_index,
            "replayTotal": len(events),
            "playing": self.playing,
            "speed": self.speed,
            "finished": bool(self.record) and self.replay_index >= len(events),
            "batch": self.batch,
            "error": self.error,
        }

    state = Property("QVariant", lambda self: self.snapshot(), notify=stateChanged)

    # --------------------------------------------------------------- герой

    @Slot(str)
    def setVessel(self, vessel_id: str) -> None:
        self.hero.vessel_id = vessel_id
        self.hero.technique_ids = ()
        self.plan.technique_ids = ()
        self.stateChanged.emit()

    @Slot(str, float)
    def setHeroValue(self, key: str, value: float) -> None:
        if key == "body":
            self.hero.body = max(1, int(value))
        elif key == "tempering":
            self.hero.body_tempering = max(0, int(value))
        elif key == "supplies":
            self.hero.supplies = max(0, int(value))
        elif key == "stored":
            self.hero.stored = max(0.0, float(value))
        elif key == "scars":
            self.hero.scars = max(0, int(value))
        self.stateChanged.emit()

    @Slot(bool)
    def setInjured(self, value: bool) -> None:
        self.hero.injured = bool(value)
        self.stateChanged.emit()

    @Slot(str)
    def toggleKnownTechnique(self, technique_id: str) -> None:
        rows = list(self.hero.technique_ids)
        if technique_id in rows:
            rows.remove(technique_id)
            self.plan.technique_ids = tuple(
                row for row in self.plan.technique_ids if row != technique_id)
        else:
            rows.append(technique_id)
        self.hero.technique_ids = tuple(rows)
        self.stateChanged.emit()

    # ---------------------------------------------------------- противник

    @Slot(str)
    def setEnemy(self, preset_id: str) -> None:
        self.enemy = lab_core.EnemySetup(preset_id=preset_id)
        self.stateChanged.emit()

    # ------------------------------------------------------------- план

    @Slot(str)
    def setStance(self, stance_id: str) -> None:
        self.plan.stance_id = stance_id
        self.stateChanged.emit()

    @Slot(str)
    def setObjective(self, objective_id: str) -> None:
        self.plan.objective_id = objective_id
        self.stateChanged.emit()

    @Slot(str)
    def togglePrepared(self, technique_id: str) -> None:
        rows = list(self.plan.technique_ids)
        if technique_id in rows:
            rows.remove(technique_id)
        elif len(rows) < lab_core.combat_adapter.MAX_PREPARED_TECHNIQUES:
            rows.append(technique_id)
        self.plan.technique_ids = tuple(rows)
        self.stateChanged.emit()

    @Slot(str)
    def setSeed(self, seed: str) -> None:
        self.seed = seed or "lab"
        self.stateChanged.emit()

    # -------------------------------------------------------------- бой

    @Slot(result=bool)
    def runFight(self) -> bool:
        try:
            self.record = lab_core.fight(self.hero, self.enemy, self.plan, self.seed)
            self.error = ""
        except ValueError as failure:
            self.record = {}
            self.error = str(failure)
            self.stateChanged.emit()
            return False
        self.replay_index = 0
        self.batch = {}
        self.playing = True
        self._timer.start()
        self.stateChanged.emit()
        return True

    @Slot()
    def togglePlay(self) -> None:
        if not self.record:
            return
        self.playing = not self.playing
        if self.playing and self.replay_index < len(self.record.get("events", [])):
            self._timer.start()
        else:
            self._timer.stop()
        self.stateChanged.emit()

    @Slot()
    def stepOnce(self) -> None:
        self.playing = False
        self._timer.stop()
        self._advance()

    @Slot()
    def skipReplay(self) -> None:
        self.playing = False
        self._timer.stop()
        self.replay_index = len(self.record.get("events", []))
        self.stateChanged.emit()

    @Slot(float)
    def setSpeed(self, value: float) -> None:
        self.speed = max(0.25, min(4.0, float(value)))
        self._timer.setInterval(int(REPLAY_STEP_MS / self.speed))
        self.stateChanged.emit()

    @Slot(int)
    def runBatch(self, runs: int) -> None:
        self.playing = False
        self._timer.stop()
        try:
            summary = lab_core.batch(self.hero, self.enemy, self.plan, self.seed, runs)
            self.batch = summary.as_dict()
            self.error = ""
        except ValueError as failure:
            self.batch = {}
            self.error = str(failure)
        self.stateChanged.emit()

    @Slot()
    def clearFight(self) -> None:
        self.playing = False
        self._timer.stop()
        self.record = {}
        self.batch = {}
        self.replay_index = 0
        self.stateChanged.emit()

    # ------------------------------------------------------------ повтор

    def _step(self) -> None:
        if not self._advance():
            self._timer.stop()

    def _advance(self) -> bool:
        total = len(self.record.get("events", []))
        if self.replay_index >= total:
            self.playing = False
            self.stateChanged.emit()
            return False
        self.replay_index += 1
        if self.replay_index >= total:
            self.playing = False
        self.stateChanged.emit()
        return self.replay_index < total
