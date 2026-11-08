from datetime import date

import pytest

from calendar_utils import add_business_days, business_days_between
from sla import days_open


def test_holidays_in_between_and_days_open() -> None:
    h = {date(2026, 12, 25), date(2026, 12, 26)}
    assert business_days_between(date(2026, 12, 21), date(2026, 12, 28), h) == 4
    assert days_open(date(2026, 12, 21), date(2026, 12, 28), h) == 4


def test_same_day_is_zero() -> None:
    assert business_days_between(date(2026, 11, 4), date(2026, 11, 4)) == 0


def test_end_before_start() -> None:
    with pytest.raises(ValueError):
        business_days_between(date(2026, 11, 5), date(2026, 11, 4))


def test_negative_steps() -> None:
    assert add_business_days(date(2026, 11, 9), -1) == date(2026, 11, 6)
    assert add_business_days(date(2026, 11, 9), -1, [date(2026, 11, 6)]) == date(2026, 11, 5)


def test_zero_on_weekend_and_weekday() -> None:
    assert add_business_days(date(2026, 11, 7), 0) == date(2026, 11, 9)
    assert add_business_days(date(2026, 11, 4), 0) == date(2026, 11, 4)


def test_holidays_generator_accepted() -> None:
    gen = (d for d in [date(2026, 11, 5)])
    assert add_business_days(date(2026, 11, 4), 1, gen) == date(2026, 11, 6)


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
