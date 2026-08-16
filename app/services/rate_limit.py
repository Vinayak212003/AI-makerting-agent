"""API rate limiting (provider protection) - separate from conversational turn limits."""
from __future__ import annotations

import logging
import threading
import time
from collections import deque

logger = logging.getLogger(__name__)


class RateLimitExceeded(RuntimeError):
    """Raised when a caller cannot acquire a slot within the allowed wait time."""


class SlidingWindowLimiter:
    """Allows `max_calls` within `period` seconds; blocks (briefly) when saturated."""

    def __init__(self, max_calls: int, period: float = 60.0, name: str = "limiter") -> None:
        self.max_calls = max(1, int(max_calls))
        self.period = float(period)
        self.name = name
        self._events: deque[float] = deque()
        self._lock = threading.Lock()

    def _prune(self, now: float) -> None:
        while self._events and now - self._events[0] >= self.period:
            self._events.popleft()

    def try_acquire(self) -> bool:
        with self._lock:
            now = time.monotonic()
            self._prune(now)
            if len(self._events) < self.max_calls:
                self._events.append(now)
                return True
            return False

    def acquire(self, timeout: float = 30.0) -> None:
        deadline = time.monotonic() + timeout
        while True:
            if self.try_acquire():
                return
            if time.monotonic() >= deadline:
                raise RateLimitExceeded(
                    f"Local rate limit for '{self.name}' reached "
                    f"({self.max_calls} calls / {int(self.period)}s). Please retry shortly."
                )
            time.sleep(0.25)


class CallBudget:
    """Hard cap on how many calls a single session may generate."""

    def __init__(self, max_calls: int, name: str = "budget") -> None:
        self.max_calls = max(1, int(max_calls))
        self.name = name
        self.used = 0
        self._lock = threading.Lock()

    @property
    def remaining(self) -> int:
        return max(0, self.max_calls - self.used)

    def consume(self, amount: int = 1) -> None:
        with self._lock:
            if self.used + amount > self.max_calls:
                raise RateLimitExceeded(
                    f"Call budget for '{self.name}' exhausted ({self.max_calls} calls)."
                )
            self.used += amount

    def reset(self) -> None:
        with self._lock:
            self.used = 0
