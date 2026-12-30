"""RFC 3986 reference checks and resolution for the offline schema index."""
from ipaddress import IPv6Address
import re

from jsonschema import SchemaError

if __package__:
    from . import schema_paths
else:
    import schema_paths


class InvalidURI(SchemaError):
    """Lexical URI errors must be reported even in optional input targets."""


_INVALID = re.compile(r"[^a-zA-Z0-9._~:/?#\[\]@!$&'()*+,;=%-]|%(?![a-fA-F0-9]{2})")
_AUTHORITY = re.compile(r"(?:[^\[\]@]*@)?(\[[^\[\]@]+\]|[^\[\]@:]*)(?::[0-9]*)?")
_FUTURE = re.compile(r"[vV][0-9a-fA-F]+\.[a-zA-Z0-9._~!$&'()*+,;=:-]+")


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
    try:
        scheme, authority, path, query, fragment = schema_paths.parts(value)
    except ValueError as exc:
        raise InvalidURI(str(exc)) from exc
    if (_INVALID.search(value) or not _valid_authority(scheme, authority)
            or any(c in part for part in (path, query, fragment) for c in "[]")
            or not scheme and ":" in path.partition("/")[0]):
        raise InvalidURI(f"Invalid URI reference: {value!r}")
    return value


def resolve_uri(base, reference):
    try:
        return schema_paths.resolve_uri(base, reference)
    except ValueError as exc:
        raise InvalidURI(str(exc)) from exc


def resource_uri(base, reference):
    """A network-path reference can inherit HTTP's requirement for a host."""
    return uri_reference(resolve_uri(base, reference))
