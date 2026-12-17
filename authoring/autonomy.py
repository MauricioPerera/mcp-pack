"""Offline task routing. Dot supplies facts, examples and (only if needed) code."""
import contextlib
import hashlib
import io
import json
from pathlib import Path
import re
import tempfile

from . import accept, contract, memory, project
from .contract import require


def add_commands(subs):
    inventory = subs.add_parser("inventory", help="Inspect trusted local MCPs without running them")
    auto = subs.add_parser("auto", help="Decide, test, build or reuse a local MCP for a task")
    gate = subs.add_parser("gate", help="Hold a batch locally until the recipient proves access to private memory")
    gate.add_argument("--library", type=Path, required=True, help="Trusted sender-side index directory")
    gate.add_argument("--data", type=Path, required=True, help="UTF-8 file held only by the sender")
    gate.add_argument("--seal", action="store_true", help="Generate one encrypted LP2 message for verified reuse")
    learn = subs.add_parser("learn", help="Discover, solve and retain verified tools across private sessions")
    learn.add_argument("task", type=Path, nargs="?", help="Task facts and synthetic checks. Omit to sync or inspect.")
    access = learn.add_mutually_exclusive_group()
    access.add_argument("--library", type=Path,
                        help="Read and write a trusted mounted directory instead of requesting transfers from Dot")
    access.add_argument("--lookup", type=Path, metavar="FILE",
                        help="Start a batch with complete Library search pages from JSON (use - for stdin)")
    learn.add_argument("--batch", metavar="REFERENCE", help="Bind an LP1 or LP2 delivery to a fresh --lookup")
    learn.add_argument("--sealed", type=Path, metavar="FILE", help="Read an LP2 message only after verified reuse")
    learn.add_argument("--file", type=Path, metavar="PATH", action="append",
                       help="Inspect or use one upload. Repeat for a batch of CSV/TSV tables.")
    selection = learn.add_mutually_exclusive_group()
    selection.add_argument("--choose", metavar="ID", help="Use a listed operation once, overriding any routine")
    selection.add_argument("--remember", metavar="ID",
                           help="Persist the user's confirmed choice only after a successful verified file call")
    selection.add_argument("--forget-routine", metavar="SHAPE", help="Revoke a routine by its shapeSha256")
    learn.add_argument("--roles", metavar="FIELD,...",
                       help="Confirmed fields in ascending version order for a versioned batch")
    learn.add_argument("--choices", action="store_true", help="Inspect all candidates without applying a routine")
    delivery = learn.add_mutually_exclusive_group()
    delivery.add_argument("--ticket", help="Require the same private lookup that opened the file picker")
    delivery.add_argument("--attachment", type=Path, metavar="FILE",
                          help="Current-message and transfer metadata, one record or an array in --file order")
    bootstrap = learn.add_mutually_exclusive_group()
    bootstrap.add_argument("--empty", action="store_true",
                           help="The private search succeeded and no earlier backups exist")
    bootstrap.add_argument("--migrate", type=Path, nargs="+", metavar="BACKUP",
                           help="Recover older contract packages into private memory before solving")
    learn.set_defaults(candidate=[])
    actions = subs.add_parser("memory", help="Move private tools between isolated clouds")
    operations = actions.add_subparsers(dest="operation", required=True)
    export = operations.add_parser("export", help="Export local packages as a compact index and individual objects")
    load = operations.add_parser("import", help="Merge trusted index files or objects without executing them")
    migrate = operations.add_parser("migrate", help="Convert earlier bundle archives or folders to private memory")
    for parser in (load, migrate):
        parser.add_argument("files", type=Path, nargs="+")
    for parser in (inventory, auto, export, load, migrate, learn):
        parser.add_argument("--store", type=Path, default=Path.home() / ".local/share/mcp-pack",
                            help="Private, trusted workspace of local drafts and verified packages")
    for parser in (inventory, auto, export):
        parser.add_argument("--candidate", type=Path, action="append", default=[],
                            help="Also consider this trusted mcp-pack contract bundle (repeatable)")
    auto.add_argument("task", type=Path, help="Task facts and synthetic checks (JSON)")
    for parser in (auto, learn):
        parser.add_argument("--reuse-only", action="store_true",
                            help="Only recover existing tools, never create a new one or substitute a direct answer")
        parser.add_argument("--tool", type=Path, help="Tool schemas proposed by Dot if creation is needed")
        parser.add_argument("--contract-sha256", help="Pin returned by the draft step")
        parser.add_argument("--input", type=Path, help="Real JSON arguments for the verified tool only")


