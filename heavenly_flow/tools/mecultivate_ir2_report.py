"""Run actual Qt pointer/geometry gates and capture each IR2 page state."""
import os
from pathlib import Path
import unittest


def main():
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    os.environ.setdefault("QT_QUICK_CONTROLS_STYLE", "Basic")
    os.environ.setdefault("IR2_CAPTURE_DIR", str(Path(".artifacts/ir2/ui").resolve()))
    suite = unittest.defaultTestLoader.loadTestsFromName("tests.test_mecultivate_ir2_ui")
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    print("IR2 screenshots:", os.environ["IR2_CAPTURE_DIR"])
    print("Offscreen input/geometry is not a human playtest or a frame-time benchmark.")
    return 0 if result.wasSuccessful() and not result.skipped else 1


if __name__ == "__main__":
    raise SystemExit(main())
