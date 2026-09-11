"""Prepare an ImageGen landmark for the MeCultivate map layer.

The built-in generator can occasionally return a checkerboard preview baked
into an RGB image even when true transparency was requested.  This tool turns
only the border-connected pale neutral preview field into alpha, preserves the
painted landmark, crops it with padding, and writes the 512px RGBA contract
used by QML.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter


def _connected_background(rgb: Image.Image) -> Image.Image:
    pixels = np.asarray(rgb.convert("RGB"), dtype=np.int16)
    light = pixels.min(axis=2) >= 228
    neutral = pixels.max(axis=2) - pixels.min(axis=2) <= 18

    # Zero is a possible background pixel, 255 is protected artwork. Filling
    # from all four corners means pale stone inside the city is never removed.
    candidate = Image.fromarray(np.where(light & neutral, 0, 255).astype(np.uint8), "L")
    draw = ImageDraw.Draw(candidate)
    corners = (
        (0, 0),
        (candidate.width - 1, 0),
        (0, candidate.height - 1),
        (candidate.width - 1, candidate.height - 1),
    )
    for corner in corners:
        if candidate.getpixel(corner) == 0:
            ImageDraw.floodfill(candidate, corner, 128, thresh=0)

    values = np.asarray(candidate)
    alpha = Image.fromarray(np.where(values == 128, 0, 255).astype(np.uint8), "L")
    return alpha.filter(ImageFilter.GaussianBlur(0.65))


def prepare(source: Path, destination: Path, size: int = 512) -> None:
    rgb = Image.open(source).convert("RGB")
    alpha = _connected_background(rgb)
    rgba = rgb.convert("RGBA")
    rgba.putalpha(alpha)

    bbox = alpha.point(lambda value: 255 if value >= 8 else 0).getbbox()
    if bbox is None:
        raise ValueError(f"no landmark foreground found in {source}")
    crop = rgba.crop(bbox)
    padding = max(12, round(max(crop.size) * 0.055))
    available = size - padding * 2
    scale = min(available / crop.width, available / crop.height)
    resized = crop.resize(
        (max(1, round(crop.width * scale)), max(1, round(crop.height * scale))),
        Image.Resampling.LANCZOS,
    )
    output = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    output.alpha_composite(
        resized,
        ((size - resized.width) // 2, (size - resized.height) // 2),
    )
    destination.parent.mkdir(parents=True, exist_ok=True)
    output.save(destination, optimize=True)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--size", type=int, default=512)
    args = parser.parse_args()
    prepare(args.source, args.destination, args.size)
    print(args.destination)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