def read(path):
    return contract.loads(contract.read_file(path).decode("utf-8"))


def sha(data):
    return hashlib.sha256(data).hexdigest()


def task_id(task):
    return sha(json.dumps(task, sort_keys=True, separators=(",", ":")).encode())


def assess(task):
    contract.fields(task, {"goal", "kind", "usage"}, {"checks"}, "task")
    contract.text(task["goal"], "goal")
    require(task["kind"] in ("local", "native", "judgment", "external"), "unknown task kind")
    require(task["usage"] in ("once", "recurring", "shared"), "unknown task usage")
    if task["kind"] == "native":
        return {"decision": "direct", "status": "decided", "reason": "existing_capability"}
    if task["kind"] == "judgment":
        return {"decision": "direct", "status": "decided", "reason": "requires_judgment"}
    if task["kind"] == "external":
        return {"decision": "defer", "status": "decided", "reason": "external_access_required"}

    checks = task.get("checks", [])
    require(isinstance(checks, list) and len(checks) <= 128, "supply at most 128 checks")
    if not checks and task["usage"] == "once":
        return {"decision": "direct", "status": "decided", "reason": "one_off"}
    positive, seen = [], []
    if checks:
        for key, check in contract.named(checks, "id", "checks").items():
            contract.fields(check, {"id", "input"}, {"expected", "expected_error"}, key)
            require(("expected" in check) != ("expected_error" in check),
                    f"{key}: specify expected or expected_error")
            require(isinstance(check["input"], dict), f"{key}: input must be an object")
            if any(contract.same(check["input"], other) for other in seen):
                return {"decision": "defer", "status": "needs_checks", "reason": "duplicate_input",
                        "next": "Use different synthetic inputs with unambiguous expected results."}
            seen.append(check["input"])
            if "expected" in check:
                require(isinstance(check["expected"], dict), f"{key}: expected must be an object")
                positive.append(check["input"])
            else:
                error = check["expected_error"]
                contract.fields(error, {"code"}, {"message"}, key)
                require(error["code"] in ("invalid_input", "tool_error"), f"{key}: unknown error")
                if error["code"] == "tool_error" or "message" in error:
                    contract.text(error.get("message"), key + ".message")
    if len(positive) < 2:
        return {"decision": "defer", "status": "needs_checks", "reason": "insufficient_examples",
                "next": "Supply at least two distinct synthetic inputs with expected JSON objects."}
    return None


def spec(task, tool):
    """Bind name-independent checks to the candidate's actual interface."""
    require(isinstance(tool, dict) and "name" in tool, "tool needs a name")
    doc = {"format": contract.FORMAT, "name": tool["name"], "version": "1.0.0",
           "purpose": task["goal"], "tools": [tool],
           "acceptance_tests": [dict(check, tool=tool["name"]) for check in task["checks"]]}
    contract.validate(doc)
    return doc


def fingerprint(folder):
    return sha(contract.read_file(folder / "SHA256SUMS"))


def packages(opt, verify_files):
    """Only explicit trusted packages and content-addressed entries from our own store."""
    roots = opt.store / "packages"
    if roots.exists():
        require(roots.is_dir() and not roots.is_symlink(), "invalid package store")
    paths = [(p, p.name) for p in sorted(roots.glob("*")) if re.fullmatch("[0-9a-f]{64}", p.name)]
    paths.extend((p, None) for p in opt.candidate)
    seen = set()
    allowed = getattr(opt, "trusted_packages", None)
    for path, pinned in paths:
        if allowed is not None and pinned not in allowed:
            continue
        item = memory.identify(path, verify_files, pinned)
        if item["packageSha256"] not in seen:
            seen.add(item["packageSha256"])
            yield item


def compatible(task, item):
    for tool in item["tools"]:
        try:
            spec(task, tool)
        except ValueError:
            continue
        return True
    return False


def match(task, items, pin):
    evidence, matches = [], []
    for item in items:
        if pin is not None and item["contractSha256"] != pin:
            continue
        root = Path(item["package"])
        accepted = None
        for tool in item["tools"]:
            attempt = {"packageSha256": item["packageSha256"], "tool": tool["name"]}
            evidence.append(attempt)
            try:
                requested = spec(task, tool)["acceptance_tests"]
            except ValueError:
                attempt["status"] = "incompatible_schema"
                continue
            if accepted is None:
                accepted = accept.run(root, item["contractSha256"], bundle=True, quiet=True)
            try:
                proof = accept.run(root, item["contractSha256"], bundle=True, checks=requested, quiet=True)
            except accept.FailedCases as exc:
                attempt.update(status="different_behavior", failed=exc.report["failed"])
                continue
            attempt.update(status="matched", passed=proof["passed"])
            matches.append((item, tool, accepted))
    return matches, evidence


