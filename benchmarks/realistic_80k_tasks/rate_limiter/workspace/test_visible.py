from limiter import TokenBucket
from registry import LimiterRegistry


class FakeClock:
    def __init__(self) -> None:
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now


def test_refill_uses_injected_clock() -> None:
    clock = FakeClock()
    bucket = TokenBucket(capacity=3, refill_per_sec=2, clock=clock)
    assert bucket.allow(3)
    assert not bucket.allow(1)
    clock.now += 1.0
    assert bucket.allow(2)
    assert not bucket.allow(1)


def test_keys_are_isolated() -> None:
    clock = FakeClock()
    reg = LimiterRegistry(capacity=2, refill_per_sec=0, clock=clock)
    assert reg.allow("alice", 2)
    assert not reg.allow("alice")
    assert reg.allow("bob")
