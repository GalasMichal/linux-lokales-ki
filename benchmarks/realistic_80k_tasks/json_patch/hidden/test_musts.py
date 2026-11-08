import pytest

from patch import PatchError, apply_patch
from pointer import parse_pointer


def test_unescape_order() -> None:
    assert parse_pointer("/~01") == ["~1"]
    assert parse_pointer("/a~0b/c~1d") == ["a~b", "c/d"]
    assert parse_pointer("") == []
    assert parse_pointer("/") == [""]


def test_atomic_failure() -> None:
    doc = {"a": [1, 2], "b": 1}
    with pytest.raises(PatchError):
        apply_patch(doc, [{"op": "replace", "path": "/b", "value": 9}, {"op": "remove", "path": "/missing"}])
    assert doc == {"a": [1, 2], "b": 1}


def test_errors_are_patcherror() -> None:
    assert issubclass(PatchError, ValueError)
    for ops in (
        [{"op": "move", "path": "/a"}],
        [{"op": "add", "path": "/a/9", "value": 0}],
        [{"op": "replace", "path": "/zz", "value": 0}],
    ):
        with pytest.raises(PatchError):
            apply_patch({"a": [1]}, ops)


def test_insert_index_and_nested_no_mutation() -> None:
    doc = {"a": [{"x": 1}]}
    out = apply_patch(doc, [{"op": "add", "path": "/a/0", "value": {"x": 0}}, {"op": "replace", "path": "/a/1/x", "value": 5}])
    assert out == {"a": [{"x": 0}, {"x": 5}]}
    assert doc == {"a": [{"x": 1}]}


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