def call(opt, root, digest, tool, verify_files):
    sealed = getattr(opt, "sealed", None)
    attachment = getattr(opt, "file", None)
    if opt.input is None and not (sealed or attachment):
        return {"status": "verified"}
    if opt.action == "learn":
        # The last barrier, even when reusing a warm cache or completing a draft.
        opt.consume_lookup()
    args = opt.open_input(tool["inputSchema"]) if sealed or attachment else read(opt.input)
    contract.validate_value(tool["inputSchema"], args, "real input")
    verify_files(root)
    try:
        result = accept.run(root, digest, bundle=True, invocation=(tool["name"], args), quiet=True)
    except (ValueError, OSError, TimeoutError):
        if sealed:
            raise ValueError("verified operation failed for sealed input") from None
        if attachment:
            raise ValueError("verified operation failed for the attachment") from None
        raise
    verify_files(root)
    return {"status": "used", "result": result}


def create(opt, task, draft, info, verify_files, build_verified):
    pin = opt.contract_sha256
    if not draft.exists():
        require(pin is None, "no draft for these task facts and checks with the supplied pin")
        if not opt.tool:
            return dict(info, status="needs_tool", next="Define one MCP tool in JSON and repeat with --tool FILE.")
        doc = spec(task, read(opt.tool))
        draft.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=draft.parent) as work:
            source = Path(work) / "source"
            project.scaffold(source, doc, frozen=True)
            try:
                accept.run(source, quiet=True)
            except accept.FailedCases as exc:
                baseline = exc.report
            else:
                raise ValueError("the unimplemented template unexpectedly passed")
            source.rename(draft)
        info["baseline"] = baseline
    require(not draft.is_symlink(), "invalid draft")
    doc, digest = contract.load(draft, pin)
    tool = read(opt.tool) if opt.tool else doc["tools"][0]
    require(contract.same(doc, spec(task, tool)), "task, proposed tool or frozen contract changed")
    info.update(source=str(draft), tool=tool["name"], contractSha256=digest)
    if pin is None:
        return dict(info, status="implement",
                    next="Edit implementation.py only. Repeat with --contract-sha256 and the original digest.")
    implementation = sha(contract.read_file(draft / "implementation.py"))
    try:
        verified = accept.run(draft, digest, quiet=True)
    except accept.FailedCases as exc:
        return dict(info, ok=False, status="repair", acceptance=exc.report,
                    next="Correct implementation.py only, then retry with the original digest.")
    except (ValueError, TimeoutError, BrokenPipeError) as exc:
        # Launch failures include syntax and import errors in the draft.
        contract.load(draft, pin)
        return dict(info, ok=False, status="repair", error=str(exc),
                    next="Inspect stderr and fix implementation.py without changing the contract.")
    directory = opt.store / "packages"
    directory.mkdir(parents=True, exist_ok=True)
    require(not directory.is_symlink(), "invalid package store")
    with tempfile.TemporaryDirectory(dir=directory) as temp:
        bundle = Path(temp) / "bundle"
        with contextlib.redirect_stdout(io.StringIO()):
            build_verified(draft, bundle, digest)
        require(sha(contract.read_file(bundle / "bin/implementation.py")) == implementation,
                "implementation changed during build")
        package_id = fingerprint(bundle)
        outcome = call(opt, bundle, digest, tool, verify_files)
        dest = directory / package_id
        if dest.exists():
            require(not dest.is_symlink() and fingerprint(dest) == package_id, "package collision")
            verify_files(dest)
        else:
            bundle.rename(dest)
    # learn owns the export so a storage error cannot discard a successful real call.
    if opt.action != "learn":
        info["memory"] = memory.save(opt.store, [memory.identify(dest, verify_files, package_id)])
    return dict(info, package=str(dest), packageSha256=package_id, acceptance=verified,
                implementationSha256=implementation, **outcome)


