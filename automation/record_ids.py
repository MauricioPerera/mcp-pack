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


def returned_ids(data, sent):
    """Prefer a unique echoing row. Otherwise accept an unambiguous ID receipt."""
    candidates, matches = [], []

    def visit(value):
        if isinstance(value, list):
            for child in value:
                visit(child)
        elif isinstance(value, dict):
            keys = {k: v for k, v in value.items() if is_identifier(k)}
            if any(k not in keys and literal(value[k]) == literal(sent[k])
                   for k in sent.keys() & value.keys()):
                # An echo without a key cannot borrow the envelope's ID.
                matches.append(keys)
            start = len(candidates)
            for key, child in value.items():
                if key not in sent:
                    visit(child)
                elif literal(child) != literal(sent[key]):
                    # A wrapper can have the same name as the submitted field.
                    for row in child if isinstance(child, list) else [child]:
                        if isinstance(row, dict) and key in row and literal(row[key]) == literal(sent[key]):
                            visit(row)
            # A specific receipt below a generic envelope is still one row.
            # Two siblings or competing specific IDs remain ambiguous.
            if (keys.keys() == {"id"} and len(candidates) == start + 1
                    and candidates[start].keys() & {"recordId", "record_id"}):
                return
            if keys:
                candidates.append(keys)

    visit(data)
    choices = matches or candidates
    return choices[0] if len(choices) == 1 else {}
