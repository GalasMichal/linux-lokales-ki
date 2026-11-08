from model import Contact


def dedupe(contacts: list[Contact]) -> list[Contact]:
    seen = {}
    for contact in contacts:
        seen[contact.email] = contact
    return list(seen.values())
