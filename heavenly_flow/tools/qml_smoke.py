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

from PySide6.QtCore import QTimer, QUrl, QtMsgType, qInstallMessageHandler  # noqa: E402
from PySide6.QtGui import QGuiApplication  # noqa: E402
from PySide6.QtQml import QQmlApplicationEngine  # noqa: E402
from PySide6.QtQuickControls2 import QQuickStyle  # noqa: E402

QML_DIR = PROJECT_ROOT / "ui" / "qml"

WINDOWS = {
    "ascension": QML_DIR / "AscensionWindow.qml",
    "companion": QML_DIR / "CompanionWindow.qml",
    "main": QML_DIR / "Main.qml",
}

_messages: list[str] = []


def _collect(mode, context, message: str) -> None:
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
    if name == "main":
        from core.engine import GameEngine
        from ui.qml_bridge import GameBridge
        game = GameEngine()
        game.initialize(seed=1234, selected_bonuses=[])
        return {"gameBridge": GameBridge(game, engine)}
    return {}


def check(name: str, path: Path, out_dir: Path | None) -> list[str]:
    _messages.clear()
    problems: list[str] = []
    engine = QQmlApplicationEngine()
    sandbox = Path(tempfile.mkdtemp(prefix=f"qml-smoke-{name}-"))
    try:
        for key, value in _make_bridges(name, engine, sandbox).items():
            engine.rootContext().setContextProperty(key, value)
        engine.load(QUrl.fromLocalFile(str(path)))
        if not engine.rootObjects():
            problems.append(f"{name}: окно не загрузилось ({path.name})")
            return problems

        window = engine.rootObjects()[0]
        # One event-loop pass gives bindings, Component.onCompleted and the first
        # frame a chance to run, which is where most QML errors surface.
        QTimer.singleShot(600, QGuiApplication.instance().quit)
        QGuiApplication.instance().exec()

        if out_dir is not None:
            out_dir.mkdir(parents=True, exist_ok=True)
            try:
                image = window.grabWindow()
                target = out_dir / f"{name}.png"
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
    args = parser.parse_args()

    # Main.qml boots the whole campaign engine, so it is opt-in.
    selected = list(args.window or ("ascension", "companion"))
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
        problems.extend(check(name, path, out_dir))

    if problems:
        print("\nПроблемы:")
        for row in problems:
            print(f"  - {row}")
        return 1
    print("\nВсе окна загрузились без предупреждений.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
