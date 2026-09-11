"""Короткий настоящий запуск окна Combat Lab.

Запускает QML на программном рендерере, начинает бой и при необходимости
сохраняет снимок. Мир и сохранения игры не загружаются.
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("QSG_RHI_BACKEND", "software")

from PySide6.QtCore import Q_ARG, QMetaObject, QObject, QTimer, QUrl  # noqa: E402
from PySide6.QtGui import QFont, QFontDatabase, QGuiApplication  # noqa: E402
from PySide6.QtQml import QQmlApplicationEngine  # noqa: E402
from PySide6.QtQuickControls2 import QQuickStyle  # noqa: E402

from combat_lab.duel.bridge import DuelBridge  # noqa: E402
from combat_lab.duel.replay import BACKGROUNDS, MARTIAL_CAST_MS, OPPONENT_APPEARANCES, VFX_PREVIEWS  # noqa: E402
from combat_lab.duel.sprites import install_sprite_provider  # noqa: E402


def run(shot: Path | None = None, duration_ms: int = 1400,
        fighter_scale: float | None = None,
        fighter_distance: float | None = None,
        pace: float | None = None,
        rig_tuning: bool = False,
        fighter_mode: str | None = None,
        left_head: int | None = None,
        right_head: int | None = None,
        opponent_kind: str | None = None,
        left_school: str | None = None,
        right_school: str | None = None,
        left_move: str | None = None,
        right_move: str | None = None,
        background: str | None = None,
        preview: str | None = None,
        preview_side: str = "left",
        window_width: int = 1500,
        window_height: int = 900,
        preview_progress: float | None = None,
        left_preset: str | None = None,
        right_preset: str | None = None,
        capture_event: str | None = None) -> int:
    QQuickStyle.setStyle("Basic")
    app = QGuiApplication.instance() or QGuiApplication(sys.argv[:1])
    if sys.platform == "win32":
        for name in ("segoeui.ttf", "seguisb.ttf", "georgia.ttf"):
            font_path = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts" / name
            if font_path.exists():
                QFontDatabase.addApplicationFont(str(font_path))
    app.setFont(QFont("Segoe UI", 9))
    bridge = DuelBridge()
    engine = QQmlApplicationEngine()
    warnings: list[str] = []
    engine.warnings.connect(lambda rows: warnings.extend(row.toString() for row in rows))
    sprite_provider = install_sprite_provider(engine)
    engine.rootContext().setContextProperty("duelBridge", bridge)
    source = Path(__file__).with_name("qml") / "DuelLabWindow.qml"
    engine.load(QUrl.fromLocalFile(str(source.resolve())))
    if not engine.rootObjects():
        print("Combat Lab smoke: окно не загрузилось", file=sys.stderr)
        return 2

    window = engine.rootObjects()[0]
    window.setWidth(window_width)
    window.setHeight(window_height)
    if fighter_scale is not None:
        window.setProperty("fighterScale", max(0.05, min(1.10, fighter_scale)))
    if fighter_distance is not None:
        window.setProperty("fighterDistance", max(0.45, min(4.0, fighter_distance)))
    if rig_tuning:
        window.setProperty("rigTuningOpen", True)
    if fighter_mode is not None:
        window.setProperty("fighterMode", fighter_mode)
    if left_head is not None:
        window.setProperty("leftHead", max(0, min(2, left_head)))
    if right_head is not None:
        window.setProperty("rightHead", max(0, min(2, right_head)))
    if opponent_kind is not None:
        window.setProperty("opponentKind", opponent_kind)
    if left_school is not None:
        bridge.setSchool("left", left_school)
    if right_school is not None:
        bridge.setSchool("right", right_school)
    for side, preset in (("left", left_preset), ("right", right_preset)):
        if preset:
            bridge.setPreset(side, preset)
    if left_move is not None and left_move in bridge.sides["left"].order:
        side = bridge.sides["left"]
        side.order.remove(left_move)
        side.order.insert(0, left_move)
        side.used = {left_move}
    if right_move is not None and right_move in bridge.sides["right"].order:
        side = bridge.sides["right"]
        side.order.remove(right_move)
        side.order.insert(0, right_move)
        side.used = {right_move}
    if pace is not None:
        bridge.setPace(max(0.5, min(4.0, pace)))

    if background is not None:
        window.setProperty("backgroundKind", background)
    if preview is not None:
        window.setProperty("previewSide", preview_side)
        def start_preview() -> None:
            chooser = window.findChild(QObject, "vfxChoice")
            chooser.setProperty("currentIndex", next(i for i, row in enumerate(VFX_PREVIEWS) if row["kind"] == preview))
            window.setProperty("effectPreview", preview)
            if preview_progress is not None and preview != "shield":
                effect = window.findChild(QObject, "techniqueEffect")
                QMetaObject.invokeMethod(effect, "seek", Q_ARG("QVariant", preview_progress))
        QTimer.singleShot(120, start_preview)
    else:
        def start_fight() -> None:
            bridge.start()
            if capture_event:
                bridge.pausePlayback()
                for index, event in enumerate(bridge._rows):
                    bridge.cursor = index
                    bridge.eventFired.emit(event)
                    if event["type"] == capture_event:
                        QTimer.singleShot(140, finish)
                        return
                result["verified"] = False  # a requested real event must exist
        QTimer.singleShot(120, start_fight)

    result = {"saved": True, "verified": True}
    preview_length = 1800 if preview == "bell" else (1600 if preview in {"triple_fist", "sword_fan"} else MARTIAL_CAST_MS.get(preview, 520) + 320)
    preview_settled_at = 120 + (preview_length + 350) / max(0.25, pace or 1.0)

    def finish() -> None:
        try:
            arena = window.findChild(QObject, "duelArena")
            chooser = window.findChild(QObject, "vfxChoice")
            result["verified"] &= chooser.property("count") == len(VFX_PREVIEWS)
            if preview:
                result["verified"] &= chooser.property("currentValue") == preview
            if preview == "shield":
                side_key = "leftShieldPoints" if preview_side == "left" else "rightShieldPoints"
                points = arena.property(side_key)
                print("Barrier:", preview_side, points)
                barrier = window.findChild(QObject, preview_side + "Barrier")
                result["verified"] = points >= 14 and not bridge.playing
                result["verified"] &= barrier.property("shieldPoints") == points
                result["verified"] &= barrier.property("alive")
            elif preview:
                effect = window.findChild(QObject, "techniqueEffect")
                print("VFX:", effect.property("kind"), effect.property("active"), effect.property("progress"))
                result["verified"] = effect.property("kind") == preview and not bridge.playing
                if preview_progress is not None:
                    result["verified"] &= abs(effect.property("progress") - preview_progress) < 0.001
                elif duration_ms >= preview_settled_at:
                    result["verified"] &= not effect.property("active")
            gap = arena.property("centreGap")
            size = arena.property("spriteSize")
            result["verified"] &= gap <= max(24, arena.width() - size * 0.95 - 56) + 0.1
            if preview and preview != "shield" and effect.property("active"):
                direction = 1 if preview_side == "left" else -1
                expected_start = arena.width() / 2 - direction * gap / 2 + direction * size * 0.12
                expected_end = arena.width() / 2 + direction * gap / 2 - direction * size * 0.08
                result["verified"] &= abs(effect.property("fromX") - expected_start) < 0.1
                result["verified"] &= abs(effect.property("toX") - expected_end) < 0.1
                result["verified"] &= abs(effect.property("centreY") - arena.property("ground") + size * 0.57) < 0.1
            if preview and preview_progress is None and duration_ms >= preview_settled_at:
                result["verified"] &= not arena.property("clockRunning")
            left_hud = window.findChild(QObject, "leftFighterHud")
            right_hud = window.findChild(QObject, "rightFighterHud")
            result["verified"] &= left_hud.x() >= 0 and right_hud.x() + right_hud.width() <= arena.width() + 0.1
            result["verified"] &= left_hud.x() + left_hud.width() <= right_hud.x() + 0.1
            result["verified"] &= left_hud.y() + left_hud.height() <= arena.height() + 0.1
            if not preview and bridge.cursor >= 0:
                played = [row for row in bridge.record["events"] if row["type"] != "enter"]
                event = played[bridge.cursor]
                result["verified"] &= window.property("currentExchange") == event["exchange"]
                for side, hud in (("left", left_hud), ("right", right_hud)):
                    points = max(0, event[side + "Guard"] - bridge.record[side]["baseGuard"])
                    shell = window.findChild(QObject, side + "Barrier")
                    result["verified"] &= abs(shell.property("shieldPoints") - points) < 0.01
                    result["verified"] &= abs(hud.property("shieldPoints") - points) < 0.01
                    result["verified"] &= hud.property("hp") == event[side + "Hp"]
            if shot is not None:
                shot.parent.mkdir(parents=True, exist_ok=True)
                result["saved"] = bool(window.grabWindow().save(str(shot)))
        finally:
            app.quit()

    QTimer.singleShot(max(250, duration_ms), finish)
    app.exec()
    _ = sprite_provider  # провайдер живёт не меньше QML-движка
    if warnings or not result["verified"]:
        print("Combat Lab smoke: failed assertions or QML warnings", *warnings, sep="\n", file=sys.stderr)
        return 4
    if not result["saved"]:
        print(f"Combat Lab smoke: не удалось сохранить {shot}", file=sys.stderr)
        return 3
    print("Combat Lab smoke: OK")
    if shot is not None:
        print(shot.resolve())
    return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--shot", type=Path)
    parser.add_argument("--duration-ms", type=int, default=1400)
    parser.add_argument("--fighter-scale", type=float)
    parser.add_argument("--fighter-distance", type=float)
    parser.add_argument("--pace", type=float)
    parser.add_argument("--rig-tuning", action="store_true")
    parser.add_argument("--fighter-mode", choices=("hybrid", "atlas", "rig"))
    parser.add_argument("--left-head", type=int)
    parser.add_argument("--right-head", type=int)
    parser.add_argument("--opponent-kind", choices=tuple(row["id"] for row in OPPONENT_APPEARANCES))
    parser.add_argument("--left-school", choices=("body", "qi", "blood"))
    parser.add_argument("--right-school", choices=("body", "qi", "blood"))
    parser.add_argument("--left-move")
    parser.add_argument("--right-move")
    parser.add_argument("--background", choices=tuple(row["id"] for row in BACKGROUNDS))
    parser.add_argument("--preview", choices=tuple(row["kind"] for row in VFX_PREVIEWS))
    parser.add_argument("--preview-side", choices=("left", "right"), default="left")
    parser.add_argument("--window-width", type=int, default=1500)
    parser.add_argument("--window-height", type=int, default=900)
    parser.add_argument("--preview-progress", type=float)
    parser.add_argument("--left-preset", choices=("original", "pressure", "defense"))
    parser.add_argument("--right-preset", choices=("original", "pressure", "defense"))
    parser.add_argument("--capture-event", choices=("block", "dodge", "counter_start", "defense_ready", "down"))
    args = parser.parse_args()
    return run(args.shot, args.duration_ms, args.fighter_scale,
               args.fighter_distance, args.pace, args.rig_tuning,
               args.fighter_mode, args.left_head, args.right_head,
               args.opponent_kind, args.left_school, args.right_school,
               args.left_move, args.right_move, args.background, args.preview,
               args.preview_side, args.window_width, args.window_height, args.preview_progress,
               args.left_preset, args.right_preset, args.capture_event)


if __name__ == "__main__":
    raise SystemExit(main())
