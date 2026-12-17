"""Route one batch to one trusted multi-input operation, without seeing its rows."""
import csv
from pathlib import Path
import re
import tempfile
from typing import NamedTuple

from . import attachment, autonomy, contract, memory, sealed, table_probes
from .contract import require


class Table(NamedTuple):
    name: str
    names: list
    delimiter: str


class Plan(NamedTuple):
    package: str
    tool: str
    assignment: dict
    task: dict


def slots(schema, count):
    """One table per input. Leave unrelated optional settings at their defaults."""
    props = schema.get("properties", {})
    required = schema.get("required", [])
    supported = {k for k, v in props.items() if v["type"] == "string" or
                 (v["type"] == "array" and v["items"]["type"] == "object")}
    if not set(required) <= supported:
        return []
    if len(required) == count:
        return required
    return sorted(supported) if len(supported) == count else []


def affinity(spec, field, table, cases):
    if spec["type"] == "array":
        row = spec["items"]
        try:
            fields = sealed.columns(table.names, row.get("properties", {}))
        except ValueError:
            return 0
        return 2 if set(row.get("required", ())) <= set(fields) else 0
    target = table_probes.keys(table.names)
    exact = projected = 0
    for case in cases:
        if "expected" not in case:
            continue
        sample = table_probes.text_fixture(case["input"].get(field), table.delimiter)
        if not sample:
            continue
        source, _ = sample
        if set(source) == set(target):
            exact += 1
        elif table_probes.projection(source, target):
            projected += 1
    if exact >= 2:
        return 2
    return 1 if exact + projected >= 2 else 0


def version_order(tables):
    """Only an explicit, unique numeric series with a common stem breaks a tie."""
    series, ranks = set(), {}
    for i, table in enumerate(tables):
        stem = Path(table.name).stem.casefold()
        part = re.fullmatch(r"(?:(.+?)[._ -]+)?v([0-9]+(?:[._-][0-9]+)*)", stem)
        if not part:
            return None
        series.add(part[1])
        version = tuple(int(s) for s in re.split(r"[._-]", part[2]))
        if version in ranks:
            return None
        ranks[version] = i
    if len(series) == 1:
        return [ranks[v] for v in sorted(ranks)]
    return None


def match_slots(edges, omit=None):
    """Bipartite matching by augmenting paths. Never enumerate file permutations."""
    owner = {}
    for start in edges:
        pending, parents, seen = [start], {}, set()
        for field in pending:
            for position in sorted(edges[field]):
                if position in seen or (field, position) == omit:
                    continue
                seen.add(position)
                if position not in owner:
                    owner[position] = field
                    while field != start:
                        field, position = parents[field]
                        owner[position] = field
                    break
                other = owner[position]
                parents[other] = (field, position)
                pending.append(other)
            else:
                continue
            break
        else:
            return None
    return {field: position for position, field in owner.items()}


def assign(tool, fields, tables, cases, roles=None):
    schema = tool["inputSchema"]
    edges, named = {}, False
    for field in fields:
        spec = schema["properties"][field]
        scores = [affinity(spec, field, table, cases) for table in tables]
        best = max(scores)
        if not best:
            return None, "no_match"
        edges[field] = {i for i, score in enumerate(scores) if score == best}
        explicit = {i for i, t in enumerate(tables) if sealed.words(Path(t.name).stem) == sealed.words(field)}
        if explicit:
            edges[field] &= explicit
            named = True
    if roles is not None:
        order = version_order(tables)
        if (not order or sorted(roles) != sorted(fields)
                or not all(i in edges[f] for f, i in zip(roles, order))):
            return None, "ambiguous"
        return dict(zip(roles, order)), "versions"
    assignment = match_slots(edges)
    if assignment is None:
        return None, "no_match"
    # A second matching must exclude at least one selected edge.
    if all(match_slots(edges, pair) is None for pair in assignment.items()):
        return assignment, "field_names" if named else "headers"
    order = version_order(tables)
    required = schema.get("required", [])
    if order and set(required) == set(fields) and all(i in edges[f] for f, i in zip(required, order)):
        # mcp-pack convention for version series. Never use JSON property
        # order, which may have changed when the private index was serialized.
        return dict(zip(required, order)), "versions"
    return None, "ambiguous"


def read_tables(paths, folder, store, bindings):
    return [Table(b.name, *attachment.header(p, folder, store, b)) for p, b in zip(paths, bindings)]


