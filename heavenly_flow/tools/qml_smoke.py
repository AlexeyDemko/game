"""Headless render check for every QML window in the project.

The expensive part of working on this game is that interface bugs are found by
a human launching the game. This tool removes that: it loads each window with
the offscreen platform and the software renderer, fails on any QML warning or
binding error, and writes a PNG so the layout can be judged from a single
screenshot instead of a play session.

    python -m tools.qml_smoke
    python -m tools.qml_smoke --window ascension --out .artifacts/shots
    python -m tools.qml_smoke --with-main        # also boots the campaign engine

Exit code 1 means at least one window printed a warning or failed to load. Any
QML warning counts as a failure on purpose: "TypeError: Cannot read property of
undefined" never shows up as a visible crash, only as a silently empty panel.
"""

from __future__ import annotations

import argparse
import os
import sys
import tempfile
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

# Must be set before Qt initialises: a real GPU context is neither available nor
# wanted on a build agent.
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("QT_QUICK_BACKEND", "software")

# Qt no longer ships fonts with PySide6, so an offscreen run finds no font
# directory, prints a warning and — because any warning fails this tool — turns
# every check red for a reason that has nothing to do with QML. Point Qt at the
# system fonts instead; the screenshot then shows text instead of tofu.
for _font_dir in ("C:/Windows/Fonts", "/usr/share/fonts", "/System/Library/Fonts"):
    if Path(_font_dir).is_dir():
        os.environ.setdefault("QT_QPA_FONTDIR", _font_dir)
        break

from PySide6.QtCore import QObject, QTimer, QUrl, QtMsgType, qInstallMessageHandler  # noqa: E402
from PySide6.QtGui import QGuiApplication, QWindow  # noqa: E402
from PySide6.QtQml import QQmlApplicationEngine  # noqa: E402
from PySide6.QtQuickControls2 import QQuickStyle  # noqa: E402

QML_DIR = PROJECT_ROOT / "ui" / "qml"

WINDOWS = {
    "ascension": QML_DIR / "AscensionWindow.qml",
    "companion": QML_DIR / "CompanionWindow.qml",
    "mecultivate": QML_DIR / "MeCultivatePrototypeWindow.qml",
    "main": QML_DIR / "Main.qml",
}

_messages: list[str] = []


# Environment noise that says nothing about the window under test. Kept short
# on purpose: this list is how a real warning gets hidden by accident.
IGNORED = ("QFontDatabase: Cannot find font directory",)


def _collect(mode, context, message: str) -> None:
    if any(row in message for row in IGNORED):
        return
    if mode in (QtMsgType.QtWarningMsg, QtMsgType.QtCriticalMsg, QtMsgType.QtFatalMsg):
        location = f"{context.file}:{context.line}" if context.file else ""
        _messages.append(f"{message} {location}".strip())


def _make_bridges(name: str, engine: QQmlApplicationEngine, sandbox: Path):
    """Context properties each window needs, pointed at a throwaway save."""
    from ui.ascension_bridge import AscensionBridge
    from ui.companion_bridge import CompanionBridge

    if name == "ascension":
        bridge = AscensionBridge(save_path=sandbox / "ascension.json", parent=engine)
        return {"ascensionBridge": bridge}
    if name == "companion":
        bridge = CompanionBridge(save_path=sandbox / "companion.json", parent=engine)
        return {"companionBridge": bridge}
    if name == "mecultivate":
        from ui.mecultivate_prototype_bridge import MeCultivatePrototypeBridge
        # Scenario setup calls bridge commands. Their checkpoints must never
        # touch the player's real save while a visual gate is running.
        return {"mecultivateBridge": MeCultivatePrototypeBridge(
            parent=engine, save_path=sandbox / "mecultivate.json",
            autosave=False)}
    if name == "main":
        from core.engine import GameEngine
        from ui.qml_bridge import GameBridge
        game = GameEngine()
        game.initialize(seed=1234, selected_bonuses=[])
        return {"gameBridge": GameBridge(game, engine)}
    return {}


