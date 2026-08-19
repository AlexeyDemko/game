"""Local session telemetry for the Path of Ascension.

Balance for an idle game cannot be judged by the author's memory of an evening.
The question the design document actually asks — "does the player see a new
possibility every 15–25 minutes?" — is a measurement, and this module makes it
one.

Everything is written to a plain JSON-lines file next to the save and **never
leaves the machine**: there is no network code here, and there is no identifier
of any kind. The file is a development instrument; deleting it costs nothing.

Two kinds of records:

* **events** — a decision, a realm reached, a bar blocking, a death;
* **spans** — how the seconds were actually spent, flushed periodically so the
  file stays small and survives a crash.
"""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Callable

SCHEMA = 1
FLUSH_EVERY_SECONDS = 30.0

# Everything the player consciously chose. The gap between two of these is the
# metric the whole balance pass is judged by.
DECISION_KINDS = frozenset({
    "activity", "path", "breakthrough", "aid", "technique",
    "rebirth", "legacy", "origin", "memory", "devour",
})

# How a second of real time was spent.
STATE_RUNNING = "running"
STATE_BLOCKED = "blocked"
STATE_IDLE = "idle"
STATE_DEAD = "dead"
STATE_PAUSED = "paused"


class NullTelemetry:
    """Does nothing, costs nothing. The default so the model stays testable."""

    enabled = False

    def event(self, kind: str, **detail) -> None: ...
    def spend(self, seconds: float, state: str, activity_id: str = "") -> None: ...
    def flush(self) -> None: ...


class SessionTelemetry:
    def __init__(self, path: Path, *, clock: Callable[[], float] = time.time) -> None:
        self.path = Path(path)
        self.clock = clock
        self.enabled = True
        self.started = float(clock())
        self._buffer: list[dict] = []
        self._spans: dict[tuple[str, str], float] = {}
        self._last_flush = self.started
        self.event("session_start", schema=SCHEMA)

    # ------------------------------------------------------------- запись

    def event(self, kind: str, **detail) -> None:
        row = {"at": round(float(self.clock()) - self.started, 3), "kind": kind}
        if kind in DECISION_KINDS:
            row["decision"] = True
        row.update(detail)
        self._buffer.append(row)
        if kind in ("death", "rebirth", "session_end"):
            self.flush()

    def spend(self, seconds: float, state: str, activity_id: str = "") -> None:
        """Account for elapsed real time. Called every tick, writes rarely."""
        if seconds <= 0:
            return
        key = (state, activity_id)
        self._spans[key] = self._spans.get(key, 0.0) + float(seconds)
        if float(self.clock()) - self._last_flush >= FLUSH_EVERY_SECONDS:
            self.flush()

    def flush(self) -> None:
        if self._spans:
            self._buffer.append({
                "at": round(float(self.clock()) - self.started, 3),
                "kind": "spans",
                "spans": [{"state": state, "activity": activity, "seconds": round(value, 2)}
                          for (state, activity), value in sorted(self._spans.items())],
            })
            self._spans.clear()
        if not self._buffer:
            return
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8") as handle:
            for row in self._buffer:
                handle.write(json.dumps(row, ensure_ascii=False) + "\n")
        self._buffer.clear()
        self._last_flush = float(self.clock())


def read(path: Path) -> list[dict]:
    rows: list[dict] = []
    file = Path(path)
    if not file.exists():
        return rows
    for line in file.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return rows
