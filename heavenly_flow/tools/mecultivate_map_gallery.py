"""Render the three B4 maps with pilot landmarks revealed for visual QA."""

from __future__ import annotations

import argparse
import os
from pathlib import Path
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("QT_QUICK_BACKEND", "software")
if Path("C:/Windows/Fonts").is_dir():
    os.environ.setdefault("QT_QPA_FONTDIR", "C:/Windows/Fonts")

from PySide6.QtCore import QTimer, QUrl
from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuickControls2 import QQuickStyle

from core.mecultivate.prototype_state import PrototypeState
from core.mecultivate.prototype_world import DISCOVERED
from core.mecultivate.province import CURATED_SEEDS
from ui.mecultivate_prototype_bridge import MeCultivatePrototypeBridge


PROJECT_ROOT = Path(__file__).resolve().parents[1]
WINDOW = PROJECT_ROOT / "ui" / "qml" / "MeCultivatePrototypeWindow.qml"
OUTPUT_DIR = PROJECT_ROOT / ".artifacts" / "mecultivate" / "gallery"


def render(seed: str, selected_place_id: str = "") -> Path:
    model = PrototypeState(seed, province_mode=True)
    model.notice = None
    model.known_places.update(row.definition_id for row in model.map_places)
    for landmark in model.province.landmarks:
        definition = landmark.definition
        if definition.content_kind == "opportunity":
            model.opportunity_state[definition.content_id] = DISCOVERED
    if selected_place_id:
        place = model.province.place(selected_place_id)
        if place is None:
            raise KeyError(selected_place_id)
        model.x, model.y = place.x, place.y
        model.select_place(selected_place_id)

    engine = QQmlApplicationEngine()
    bridge = MeCultivatePrototypeBridge(parent=engine, model=model)
    engine.rootContext().setContextProperty("mecultivateBridge", bridge)
    engine.load(QUrl.fromLocalFile(str(WINDOW)))
    if not engine.rootObjects():
        raise RuntimeError(f"QML did not load for {seed}")
    QTimer.singleShot(650, QGuiApplication.instance().quit)
    QGuiApplication.instance().exec()
    suffix = f"-{selected_place_id}" if selected_place_id else ""
    output = OUTPUT_DIR / f"{model.province.layout_id}-{model.province.origin_id}{suffix}.png"
    output.parent.mkdir(parents=True, exist_ok=True)
    if not engine.rootObjects()[0].grabWindow().save(str(output)):
        raise RuntimeError(f"could not render {output}")
    del bridge
    del engine
    return output


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--place", default="",
                        choices=("", "rivergate_city", "cloud_step_sect"),
                        help="open one permanent place scene for UI review")
    args = parser.parse_args()
    QQuickStyle.setStyle("Basic")
    application = QGuiApplication.instance() or QGuiApplication(sys.argv)
    for seed in CURATED_SEEDS:
        print(render(seed, args.place).resolve())
    del application
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
