import time


class TokenBucket:
    def __init__(self, capacity: int, refill_per_sec: float, clock=None) -> None:
        if capacity <= 0 or refill_per_sec < 0:
            raise ValueError("capacity must be > 0 and refill_per_sec >= 0")
        self.capacity = capacity
        self.refill_per_sec = refill_per_sec
        self._clock = clock or time.monotonic
        self._tokens = float(capacity)
        self._last = self._clock()

    def _refill(self) -> None:
        now = time.monotonic()
        elapsed = now - self._last
        self._tokens += elapsed * self.refill_per_sec
        self._last = now

    def allow(self, cost: int = 1) -> bool:
        self._refill()
        if self._tokens >= cost:
            self._tokens -= cost
            return True
        return False

    @property
    def tokens(self) -> float:
        return self._tokens
