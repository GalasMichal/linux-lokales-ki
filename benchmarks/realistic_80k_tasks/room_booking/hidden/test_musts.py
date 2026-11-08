import pytest

from scheduler import Conflict, Scheduler


def test_conflict_and_state_unchanged() -> None:
    s = Scheduler()
    s.book("A", 600, 660)
    with pytest.raises(Conflict):
        s.book("A", 630, 700)
    assert s.bookings["A"] == [(600, 660)]


@pytest.mark.parametrize("start,end", [(600, 600), (700, 600)])
def test_invalid(start, end) -> None:
    s = Scheduler()
    with pytest.raises(ValueError):
        s.book("A", start, end)
    assert s.bookings.get("A", []) == []


def test_rooms_independent() -> None:
    s = Scheduler()
    s.book("A", 600, 660)
    s.book("B", 600, 660)
    assert s.free_slots("B", 600, 700) == [(660, 700)]


def test_clip_and_full_day() -> None:
    s = Scheduler()
    s.book("A", 400, 500)
    s.book("A", 1000, 1200)
    assert s.free_slots("A", 480, 1020) == [(500, 1000)]
    s.book("A", 500, 1000)
    assert s.free_slots("A", 480, 1020) == []


def test_empty_room() -> None:
    assert Scheduler().free_slots("Z", 0, 10) == [(0, 10)]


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
