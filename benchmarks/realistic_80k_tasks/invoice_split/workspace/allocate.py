from money import to_money


def allocate(total, weights: list) -> list:
    total = to_money(total)
    weight_sum = sum(weights)
    return [to_money(total * w / weight_sum) for w in weights]
