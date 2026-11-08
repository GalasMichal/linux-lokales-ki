from cache import Cache
from stats import Stats


def test_delete() -> None:
    c = Cache(maxsize=2)
    c.set("a", 1)
    c.delete("a")
    c.delete("zz")
    assert "a" not in c


def test_ratio_empty() -> None:
    assert Stats().ratio == 0.0
