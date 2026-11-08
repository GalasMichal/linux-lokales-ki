from allocate import allocate


def test_single_part() -> None:
    assert float(allocate("12.34", [5])[0]) == 12.34


def test_even_split() -> None:
    assert [float(p) for p in allocate("10.00", [1, 1])] == [5.0, 5.0]
