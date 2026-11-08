# Issue: back-to-back meetings are rejected and free slots are wrong

People cannot book a room from 10:00 to 11:00 when the previous meeting ends at 10:00. The "free slots" view also shows overlapping or empty slots when bookings touch or overlap.

Work only in this directory:
{workspace}

## Visible tests (must pass)

```
python3 -m pytest -q test_visible.py
```

Those tests currently fail. Fix the code so they pass.

## MUST requirements (do not drop these)

1. Intervals are half-open `[start, end)`: touching bookings do not conflict.
2. `book` raises `ValueError` when `start >= end`, and `Conflict` when the room is taken.
3. Rooms are independent.
4. `free_slots(room, day_start, day_end)` returns sorted, non-overlapping `(start, end)` gaps inside the day, with no zero-length slots. Bookings that touch or overlap are treated as one busy block. Bookings partly outside the day are clipped.
5. A failed `book` call leaves all bookings unchanged. Do not add third-party packages.

Do not edit files outside this directory. Stop when the visible tests pass and the MUST items still hold.
