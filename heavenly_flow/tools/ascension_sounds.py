"""Четыре звука режима, синтезированные кодом.

Звук здесь — не саундтрек, а подтверждение события. Их ровно четыре, и каждый
отвечает на вопрос «что сейчас произошло», не отвлекая от полосы:

* ``discovery``    — маленькая чаша: что-то стало понятно;
* ``breakthrough`` — большая чаша с нарастанием: царство сменилось;
* ``death``        — глухой уход без высоты: нить оборвалась;
* ``pause``        — вуаль: время остановлено.

Файлы лежат в репозитории готовыми, но родятся здесь: звук — такие же данные,
как занятие, и должен воспроизводиться из исходника, а не покупаться заново.

    python -m tools.ascension_sounds
"""

from __future__ import annotations

import argparse
import math
import struct
import wave
from pathlib import Path

import numpy as np

RATE = 44100
ROOT = Path(__file__).resolve().parent.parent
TARGET = ROOT / "ui" / "assets" / "ascension" / "sounds"


def envelope(length: int, attack: float, decay: float) -> np.ndarray:
    """Мягкая атака и длинный спад: щелчка на краях быть не должно."""
    time = np.arange(length) / RATE
    rise = np.clip(time / max(1e-4, attack), 0, 1) ** 1.5
    fall = np.exp(-time / max(1e-4, decay))
    return rise * fall


def bowl(seconds: float, base: float, partials, decay: float, attack: float = .006) -> np.ndarray:
    """Чаша, а не нота: обертоны негармоничные, поэтому звук не поёт, а звенит."""
    length = int(seconds * RATE)
    time = np.arange(length) / RATE
    out = np.zeros(length)
    for ratio, gain, detune in partials:
        # Лёгкая расстройка даёт биение — то, чем живой металл отличается от синуса.
        out += gain * np.sin(2 * math.pi * base * ratio * time)
        out += gain * .5 * np.sin(2 * math.pi * base * ratio * (1 + detune) * time)
    return out * envelope(length, attack, decay)


def noise_veil(seconds: float, cutoff: float, decay: float) -> np.ndarray:
    """Дыхание ткани: шум, сглаженный скользящим средним вместо фильтра."""
    length = int(seconds * RATE)
    raw = np.random.default_rng(20260820).standard_normal(length)
    window = max(2, int(RATE / cutoff))
    smoothed = np.convolve(raw, np.ones(window) / window, mode="same")
    return smoothed * envelope(length, .12, decay)


def thud(seconds: float, base: float, decay: float) -> np.ndarray:
    """Уход: высота падает и растворяется, различимой ноты не остаётся."""
    length = int(seconds * RATE)
    time = np.arange(length) / RATE
    sweep = base * np.exp(-time * 1.6)
    phase = 2 * math.pi * np.cumsum(sweep) / RATE
    body = np.sin(phase) * envelope(length, .02, decay)
    return body * .85 + noise_veil(seconds, 260, decay * .6) * .18


def normalise(signal: np.ndarray, peak: float) -> np.ndarray:
    highest = float(np.max(np.abs(signal))) or 1.0
    return signal / highest * peak


def write(path: Path, signal: np.ndarray) -> None:
    data = np.clip(signal, -1, 1)
    frames = (data * 32767).astype("<i2").tobytes()
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(RATE)
        handle.writeframes(frames)


def discovery() -> np.ndarray:
    # Маленькая чаша: коротко, светло, без торжественности.
    return normalise(bowl(1.5, 587.33, ((1, .6, .0016), (2.76, .22, .0021), (5.4, .08, .003)), .42), .55)


def breakthrough() -> np.ndarray:
    # Большая чаша: удар, затем медленное нарастание второго слоя — царство
    # меняется не мгновенно, и звук обязан это повторить.
    strike = bowl(3.4, 196.0, ((1, .7, .0011), (2.7, .28, .0014), (4.2, .12, .002), (6.9, .05, .0026)), 1.5)
    swell = bowl(3.4, 392.0, ((1, .34, .0009), (2.76, .12, .0016)), 1.9, attack=.9)
    return normalise(strike + swell * .8, .8)


def death() -> np.ndarray:
    return normalise(thud(2.6, 132.0, .85), .6)


def pause() -> np.ndarray:
    return normalise(noise_veil(.75, 900, .22), .32)


SOUNDS = {
    "discovery": discovery,
    "breakthrough": breakthrough,
    "death": death,
    "pause": pause,
}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default=str(TARGET))
    args = parser.parse_args()
    folder = Path(args.out)
    for name, make in SOUNDS.items():
        path = folder / f"{name}.wav"
        write(path, make())
        print(f"  {path.name}: {path.stat().st_size // 1024} КБ")
    print(f"Четыре звука записаны в {folder}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
