"""Compare directed writes only against observations outside the supplied node values."""
from collections import Counter, namedtuple

if __package__:
    from .record_identity import containers, group_key
    from .tool_schemas import literal
else:
    from record_identity import containers, group_key
    from tool_schemas import literal

_Location = namedtuple("_Location", "distance path container peers")


def endpoint_rows(args):
    """Keep indices within one request, preferring actual pairs over audit metadata."""
    rows = ((path, row) for path, row in containers(args) if isinstance(row, dict))
    return sorted(rows, key=lambda entry: not _primary(entry[0], request=True))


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
    for i, (a, b) in enumerate(zip(left, right)):
        if a != b:
            return len(left) + len(right) - 2 * i
    return abs(len(left) - len(right))


def _group(value, prefix, anchors):
    """Sibling graphs can share every key and still own different nodes."""
    nodes = frozenset(token for owner, token in anchors.items() if owner[:len(prefix)] == prefix)
    return group_key(value), nodes


def _location(data, path, anchors, counts=None):
    # Stable IDs survive reordering. Concrete paths distinguish anonymous siblings.
    distance = min((_distance(path, owner) for owner in anchors), default=0)
    stable = [group_key(data)]
    for i, key in enumerate(path):
        data = data[key]
        if isinstance(key, int):
            key = _group(data, path[:i + 1], anchors) if i + 1 < len(path) else None
        stable.append(key)
        # Bind wrapper identities, but let the edge itself gain metadata.
        if isinstance(key, str) and i + 1 < len(path) and (identity := group_key(data)):
            stable.append(identity)
    stable = tuple(stable)
    return _Location(distance, stable, path[:-1], counts.get(stable, 1) if counts else 1)


def _locations(candidates, link, endpoints, path):
    wanted = _pair(link, path, endpoints)
    # Preserve contrary evidence in the same graph even if a distant history contains a copy.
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
    # A graph may list just the IDs of nodes whose full rows live elsewhere.
    nodes = [(item.node_key, literal(item.first.value[item.node_key]), item.token)
             for item in evidence if item.node_key]
    candidates, arrays, anchors, records = [], [], {}, set()
    for path, row in containers(data, owners):
        if isinstance(row, list):
            arrays.append(path)
            if any(path[:i] in records for i in range(len(path))):
                continue
            for index, entry in enumerate(row):
                for key, value, token in nodes:
                    ref = entry[key] if isinstance(entry, dict) and entry.keys() == {key} else entry
                    if not isinstance(ref, (list, dict)) and literal(ref) == value:
                        anchors[(*path, index)] = token
        elif id(row) in owners:
            anchors[path] = owners[id(row)].token
            records.add(path)
        else:
            candidates.append((path, row))
            if _pair(row, evidence[0].edge_path, evidence[0].endpoints):
                records.add(path)
    counts = Counter((*_location(data, path, anchors).path, None) for path in arrays)
    located = [(_location(data, path, anchors, counts), row) for path, row in candidates]
    return [_locations(located, link, evidence[0].endpoints, evidence[0].edge_path) for link in links]


def _primary(path, *, request=False):
    # A collection may be called "metadata", unlike a nested audit copy.
    audit = {"audit", "auditlog", "audittrail", "journal"}
    for i, key in enumerate(path):
        if isinstance(key, str):
            name = key.casefold().replace("_", "").replace("-", "")
            if name in audit or (name in {"meta", "metadata"} and (request or any(path[i + 1:]))):
                return False
    return True


def confirmed_links(previous, observed):
    """Bind both writes to the original collection, independent of row order."""
    confirmed, original = [], None
    for index, locations in enumerate(observed):
        # Distance breaks ties only on discovery. A later, closer mirror
        # cannot replace a confirmed path or attract the second write.
        before = previous[index] if index < len(previous) else {}
        candidates = [p for p in locations if _primary(p.path)
                      and (not before or (p.distance, p.path) in before)
                      and (original is None or p.container in original)]
        nearest = min((p.distance for p in candidates), default=None)
        selected = {p: (p.distance, p.path) for p in candidates if p.distance == nearest}
        if not selected or not all(locations[p] for p in selected):
            raise ValueError("Directed link missing or reversed in its original collection")
        if original is None:
            original = {p.container for p in selected}
        elif {p.container for p in selected} != original:
            raise ValueError("Directed links missing from a common collection")
        # Existing empty siblings can reorder. A new indistinguishable sibling
        # missing the link could be the original, even if a late copy is complete.
        used = Counter(selected.values())
        missing = {key: p.peers - used[key] for p, key in selected.items()}
        if any(key not in missing or missing[key] > n for key, n in before.items()):
            raise ValueError("Directed link moved from its original collection")
        confirmed.append(missing)
    return confirmed
