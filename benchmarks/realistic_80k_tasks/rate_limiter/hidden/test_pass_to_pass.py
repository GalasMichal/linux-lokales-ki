import pytest

from limiter import TokenBucket


def test_starts_full() -> None:
    bucket = TokenBucket(capacity=2, refill_per_sec=1, clock=lambda: 0.0)
    assert bucket.allow(2)


def test_bad_capacity() -> None:
    with pytest.raises(ValueError):
        TokenBucket(capacity=0, refill_per_sec=1)
