"""Shared API secret guard, security headers, and sliding-window rate limiters."""

from __future__ import annotations

import hmac
import math
import threading
import time
from collections import defaultdict

from fastapi import HTTPException, Request


def extract_client_ip(request: Request) -> str:
    """Extract client IP from X-Forwarded-For (set by Next.js BFF) or socket."""
    xff = request.headers.get("X-Forwarded-For", "").strip()
    if xff:
        return xff.split(",")[0].strip()
    if request.client and request.client.host:
        return request.client.host
    return "unknown"


def verify_shared_secret(provided: str | None, expected: str) -> None:
    """Verify X-API-Secret in constant time when expected secret is configured."""
    if not expected:
        return
    candidate = (provided or "").strip()
    if not candidate or not hmac.compare_digest(
        candidate.encode("utf-8"), expected.encode("utf-8")
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid or missing X-API-Secret header.",
        )


class SlidingWindowRateLimiter:
    """In-memory thread-safe sliding-window rate limiter returning 429 + Retry-After."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._events: dict[tuple[str, str], list[float]] = defaultdict(list)

    def _prune(self, bucket_key: tuple[str, str], now: float, window_s: float) -> list[float]:
        cutoff = now - window_s
        kept = [ts for ts in self._events[bucket_key] if ts > cutoff]
        self._events[bucket_key] = kept
        return kept

    def check(self, bucket: str, subject: str, limit: int, window_s: float) -> None:
        """Raise 429 with Retry-After if subject already reached limit within window_s."""
        now = time.monotonic()
        bkey = (bucket, subject.lower())
        with self._lock:
            kept = self._prune(bkey, now, window_s)
            if len(kept) >= limit:
                retry_after = max(1, math.ceil(window_s - (now - kept[0])))
                raise HTTPException(
                    status_code=429,
                    detail=f"Too many {bucket} requests. Please try again in {retry_after}s.",
                    headers={"Retry-After": str(retry_after)},
                )

    def record(self, bucket: str, subject: str, window_s: float) -> None:
        """Record an event occurrence for subject in bucket."""
        now = time.monotonic()
        bkey = (bucket, subject.lower())
        with self._lock:
            self._prune(bkey, now, window_s)
            self._events[bkey].append(now)

    def check_and_record(self, bucket: str, subject: str, limit: int, window_s: float) -> None:
        """Atomically check limit and record one request."""
        now = time.monotonic()
        bkey = (bucket, subject.lower())
        with self._lock:
            kept = self._prune(bkey, now, window_s)
            if len(kept) >= limit:
                retry_after = max(1, math.ceil(window_s - (now - kept[0])))
                raise HTTPException(
                    status_code=429,
                    detail=f"Rate limit exceeded for {bucket}. Retry in {retry_after}s.",
                    headers={"Retry-After": str(retry_after)},
                )
            kept.append(now)

    def clear(self, bucket: str, subject: str) -> None:
        """Clear recorded events (e.g. reset failed-login counter after valid login)."""
        with self._lock:
            self._events.pop((bucket, subject.lower()), None)
