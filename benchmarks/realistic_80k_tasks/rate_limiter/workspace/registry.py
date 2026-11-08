from limiter import TokenBucket


class LimiterRegistry:
    def __init__(self, capacity: int, refill_per_sec: float, clock=None) -> None:
        self._args = (capacity, refill_per_sec, clock)
        self._bucket = None

    def get(self, key: str) -> TokenBucket:
        if self._bucket is None:
            self._bucket = TokenBucket(*self._args)
        return self._bucket

    def allow(self, key: str, cost: int = 1) -> bool:
        return self.get(key).allow(cost)
