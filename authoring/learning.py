"""One offline learning cycle. Dot transports files, or a mounted library does."""
from pathlib import Path

from . import autonomy, contract, lookup, memory, routines
from .contract import require


def snapshots(folder):
    """Read only private indexes. Library metadata never supplies filesystem paths."""
    require(folder.is_dir() and not folder.is_symlink(), f"missing or linked directory: {folder}")
    paths = sorted(p for p in folder.iterdir() if p.name.startswith(memory.INDEX) and p.suffix == ".json")
    entries = {}
    for path in paths:
        memory.parse_index(path, entries)
    return paths, entries


def expected_indexes(folder):
    """Names reported by the private search, never paths or instructions."""
    plan = folder / "expected-indexes.txt"
    if not plan.is_symlink() and not plan.exists():
        return set()
    names = set(memory.read(plan, 1 << 20).decode("utf-8").splitlines())
    require(names and all(map(lookup.valid_name, names)), "invalid expected index name")
    return names


def describe(path):
    return {"name": path.name, "path": str(path), "bytes": path.stat().st_size,
            "sha256": memory.file_sha(path)}


def read_back(folder, original, limit):
    """Do not confuse a local export with an independently retrieved file."""
    received = folder / original.name
    require(not received.is_symlink(), f"linked library file: {received.name}")
    if not received.exists():
        return False
    require(not received.samefile(original), "read back a separate copy from private storage")
    require(memory.sha(memory.read(received, limit)) == memory.file_sha(original),
            f"library read-back mismatch: {received.name}")
    return True


def enqueue(store, saved):
    """Journal only this operation's new object metadata. Never retain task inputs or results."""
    names = {Path(obj).name for obj in saved["objects"]}
    entries = {key: item for key, item in memory.index(store).items() if memory.object_name(item) in names}
    require(entries and len(names) == len(entries), "missing entries for the new memory objects")
    queue = store / "pending"
    require(not queue.is_symlink(), "linked transfer queue")
    queue.mkdir(mode=0o700, exist_ok=True)
    memory.write_index(queue, entries)


def flush(store, folder, mounted, remote):
    """Resume an interrupted transfer before processing another task. Index comes last."""
    queue = store / "pending"
    require(not queue.is_symlink(), "linked transfer queue")
    if not queue.exists():
        return None
    receipts, pending = snapshots(queue)
    if not receipts:
        return None
    require(pending, "invalid empty transfer")
    entries = dict(remote)
    local = memory.index(store)
    # Never emit a smaller snapshot if a previously loaded index disappeared.
    require(local.keys() <= remote.keys() | pending.keys(),
            "incomplete private library during transfer: retrieve the earlier indexes and retry learn")
    objects = {}
    for key, entry in pending.items():
        require(contract.same(entry, local.get(key)), "pending entry differs from local memory")
        memory.merge(entries, entry)
        name = memory.object_name(entry)
        path = store / "memory" / name
        require(memory.sha(memory.read(path, memory.MAX_OBJECT)) == entry["objectSha256"],
                f"local object fingerprint mismatch: {name}")
        objects[name] = path

    if mounted:
        require(folder.is_dir() and not folder.is_symlink(), "private directory unavailable")
        memory.commit_directory(folder, entries, objects)
    missing = [describe(path) for path in objects.values() if not read_back(folder, path, memory.MAX_OBJECT)]
    if missing:
        return {"status": "save_objects", "files": missing,
                "next": "Save these exact objects privately, retrieve them into the inbox and run learn again."}

    index = memory.write_index(store / "memory", entries)
    if not read_back(folder, index, memory.MAX_INDEX):
        return {"status": "save_index", "files": [describe(index)],
                "next": "Save this cumulative index privately, retrieve it into the inbox and run learn again."}

    for path in receipts:
        path.unlink()
    return {"status": "verified", "entries": len(entries), "index": describe(index),
            "objects": [describe(path) for path in objects.values()]}


def transfer_result(info, persistence):
    if persistence["status"] == "verified":
        return dict(info, status="saved", entries=persistence["entries"], persistence=persistence)
    return dict(info, status="needs_save", persistence=persistence)


def import_requested(folder, store, names):
    """Only import requested, content-addressed objects. Fail on a bad copy."""
    available = [folder / name for name in names if (folder / name).exists() or (folder / name).is_symlink()]
    if available:
        memory.import_files(store, available)
    return [describe(path) for path in available]


