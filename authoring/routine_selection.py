"""Resolve a confirmed operation from verified private memory before loading live rows."""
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


def decision(entry, name, candidate, tables, tasks, roles):
    """Freeze the verified role mapping and synthetic witnesses, never file contents."""
    if len(tables) == 1:
        method = "single"
        field, = tasks[0]["input"]
        fields = {field: routines.table_key(tables[0])}
    else:
        method = candidate["mapping"]
        fields = {key: routines.table_key(tables[i-1]) for key, i in candidate["inputs"].items()}
    binding = dict(method=method, fields=fields, versions=roles or [])
    # Normalize synthetic text fixtures so quoting and line endings do not affect the hash.
    witness = []
    for check in tasks:
        args = {}
        for field, value in check["input"].items():
            if isinstance(value, str):
                idx = candidate.get("inputs", {}).get(field, 1) - 1
                value = table_probes.text_fixture(value, tables[idx].delimiter)
                require(value is not None, "invalid synthetic table")
            args[field] = value
        witness.append([args, check["expected"]])
    pins = {k: entry[k] for k in routines.PINS}
    return dict(pins, tool=name, binding=binding, probesSha256=routines.digest(witness))


def inspect(opt, folder, bindings, entries, active, info):
    """A remembered choice is a constraint, never an excuse to skip a test."""
    tables = multi_table.read_tables(opt.file, folder, opt.store, bindings)
    shape = routines.shape(tables)
    heads = active.get(shape, {})
    explicit = opt.remember or opt.choose
    target = selected = None
    roles = opt.roles.split(",") if opt.roles else None
    metadata = info["routine"] = dict(shapeSha256=shape, status="unselected")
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
    frozen = decision(entries[package], target, candidate, tables, task["checks"], roles)
    if selected and not contract.same(frozen, selected):
        metadata["status"] = "stale"
        return dict(table, status="needs_confirmation", reason="routine_evidence_changed"), None, None
    metadata.update(probesSha256=frozen["probesSha256"], binding=frozen["binding"])
    return table, probes, frozen
