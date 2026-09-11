"""Generate the single quiet event confirmation used by MeCultivate."""

from __future__ import annotations

import math
import random
import struct
import wave
from pathlib import Path


RATE = 44_100
ROOT = Path(__file__).resolve().parent.parent
TARGET = ROOT / "ui" / "assets" / "mecultivate" / "sounds" / "event.wav"


def sample(index: int) -> float:
    """A dry bamboo tap: short, low-volume and without a melodic tail."""
    time = index / RATE
    attack = min(1.0, time / .004)
    decay = math.exp(-time / .12)
    wood = (math.sin(2 * math.pi * 410 * time) * .55
            + math.sin(2 * math.pi * 690 * time) * .24
            + math.sin(2 * math.pi * 1130 * time) * .10)
    return wood * attack * decay


def main() -> int:
    random.seed(20260828)
    length = int(.55 * RATE)
    values = []
    for index in range(length):
        time = index / RATE
        noise = (random.random() * 2 - 1) * math.exp(-time / .026) * .09
        value = max(-1.0, min(1.0, (sample(index) + noise) * .38))
        values.append(struct.pack("<h", int(value * 32767)))
    TARGET.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(TARGET), "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(RATE)
        handle.writeframes(b"".join(values))
    print(f"{TARGET}: {TARGET.stat().st_size // 1024} КБ")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
