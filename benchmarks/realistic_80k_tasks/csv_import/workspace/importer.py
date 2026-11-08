from model import Contact


def parse_csv(text: str) -> list[Contact]:
    lines = [line for line in text.splitlines() if line.strip()]
    rows = []
    for line in lines[1:]:
        name, email, city = line.split(",")
        rows.append(Contact(name=name, email=email, city=city))
    return rows
