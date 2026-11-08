class Stock:
    def __init__(self) -> None:
        self._on_hand: dict[str, int] = {}

    def add(self, sku: str, qty: int) -> None:
        if qty <= 0:
            raise ValueError("qty must be positive")
        self._on_hand[sku] = self._on_hand.get(sku, 0) + qty

    def remove(self, sku: str, qty: int) -> None:
        self._on_hand[sku] = self._on_hand.get(sku, 0) - qty

    def on_hand(self, sku: str) -> int:
        return self._on_hand.get(sku, 0)
