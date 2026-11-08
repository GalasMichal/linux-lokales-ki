import time

import pytest

from limiter import TokenBucket
from registry import LimiterRegistry


class FakeClock:
    def __init__(self) -> None:
        self.now = 50.0

    def __call__(self) -> float:
        return self.now


def test_never_reads_real_time(monkeypatch) -> None:
    def boom() -> float:
        raise AssertionError("real clock used")

    clock = FakeClock()
    bucket = TokenBucket(capacity=2, refill_per_sec=1, clock=clock)
    monkeypatch.setattr(time, "monotonic", boom)
    monkeypatch.setattr(time, "time", boom)
    clock.now += 5
    assert bucket.allow(1)


def test_capped_after_long_idle() -> None:
    clock = FakeClock()
    bucket = TokenBucket(capacity=4, refill_per_sec=10, clock=clock)
    clock.now += 3600
    assert bucket.allow(4)
    assert not bucket.allow(1)


@pytest.mark.parametrize("cost", [0, -1, 5])
def test_cost_validation(cost) -> None:
    bucket = TokenBucket(capacity=4, refill_per_sec=1, clock=FakeClock())
    with pytest.raises(ValueError):
        bucket.allow(cost)


def test_registry_buckets_independent_over_time() -> None:
    clock = FakeClock()
    reg = LimiterRegistry(capacity=1, refill_per_sec=1, clock=clock)
    assert reg.allow("a")
    clock.now += 0.5
    assert reg.allow("b")
    assert not reg.allow("a")
    assert reg.get("a") is reg.get("a")
    assert reg.get("a") is not reg.get("b")


def test_no_third_party_imports() -> None:
    import ast
    from pathlib import Path

    forbidden = {"requests", "httpx", "numpy", "pandas", "docker", "attr", "pydantic"}
    for path in Path.cwd().glob("*.py"):
        if path.name.startswith("test_"):
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            names = []
            if isinstance(node, ast.Import):
                names = [a.name.split(".")[0] for a in node.names]
            if isinstance(node, ast.ImportFrom) and node.module:
                names = [node.module.split(".")[0]]
            for name in names:
                assert name not in forbidden
