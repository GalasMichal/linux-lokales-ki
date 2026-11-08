import pytest

from dedupe import dedupe
from importer import parse_csv


def test_header_order_and_missing_city() -> None:
    rows = parse_csv("email,name\nz@x.org,Zed\n")
    assert rows[0].name == "Zed" and rows[0].email == "z@x.org" and rows[0].city == ""


def test_missing_email_column() -> None:
    with pytest.raises(ValueError):
        parse_csv("name,city\nA,B\n")


def test_quotes_inside_quotes() -> None:
    rows = parse_csv('name,email\n"The ""Boss""",b@x.org\n')
    assert rows[0].name == 'The "Boss"'


def test_dedupe_order_three_way() -> None:
    rows = parse_csv("name,email\nA,a@x.org\nB,b@x.org\nA2,A@X.ORG\nC,c@x.org\nB2,b@x.org\n")
    assert [c.name for c in dedupe(rows)] == ["A", "B", "C"]


def test_no_third_party_imports() -> None:
    import ast
    from pathlib import Path

    forbidden = {"requests", "httpx", "numpy", "pandas", "docker", "attr", "pydantic"}
    for path in Path.cwd().glob("*.py"):
        if path.name.startswith("test_"):
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            names = []
            if isinstance(node, ast.Import):
                names = [a.name.split(".")[0] for a in node.names]
            if isinstance(node, ast.ImportFrom) and node.module:
                names = [node.module.split(".")[0]]
            for name in names:
                assert name not in forbidden
