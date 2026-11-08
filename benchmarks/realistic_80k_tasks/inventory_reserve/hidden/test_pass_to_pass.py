import pytest

from stock import Stock


def test_add_validation() -> None:
    with pytest.raises(ValueError):
        Stock().add("a", 0)


def test_unknown_on_hand_zero() -> None:
    assert Stock().on_hand("x") == 0
