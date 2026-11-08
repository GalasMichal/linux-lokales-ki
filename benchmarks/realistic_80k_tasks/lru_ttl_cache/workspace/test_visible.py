from cache import Cache


class Clock:
    def __init__(self) -> None:
        self.t = 0.0

    def __call__(self) -> float:
        return self.t


def test_lru_by_access() -> None:
    c = Cache(maxsize=2)
    c.set("a", 1)
    c.set("b", 2)
    assert c.get("a") == 1
    c.set("c", 3)
    assert "a" in c and "b" not in c


def test_ttl_expiry() -> None:
    clk = Clock()
    c = Cache(maxsize=5, ttl=10, clock=clk)
    c.set("k", "v")
    clk.t = 9.9
    assert c.get("k") == "v"
    clk.t = 10.0
    assert c.get("k") is None
    assert c.stats.hits == 1 and c.stats.misses == 1
