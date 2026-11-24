import threading
import time

from fastapi import HTTPException, Request, status

def get_client_ip(request: Request) -> str:

    if request.client and request.client.host:
        return request.client.host
    return "unknown"

class SlidingWindowRateLimiter:

    def __init__(self, max_requests: int, window_seconds: int) -> None:
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._attempts: dict[str, list[float]] = {}
        self._lock = threading.Lock()

    def _prune_unlocked(self, key: str, now: float) -> list[float]:
        cutoff = now - self.window_seconds
        recent = [ts for ts in self._attempts.get(key, []) if ts > cutoff]
        if recent:
            self._attempts[key] = recent
        else:
            self._attempts.pop(key, None)
        return recent

    def check_and_record(self, key: str, detail: str) -> None:

        now = time.monotonic()
        with self._lock:
            recent = self._prune_unlocked(key, now)
            if len(recent) >= self.max_requests:
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail=detail,
                    headers={"Retry-After": str(self.window_seconds)},
                )
            recent.append(now)
            self._attempts[key] = recent

    def reset(self, key: str) -> None:

        with self._lock:
            self._attempts.pop(key, None)
