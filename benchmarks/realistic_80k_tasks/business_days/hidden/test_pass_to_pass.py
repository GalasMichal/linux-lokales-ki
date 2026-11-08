from datetime import date

from calendar_utils import add_business_days, is_business_day


def test_weekend_not_business() -> None:
    assert not is_business_day(date(2026, 11, 8))


def test_friday_plus_one() -> None:
    assert add_business_days(date(2026, 11, 6), 1) == date(2026, 11, 9)
