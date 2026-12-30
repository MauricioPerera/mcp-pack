"""Match partial marker claims and bind marker-free write receipts."""
from copy import deepcopy

if __package__:
    from .persistence import has_marker
    from .record_ids import retains, returned_ids
    from .record_layout import receipt_rows
    from .tool_schemas import literal
else:
    from persistence import has_marker
    from record_ids import retains, returned_ids
    from record_layout import receipt_rows
    from tool_schemas import literal


def direct_claim(row, fields, sent, token):
    """Another identified row can wrap a retained marker in added keys."""
    return token in row.values() or any(
        not isinstance(sent[k], list) and has_marker(row[k], token) for k in fields)


def containers(value, owners=None, path=()):
    """Visit objects and arrays with exact paths, excluding stored input values."""
    if not isinstance(value, (dict, list)):
        return
    yield path, value
    owner = owners.get(id(value)) if owners else None
    for key, child in value.items() if isinstance(value, dict) else enumerate(value):
        if owner is None or key not in owner.args:
            yield from containers(child, owners, (*path, key))


def _owner_path(data, owner):
    """An index can move within a listing, but a history is a different collection."""
    path = next(path for path, row in containers(data) if row is owner)
    return tuple(None if isinstance(key, int) else key for key in path)


class InitialRow:
    """The first listing can supply evidence missing from a bare acknowledgement."""
    def __init__(self, data, owner):
        self.path = _owner_path(data, owner)
        self.value = deepcopy(owner)

    def verify(self, data, owner):
        if not retains(owner, self.value) or _owner_path(data, owner) != self.path:
            raise ValueError("Record identity or content changed since the first read")


def check_relations(owner, created, parent, labels):
    for key, expected in created.items():
        if not owner or key not in owner or literal(owner[key]) != literal(expected):
            raise ValueError("Record identity mismatch")
    if parent:
        key, expected = parent
        if not owner or key not in owner or literal(owner[key]) != literal(expected):
            raise ValueError("Incorrect parent reference")
    if labels:
        key, expected = labels
        if not owner:
            raise ValueError("Missing label membership")
        actual = owner.get(key)
        if (not isinstance(actual, list) or not all(isinstance(v, str) for v in actual)
                or sorted(actual) != sorted(expected)):
            raise ValueError("Incorrect label membership")


def claims_marker(value, sent, token):
    """Partial claims preserve field names, but may move within an array."""
    if isinstance(value, list):
        return any(claims_marker(item, sent, token) for item in value)
    if isinstance(sent, list):
        return any(claims_marker(value, item, token) for item in sent)
    if isinstance(value, dict) and isinstance(sent, dict):
        return any(claims_marker(value[k], sent[k], token) for k in value.keys() & sent.keys())
    return value == sent == token


def receipt_identity(item, sent, keys, available, owner):
    """Prefer IDs declared at the response path over unrelated metadata."""
    data = item.created
    identifiers = set(keys)
    declared = list(receipt_rows(item.plan[0][0], sent, data, identifiers))
    # Undeclared metadata may repeat the same key. Other declared rows,
    # including a second element at the same path, must still agree.
    confirmations = declared or available
    if any(row is data for row in declared):
        return data, confirmations
    source = next((row for key in keys for row in confirmations if key in row), {})
    # A generic envelope can wrap a specific receipt. Keep the outer ID
    # if the marked row also uses that key.
    if not declared and isinstance(data, dict) and identifiers.intersection(data) == {"id"}:
        nested = returned_ids(data, sent)
        if {"recordId", "record_id"}.intersection(nested):
            observed = owner(item.observed)
            if observed:
                source = data if "id" in observed else nested
    return source, confirmations
