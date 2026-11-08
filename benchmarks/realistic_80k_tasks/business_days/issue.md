# Issue: SLA due dates are off by a day and ignore holidays

Support tickets get wrong due dates. Counting business days between two dates gives one too many, and public holidays are counted as working days.

Work only in this directory:
{workspace}

## Visible tests (must pass)

```
python3 -m pytest -q test_visible.py
```

Those tests currently fail. Fix the code so they pass.

## MUST requirements (do not drop these)

1. `business_days_between(start, end, holidays)` counts days `d` with `start <= d < end` that are Monday–Friday and not in `holidays`.
2. `holidays` is any iterable of `datetime.date` and is honoured by every function.
3. `business_days_between` raises `ValueError` when `end < start`.
4. `add_business_days(start, n)`: `n > 0` moves forward, `n < 0` moves backward, each step lands on a business day. `n == 0` returns `start` if it is a business day, else the next business day.
5. Do not add third-party packages.

Do not edit files outside this directory. Stop when the visible tests pass and the MUST items still hold.
