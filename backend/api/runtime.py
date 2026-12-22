"""Production runtime concerns: chart caching and rate limiting.

Both are in-process on purpose. The deployment target is a single free-tier instance
(see docs/DEPLOY.md), where an in-process LRU and token bucket are the right size of
tool. Both become per-instance rather than global the moment you run more than one
worker - the docstrings and the deploy guide say so, so the limitation is visible
before someone scales out and wonders why limits feel loose.
"""
from __future__ import annotations

import hashlib
import json
import os
import threading
import time
from collections import OrderedDict

CHART_CACHE_SIZE = int(os.environ.get("CHART_CACHE_SIZE", "256"))
RATE_LIMIT_REQUESTS = int(os.environ.get("RATE_LIMIT_REQUESTS", "60"))
RATE_LIMIT_WINDOW_SECONDS = int(os.environ.get("RATE_LIMIT_WINDOW_SECONDS", "60"))


class ChartCache:
    """Charts are a pure function of their birth inputs, so identical requests - a user
    flipping between tabs, or the forecast endpoints rebuilding the same chart - can be
    served from memory. Keyed on a hash of the inputs; birth data itself is never used
    as a dictionary key or logged."""

    def __init__(self, max_entries: int = CHART_CACHE_SIZE):
        self._entries: OrderedDict[str, dict] = OrderedDict()
        self._max = max_entries
        self._lock = threading.Lock()
        self.hits = 0
        self.misses = 0

    @staticmethod
    def key_for(payload: dict) -> str:
        canonical = json.dumps(payload, sort_keys=True, default=str)
        return hashlib.sha256(canonical.encode()).hexdigest()

    def get(self, key: str):
        with self._lock:
            if key in self._entries:
                self._entries.move_to_end(key)
                self.hits += 1
                return self._entries[key]
            self.misses += 1
            return None

    def put(self, key: str, value: dict) -> None:
        with self._lock:
            self._entries[key] = value
            self._entries.move_to_end(key)
            while len(self._entries) > self._max:
                self._entries.popitem(last=False)

    def clear(self) -> None:
        with self._lock:
            self._entries.clear()
            self.hits = self.misses = 0

    def stats(self) -> dict:
        with self._lock:
            total = self.hits + self.misses
            return {
                "entries": len(self._entries), "max_entries": self._max,
                "hits": self.hits, "misses": self.misses,
                "hit_rate": round(self.hits / total, 3) if total else 0.0,
            }


class RateLimiter:
    """Fixed-window counter per client. Deliberately simple; the point is to stop one
    client hammering the ephemeris, not to be a traffic-shaping system."""

    def __init__(self, limit: int = RATE_LIMIT_REQUESTS, window_seconds: int = RATE_LIMIT_WINDOW_SECONDS):
        self.limit = limit
        self.window = window_seconds
        self._hits: dict[str, list[float]] = {}
        self._lock = threading.Lock()

    def check(self, client_id: str) -> tuple[bool, int, int]:
        """Returns (allowed, remaining, retry_after_seconds)."""
        now = time.time()
        with self._lock:
            timestamps = [t for t in self._hits.get(client_id, []) if now - t < self.window]
            if len(timestamps) >= self.limit:
                retry_after = int(self.window - (now - timestamps[0])) + 1
                self._hits[client_id] = timestamps
                return False, 0, retry_after
            timestamps.append(now)
            self._hits[client_id] = timestamps
            # opportunistic cleanup so idle clients do not accumulate forever
            if len(self._hits) > 10_000:
                self._hits = {k: v for k, v in self._hits.items() if v and now - v[-1] < self.window}
            return True, self.limit - len(timestamps), 0

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()


chart_cache = ChartCache()

#: Forecasts are a pure function of the birth details, the start month and the number of
#: months, exactly like charts - but far more expensive to build, and the three tabs
#: that use one (This Month, Year Ahead, Report) all ask for the same twelve months.
#: Smaller than the chart cache because each entry is bigger.
forecast_cache = ChartCache(max_entries=int(os.environ.get("FORECAST_CACHE_SIZE", "64")))

rate_limiter = RateLimiter()
