from datetime import date, timedelta


def is_business_day(day: date, holidays=()) -> bool:
    return day.weekday() < 5


def business_days_between(start: date, end: date, holidays=()) -> int:
    count = 0
    day = start
    while day <= end:
        if is_business_day(day, holidays):
            count += 1
        day += timedelta(days=1)
    return count


def add_business_days(start: date, n: int, holidays=()) -> date:
    day = start
    added = 0
    while added < n:
        day += timedelta(days=1)
        if is_business_day(day, holidays):
            added += 1
    return day
