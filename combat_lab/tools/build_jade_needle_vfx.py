"""Собирает production RGBA-лист Нефритовой иглы из исходника ImageGen.

ImageGen иногда рисует шахматную демонстрацию прозрачности в RGB. Этот скрипт
выполняется только при подготовке ассета: игра загружает уже очищенный PNG и не
тратит время на chroma key во время боя.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
from PySide6.QtGui import QImage

from combat_lab.duel.sprites import _key_checker


ROOT = (Path(__file__).resolve().parents[1] / "assets" / "combat" / "vfx"
        / "jade_needle")
SOURCE = ROOT / "jade_needle_source_v1.png"
TARGET = ROOT / "jade_needle_v1.png"
WIDTH = 1536
HEIGHT = 1024


def build(source_path: Path = SOURCE, target_path: Path = TARGET) -> Path:
    source = QImage(str(source_path))
    if source.isNull():
        raise FileNotFoundError(source_path)
    if (source.width(), source.height()) != (WIDTH, HEIGHT):
        raise ValueError(
            f"Ожидался лист {WIDTH}×{HEIGHT}, получен "
            f"{source.width()}×{source.height()}"
        )

    result = _key_checker(source).convertToFormat(QImage.Format.Format_RGBA8888)
    rows = np.frombuffer(result.bits(), dtype=np.uint8,
                         count=result.sizeInBytes()).reshape(
                             result.height(), result.bytesPerLine())
    rgba = rows[:, :result.width() * 4].reshape(result.height(),
                                                 result.width(), 4)
    rgb = rgba[:, :, :3].astype(np.int16)
    low = rgb.min(axis=2)
    spread = rgb.max(axis=2) - low
    alpha = rgba[:, :, 3].astype(np.float32)

    # У ImageGen серо-белая клетка смешивается с краем дымного мазка. Снимаем
    # лишь светлую нейтральную примесь; чёрная тушь и цветной нефрит остаются.
    neutral_haze = (spread <= 22) & (low >= 168)
    point = np.clip((low.astype(np.float32) - 168) / 58, 0, 1)
    fade = point * point * (3 - 2 * point)
    alpha[neutral_haze] *= 1 - fade[neutral_haze]
    alpha[alpha < 5] = 0
    rgba[:, :, 3] = np.rint(alpha).astype(np.uint8)
    rgba[rgba[:, :, 3] == 0, :3] = 0

    target_path.parent.mkdir(parents=True, exist_ok=True)
    if not result.save(str(target_path), "PNG"):
        raise OSError(f"Не удалось сохранить {target_path}")
    return target_path


if __name__ == "__main__":
    print(build())
