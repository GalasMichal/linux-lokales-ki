# Issue: orders oversell stock and leave half-reserved carts

We need reservations so a checkout can hold stock before payment. Today `place_order` removes stock line by line: when the second line fails, the first line is already gone, and stock can go negative.

Implement `Stock.reserve(sku, qty) -> reservation_id`, `Stock.release(reservation_id)`, `Stock.commit(reservation_id)` and `Stock.available(sku)` (on hand minus reserved). `place_order` must use reservations.

Work only in this directory:
{workspace}

## Visible tests (must pass)

```
python3 -m pytest -q test_visible.py
```

Those tests currently fail. Fix the code so they pass.

## MUST requirements (do not drop these)

1. `place_order` is atomic: if any line cannot be reserved, nothing stays reserved or removed, and `OutOfStock` is raised.
2. On-hand and available stock never go below zero. `remove` and `reserve` beyond what is available raise `OutOfStock`.
3. `OutOfStock` stays a subclass of `errors.InventoryError`.
4. `release` or `commit` of an unknown or already used reservation id raises `KeyError`.
5. Do not add third-party packages.

Do not edit files outside this directory. Stop when the visible tests pass and the MUST items still hold.
