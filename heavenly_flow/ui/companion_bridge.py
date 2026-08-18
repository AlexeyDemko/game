"""Qt bridge for the quiet desktop cultivation companion."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QObject, Property, QStandardPaths, QTimer, Signal, Slot

from core.quiet_cultivation import QuietCultivationState


def default_companion_save_path() -> Path:
    root = Path(QStandardPaths.writableLocation(QStandardPaths.AppDataLocation))
    return root / "quiet-cultivation.json"


class CompanionBridge(QObject):
    stateChanged = Signal()
    breakthrough = Signal(str, str)

    def __init__(self, save_path: Path | None = None, parent: QObject | None = None, *, model=None):
        super().__init__(parent)
        self.model = model or QuietCultivationState(save_path or default_companion_save_path())
        self._last_signature = ()
        self._timer = QTimer(self)
        self._timer.setInterval(1000)
        self._timer.timeout.connect(self._tick)
        self._timer.start()

    @staticmethod
    def _format_duration(seconds: float) -> str:
        value = max(0, int(seconds))
        hours, remainder = divmod(value, 3600)
        minutes, secs = divmod(remainder, 60)
        if hours:
            return f"{hours} ч {minutes:02d} мин"
        if minutes:
            return f"{minutes} мин {secs:02d} с"
        return f"{secs} с"

    @Property("QVariantMap", notify=stateChanged)
    def state(self) -> dict:
        result = self.model.presentation()
        result["remainingText"] = "Путь продолжается" if result["atPeak"] else self._format_duration(result["remainingSeconds"])
        result["progressPercent"] = round(result["stageProgress"] * 100, 1)
        result["pathPercent"] = round(result["pathProgress"] * 100, 1)
        return result

    @Property("QVariantList", notify=stateChanged)
    def journal(self) -> list:
        return self.model.presentation()["journal"]

    @Slot()
    def saveNow(self) -> None:
        self.model.advance_to()
        self.model.save()

    @Slot()
    def refresh(self) -> None:
        self._tick()

    def _tick(self) -> None:
        events = self.model.advance_to()
        current = self.model.presentation()
        signature = (
            current["stageIndex"], round(current["stageProgress"], 5),
            len(current["journal"]), current["journal"][0]["timestamp"] if current["journal"] else 0,
        )
        if signature != self._last_signature:
            self._last_signature = signature
            self.stateChanged.emit()
        for event in events:
            self.breakthrough.emit(event["title"], event["detail"])
        # The file is tiny; a ten-second cadence protects progress without
        # turning every visual refresh into disk IO.
        if int(self.model.data["lastUpdatedUtc"]) % 10 == 0:
            self.model.save()

