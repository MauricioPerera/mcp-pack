"""Generate a three-record fixture from schema shapes, with no server profiles."""
from copy import deepcopy
from decimal import Decimal
import hashlib
import json
import secrets

if __package__:
    from . import generated
    from .persistence import Probe, checked_call, live_tool, lookup_call, mark, payload
    from .record_identity import RowCollection, listing_snapshot
    from .record_labels import tag_field
    from .record_layout import parent_field
    from .record_links import confirmed_links, endpoint_rows, observed_links
    from .record_lookups import lookup_for
    from .record_rows import RecordEvidence
    from .tool_schemas import literal, signature
else:
    import generated
    from persistence import Probe, checked_call, live_tool, lookup_call, mark, payload
    from record_identity import RowCollection, listing_snapshot
    from record_labels import tag_field
    from record_layout import parent_field
    from record_links import confirmed_links, endpoint_rows, observed_links
    from record_lookups import lookup_for
    from record_rows import RecordEvidence
    from tool_schemas import literal, signature


def fingerprint(value):
    # Equivalent JSON numbers share one compact tuple, distinct from other JSON types.
    def canonical(item):
        if isinstance(item, dict):
            return {k: canonical(v) for k, v in sorted(item.items())}
        if isinstance(item, list):
            values = [canonical(v) for v in item]
            return sorted(values, key=repr) if isinstance(item, RowCollection) else values
        if type(item) is int or isinstance(item, Decimal):
            number = Decimal(item) if item else Decimal(0)
            digits = "".join(map(str, number.as_tuple().digits)).rstrip("0")
            return number.is_signed(), digits, number.adjusted()
        return item

    return hashlib.sha256(repr(canonical(value)).encode()).hexdigest()


def inputs(tool):
    return tool["inputSchema"].get("properties", {})


def safe_examples(tool, read):
    return generated.cases(tool)[0] if generated.hints_for(tool).get("readOnlyHint") is read else []


def edge_writer(tools, writer):
    for tool in tools:
        if tool["name"] == writer["name"]:
            continue
        for args in safe_examples(tool, False):
            for path, row in endpoint_rows(args):
                for src, dst in (("from", "to"), ("source", "target"), ("sourceId", "targetId")):
                    numeric = src == "sourceId" and all(type(row.get(k)) is int for k in (src, dst))
                    if numeric or row.get(src) == row.get(dst) == "sample":
                        return tool, args, path, src, dst


