# Issue: cache evicts hot keys and never expires anything

The response cache throws out the keys we use most, and entries with a TTL live forever. Hit/miss statistics also look wrong on the dashboard.

Work only in this directory:
{workspace}

## Visible tests (must pass)

```
python3 -m pytest -q test_visible.py
```

Those tests currently fail. Fix the code so they pass.

## MUST requirements (do not drop these)

1. Eviction is least-recently-**used**: `get` and `set` both refresh recency. Updating an existing key never evicts another key.
2. Entries expire `ttl` seconds after their last `set`, measured with the injected `clock` (default `time.monotonic`). `ttl=None` means no expiry.
3. `len(cache)` and `in` never count expired entries.
4. `stats.hits` / `stats.misses` count every `get` exactly once; a `get` of an expired key is a miss.
5. `maxsize <= 0` raises `ValueError`. Do not add third-party packages.

Do not edit files outside this directory. Stop when the visible tests pass and the MUST items still hold.
