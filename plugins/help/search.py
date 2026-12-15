from . import registry


def lookup(term):
    key = registry.resolve_key(term)
    if key is not None:
        return ("cat", key)
    match = registry.resolve_command(term)
    if match is not None:
        return ("cmd", match)
    key = registry.resolve_alias(term)
    if key is not None:
        return ("cat", key)
    return (None, term)
