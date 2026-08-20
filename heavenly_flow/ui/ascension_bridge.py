"""Qt bridge for the Path of Ascension incremental mini-game."""

from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtCore import QObject, Property, QStandardPaths, QTimer, Signal, Slot

from core.ascension.telemetry import SessionTelemetry
from core.ascension_incremental import AscensionIncrementalState


def asset_root() -> Path:
    """Папка с ресурсами и в исходниках, и внутри собранного файла.

    PyInstaller распаковывает данные во временный каталог и кладёт его путь в
    ``sys._MEIPASS``; без этой развилки собранная игра молчит и показывает
    пустые рамки вместо портретов.
    """
    bundled = getattr(sys, "_MEIPASS", "")
    if bundled:
        return Path(bundled) / "ui" / "assets"
    return Path(__file__).resolve().parent / "assets"


class SoundBoard:
    """Четыре подтверждения события. Молчит, если Qt собран без мультимедиа.

    Звук не должен быть условием запуска: сборка PySide6 без QtMultimedia
    встречается, и падать из-за колокольчика игра не имеет права. Отсутствие
    модуля здесь — тишина, а не исключение.
    """

    NAMES = ("discovery", "breakthrough", "death", "pause")

    def __init__(self, folder: Path | None = None) -> None:
        self._effects: dict[str, object] = {}
        self.available = False
        root = Path(folder) if folder else asset_root() / "ascension" / "sounds"
        try:
            from PySide6.QtCore import QUrl
            from PySide6.QtMultimedia import QSoundEffect
        except Exception:
            return
        for name in self.NAMES:
            path = root / f"{name}.wav"
            if not path.exists():
                continue
            effect = QSoundEffect()
            effect.setSource(QUrl.fromLocalFile(str(path)))
            effect.setVolume(.35 if name == "pause" else .55)
            self._effects[name] = effect
        self.available = bool(self._effects)

    def play(self, name: str) -> None:
        effect = self._effects.get(name)
        if effect is not None:
            effect.play()


def default_ascension_save_path() -> Path:
    return Path(QStandardPaths.writableLocation(QStandardPaths.AppDataLocation)) / "ascension-path.json"


def default_telemetry_path() -> Path:
    """Sits next to the save and never leaves the machine."""
    return default_ascension_save_path().with_name("ascension-telemetry.jsonl")


