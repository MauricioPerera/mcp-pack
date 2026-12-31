"""Match partial marker claims and bind marker-free write receipts."""
from copy import deepcopy
from decimal import Decimal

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


_GROUP_KEYS = ("id", "recordId", "record_id", "uuid", "collectionId", "collection_id",
               "graphId", "graph_id", "groupId", "group_id", "name")


def group_key(value):
    """A generic ID may be shared by distinct named groups."""
    if isinstance(value, dict):
        return tuple((k, value[k]) for k in _GROUP_KEYS if type(value.get(k)) in (str, int, Decimal))
    return ()


def _owner_path(data, owner):
    """An index may move. Bind the enclosing groups and the collection keys."""
    if data is owner or isinstance(owner, str) and data == owner:
        return ()
    if not isinstance(data, (dict, list)):
        return None
    for key, child in data.items() if isinstance(data, dict) else enumerate(data):
        suffix = _owner_path(child, owner)
        if suffix is not None:
            field = key if isinstance(key, str) else None
            return ((field, group_key(data)), *suffix)


class RowCollection(list):
    """A listing whose order can be ignored when comparing observations."""


def _snapshot(data, path, owner):
    """Mark only arrays that actually lead to this row, never its own lists."""
    if not path:
        return data if retains(data, owner) else None
    (key, group), rest = path[0], path[1:]
    if isinstance(data, list) and key is None:
        values = RowCollection(data)
        found = False
        for index, item in enumerate(data):
            if (child := _snapshot(item, rest, owner)) is not None:
                values[index], found = child, True
        return values if found else None
    if isinstance(data, dict) and key in data and (group is None or group_key(data) == group):
        if (child := _snapshot(data[key], rest, owner)) is not None:
            return {**data, key: child}


def listing_snapshot(observations, evidence):
    """Match groups by identity and marker. Keep per-query metadata in the digest."""
    uri, *values = observations
    for item in evidence:
        row = item.first
        for index, data in enumerate(values):
            proof = row.query if index else (row.path, row.value)
            if proof and (marked := _snapshot(data, *proof)) is not None:
                values[index] = marked
    return [uri, *values]


def _matches_lookup(value, first, sent):
    """A lookup may omit listing-only metadata, but never contradict it."""
    if isinstance(first, dict) and isinstance(value, dict):
        fields = sent if isinstance(sent, dict) else {}
        required = first.keys() & fields.keys()
        return required <= value.keys() and all(
            _matches_lookup(value[k], first[k], fields.get(k)) for k in first.keys() & value.keys())
    if isinstance(first, list) and isinstance(value, list):
        items = sent if isinstance(sent, list) else []
        return len(value) == len(first) and all(
            _matches_lookup(v, first[i], items[i] if i < len(items) else None) for i, v in enumerate(value))
    return literal(value) == literal(first)


class InitialRow:
    """The first listing can supply evidence missing from a bare acknowledgement."""
    def __init__(self, data, owner, sent):
        self.path = _owner_path(data, owner)
        self.value = deepcopy(owner)
        self.current, self.query = self.value, None
        self.sent = sent

    def verify(self, data, owner, *, lookup=False, evidence=None):
        path = _owner_path(data, owner)
        if lookup:
            matches = all(_matches_lookup(owner, row, self.sent) for row in (self.value, self.current))
        else:
            matches = path == self.path and retains(owner, self.value)
        if not matches:
            raise ValueError("Record identity or content changed since the first read")
        if lookup:
            # Query envelopes may name the selected ID. Hash them in full, but
            # locate parallel collections by their paths and verified row values.
            if evidence is not None and isinstance(owner, dict):
                keys = {k: v for k, v in owner.items() if k in evidence.identifiers or v == evidence.token}
                owner = keys | {k: self.sent[k] for k in evidence.fields if k in owner}
            self.query = tuple((key, None) for key, _ in path), owner
        else:
            self.current = owner
        return data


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
    # Keep a generic envelope ID only if the marked row also uses it.
    if not declared and isinstance(data, dict) and identifiers.intersection(data) == {"id"}:
        nested = returned_ids(data, sent)
        if {"recordId", "record_id"}.intersection(nested):
            observed = owner(item.observed)
            if observed:
                source = data if "id" in observed else nested
    return source, confirmations
