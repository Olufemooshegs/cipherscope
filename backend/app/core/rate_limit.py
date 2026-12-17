"""In-memory fixed-window rate limiter.

Single-process only. Not distributed. Documented as a known limitation in
docs/operations.md. Suitable for an MVP behind a single API instance.
"""

from __future__ import annotations

import time
from collections.abc import Awaitable, Callable
from dataclasses import dataclass

from fastapi import HTTPException, Request, status


@dataclass
class _Bucket:
    count: int
    window_start: float


class InMemoryRateLimiter:
    def __init__(self) -> None:
        self._buckets: dict[str, _Bucket] = {}

    def reset(self) -> None:
        self._buckets.clear()

    def allow(self, key: str, *, max_requests: int, window_seconds: int) -> bool:
        now = time.monotonic()
        bucket = self._buckets.get(key)
        if bucket is None or now - bucket.window_start >= window_seconds:
            self._buckets[key] = _Bucket(count=1, window_start=now)
            return True
        if bucket.count >= max_requests:
            return False
        bucket.count += 1
        return True


_limiter = InMemoryRateLimiter()

Dependency = Callable[[Request], Awaitable[None]]


def rate_limit(
    scope: str, *, max_requests: int, window_seconds: int
) -> Dependency:
    """Return a FastAPI dependency that enforces a per-client rate limit."""

    async def _dep(request: Request) -> None:
        client_host = request.client.host if request.client else "unknown"
        key = f"{scope}:{client_host}"
        if not _limiter.allow(
            key, max_requests=max_requests, window_seconds=window_seconds
        ):
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Rate limit exceeded. Try again later.",
            )

    return _dep


def reset_rate_limiter() -> None:
    """Test helper. Not for production use."""
    _limiter.reset()
