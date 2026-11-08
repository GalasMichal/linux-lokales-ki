import time

from stats import Stats


class Cache:
    def __init__(self, maxsize: int, ttl: float | None = None, clock=None) -> None:
        self.maxsize = maxsize
        self.ttl = ttl
        self.clock = clock or time.monotonic
        self._data: dict = {}
        self.stats = Stats()

    def get(self, key, default=None):
        if key in self._data:
            self.stats.hits += 1
            return self._data[key]
        return default

    def set(self, key, value) -> None:
        if len(self._data) >= self.maxsize:
            first = next(iter(self._data))
            del self._data[first]
        self._data[key] = value

    def delete(self, key) -> None:
        self._data.pop(key, None)

    def __len__(self) -> int:
        return len(self._data)

    def __contains__(self, key) -> bool:
        return key in self._data