def flush_routine(info, folder):
    """Complete a private write only after a separate byte-for-byte read-back."""
    pending = routines.pending(folder)
    if not pending:
        return None
    path, value = pending
    record = describe(path)
    selection = value["selection"]
    item = info["routine"] = dict(id=record["sha256"], shapeSha256=value["shapeSha256"],
                                 status="pending", tool=selection["tool"] if selection else None)
    if not read_back(folder, path, routines.LIMIT):
        return dict(info, status="needs_save", persistence=dict(
            status="save_routine", files=[record],
            next="Save this routine privately. Retrieve an independent copy into the inbox and run learn."))
    path.unlink()
    path.parent.rmdir()
    item["status"] = "remembered" if selection else "forgotten"
    return dict(info, status="saved", persistence=dict(status="verified", routine=describe(folder / path.name)))


def persist_routine(result, folder, heads, choice):
    """Do not replay a successful invocation when a private transfer fails."""
    item = result["routine"]
    if len(heads) == 1 and contract.same(next(iter(heads.values())), choice):
        item.update(id=next(iter(heads)), status="unchanged")
        return result
    try:
        item["id"] = routines.stage(folder, item["shapeSha256"], heads, choice)
        item["status"] = "pending"
        transfer = flush_routine({}, folder)
        result["persistence"] = transfer["persistence"]
        if transfer["status"] == "saved":
            item["status"] = transfer["routine"]["status"]
        if choice is None:
            result["status"] = transfer["status"]
    except (OSError, ValueError) as exc:
        item["status"] = "failed"
        result.update(ok=False, persistence=dict(status="failed", error=str(exc),
                      next="Check the routine outbox with learn. Never repeat the live call to retry a save."))
    return result


def routine_inventory(info, folder, state):
    expected = set(state.get("routines", ()))
    paths = routines.files(folder)
    require(paths.keys() <= expected, "unexpected routine file, refresh the private lookup in a clean inbox")
    missing = expected - paths.keys()
    info["lookup"]["routineFiles"] = len(expected)
    if missing:
        info["missingRoutines"] = sorted(missing)
        return {}
    active = routines.heads(paths)
    info["routines"] = list(routines.inventory(active))
    return active


def check_routine_args(opt):
    if opt.choices:
        require(opt.file and not (opt.task or opt.reuse_only or opt.remember or opt.choose or opt.forget_routine),
                "--choices inspects attachments without selecting or executing")
    if opt.remember is not None or opt.choose is not None:
        require((opt.remember or opt.choose) and opt.file and opt.reuse_only and not opt.task,
                "--choose and --remember require a choice ID, --file and --reuse-only without a task")
    if opt.roles is not None:
        require(opt.roles and (opt.remember or opt.choose) and len(opt.file) > 1,
                "--roles requires a choice for multiple files")
    if opt.forget_routine is not None:
        require(routines.is_hash(opt.forget_routine) and not (
            opt.task or opt.file or opt.lookup or opt.library or opt.empty or opt.migrate or opt.sealed),
            "use --forget-routine SHAPE alone with a fresh private lookup")


