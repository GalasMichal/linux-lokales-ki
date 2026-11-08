# Issue: contact import breaks on real exports

The contact import works on our hand-written sample but fails on real CRM exports: names like "Doe, Jane" crash the import, and duplicate contacts survive (or the wrong copy survives).

Work only in this directory:
{workspace}

## Visible tests (must pass)

```
python3 -m pytest -q test_visible.py
```

Those tests currently fail. Fix the code so they pass.

## MUST requirements (do not drop these)

1. Columns are found by header name. The header order may vary, and `city` may be missing (then city is `""`).
2. If the header has no `email` column, raise `ValueError`.
3. Quoted fields (commas and quotes inside) are parsed like standard CSV.
4. Emails are stored stripped and lowercase. `dedupe` keeps the **first** contact per email and keeps input order.
5. Do not add third-party packages.

Do not edit files outside this directory. Stop when the visible tests pass and the MUST items still hold.
