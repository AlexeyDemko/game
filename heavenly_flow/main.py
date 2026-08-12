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
from PySide6.QtWidgets import QApplication

from core.engine import GameEngine
from core.time_system import TimeSpeed
from ui.qml_bridge import GameBridge
from ui.rebirth_screen import RebirthDialog


def setup_logging() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        handlers=[logging.StreamHandler(sys.stdout)],
    )


def main() -> None:
    """Create the simulation, expose it to QML and run the Qt event loop."""
    setup_logging()

    # QApplication is intentionally kept instead of QGuiApplication for the first
    # QML iteration because the initial/rebirth chooser is still a QDialog. The
    # main game window itself is now 100% Qt Quick/QML.
    # We intentionally customize Button backgrounds/contentItems in QML.
    # Native Windows/macOS styles do not support those overrides reliably, so
    # select the cross-platform Basic style before any QML Controls are loaded.
    QQuickStyle.setStyle("Basic")

    app = QApplication(sys.argv)
    app.setApplicationName("Heavenly Flow")
    app.setOrganizationName("Heavenly Flow")

    engine = GameEngine()

    # The initial dialog is only the first-incarnation blessing chooser. Later
    # deaths/rebirths are handled by the QML life-end overlay without reopening it.
    rebirth_dialog = RebirthDialog(is_first_time=True)
    if rebirth_dialog.exec() != RebirthDialog.Accepted:
        sys.exit(0)

    selected_bonuses = rebirth_dialog.get_selected_bonuses()
    logging.info("Player selected bonuses: %s", selected_bonuses)

    if not engine.initialize(seed=None, selected_bonuses=selected_bonuses):
        logging.error("Failed to initialize engine")
        sys.exit(1)

    logging.info("Engine initialized with seed: %s", engine.world.seed)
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

    app.aboutToQuit.connect(engine.shutdown)
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
