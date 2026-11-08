def parse_pointer(pointer: str) -> list[str]:
    if pointer == "":
        return []
    return pointer.lstrip("/").split("/")
