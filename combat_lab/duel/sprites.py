"""Растровые позы для отдельного Combat Lab.

Пробные листы созданы как обычные RGB PNG: генератор сохранил бумажный или
клетчатый фон вместо alpha. Провайдер снимает фон только в памяти и отдаёт QML
шесть общих состояний, шесть кадров ладони и три совместимых набора частей
рисованного рига. Исходники не меняются.
"""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QRectF, QSize, Qt
from PySide6.QtGui import QImage, QPainter
from PySide6.QtQuick import QQuickImageProvider

try:  # Combat Lab ускоряется с NumPy, но остаётся запускаемым без него.
    import numpy as np
except ImportError:  # pragma: no cover - основной стенд поставляется с NumPy
    np = None


FRAME_SIZE = 512
FRAME_COUNT = 6
PROVIDER_NAME = "combat-prototype"
ASSET_ROOT = (Path(__file__).resolve().parents[1]
              / "assets" / "combat" / "fighters" / "prototype_cultivator")
ATLAS = ASSET_ROOT / "key_poses_v3.png"
PALM_ATLAS = ASSET_ROOT / "palm_strike_v2.png"
PUPPET_ROOT = ASSET_ROOT.parent / "modular_puppet"
PUPPET_ATLASES = (
    PUPPET_ROOT / "wanderer_v1.png",
    PUPPET_ROOT / "monk_v1.png",
    PUPPET_ROOT / "adept_v1.png",
)
HYBRID_ROOT = ASSET_ROOT.parent / "hybrid_cultivator"
HYBRID_POSE_ATLASES = (
    HYBRID_ROOT / "silver_head_poses_v1.png",
)
HYBRID_PALM_ATLASES = (
    HYBRID_ROOT / "silver_head_palm_v1.png",
)
OPPONENT_ROOT = ASSET_ROOT.parent / "shadow_opponents"
OPPONENT_ATLASES = {
    "shadow": OPPONENT_ROOT / "shadow_wanderer_v1.png",
    "beast": OPPONENT_ROOT / "shadow_qilin_hound_v2.png",
    "stranger": ASSET_ROOT.parent / "faceless_wanderer" / "stranger_poses_v1.png",
}
HYBRID_POSE_ANCHORS = (
    (245, 185), (255, 205), (235, 205),
    (285, 225), (220, 205), (285, 385),
)
HYBRID_PALM_ANCHORS = (
    (260, 190), (265, 215), (225, 215),
    (295, 180), (240, 200), (230, 185),
)
HYBRID_POSE_ERASE = (
    (0, 0, 0, 0), (0, 0, 0, 0), (0, 0, 0, 0),
    (0, 0, 0, 0), (0, 0, 0, 0), (0, 0, 0, 0),
)
HYBRID_PALM_ERASE = (
    (0, 0, 0, 0), (0, 0, 0, 0), (0, 0, 0, 0),
    (315, 35, 65, 55), (270, 50, 65, 55), (0, 0, 0, 0),
)
PART_NAMES = ("head", "torso", "upper_arm", "forearm", "thigh", "shin")
PART_INDEX = {name: index for index, name in enumerate(PART_NAMES)}


def _smoothstep(edge0: float, edge1: float, value: float) -> float:
    point = max(0.0, min(1.0, (value - edge0) / (edge1 - edge0)))
    return point * point * (3.0 - 2.0 * point)


