import pytest

from errors import InventoryError, OutOfStock
from orders import place_order
from stock import Stock


def test_atomic_failure() -> None:
    s = Stock()
    s.add("a", 2)
    s.add("b", 1)
    with pytest.raises(OutOfStock):
        place_order(s, [("a", 2), ("b", 5)])
    assert s.on_hand("a") == 2 and s.available("a") == 2
    assert s.on_hand("b") == 1 and s.available("b") == 1


def test_same_sku_twice_in_order() -> None:
    s = Stock()
    s.add("a", 3)
    with pytest.raises(OutOfStock):
        place_order(s, [("a", 2), ("a", 2)])
    assert s.available("a") == 3


def test_remove_and_reserve_limits() -> None:
    s = Stock()
    s.add("a", 2)
    s.reserve("a", 1)
    with pytest.raises(OutOfStock):
        s.reserve("a", 2)
    with pytest.raises(OutOfStock):
        s.remove("a", 2)
    with pytest.raises(OutOfStock):
        s.remove("zzz", 1)
    assert s.on_hand("a") == 2


def test_hierarchy() -> None:
    assert issubclass(OutOfStock, InventoryError)


def test_unknown_and_double_use() -> None:
    s = Stock()
    s.add("a", 2)
    rid = s.reserve("a", 1)
    s.commit(rid)
    with pytest.raises(KeyError):
        s.commit(rid)
    with pytest.raises(KeyError):
        s.release(rid)
    with pytest.raises(KeyError):
        s.release("nope")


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
