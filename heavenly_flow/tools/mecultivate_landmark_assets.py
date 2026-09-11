"""Turn ImageGen landmark plates into small, verified RGBA map assets.

Image generation currently returns a painted transparency checkerboard.  This
step removes only the light neutral plate, preserves coloured/ink pixels,
crops the painted bounds and puts the result on a real transparent 512 square.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image


PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = PROJECT_ROOT / "ui" / "assets" / "maps" / "mecultivate" / "landmarks" / "raw"
OUTPUT_DIR = RAW_DIR.parent
ASSETS = {
    "bell-ruins-raw.png": "bell-ruins.png",
    "stone-quarry-raw.png": "stone-quarry.png",
    "iron-grove-raw.png": "iron-grove.png",
}
OUTPUT_SIZE = 512


def process(source_path: Path, output_path: Path) -> dict[str, float | int]:
    source = Image.open(source_path).convert("RGB")
    rgb = np.asarray(source, dtype=np.float32)
    darkest = rgb.min(axis=2)
    spread = rgb.max(axis=2) - darkest

    # Both checkerboard colours are bright neutral greys. Ink and mineral
    # pigment are either darker or chromatic; the max also retains pale warm
    # stone while rejecting the neutral squares behind it.
    dark_alpha = np.clip((235.0 - darkest) * 10.0, 0.0, 255.0)
    colour_alpha = np.clip((spread - 4.0) * 15.0, 0.0, 255.0)
    alpha = np.maximum(dark_alpha, colour_alpha).astype(np.uint8)
    alpha[(darkest > 226.0) & (spread < 7.0)] = 0

    bounds = np.argwhere(alpha > 8)
    if not bounds.size:
        raise RuntimeError(f"no painted landmark pixels: {source_path}")
    top, left = bounds.min(axis=0)
    bottom, right = bounds.max(axis=0) + 1
    padding = max(12, int(max(bottom - top, right - left) * 0.065))
    top, left = max(0, top - padding), max(0, left - padding)
    bottom = min(source.height, bottom + padding)
    right = min(source.width, right + padding)

    rgba = np.dstack((rgb.astype(np.uint8), alpha))
    cropped = Image.fromarray(rgba, "RGBA").crop((left, top, right, bottom))
    scale = min((OUTPUT_SIZE - 32) / cropped.width,
                (OUTPUT_SIZE - 32) / cropped.height)
    resized = cropped.resize(
        (max(1, round(cropped.width * scale)), max(1, round(cropped.height * scale))),
        Image.Resampling.LANCZOS,
    )
    output = Image.new("RGBA", (OUTPUT_SIZE, OUTPUT_SIZE), (0, 0, 0, 0))
    output.alpha_composite(
        resized,
        ((OUTPUT_SIZE - resized.width) // 2, (OUTPUT_SIZE - resized.height) // 2),
    )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output.save(output_path, optimize=True)
    return validate(output_path)


def validate(path: Path) -> dict[str, float | int]:
    image = Image.open(path)
    if image.mode != "RGBA" or image.size != (OUTPUT_SIZE, OUTPUT_SIZE):
        raise RuntimeError(f"{path}: expected 512x512 RGBA")
    alpha = np.asarray(image.getchannel("A"), dtype=np.uint8)
    transparent = float(np.mean(alpha == 0))
    opaque = float(np.mean(alpha >= 240))
    feathered = float(np.mean((alpha > 0) & (alpha < 240)))
    corners = (alpha[0, 0], alpha[0, -1], alpha[-1, 0], alpha[-1, -1])
    if transparent < 0.30 or opaque < 0.04 or feathered < 0.002:
        raise RuntimeError(
            f"{path}: suspect alpha transparent={transparent:.3f} "
            f"opaque={opaque:.3f} feathered={feathered:.3f}")
    if any(corners):
        raise RuntimeError(f"{path}: non-transparent corner")
    return {
        "width": image.width,
        "height": image.height,
        "transparent": round(transparent, 4),
        "opaque": round(opaque, 4),
        "feathered": round(feathered, 4),
    }


def main() -> int:
    for raw_name, output_name in ASSETS.items():
        source = RAW_DIR / raw_name
        output = OUTPUT_DIR / output_name
        if not source.is_file():
            raise FileNotFoundError(source)
        print(output_name, process(source, output))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
