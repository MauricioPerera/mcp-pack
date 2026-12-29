"""Generate a three-record fixture from schema shapes, with no server profiles."""
from decimal import Decimal
import hashlib
import json
import re
import secrets

from referencing.exceptions import Unresolvable

if __package__:
    from . import generated
    from .persistence import Probe, arguments_for, checked_call, mark
    from .tool_schemas import literal
else:
    import generated
    from persistence import Probe, arguments_for, checked_call, mark
    from tool_schemas import literal


def rows(value):
    if isinstance(value, dict):
        yield value
        for child in value.values():
            yield from rows(child)
    elif isinstance(value, list):
        for child in value:
            yield from rows(child)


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
        if tool is writer:
            continue
        for args in safe_examples(tool, False):
            for row in rows(args):
                for src, dst in (("from", "to"), ("source", "target"), ("sourceId", "targetId")):
                    if row.get(src) == row.get(dst) == "sample":
                        return tool, args, src, dst


def parent_field(writer):
    outputs = writer.get("outputSchema", {}).get("properties", {})
    for key in inputs(writer):
        match = re.fullmatch(r"(parent|previous|predecessor)_?(.*id)", key, re.I)
        if match:
            for out in outputs:
                if out.lower() in (match[2].lower(), "id"):
                    return key, out


def tag_field(writer, examples):
    for key, schema in inputs(writer).items():
        if (key not in ("tags", "labels", "categories") or not isinstance(schema, dict)
                or "prefixItems" in schema):
            continue
        variants = [("", schema)]
        for op in ("anyOf", "oneOf"):
            variants.extend((f"/{op}/{i}", rule) for i, rule in enumerate(schema.get(op, [])))
        check = generated.validator(writer["inputSchema"], exact=True)
        for suffix, rule in variants:
            items = rule.get("items") if isinstance(rule, dict) else None
            if not isinstance(items, dict) or items.get("type") != "string" or "prefixItems" in rule:
                continue
            # Resolve the branch in place. A permissive sibling cannot establish membership.
            branch = check.evolve(schema={"$ref": f"#/properties/{key}{suffix}"})
            try:
                if all(branch.is_valid(group) and arguments_for(writer, {**args, key: group}) is not None
                       for args, group in examples):
                    return key
            except Unresolvable:
                continue  # Optional grouping cannot be proved from this branch.


class Records(Probe):
    def __init__(self, tools):
        self.items = [Probe(tools) for _ in range(3)]
        self.plan = self.items[0].plan
        if not self.plan:
            return
        writer = self.plan[0][0]
        self.edge = edge_writer(tools, writer)
        self.parent = None if self.edge else parent_field(writer)
        self.labels = ["group" + secrets.token_hex(6) for _ in range(2)]
        self.tag = None if self.edge or self.parent else tag_field(
            writer, [(item.plan[0][1], self.labels_for(i)) for i, item in enumerate(self.items)])
        self.mode = ("directed" if self.edge else "parent" if self.parent else
                     "shared-labels" if self.tag else "unavailable")
        self.links = []
        self.snapshots = []
        self.lookup = None
        for tool in tools:
            required = tool["inputSchema"].get("required", [])
            if (len(required) == 1 and re.search(r"(^id$|_id$|Id$)", required[0])
                    and safe_examples(tool, True)):
                self.lookup = tool, required[0]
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
                current = live[tool["name"]]
                if any(current.get(k) != tool.get(k) for k in ("annotations", "inputSchema")):
                    raise ValueError("Record contract changed")

    def write(self, invoke, resources=None):
        for i, item in enumerate(self.items):
            _, args = item.plan[0]
            if self.tag:
                args[self.tag] = self.labels_for(i)
            if self.parent and i:
                key, out = self.parent
                args[key] = self.items[i-1].created[out]
                self.links.append(args[key])
            item.write(invoke, resources)
        if self.edge:
            tool, template, src, dst = self.edge
            for left, right in zip(self.items, self.items[1:]):
                args = mark(template, "link" + secrets.token_hex(5))
                row = next(r for r in rows(args) if src in r and dst in r)
                row[src] = left.created.get("id", left.token) if src.endswith("Id") else left.token
                row[dst] = right.created.get("id", right.token) if dst.endswith("Id") else right.token
                checked_call(tool, args, invoke)
                # The peer sees the JSON decimal spelling, not the binary float.
                self.links.append(literal(generated.schema_numbers(row)))
        self.verify_records(invoke, resources, "write")

    def verify_records(self, invoke, resources, phase):
        current = []
        for i, item in enumerate(self.items):
            if not item.present(invoke, resources):
                raise ValueError(f"Record {i+1} missing at {phase}")
            data = item.observed
            if self.lookup and "id" in item.created:
                tool, key = self.lookup
                args = {key: item.created["id"]}
                reply = checked_call(tool, args, invoke)
                data = reply.get("structuredContent", reply["content"])
                if item.token not in json.dumps(data, default=str) or not any(
                        row.get("id") == args[key] for row in rows(data)):
                    raise ValueError("Record identity mismatch")
            if self.tag:
                expected = sorted(self.labels_for(i))
                if not any(isinstance(row.get(self.tag), list)
                           and all(isinstance(label, str) for label in row[self.tag])
                           and sorted(row[self.tag]) == expected
                           and item.token in json.dumps(row, default=str) for row in rows(data)):
                    raise ValueError("Incorrect label membership")
            if self.parent:
                identity = item.created[self.parent[1]]
                if not any(identity in row.values() and
                           (not i or self.links[i-1] in row.values()) for row in rows(data)):
                    raise ValueError("Incorrect parent reference")
            if self.edge:
                _, _, src, dst = self.edge
                nodes = [row for row in rows(data) if item.token in row.values()
                         and not (src in row and dst in row)]
                if len(nodes) != 1:
                    raise ValueError("Expected one distinct record outside the edges")
                if i == 0:
                    for link in self.links:
                        if not any(all(k in row and literal(row[k]) == v for k, v in link.items())
                                   for row in rows(data)):
                            raise ValueError("Directed link missing or reversed")
                data = nodes[0]
            current.append(fingerprint([item.uri, data]))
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
