from scheduler import Conflict, Scheduler


def test_conflict_is_exception() -> None:
    assert issubclass(Conflict, Exception)


def test_single_booking() -> None:
    s = Scheduler()
    s.book("A", 1, 2)
    assert s.bookings["A"] == [(1, 2)]
