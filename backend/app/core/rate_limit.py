"""Limits on how often login, sign-up and code requests can be tried (V-11).

Two kinds of limit:
- Per address: each endpoint allows a few requests per minute from one IP address. Attached to routes with
  `dependencies=[limit("name", count, seconds)]`.
- Per account: after 5 failed logins for one email within 15 minutes, that email is locked out for the rest
  of the window, whichever address the attempts come from. See app/services/accounts.py.

The counts live in this process's memory. That is enough for one server process. With several processes or
servers, each keeps its own counts, so the real limit is multiplied; move the counts to a shared store such
as Redis (which Sprint 2 brings for Celery) before running more than one.

The address is the connecting client's. Behind a reverse proxy, start uvicorn with --proxy-headers so it
is the user's address rather than the proxy's.
"""

import threading
import time
from collections import deque
from typing import Annotated

from fastapi import Depends, Request

from app.core.config import get_settings
from app.core.errors import AppError
from app.models import User


class RateLimiter:
    """Counts events per key within a sliding time window."""

    def __init__(self) -> None:
        self._events: dict[str, deque[float]] = {}
        self._lock = threading.Lock()

    def _recent(self, key: str, window: float, now: float) -> deque[float]:
        events = self._events.setdefault(key, deque())
        while events and events[0] <= now - window:
            events.popleft()
        return events

    def wait_time(self, key: str, limit: int, window: float) -> int:
        """Seconds until another event is allowed (0 if allowed now). Records nothing."""
        now = time.monotonic()
        with self._lock:
            events = self._recent(key, window, now)
            if len(events) < limit:
                if not events:
                    self._events.pop(key, None)
                return 0
            return int(events[0] + window - now) + 1

    def record(self, key: str) -> None:
        with self._lock:
            self._events.setdefault(key, deque()).append(time.monotonic())

    def hit(self, key: str, limit: int, window: float) -> int:
        """Record an event if allowed. Returns 0 if it was allowed, otherwise the seconds to wait."""
        now = time.monotonic()
        with self._lock:
            events = self._recent(key, window, now)
            if len(events) >= limit:
                return int(events[0] + window - now) + 1
            events.append(now)
            return 0

    def clear(self, key: str | None = None) -> None:
        with self._lock:
            if key is None:
                self._events.clear()
            else:
                self._events.pop(key, None)


limiter = RateLimiter()


def too_many(wait: int, message: str = "Too many attempts.") -> AppError:
    return AppError(429, "RATE_LIMITED", f"{message} Try again in {wait} seconds.", headers={"Retry-After": str(wait)})


def limit(name: str, count: int, seconds: int):
    """A route dependency allowing `count` requests per `seconds` from one address."""

    def check(request: Request) -> None:
        if not get_settings().rate_limit_enabled:
            return
        address = request.client.host if request.client else "unknown"
        wait = limiter.hit(f"{name}:{address}", count, seconds)
        if wait:
            raise too_many(wait)

    return Depends(check)


def ai_limit(name: str, count: int, seconds: int):
    """A route dependency allowing `count` AI requests per `seconds` for one account."""
    # Imported lazily because app.api.deps imports this module through app.services.accounts.
    from app.api.deps import get_current_user

    def check(user: Annotated[User, Depends(get_current_user)]) -> None:
        if not get_settings().rate_limit_enabled:
            return
        wait = limiter.hit(f"{name}:{user.id}", count, seconds)
        if wait:
            raise too_many(wait, "Too many AI requests.")

    return Depends(check)


def check_ai_limit(name: str, count: int, seconds: int, user: User) -> None:
    if not get_settings().rate_limit_enabled:
        return
    wait = limiter.hit(f"{name}:{user.id}", count, seconds)
    if wait:
        raise too_many(wait, "Too many AI requests.")
