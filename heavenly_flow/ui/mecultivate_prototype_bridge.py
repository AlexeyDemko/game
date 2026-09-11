"""Qt bridge for the MeCultivate prototype window.

The bridge owns nothing but the clock tick: it hands QML a snapshot and turns
clicks into commands. The hero's position, the day and the price of a route all
belong to PrototypeState, which knows nothing about Qt.
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

from PySide6.QtCore import Property, QObject, QTimer, Signal, Slot

from core.mecultivate.savegame import SaveGameError, SaveVersionError
from core.mecultivate.prototype_state import PrototypeState
from core.mecultivate.province import CURATED_SEEDS
from ui.mecultivate_save_store import SaveStore

TICK_MS = 50
PROJECT_ROOT = Path(__file__).resolve().parents[1]
TELEMETRY_DIR = PROJECT_ROOT / ".artifacts" / "mecultivate"


def asset_root() -> Path:
    bundled = getattr(sys, "_MEIPASS", "")
    if bundled:
        return Path(bundled) / "ui" / "assets"
    return Path(__file__).resolve().parent / "assets"


class EventSound:
    """One restrained confirmation; silence is a valid multimedia fallback."""

    def __init__(self) -> None:
        self.effect = None
        self.last_played = -1.0
        path = asset_root() / "mecultivate" / "sounds" / "event.wav"
        try:
            from PySide6.QtCore import QUrl
            from PySide6.QtMultimedia import QSoundEffect
        except Exception:
            return
        if not path.exists():
            return
        effect = QSoundEffect()
        effect.setSource(QUrl.fromLocalFile(str(path)))
        effect.setVolume(.28)
        self.effect = effect

    @property
    def available(self) -> bool:
        return self.effect is not None

    def play(self) -> None:
        now = time.monotonic()
        if self.effect is None or now - self.last_played < .18:
            return
        self.last_played = now
        self.effect.play()


class MeCultivatePrototypeBridge(QObject):
    stateChanged = Signal()

    def __init__(self, parent: QObject | None = None, *, model: PrototypeState | None = None,
                 seed: str = CURATED_SEEDS[0], save_path: Path | str | None = None,
                 autosave: bool = True) -> None:
        super().__init__(parent)
        self.model = model or PrototypeState(seed=seed, province_mode=True)
        self._sound = EventSound()
        self._sound_enabled = True
        # Explicit playtest aid. It belongs to the running UI session rather
        # than to the hero and therefore never enters a save file.
        self._unlimited_supplies = False
        self._save_store = SaveStore(save_path)
        self._autosave_enabled = bool(autosave)
        self._save_status = ""
        self._last_autosave_day = int(self.model.day)
        self._last_autosave_at = time.monotonic()
        self._timer = QTimer(self)
        self._timer.setInterval(TICK_MS)
        self._timer.timeout.connect(self._tick)
        self._timer.start()

    def _tick(self) -> None:
        if self._unlimited_supplies:
            self._refill_supplies()
        before_notice = self._notice_key()
        before_arrival = self.model.arrival_serial
        before = (self.model.day, self.model.x, self.model.y, self.model.paused,
                  self.model.moving, self.model.ending, self.model.activity,
                  self.model.combat_phase,
                  self.model.breakthrough.attempt.phase
                  if self.model.breakthrough.attempt is not None else "")
        self.model.advance(TICK_MS / 1000.0)
        if self._unlimited_supplies:
            self._refill_supplies()
        after = (self.model.day, self.model.x, self.model.y, self.model.paused,
                 self.model.moving, self.model.ending, self.model.activity,
                 self.model.combat_phase,
                 self.model.breakthrough.attempt.phase
                 if self.model.breakthrough.attempt is not None else "")
        if before != after:
            if self._notice_key() != before_notice or self.model.arrival_serial != before_arrival:
                self._play_event()
            if self.model.ending and not before[5]:
                self._write_telemetry()
            semantic_checkpoint = (
                self._notice_key() != before_notice
                or self.model.arrival_serial != before_arrival
                or before[6:] != after[6:]
                or (self.model.ending and not before[5])
            )
            self._autosave(force=semantic_checkpoint)
            self.stateChanged.emit()

    def _autosave(self, *, force: bool = False) -> None:
        """Persist useful checkpoints without writing on every 50 ms frame."""
        if not self._autosave_enabled:
            return
        now = time.monotonic()
        due = (int(self.model.day) - self._last_autosave_day >= 5
               or now - self._last_autosave_at >= 20.0)
        if not force and not due:
            return
        try:
            self._save_store.save(self.model)
        except (OSError, SaveGameError) as exc:
            self._save_status = f"Автосохранение не выполнено: {exc}"
        else:
            self._last_autosave_day = int(self.model.day)
            self._last_autosave_at = now
            self._save_status = "Сохранено"

    def _checkpoint(self) -> None:
        self._autosave(force=True)
        self.stateChanged.emit()

    def _notice_key(self) -> tuple:
        notice = self.model.notice or {}
        return (notice.get("kind", ""), notice.get("title", ""),
                notice.get("situationId", ""), notice.get("actorId", ""))

    def _play_event(self) -> None:
        if self._sound_enabled:
            self._sound.play()

    def _write_telemetry(self) -> None:
        """One finished run, written once. Never a save file — a report input."""
        try:
            TELEMETRY_DIR.mkdir(parents=True, exist_ok=True)
            payload = self.model.telemetry()
            target = TELEMETRY_DIR / f"{self.model.seed}-{int(self.model.day)}.json"
            target.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        except OSError:
            # Telemetry is a convenience for tuning, never a reason to lose a run.
            pass

    @Property("QVariantMap", notify=stateChanged)
    def state(self) -> dict:
        return self.model.presentation()

    @Property(bool, notify=stateChanged)
    def soundEnabled(self) -> bool:
        return self._sound_enabled

    @Property(bool, notify=stateChanged)
    def soundAvailable(self) -> bool:
        return self._sound.available

    @Property(bool, notify=stateChanged)
    def unlimitedSupplies(self) -> bool:
        return self._unlimited_supplies

    @Property(bool, notify=stateChanged)
    def hasSave(self) -> bool:
        return self._save_store.exists

    @Property(str, notify=stateChanged)
    def saveStatus(self) -> str:
        return self._save_status

    @Slot(result="QVariantMap")
    def saveGame(self) -> dict:
        try:
            size = self._save_store.save(self.model)
        except (OSError, SaveGameError) as exc:
            self._save_status = f"Не удалось сохранить: {exc}"
            result = {"ok": False, "text": self._save_status}
        else:
            self._last_autosave_day = int(self.model.day)
            self._last_autosave_at = time.monotonic()
            self._save_status = "Игра сохранена"
            result = {"ok": True, "text": self._save_status, "bytes": size}
        self.stateChanged.emit()
        return result

    @Slot(result="QVariantMap")
    def loadGame(self) -> dict:
        """Build a replacement first; a bad file can never damage the live run."""
        try:
            replacement, used_backup = self._save_store.load()
        except SaveVersionError as exc:
            self._save_status = f"Нельзя загрузить: {exc}"
            result = {"ok": False, "text": self._save_status}
        except (OSError, SaveGameError) as exc:
            self._save_status = f"Не удалось загрузить: {exc}"
            result = {"ok": False, "text": self._save_status}
        else:
            self.model = replacement
            if self._unlimited_supplies:
                self._refill_supplies()
            self._last_autosave_day = int(self.model.day)
            self._last_autosave_at = time.monotonic()
            self._save_status = ("Загружена резервная копия" if used_backup
                                 else "Игра загружена")
            result = {"ok": True, "text": self._save_status,
                      "backup": used_backup}
        self.stateChanged.emit()
        return result

    @Slot(float, float)
    def setDestination(self, x: float, y: float) -> None:
        """A click is an order. Giving one also starts the clock.

        The world opens paused so the map can be read first; asking the hero to
        walk and then having to press play as well would only teach the player
        that time is a button.
        """
        if self.model.set_destination(x, y):
            self.model.set_paused(False)
        self._checkpoint()

    @Slot("QVariantList", result=bool)
    def setRoute(self, waypoints) -> bool:
        started = self.model.set_route(waypoints)
        if started:
            self.model.set_paused(False)
        self._checkpoint()
        return started

    @Slot()
    def stopTravel(self) -> None:
        self.model.stop_travel()
        self._checkpoint()

    @Slot()
    def togglePaused(self) -> None:
        self.model.toggle_paused()
        self._checkpoint()

    @Slot()
    def toggleSound(self) -> None:
        self._sound_enabled = not self._sound_enabled
        if self._sound_enabled:
            self._play_event()
        self.stateChanged.emit()

    def _refill_supplies(self) -> None:
        """Keep the playtest bag full without changing core economy rules."""
        self.model.supplies = int(self.model.supply_cap())
        self.model.upkeep_owed = 0.0
        self.model.hungry_days = 0.0

    @Slot()
    def toggleUnlimitedSupplies(self) -> None:
        self._unlimited_supplies = not self._unlimited_supplies
        if self._unlimited_supplies:
            self._refill_supplies()
            self._save_status = "Тестовый режим: припасы не расходуются"
        else:
            self._save_status = "Обычный расход припасов"
        self.stateChanged.emit()

    @Slot()
    def restart(self) -> None:
        self.model.reset(self.model.seed)
        self.stateChanged.emit()

    @Slot()
    def nextProvince(self) -> None:
        """Cycle three origins on the same authored world for the S1 gate."""
        try:
            index = CURATED_SEEDS.index(self.model.seed)
        except ValueError:
            index = -1
        self.model.reset(CURATED_SEEDS[(index + 1) % len(CURATED_SEEDS)])
        self.stateChanged.emit()

    @Slot(str, result=bool)
    def startActivity(self, activity_id: str) -> bool:
        started = self.model.start_activity(activity_id)
        if started:
            self.model.set_paused(False)
        self._checkpoint()
        return started

    @Slot(str, result=bool)
    def beginEncounter(self, encounter_id: str) -> bool:
        result = self.model.begin_encounter(encounter_id)
        if result.ok:
            self._play_event()
        self._checkpoint()
        return result.ok

    @Slot()
    def stopActivity(self) -> None:
        self.model.stop_activity()
        self._checkpoint()

    @Slot("QVariantList", result=bool)
    def beginBreakthrough(self, aid_ids) -> bool:
        result = self.model.begin_breakthrough(tuple(str(row) for row in aid_ids))
        self._checkpoint()
        return result.ok

    @Slot(result=int)
    def markCodexRead(self) -> int:
        """Открытый справочник перестаёт быть новым."""
        count = self.model.mark_codex_read()
        if count:
            self._checkpoint()
        return count

    @Slot(result=bool)
    def retreatBreakthrough(self) -> bool:
        result = self.model.retreat_breakthrough()
        self._checkpoint()
        return result.ok

    @Slot(str, result=bool)
    def resolveDecision(self, choice_id: str) -> bool:
        """Один вход для встречи и для фазы испытания."""
        before_notice = self._notice_key()
        resolved = self.model.resolve_decision(choice_id)
        if resolved and self._notice_key() != before_notice and self.model.notice:
            self._play_event()
        self._checkpoint()
        return resolved

    @Slot(str, result=bool)
    def resolveEncounter(self, choice_id: str) -> bool:
        resolved = self.model.resolve_encounter(choice_id)
        self._checkpoint()
        return resolved

    @Slot(str, str, "QVariantList", result=bool)
    def startCombat(self, stance_id: str, objective_id: str, technique_ids) -> bool:
        started = self.model.start_combat(
            stance_id, objective_id, tuple(str(row) for row in technique_ids))
        if started:
            self._play_event()
        self._checkpoint()
        return started

    @Slot(result=bool)
    def completeCombatReplay(self) -> bool:
        completed = self.model.complete_combat_replay()
        self._checkpoint()
        return completed

    @Slot(result=bool)
    def closeCombat(self) -> bool:
        closed = self.model.close_combat()
        self._checkpoint()
        return closed

    @Slot(str, result=bool)
    def takeOffer(self, offer_id: str) -> bool:
        """Взять открытую возможность со страницы занятия.

        Занятие при этом не отменяется: цена берётся днями и припасами, а
        начатое дело продолжается с того же места.
        """
        result = self.model.take_situation_offer(offer_id)
        self._checkpoint()
        return result.ok

    @Slot()
    def dismissNotice(self) -> None:
        self.model.dismiss_notice()
        self._checkpoint()

    @Slot(str, result=bool)
    def selectPlace(self, place_id: str) -> bool:
        result = self.model.select_place(place_id)
        self._checkpoint()
        return result.ok

    @Slot(str, result=bool)
    def chooseVessel(self, vessel_id: str) -> bool:
        result = self.model.choose_vessel(vessel_id)
        self._checkpoint()
        return result.ok

    @Slot(str, result=bool)
    def acceptPrinciple(self, principle_id: str) -> bool:
        result = self.model.accept_principle(principle_id)
        self._checkpoint()
        return result.ok

    @Slot(str, result=bool)
    def deriveTechnique(self, recipe_id: str) -> bool:
        result = self.model.derive_technique(recipe_id)
        self._checkpoint()
        return result.ok

    @Slot(str, result=bool)
    def studyTechniqueSource(self, source_id: str) -> bool:
        result = self.model.study_technique_source(source_id)
        self._checkpoint()
        return result.ok

    @Slot(str, result=bool)
    def practiceTechnique(self, technique_id: str) -> bool:
        result = self.model.practice_technique(technique_id)
        self._checkpoint()
        return result.ok

    @Slot(str, str, result=bool)
    def chooseTechniqueUpgrade(self, technique_id: str, upgrade_id: str) -> bool:
        result = self.model.choose_technique_upgrade(technique_id, upgrade_id)
        self._checkpoint()
        return result.ok

    @Slot(result=bool)
    def stokeBlood(self) -> bool:
        result = self.model.stoke_blood()
        self._checkpoint()
        return result.ok

    @Slot(result=bool)
    def channelQi(self) -> bool:
        result = self.model.channel_qi()
        self._checkpoint()
        return result.ok

    @Slot(str, result="QVariantMap")
    def inspectRumor(self, rumor_id: str) -> dict:
        return self.model.inspect_rumor(rumor_id)

    @Slot(float, float, result=int)
    def estimateDays(self, x: float, y: float) -> int:
        """Price of a route before it is paid — the whole point of the mode."""
        return int(round(self.model.estimate_days_to(x, y)))

    @Slot(float, float, result=int)
    def estimateSupplies(self, x: float, y: float) -> int:
        return self.model.estimate_supplies_to(x, y)

    @Slot("QVariantList", result="QVariantMap")
    def estimateRoute(self, waypoints) -> dict:
        return self.model.estimate_route(waypoints)

    @Slot(str, int, result="QVariantMap")
    def buySupply(self, resource_id: str, units: int) -> dict:
        """Купить меру запаса. Платят припасами — другой валюты здесь нет."""
        result = self.model.buy_resource(resource_id, units)
        self._checkpoint()
        return {"ok": result.ok, "reasonCode": result.reason_code, "text": result.text}

    @Slot(float, result="QVariantMap")
    def setTimeScale(self, scale: float) -> dict:
        """Ускорить ход времени. Средство проверки, мир от этого не меняется."""
        result = self.model.set_time_scale(scale)
        self._checkpoint()
        return {"ok": result.ok, "reasonCode": result.reason_code, "text": result.text}

    @Slot(str, result="QVariantMap")
    def buyGood(self, good_id: str) -> dict:
        """Купить с полки лавки."""
        result = self.model.buy_good(good_id)
        self._checkpoint()
        return {"ok": result.ok, "reasonCode": result.reason_code, "text": result.text}

    @Slot(str, result="QVariantMap")
    def deliverSupply(self, resource_id: str) -> dict:
        result = self.model.deliver_resource(resource_id)
        self._checkpoint()
        return {"ok": result.ok, "reasonCode": result.reason_code, "text": result.text}

    @Slot(result="QVariantMap")
    def placeStandingOrder(self) -> dict:
        result = self.model.place_standing_order()
        self._checkpoint()
        return {"ok": result.ok, "reasonCode": result.reason_code, "text": result.text}

    @Slot(result="QVariantMap")
    def collectStandingOrder(self) -> dict:
        result = self.model.collect_standing_order()
        self._checkpoint()
        return {"ok": result.ok, "reasonCode": result.reason_code, "text": result.text}

    @Slot(result="QVariantMap")
    def cancelStandingOrder(self) -> dict:
        result = self.model.cancel_standing_order()
        self._checkpoint()
        return {"ok": result.ok, "reasonCode": result.reason_code, "text": result.text}

    @Slot(str, str, "QVariantList", str, result="QVariantMap")
    def craftPlan(self, recipe_id: str, mode: str, substitutes, form: str) -> dict:
        """Досье до подтверждения. Ничего не меняет и ничего не бросает."""
        return self.model.craft_plan(recipe_id, mode or "standard",
                                     tuple(str(row) for row in substitutes),
                                     form or "hand")

    @Slot(str, str, "QVariantList", str, result="QVariantMap")
    def beginCraft(self, recipe_id: str, mode: str, substitutes, form: str) -> dict:
        result = self.model.begin_craft(recipe_id, mode or "standard",
                                        tuple(str(row) for row in substitutes),
                                        form or "hand")
        self._checkpoint()
        return {"ok": result.ok, "reasonCode": result.reason_code, "text": result.text}

    @Slot(result="QVariantMap")
    def interruptCraft(self) -> dict:
        result = self.model.interrupt_craft()
        self._checkpoint()
        return {"ok": result.ok, "reasonCode": result.reason_code, "text": result.text}

    @Slot(str, result="QVariantMap")
    def useCrafted(self, item_id: str) -> dict:
        result = self.model.use_crafted(item_id)
        self._checkpoint()
        return {"ok": result.ok, "reasonCode": result.reason_code, "text": result.text}

    @Slot(result="QVariantMap")
    def releaseLife(self) -> dict:
        """Отпустить сложенный Путь и не досиживать отпущенный срок."""
        result = self.model.release_life()
        self._checkpoint()
        return {"ok": result.ok, "reasonCode": result.reason_code, "text": result.text}

    @Slot(str, result="QVariantMap")
    def startJob(self, job_id: str) -> dict:
        """Встать на работу. Она идёт сама, пока герой на месте."""
        result = self.model.start_job(job_id)
        self._checkpoint()
        return {"ok": result.ok, "reasonCode": result.reason_code, "text": result.text}

    @Slot(result="QVariantMap")
    def stopJob(self) -> dict:
        result = self.model.stop_job()
        self._checkpoint()
        return {"ok": result.ok, "reasonCode": result.reason_code, "text": result.text}
