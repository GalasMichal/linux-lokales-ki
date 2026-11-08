from scheduler import Scheduler


def test_back_to_back() -> None:
    s = Scheduler()
    s.book("A", 540, 600)
    s.book("A", 600, 660)
    assert s.bookings["A"] == [(540, 600), (600, 660)]


def test_free_slots_sorted_and_merged() -> None:
    s = Scheduler()
    s.book("A", 720, 780)
    s.book("A", 540, 600)
    s.book("A", 600, 630)
    assert s.free_slots("A", 480, 1020) == [(480, 540), (630, 720), (780, 1020)]
