from importer import parse_csv
from model import Contact


def test_header_only() -> None:
    assert parse_csv("name,email,city\n") == []


def test_contact_default_city() -> None:
    assert Contact("a", "b").city == ""
