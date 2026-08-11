"""Interactive living world map for Heavenly Flow."""

from __future__ import annotations

import math
import random
from typing import Optional

from PySide6.QtCore import QPointF, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QBrush, QColor, QFont, QPainter, QPen, QRadialGradient
from PySide6.QtWidgets import QWidget

from ui.styles import COLORS, FONTS


class WorldMapWidget(QWidget):
    """
    Lightweight node map for the MVP world.

    Regions are generated as connected "islands" and NPCs are animated as small
    living points around their current region. When NPC.region_id changes, their
    visual point travels smoothly to the new region instead of teleporting.
    """

    regionSelected = Signal(int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumHeight(430)
        self.setMouseTracking(True)

        self.world = None
        self.player = None
        self.known_npc_ids: set[int] = set()
        self.tracked_npc_ids: set[int] = set()
        self.selected_region_id: Optional[int] = None

        self._region_norm: dict[int, QPointF] = {}
        self._npc_visual: dict[int, QPointF] = {}
        self._npc_phase: dict[int, float] = {}
        self._screen_region_centers: dict[int, QPointF] = {}
        self._visual_time = 0.0
        self._world_seed = None

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._advance_animation)
        self._timer.start(50)

    def set_world(self, world, player=None) -> None:
        self.world = world
        self.player = player
        seed = getattr(world, "seed", None) if world else None
        if seed != self._world_seed:
            self._world_seed = seed
            self._build_region_layout()
            self._npc_visual.clear()
            self._npc_phase.clear()
        self.update()

    def set_player(self, player) -> None:
        self.player = player
        self.update()

    def set_known_npcs(self, npc_ids: set[int]) -> None:
        self.known_npc_ids = set(npc_ids)

    def set_tracked_npcs(self, npc_ids: set[int]) -> None:
        self.tracked_npc_ids = set(npc_ids)

    def _build_region_layout(self) -> None:
        self._region_norm.clear()
        if not self.world or not self.world.regions:
            return

        rng = random.Random(str(getattr(self.world, "seed", "world")) + "-map")
        regions = list(self.world.regions)
        count = len(regions)

        if count == 1:
            self._region_norm[regions[0].id] = QPointF(0.5, 0.5)
            return

        # Organic ring rather than a sterile list/grid. Connections are still
        # driven by the actual Region.connections graph.
        for index, region in enumerate(regions):
            angle = (math.tau * index / count) - math.pi / 2
            angle += rng.uniform(-0.24, 0.24)
            radius_x = 0.31 + rng.uniform(-0.045, 0.055)
            radius_y = 0.29 + rng.uniform(-0.045, 0.055)
            x = 0.5 + math.cos(angle) * radius_x
            y = 0.5 + math.sin(angle) * radius_y
            self._region_norm[region.id] = QPointF(x, y)

    def _map_rect(self) -> QRectF:
        margin = 38.0
        return QRectF(margin, margin, max(1.0, self.width() - margin * 2), max(1.0, self.height() - margin * 2))

    def _region_center(self, region_id: int) -> QPointF:
        norm = self._region_norm.get(region_id, QPointF(0.5, 0.5))
        rect = self._map_rect()
        return QPointF(rect.left() + norm.x() * rect.width(), rect.top() + norm.y() * rect.height())

    def _npc_target(self, npc) -> QPointF:
        center = self._region_center(npc.region_id)
        phase = self._npc_phase.setdefault(npc.id, (npc.id or 1) * 1.731)
        orbit = 19.0 + ((npc.id or 1) % 5) * 4.0
        angle = phase + self._visual_time * (0.26 + ((npc.id or 1) % 4) * 0.035)
        return QPointF(
            center.x() + math.cos(angle) * orbit,
            center.y() + math.sin(angle * 1.17) * orbit * 0.62,
        )

    def _advance_animation(self) -> None:
        if not self.world:
            return
        self._visual_time += 0.05

        alive_ids = set()
        for npc in getattr(self.world, "npcs", []):
            if not npc.is_alive:
                continue
            alive_ids.add(npc.id)
            target = self._npc_target(npc)
            current = self._npc_visual.get(npc.id)
            if current is None:
                self._npc_visual[npc.id] = QPointF(target)
                continue

            # Slow enough to visibly travel between regions, fast enough to keep
            # the map feeling active when many ticks are processed at x4/x8.
            alpha = 0.085
            self._npc_visual[npc.id] = QPointF(
                current.x() + (target.x() - current.x()) * alpha,
                current.y() + (target.y() - current.y()) * alpha,
            )

        for npc_id in list(self._npc_visual):
            if npc_id not in alive_ids:
                self._npc_visual.pop(npc_id, None)

        self.update()

    def paintEvent(self, event) -> None:  # noqa: N802 - Qt API
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)
        painter.fillRect(self.rect(), QColor(COLORS["background_medium"]))

        # Subtle Dao grid gives the otherwise abstract map visual structure.
        grid_pen = QPen(QColor(48, 61, 92, 70), 1)
        painter.setPen(grid_pen)
        spacing = 44
        for x in range(0, self.width(), spacing):
            painter.drawLine(x, 0, x, self.height())
        for y in range(0, self.height(), spacing):
            painter.drawLine(0, y, self.width(), y)

        if not self.world:
            painter.setPen(QColor(COLORS["text_secondary"]))
            painter.drawText(self.rect(), Qt.AlignCenter, "The world has not yet taken form.")
            return

        self._screen_region_centers = {
            region.id: self._region_center(region.id) for region in self.world.regions
        }

        # Ley-line / road connections.
        drawn = set()
        painter.setPen(QPen(QColor(77, 111, 157, 145), 2))
        for region in self.world.regions:
            a = self._screen_region_centers[region.id]
            for other_id in region.connections:
                edge = tuple(sorted((region.id, other_id)))
                if edge in drawn or other_id not in self._screen_region_centers:
                    continue
                drawn.add(edge)
                b = self._screen_region_centers[other_id]
                painter.drawLine(a, b)

        # Regions.
        for region in self.world.regions:
            center = self._screen_region_centers[region.id]
            radius = 42.0 + region.qi_density * 1.9
            selected = region.id == self.selected_region_id
            player_here = self.player is not None and self.player.region_id == region.id

            glow = QRadialGradient(center, radius * 1.35)
            if player_here:
                glow.setColorAt(0.0, QColor(0, 255, 136, 115))
                glow.setColorAt(1.0, QColor(0, 255, 136, 0))
            else:
                glow.setColorAt(0.0, QColor(40, 105, 164, 90))
                glow.setColorAt(1.0, QColor(40, 105, 164, 0))
            painter.setPen(Qt.NoPen)
            painter.setBrush(QBrush(glow))
            painter.drawEllipse(center, radius * 1.35, radius * 1.35)

            fill = QColor(18, 55 + region.qi_density * 5, 88 + region.qi_density * 7, 235)
            border = QColor(COLORS["accent_jade"] if player_here else COLORS["border"])
            if selected:
                border = QColor(COLORS["accent_gold"])
            painter.setBrush(fill)
            painter.setPen(QPen(border, 3 if selected or player_here else 2))
            painter.drawEllipse(center, radius, radius)

            painter.setPen(QColor(COLORS["text_primary"]))
            font = QFont(FONTS["body"].split(",")[0], 9)
            font.setBold(True)
            painter.setFont(font)
            text_rect = QRectF(center.x() - 78, center.y() - 13, 156, 26)
            painter.drawText(text_rect, Qt.AlignCenter, region.name)

            painter.setPen(QColor(COLORS["text_secondary"]))
            painter.setFont(QFont(FONTS["body"].split(",")[0], 7))
            meta_rect = QRectF(center.x() - 78, center.y() + 14, 156, 22)
            painter.drawText(meta_rect, Qt.AlignCenter, f"Qi {region.qi_density} • Danger {region.danger_level}")

        # NPC points. Unknown lives are muted; acquaintances and tracked NPCs are
        # progressively brighter so emotional investment is visible on the map.
        for npc in getattr(self.world, "npcs", []):
            if not npc.is_alive:
                continue
            pos = self._npc_visual.get(npc.id, self._npc_target(npc))
            if npc.id in self.tracked_npc_ids:
                color = QColor(255, 210, 75)
                size = 5.8
            elif npc.id in self.known_npc_ids:
                color = QColor(111, 196, 255)
                size = 4.6
            else:
                color = QColor(168, 176, 195, 145)
                size = 3.2
            painter.setPen(Qt.NoPen)
            painter.setBrush(color)
            painter.drawEllipse(pos, size, size)

        # Player marker is deliberately unmistakable.
        if self.player:
            center = self._region_center(self.player.region_id)
            pulse = 8.0 + math.sin(self._visual_time * 4.0) * 1.5
            painter.setBrush(QColor(COLORS["accent_jade"]))
            painter.setPen(QPen(QColor(255, 255, 255, 220), 1.5))
            painter.drawEllipse(center, pulse, pulse)

            painter.setPen(QColor(COLORS["text_primary"]))
            player_font = QFont(FONTS["body"].split(",")[0], 8)
            player_font.setBold(True)
            painter.setFont(player_font)
            painter.drawText(
                QRectF(center.x() - 75, center.y() - 70, 150, 20),
                Qt.AlignCenter,
                "YOU",
            )

        painter.setPen(QColor(COLORS["text_muted"]))
        painter.setFont(QFont(FONTS["body"].split(",")[0], 8))
        painter.drawText(
            QRectF(14, self.height() - 28, self.width() - 28, 20),
            Qt.AlignLeft,
            "Click a region for details • moving points are living cultivators",
        )

    def mousePressEvent(self, event) -> None:  # noqa: N802 - Qt API
        if not self._screen_region_centers:
            return
        click = event.position()
        nearest_id = None
        nearest_distance = 10_000.0
        for region_id, center in self._screen_region_centers.items():
            distance = math.hypot(click.x() - center.x(), click.y() - center.y())
            if distance < nearest_distance:
                nearest_distance = distance
                nearest_id = region_id

        if nearest_id is not None and nearest_distance <= 72.0:
            self.selected_region_id = nearest_id
            self.regionSelected.emit(nearest_id)
            self.update()
