"""Exercise private handoffs across empty offline homes. Synthetic data only."""
import csv
import hashlib
from itertools import permutations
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


def native_flags(reader, path, *, digest=None):
    put(reader.cwd / "attachment.json",
        dict(message_file_id="file_current_upload", file_id="file_current_upload",
             size_bytes=path.stat().st_size, workspace_sha256=digest or sha(path)))
    return "--file", path.name, "--attachment", "attachment.json"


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
        variant = "CSV from picker" if picker else "native CSV bound to the current message"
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
            unmatched = reader.run(*native_flags(reader, source))
            assert unmatched["table"]["status"] == "no_match"
            assert unmatched["lookup"]["status"] == "ready" and "result" not in unmatched
            ready = reader.lookup(*indexes)
        source.write_bytes(f"\ufeffAvailable units\r\n{SECRET}\r\n4\r\n".encode())
        if not picker:
            args = native_flags(reader, source)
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
        if not picker:
            reader.lookup(*indexes)
            choice, = matched["choices"]
            selected = reader.run(*args, "--remember", choice["id"], "--reuse-only")
            assert selected["result"] == used["result"]
            assert selected["table"]["candidates"][0]["evidence"] == "structured_table"
            structured_vault = root / "structured routine"
            structured_vault.mkdir()
            record = transfer_decision(reader, selected, structured_vault)
            ticket = reader.lookup(record, *indexes)["lookup"]["fileTicket"]
            replay = reader.run("--file", source.name, "--ticket", ticket, "--reuse-only")
            assert replay["routine"]["status"] == "applied" and replay["result"] == used["result"]
            assert replay["candidates"][0]["passed"] == 3
            print("PASS structured routine: native choice, 3 generated checks and picker reuse", flush=True)
        print(f"PASS {variant}: header match, 3 indexes, 1 object, 3 + 3 checks, original bytes, no replay",
              flush=True)


def text_delivery(root, vault):
    """A new cloud has only the original v1 schemas. Never name a tool in the request."""
    indexes = sorted(vault.glob("mcp-pack-memory-*.json"))
    writer = Cloud(root, "text author")
    writer.lookup(*indexes)
    for index in indexes:
        shutil.copy(index, writer.inbox)
    tool = {"name": "summarize", "description": "Total by batch.",
            "inputSchema": {"type": "object", "properties": {"source": {"type": "string"}},
                            "required": ["source"], "additionalProperties": False},
            "outputSchema": schema("total")}
    put(writer.cwd / "schema.json", tool)
    put(writer.cwd / "task.json", {"kind": "local", "usage": "recurring", "goal": tool["description"],
        "checks": [{"id": "row" + str(i), "input": {"source": "item,pieces\n" + rows},
                    "expected": {"total": n}} for i, (rows, n) in enumerate(
                        [("A,8\n", 8), ('"B, C",3\nD,5\n', 8), ("E,1\nF,14\n", 15)])]})
    draft = writer.run("task.json", "--tool", "schema.json")
    assert draft["status"] == "implement"
    (Path(draft["source"]) / "implementation.py").write_text(
        "import csv, io\n"
        "def call(tool, args):\n"
        "    rows = csv.DictReader(io.StringIO(args['source'], newline=''))\n"
        "    return {'total': sum(int(r['pieces']) for r in rows)}\n")
    result = writer.run("task.json", "--contract-sha256", draft["contractSha256"])
    assert result["status"] == "verified" and result["decision"] == "create"
    indexes.append(writer.transfer(result, vault, 4))
    before = {p.name: sha(p) for p in vault.iterdir()}
    reader = Cloud(root, "single text field", bootstrap_learn=True, indexes=tuple(p.name for p in indexes))
    for index in indexes:
        shutil.copy(index, reader.inbox)
    source = reader.cwd / "data.csv"
    stale = reader.home / source.name
    source.write_bytes(f'\ufeffitem,pieces\r\n"X,Y",{SECRET}\r\nZ,7\r\n'.encode())
    stale.write_bytes(source.read_bytes().replace(b"Z,7", b"Z,8"))
    flags = native_flags(reader, source)
    assert "require --attachment" in reader.run("--file", source.name, fail=True)["error"]
    need = reader.run(*flags)
    assert need["status"] == "needs_objects" and len(need["objects"]) == 1
    assert "changed since" in reader.run("--file", stale, *flags[-2:], fail=True)["error"]
    shutil.copy(vault / need["objects"][0], reader.inbox)
    table = reader.run(*flags)
    assert table["status"] == "ready" and table["table"]["status"] == "candidate"
    assert table["table"]["candidates"] == [dict(tool=tool["name"], packageSha256=result["packageSha256"],
                                                 evidence="text_table", probes=3)]
    assert not (reader.store / "packages").exists() and str(SECRET) not in json.dumps(table)
    used = reader.run(*flags, "--reuse-only")
    assert used["status"] == "used" and used["origin"] == "memory" and used["decision"] == "reuse"
    assert used["acceptance"]["passed"] == used["candidates"][0]["passed"] == 3
    assert used["packageSha256"] == result["packageSha256"] and used["persistence"]["status"] == "unchanged"
    assert used["lookup"]["id"] == need["lookup"]["id"] and used["lookup"]["status"] == "consumed"
    assert used["lookup"]["attachment"] == "matched_transfer" and used["lookup"]["inputSha256"] == sha(source)
    assert used["result"]["structuredContent"] == {"total": SECRET + 7}
    assert reader.run(*flags, "--reuse-only")["status"] == "needs_lookup"
    reader.lookup(*indexes)
    assert "SHA-256 differs" in reader.run(*native_flags(reader, source, digest=sha(stale)),
                                           "--reuse-only", fail=True)["error"]
    reader.lookup(*indexes)
    cached = reader.run(*native_flags(reader, source), "--reuse-only")
    assert cached["origin"] == "local" and cached["result"] == used["result"]
    assert not any(str(SECRET).encode() in f.read_bytes() for f in reader.store.rglob("*") if f.is_file())
    assert before == {p.name: sha(p) for p in vault.iterdir()}
    print("PASS text CSV: current upload only, one v1 object, 3 original + 3 generated probes, "
          "stdio reuse, same-name swaps and wrong digest rejected, no replay", flush=True)


