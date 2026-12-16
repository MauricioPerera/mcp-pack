"""Exercise private handoffs across empty offline homes. Synthetic data only."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

PROJECT = Path(__file__).resolve().parents[1]
PREPARE = PROJECT / ".agents/skills/procesar-datos/scripts/prepare.sh"
SECRET = 1700069


def schema(name):
    return {"type": "object", "properties": {name: {"type": "integer", "minimum": 0}},
            "required": [name], "additionalProperties": False}


def task(goal, pairs):
    return {"kind": "local", "usage": "recurring", "goal": goal, "checks": [
        {"id": "test" + str(i), "input": {"units": x}, "expected": {"boxes": y}}
        for i, (x, y) in enumerate(pairs)]}


def put(path, data):
    path.write_text(json.dumps(data), encoding="utf8")


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def private_page(names):
    # Same metadata as a Library page. Only the transport is simulated.
    return json.dumps(dict(api_tool_source="files/search", external_connectors_accessed=False,
                           warnings=[], next_cursor=None, results=[dict(surface="library", name=n) for n in names]))


def handoff(root, vault, previous, latest):
    """The sending process receives the private path. The recipient gets only a challenge."""
    private = root / "held.json"
    put(private, {"units": 25})
    command = ["sh", PROJECT / "mcp-pack", "gate", "--library", vault, "--data", private]
    denied = subprocess.run(command, cwd=root, input="ready\n", capture_output=True, text=True, timeout=30)
    assert denied.returncode == 1 and "units" not in denied.stdout and private.name not in denied.stdout
    assert json.loads(denied.stdout.splitlines()[-1])["status"] == "failed"
    with subprocess.Popen(command, cwd=root, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, text=True) as sender:
        try:
            first = json.loads(sender.stdout.readline())
            assert set(first) == {"status", "batch", "expiresIn"} and first["status"] == "sealed"
            batch = first["batch"]
            cloud = Cloud(root, "third cloud", bootstrap_learn=True,
                          indexes=(latest.name, previous.name), batch=batch)
            pending = cloud.run()
            assert len(pending["missingIndexes"]) == 2
            assert pending["lookup"]["batch"] == batch and "receipt" not in pending["lookup"]
            shutil.copy(previous, cloud.inbox)
            partial = cloud.run("unread.json", "--empty", "--input", "not-yet-created.json")
            assert partial["status"] == "needs_library" and partial["missingIndexes"] == [latest.name]
            assert "receipt" not in partial["lookup"] and not cloud.store.exists()
            shutil.copy(latest, cloud.inbox)
            initial = cloud.run()
            assert initial["expectedIndexes"] == 2 and initial["missingIndexes"] == []
            assert initial["status"] == "ready" and initial["indexes"] == 2 and initial["entries"] == 2
            assert len(initial["memory"]) == 2 and not initial["packages"]
            proof = initial["lookup"]
            assert proof["batch"] == batch and proof["id"] == pending["lookup"]["id"]
            output, errors = sender.communicate(proof["receipt"] + "\n", timeout=30)
            assert sender.returncode == 0 and not errors
            released = json.loads(output)
            assert released["status"] == "released" and released["batch"] == batch
            assert released["lookupId"] == proof["id"] and released["snapshotSha256"] == proof["snapshotSha256"]
            assert released["data"] == private.read_text()
        finally:
            if sender.poll() is None:
                sender.kill()
    replay = subprocess.run(command, cwd=root, input=proof["receipt"] + "\n", capture_output=True,
                            text=True, timeout=30)
    assert replay.returncode == 1 and "units" not in replay.stdout
    print("PASS protected handoff: withheld before full lookup, valid receipt released once, replay rejected",
          flush=True)
    return cloud, released


class Cloud:
    def __init__(self, root, name, *, bootstrap_learn=False, indexes=(), batch=None):
        # Bootstrap the repository skill from a different cwd without network access.
        session = root / name
        session.mkdir()
        self.home = session / "home"
        self.home.mkdir()
        env = dict(os.environ, TMPDIR=str(session), HOME=str(self.home))
        if bootstrap_learn:
            # Initialization must never assume an empty private library.
            for flags in (["--empty"], ["--lookup", "--empty"], ["--learn", "--empty"], ["--learn", "../invalid.json"],
                          ["--lookup", "LP1-" + "g" * 32], ["--lookup", "LP1-123"],
                          ["--lookup", "LP2-" + "0" * 32 + ".extra"], ["--lookup", "LP3-" + "a" * 32],
                          ["--lookup", "LP1-" + "f" * 32, "--empty"],
                          ["--learn", "mcp-pack-memory-" + "x" * 64 + ".json"]):
                rejected = subprocess.run(["sh", PREPARE, *flags], text=True, cwd=session,
                                          env=env, capture_output=True, timeout=10)
                assert rejected.returncode == 2 and "Usage:" in rejected.stderr
                assert list(session.iterdir()) == [self.home] and not any(self.home.iterdir())
        args = ["sh", PREPARE]
        if bootstrap_learn:
            args.extend(["--lookup"] if indexes else ["--learn"])
            if batch:
                args.append(batch)
        output = subprocess.check_output(args, text=True, cwd=session, timeout=60, env=env,
                                         input=private_page(indexes) if indexes else None)
        if bootstrap_learn:
            first = json.loads(output)
            assert first["status"] == "needs_library" and first["entries"] == 0
            if indexes:
                assert first["missingIndexes"] == sorted(set(indexes))
                assert first["lookup"]["source"] == "files/search" and first["lookup"]["status"] == "pending"
            self.cwd = Path(first["inbox"]).parent
            assert (self.cwd / "mcp-pack-inbox").is_dir()
        else:
            self.cwd = Path(output.strip())
        assert self.cwd.parent == session and self.cwd.stat().st_mode & 0o077 == 0
        assert (self.cwd / "mcp-pack").samefile(PROJECT)
        self.store = self.home / ".local/share/mcp-pack"
        self.inbox = self.cwd / "mcp-pack-inbox"
        self.env = dict(HOME=str(self.home), PATH=str(root / "minimal"), TMPDIR=str(self.cwd))
        self.flags = []
        print("PASS offline repository skill bootstrap:", name, flush=True)
        assert self.run()["status"] == "needs_library"
        assert not self.store.exists()

    def run(self, *args, fail=False, stdin=None):
        p = subprocess.run(["sh", "mcp-pack/mcp-pack", "learn", *self.flags, *args], env=self.env, cwd=self.cwd,
                           input=stdin, capture_output=True, text=True, timeout=60)
        assert p.returncode == int(fail), (args, p.stdout, p.stderr)
        result = json.loads(p.stdout)
        assert result["ok"] == (not fail), result
        return result

    def lookup(self, *paths):
        return self.run("--lookup", "-", stdin=private_page(p.name for p in paths))

    def create(self, name, expression, expected, repair=False):
        goal = json.loads((self.cwd / "task.json").read_bytes())["goal"]
        put(self.cwd / "schema.json", {"name": name, "description": goal,
                                       "inputSchema": schema("units"), "outputSchema": schema("boxes")})
        draft = self.run("task.json", "--tool", "schema.json")
        assert draft["status"] == "implement" and draft["baseline"]["failed"] > 0
        code = Path(draft["source"]) / "implementation.py"
        finish = ("task.json", "--contract-sha256", draft["contractSha256"], "--input", "real.json")
        if repair:
            code.write_text("def call(tool, args): return {'boxes': 0}\n", encoding="utf8")
            assert self.run(*finish, fail=True)["status"] == "repair"
            assert not (self.store / "pending").exists() and not (self.store / "packages").exists()
        put(self.cwd / "real.json", {"units": SECRET})
        code.write_text("def call(tool, args): return {'boxes': " + expression + "}\n", encoding="utf8")
        result = self.run(*finish)
        assert result["lookup"]["status"] == "consumed"
        # Resuming an interrupted export takes priority and cannot repeat the call.
        resumed = self.run(*finish)
        assert resumed["status"] == "needs_save" and "result" not in resumed
        assert result["contractSha256"] == draft["contractSha256"]
        assert result["status"] == "used" and result["decision"] == "create"
        assert result["result"]["structuredContent"] == {"boxes": expected}
        return result

    def transfer(self, result, vault, count):
        self.flags = []
        transfer = result["persistence"]
        for stage in ("save_objects", "save_index"):
            assert transfer["status"] == stage and len(transfer["files"]) == 1
            file, = transfer["files"]
            source = Path(file["path"])
            assert file["sha256"] == sha(source) and str(SECRET).encode() not in source.read_bytes()
            # Dropping the request and starting another client must never repeat the real invocation.
            assert self.run()["persistence"] == transfer
            target = vault / file["name"]
            assert not target.exists()
            shutil.copyfile(source, target)
            assert self.run()["status"] == "needs_save"
            copy = self.inbox / target.name
            if stage == "save_objects":
                copy.write_bytes(b"broken")
                assert self.run(fail=True)["status"] == "failed"
                copy.unlink()
            shutil.copyfile(target, copy)
            next_step = self.run()
            assert "result" not in next_step
            transfer = next_step["persistence"]
        assert next_step["status"] == "saved" and transfer["status"] == "verified"
        assert transfer["entries"] == count and self.run()["status"] == "ready"
        assert self.run("task.json", "--input", "real.json")["status"] == "needs_lookup"
        return target


def encrypted_delivery(root, vault):
    path = root / "private.json"
    put(path, {"units": SECRET})
    packet = json.loads(subprocess.check_output(
        ["sh", PROJECT / "mcp-pack", "gate", "--library", vault, "--data", path, "--seal"],
        cwd=root, timeout=30))
    assert packet["status"] == "sealed" and packet["batch"].startswith("LP2-")
    assert not any(item in packet["message"] for item in ('"units"', path.name))
    indexes = sorted(vault.glob("mcp-pack-memory-*.json"))
    d = Cloud(root, "fourth cloud", bootstrap_learn=True,
              indexes=tuple(p.name for p in indexes), batch=packet["batch"])
    args = ("task.json", "--reuse-only", "--sealed", "encrypted.txt")
    state = d.run(*args)
    assert state["status"] == "needs_library" and state["lookup"]["batch"] == packet["batch"]
    for index in indexes:
        shutil.copy(index, d.inbox)
    ready = d.run()
    assert ready["status"] == "ready" and "receipt" not in ready["lookup"]
    assert d.run("task.json", "--input", "private.json", fail=True)["status"] == "failed"
    # Even an encrypted file is unnecessary until a unique behavior matches.
    put(d.cwd / "task.json", task("Which calculation?", [(6, 1), (12, 2), (18, 3)]))
    req = d.run(*args)
    assert req["status"] == "needs_objects"
    for name in req["objects"]:
        shutil.copy(vault / name, d.inbox)
    assert d.run(*args)["status"] == "ambiguous"
    put(d.cwd / "task.json", task("Count complete sets of six.", [(8, 1), (14, 2), (24, 4)]))
    verified = d.run("task.json", "--reuse-only")
    assert verified["status"] == "verified" and verified["origin"] == "memory"
    (d.cwd / "encrypted.txt").write_text(packet["message"])
    used = d.run(*args)
    assert used["status"] == "used" and used["result"]["structuredContent"] == {"boxes": SECRET // 6}
    assert used["lookup"]["id"] == verified["lookup"]["id"] == ready["lookup"]["id"]
    assert used["lookup"]["status"] == "consumed" and used["lookup"]["batch"] == packet["batch"]
    assert used["persistence"]["status"] == "unchanged" and used["packageSha256"] == verified["packageSha256"]
    assert used["lookup"]["envelopeSha256"] == hashlib.sha256(packet["message"].split()[-1].encode()).hexdigest()
    assert d.run(*args)["status"] == "needs_lookup"
    d.run("--lookup", "-", "--batch", packet["batch"], stdin=private_page(p.name for p in indexes))
    assert "already used" in d.run(*args, fail=True)["error"]
    assert not any(str(SECRET).encode() in f.read_bytes() for f in d.store.rglob("*") if f.is_file())
    print("PASS encrypted handoff: no plaintext fallback, verified before decryption, reusable tool, no replay",
          flush=True)


def plain_delivery(root, vault):
    """Rehydrate in a fresh HOME, then consume exactly one original file, offline."""
    indexes = sorted(vault.glob("mcp-pack-memory-*.json"))
    writer = Cloud(root, "table author")
    writer.lookup(*indexes)
    for index in indexes:
        shutil.copy(index, writer.inbox)
    spec = {"name": "aggregate", "description": "Total quantity across the table.",
            "inputSchema": {"type": "object", "properties": {
                "lines": {"type": "array", "items": schema("units")}},
                "required": ["lines"], "additionalProperties": False},
            "outputSchema": schema("total")}
    put(writer.cwd / "schema.json", spec)

    def request(rows):
        return {"kind": "local", "usage": "recurring", "goal": spec["description"], "checks": [
            {"id": "case" + str(i), "input": {"lines": [{"units": n} for n in inputs]},
             "expected": {"total": sum(inputs)}} for i, inputs in enumerate(rows)]}

    put(writer.cwd / "task.json", request([[1], [2, 1], [0, 5, 4]]))
    draft = writer.run("task.json", "--tool", "schema.json")
    assert draft["status"] == "implement"
    (Path(draft["source"]) / "implementation.py").write_text(
        "def call(tool, args): return {'total': sum(row['units'] for row in args['lines'])}\n")
    result = writer.run("task.json", "--contract-sha256", draft["contractSha256"])
    assert result["status"] == "verified" and result["decision"] == "create"
    indexes.append(writer.transfer(result, vault, 3))
    for picker in (False, True):
        variant = "CSV from picker" if picker else "native CSV without a ticket"
        reader = Cloud(root, variant, bootstrap_learn=True, indexes=tuple(p.name for p in indexes))
        assert reader.run("--file", "unread.csv")["status"] == "needs_library"
        for index in indexes:
            shutil.copy(index, reader.inbox)
        ready = reader.run()
        assert ready["entries"] == 3 and ready["indexes"] == len(indexes)
        source = reader.cwd / ("table.csv" if picker else "upload.CSV")
        args = ("--file", source.name)
        if picker:
            args += ("--ticket", ready["lookup"]["fileTicket"])
        else:
            # An unprompted native attachment must not pick an unrelated saved operation.
            source.write_bytes(b"unrelated header\n\xff\n")
            unmatched = reader.run(*args)
            assert unmatched["table"]["status"] == "no_match"
            assert unmatched["lookup"]["status"] == "ready" and "result" not in unmatched
        source.write_bytes(f"\ufeffAvailable units\r\n{SECRET}\r\n4\r\n".encode())
        matched = reader.run(*args)
        assert matched["table"]["status"] == "candidate"
        assert matched["table"]["candidates"] == [{"tool": spec["name"], "packageSha256": result["packageSha256"]}]
        put(reader.cwd / "task.json", request([[4, 7], [0, 0, 1], [25]]))
        verify = ("task.json", "--reuse-only")
        req = reader.run(*verify)
        assert req["status"] == "needs_objects" and len(req["objects"]) == 1
        shutil.copy(vault / req["objects"][0], reader.inbox)
        verified = reader.run(*verify)
        assert verified["status"] == "verified" and verified["origin"] == "memory"
        used = reader.run(*verify, *args)
        assert used["status"] == "used" and used["result"]["structuredContent"] == {"total": SECRET + 4}
        assert used["lookup"]["id"] == verified["lookup"]["id"] == ready["lookup"]["id"]
        assert used["lookup"]["inputSha256"] == sha(source) and used["lookup"]["status"] == "consumed"
        assert used["packageSha256"] == result["packageSha256"] and used["persistence"]["status"] == "unchanged"
        assert reader.run(*verify, *args)["status"] == "needs_lookup"
        assert not any(str(SECRET).encode() in f.read_bytes() for f in reader.store.rglob("*") if f.is_file())
        print(f"PASS {variant}: header match, 3 indexes, 1 object, 3 + 3 checks, original bytes, no replay",
              flush=True)


def main():
    interfaces = {line.split(":")[0].strip() for line in Path("/proc/net/dev").read_text().splitlines()[2:]}
    assert interfaces == {"lo"} and __debug__
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "minimal").mkdir()
        for name in ("sh", "dirname", "uname"):
            (root / "minimal" / name).symlink_to(shutil.which(name))
        vault = root / "private"
        vault.mkdir()
        a = Cloud(root, "first cloud", bootstrap_learn=True)
        assert a.run("unread.json", "--empty", "--input", "missing.json")["status"] == "needs_lookup"
        assert a.lookup()["status"] == "needs_library"
        a.flags = ["--empty"]
        put(a.cwd / "task.json", task("Boxes of six needed for all units.", [(7, 2), (0, 0), (12, 2)]))
        assert a.run("task.json")["status"] == "needs_tool"
        whole = a.create("capacity", "(args['units'] + 5) // 6", (SECRET + 5) // 6, repair=True)
        previous = a.transfer(whole, vault, 1)
        print("PASS learn first cloud: repair, new tool, interrupted upload, private read-back", flush=True)

        b = Cloud(root, "second cloud")
        assert b.lookup(previous)["missingIndexes"] == [previous.name]
        shutil.copy(previous, b.inbox)
        assert b.run()["entries"] == 1
        put(b.cwd / "task.json", task("Only complete groups of six.", [(13, 2), (4, 0), (12, 2)]))
        request = b.run("task.json", "--reuse-only")
        assert request["status"] == "needs_objects" and len(request["objects"]) == 1
        shutil.copy(vault / request["objects"][0], b.inbox)
        probe = b.run("task.json", "--reuse-only")
        assert probe["status"] == "no_match" and not (b.store / "drafts").exists()
        rejected = b.run("task.json", "--input", "missing.json")
        assert rejected["status"] == "needs_tool" and rejected["candidates"][0]["status"] == "different_behavior"
        full = b.create("complete_groups", "args['units'] // 6", SECRET // 6)
        latest = b.transfer(full, vault, 2)
        assert len(list(vault.iterdir())) == 4
        print("PASS learn second cloud: same interface, different behavior, cumulative index", flush=True)

        before = {p.name: sha(p) for p in vault.iterdir()}
        c, released = handoff(root, vault, previous, latest)
        put(c.cwd / "task.json", task("Count the boxes.", [(6, 1), (18, 3), (30, 5)]))
        request = c.run("task.json", "--reuse-only")
        assert request["status"] == "needs_objects" and len(request["objects"]) == 2
        for name in request["objects"]:
            shutil.copy(vault / name, c.inbox)
        assert c.run("task.json", "--reuse-only", "--input", "missing.json")["status"] == "ambiguous"
        assert not (c.store / "packages").exists()
        for first, examples, expected in [(whole, [(8, 2), (14, 3), (24, 4)], 5),
                                          (full, [(8, 1), (14, 2), (24, 4)], 4)]:
            if first is full:
                assert c.lookup(previous, latest)["lookup"]["status"] == "ready"
            put(c.cwd / "task.json", task("Boxes for this week's shipment.", examples))
            # Verify the recovered tool with synthetic inputs before supplying the new batch.
            verified = c.run("task.json", "--reuse-only")
            assert verified["status"] == "verified" and "result" not in verified
            assert verified["objectSha256"] in {sha(vault / name) for name in request["objects"]}
            if first is whole:
                assert verified["lookup"]["id"] == released["lookupId"]
                assert verified["lookup"]["batch"] == released["batch"]
            (c.cwd / "unseen.json").write_text(released["data"])
            used = c.run("task.json", "--reuse-only", "--input", "unseen.json")
            assert used["status"] == "used" and used["result"]["structuredContent"] == {"boxes": expected}
            assert verified["lookup"]["status"] == "ready" and used["lookup"]["status"] == "consumed"
            assert verified["lookup"]["id"] == used["lookup"]["id"]
            assert verified["lookup"]["snapshotSha256"] == used["lookup"]["snapshotSha256"]
            assert c.run("task.json", "--reuse-only", "--input", "unseen.json")["status"] == "needs_lookup"
            (c.cwd / "unseen.json").unlink()
            for reuse, origin in [(verified, "memory"), (used, "local")]:
                assert reuse["decision"] == "reuse" and reuse["origin"] == origin
                assert reuse["persistence"]["status"] == "unchanged"
                for field in ("contractSha256", "packageSha256", "implementationSha256"):
                    assert reuse[field] == first[field]
        assert not (c.store / "drafts").exists()
        assert before == {p.name: sha(p) for p in vault.iterdir()}
        print("PASS learn third cloud: two indexes, memory verified before real input, both tools reused, all hashes match")
        print("PASS lookup required for creation and reuse, replay blocked even with a warm cache")
        encrypted_delivery(root, vault)
        assert before == {p.name: sha(p) for p in vault.iterdir()}
        plain_delivery(root, vault)


if __name__ == "__main__":
    main()
