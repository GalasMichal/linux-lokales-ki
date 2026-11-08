from decimal import Decimal

import pytest

from allocate import allocate
from invoice import invoice_total, line_total
from money import to_money


def test_largest_remainder() -> None:
    parts = allocate("0.05", [1, 2, 2])
    assert sum(parts) == Decimal("0.05")
    assert parts == [Decimal("0.01"), Decimal("0.02"), Decimal("0.02")]
    parts = allocate("10", [3, 3, 3, 1])
    assert sum(parts) == Decimal("10.00")


def test_half_up_everywhere() -> None:
    assert to_money("2.675") == Decimal("2.68")
    assert to_money("0.125") == Decimal("0.13")
    assert invoice_total([("0.25", "0.5"), ("0.25", "0.5")]) == Decimal("0.76")


def test_types() -> None:
    for value in (allocate(Decimal("1"), [1])[0], line_total(1, "0.19"), invoice_total([(1, 0)]), to_money(3)):
        assert isinstance(value, Decimal)
        assert value == value.quantize(Decimal("0.01"))


@pytest.mark.parametrize("weights", [[], [1, -1], [0, 0]])
def test_bad_weights(weights) -> None:
    with pytest.raises(ValueError):
        allocate("1.00", weights)


def test_zero_total() -> None:
    assert allocate("0", [1, 2]) == [Decimal("0.00"), Decimal("0.00")]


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
