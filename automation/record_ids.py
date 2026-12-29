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


def wraps(row, field, sent):
    """An empty object alone cannot distinguish an echo from its enclosing row."""
    if not isinstance(row, dict) or field not in row or not retains(row[field], sent):
        return False
    samples = sent if isinstance(sent, list) else [sent]
    return not any(isinstance(v, dict) and v and retains(row, v) for v in samples)


def returned_ids(data, sent):
    """Prefer a unique echoing row. Otherwise accept an unambiguous ID receipt."""
    candidates, matches = [], []

    def visit(value):
        if isinstance(value, list):
            for child in value:
                visit(child)
        elif isinstance(value, dict):
            keys = {k: v for k, v in value.items() if is_identifier(k)}
            shared = (sent.keys() & value.keys()) - keys.keys()
            echoed = {k for k in shared if retains(value[k], sent[k])
                      and not wraps(value[k], k, sent[k])}
            if shared and echoed == shared:
                # An echo without a key cannot borrow the envelope's ID.
                matches.append(keys)
            start = len(candidates)
            for key, child in value.items():
                if key not in sent:
                    visit(child)
                elif key in shared and key not in echoed:
                    # A wrapper can have the same name as the submitted field.
                    for row in child if isinstance(child, list) else [child]:
                        if wraps(row, key, sent[key]):
                            visit(row)
            # A specific receipt below a generic envelope is still one row.
            # Two siblings or competing specific IDs remain ambiguous.
            if (keys.keys() == {"id"} and len(candidates) == start + 1
                    and candidates[start].keys() & {"recordId", "record_id"}):
                return
            # A changed payload is not a bare acknowledgement. Never fall
            # back to its envelope when no nested row reproduced the input.
            if keys and not shared:
                candidates.append(keys)

    visit(data)
    choices = matches or candidates
    return choices[0] if len(choices) == 1 else {}
