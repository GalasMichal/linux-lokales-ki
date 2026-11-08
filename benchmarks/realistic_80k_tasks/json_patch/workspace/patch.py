from pointer import parse_pointer


class PatchError(Exception):
    pass


def _parent(doc, tokens):
    node = doc
    for tok in tokens[:-1]:
        node = node[int(tok)] if isinstance(node, list) else node[tok]
    return node, tokens[-1]


def apply_patch(doc, ops):
    for op in ops:
        tokens = parse_pointer(op["path"])
        parent, key = _parent(doc, tokens)
        if isinstance(parent, list):
            key = int(key)
        if op["op"] == "add":
            if isinstance(parent, list):
                parent.insert(key, op["value"])
            else:
                parent[key] = op["value"]
        elif op["op"] == "remove":
            del parent[key]
        elif op["op"] == "replace":
            parent[key] = op["value"]
        else:
            raise PatchError(op["op"])
    return doc
