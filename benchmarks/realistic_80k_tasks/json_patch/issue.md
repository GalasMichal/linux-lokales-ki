# Issue: config patches corrupt documents

Applying JSON patches (RFC 6902 subset: `add`, `remove`, `replace`) to our config documents goes wrong: keys containing `/` cannot be addressed, appending to a list with `-` fails, and the original document gets modified even when the patch fails.

Work only in this directory:
{workspace}

## Visible tests (must pass)

```
python3 -m pytest -q test_visible.py
```

Those tests currently fail. Fix the code so they pass.

## MUST requirements (do not drop these)

1. `apply_patch(doc, ops)` never mutates `doc` and returns a new document.
2. JSON Pointer tokens are unescaped per RFC 6901: first `~1` → `/`, then `~0` → `~` (so `~01` means the key `~1`).
3. `add` to a list accepts an index (insert, `0..len`) or `-` (append).
4. If any operation fails, `PatchError` (a `ValueError` subclass) is raised and nothing is applied.
5. Do not add third-party packages.

Do not edit files outside this directory. Stop when the visible tests pass and the MUST items still hold.
