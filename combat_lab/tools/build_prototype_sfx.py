"""Собирает небольшой воспроизводимый банк звуков для Combat Feel-пробы.

Это не финальный саунд-пак. Файлы синтезируются из шума и простых тонов,
чтобы проверить тайминг, слои и полифонию до покупки или записи исходников.
"""

from __future__ import annotations

import math
import random
import struct
import wave
from pathlib import Path

RATE = 44_100
TARGET = Path(__file__).resolve().parents[1] / "assets" / "combat" / "audio" / "prototype"


def _envelope(position: float, attack: float, decay: float) -> float:
    if position < attack:
        return position / max(attack, 1e-6)
    return math.exp(-(position - attack) / max(decay, 1e-6))


def _noise(count: int, seed: int, smoothing: float = 0.72) -> list[float]:
    rng = random.Random(seed)
    out: list[float] = []
    state = 0.0
    for _ in range(count):
        state = state * smoothing + rng.uniform(-1.0, 1.0) * (1.0 - smoothing)
        out.append(state)
    return out


def _whoosh(seed: int, heavy: bool = False) -> list[float]:
    duration = 0.34 if heavy else 0.23
    count = int(RATE * duration)
    base = _noise(count, seed, 0.55 if heavy else 0.42)
    out = []
    for index, value in enumerate(base):
        t = index / RATE
        x = t / duration
        swell = math.sin(math.pi * min(1.0, x)) ** 2
        sweep = math.sin(2 * math.pi * (420 - 230 * x) * t) * 0.10
        out.append((value * (0.85 if heavy else 0.62) + sweep) * swell)
    return out


def _impact(seed: int, heavy: bool = False) -> list[float]:
    duration = 0.42 if heavy else 0.28
    count = int(RATE * duration)
    snap = _noise(count, seed, 0.22)
    body = _noise(count, seed + 19, 0.92)
    out = []
    for index in range(count):
        t = index / RATE
        fall = t / duration
        freq = (92 if heavy else 145) - (48 if heavy else 62) * fall
        thump = math.sin(2 * math.pi * freq * t) * _envelope(t, 0.004, 0.10 if heavy else 0.065)
        crack = snap[index] * _envelope(t, 0.005, 0.025)
        weight = body[index] * _envelope(t, 0.008, 0.16) * 0.55
        out.append(thump * (0.85 if heavy else 0.58) + crack * 0.36 + weight)
    return out


def _block(seed: int) -> list[float]:
    duration = 0.34
    count = int(RATE * duration)
    click = _noise(count, seed, 0.15)
    out = []
    for index in range(count):
        t = index / RATE
        metal = sum(math.sin(2 * math.pi * freq * t) for freq in (330, 510, 770)) / 3
        out.append(metal * _envelope(t, 0.008, 0.070) * 0.40
                   + click[index] * _envelope(t, 0.004, 0.018) * 0.24)
    return out


def _step(seed: int) -> list[float]:
    duration = 0.19
    count = int(RATE * duration)
    grit = _noise(count, seed, 0.78)
    return [
        (math.sin(2 * math.pi * (105 - 45 * t / duration) * t) * 0.48
         + grit[index] * 0.62) * _envelope(t, 0.003, 0.052)
        for index in range(count)
        for t in (index / RATE,)
    ]


def _fall(seed: int) -> list[float]:
    duration = 0.62
    count = int(RATE * duration)
    grit = _noise(count, seed, 0.84)
    out = []
    for index in range(count):
        t = index / RATE
        first = _envelope(max(0, t - 0.03), 0.002, 0.11) if t >= 0.03 else 0
        second = _envelope(max(0, t - 0.19), 0.002, 0.13) if t >= 0.19 else 0
        thud = math.sin(2 * math.pi * 68 * t) * (first + second * 0.72)
        scrape = grit[index] * max(0, 1 - t / duration) * 0.34
        out.append(thud * 0.7 + scrape)
    return out


def _breath(seed: int) -> list[float]:
    duration = 0.72
    count = int(RATE * duration)
    air = _noise(count, seed, 0.90)
    return [air[index] * (math.sin(math.pi * index / count) ** 1.5) * 0.7
            for index in range(count)]


def _energy(seed: int, blood: bool = False) -> list[float]:
    duration = 0.46
    count = int(RATE * duration)
    air = _noise(count, seed, 0.73)
    out = []
    for index in range(count):
        t = index / RATE
        x = t / duration
        if blood:
            tone = math.sin(2 * math.pi * (74 + 36 * x) * t) * 0.58
        else:
            tone = (math.sin(2 * math.pi * 320 * t)
                    + math.sin(2 * math.pi * 480 * t) * 0.25) * 0.19
        out.append((tone + air[index] * 0.42) * math.sin(math.pi * x))
    return out


def _bell() -> list[float]:
    # Inharmonic partials with unequal decay keep a low bell from becoming a sine beep.
    partials = ((174, 0.44, 0.86), (359, 0.21, 0.64), (493, 0.10, 0.48), (737, 0.05, 0.30))
    count = int(RATE * 1.5)
    out = []
    for index in range(count):
        t = index / RATE
        strike = max(0.0, t - 0.28)
        out.append(sum(math.sin(2 * math.pi * freq * strike) * weight
                       * _envelope(strike, 0.014, decay) for freq, weight, decay in partials)
                   if t >= 0.28 else 0.0)
    return out


def _write(name: str, samples: list[float]) -> None:
    # Do not normalize quiet air/steps up to the same peak as a heavy impact.
    smooth = []
    previous = 0.0
    fade = int(RATE * 0.025)
    for index, value in enumerate(samples):
        previous = previous * 0.48 + value * 0.52
        smooth.append(previous * min(1.0, (len(samples) - 1 - index) / fade))
    samples = smooth
    peak = max(1.0, max(abs(value) for value in samples))
    scale = 0.68 / peak
    payload = b"".join(struct.pack("<h", int(max(-1, min(1, value * scale)) * 32767))
                       for value in samples)
    with wave.open(str(TARGET / name), "wb") as stream:
        stream.setnchannels(1)
        stream.setsampwidth(2)
        stream.setframerate(RATE)
        stream.writeframes(payload)


def main() -> int:
    TARGET.mkdir(parents=True, exist_ok=True)
    assets = {
        "whoosh_light_1.wav": _whoosh(11),
        "whoosh_light_2.wav": _whoosh(17),
        "whoosh_heavy_1.wav": _whoosh(23, True),
        "whoosh_heavy_2.wav": _whoosh(29, True),
        "hit_light_1.wav": _impact(31),
        "hit_light_2.wav": _impact(37),
        "hit_heavy_1.wav": _impact(41, True),
        "hit_heavy_2.wav": _impact(43, True),
        "block_1.wav": _block(47),
        "block_2.wav": _block(53),
        "step.wav": _step(59),
        "fall.wav": _fall(61),
        "breath.wav": _breath(67),
        "qi.wav": _energy(71),
        "blood.wav": _energy(73, True),
        "bell.wav": _bell(),
    }
    for name, samples in assets.items():
        _write(name, samples)
    print(f"Combat prototype SFX: {len(assets)} files -> {TARGET}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
