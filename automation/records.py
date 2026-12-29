"""Generate a three-record fixture from schema shapes, with no server profiles."""
from copy import deepcopy
from decimal import Decimal
import hashlib
import json
import secrets

if __package__:
    from . import generated
    from .persistence import Probe, checked_call, live_tool, mark, payload
    from .record_labels import tag_field
    from .record_layout import parent_field
    from .record_rows import RecordEvidence, rows
    from .tool_schemas import literal
else:
    import generated
    from persistence import Probe, checked_call, live_tool, mark, payload
    from record_labels import tag_field
    from record_layout import parent_field
    from record_rows import RecordEvidence, rows
    from tool_schemas import literal


def fingerprint(value):
    # Equivalent JSON numbers share one compact tuple, distinct from other JSON types.
    def canonical(item):
        if isinstance(item, dict):
            return {k: canonical(v) for k, v in sorted(item.items())}
        if isinstance(item, list):
            return [canonical(v) for v in item]
        if type(item) is int or isinstance(item, Decimal):
            number = Decimal(item) if item else Decimal(0)
            digits = "".join(map(str, number.as_tuple().digits)).rstrip("0")
            return number.is_signed(), digits, number.adjusted()
        return item

    return hashlib.sha256(repr(canonical(value)).encode()).hexdigest()


def inputs(tool):
    return tool["inputSchema"].get("properties", {})


def safe_examples(tool, read):
    hints = tool.get("annotations") or {}
    if hints.get("readOnlyHint") is not read:
        return []
    return generated.cases(tool)[0]


def edge_writer(tools, writer):
    for tool in tools:
        if tool["name"] == writer["name"]:
            continue
        for args in safe_examples(tool, False):
            for row in rows(args):
                for src, dst in (("from", "to"), ("source", "target"), ("sourceId", "targetId")):
                    numeric = src == "sourceId" and all(type(row.get(k)) is int for k in (src, dst))
                    if numeric or row.get(src) == row.get(dst) == "sample":
                        return tool, args, src, dst


class Records(Probe):
    def __init__(self, tools):
        self.items = [Probe(tools) for _ in range(3)]
        self.plan = self.items[0].plan
        if not self.plan:
            return
        writer = self.plan[0][0]
        self.edge = deepcopy(edge_writer(tools, writer))
        self.parent = None if self.edge else parent_field(writer, self.plan[0][1])
        self.labels = ["group" + secrets.token_hex(6) for _ in range(2)]
        self.tag = None if self.edge or self.parent else tag_field(
            writer, [(item.plan[0][1], self.labels_for(i)) for i, item in enumerate(self.items)])
        self.mode = ("directed" if self.edge else "parent" if self.parent else
                     "shared-labels" if self.tag else "unavailable")
        self.evidence = []
        self.links = []
        self.snapshots = []
        self.lookup = None
        for tool in tools:
            required = tool["inputSchema"].get("required", [])
            if (len(required) == 1 and generated.is_identifier(required[0])
                    and safe_examples(tool, True)):
                self.lookup = deepcopy(tool), required[0]
                break

    def labels_for(self, index):
        return self.labels[max(index - 1, 0):index + 1]

    def check_live(self, tools):
        for item in self.items:
            item.check_live(tools)
        live = {t["name"]: t for t in tools}
        for extra in (self.edge, self.lookup):
            if extra:
                tool = extra[0]
                current = live_tool(live, tool)
                if literal(current.get("inputSchema")) != literal(tool["inputSchema"]):
                    raise ValueError("Record contract changed")

    def write(self, invoke, resources=None):
        endpoints = []
        for i, item in enumerate(self.items):
            _, args = item.plan[0]
            if self.tag:
                args[self.tag] = self.labels_for(i)
            if self.parent and i:
                key, out = self.parent
                args[key] = self.items[i-1].created[out]
                self.links.append(args[key])
            item.write(invoke, resources)
            # The first reply may identify an ID receipt or prove that an
            # ambiguous same-named field really wraps the submitted value.
            if not i and self.mode == "unavailable":
                self.parent = parent_field(item.plan[0][0], args, observed=item.created)
                if self.parent:
                    self.mode = "parent"
            identity = self.parent[1] if self.parent else None
            lookup = self.lookup[1] if self.lookup else None
            evidence = RecordEvidence(item, identity, self.edge, lookup)
            if self.parent and identity not in evidence.created:
                raise ValueError("Missing parent record identity")
            item.created = evidence.created
            if self.parent:
                self.distinct(item.created[identity], [prev.created[identity] for prev in self.items[:i]])
            self.evidence.append(evidence)
            owner = self.check_row(i, item.observed)
            if self.edge:
                value = evidence.node_id(owner, lookup) if self.edge[2] == "sourceId" else evidence.token
                self.distinct(value, endpoints)
                endpoints.append(value)
        if self.edge:
            tool, template, src, dst = self.edge
            for left, right in zip(endpoints, endpoints[1:]):
                args = mark(template, "link" + secrets.token_hex(5))
                row = next(r for r in rows(args) if src in r and dst in r)
                row[src], row[dst] = left, right
                checked_call(tool, args, invoke)
                # The peer sees the JSON decimal spelling, not the binary float.
                self.links.append(literal(generated.schema_numbers(row)))
        self.verify_records(invoke, resources, "write")

    @staticmethod
    def distinct(value, previous):
        if any(literal(value) == literal(other) for other in previous):
            raise ValueError("Relations require distinct record identities")

    def check_row(self, index, data):
        parent = (self.parent[0], self.links[index - 1]) if self.parent and index else None
        labels = (self.tag, self.labels_for(index)) if self.tag else None
        return self.evidence[index].verify(data, parent, labels)

    def verify_records(self, invoke, resources, phase):
        current = []
        for i, item in enumerate(self.items):
            if not item.present(invoke, resources):
                raise ValueError(f"Record {i+1} missing or changed at {phase}")
            observations = [item.uri, self.check_row(i, item.observed)]
            if self.edge and i == 0:
                for link in self.links:
                    if not any(all(k in row and literal(row[k]) == v for k, v in link.items())
                               for row in rows(item.observed)):
                        raise ValueError("Directed link missing or reversed")
            if self.lookup and item.created:
                tool, key = self.lookup
                identity = self.evidence[i].key
                reply = checked_call(tool, {key: item.created[identity]}, invoke)
                observations.append(self.check_row(i, payload(reply)))
            current.append(fingerprint(observations))
        if phase == "write":
            self.snapshots = current
        elif current != self.snapshots:
            raise ValueError("Persistent content or relationships changed")
        print("Records", phase, "3/3", self.mode, "links", 2 if self.mode != "unavailable" else 0,
              "digests", [h[:12] for h in current], flush=True)

    def reopen(self, invoke, resources=None):
        self.verify_records(invoke, resources, "restart")

    def control(self, invoke, resources=None):
        for item in self.items:
            item.control(invoke, resources)
            if not item.uri and any(key in json.dumps(item.observed, default=str)
                                     for key in self.labels + [x.token for x in self.items]):
                raise ValueError("Data leaked into empty storage")
        print("Records control 0/3", self.mode, flush=True)

    def recover(self, invoke, resources=None):
        self.verify_records(invoke, resources, "recovery")
