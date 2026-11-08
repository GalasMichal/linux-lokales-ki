from patch import apply_patch


def test_add_key() -> None:
    assert apply_patch({}, [{"op": "add", "path": "/k", "value": 1}]) == {"k": 1}


def test_remove_key() -> None:
    assert apply_patch({"k": 1, "j": 2}, [{"op": "remove", "path": "/k"}]) == {"j": 2}
