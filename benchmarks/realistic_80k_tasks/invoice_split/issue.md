# Issue: split invoices do not add up

When an invoice is split between cost centers, the parts sometimes add up to one cent more or less than the total. Tax on lines like 0.125 rounds down instead of up, so accounting rejects our exports.

Work only in this directory:
{workspace}

## Visible tests (must pass)

```
python3 -m pytest -q test_visible.py
```

Those tests currently fail. Fix the code so they pass.

## MUST requirements (do not drop these)

1. `allocate(total, weights)` returns `Decimal` parts with 2 decimals whose sum equals `total` exactly. Leftover cents go to the parts with the largest remainders (ties: earlier part first).
2. All money rounding is `ROUND_HALF_UP` to cents.
3. Public functions return `Decimal`, never `float`. Inputs may be `str`, `int` or `Decimal`.
4. `allocate` raises `ValueError` for an empty weight list, any negative weight, or all-zero weights.
5. Do not add third-party packages.

Do not edit files outside this directory. Stop when the visible tests pass and the MUST items still hold.