def _key_paper(image: QImage) -> QImage:
    """Убирает лишь светлый нейтральный фон с мягкой кромкой."""
    keyed = image.convertToFormat(QImage.Format.Format_RGBA8888)
    if np is not None:
        rows = np.frombuffer(keyed.bits(), dtype=np.uint8,
                             count=keyed.sizeInBytes()).reshape(
                                 keyed.height(), keyed.bytesPerLine())
        rgba = rows[:, :keyed.width() * 4].reshape(keyed.height(),
                                                   keyed.width(), 4)
        rgb = rgba[:, :, :3].astype(np.int32)
        low = rgb.min(axis=2)
        spread = rgb.max(axis=2) - low
        distance = ((rgb[:, :, 0] - 246) ** 2
                    + (rgb[:, :, 1] - 240) ** 2
                    + (rgb[:, :, 2] - 231) ** 2).astype(np.float32)
        neutral_point = np.clip((spread.astype(np.float32) / 255 - .10)
                                / (.24 - .10), 0, 1)
        neutral = 1 - neutral_point * neutral_point * (3 - 2 * neutral_point)
        paper_point = np.clip((distance - 18 ** 2) / (52 ** 2 - 18 ** 2),
                              0, 1)
        paper = 1 - paper_point * paper_point * (3 - 2 * paper_point)
        alpha = rgba[:, :, 3].astype(np.float32) * (1 - paper * neutral)
        rgba[:, :, 3] = np.rint(alpha).astype(np.uint8)
        return keyed
    pixels = keyed.bits()
    neutral = [1.0 - _smoothstep(.10, .24, value / 255.0)
               for value in range(256)]
    for at in range(0, keyed.sizeInBytes(), 4):
        red, green, blue = pixels[at], pixels[at + 1], pixels[at + 2]
        low = min(red, green, blue)
        spread = max(red, green, blue) - low
        distance = ((red - 246) ** 2 + (green - 240) ** 2
                    + (blue - 231) ** 2)
        paper = 1.0 - _smoothstep(18 ** 2, 52 ** 2, distance)
        alpha = 1.0 - paper * neutral[spread]
        pixels[at + 3] = round(pixels[at + 3] * alpha)
    return keyed


def _key_checker(image: QImage) -> QImage:
    """Снимает светлую нейтральную клетку, не трогая цветную живопись."""
    keyed = image.convertToFormat(QImage.Format.Format_RGBA8888)
    if np is not None:
        rows = np.frombuffer(keyed.bits(), dtype=np.uint8,
                             count=keyed.sizeInBytes()).reshape(
                                 keyed.height(), keyed.bytesPerLine())
        rgba = rows[:, :keyed.width() * 4].reshape(keyed.height(),
                                                   keyed.width(), 4)
        rgb = rgba[:, :, :3].astype(np.int16)
        low = rgb.min(axis=2)
        spread = rgb.max(axis=2) - low
        alpha = rgba[:, :, 3].astype(np.float32)
        clear = (spread <= 10) & (low >= 230)
        edge = (spread <= 14) & (low >= 206) & ~clear
        point = np.clip((low.astype(np.float32) - 206) / 24, 0, 1)
        smooth = point * point * (3 - 2 * point)
        alpha[clear] = 0
        alpha[edge] *= 1 - smooth[edge]
        rgba[:, :, 3] = np.rint(alpha).astype(np.uint8)
        return keyed
    pixels = keyed.bits()
    for at in range(0, keyed.sizeInBytes(), 4):
        red, green, blue = pixels[at], pixels[at + 1], pixels[at + 2]
        low = min(red, green, blue)
        spread = max(red, green, blue) - low
        if spread <= 10 and low >= 230:
            pixels[at + 3] = 0
        elif spread <= 14 and low >= 206:
            edge = _smoothstep(206, 230, low)
            pixels[at + 3] = round(pixels[at + 3] * (1.0 - edge))
    return keyed


def _clear_cell_bleed(frame: QImage) -> QImage:
    """Снимает несколько пикселей, куда генератор завёл соседнюю позу."""
    clean = frame.convertToFormat(QImage.Format.Format_RGBA8888)
    pixels = clean.bits()
    stride = clean.bytesPerLine()
    for y in range(clean.height()):
        for x in range(16):
            pixels[y * stride + x * 4 + 3] = 0
            pixels[y * stride + (clean.width() - 1 - x) * 4 + 3] = 0
    for y in list(range(6)) + list(range(clean.height() - 6, clean.height())):
        for x in range(clean.width()):
            pixels[y * stride + x * 4 + 3] = 0
    return clean


