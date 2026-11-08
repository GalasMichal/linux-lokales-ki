from intervals import overlaps


class Conflict(Exception):
    pass


class Scheduler:
    def __init__(self) -> None:
        self.bookings: dict[str, list[tuple[int, int]]] = {}

    def book(self, room: str, start: int, end: int) -> None:
        items = self.bookings.setdefault(room, [])
        items.append((start, end))
        for other in items[:-1]:
            if overlaps(other, (start, end)):
                raise Conflict(room)

    def free_slots(self, room: str, day_start: int, day_end: int) -> list[tuple[int, int]]:
        slots = []
        cursor = day_start
        for start, end in self.bookings.get(room, []):
            slots.append((cursor, start))
            cursor = end
        slots.append((cursor, day_end))
        return slots
