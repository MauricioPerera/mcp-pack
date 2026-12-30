"""RFC 3986 reference checks and resolution for the offline schema index."""
from ipaddress import IPv6Address
import re

from jsonschema import SchemaError


class InvalidURI(SchemaError):
    """Lexical URI errors must be reported even in optional input targets."""


_INVALID = re.compile(r"[^a-zA-Z0-9._~:/?#\[\]@!$&'()*+,;=%-]|%(?![a-fA-F0-9]{2})")
# Keep delimiters to distinguish an absent component from an explicitly empty one.
_PARTS = re.compile(r"([A-Za-z][A-Za-z0-9+.-]*:)?(//[^/?#]*)?([^?#]*)(\?[^#]*)?(#[^#]*)?")
_AUTHORITY = re.compile(r"(?:[^\[\]@]*@)?(\[[^\[\]@]+\]|[^\[\]@:]*)(?::[0-9]*)?")
_FUTURE = re.compile(r"[vV][0-9a-fA-F]+\.[a-zA-Z0-9._~!$&'()*+,;=:-]+")


def _parts(value):
    match = _PARTS.fullmatch(value)
    if not match:
        raise InvalidURI(f"Invalid URI reference: {value!r}")
    return match.groups("")


def _valid_authority(scheme, authority):
    match = _AUTHORITY.fullmatch(authority[2:])
    if not match:
        return False
    host = match[1]
    if not host:
        return scheme.lower() not in ("http:", "https:")
    if not host.startswith("["):
        return True
    address = host[1:-1]
    if address.startswith(("v", "V")):
        return bool(_FUTURE.fullmatch(address))
    try:
        IPv6Address(address)
    except ValueError:
        return False
    return "%" not in address


def uri_reference(value):
    if not isinstance(value, str):
        raise SchemaError("Expected a URI string")
    scheme, authority, path, query, fragment = _parts(value)
    if (_INVALID.search(value) or not _valid_authority(scheme, authority)
            or any(c in part for part in (path, query, fragment) for c in "[]")
            or not scheme and ":" in path.partition("/")[0]):
        raise InvalidURI(f"Invalid URI reference: {value!r}")
    return value


def _remove_dots(path):
    """Only literal dot segments are special. Empty segments are real names."""
    segments = []
    for part in path.split("/"):
        if part == "..":
            if segments and segments != [""]:
                segments.pop()
                if not segments:
                    segments.append("")
        elif part != ".":
            segments.append(part)
    if path.endswith(("/.", "/..")):
        segments.append("")
    return "/".join(segments)


def resolve_uri(base, reference):
    """Merge hierarchical paths for every scheme without urljoin's slash folding."""
    scheme, authority, path, query, fragment = _parts(reference)
    if not scheme:
        scheme, parent, inherited, search, _ = _parts(base)
        if not authority:
            authority = parent
            if not path:
                return scheme + authority + inherited + (query or search) + fragment
            if not path.startswith("/"):
                directory, slash, _ = inherited.rpartition("/")
                path = ("/" if parent and not inherited else directory + slash) + path
    return scheme.lower() + authority + _remove_dots(path) + query + fragment
