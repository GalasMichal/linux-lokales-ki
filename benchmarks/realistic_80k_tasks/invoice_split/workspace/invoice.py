from money import to_money


def line_total(net, tax_rate) -> float:
    return to_money(float(net) * (1 + float(tax_rate)))


def invoice_total(lines: list[tuple]) -> float:
    return to_money(sum(line_total(net, rate) for net, rate in lines))
