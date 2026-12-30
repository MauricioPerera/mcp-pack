"""Compare directed writes only against observations outside the supplied node values."""
from collections import namedtuple

if __package__:
    from .tool_schemas import literal
else:
    from tool_schemas import literal

_Location = namedtuple("_Location", "distance path container")


def _candidates(value, owners, path=()):
    """Keep actual positions until we know which rows share a graph."""
    if isinstance(value, list):
        for index, child in enumerate(value):
            yield from _candidates(child, owners, (*path, index))
    elif isinstance(value, dict):
        yield path, value
        owner = owners.get(id(value))
        supplied = owner.args if owner else ()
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


def _group(value, prefix, anchors):
    """Track an enclosing array element by its ID or by the nodes it owns."""
    if isinstance(value, dict):
        for key in ("id", "collectionId", "collection_id", "graphId", "graph_id", "groupId", "group_id", "name"):
            if type(value.get(key)) in (str, int):
                return key, value[key]
    return frozenset(token for owner, token in anchors.items() if owner[:len(prefix)] == prefix)


def _location(data, path, anchors):
    # Stable identities survive reordering. Concrete parent paths also keep
    # anonymous siblings distinct within this particular observation.
    distance = min((_distance(path, owner) for owner in anchors), default=0)
    stable = []
    for i, key in enumerate(path):
        data = data[key]
        if isinstance(key, int):
            key = _group(data, path[:i + 1], anchors) if i + 1 < len(path) else None
        stable.append(key)
    return _Location(distance, tuple(stable), path[:-1])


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
    owners = {id(row): item for item in evidence for row, marked in item._records(data) if marked}
    candidates, anchors = [], {}
    for path, row in _candidates(data, owners):
        if id(row) in owners:
            anchors[path] = owners[id(row)].token
        else:
            candidates.append((path, row))
    located = [(_location(data, path, anchors), row) for path, row in candidates]
    return [_locations(located, link, evidence[0].endpoints) for link in links]


def _primary(path):
    # A collection may itself be called "metadata". An audit envelope
    # containing copies of operations is not primary evidence.
    audit = {"audit", "auditlog", "audittrail", "journal"}
    for i, key in enumerate(path):
        if isinstance(key, str):
            name = key.casefold().replace("_", "").replace("-", "")
            if name in audit or (name in {"meta", "metadata"} and any(path[i + 1:])):
                return False
    return True


def confirmed_links(previous, observed):
    """Bind both writes to the original collection, independent of row order."""
    groups = []
    for index, locations in enumerate(observed):
        candidates = [p for p in locations if _primary(p.path)]
        nearest = min((p.distance for p in candidates), default=None)
        selected = {p: (p.distance, p.path) for p in candidates if p.distance == nearest}
        if not selected or not all(locations[p] for p in selected):
            raise ValueError("Directed link missing or reversed in its original collection")
        if index < len(previous):
            if not previous[index].issubset(selected.values()):
                raise ValueError("Directed link moved from its original collection")
            selected = {p: key for p, key in selected.items() if key in previous[index]}
        groups.append(selected)
    # A late copy cannot establish a common collection or become required on restart.
    containers = [{p.container for p in group} for group in groups]
    common = containers and set.intersection(*containers)
    if groups and not common:
        raise ValueError("Directed links missing from a common collection")
    return [frozenset(key for p, key in group.items() if p.container in common) for group in groups]
