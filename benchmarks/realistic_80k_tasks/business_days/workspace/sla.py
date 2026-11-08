from datetime import date

from calendar_utils import add_business_days, business_days_between


def due_date(opened: date, sla_days: int, holidays=()) -> date:
    return add_business_days(opened, sla_days)


def days_open(opened: date, today: date, holidays=()) -> int:
    return business_days_between(opened, today, holidays)
