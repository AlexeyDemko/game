"""Запуск стенда поединка.

    cd game
    python -m combat_lab.run_duel

Стенд не запускает мир и не трогает сохранения: он собирает двух бойцов из
школ и порядка связки, считает поединок и проигрывает журнал.
"""

from __future__ import annotations

import sys
from pathlib import Path

if str(Path(__file__).resolve().parents[1]) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from PySide6.QtCore import QUrl  # noqa: E402
from PySide6.QtGui import QFont, QGuiApplication  # noqa: E402
from PySide6.QtQml import QQmlApplicationEngine  # noqa: E402
from PySide6.QtQuickControls2 import QQuickStyle  # noqa: E402

from combat_lab.duel.bridge import DuelBridge  # noqa: E402
from combat_lab.duel.sprites import install_sprite_provider  # noqa: E402


def main() -> int:
    QQuickStyle.setStyle("Basic")
    app = QGuiApplication(sys.argv)
    app.setApplicationName("MeCultivate Duel Lab")
    app.setFont(QFont("Segoe UI", 9))
    bridge = DuelBridge()
    engine = QQmlApplicationEngine()
    sprite_provider = install_sprite_provider(engine)
    engine.rootContext().setContextProperty("duelBridge", bridge)
    qml = Path(__file__).resolve().parent / "duel" / "qml" / "DuelLabWindow.qml"
    engine.load(QUrl.fromLocalFile(str(qml)))
    if not engine.rootObjects():
        print("Не удалось загрузить окно стенда поединка.", file=sys.stderr)
        return 1
    result = app.exec()
    _ = sprite_provider  # провайдер живёт не меньше QML-движка
    return result


if __name__ == "__main__":
    raise SystemExit(main())