def _frames_from(atlas: Path) -> list[QImage]:
    source = QImage(str(atlas))
    if source.isNull():
        raise FileNotFoundError(f"Не загружен лист боевых поз: {atlas}")
    if source.width() != FRAME_SIZE * 3 or source.height() != FRAME_SIZE * 2:
        raise ValueError(
            f"Ожидался лист 1536×1024, получен {source.width()}×{source.height()}"
        )
    keyed = _key_paper(source)
    return [
        _clear_cell_bleed(keyed.copy((index % 3) * FRAME_SIZE,
                                     (index // 3) * FRAME_SIZE,
                                     FRAME_SIZE, FRAME_SIZE))
        for index in range(FRAME_COUNT)
    ]


def _checker_frames_from(atlas: Path) -> list[QImage]:
    """Читает лист с клетчатым фоном, сохраняя одинаковые границы поз."""
    source = QImage(str(atlas))
    if source.isNull():
        raise FileNotFoundError(f"Не загружен лист противника: {atlas}")
    if source.width() != FRAME_SIZE * 3 or source.height() != FRAME_SIZE * 2:
        raise ValueError(
            f"Ожидался лист 1536×1024, получен {source.width()}×{source.height()}"
        )
    keyed = _key_checker(source)
    return [
        _clear_cell_bleed(keyed.copy((index % 3) * FRAME_SIZE,
                                     (index // 3) * FRAME_SIZE,
                                     FRAME_SIZE, FRAME_SIZE))
        for index in range(FRAME_COUNT)
    ]


def _transparent_frames_from(atlas: Path) -> list[QImage]:
    """Режет уже подготовленный RGBA-лист без дорогого runtime key."""
    source = QImage(str(atlas))
    if source.isNull():
        raise FileNotFoundError(f"Не загружен прозрачный лист: {atlas}")
    if source.width() != FRAME_SIZE * 3 or source.height() != FRAME_SIZE * 2:
        raise ValueError(
            f"Ожидался лист 1536×1024, получен {source.width()}×{source.height()}"
        )
    if not source.hasAlphaChannel():
        raise ValueError(f"Лист обязан иметь alpha: {atlas}")
    source = source.convertToFormat(QImage.Format.Format_RGBA8888)
    return [
        _clear_cell_bleed(source.copy((index % 3) * FRAME_SIZE,
                                      (index // 3) * FRAME_SIZE,
                                      FRAME_SIZE, FRAME_SIZE))
        for index in range(FRAME_COUNT)
    ]


def _tight_crop(frame: QImage, padding: int = 5) -> QImage:
    """Убирает пустое поле ячейки, сохраняя небольшой запас для волос."""
    clean = frame.convertToFormat(QImage.Format.Format_RGBA8888)
    if np is not None:
        rows = np.frombuffer(clean.bits(), dtype=np.uint8,
                             count=clean.sizeInBytes()).reshape(
                                 clean.height(), clean.bytesPerLine())
        alpha = rows[:, :clean.width() * 4].reshape(clean.height(),
                                                    clean.width(), 4)[:, :, 3]
        occupied = np.argwhere(alpha > 18)
        if occupied.size == 0:
            return clean
        top, left = occupied.min(axis=0)
        bottom, right = occupied.max(axis=0)
        left = max(0, int(left) - padding)
        top = max(0, int(top) - padding)
        right = min(clean.width() - 1, int(right) + padding)
        bottom = min(clean.height() - 1, int(bottom) + padding)
        return clean.copy(left, top, right - left + 1, bottom - top + 1)
    pixels = clean.bits()
    stride = clean.bytesPerLine()
    left, top = clean.width(), clean.height()
    right = bottom = -1
    for y in range(clean.height()):
        row = y * stride
        for x in range(clean.width()):
            if pixels[row + x * 4 + 3] <= 18:
                continue
            left = min(left, x)
            right = max(right, x)
            top = min(top, y)
            bottom = max(bottom, y)
    if right < left or bottom < top:
        return clean
    left = max(0, left - padding)
    top = max(0, top - padding)
    right = min(clean.width() - 1, right + padding)
    bottom = min(clean.height() - 1, bottom + padding)
    return clean.copy(left, top, right - left + 1, bottom - top + 1)


def _parts_from(atlas: Path) -> list[QImage]:
    source = QImage(str(atlas))
    if source.isNull():
        raise FileNotFoundError(f"Не загружен лист частей бойца: {atlas}")
    if source.width() != FRAME_SIZE * 3 or source.height() != FRAME_SIZE * 2:
        raise ValueError(
            f"Ожидался лист частей 1536×1024, получен "
            f"{source.width()}×{source.height()}"
        )
    keyed = _key_checker(source)
    return [
        _tight_crop(_clear_cell_bleed(
            keyed.copy((index % 3) * FRAME_SIZE,
                       (index // 3) * FRAME_SIZE,
                       FRAME_SIZE, FRAME_SIZE)
        ))
        for index in range(FRAME_COUNT)
    ]


def _overlay_frames_from(atlas: Path) -> list[QImage]:
    """Читает полноразмерные слои головы без обрезки координат ячейки."""
    source = QImage(str(atlas))
    if source.isNull():
        raise FileNotFoundError(f"Не загружен лист гибридной головы: {atlas}")
    if source.width() != FRAME_SIZE * 3 or source.height() != FRAME_SIZE * 2:
        raise ValueError(
            f"Ожидался лист головы 1536×1024, получен "
            f"{source.width()}×{source.height()}"
        )
    keyed = _key_checker(source)
    return [
        _clear_cell_bleed(keyed.copy((index % 3) * FRAME_SIZE,
                                     (index // 3) * FRAME_SIZE,
                                     FRAME_SIZE, FRAME_SIZE))
        for index in range(FRAME_COUNT)
    ]


def _replace_head(body: QImage, overlay: QImage, erase: QImage) -> QImage:
    """Заменяет верхний портретный слой, не разрезая остальное тело."""
    result = body.convertToFormat(QImage.Format.Format_ARGB32_Premultiplied)
    painter = QPainter(result)
    painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_DestinationOut)
    painter.drawImage(0, 0, erase)
    painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceOver)
    painter.drawImage(0, 0, overlay)
    painter.end()
    return result


def _normalise_overlay(frame: QImage, scale: float,
                       anchor: tuple[int, int]) -> QImage:
    """Сводит неточный лист ImageGen к проверенной точке воротника."""
    crop = _tight_crop(frame, padding=0)
    width = max(1, round(crop.width() * scale))
    height = max(1, round(crop.height() * scale))
    fitted = crop.scaled(width, height, Qt.AspectRatioMode.KeepAspectRatio,
                         Qt.TransformationMode.SmoothTransformation)
    result = QImage(FRAME_SIZE, FRAME_SIZE,
                    QImage.Format.Format_ARGB32_Premultiplied)
    result.fill(0)
    painter = QPainter(result)
    painter.drawImage(round(anchor[0] - fitted.width() / 2),
                      anchor[1] - fitted.height(), fitted)
    painter.end()
    return result


def _erase_layer(overlay: QImage, rect: tuple[int, int, int, int]) -> QImage:
    """Убирает лишь остаток исходного узла или лица, не задевая одежду."""
    if rect[2] <= 0 or rect[3] <= 0:
        return overlay
    result = overlay.convertToFormat(QImage.Format.Format_ARGB32_Premultiplied)
    painter = QPainter(result)
    painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceOver)
    painter.setBrush(Qt.GlobalColor.white)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.drawEllipse(QRectF(*rect))
    painter.end()
    return result


def _hybrid_sets(body: list[QImage], atlases: tuple[Path, ...],
                 anchors: tuple[tuple[int, int], ...],
                 scales: tuple[float, ...],
                 erase_rects: tuple[tuple[int, int, int, int], ...]) -> list[list[QImage]]:
    """Нулевая внешность — исходник; остальные заменяют лишь голову."""
    overlays = [
        [_normalise_overlay(frame, scales[style], anchors[index])
         for index, frame in enumerate(_overlay_frames_from(path))]
        for style, path in enumerate(atlases)
    ]
    erase = [_erase_layer(overlays[-1][index], erase_rects[index])
             for index in range(FRAME_COUNT)]
    return [body] + [
        [_replace_head(body[index], layer[index], erase[index])
         for index in range(FRAME_COUNT)]
        for layer in overlays
    ]


class PrototypeSpriteProvider(QQuickImageProvider):
    """Кэш кадров и частей: ``image://combat-prototype/part/head/0``."""

    def __init__(self, atlas: Path = ATLAS, palm_atlas: Path = PALM_ATLAS) -> None:
        super().__init__(QQuickImageProvider.ImageType.Image)
        self.frames = _frames_from(atlas)
        self.palm_frames = _frames_from(palm_atlas)
        self.opponent_frames = {
            "shadow": _checker_frames_from(OPPONENT_ATLASES["shadow"]),
            "beast": _transparent_frames_from(OPPONENT_ATLASES["beast"]),
            "stranger": _checker_frames_from(OPPONENT_ATLASES["stranger"]),
        }
        self.puppet_parts = [_parts_from(path) for path in PUPPET_ATLASES]
        self.hybrid_frames = _hybrid_sets(
            self.frames, HYBRID_POSE_ATLASES, HYBRID_POSE_ANCHORS,
            (0.55,), HYBRID_POSE_ERASE
        )
        self.hybrid_palm_frames = _hybrid_sets(
            self.palm_frames, HYBRID_PALM_ATLASES, HYBRID_PALM_ANCHORS,
            (0.47,), HYBRID_PALM_ERASE
        )

    def requestImage(self, image_id: str, size: QSize,
                     requested_size: QSize) -> QImage:  # noqa: N802 (Qt API)
        parts = image_id.split("/")
        if len(parts) >= 3 and parts[0] == "opponent":
            opponent_id = parts[1]
            if opponent_id not in self.opponent_frames:
                opponent_id = "shadow"
            try:
                index = max(0, min(FRAME_COUNT - 1, int(parts[2])))
            except ValueError:
                index = 0
            frame = self.opponent_frames[opponent_id][index]
        elif len(parts) >= 4 and parts[0] == "hybrid":
            group = parts[1]
            try:
                style_index = max(0, min(len(self.hybrid_frames) - 1,
                                         int(parts[2])))
                index = max(0, min(FRAME_COUNT - 1, int(parts[3])))
            except ValueError:
                style_index = 0
                index = 0
            rows = (self.hybrid_palm_frames if group == "palm"
                    else self.hybrid_frames)
            frame = rows[style_index][index]
        elif len(parts) >= 3 and parts[0] == "part":
            part_index = PART_INDEX.get(parts[1], 0)
            try:
                style_index = max(0, min(len(self.puppet_parts) - 1,
                                         int(parts[2])))
            except ValueError:
                style_index = 0
            frame = self.puppet_parts[style_index][part_index]
        else:
            try:
                group = parts[0] if len(parts) > 1 else "pose"
                index = max(0, min(FRAME_COUNT - 1, int(parts[-1])))
            except (TypeError, ValueError):
                group = "pose"
                index = 0
            frame = self.palm_frames[index] if group == "palm" else self.frames[index]
        size.setWidth(frame.width())
        size.setHeight(frame.height())
        if requested_size.isValid() and not requested_size.isEmpty():
            return frame.scaled(requested_size)
        return frame


def install_sprite_provider(engine) -> PrototypeSpriteProvider:
    """Регистрирует провайдер и возвращает ссылку для явного владения."""
    provider = PrototypeSpriteProvider()
    engine.addImageProvider(PROVIDER_NAME, provider)
    return provider