def batch_delivery(root):
    """Two versioned uploads, reversed in transport and with unseen non-key columns."""
    vault = root / "batch vault"
    vault.mkdir()
    writer = Cloud(root, "batch author")
    writer.lookup()
    writer.flags = ["--empty"]
    tool = dict(name="growth", description="Compute the change in row count.",
                inputSchema=dict(type="object", properties={"end": {"type": "string"}, "start": {"type": "string"}},
                                 required=["start", "end"], additionalProperties=False),
                outputSchema=dict(type="object", properties={"delta": {"type": "integer"}},
                                  required=["delta"], additionalProperties=False))
    put(writer.cwd / "schema.json", tool)

    def sample(n):
        return "code,name\n" + "".join(f"{k},test\n" for k in range(n))

    put(writer.cwd / "task.json", dict(kind="local", usage="recurring", goal=tool["description"], checks=[
        dict(id="delta_" + str(i), input=dict(start=sample(a), end=sample(b)), expected={"delta": b-a})
        for i, (a, b) in enumerate([(1, 2), (3, 1), (2, 2)])]))
    draft = writer.run("task.json", "--tool", "schema.json")
    assert draft["status"] == "implement"
    (Path(draft["source"]) / "implementation.py").write_text(
        "import csv, io\n"
        "def count(text):\n"
        "    rows = csv.DictReader(io.StringIO(text, newline=''))\n"
        "    if 'code' not in rows.fieldnames: raise ValueError('missing key')\n"
        "    return len(list(rows))\n"
        "def call(tool, args): return {'delta': count(args['end']) - count(args['start'])}\n")
    result = writer.run("task.json", "--contract-sha256", draft["contractSha256"])
    assert result["status"] == "verified" and result["decision"] == "create"
    index = writer.transfer(result, vault, 1)
    before = {p.name: sha(p) for p in vault.iterdir()}
    reader = Cloud(root, "batch reader", bootstrap_learn=True, indexes=(index.name,))
    paths = [reader.cwd / v for v in ("batch_v10.csv", "batch_v2.csv")]
    paths[1].write_bytes(f'\ufeffcode,quantity,group\r\nX,{SECRET},"alpha,beta"\r\n'.encode())
    paths[0].write_bytes(paths[1].read_bytes() + b"Y,4,test\r\nZ,5,test\r\n")
    records = [dict(message_file_id=f"file_batch_{i}", file_id=f"file_batch_{i}",
                    file_name=p.name, size_bytes=p.stat().st_size, workspace_sha256=sha(p))
               for i, p in enumerate(paths)]
    metadata = reader.cwd / "batch.json"
    put(metadata, records)
    args = ("--file", paths[0].name, "--file", paths[1].name)
    flags = (*args, "--attachment", metadata.name)
    assert reader.run(*flags)["status"] == "needs_library"
    shutil.copy(index, reader.inbox)
    need = reader.run(*flags)
    assert need["status"] == "needs_objects" and len(need["objects"]) == 1
    shutil.copy(vault / need["objects"][0], reader.inbox)
    ready = reader.run(*flags)
    chosen, = ready["table"]["candidates"]
    assert ready["table"]["status"] == "candidate" and chosen["mapping"] == "versions"
    assert chosen["inputs"] == {"end": 1, "start": 2} and chosen["probes"] == 3
    assert not (reader.store / "packages").exists() and "result" not in ready
    used = reader.run(*flags, "--reuse-only")
    assert used["origin"] == "memory" and used["status"] == "used" and used["decision"] == "reuse"
    assert used["result"]["structuredContent"] == {"delta": 2} and used["persistence"]["status"] == "unchanged"
    assert used["lookup"]["id"] == need["lookup"]["id"] and used["lookup"]["status"] == "consumed"
    assert used["lookup"]["attachment"] == "matched_transfer"
    assert [item["inputSha256"] for item in used["lookup"]["inputs"]] == list(map(sha, paths))
    assert [item["field"] for item in used["lookup"]["inputs"]] == ["end", "start"]
    assert used["packageSha256"] == result["packageSha256"] and used["candidates"][0]["passed"] == 3
    assert reader.run(*flags, "--reuse-only")["status"] == "needs_lookup"
    reader.lookup(index)
    put(metadata, [records[0], dict(records[1], workspace_sha256="1" * 64)])
    assert "SHA-256 differs" in reader.run(*flags, "--reuse-only", fail=True)["error"]
    assert reader.run(*flags, "--reuse-only")["status"] == "needs_lookup"
    reader.lookup(index)
    put(metadata, [dict(r, file_name=f"sheet_{i}.csv") for i, r in enumerate(records)])
    blocked = reader.run(*flags, "--reuse-only")
    assert blocked["status"] == "ambiguous" and blocked["lookup"]["status"] == "ready"
    picker = reader.lookup(index)["lookup"]["fileTicket"]
    again = reader.run(*args, "--ticket", picker, "--reuse-only")
    assert again["origin"] == "local" and again["result"] == used["result"]
    assert not any(str(SECRET).encode() in f.read_bytes() for f in reader.store.rglob("*") if f.is_file())
    assert before == {p.name: sha(p) for p in vault.iterdir()}
    print("PASS multi-table batch: v10 before v2 in transport, unseen columns, 3 + 3 checks, "
          "one lookup, native and picker, wrong hash, ambiguity and replay blocked", flush=True)

    # A second trusted package has the very same input and output schemas,
    # but its implementation depends on a column absent from the new tables.
    rival = Cloud(root, "another author")
    rival.lookup()
    rival.flags = ["--empty"]
    put(rival.cwd / "schema.json", dict(tool, name="distinct", description="Change in distinct names."))
    put(rival.cwd / "task.json", dict(kind="local", usage="recurring", goal="Change in distinct names.", checks=[
        dict(id="names_" + str(i), input=dict(start=sample(a), end=sample(b)), expected={"delta": 0})
        for i, (a, b) in enumerate([(1, 2), (3, 1), (2, 2)])]))
    draft = rival.run("task.json", "--tool", "schema.json")
    (Path(draft["source"]) / "implementation.py").write_text(
        "import csv, io\n"
        "def count(text):\n"
        "    rows = csv.DictReader(io.StringIO(text, newline=''))\n"
        "    return len({r['name'] for r in rows})\n"
        "def call(tool, args): return {'delta': count(args['end']) - count(args['start'])}\n")
    candidate = rival.run("task.json", "--contract-sha256", draft["contractSha256"])
    second = rival.transfer(candidate, vault, 1)
    reader.lookup(index, second)
    shutil.copy(second, reader.inbox)
    put(metadata, records)
    need = reader.run(*flags, "--reuse-only")
    assert need["status"] == "needs_objects" and len(need["objects"]) == 1
    shutil.copy(vault / need["objects"][0], reader.inbox)
    competing = reader.run(*flags, "--reuse-only")
    assert competing["table"]["status"] == "verify_candidates"
    assert competing["packageSha256"] == result["packageSha256"] and competing["result"] == used["result"]
    assert sorted(c["status"] for c in competing["candidates"]) == ["different_behavior", "matched"]
    assert not (reader.store / "packages" / candidate["packageSha256"]).exists()
    print("PASS joint behavior: two real MCPs share the same schemas, only the verified winner used", flush=True)

    # An intentional reverse comparison must survive a new upload order.
    choice, = [c["id"] for c in competing["choices"] if c["tool"] == "growth"]
    reader.lookup(index, second)
    selection = (*flags, "--reuse-only", "--remember", choice)
    assert reader.run(*selection)["status"] == "needs_roles"
    assert reader.run(*selection, "--roles", "end,end")["status"] == "needs_confirmation"
    reverse = reader.run(*selection, "--roles", "end,start")
    assert reverse["result"]["structuredContent"] == {"delta": -2}
    record = transfer_decision(reader, reverse, vault)
    reader.lookup(index, second, record)
    put(metadata, records[::-1])
    swapped = ("--file", paths[1].name, "--file", paths[0].name, "--attachment", metadata.name, "--reuse-only")
    reused = reader.run(*swapped)
    assert reused["routine"]["status"] == "applied" and reused["routine"]["id"] == sha(record)
    assert reused["result"] == reverse["result"]
    assert [i["field"] for i in reused["lookup"]["inputs"]] == ["end", "start"]
    # Keep the approved version roles while one file permutes its columns.
    paths[1].write_bytes(f'group,code,quantity\n"alpha,beta",X,{SECRET}\n'.encode())
    records[1].update(size_bytes=paths[1].stat().st_size, workspace_sha256=sha(paths[1]))
    put(metadata, records[::-1])
    reader.lookup(index, second, record)
    moved = reader.run(*swapped)
    assert moved["routine"]["id"] == sha(record) and moved["routine"]["status"] == "applied"
    assert moved["result"] == reverse["result"]
    assert [i["inputSha256"] for i in moved["lookup"]["inputs"]] == list(map(sha, reversed(paths)))
    reader.lookup(index, second, record)
    put(metadata, [dict(r, file_name=f"sheet_{i}.csv") for i, r in enumerate(records[::-1])])
    stopped = reader.run(*swapped)
    assert stopped["status"] == "needs_confirmation" and stopped["lookup"]["status"] == "ready"
    assert "result" not in stopped
    print("PASS routine roles: explicit chronology, reversed transport, missing version labels blocked", flush=True)