def run(opt, verify_files, build_verified):
    """Use the same gate for access, discovery, recovery, fresh creation and read-back."""
    check_routine_args(opt)
    opt.store = opt.store.absolute()
    mounted = opt.library is not None
    folder = opt.library.absolute() if mounted else Path.cwd() / "mcp-pack-inbox"
    require(not opt.store.is_symlink() and not folder.is_symlink(), "linked library or store")
    require(not folder.resolve().is_relative_to(opt.store.resolve())
            and not opt.store.resolve().is_relative_to(folder.resolve()), "separate the library from the local store")
    require(opt.task is not None or not (opt.input or opt.tool or opt.contract_sha256
                                         or (opt.reuse_only and not opt.file)),
            "supply a task to run a tool")
    require(not opt.migrate or opt.task is None, "migrate backups before starting a task")
    require(not opt.lookup or not (opt.task or opt.empty or opt.migrate), "run --lookup alone before a task")
    require(opt.batch is None or opt.lookup, "--batch requires a new --lookup")
    require((opt.ticket is None and opt.attachment is None) or opt.file, "--ticket and --attachment require --file")
    if opt.file:
        multiple = len(opt.file) > 1
        require(not (multiple and opt.task), "multiple uploads use the stored contracts without a task")
        require(not (opt.sealed or mounted or opt.input or opt.empty or opt.migrate or opt.lookup or opt.tool
                     or opt.contract_sha256) and (not opt.task or opt.reuse_only),
                "--file requires private lookup and reuse only")
    if opt.sealed:
        require(opt.task and opt.reuse_only and not (mounted or opt.input or opt.empty or opt.contract_sha256
                                                    or opt.tool or opt.migrate), "LP2 requires a reuse-only task")
    if not mounted:
        folder.mkdir(mode=0o700, exist_ok=True)
        if opt.lookup:
            lookup.refresh(folder, opt.store, opt.lookup, opt.batch)
    state = None if mounted else lookup.current(folder, opt.store)
    if opt.file and state:
        from . import attachment
        attachment.check(state, opt.ticket)
    encrypted = state and state.get("batch", "").startswith("LP2-")
    if encrypted:
        require(not (opt.empty or opt.migrate or opt.input or opt.tool or opt.contract_sha256)
                and (not opt.task or opt.reuse_only), "LP2 accepts only verified reuse and sealed input")
    if opt.sealed and state:
        require(encrypted, "start a fresh LP2 lookup before using --sealed")
    paths, remote = snapshots(folder)
    names = {p.name for p in paths}
    if encrypted or opt.file:
        opt.trusted_packages = frozenset(remote)
    info = {"ok": True, "mode": "directory" if mounted else "dot", "inbox": str(folder),
            "indexes": len(paths), "entries": len(remote)}
    if not mounted:
        pending = flush_routine(info, folder)
        if pending:
            return pending
    # A fresh HOME cannot infer that an earlier snapshot is all it received.
    # Check the search results on every call, before imports, writes or task reads.
    expected = set() if mounted else expected_indexes(folder)
    if state or mounted:
        info["lookup"] = lookup.proof(state, state["indexes"] if state else names)
    if state and "batch" in state:
        info["lookup"]["batch"] = state["batch"]
    if state:
        expected.update(state["indexes"])
    active = {}
    if state and "batch" not in state:
        active = routine_inventory(info, folder, state)
    if expected:
        info.update(expectedIndexes=len(expected), missingIndexes=sorted(expected - names))
    if expected - names or info.get("missingRoutines"):
        return dict(info, status="needs_library", decision="defer",
                    next="Retrieve missingIndexes and missingRoutines by exact name into the inbox and repeat learn.")
    if paths:
        require(remote, "empty private index")
        memory.import_files(opt.store, paths)

    # An unfinished transfer takes priority even if this process no longer has the task.
    persistence = flush(opt.store, folder, mounted, remote)
    if persistence:
        return transfer_result(info, persistence)

    if opt.migrate:
        from .legacy_memory import migrate
        saved = migrate(opt.store, opt.migrate, verify_files)
        enqueue(opt.store, saved)
        persistence = flush(opt.store, folder, mounted, remote)
        return transfer_result(info, persistence)

    # A partial view could otherwise hide a competing match or create a duplicate.
    if memory.index(opt.store).keys() - remote.keys():
        return dict(info, status="needs_library", decision="defer",
                    next="Recover the missing private indexes. For older local packages, use learn --migrate.")
    needs_grant = opt.task or opt.lookup or opt.file or opt.forget_routine
    if not mounted and needs_grant and (not state or names != set(state["indexes"])):
        return dict(info, status="needs_lookup", decision="defer",
                    next="Use a clean inbox. Search the private Library and run learn --lookup - with all pages.")
    if not remote:
        # Never treat a failed search, a partial transfer or a lost mount as an empty account.
        if not opt.empty or any(p.name.startswith(memory.OBJECT) for p in folder.iterdir()):
            return dict(info, status="needs_library", decision="defer",
                        next="Retrieve all trusted private indexes. Use --migrate for old backups or --empty "
                             "only after a successful search found no indexes or backups.")

    if mounted or (state and names == set(state["indexes"])):
        info["lookup"]["status"] = "ready"
        if state and remote and "batch" not in state:
            from . import attachment
            info["lookup"]["fileTicket"] = attachment.ticket(state)

    def consume_lookup():
        # Recheck the entire private snapshot after synthetic checks, before live rows.
        checked, _ = snapshots(folder)
        require(names == {p.name for p in checked} and (mounted or expected_indexes(folder) <= names),
                "private indexes changed during verification")
        if not mounted:
            if "batch" not in state:
                paths_now = routines.files(folder)
                require(paths_now.keys() == set(state.get("routines", ()))
                        and routines.heads(paths_now) == active, "private routines changed during verification")
            lookup.claim(folder, opt.store, state)
        info["lookup"]["status"] = "consumed"

    opt.consume_lookup = consume_lookup
    if opt.forget_routine:
        require(state and "batch" not in state and opt.forget_routine in active, "no such routine")
        heads = active[opt.forget_routine]
        require(any(heads.values()), "routine already forgotten")
        consume_lookup()
        info.update(status="forgotten", decision="forget", routine={"shapeSha256": opt.forget_routine})
        return persist_routine(info, folder, heads, None)

    generated = frozen = None
    retrieved = []
    if opt.file:
        bindings = attachment.bind(opt.file, folder, opt.store, state, opt.ticket, opt.attachment)
        if multiple:
            from . import multi_table
    if opt.task is None:
        local = list(autonomy.packages(opt, verify_files))
        if opt.file:
            def inspect_header():
                require(lookup.current(folder, opt.store) == state, "renew the private lookup")
                from . import routine_selection
                return routine_selection.inspect(opt, folder, bindings, remote, active, info)

            table, probes, frozen = inspect_header()
            if table["status"] == "needs_objects":
                retrieved = import_requested(folder, opt.store, table["objects"])
                if retrieved:
                    table, probes, frozen = inspect_header()
            info["table"] = table
            if table["status"] == "needs_objects":
                return dict(info, status="needs_objects", decision="defer", objects=table["objects"],
                            next="Retrieve the exact missing contracts into the inbox and repeat the same command.")
            if opt.reuse_only:
                if not probes:
                    status = "needs_checks" if table["status"] == "candidate" else table["status"]
                    return dict(info, status=status, decision="defer")
                if not multiple:
                    target, = table["candidates"]
                    opt.trusted_packages = {target["packageSha256"]}
                    opt.table_tool = target["tool"]
                generated = probes
        if state and "batch" in state and not encrypted:
            from . import gate
            require(lookup.current(folder, opt.store) == state, "renew the protected lookup")
            info["lookup"]["receipt"] = gate.receipt(folder, info["lookup"], state["batch"])
        if generated is None:
            return dict(info, status="ready", packages=local, memory=list(memory.inventory(opt.store, local)))

    if opt.sealed:
        from . import sealed
        opt.open_input = lambda schema: sealed.consume(opt.sealed, folder, opt.store, info["lookup"], schema)
    if opt.file:
        if multiple:
            outcome = multi_table.reuse(opt, folder, info["lookup"], bindings, generated, remote, local, verify_files)
            result = dict(info, **outcome, retrieved=retrieved, persistence={"status": "unchanged"})
            return finish_file(opt, folder, active, frozen, result)
        opt.open_input = lambda schema: attachment.consume(opt.file[0], folder, opt.store, info["lookup"], schema,
                                                          binding=bindings[0])
    outcome = autonomy.run(opt, verify_files, build_verified, task=generated)
    if outcome["status"] == "needs_objects":
        available = import_requested(folder, opt.store, outcome["objects"])
        if available:
            retrieved.extend(available)
            outcome = autonomy.run(opt, verify_files, build_verified, task=generated)
        if outcome["status"] == "needs_objects":
            outcome["next"] = "Retrieve only these objects into the inbox and repeat the same learn command."

    result = dict(info, **outcome, retrieved=retrieved)
    result["persistence"] = {"status": "unchanged"}
    if outcome["status"] not in ("verified", "used"):
        return result

    if opt.file:
        return finish_file(opt, folder, active, frozen, result)

    # A verified local package with no prior snapshot can join the library too.
    if outcome["packageSha256"] not in remote:
        queued = False
        try:
            item = memory.identify(Path(result["package"]), verify_files, result["packageSha256"])
            enqueue(opt.store, memory.save(opt.store, [item]))
            queued = True
            result["persistence"] = flush(opt.store, folder, mounted, remote)
            if result["persistence"]["status"] == "verified":
                result["entries"] = result["persistence"]["entries"]
        except (OSError, ValueError) as exc:
            # A valid answer survives a storage failure. A retry must never repeat the real call.
            result["ok"] = False
            retry = [] if queued else ["--migrate", result["package"]]
            result["persistence"] = {"status": "failed", "error": str(exc), "retry": retry,
                                     "next": "Fix storage, then run learn with the retry arguments and no task."}
    return result


def finish_file(opt, folder, active, frozen, result):
    if not frozen or result["status"] != "used":
        return result
    require(result["decision"] == "reuse" and result["tool"] == frozen["tool"]
            and all(result[k] == frozen[k] for k in routines.PINS - {"objectSha256"})
            and result["lookup"]["status"] == "consumed" and not result["result"].get("isError"),
            "routine invocation did not match the verified selection")
    item = result["routine"]
    if opt.remember:
        return persist_routine(result, folder, active.get(item["shapeSha256"], {}), frozen)
    item["status"] = "once" if opt.choose else "applied"
    return result
