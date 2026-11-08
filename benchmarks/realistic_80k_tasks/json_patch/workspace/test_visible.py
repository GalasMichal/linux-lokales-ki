from patch import apply_patch


def test_escaped_key_and_no_mutation() -> None:
    doc = {"paths": {"a/b": 1}}
    out = apply_patch(doc, [{"op": "replace", "path": "/paths/a~1b", "value": 2}])
    assert out == {"paths": {"a/b": 2}}
    assert doc == {"paths": {"a/b": 1}}


def test_append_dash() -> None:
    out = apply_patch({"xs": [1]}, [{"op": "add", "path": "/xs/-", "value": 2}])
    assert out == {"xs": [1, 2]}
