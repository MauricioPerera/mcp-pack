"""One offline learning cycle. Dot transports files, or a mounted library does."""
from pathlib import Path

from . import autonomy, memory
from .contract import require


def snapshots(folder):
    """Read only private indexes. Library metadata never supplies filesystem paths."""
    require(folder.is_dir() and not folder.is_symlink(), f"missing or linked directory: {folder}")
    paths = sorted(p for p in folder.iterdir() if p.name.startswith(memory.INDEX) and p.suffix == ".json")
    entries = {}
    for path in paths:
        memory.parse_index(path, entries)
    return paths, entries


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
    objects = {}
    for key, entry in pending.items():
        require(entry == local.get(key), "pending entry differs from local memory")
        memory.merge(entries, entry)
        name = memory.object_name(entry)
        path = store / "memory" / name
        require(memory.sha(memory.read(path, memory.MAX_OBJECT)) == entry["objectSha256"],
                f"local object fingerprint mismatch: {name}")
        objects[name] = path

    if mounted:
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


def run(opt, verify_files, build_verified):
    """Use the same gate for access, discovery, recovery, fresh creation and read-back."""
    opt.store = opt.store.absolute()
    mounted = opt.library is not None
    folder = opt.library.absolute() if mounted else Path.cwd() / "mcp-pack-inbox"
    require(not opt.store.is_symlink() and not folder.is_symlink(), "linked library or store")
    require(not folder.resolve().is_relative_to(opt.store.resolve())
            and not opt.store.resolve().is_relative_to(folder.resolve()), "separate the library from the local store")
    require(opt.task is not None or not (opt.input or opt.tool or opt.contract_sha256 or opt.reuse_only),
            "supply a task to run a tool")
    require(not opt.migrate or opt.task is None, "migrate backups before starting a task")
    if not mounted:
        folder.mkdir(mode=0o700, exist_ok=True)
    paths, remote = snapshots(folder)
    info = {"ok": True, "mode": "directory" if mounted else "dot", "inbox": str(folder),
            "indexes": len(paths), "entries": len(remote)}
    if paths:
        require(remote, "empty private index")
        memory.import_files(opt.store, paths)

    # An unfinished transfer takes priority even if this process no longer has the task.
    persistence = flush(opt.store, folder, mounted, remote)
    if persistence:
        return dict(info, status="saved" if persistence["status"] == "verified" else "needs_save",
                    persistence=persistence)

    if opt.migrate:
        from .legacy_memory import migrate
        saved = migrate(opt.store, opt.migrate, verify_files)
        enqueue(opt.store, saved)
        persistence = flush(opt.store, folder, mounted, remote)
        return dict(info, status="saved" if persistence["status"] == "verified" else "needs_save",
                    persistence=persistence)

    if not remote:
        # Never treat a failed search, a partial transfer or a lost mount as an empty account.
        if not opt.empty or memory.index(opt.store) or any(p.name.startswith(memory.OBJECT) for p in folder.iterdir()):
            return dict(info, status="needs_library", decision="defer",
                        next="Retrieve all trusted private indexes. Use --migrate for old backups or --empty "
                             "only after a successful search found no indexes or backups.")

    if opt.task is None:
        local = list(autonomy.packages(opt, verify_files))
        return dict(info, status="ready", packages=local, memory=list(memory.inventory(opt.store, local)))

    outcome = autonomy.run(opt, verify_files, build_verified)
    retrieved = []
    if outcome["status"] == "needs_objects":
        # Exact, schema-compatible objects only. Do not read unrelated ZIPs.
        available = [folder / name for name in outcome["objects"]
                     if (folder / name).exists() or (folder / name).is_symlink()]
        if available:
            memory.import_files(opt.store, available)
            retrieved = [describe(path) for path in available]
            outcome = autonomy.run(opt, verify_files, build_verified)
        if outcome["status"] == "needs_objects":
            outcome["next"] = "Retrieve only these objects into the inbox and repeat the same learn command."

    result = dict(info, **outcome, retrieved=retrieved)
    result["persistence"] = {"status": "unchanged"}
    if outcome["status"] not in ("verified", "used"):
        return result

    # Reuse never rewrites an existing private object. A previously local-only tool
    # can also join the private library after it passes the new examples.
    if outcome["packageSha256"] not in remote:
        saved = result.pop("memory", None)
        if saved is None:
            item = memory.identify(Path(result["package"]), verify_files, result["packageSha256"])
            saved = memory.save(opt.store, [item])
        enqueue(opt.store, saved)
        try:
            result["persistence"] = flush(opt.store, folder, mounted, remote)
        except (OSError, ValueError) as exc:
            # A valid answer survives a storage failure. A retry must never repeat the real call.
            result["ok"] = False
            result["persistence"] = {"status": "failed", "error": str(exc),
                                     "next": "Correct private storage and run learn without a task to retry."}
    return result