def check(name: str, path: Path, out_dir: Path | None,
          scenario: str = "default", width: int = 0, height: int = 0,
          duration_ms: int = 600, combat_background: str = "",
          combat_appearance: str = "") -> list[str]:
    _messages.clear()
    problems: list[str] = []
    engine = QQmlApplicationEngine()
    sandbox = Path(tempfile.mkdtemp(prefix=f"qml-smoke-{name}-"))
    try:
        bridges = _make_bridges(name, engine, sandbox)
        if name == "mecultivate" and scenario in (
                "activities", "practice", "activity", "route", "path",
                "path-techniques", "path-stage", "combat", "combat-replay"):
            bridges["mecultivateBridge"].dismissNotice()
        if name == "mecultivate" and scenario == "activity":
            bridge = bridges["mecultivateBridge"]
            bridge.startActivity("mend_reed_nets")
        if name == "mecultivate" and scenario in (
                "path", "path-techniques", "path-stage"):
            bridge = bridges["mecultivateBridge"]
            bridge.model.build.reveal_vessel("bones")
            bridge.model.build.choose_vessel("bones")
            bridge.model.build.insight = 4
            bridge.model.build.learn_technique(
                "stone_root", source_id="source_stone_root")
            bridge.model.build.technique_progress.records[
                "stone_root"].experience = 20
            bridge.model._observe_technique_sources(
                "activity", "quarry_wedge_rhythm")
        if name == "mecultivate" and scenario in ("combat", "combat-replay"):
            bridge = bridges["mecultivateBridge"]
            bridge.model.x, bridge.model.y = bridge.model.map_encounter_position
            bridge.model.set_paused(False)
            bridge.model.advance(1.0)
            bridge.model.resolve_encounter("fight")
            if scenario == "combat-replay":
                preparation = bridge.model.combat_view()["preparation"]
                selected = [row["id"] for row in preparation.get("techniques", ())
                            if row.get("selectedByDefault")]
                bridge.startCombat("balanced", "defeat", selected[:4])
        for key, value in bridges.items():
            engine.rootContext().setContextProperty(key, value)
        engine.load(QUrl.fromLocalFile(str(path)))
        if not engine.rootObjects():
            problems.append(f"{name}: окно не загрузилось ({path.name})")
            return problems

        window = engine.rootObjects()[0]
        if width > 0 or height > 0:
            # The MeCultivate window is fullscreen in production. Windowed mode
            # lets the smoke render explicit viewport sizes instead of the
            # offscreen plugin's fixed 800×800 virtual display.
            window.setVisibility(QWindow.Visibility.Windowed)
        if width > 0:
            window.setWidth(width)
        if height > 0:
            window.setHeight(height)
        if width > 0 or height > 0:
            print(f"  размер QML: {window.width()}×{window.height()}")
        if name == "mecultivate" and scenario == "activities":
            window.setProperty("activitiesShown", True)
        if name == "mecultivate" and scenario == "practice":
            window.setProperty("activitiesMode", 1)
            window.setProperty("activitiesShown", True)
        if name == "mecultivate" and scenario in (
                "path", "path-techniques", "path-stage"):
            window.setProperty("pathShown", True)
            path_panel = window.findChild(QObject, "mecultivatePathPanel")
            if path_panel is None:
                problems.append("mecultivate: PathPanel не найден")
            elif scenario == "path-techniques":
                path_panel.setProperty("tab", 1)
            elif scenario == "path-stage":
                path_panel.setProperty("tab", 2)
        if name == "mecultivate" and scenario == "route":
            map_view = window.findChild(QObject, "mecultivateMap")
            if map_view is not None:
                map_view.setProperty("routePlanning", True)
                map_view.setProperty("draftWaypoints", [
                    {"x": .38, "y": .64}, {"x": .47, "y": .57},
                    {"x": .58, "y": .49},
                ])
                map_view.setProperty("draftEstimate", {
                    "days": 83, "supplies": 8, "waypoints": 3,
                    "suppliesEnough": True,
                })
        if name == "mecultivate" and scenario == "combat-replay":
            stage = window.findChild(QObject, "mecultivateCombatStage")
            if stage is None:
                problems.append("mecultivate: production CombatStage не найден")
            else:
                if combat_background:
                    stage.setProperty("backgroundKind", combat_background)
                if combat_appearance:
                    stage.setProperty("enemyAppearance", combat_appearance)
        # One event-loop pass gives bindings, Component.onCompleted and the first
        # frame a chance to run, which is where most QML errors surface.
        QTimer.singleShot(max(100, duration_ms), QGuiApplication.instance().quit)
        QGuiApplication.instance().exec()

        if out_dir is not None:
            out_dir.mkdir(parents=True, exist_ok=True)
            try:
                image = window.grabWindow()
                suffix = f"-{scenario}" if scenario != "default" else ""
                if width > 0 and height > 0:
                    suffix += f"-{width}x{height}"
                if combat_background:
                    suffix += f"-{combat_background}"
                if combat_appearance:
                    suffix += f"-{combat_appearance}"
                target = out_dir / f"{name}{suffix}.png"
                if not image.isNull() and image.save(str(target)):
                    print(f"  снимок: {target}")
                else:
                    print(f"  снимок не сохранён ({name}) — рендер вернул пустой кадр")
            except Exception as exc:  # pragma: no cover - platform dependent
                print(f"  снимок не сохранён ({name}): {exc}")

        problems.extend(f"{name}: {row}" for row in _messages)
        return problems
    finally:
        del engine


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--window", choices=sorted(WINDOWS), action="append",
                        help="проверить только это окно (можно указать несколько раз)")
    parser.add_argument("--out", default=".artifacts/qml", help="куда класть снимки; пусто — не делать снимков")
    parser.add_argument("--with-main", action="store_true",
                        help="проверять и Main.qml — он поднимает полный движок кампании и работает дольше")
    parser.add_argument("--scenario", choices=(
        "default", "activities", "practice", "activity", "route", "path",
        "path-techniques", "path-stage", "combat", "combat-replay"),
                        default="default",
                        help="состояние для визуального smoke-снимка MeCultivate")
    parser.add_argument("--width", type=int, default=0,
                        help="ширина окна для responsive smoke (0 — значение QML)")
    parser.add_argument("--height", type=int, default=0,
                        help="высота окна для responsive smoke (0 — значение QML)")
    parser.add_argument("--duration-ms", type=int, default=600,
                        help="сколько проигрывать сцену перед снимком")
    parser.add_argument("--combat-background",
                        choices=("paper", "courtyard", "gorge", "bamboo", "temple"),
                        default="", help="фон production CombatStage")
    parser.add_argument("--combat-appearance",
                        choices=("fighter", "shadow", "beast", "stranger"),
                        default="", help="облик противника production CombatStage")
    args = parser.parse_args()

    # Main.qml boots the whole campaign engine, so it is opt-in.
    selected = list(args.window or ("ascension", "companion", "mecultivate"))
    if args.with_main and "main" not in selected:
        selected.append("main")

    QQuickStyle.setStyle("Basic")
    application = QGuiApplication.instance() or QGuiApplication(sys.argv)
    qInstallMessageHandler(_collect)
    out_dir = Path(args.out) if args.out else None
    if out_dir is not None and not out_dir.is_absolute():
        out_dir = PROJECT_ROOT / out_dir

    print("Heavenly Flow · headless-проверка QML")
    problems: list[str] = []
    for name in selected:
        path = WINDOWS[name]
        if not path.exists():
            problems.append(f"{name}: файл не найден ({path})")
            continue
        print(f"- {name}: {path.relative_to(PROJECT_ROOT)}")
        problems.extend(check(name, path, out_dir, args.scenario, args.width, args.height,
                              args.duration_ms, args.combat_background,
                              args.combat_appearance))

    if problems:
        print("\nПроблемы:")
        for row in problems:
            print(f"  - {row}")
        return 1
    print("\nВсе окна загрузились без предупреждений.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
