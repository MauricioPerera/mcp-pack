"""Compare directed writes only against observations outside the supplied node values."""
if __package__:
    from .tool_schemas import literal
else:
    from tool_schemas import literal


def _candidates(value, owners, path=()):
    """Keep actual positions until we know which rows share a graph."""
    if isinstance(value, list):
        for index, child in enumerate(value):
            yield from _candidates(child, owners, (*path, index))
    elif isinstance(value, dict):
        yield path, value
        supplied = owners.get(id(value), ())
        for key, child in value.items():
            if key not in supplied:
                yield from _candidates(child, owners, (*path, key))


def _endpoint_path(value, endpoints):
    """Inside a single request, array positions are part of the message."""
    if isinstance(value, dict) and all(k in value for k in endpoints):
        return ()
    if isinstance(value, (dict, list)):
        for key, child in value.items() if isinstance(value, dict) else enumerate(value):
            tail = _endpoint_path(child, endpoints)
            if tail is not None:
                return (key, *tail)


def _pair(value, path, endpoints):
    try:
        for key in path:
            value = value[key]
        return tuple(literal(value[k]) for k in endpoints)
    except (TypeError, KeyError, IndexError):
        return None


def _matches(value, sent, path):
    # Only the edge and its enclosing objects may gain metadata.
    if isinstance(sent, dict):
        if not isinstance(value, dict) or not sent.keys() <= value.keys():
            return False
        fields = sent.items()
    else:
        if not isinstance(value, list) or len(value) != len(sent):
            return False
        fields = enumerate(sent)
    return all(_matches(value[k], v, path[1:]) if path and k == path[0] else literal(value[k]) == v
               for k, v in fields)


def _distance(left, right):
    distance = len(left) + len(right)
    for a, b in zip(left, right):
        if a != b:
            break
        distance -= 2
    return distance


def _location(path, anchors):
    # Two sibling graphs in an array may have identical key names. Keep the
    # distance to the owners before discarding order-dependent array indices.
    distance = min((_distance(path, owner) for owner in anchors), default=0)
    return distance, tuple(None if isinstance(k, int) else k for k in path)


def _locations(candidates, link, endpoints):
    path = _endpoint_path(link, endpoints)
    wanted = _pair(link, path, endpoints)
    # Preserve contrary evidence from the same graph. The exact request
    # may also appear in a more distant history of operations.
    related = {}
    for location, row in candidates:
        pair = _pair(row, path, endpoints)
        if pair == wanted or pair == wanted[::-1]:
            match = pair == wanted and _matches(row, link, path)
            related[location] = match or related.get(location, False)
    # An absence check must catch even a secondary copy of the full write.
    return related if any(related.values()) else {}


def observed_links(data, evidence, links):
    """Locate complete connections outside the submitted values of their owners."""
    owners = {id(row): item.args for item in evidence for row, marked in item._records(data) if marked}
    candidates, anchors = [], set()
    for path, row in _candidates(data, owners):
        if id(row) in owners:
            anchors.add(path)
        else:
            candidates.append((path, row))
    located = [(_location(path, anchors), row) for path, row in candidates]
    return [_locations(located, link, evidence[0].endpoints) for link in links]


def _primary(path):
    # A collection may itself be called "metadata". An audit envelope
    # containing copies of operations is not primary evidence.
    audit = {"audit", "auditlog", "audittrail", "journal"}
    for i, key in enumerate(path):
        if key is not None:
            name = key.casefold().replace("_", "").replace("-", "")
            if name in audit or (name in {"meta", "metadata"} and any(path[i + 1:])):
                return False
    return True


def confirmed_links(previous, observed):
    """Bind both writes to the original collection, independent of row order."""
    paths = list(previous)
    for index, locations in enumerate(observed):
        candidates = [p for p in locations if _primary(p[1])]
        nearest = min((distance for distance, _ in candidates), default=None)
        current = frozenset(p for p in candidates if p[0] == nearest)
        if not current or not all(locations[p] for p in current):
            raise ValueError("Directed link missing or reversed in its original collection")
        if index == len(paths):
            paths.append(current)
        elif not paths[index].issubset(current):
            raise ValueError("Directed link moved from its original collection")
    if len(paths) > 1:
        containers = [{(d, path[:-1]) for d, path in group} for group in paths]
        if not set.intersection(*containers):
            raise ValueError("Directed links missing from a common collection")
    return paths
