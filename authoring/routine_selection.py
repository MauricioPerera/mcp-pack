"""Resolve a confirmed operation from verified private memory before loading live rows."""
from collections import Counter

from . import attachment, contract, memory, multi_table, routines, table_probes
from .contract import require


def choice_id(shape, package, name):
    # Short, opaque handles for an explicit selection. Persist only full content pins.
    return routines.digest([shape, package, name])[:20]


def choices(shape, table, entries):
    for candidate in table.get("candidates", []):
        package, name = candidate["packageSha256"], candidate["tool"]
        tool = next(t for t in entries[package]["tools"] if t["name"] == name)
        yield dict(id=choice_id(shape, package, name), tool=name, description=tool["description"],
                   packageSha256=package)


def contract_orders(doc, selected, delimiters):
    """Only positive examples can attest a previous order. Never inspect live rows."""
    for case in doc["acceptance_tests"]:
        if case["tool"] != selected["tool"] or "expected" not in case:
            continue
        for field in selected["binding"]["fields"]:
            value = case["input"].get(field)
            for delimiter in delimiters:
                if isinstance(value, list) and value and isinstance(value[0], dict):
                    yield delimiter, table_probes.keys(value[0])
                elif isinstance(value, str):
                    sample = table_probes.text_fixture(value, delimiter)
                    if sample:
                        yield delimiter, sample[0]


def saved_layouts(tables, active, entries, store):
    """Recover old ordered keys only from matching headers and pinned contracts.

    Pre-1.13.1 decisions kept just a digest of the ordered header. Do not guess
    column permutations or use an operation's name as proof of a match.
    """
    expected = Counter(routines.table_key(t) for t in tables)
    delimiters = {t.delimiter for t in tables}
    orders = {}

    def register(delimiter, names):
        normalized = routines.digest([delimiter, sorted(names)])
        if normalized in expected:
            orders[routines.digest([delimiter, names])] = normalized, names

    for table in tables:
        names = routines.columns(table)
        register(table.delimiter, names)
        register(table.delimiter, sorted(names))

    candidates = {}
    missing = {}
    documents = {}
    for shape, heads in active.items():
        for selected in heads.values():
            if not selected:
                continue
            fields = selected["binding"]["fields"]
            if len(fields) != len(tables):
                continue
            candidates.setdefault(shape, fields)
            if all(key in orders for key in fields.values()):
                continue
            entry = entries.get(selected["packageSha256"])
            if not entry:
                continue
            # The index authenticates the contract used for header discovery.
            # Still compare every selection pin before allowing any invocation.
            name = memory.object_name(entry)
            if name not in documents:
                documents[name] = table_probes.document(entry, store)
            doc = documents[name]
            if doc is None:
                missing.setdefault(shape, set()).add(name)
                continue
            for delimiter, names in contract_orders(doc, selected, delimiters):
                register(delimiter, names)

    layouts = {}
    needed = set()
    for shape, fields in candidates.items():
        actual = Counter(orders[k][0] for k in fields.values() if k in orders)
        if actual == expected:
            layouts[shape] = {f: orders[k] for f, k in fields.items()}
        elif actual <= expected:
            needed.update(missing.get(shape, ()))
    return layouts, sorted(needed)


def decision(entry, name, candidate, tables, tasks, roles, layout=None):
    """Freeze the verified role mapping and synthetic witnesses, never file contents."""
    if len(tables) == 1:
        method = "single"
        field, = tasks[0]["input"]
        inputs = {field: tables[0]}
    else:
        method = candidate["mapping"]
        inputs = {key: tables[i-1] for key, i in candidate["inputs"].items()}
    fields, orders = {}, {}
    for field, table in inputs.items():
        key = routines.table_key(table)
        order = sorted(routines.columns(table))
        if layout:
            # Reconstruct the original commitment, including its argument
            # mapping, even when the new file orders its columns differently.
            compatible = {f: names for f, (k, names) in layout.items() if k == key}
            if field in compatible:
                order = compatible[field]
            elif len(compatible) == 1:
                order, = compatible.values()
        orders[field] = order
        fields[field] = routines.digest([table.delimiter, order])
    binding = dict(method=method, fields=fields, versions=roles or [])
    # Normalize synthetic text fixtures so quoting and line endings do not affect the hash.
    witness = []
    for check in tasks:
        args = {}
        for field, value in check["input"].items():
            if isinstance(value, str):
                value = table_probes.text_fixture(value, inputs[field].delimiter)
                require(value is not None, "invalid synthetic table")
                value = table_probes.reorder(value, orders[field])
            args[field] = value
        witness.append([args, check["expected"]])
    pins = {k: entry[k] for k in routines.PINS}
    return dict(pins, tool=name, binding=binding, probesSha256=routines.digest(witness))


