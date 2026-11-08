from decimal import Decimal

from allocate import allocate
from invoice import line_total


def test_three_way_split_sums() -> None:
    parts = allocate("100.00", [1, 1, 1])
    assert parts == [Decimal("33.34"), Decimal("33.33"), Decimal("33.33")]
    assert sum(parts) == Decimal("100.00")


def test_half_up_tax() -> None:
    assert line_total("0.25", "0.5") == Decimal("0.38")
