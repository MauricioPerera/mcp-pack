"""Canonical local names shared by the portable catalog and schema validator."""
from urllib.parse import unquote

if __package__:
    from .schema_paths import resolve_uri
else:
    from schema_paths import resolve_uri


def anchor_key(base, fragment):
    """Decode a fragment once, identically for declarations and lookups."""
    return base, unquote(fragment, errors="strict")


def declared_address(base, node, key, legacy, *, check=None):
    """Return the effective base and a resource (''), anchor or no declaration.

    In legacy dialects a $ref hides its sibling identifier. A bare fragment,
    relative identifier and absolute URI may all name the same anchor.
    """
    if key not in node or legacy and "$ref" in node:
        return base, None
    identifier = node[key]
    if check is not None:
        check(identifier)
    elif not isinstance(identifier, str):
        raise ValueError("Expected a string identifier")
    uri, _, fragment = resolve_uri(base, identifier).partition("#")
    return anchor_key(uri, fragment)
