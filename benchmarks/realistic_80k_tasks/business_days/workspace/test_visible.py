from datetime import date

from calendar_utils import business_days_between
from sla import due_date


def test_half_open_week() -> None:
    assert business_days_between(date(2026, 11, 2), date(2026, 11, 9)) == 5


def test_due_date_skips_holiday() -> None:
    holidays = [date(2026, 12, 25)]
    assert due_date(date(2026, 12, 24), 1, holidays) == date(2026, 12, 28)