class Records(Probe):
    def __init__(self, tools):
        markers = ["probe" + secrets.token_hex(10) for _ in range(3)]
        self.items = [Probe(tools, token=token, markers=markers) for token in markers]
        self.plan = self.items[0].plan if all(item.plan for item in self.items) else None
        if not self.plan:
            return
        writer = self.plan[0][0]
        self.edge = deepcopy(edge_writer(tools, writer))
        self.parent = None if self.edge else parent_field(writer, self.plan[0][1])
        self.labels = ["group" + secrets.token_hex(6) for _ in range(2)]
        self.tag = None if self.edge or self.parent else tag_field(
            writer, [(item.plan[0][1], self.labels_for(i)) for i, item in enumerate(self.items)],
            markers=[item.token for item in self.items])
        self.mode = ("directed" if self.edge else "parent" if self.parent else
                     "shared-labels" if self.tag else "unavailable")
        self.evidence = []
        self.links, self.link_paths = [], []
        self.snapshots = []
        self.lookup = deepcopy(lookup_for(tools))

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
                if signature(current.get("inputSchema")) != signature(tool["inputSchema"]):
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
            item.write(invoke, resources, observe=self.check_view)
            # The first reply may identify an ID receipt or prove that an
            # ambiguous same-named field really wraps the submitted value.
            if not i and not self.edge and not self.tag:
                parent = parent_field(item.plan[0][0], args, observed=item.created)
                if self.parent and not parent:
                    raise ValueError("Missing parent record identity")
                self.parent = parent
                self.mode = "parent" if parent else "unavailable"
            identity = self.parent[1] if self.parent else None
            lookup = self.lookup[1] if self.lookup else None
            evidence = RecordEvidence(item, identity, self.edge, lookup)
            if self.parent and identity not in evidence.created:
                raise ValueError("Missing parent record identity")
            item.created = evidence.created
            if self.parent:
                self.distinct(item.created[identity], [prev.created[identity] for prev in self.items[:i]])
            self.evidence.append(evidence)
            owner = self.check_row(i, item.observed, initial=True)
            if self.edge:
                value = evidence.node_id(owner, lookup)
                self.distinct(value, endpoints)
                endpoints.append(value)
        if self.edge:
            tool, template, path, src, dst = self.edge
            first = self.items[0]
            for left, right in zip(endpoints, endpoints[1:]):
                args = mark(template, "link" + secrets.token_hex(5))
                row = args
                for key in path:
                    row = row[key]
                row[src], row[dst] = left, right
                # The second baseline also proves that the first connection took effect.
                if not first.present(invoke, resources):
                    raise ValueError("Record missing before directed connection")
                self.check_view(first.view(), first.observed)
                link = literal(generated.schema_numbers(args))
                seen = observed_links(first.observed, self.evidence, [*self.links, link])
                if seen[-1]:
                    raise ValueError("Directed link already present before connect")
                self.link_paths = confirmed_links(self.link_paths, seen[:-1])
                checked_call(tool, args, invoke)
                self.links.append(link)
        self.verify_records(invoke, resources, "write")

    @staticmethod
    def distinct(value, previous):
        if any(literal(value) == literal(other) for other in previous):
            raise ValueError("Relations require distinct record identities")

    def check_view(self, view, data):
        """Check even the rows other than the one motivating this read."""
        return {i: self.check_row(i, data) for i in range(len(self.evidence)) if self.items[i].view() == view}

    def check_row(self, index, data, *, initial=False, lookup=False):
        parent = (self.parent[0], self.links[index - 1]) if self.parent and index else None
        labels = (self.tag, self.labels_for(index)) if self.tag else None
        evidence = self.evidence[index]
        result = evidence.verify(data, parent, labels, initial=initial, lookup=lookup)
        owner = evidence.first.current
        if self.lookup and not lookup and isinstance(owner, dict) and self.lookup[1] in owner:
            evidence.key = self.lookup[1]
            evidence.created[evidence.key] = owner[evidence.key]
        return result

    def verify_records(self, invoke, resources, phase):
        readings = []
        for i, item in enumerate(self.items):
            if not item.present(invoke, resources):
                raise ValueError(f"Record {i+1} missing or changed at {phase}")
            if self.edge and item.same_reader(self.items[0]):
                seen = observed_links(item.observed, self.evidence, self.links)
                self.link_paths = confirmed_links(self.link_paths, seen)
            observations = [item.uri, self.check_view(item.view(), item.observed)[i]]
            if self.lookup:
                tool, key = self.lookup
                evidence = self.evidence[i]
                owner = evidence.first.current
                if key not in item.created and isinstance(owner, dict) and "id" in owner:
                    evidence.key = "id"
                    item.created["id"] = owner["id"]
                if evidence.key:
                    reply = lookup_call(tool, key, item.created[evidence.key], invoke)
                    observations.append(self.check_row(i, payload(reply), lookup=True))
            readings.append(observations)
        # All three lookups can contribute collection paths to the same reply.
        current = [fingerprint(listing_snapshot(row, self.evidence)) for row in readings]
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
            if self.edge and not item.uri and any(observed_links(item.observed, self.evidence, self.links)):
                raise ValueError("Directed link leaked into empty storage")
            if not item.uri and any(key in json.dumps(item.observed, default=str)
                                     for key in self.labels + [x.token for x in self.items]):
                raise ValueError("Data leaked into empty storage")
        print("Records control 0/3", self.mode, flush=True)

    def recover(self, invoke, resources=None):
        self.verify_records(invoke, resources, "recovery")
