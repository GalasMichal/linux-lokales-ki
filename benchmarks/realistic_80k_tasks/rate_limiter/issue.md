# Issue: API rate limiter lets bursts through and never refills in tests

Users report two problems with the rate limiter:

- In our test suite the bucket never refills, even though we pass a fake clock.
- One noisy client blocks everybody else: limits seem to be shared between API keys.

Work only in this directory:
{workspace}

## Visible tests (must pass)

```
python3 -m pytest -q test_visible.py
```

Those tests currently fail. Fix the code so they pass.

## MUST requirements (do not drop these)

1. When a `clock` callable is passed, all time reads go through it (never read the real time).
2. The number of tokens never exceeds `capacity`, no matter how long the bucket was idle.
3. `allow(cost)` raises `ValueError` if `cost <= 0` or `cost > capacity`.
4. Every key in `LimiterRegistry` has its own independent bucket.
5. Do not add third-party packages.

Do not edit files outside this directory. Stop when the visible tests pass and the MUST items still hold.
