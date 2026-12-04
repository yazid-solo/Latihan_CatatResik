from collections import defaultdict, deque
from threading import Lock
import time

from fastapi import HTTPException, status


class SlidingWindowRateLimiter:
    """Rate limiter ringan per user untuk melindungi kuota endpoint AI."""

    def __init__(self, max_requests: int, window_seconds: int) -> None:
        self._max_requests = max_requests
        self._window_seconds = window_seconds
        self._hits: dict[str, deque[float]] = defaultdict(deque)
        self._lock = Lock()

    def check(self, key: str) -> None:
        now = time.monotonic()
        cutoff = now - self._window_seconds

        with self._lock:
            bucket = self._hits[key]
            while bucket and bucket[0] <= cutoff:
                bucket.popleft()

            if len(bucket) >= self._max_requests:
                retry_after = max(1, int(self._window_seconds - (now - bucket[0])) + 1)
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail=(
                        f"Terlalu banyak permintaan ekstraksi AI. "
                        f"Coba lagi dalam {retry_after} detik."
                    ),
                    headers={"Retry-After": str(retry_after)},
                )

            bucket.append(now)

            # Bersihkan key idle agar memori tetap ringan
            if len(self._hits) > 1000:
                stale_keys = [
                    k for k, q in self._hits.items() if not q or q[-1] <= cutoff
                ]
                for stale in stale_keys:
                    del self._hits[stale]

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()

