"""Запуск стенда боя.

    cd game
    python -m combat_lab.run_lab

Стенд не трогает сохранения игры и не запускает мир: он собирает бойца из
ползунков, вызывает настоящий боевой расчёт и показывает повтор.
"""

from __future__ import annotations

import sys
from pathlib import Path

if str(Path(__file__).resolve().parents[1]) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from PySide6.QtGui import QGuiApplication  # noqa: E402
from PySide6.QtQml import QQmlApplicationEngine  # noqa: E402
from PySide6.QtCore import QUrl  # noqa: E402

from combat_lab.lab_bridge import CombatLabBridge  # noqa: E402


def main() -> int:
    app = QGuiApplication(sys.argv)
    app.setApplicationName("MeCultivate Combat Lab")
    bridge = CombatLabBridge()
    engine = QQmlApplicationEngine()
    engine.rootContext().setContextProperty("labBridge", bridge)
    qml = Path(__file__).resolve().parent / "qml" / "CombatLabWindow.qml"
    engine.load(QUrl.fromLocalFile(str(qml)))
    if not engine.rootObjects():
        print("Не удалось загрузить окно стенда.", file=sys.stderr)
        return 1
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
