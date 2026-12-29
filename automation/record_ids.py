"""Identify returned record keys without mining the caller's submitted payload."""
if __package__:
    from .tool_schemas import literal
else:
    from tool_schemas import literal


RECORD_KEYS = ("id", "record_id", "recordId")


def is_identifier(key):
    return key == "id" or key.endswith(("_id", "Id"))


def rows(value):
    if isinstance(value, dict):
        yield value
        for child in value.values():
            yield from rows(child)
    elif isinstance(value, list):
        for child in value:
            yield from rows(child)


def retains(value, sent):
    """Accept added object metadata, preserving submitted values and array positions."""
    if isinstance(sent, dict):
        return (isinstance(value, dict) and all(k in value and retains(value[k], v)
                                                for k, v in sent.items()))
    if isinstance(sent, list):
        return (isinstance(value, list) and len(value) == len(sent)
                and all(retains(v, s) for v, s in zip(value, sent)))
    return literal(value) == literal(sent)


def distinct_receipt(row, sent):
    """Added metadata cannot turn a projection of an input ID into a receipt."""
    if isinstance(sent, list):
        return all(distinct_receipt(row, item) for item in sent)
    return not isinstance(sent, dict) or not any(
        is_identifier(key) and literal(row[key]) == literal(sent[key]) for key in row.keys() & sent.keys())


def wraps(row, field, sent):
    """A complete nested value outweighs a copied field or a single list item."""
    return (isinstance(row, dict) and field in row and retains(row[field], sent)
            and distinct_receipt(row, sent))


def returned_ids(data, sent):
    """Prefer a unique echoing row. Otherwise accept an unambiguous ID receipt."""
    candidates, matches = [], []
    incomplete = False
    fields = {key for key in sent if not is_identifier(key)}

    def visit(value, allow_receipt=True):
        nonlocal incomplete
        if isinstance(value, list):
            for child in value:
                visit(child, allow_receipt)
        elif isinstance(value, dict):
            keys = {k: v for k, v in value.items() if is_identifier(k)}
            shared = fields.intersection(value)
            echoed = set()
            for key in shared:
                child, original = value[key], sent[key]
                group = child if isinstance(child, list) else [child]
                wrapped = [row for row in group if wraps(row, key, original)]
                if wrapped:
                    for row in wrapped:
                        visit(row)
                elif any(isinstance(row, dict) and key in row and any(map(is_identifier, row))
                         and distinct_receipt(row, original) for row in group):
                    # A repeated projection cannot hide a changed payload
                    # next to the returned row's own identifier.
                    incomplete = True
                elif retains(child, original):
                    echoed.add(key)
                elif (allow_receipt and len(group) == 1 and isinstance(group[0], dict) and group[0]
                      and all(map(is_identifier, group[0])) and distinct_receipt(group[0], original)):
                    candidates.append(group[0])
                else:
                    incomplete = True
            if shared and echoed == shared:
                # An echo without a key cannot borrow the envelope's ID.
                matches.append(keys if shared == fields else {})
            start = len(candidates)
            for key, child in value.items():
                if key not in sent:
                    # A sibling of submitted data may contain a complete
                    # row, but its bare ID cannot repair a changed value.
                    visit(child, allow_receipt and not shared)
            # A specific receipt below a generic envelope is still one row.
            # Two siblings or competing specific IDs remain ambiguous.
            if (keys.keys() == {"id"} and len(candidates) == start + 1
                    and candidates[start].keys() & {"recordId", "record_id"}):
                return
            # A changed payload is not a bare acknowledgement. Never fall
            # back to its envelope when no nested row reproduced the input.
            if allow_receipt and keys and not shared:
                candidates.append(keys)

    visit(data)
    choices = matches or ([] if incomplete else candidates)
    return choices[0] if len(choices) == 1 else {}
