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
    return not any(is_identifier(key) and literal(row[key]) == literal(original[key])
                   for original in rows(sent) for key in row.keys() & original.keys())


def wraps(row, field, sent):
    """A complete nested value outweighs a copied field or a single list item."""
    return (isinstance(row, dict) and field in row and retains(row[field], sent)
            and distinct_receipt(row, sent))


def _declared_ids(schema, data, sent, receipts, typed):
    # The layout walker itself uses the echo and receipt predicates above.
    if __package__:
        from .record_layout import _declarations
    else:
        from record_layout import _declarations

    selected = {}
    try:
        for props, row in _declarations(schema, sent, data):
            keys = receipts.get(id(row), {})
            for key in keys.keys() & props:
                selected.setdefault(id(row), {})[key] = keys[key]
    except ValueError:
        return {}
    if typed - selected.keys() or len(selected) > 1:
        return {}
    return next(iter(selected.values()), None)


def returned_ids(data, sent, output_schema=None):
    """Prefer a unique echoing row. Otherwise accept an unambiguous ID receipt."""
    candidates, matches, receipts = [], [], {}
    incomplete, typed = False, set()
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
                    # An ID next to a changed projection is not a receipt.
                    incomplete = True
                elif retains(child, original):
                    echoed.add(key)
                elif (allow_receipt and len(group) == 1 and isinstance(group[0], dict)
                      and any(map(is_identifier, group[0])) and distinct_receipt(group[0], original)):
                    row = group[0]
                    ids = {k: v for k, v in row.items() if is_identifier(k)}
                    receipts[id(row)] = ids
                    extra = row.keys() - ids.keys()
                    if not extra:
                        candidates.append(row)
                    elif any(extra.intersection(item) for item in rows(original)):
                        incomplete = True
                    else:  # Metadata requires a typed claim at this exact path.
                        typed.add(id(row))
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
            if allow_receipt and keys and not shared:
                receipts[id(value)] = keys
                # A specific receipt below a generic envelope is still one row.
                if (keys.keys() == {"id"} and len(candidates) == start + 1
                        and candidates[start].keys() & {"recordId", "record_id"}):
                    return
                candidates.append(keys)

    visit(data)
    if output_schema is not None and receipts and not matches and not incomplete:
        declared = _declared_ids(output_schema, data, sent, receipts, typed)
        if declared is not None:
            return declared
    choices = matches or ([] if incomplete or typed else candidates)
    return choices[0] if len(choices) == 1 else {}
