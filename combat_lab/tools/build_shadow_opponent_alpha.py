"""Запекает настоящий alpha для дымного зверя вместо runtime-клетки."""

from __future__ import annotations

from pathlib import Path

import numpy as np
from PySide6.QtGui import QImage

from combat_lab.duel.sprites import _key_checker


ROOT = (Path(__file__).resolve().parents[1] / "assets" / "combat" / "fighters"
        / "shadow_opponents")
SOURCE = ROOT / "shadow_qilin_hound_v1.png"
TARGET = ROOT / "shadow_qilin_hound_v2.png"


def build(source_path: Path = SOURCE, target_path: Path = TARGET) -> Path:
    source = QImage(str(source_path))
    if source.isNull():
        raise FileNotFoundError(source_path)
    if (source.width(), source.height()) != (1536, 1024):
        raise ValueError("Лист зверя должен быть 1536×1024")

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

    # В дыме клетка смешана с серым мазком. Сохраняем тёмное тело и цветной
    # холодный огонь, но постепенно снимаем светлую нейтральную примесь.
    neutral = (spread <= 24) & (low >= 150)
    point = np.clip((low.astype(np.float32) - 150) / 70, 0, 1)
    fade = point * point * (3 - 2 * point)
    alpha[neutral] *= 1 - fade[neutral]
    alpha[alpha < 7] = 0
    rgba[:, :, 3] = np.rint(alpha).astype(np.uint8)
    rgba[rgba[:, :, 3] == 0, :3] = 0

    if not result.save(str(target_path), "PNG"):
        raise OSError(f"Не удалось сохранить {target_path}")
    return target_path


if __name__ == "__main__":
    print(build())
