"""Build transparent production fighter frames from Combat Lab source atlases.

The Lab keeps the original large RGB sheets so art can still be tuned there.
The game ships small, already keyed PNG frames: production QML therefore does
not import the Lab image provider, NumPy, or any debug-only code at runtime.
"""

from __future__ import annotations

from pathlib import Path
import sys


PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from combat_lab.duel.sprites import (
    ATLAS,
    PALM_ATLAS,
    OPPONENT_ATLASES,
    _checker_frames_from,
    _frames_from,
    _transparent_frames_from,
)


OUTPUT_ROOT = PROJECT_ROOT / "heavenly_flow" / "ui" / "assets" / "mecultivate" / "combat" / "fighters"


def _write_set(name: str, frames) -> int:
    target = OUTPUT_ROOT / name
    target.mkdir(parents=True, exist_ok=True)
    written = 0
    for index, frame in enumerate(frames):
        path = target / f"{index}.png"
        if not frame.save(str(path), "PNG"):
            raise RuntimeError(f"Could not write combat frame: {path}")
        written += 1
    return written


def main() -> int:
    total = 0
    total += _write_set("hero", _frames_from(ATLAS))
    total += _write_set("hero-palm", _frames_from(PALM_ATLAS))
    total += _write_set("shadow", _checker_frames_from(OPPONENT_ATLASES["shadow"]))
    total += _write_set("beast", _transparent_frames_from(OPPONENT_ATLASES["beast"]))
    total += _write_set("stranger", _checker_frames_from(OPPONENT_ATLASES["stranger"]))
    print(f"MeCultivate combat assets: wrote {total} transparent frames to {OUTPUT_ROOT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
