"""Main entry point for Heavenly Flow.

The simulation remains Python. The main desktop UI is Qt Quick/QML, exposed
through a narrow GameBridge. The old QWidget main window remains in the tree as a
legacy reference but is no longer used by the application entry point.
"""

from __future__ import annotations

import logging
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from PySide6.QtCore import QTimer, QUrl
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuickControls2 import QQuickStyle
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication, QMessageBox, QSystemTrayIcon

from core.engine import GameEngine
from core.time_system import TimeSpeed
from ui.ascension_bridge import AscensionBridge
from ui.companion_bridge import CompanionBridge
from ui.mecultivate_prototype_bridge import MeCultivatePrototypeBridge
from ui.qml_bridge import GameBridge
from ui.start_menu import StartMenuDialog


def setup_logging() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        handlers=[logging.StreamHandler(sys.stdout)],
    )


def main() -> None:
    """Create the simulation, expose it to QML and run the Qt event loop."""
    setup_logging()

    # QApplication is intentionally kept instead of QGuiApplication because the
    # small launcher is a QDialog. The
    # main game window itself is now 100% Qt Quick/QML.
    # We intentionally customize Button backgrounds/contentItems in QML.
    # Native Windows/macOS styles do not support those overrides reliably, so
    # select the cross-platform Basic style before any QML Controls are loaded.
    QQuickStyle.setStyle("Basic")

    app = QApplication(sys.argv)
    app.setApplicationName("Heavenly Flow")
    app.setOrganizationName("Heavenly Flow")

    start_menu = StartMenuDialog(GameEngine.list_save_slots())
    if start_menu.exec() != StartMenuDialog.Accepted:
        sys.exit(0)

    if start_menu.selected_action == "companion":
        qml_engine = QQmlApplicationEngine()
        companion_bridge = CompanionBridge(parent=qml_engine)
        qml_engine.rootContext().setContextProperty("companionBridge", companion_bridge)
        qml_path = PROJECT_ROOT / "ui" / "qml" / "CompanionWindow.qml"
        qml_engine.load(QUrl.fromLocalFile(str(qml_path)))
        if not qml_engine.rootObjects():
            QMessageBox.critical(None, "Heavenly Flow", "Не удалось открыть режим тихой культивации.")
            sys.exit(1)

        tray = None
        if QSystemTrayIcon.isSystemTrayAvailable():
            tray_icon = QIcon(str(PROJECT_ROOT / "ui" / "assets" / "companion" / "cultivator-mortal.png"))
            tray = QSystemTrayIcon(tray_icon, app)
            tray.setToolTip("Heavenly Flow · Тихая культивация")
            companion_bridge.breakthrough.connect(
                lambda title, detail: tray.showMessage(title, detail, QSystemTrayIcon.Information, 8000)
            )
            companion_window = qml_engine.rootObjects()[0]

            def restore_companion(reason):
                if reason in {QSystemTrayIcon.Trigger, QSystemTrayIcon.DoubleClick}:
                    companion_window.showNormal()
                    companion_window.raise_()
                    companion_window.requestActivate()

            tray.activated.connect(restore_companion)
            tray.show()

        app.aboutToQuit.connect(companion_bridge.saveNow)
        sys.exit(app.exec())

    if start_menu.selected_action == "ascension":
        qml_engine = QQmlApplicationEngine()
        ascension_bridge = AscensionBridge(parent=qml_engine)
        qml_engine.rootContext().setContextProperty("ascensionBridge", ascension_bridge)
        qml_path = PROJECT_ROOT / "ui" / "qml" / "AscensionWindow.qml"
        qml_engine.load(QUrl.fromLocalFile(str(qml_path)))
        if not qml_engine.rootObjects():
            QMessageBox.critical(None, "Heavenly Flow", "Не удалось открыть Путь Вознесения.")
            sys.exit(1)
        app.aboutToQuit.connect(ascension_bridge.saveNow)
        sys.exit(app.exec())

    if start_menu.selected_action == "mecultivate":
        qml_engine = QQmlApplicationEngine()
        prototype_bridge = MeCultivatePrototypeBridge(parent=qml_engine)
        qml_engine.rootContext().setContextProperty("mecultivateBridge", prototype_bridge)
        qml_path = PROJECT_ROOT / "ui" / "qml" / "MeCultivatePrototypeWindow.qml"
        qml_engine.load(QUrl.fromLocalFile(str(qml_path)))
        if not qml_engine.rootObjects():
            QMessageBox.critical(None, "Heavenly Flow", "Не удалось открыть MeCultivate.")
            sys.exit(1)
        # MeCultivate still has no production save; its run schema arrives with
        # the life/rebirth milestone rather than being improvised in the UI.
        sys.exit(app.exec())

    engine = GameEngine()

    # First-incarnation blessings were flat, context-free stat picks. New games
    # begin evenly; meaningful build choices are earned through methods, places
    # and later rebirths.
    initialized = (
        engine.initialize_from_save(start_menu.selected_slot)
        if start_menu.selected_action == "load"
        else engine.initialize(seed=None, selected_bonuses=[])
    )
    if not initialized:
        QMessageBox.critical(None, "Heavenly Flow", engine.last_save_status.get("message", "Failed to initialize engine."))
        logging.error("Failed to initialize engine")
        sys.exit(1)

    logging.info("Engine initialized with seed: %s", engine.world.seed)
    if start_menu.selected_action == "new":
        engine.start(TimeSpeed.X1)

    qml_engine = QQmlApplicationEngine()
    bridge = GameBridge(engine, qml_engine)
    qml_engine.rootContext().setContextProperty("gameBridge", bridge)

    qml_path = PROJECT_ROOT / "ui" / "qml" / "Main.qml"
    qml_engine.load(QUrl.fromLocalFile(str(qml_path)))
    if not qml_engine.rootObjects():
        logging.error("Failed to load QML UI: %s", qml_path)
        engine.shutdown()
        sys.exit(1)

    # The simulation timer is separate from visual refresh. TimeSystem still owns
    # the real conversion between elapsed time and tick count.
    update_timer = QTimer()
    update_timer.timeout.connect(engine.update)
    update_timer.start(50)

    app.aboutToQuit.connect(lambda: engine.shutdown(save_on_exit=True))
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
