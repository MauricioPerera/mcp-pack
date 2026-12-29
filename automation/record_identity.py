"""Match partial marker claims and bind marker-free write receipts."""
if __package__:
    from .persistence import has_marker
    from .record_ids import returned_ids
    from .record_layout import receipt_rows
else:
    from persistence import has_marker
    from record_ids import returned_ids
    from record_layout import receipt_rows


def direct_claim(row, fields, sent, token):
    """Another identified row can wrap a retained marker in added keys."""
    return token in row.values() or any(
        not isinstance(sent[k], list) and has_marker(row[k], token) for k in fields)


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
