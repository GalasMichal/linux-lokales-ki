import pytest

from cache import Cache


class Clock:
    def __init__(self) -> None:
        self.t = 0.0

    def __call__(self) -> float:
        return self.t


def test_update_does_not_evict_and_refreshes() -> None:
    c = Cache(maxsize=2)
    c.set("a", 1)
    c.set("b", 2)
    c.set("a", 10)
    assert len(c) == 2 and c.get("b") == 2
    c.set("c", 3)
    assert "a" not in c and c.get("b") == 2 and c.get("c") == 3


def test_set_resets_ttl_and_len_excludes_expired() -> None:
    clk = Clock()
    c = Cache(maxsize=3, ttl=5, clock=clk)
    c.set("a", 1)
    c.set("b", 2)
    clk.t = 4
    c.set("a", 1)
    clk.t = 6
    assert len(c) == 1
    assert "b" not in c and "a" in c


def test_no_ttl_never_expires() -> None:
    clk = Clock()
    c = Cache(maxsize=1, clock=clk)
    c.set("x", 1)
    clk.t = 1e9
    assert c.get("x") == 1


def test_stats_exact() -> None:
    c = Cache(maxsize=1)
    c.get("missing")
    c.set("a", None)
    assert c.get("a", "dflt") is None
    assert (c.stats.hits, c.stats.misses) == (1, 1)


def test_bad_maxsize() -> None:
    with pytest.raises(ValueError):
        Cache(maxsize=0)


def test_expired_slot_reused_before_evicting_live() -> None:
    clk = Clock()
    c = Cache(maxsize=2, ttl=5, clock=clk)
    c.set("old", 1)
    clk.t = 3
    c.set("live", 2)
    clk.t = 6
    c.set("new", 3)
    assert c.get("live") == 2 and c.get("new") == 3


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