def inspect(opt, folder, bindings, entries, active, info):
    """A remembered choice is a constraint, never an excuse to skip a test."""
    tables = multi_table.read_tables(opt.file, folder, opt.store, bindings)
    shape = routines.shape(tables)
    explicit = opt.remember or opt.choose
    target = selected = None
    roles = opt.roles.split(",") if opt.roles else None
    metadata = info["routine"] = dict(shapeSha256=shape, status="unselected")
    layout = None
    if active and not (opt.choices or opt.choose):
        layouts, missing = saved_layouts(tables, active, entries, opt.store)
        if missing:
            return dict(status="needs_objects", objects=missing), None, None
        if len(layouts) > 1:
            metadata.update(status="conflict", heads=sorted(i for key in layouts for i in active[key]))
            return dict(status="ambiguous", reason="routine_conflict"), None, None
        if layouts:
            saved_shape, layout = next(iter(layouts.items()))
            metadata["shapeSha256"] = saved_shape
    heads = active.get(metadata["shapeSha256"], {})
    if explicit:
        found = [(k, t["name"]) for k, entry in entries.items() for t in entry["tools"]
                 if choice_id(shape, k, t["name"]) == explicit]
        require(len(found) == 1, "unknown or ambiguous choice for these tables, inspect --choices")
        package, target = found[0]
        metadata.update(status="chosen", tool=target, packageSha256=package)
    elif heads and not opt.choices:
        if len(heads) > 1:
            metadata.update(status="conflict", heads=sorted(heads))
            return dict(status="ambiguous", reason="routine_conflict"), None, None
        identity, selected = next(iter(heads.items()))
        if selected:
            package, target = selected["packageSha256"], selected["tool"]
            metadata.update(status="matched", id=identity, tool=target, packageSha256=package)
            roles = selected["binding"]["versions"] or None
            if any(entries.get(package, {}).get(k) != selected[k] for k in routines.PINS):
                metadata["status"] = "stale"
                return dict(status="needs_confirmation", reason="routine_package_changed"), None, None

    eligible = {package: entries[package]} if target else entries
    if len(tables) > 1:
        table, probes = multi_table.suggest(opt.file, folder, opt.store, eligible, bindings,
                                            tables=tables, target=target, roles=roles)
    else:
        table, probes = attachment.suggest(opt.file[0], folder, opt.store, eligible,
                                           binding=bindings[0], table=tables[0], target=target)
    if table["status"] == "needs_objects":
        return table, None, None
    info["choices"] = list(choices(shape, table, entries))
    if not target:
        return table, probes, None
    if table["status"] != "candidate":
        metadata["status"] = "stale" if selected else "unverified"
        return dict(table, status="needs_confirmation", reason="incompatible_routine"), None, None

    candidate, = table["candidates"]
    if candidate.get("mapping") == "versions" and not roles:
        metadata["status"] = "needs_roles"
        return dict(table, status="needs_roles", reason="confirm_fields_in_version_order"), None, None
    if len(tables) == 1 and not probes:
        # Structured records normally require an explicit task. A confirmed
        # selection can instead replay a lossless round trip of contract cases.
        entry = entries[package]
        doc = table_probes.document(entry, opt.store)
        if doc is None:
            return dict(status="needs_objects", objects=[memory.object_name(entry)]), None, None
        tool = next(t for t in entry["tools"] if t["name"] == target)
        field, = tool["inputSchema"]["properties"]
        cases = [c for c in doc["acceptance_tests"] if c["tool"] == target]
        checks = table_probes.joint_probes(tool, cases, {field: 0}, tables)
        if not checks:
            return dict(table, status="needs_checks", reason="insufficient_routine_examples"), None, None
        probes = dict(kind="local", usage="recurring", goal="Verify the confirmed table operation", checks=checks)
        candidate.update(evidence="structured_table", probes=len(checks))

    task = probes[0].task if len(tables) > 1 else probes
    frozen = decision(entries[package], target, candidate, tables, task["checks"], roles, layout)
    if routines.digest(sorted(frozen["binding"]["fields"].values())) != metadata["shapeSha256"]:
        metadata["status"] = "stale"
        return dict(table, status="needs_confirmation", reason="routine_binding_changed"), None, None
    if selected and not contract.same(frozen, selected):
        metadata["status"] = "stale"
        return dict(table, status="needs_confirmation", reason="routine_evidence_changed"), None, None
    metadata.update(probesSha256=frozen["probesSha256"], binding=frozen["binding"])
    return table, probes, frozen