def suggest(paths, folder, store, entries, bindings, *, tables=None, target=None, roles=None):
    tables = tables or read_tables(paths, folder, store, bindings)
    info = dict(files=len(tables), columns=[len(t.names) for t in tables])
    for table in tables:
        require(len(set(table_probes.keys(table.names))) == len(table.names), "duplicate table headers")
    missing, candidates, plans = set(), [], []
    unresolved = False
    for package, entry in entries.items():
        eligible = [(tool, slots(tool["inputSchema"], len(tables))) for tool in entry["tools"]
                    if target is None or tool["name"] == target]
        if not any(fields for _, fields in eligible):
            continue
        doc = table_probes.document(entry, store)
        if doc is None:
            missing.add(memory.object_name(entry))
            continue
        for tool, fields in eligible:
            if not fields:
                continue
            cases = [case for case in doc["acceptance_tests"] if case["tool"] == tool["name"]]
            assignment, method = assign(tool, fields, tables, cases, roles)
            if method == "ambiguous":
                unresolved = True
            if assignment is None:
                continue
            checks = table_probes.joint_probes(tool, cases, assignment, tables)
            if not checks:
                continue
            task = dict(kind="local", usage="recurring", goal="Verify the stored multi-table operation",
                        checks=checks)
            plans.append(Plan(package, tool["name"], assignment, task))
            candidates.append(dict(packageSha256=package, tool=tool["name"], evidence="multi_table",
                                   mapping=method, inputs={f: i + 1 for f, i in assignment.items()},
                                   probes=len(checks)))
    if missing:
        return dict(info, status="needs_objects", objects=sorted(missing)), None
    if unresolved:
        return dict(info, status="ambiguous", reason="ambiguous_file_order", candidates=candidates), None
    status = "candidate" if len(plans) == 1 else "verify_candidates" if plans else "no_match"
    return dict(info, status=status, candidates=candidates), plans


def consume(paths, folder, store, proof, schema, bindings, assignment):
    require(proof["source"] == "files/search" and proof["status"] == "consumed", "lookup not consumed")
    fields = {position: field for field, position in assignment.items()}
    require(set(fields) == set(range(len(paths))) and len(fields) == len(assignment) == len(bindings),
            "incomplete table mapping")
    args, records = {}, []
    for i, (path, binding) in enumerate(zip(paths, bindings)):
        fmt, raw = attachment.payload(path, folder, store, binding=binding)
        field = fields[i]
        spec = schema["properties"][field]
        try:
            args.update(sealed.arguments(raw, fmt, {"properties": {field: spec}}))
            contract.validate_value(spec, args[field], "input")
        except (ValueError, csv.Error, RecursionError, OverflowError):
            raise ValueError("table incompatible with the verified input") from None
        records.append(dict(position=i+1, field=field, inputBytes=len(raw), inputSha256=memory.sha(raw)))
    contract.validate_value(schema, args, "batch")
    proof.update(inputs=records, inputBytes=sum(item["inputBytes"] for item in records))
    if all(b.digest for b in bindings):
        proof["attachment"] = "matched_transfer"
    return args


def reuse(opt, folder, proof, bindings, plans, entries, local, verify_files):
    """Only matching contracts get synthetic invocations. Only a unique winner sees live rows."""
    available = {item["packageSha256"]: item for item in local}
    matches, evidence = [], []
    with tempfile.TemporaryDirectory(dir=opt.store) as scratch:
        for plan in plans:
            if plan.package not in available:
                entry = entries[plan.package]
                archive = opt.store / "memory" / memory.object_name(entry)
                available[plan.package] = memory.restore(entry, archive, Path(scratch) / plan.package, verify_files)
            item = available[plan.package]
            require(item["contractSha256"] == entries[plan.package]["contractSha256"], "unexpected local contract")
            target = dict(item, tools=[t for t in item["tools"] if t["name"] == plan.tool])
            require(autonomy.assess(plan.task) is None, "invalid joint probes")
            found, attempts = autonomy.match(plan.task, [target], None)
            evidence.extend(attempts)
            if found:
                matches.extend(found)
                winner = plan
        info = dict(candidates=evidence)
        if not matches:
            return dict(info, decision="defer", status="no_match", reason="no_verified_candidate")
        if len(matches) > 1:
            return dict(info, decision="defer", status="ambiguous", reason="multiple_matches")
        info["taskSha256"] = autonomy.task_id(winner.task)
        opt.open_input = lambda schema: consume(opt.file, folder, opt.store, proof, schema, bindings,
                                                winner.assignment)
        return autonomy.finish_reuse(matches, opt, info, verify_files)
