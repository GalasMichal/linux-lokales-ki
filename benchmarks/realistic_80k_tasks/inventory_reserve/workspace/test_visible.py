from orders import place_order
from stock import Stock


def test_reserve_then_commit() -> None:
    s = Stock()
    s.add("apple", 5)
    rid = s.reserve("apple", 2)
    assert s.available("apple") == 3
    assert s.on_hand("apple") == 5
    s.commit(rid)
    assert s.on_hand("apple") == 3
    assert s.available("apple") == 3


def test_release_restores() -> None:
    s = Stock()
    s.add("pear", 1)
    rid = s.reserve("pear", 1)
    assert s.available("pear") == 0
    s.release(rid)
    assert s.available("pear") == 1


def test_place_order_multi_line() -> None:
    s = Stock()
    s.add("a", 2)
    s.add("b", 1)
    place_order(s, [("a", 2), ("b", 1)])
    assert s.on_hand("a") == 0 and s.on_hand("b") == 0
