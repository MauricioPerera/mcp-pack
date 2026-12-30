"""Path operations shared with the standard-library catalog reader."""
import re
from urllib.parse import unquote


# Keep delimiters to distinguish an absent component from an explicitly empty one.
_PARTS = re.compile(r"([A-Za-z][A-Za-z0-9+.-]*:)?(//[^/?#]*)?([^?#]*)(\?[^#]*)?(#[^#]*)?")


def parts(value):
    match = _PARTS.fullmatch(value)
    if not match:
        raise ValueError(f"Invalid URI reference: {value!r}")
    return match.groups("")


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
    scheme, authority, path, query, fragment = parts(reference)
    if not scheme:
        scheme, parent, inherited, search, _ = parts(base)
        if not authority:
            authority = parent
            if not path:
                return scheme + authority + inherited + (query or search) + fragment
            if not path.startswith("/"):
                directory, slash, _ = inherited.rpartition("/")
                path = ("/" if parent and not inherited else directory + slash) + path
    return scheme.lower() + authority + _remove_dots(path) + query + fragment


def pointer(root, fragment):
    """Return the JSON path of an object reached by a local pointer."""
    path = []
    for token in unquote(fragment[1:], errors="strict").split("/"):
        if re.search(r"~(?![01])", token):
            raise ValueError("invalid JSON Pointer escape")
        key = token.replace("~1", "/").replace("~0", "~")
        if isinstance(root, list):
            if len(key) > len(str(len(root))) or not re.fullmatch(r"0|[1-9][0-9]*", key):
                raise ValueError("invalid JSON Pointer index")
            key = int(key)
        elif not isinstance(root, dict):
            raise ValueError("reference traverses a scalar")
        root = root[key]
        path.append(key)
    return tuple(path), root