class AscensionBridge(QObject):
    stateChanged = Signal()
    notice = Signal(str, str, bool)
    # Rich events the window turns into animations: discovery cards, the
    # breakthrough flash, the fade to monochrome at death.
    dramaticEvent = Signal(str, str, str)

    def __init__(self, save_path: Path | None = None, parent: QObject | None = None, *, model=None):
        super().__init__(parent)
        if model is None:
            target = save_path or default_ascension_save_path()
            telemetry = SessionTelemetry(target.with_name("ascension-telemetry.jsonl"))
            model = AscensionIncrementalState(target, telemetry=telemetry)
        self.model = model
        self._sounds = SoundBoard()
        self._last_save_second = -1
        self._timer = QTimer(self)
        self._timer.setInterval(250)
        self._timer.timeout.connect(self._tick)
        self._timer.start()

    @Property("QVariantMap", notify=stateChanged)
    def state(self) -> dict:
        return self.model.presentation()

    @Property("QVariantList", notify=stateChanged)
    def activities(self) -> list:
        return self.model.presentation()["activities"]

    @Property(bool, notify=stateChanged)
    def paused(self) -> bool:
        return bool(self.model.paused)

    @Property(bool, notify=stateChanged)
    def soundAvailable(self) -> bool:
        return bool(self._sounds.available)

    def _play(self, name: str) -> None:
        if self.model.sound_enabled():
            self._sounds.play(name)

    @Slot()
    def toggleSound(self) -> None:
        self.model.toggle_sound()
        self.stateChanged.emit()
        if self.model.sound_enabled():
            self._play("discovery")

    @Slot(str)
    def selectActivity(self, activity_id: str) -> None:
        success, message = self.model.select_activity(activity_id)
        self.stateChanged.emit()
        # Успешный выбор виден по самой полосе: карточка об этом — шум.
        if not success:
            self.notice.emit("Путь закрыт", message, False)

    @Slot()
    def togglePause(self) -> None:
        # Пауза видна по вуали на экране и по надписи на самой кнопке —
        # карточка о ней копилась в углу по три штуки и ничего не сообщала.
        self.model.set_paused(not self.model.paused)
        self._play("pause")
        self.stateChanged.emit()

    @Slot(bool)
    def setPaused(self, value: bool) -> None:
        self.model.set_paused(bool(value))
        self.stateChanged.emit()

    @Slot()
    def attemptBreakthrough(self) -> None:
        success, message = self.model.attempt_breakthrough()
        self.stateChanged.emit()
        self.notice.emit("Прорыв" if success else "Недостаточно основы", message, success)
        if success:
            self.dramaticEvent.emit("breakthrough", "Прорыв", message)
            self._play("breakthrough")

    @Slot(str)
    def selectPath(self, path_id: str) -> None:
        success, message = self.model.select_path(path_id)
        self.stateChanged.emit()
        self.notice.emit("Путь основания" if success else "Путь закрыт", message, success)

    @Slot()
    def reincarnate(self) -> None:
        success, message = self.model.reincarnate()
        self.stateChanged.emit()
        self.notice.emit("Перерождение" if success else "Перерождение недоступно", message, success)
        if success:
            self.dramaticEvent.emit("rebirth", "Новая жизнь", message)

    @Slot(str)
    def buyMetaUpgrade(self, upgrade_id: str) -> None:
        success, message = self.model.buy_meta_upgrade(upgrade_id)
        self.stateChanged.emit()
        self.notice.emit("Наследие души" if success else "Не хватает Дао", message, success)

    @Slot(str)
    def toggleAid(self, aid_id: str) -> None:
        success, message = self.model.toggle_aid(aid_id)
        self.stateChanged.emit()
        self.notice.emit("Подготовка прорыва" if success else "Средство недоступно", message, success)

    @Slot()
    def restoreTechnique(self) -> None:
        success, message = self.model.restore_technique()
        self.stateChanged.emit()
        self.notice.emit("Главная техника" if success else "Восстановление невозможно", message, success)
        if success:
            self.dramaticEvent.emit("technique", "Техника восстановлена", message)

    @Slot()
    def devourAttainment(self) -> None:
        success, message = self.model.devour_attainment()
        self.stateChanged.emit()
        self.notice.emit("Пустая пилюля" if success else "Нечего съедать", message, success)
        if success:
            self.dramaticEvent.emit("technique", "Пустая пилюля", message)

    @Slot(str)
    def toggleMemory(self, memory_id: str) -> None:
        success, message = self.model.toggle_memory(memory_id)
        self.stateChanged.emit()
        self.notice.emit("Воспоминание" if success else "Не запоминается", message, success)

    @Slot(str)
    def selectNextOrigin(self, origin_id: str) -> None:
        success, message = self.model.select_next_origin(origin_id)
        self.stateChanged.emit()
        self.notice.emit("Следующее рождение" if success else "Рождение закрыто", message, success)

    @Slot()
    def resetGame(self) -> None:
        success, message = self.model.reset_game()
        self.stateChanged.emit()
        self.notice.emit("Начало сначала", message, success)

    @Slot()
    def saveNow(self) -> None:
        self.model.advance_to()
        self.model.save()
        self.model.telemetry.event("session_end")
        self.model.telemetry.flush()

    def _tick(self) -> None:
        events = self.model.advance_to()
        self.stateChanged.emit()
        for event in events:
            self.notice.emit(event["title"], event["detail"], event["type"] != "death")
            if event["type"] in ("discovery", "rumor", "death", "origin"):
                self.dramaticEvent.emit(event["type"], event["title"], event["detail"])
            if event["type"] in ("discovery", "origin"):
                self._play("discovery")
            elif event["type"] == "death":
                self._play("death")
        second = int(self.model.data["lastUpdatedUtc"])
        if second // 5 != self._last_save_second // 5:
            self._last_save_second = second
            self.model.save()