def transfer_decision(cloud, result, vault):
    saved = result["persistence"]
    assert saved["status"] == "save_routine"
    record, = saved["files"]
    source = Path(record["path"])
    assert record["sha256"] == sha(source) == result["routine"]["id"]
    assert str(SECRET).encode() not in source.read_bytes()
    # Resume without the original input. An outbox file cannot verify its own save.
    assert cloud.run()["persistence"] == saved
    file = vault / record["name"]
    shutil.copyfile(source, file)
    received = cloud.inbox / file.name
    received.write_bytes(b"truncated")
    assert cloud.run(fail=True)["status"] == "failed"
    shutil.copyfile(file, received)
    verified = cloud.run()
    assert verified["status"] == "saved" and verified["persistence"]["status"] == "verified"
    assert verified["routine"]["id"] == record["sha256"] and "result" not in verified
    return file


def create_metric(root, vault, name, description, expression, answers):
    writer = Cloud(root, "author " + name)
    writer.lookup()
    writer.flags = ["--empty"]
    tool = dict(name=name, description=description, outputSchema=schema("total"),
                inputSchema=dict(type="object", properties={"csv": {"type": "string"}},
                                 required=["csv"], additionalProperties=False))
    put(writer.cwd / "schema.json", tool)
    put(writer.cwd / "task.json", dict(kind="local", usage="recurring", goal=description, checks=[
        dict(id=f"example{i}", input={"csv": "lote,recibidas,rechazadas\n" + rows}, expected={"total": answer})
        for i, (rows, answer) in enumerate(zip(("A,12,3\n", "B,7,0\nC,11,6\n", '"D, E",2,2\n'), answers))]))
    draft = writer.run("task.json", "--tool", "schema.json")
    assert draft["status"] == "implement" and draft["baseline"]["failed"]
    (Path(draft["source"]) / "implementation.py").write_text(
        "import csv, io\n"
        "def call(tool, args):\n"
        "    rows = csv.DictReader(io.StringIO(args['csv'], newline=''))\n"
        "    return {'total': sum(" + expression + " for row in rows)}\n")
    outcome = writer.run("task.json", "--contract-sha256", draft["contractSha256"])
    assert outcome["status"] == "verified" and outcome["acceptance"]["passed"] == 3
    return writer.transfer(outcome, vault, 1), outcome


