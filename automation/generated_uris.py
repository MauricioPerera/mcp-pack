"""Lexical RFC 3986 checks for schema resource names, without resolving a host."""
import re
from urllib.parse import urlsplit

from jsonschema import SchemaError


class InvalidURI(SchemaError):
    """Lexical URI errors must be reported even in optional input targets."""


_INVALID = re.compile(r"[^a-zA-Z0-9._~:/?#\[\]@!$&'()*+,;=%-]|%(?![a-fA-F0-9]{2})")
# urlsplit checks bracketed IP literals but allows arbitrary text after a host.
# A colon in user information or IPv6 is distinct from the decimal port separator.
_AUTHORITY = re.compile(r"(?:[^\[\]@]*@)?(?:\[[^\[\]@]+\]|[^\[\]@:]*)(?::[0-9]*)?")


def uri_reference(value):
    if not isinstance(value, str):
        raise SchemaError("Expected a URI string")
    if _INVALID.search(value):
        raise InvalidURI(f"Invalid URI reference: {value!r}")
    try:
        parts = urlsplit(value)
    except ValueError as exc:
        raise InvalidURI(f"Invalid URI reference: {value!r}") from exc
    if (not _AUTHORITY.fullmatch(parts.netloc)
            or "#" in parts.fragment
            or any(c in part for part in (parts.path, parts.query, parts.fragment) for c in "[]")
            or not parts.scheme and ":" in parts.path.partition("/")[0]):
        raise InvalidURI(f"Invalid URI reference: {value!r}")
    return value
