from stock import Stock


def place_order(stock: Stock, lines: list[tuple[str, int]]) -> None:
    for sku, qty in lines:
        stock.remove(sku, qty)
