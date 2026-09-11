"""Render B4 authored base-map templates and clean ImageGen compositions."""

from __future__ import annotations

import argparse
import os
from pathlib import Path
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
if Path("C:/Windows/Fonts").is_dir():
    os.environ.setdefault("QT_QPA_FONTDIR", "C:/Windows/Fonts")

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QGuiApplication, QImage, QPainter, QPen, QPolygonF

from core.mecultivate.definitions.base_maps import (
    BASE_MAPS,
    BaseMapDefinition,
    base_map_for_layout,
    validate_base_map,
)


PROJECT_ROOT = Path(__file__).resolve().parents[1]
OUTPUT_DIR = PROJECT_ROOT / ".artifacts" / "mecultivate"
SIZE = (1600, 900)


def render(definition: BaseMapDefinition, output: Path) -> None:
    background = (PROJECT_ROOT / "ui" / "assets" / "maps"
                  / definition.temporary_asset_filename)
    source = QImage(str(background))
    if source.isNull():
        raise RuntimeError(f"temporary base map is unreadable: {background}")
    width, height = SIZE
    target = QImage(width, height, QImage.Format.Format_ARGB32_Premultiplied)
    target.fill(QColor("#e9e0cf"))
    painter = QPainter(target)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    scaled = source.scaled(width, height, Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                           Qt.TransformationMode.SmoothTransformation)
    painter.drawImage((width - scaled.width()) // 2, (height - scaled.height()) // 2, scaled)
    painter.fillRect(QRectF(0, 0, width, height), QColor(236, 231, 214, 128))
    colors = (QColor(100, 154, 113, 55), QColor(72, 137, 160, 55),
              QColor(119, 137, 102, 55), QColor(128, 111, 91, 55))
    painter.setFont(QFont("Segoe UI", 10))
    for index, zone in enumerate(definition.zones):
        painter.setPen(QPen(QColor(27, 63, 68, 205), 2, Qt.PenStyle.DashLine))
        painter.setBrush(colors[index % len(colors)])
        painter.drawPolygon(_polygon(zone.polygon, width, height))
        painter.setPen(QColor(18, 42, 46, 235))
        painter.drawText(_center(zone.polygon, width, height) + QPointF(-58, 4),
                         zone.debug_label)
    _draw_geometry(painter, definition, width, height, sockets=True)
    painter.setFont(QFont("Segoe UI Semibold", 11))
    painter.setPen(QColor(19, 48, 54, 240))
    painter.setBrush(QColor(237, 239, 222, 220))
    painter.drawRoundedRect(QRectF(18, 16, 520, 36), 4, 4)
    painter.drawText(QPointF(32, 40),
                     f"B4.6 · {definition.layout_id} · zones / water / routes / sockets")
    painter.end()
    output.parent.mkdir(parents=True, exist_ok=True)
    if not target.save(str(output)):
        raise RuntimeError(f"could not save template preview: {output}")


def render_composition(definition: BaseMapDefinition, output: Path) -> None:
    """Clean geography brief: no labels, old art, landmarks or UI."""
    width, height = SIZE
    target = QImage(width, height, QImage.Format.Format_ARGB32_Premultiplied)
    target.fill(QColor("#e9e0cf"))
    painter = QPainter(target)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    painter.setPen(Qt.PenStyle.NoPen)
    for zone in definition.zones:
        painter.setBrush(_zone_color(zone.terrain_tags))
        painter.drawPolygon(_polygon(zone.polygon, width, height))
    _draw_geometry(painter, definition, width, height, sockets=False)
    painter.end()
    output.parent.mkdir(parents=True, exist_ok=True)
    if not target.save(str(output)):
        raise RuntimeError(f"could not save composition sketch: {output}")


def _draw_geometry(painter: QPainter, definition: BaseMapDefinition,
                   width: int, height: int, *, sockets: bool) -> None:
    for waterway in definition.waterways:
        painter.setPen(QPen(QColor(105, 157, 171, 255),
                            max(5, int(waterway.width * width)),
                            Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap,
                            Qt.PenJoinStyle.RoundJoin))
        painter.drawPolyline(_polygon(waterway.points, width, height))
    for route in definition.route_corridors:
        painter.setPen(QPen(QColor(174, 137, 76, 210), 4,
                            Qt.PenStyle.DashLine, Qt.PenCapStyle.RoundCap,
                            Qt.PenJoinStyle.RoundJoin))
        painter.drawPolyline(_polygon(route.points, width, height))
    if not sockets:
        return
    painter.setFont(QFont("Segoe UI", 9))
    for socket in definition.sockets:
        point = _point(socket.point, width, height)
        color = QColor(222, 77, 60, 245) if socket.kind == "spawn" else QColor(244, 228, 151, 245)
        painter.fillRect(QRectF(point.x() - 5, point.y() - 5, 10, 10), color)
        painter.setPen(QColor(17, 38, 44, 245))
        painter.drawText(point + QPointF(8, -8), socket.debug_label)


def _zone_color(tags: tuple[str, ...]) -> QColor:
    tag_set = set(tags)
    if {"mountains", "quarry", "stone"} & tag_set:
        return QColor("#85877d")
    if {"hills", "ravines", "foothills"} & tag_set:
        return QColor("#9ca08a")
    if {"mire", "wetland"} & tag_set:
        return QColor("#8c9b83")
    if {"grove", "boundary"} & tag_set:
        return QColor("#98a683")
    if {"river", "ford"} & tag_set:
        return QColor("#b7c8b4")
    return QColor("#c0bea1")


def _point(point: tuple[float, float], width: int, height: int) -> QPointF:
    return QPointF(point[0] * width, point[1] * height)


def _polygon(points: tuple[tuple[float, float], ...], width: int, height: int) -> QPolygonF:
    return QPolygonF([_point(point, width, height) for point in points])


def _center(points: tuple[tuple[float, float], ...], width: int, height: int) -> QPointF:
    return QPointF(sum(x for x, _ in points) / len(points) * width,
                   sum(y for _, y in points) / len(points) * height)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--layout", choices=[row.layout_id for row in BASE_MAPS],
                        help="omit to render every authored base")
    args = parser.parse_args()
    definitions = ((base_map_for_layout(args.layout),) if args.layout else BASE_MAPS)
    application = QGuiApplication.instance() or QGuiApplication(sys.argv)
    for definition in definitions:
        if definition is None:
            return 2
        problems = validate_base_map(definition)
        if problems:
            print(f"MeCultivate B4 · {definition.layout_id}: errors")
            for problem in problems:
                print(f"  - {problem}")
            return 1
        preview = OUTPUT_DIR / f"{definition.layout_id.replace('_', '-')}-template.png"
        composition = OUTPUT_DIR / f"{definition.layout_id.replace('_', '-')}-composition.png"
        render(definition, preview)
        render_composition(definition, composition)
        print(f"MeCultivate B4 · {definition.layout_id}: OK")
        print(f"  preview {preview.resolve()}")
        print(f"  composition {composition.resolve()}")
    del application
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