def run(opt, verify_files, build_verified, *, task=None):
    opt.store = opt.store.absolute()
    if opt.action == "memory":
        if opt.operation == "import":
            saved = memory.import_files(opt.store, opt.files)
        elif opt.operation == "migrate":
            from .legacy_memory import migrate
            saved = migrate(opt.store, opt.files, verify_files)
        else:
            saved = memory.save(opt.store, packages(opt, verify_files))
        return {"ok": True, "memory": saved}
    if opt.action == "inventory":
        local = list(packages(opt, verify_files))
        return {"ok": True, "store": str(opt.store), "packages": local,
                "memory": list(memory.inventory(opt.store, local))}
    reuse_only = getattr(opt, "reuse_only", False)
    require(not (reuse_only and opt.tool), "--reuse-only cannot create a new tool")
    if task is None:
        task = read(opt.task)
    early = assess(task)
    key = task_id(task)
    draft = opt.store / "drafts" / key
    info = {"ok": True, "taskSha256": key}
    if early:
        require(opt.contract_sha256 is None, "a pinned task cannot bypass verification")
        if reuse_only and early["decision"] == "direct":
            return dict(info, decision="defer", status="needs_checks" if task["kind"] == "local" else "no_match",
                        reason=early["reason"])
        return dict(info, **early)
    pin = opt.contract_sha256
    if pin is not None:
        require(re.fullmatch("[0-9a-f]{64}", pin), "invalid contract SHA-256")
        if draft.exists():
            contract.load(draft, pin)
    # A draft pin protects the contract. It must not hide newly learned tools
    # when a private index changes between drafting and implementation.
    if opt.action == "learn":
        require(pin is None or draft.exists(), "no frozen draft for the supplied pin")
        pin = None
    local = list(packages(opt, verify_files))
    allowed = getattr(opt, "trusted_packages", None)
    candidates = [e for e in memory.inventory(opt.store, local)
                  if (allowed is None or e["packageSha256"] in allowed)
                  and (pin is None or e["contractSha256"] == pin) and compatible(task, e)]
    missing = [entry["object"] for entry in candidates if not entry["available"]]
    if missing:
        return dict(info, decision="defer", status="needs_objects", objects=missing,
                    next="Retrieve these files from trusted private storage and use memory import.")
    # Candidates live outside the reusable cache until one wins all behavioral checks.
    with tempfile.TemporaryDirectory(dir=opt.store if candidates else None) as scratch:
        for entry in candidates:
            item = memory.restore(entry, opt.store / "memory" / entry["object"],
                                  Path(scratch) / entry["packageSha256"], verify_files)
            local.append(item)
        found = try_reuse(task, opt, local, info, pin, verify_files)
        if found:
            return found
    if reuse_only:
        return dict(info, decision="defer", status="no_match", reason="no_verified_candidate")
    if task["usage"] == "once":
        require(pin is None, "no verified tool with the requested contract")
        return dict(info, decision="direct", status="decided", reason="one_off_no_match")
    info.update(decision="create", reason=task["usage"] + "_no_match")
    return create(opt, task, draft, info, verify_files, build_verified)


def try_reuse(task, opt, local, info, pin, verify_files):
    # A generated probe belongs to one specific table interface. A second tool
    # in the same package must never inherit permission to receive the upload.
    target = getattr(opt, "table_tool", None)
    if target is not None:
        local = [dict(item, tools=[t for t in item["tools"] if t["name"] == target]) for item in local]
    matches, info["candidates"] = match(task, local, pin)
    return finish_reuse(matches, opt, info, verify_files)


def finish_reuse(matches, opt, info, verify_files):
    """Only one verified match may cross the live input boundary and enter the cache."""
    if len(matches) > 1:
        return dict(info, decision="defer", status="ambiguous", reason="multiple_matches",
                    next="Add a distinguishing synthetic check before using real data.")
    if matches:
        item, tool, accepted = matches[0]
        root = Path(item["package"])
        require(fingerprint(root) == item["packageSha256"], "package changed after acceptance")
        outcome = call(opt, root, item["contractSha256"], tool, verify_files)
        if item.get("origin") == "memory":
            require(fingerprint(root) == item["packageSha256"], "package changed during call")
            cache = opt.store / "packages"
            require(not cache.is_symlink(), "invalid package store")
            cache.mkdir(mode=0o700, parents=True, exist_ok=True)
            dest = cache / item["packageSha256"]
            if dest.exists():
                memory.identify(dest, verify_files, item["packageSha256"])
            else:
                root.rename(dest)
            root = dest
            info["objectSha256"] = item["objectSha256"]
        return dict(info, decision="reuse", origin=item.get("origin", "local"),
                    implementationSha256=item["implementationSha256"], reason="verified_examples", package=str(root),
                    packageSha256=item["packageSha256"], contractSha256=item["contractSha256"],
                    tool=tool["name"], acceptance=accepted, **outcome)
