from dedupe import dedupe
from importer import parse_csv


def test_quoted_name_with_comma() -> None:
    rows = parse_csv('name,email,city\n"Doe, Jane",jane@x.org,Berlin\n')
    assert rows[0].name == "Doe, Jane"
    assert rows[0].city == "Berlin"


def test_dedupe_keeps_first_normalized() -> None:
    rows = parse_csv("name,email,city\nAnn,Ann@X.org ,Kiel\nAnna,ann@x.org,Bonn\nBo,bo@x.org,Ulm\n")
    out = dedupe(rows)
    assert [(c.name, c.email) for c in out] == [("Ann", "ann@x.org"), ("Bo", "bo@x.org")]
