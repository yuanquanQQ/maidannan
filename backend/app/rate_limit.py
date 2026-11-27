from __future__ import annotations

import time
from collections import defaultdict

from app.config import get_settings
from app.errors import AppError

settings = get_settings()

_hits: dict[str, list[float]] = defaultdict(list)


def reset() -> None:
    _hits.clear()


def check(key: str, limit: int, window_seconds: int = 60) -> None:
    """Best-effort fixed-window limiter for the single-worker Demo.

    Multi-instance deployments should replace this with Redis or an edge
    limiter; the app intentionally does not pretend this is distributed.
    """
    if not settings.RATE_LIMIT_ENABLED:
        return

    now = time.monotonic()
    bucket = _hits[key]
    cutoff = now - window_seconds
    while bucket and bucket[0] <= cutoff:
        bucket.pop(0)

    if len(bucket) >= limit:
        raise AppError("RATE_LIMITED", 429, "操作过于频繁，请稍后再试")

    bucket.append(now)