def metrics(root, vault):
    return [create_metric(root, vault, "unidades_aceptadas", "Sumar las unidades recibidas menos las rechazadas.",
                          "int(row['recibidas']) - int(row['rechazadas'])", [9, 12, 0]),
            create_metric(root, vault, "unidades_rechazadas", "Sumar solo las unidades rechazadas.",
                          "int(row['rechazadas'])", [3, 6, 2])]


def column_orders(root, vault, indexes, accepted):
    """Exercise a pre-1.13.1 decision, not one written by the new selector."""
    def digest(value):
        return hashlib.sha256((json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n").encode()).hexdigest()

    names = ["lote", "recibidas", "rechazadas"]
    samples = [([["A", "12", "3"]], 9), ([["B", "7", "0"], ["C", "11", "6"]], 12), ([["D, E", "2", "2"]], 0)]
    field = digest([",", names])
    probes = digest([[{"csv": [names, rows]}, {"total": answer}] for rows, answer in samples])
    entry, = json.loads(indexes[0].read_bytes())["packages"]
    pins = {k: entry[k] for k in ("packageSha256", "implementationSha256", "contractSha256", "objectSha256")}
    choice = dict(pins, tool="unidades_aceptadas", probesSha256=probes,
                  binding=dict(method="single", fields={"csv": field}, versions=[]))
    value = dict(format="mcp-pack/routine-v1", shapeSha256=digest([field]), parents=[], selection=choice)
    record = root / f"mcp-pack-routine-{digest(value)}.json"
    record.write_text(json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n")
    for i, order in enumerate(permutations(names)):
        reader = Cloud(root, f"column order {i}")
        reader.lookup(*indexes, record)
        for path in (*indexes, record):
            shutil.copy(path, reader.inbox)
        data = reader.cwd / "delivery.csv"
        with data.open("w", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=order)
            writer.writeheader()
            writer.writerows([dict(lote="X, Y", recibidas=30, rechazadas=6),
                              dict(lote="Z", recibidas=21, rechazadas=5)])
        flags = native_flags(reader, data)
        request = reader.run(*flags)
        assert request["objects"] == ["mcp-pack-object-" + entry["objectSha256"] + ".zip"]
        shutil.copy(vault / request["objects"][0], reader.inbox)
        preview = reader.run(*flags)
        assert preview["routine"]["status"] == "matched" and preview["lookup"]["status"] == "ready"
        used = reader.run(*flags, "--reuse-only")
        assert used["status"] == "used" and used["decision"] == "reuse" and used["origin"] == "memory"
        assert used["routine"]["status"] == "applied" and used["routine"]["id"] == sha(record)
        assert used["routine"]["probesSha256"] == probes and used["packageSha256"] == accepted["packageSha256"]
        assert used["acceptance"]["passed"] == used["candidates"][0]["passed"] == 3
        assert used["lookup"]["inputSha256"] == sha(data) and used["lookup"]["attachment"] == "matched_transfer"
        assert used["result"]["structuredContent"] == {"total": 40} and used["persistence"]["status"] == "unchanged"
        assert not (reader.inbox / ".pending-routine").exists()
    print("PASS six column orders: six fresh homes, one legacy routine, one object, 3 + 3 checks", flush=True)


def routine_delivery(root):
    vault = root / "routine vault"
    vault.mkdir()
    first, second = metrics(root, vault)
    indexes = (first[0], second[0])
    before = {f.name: sha(f) for f in vault.iterdir()}
    column_orders(root, vault, indexes, first[1])
    a = Cloud(root, "choice")
    a.lookup(*indexes)
    for index in indexes:
        shutil.copy(index, a.inbox)
    source = a.cwd / "private-name.csv"
    source.write_text(f"lote,recibidas,rechazadas\nnever-store-this,{SECRET},2\n")
    flags = (*native_flags(a, source), "--reuse-only")
    need = a.run(*flags)
    assert need["status"] == "needs_objects" and len(need["objects"]) == 2
    for name in need["objects"]:
        shutil.copy(vault / name, a.inbox)
    blocked = a.run(*flags)
    assert blocked["status"] == "ambiguous" and "result" not in blocked
    ids = {c["tool"]: c["id"] for c in blocked["choices"]}
    assert "unknown" in a.run(*flags, "--remember", "wrong", fail=True)["error"]
    selected = a.run(*flags, "--remember", ids["unidades_rechazadas"])
    assert selected["status"] == "used" and selected["result"]["structuredContent"] == {"total": 2}
    assert selected["packageSha256"] == second[1]["packageSha256"]
    record = transfer_decision(a, selected, vault)
    assert not any(x in record.read_text() for x in ("private-name", "never-store-this", "recibidas", "file_current"))
    assert a.run(*flags)["status"] == "needs_lookup"

    b = Cloud(root, "fresh routine")
    metadata = (*indexes, record)
    b.lookup(*metadata)
    for index in indexes:
        shutil.copy(index, b.inbox)
    new = b.cwd / "different.csv"
    new.write_text("rechazadas,lote,recibidas\n6,Z,30\n5,T,21\n")
    incoming = native_flags(b, new)
    run = (*incoming, "--reuse-only")
    pending = b.run(*run)
    assert pending["status"] == "needs_library" and pending["missingRoutines"] == [record.name]
    shutil.copy(record, b.inbox)
    request = b.run(*run)
    assert request["status"] == "needs_objects" and len(request["objects"]) == 1
    shutil.copy(vault / request["objects"][0], b.inbox)
    used = b.run(*run)
    assert used["routine"]["id"] == sha(record) and used["routine"]["status"] == "applied"
    assert used["decision"] == "reuse" and used["origin"] == "memory" and used["status"] == "used"
    assert used["result"]["structuredContent"] == {"total": 11}
    assert used["lookup"]["status"] == "consumed" and used["lookup"]["attachment"] == "matched_transfer"
    assert used["acceptance"]["passed"] == used["candidates"][0]["passed"] == 3
    for field in ("contractSha256", "packageSha256", "implementationSha256"):
        assert used[field] == selected[field]
    assert b.run(*run)["status"] == "needs_lookup"
    b.lookup(*metadata)
    need = b.run(*incoming, "--choices")
    assert len(need["objects"]) == 1
    shutil.copy(vault / need["objects"][0], b.inbox)
    options = b.run(*incoming, "--choices")
    assert len(options["choices"]) == 2 and options["table"]["status"] == "ambiguous"
    override = b.run(*run, "--choose", ids["unidades_aceptadas"])
    assert override["routine"]["status"] == "once" and override["result"]["structuredContent"] == {"total": 40}
    b.lookup(*metadata)
    assert b.run(*run)["result"] == used["result"]
    b.lookup(*metadata)
    replacement = b.run(*run, "--remember", ids["unidades_aceptadas"])
    revision = transfer_decision(b, replacement, vault)
    assert json.loads(revision.read_bytes())["parents"] == [sha(record)]
    b.lookup(revision, *metadata)
    assert b.run(*run)["result"] == override["result"]
    b.lookup(revision, *metadata)
    forgotten = b.run("--forget-routine", used["routine"]["shapeSha256"])
    tombstone = transfer_decision(b, forgotten, vault)
    b.lookup(record, tombstone, revision, *indexes)
    assert b.run(*run)["status"] == "ambiguous"
    assert before == {f.name: sha(f) for f in vault.iterdir() if f.name in before}
    print("PASS private routine: 2 verified MCPs, confirmed choice, cold reuse, 1 object, override, replace, forget",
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
        text_delivery(root, vault)
        batch_delivery(root)
        routine_delivery(root)


if __name__ == "__main__":
    main()
