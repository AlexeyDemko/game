"""Stable identity contracts for definitions and runtime instances."""

from __future__ import annotations

import hashlib
import re
import unicodedata
import uuid
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, field
from typing import Iterator, Optional


DEFINITION_ID_PATTERN = re.compile(r"^[a-z][a-z0-9_]*(?:\.[a-z][a-z0-9_]*)+$")
INSTANCE_ID_PATTERN = re.compile(r"^[a-z][a-z0-9_]*_[0-9a-f]{20}$")


def _slug(value: str) -> str:
    normalized = unicodedata.normalize("NFKD", str(value)).encode("ascii", "ignore").decode("ascii")
    slug = re.sub(r"[^a-z0-9]+", "_", normalized.lower()).strip("_")
    if not slug:
        slug = "unnamed"
    if slug[0].isdigit():
        slug = f"n_{slug}"
    return slug


def make_definition_id(kind: str, *parts: object) -> str:
    """Build a readable immutable definition ID from authored semantic parts."""
    tokens = [_slug(kind), *(_slug(str(part)) for part in parts if str(part).strip())]
    if len(tokens) < 2:
        tokens.append("unnamed")
    return ".".join(tokens)


def is_definition_id(value: str) -> bool:
    return bool(DEFINITION_ID_PATTERN.fullmatch(str(value)))


def is_instance_id(value: str, prefix: Optional[str] = None) -> bool:
    text = str(value)
    if not INSTANCE_ID_PATTERN.fullmatch(text):
        return False
    return prefix is None or text.startswith(f"{_slug(prefix)}_")


def stable_numeric_id(value: object, modulus: int = 1_000_000) -> int:
    """Replace process-salted ``hash()`` where a legacy numeric adapter is required."""
    digest = hashlib.sha256(str(value).encode("utf-8")).digest()
    return int.from_bytes(digest[:8], "big") % max(1, int(modulus))


@dataclass
class InstanceIdFactory:
    """Deterministic, namespace-local instance IDs derived from a campaign seed."""

    root_seed: str
    counters: dict[str, int] = field(default_factory=dict)

    def new(self, prefix: str) -> str:
        namespace = _slug(prefix)
        counter = self.counters.get(namespace, 0) + 1
        self.counters[namespace] = counter
        digest = hashlib.sha256(
            f"heavenly-flow|{self.root_seed}|{namespace}|{counter}".encode("utf-8")
        ).hexdigest()[:20]
        return f"{namespace}_{digest}"

    def snapshot(self) -> dict[str, int]:
        return dict(sorted(self.counters.items()))


_ACTIVE_FACTORY: ContextVar[Optional[InstanceIdFactory]] = ContextVar(
    "heavenly_flow_instance_id_factory", default=None
)


def new_instance_id(prefix: str) -> str:
    """Create an ID in the active campaign, or a stable persisted runtime ID outside it."""
    factory = _ACTIVE_FACTORY.get()
    if factory is not None:
        return factory.new(prefix)
    return f"{_slug(prefix)}_{uuid.uuid4().hex[:20]}"


@contextmanager
def use_instance_id_factory(factory: InstanceIdFactory) -> Iterator[InstanceIdFactory]:
    token = _ACTIVE_FACTORY.set(factory)
    try:
        yield factory
    finally:
        _ACTIVE_FACTORY.reset(token)
