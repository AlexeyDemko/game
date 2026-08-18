"""Versioned named RNG streams and legacy-random compatibility scopes."""

from __future__ import annotations

import base64
import hashlib
import pickle
import random
import secrets
from contextlib import contextmanager
from dataclasses import dataclass
from typing import Iterable, Iterator, MutableSequence, Optional, Sequence, TypeVar


T = TypeVar("T")


def new_root_seed() -> str:
    """Generate a root seed only when the player did not provide one."""
    return secrets.token_hex(16)


@dataclass
class RngSnapshot:
    name: str
    algorithm_version: int
    operation_count: int
    state: str

    def to_dict(self, include_state: bool = True) -> dict:
        data = {
            "name": self.name,
            "algorithm_version": self.algorithm_version,
            "operation_count": self.operation_count,
        }
        if include_state:
            data["state"] = self.state
        else:
            data["state_hash"] = hashlib.sha256(self.state.encode("ascii")).hexdigest()
        return data


class TrackedRandom:
    """Small ``random.Random``-compatible facade with a persistent operation counter."""

    def __init__(self, seed: int, name: str, algorithm_version: int = 1):
        self.name = name
        self.algorithm_version = int(algorithm_version)
        self.operation_count = 0
        self.rng = random.Random(seed)

    def _used(self) -> None:
        self.operation_count += 1

    def random(self) -> float:
        self._used()
        return self.rng.random()

    def randint(self, a: int, b: int) -> int:
        self._used()
        return self.rng.randint(a, b)

    def randrange(self, *args: int) -> int:
        self._used()
        return self.rng.randrange(*args)

    def uniform(self, a: float, b: float) -> float:
        self._used()
        return self.rng.uniform(a, b)

    def gauss(self, mu: float, sigma: float) -> float:
        self._used()
        return self.rng.gauss(mu, sigma)

    def choice(self, sequence: Sequence[T]) -> T:
        self._used()
        return self.rng.choice(sequence)

    def choices(self, population: Sequence[T], weights: Optional[Sequence[float]] = None, k: int = 1) -> list[T]:
        self._used()
        return self.rng.choices(population, weights=weights, k=k)

    def sample(self, population: Sequence[T], k: int) -> list[T]:
        self._used()
        return self.rng.sample(population, k)

    def shuffle(self, sequence: MutableSequence[T]) -> None:
        self._used()
        self.rng.shuffle(sequence)

    def getstate(self):
        return self.rng.getstate()

    def setstate(self, state) -> None:
        self.rng.setstate(state)

    def note_legacy_batch(self) -> None:
        self._used()

    def snapshot(self) -> RngSnapshot:
        encoded = base64.b64encode(pickle.dumps(self.getstate(), protocol=4)).decode("ascii")
        return RngSnapshot(self.name, self.algorithm_version, self.operation_count, encoded)

    def restore(self, snapshot: RngSnapshot) -> None:
        if snapshot.name != self.name or snapshot.algorithm_version != self.algorithm_version:
            raise ValueError("RNG snapshot does not match this stream")
        self.setstate(pickle.loads(base64.b64decode(snapshot.state.encode("ascii"))))
        self.operation_count = int(snapshot.operation_count)


class RngStreamRegistry:
    """Derive independent streams from one root seed using a stable SHA-256 contract."""

    def __init__(self, root_seed: str, algorithm_version: int = 1):
        self.root_seed = str(root_seed)
        self.algorithm_version = int(algorithm_version)
        self._streams: dict[str, TrackedRandom] = {}

    def _seed_for(self, name: str) -> int:
        payload = f"heavenly-flow|rng-v{self.algorithm_version}|{self.root_seed}|{name}"
        return int.from_bytes(hashlib.sha256(payload.encode("utf-8")).digest()[:16], "big")

    def stream(self, name: str) -> TrackedRandom:
        if not name or name.strip() != name:
            raise ValueError("RNG stream names must be non-empty and trimmed")
        if name not in self._streams:
            self._streams[name] = TrackedRandom(
                self._seed_for(name), name=name, algorithm_version=self.algorithm_version
            )
        return self._streams[name]

    @contextmanager
    def legacy_scope(self, name: str) -> Iterator[TrackedRandom]:
        """Route module-level ``random.*`` calls through one tracked named state."""
        stream = self.stream(name)
        previous_state = random.getstate()
        random.setstate(stream.getstate())
        try:
            yield stream
        finally:
            stream.setstate(random.getstate())
            stream.note_legacy_batch()
            random.setstate(previous_state)

    def snapshot(self, include_state: bool = True) -> dict:
        return {
            "root_seed": self.root_seed,
            "algorithm_version": self.algorithm_version,
            "streams": {
                name: stream.snapshot().to_dict(include_state=include_state)
                for name, stream in sorted(self._streams.items())
            },
        }
