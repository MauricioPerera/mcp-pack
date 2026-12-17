"""Content-addressed private decisions. No table rows, paths or saved execution results."""
import json
from pathlib import Path
import tempfile

from . import contract, memory
from .contract import require

FORMAT = "mcp-pack/routine-v1"
PREFIX = "mcp-pack-routine-"
LIMIT = 256 << 10
PINS = {"packageSha256", "implementationSha256", "contractSha256", "objectSha256"}
OUTBOX = ".pending-routine"


def digest(value):
    return memory.sha(encode(value))


def encode(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode()


def is_hash(value):
    return isinstance(value, str) and bool(memory.DIGEST.fullmatch(value))


def valid_name(name):
    return (isinstance(name, str) and name.startswith(PREFIX) and name.endswith(".json")
            and is_hash(name[len(PREFIX):-5]))


def columns(table):
    columns = tuple(name.strip().casefold() for name in table.names)
    require(columns and all(columns) and len(set(columns)) == len(columns), "duplicate or empty columns")
    return columns


def table_key(table):
    return digest([table.delimiter, sorted(columns(table))])


def shape(tables):
    # Keep the delimiter and multiplicity of each table, independent of either order.
    return digest(sorted(map(table_key, tables)))


def check_record(value):
    contract.fields(value, {"format", "shapeSha256", "parents", "selection"}, set(), "routine")
    parents = value["parents"]
    require(value["format"] == FORMAT and is_hash(value["shapeSha256"])
            and isinstance(parents, list) and all(map(is_hash, parents))
            and parents == sorted(set(parents)), "invalid routine record")
    selected = value["selection"]
    if selected is None:
        require(parents, "empty revocation")
        return
    contract.fields(selected, PINS | {"tool", "probesSha256", "binding"}, set(), "selection")
    require(all(is_hash(selected[key]) for key in PINS | {"probesSha256"})
            and isinstance(selected["tool"], str) and contract.NAME.fullmatch(selected["tool"]),
            "invalid routine selection")
    binding = selected["binding"]
    contract.fields(binding, {"method", "fields", "versions"}, set(), "binding")
    fields, roles = binding["fields"], binding["versions"]
    require(binding["method"] in ("single", "headers", "field_names", "versions")
            and isinstance(fields, dict) and fields and all(is_hash(v) for v in fields.values())
            and all(f.strip() for f in fields) and (len(fields) == 1) == (binding["method"] == "single")
            and digest(sorted(fields.values())) == value["shapeSha256"], "invalid routine field binding")
    require(isinstance(roles, list) and all(isinstance(f, str) for f in roles)
            and (sorted(roles) == sorted(fields) if binding["method"] == "versions" else not roles),
            "invalid routine version roles")


def read_record(path):
    data = memory.read(path, LIMIT)
    require(path.name == PREFIX + memory.sha(data) + ".json", "routine fingerprint mismatch")
    value = contract.loads(data)
    check_record(value)
    require(data == encode(value), "non-canonical routine record")
    return value


def files(folder):
    paths = [p for p in folder.iterdir() if p.name.startswith(PREFIX) and p.name.endswith(".json")]
    require(all(valid_name(p.name) for p in paths), "invalid routine filename")
    return {p.name: p for p in paths}


def heads(paths):
    """Immutable decisions form one graph per shape. Never break concurrent ties by clock or name."""
    records = {name[len(PREFIX):-5]: read_record(path) for name, path in paths.items()}
    superseded = set()
    for value in records.values():
        for parent in value["parents"]:
            require(parent in records and records[parent]["shapeSha256"] == value["shapeSha256"],
                    "missing or unrelated routine predecessor")
            superseded.add(parent)
    active = {}
    for key, value in sorted(records.items()):
        if key not in superseded:
            active.setdefault(value["shapeSha256"], {})[key] = value["selection"]
    return active


def inventory(active):
    for key, options in sorted(active.items()):
        if len(options) != 1:
            yield dict(shapeSha256=key, status="conflict", heads=sorted(options))
        else:
            identity, choice = next(iter(options.items()))
            if choice:
                yield dict(shapeSha256=key, status="active", id=identity, tool=choice["tool"],
                           packageSha256=choice["packageSha256"])


def stage(folder, key, options, choice):
    """Publish exactly one complete retry record in the inbox for this session."""
    value = dict(format=FORMAT, shapeSha256=key, parents=sorted(options), selection=choice)
    check_record(value)
    data = encode(value)
    require(len(data) <= LIMIT, "routine record too large")
    identity = memory.sha(data)
    outbox = folder / OUTBOX
    require(not outbox.is_symlink() and not outbox.exists(), "finish pending routine first")
    with tempfile.TemporaryDirectory(dir=folder) as scratch:
        prepared = Path(scratch) / "ready"
        prepared.mkdir(mode=0o700)
        (prepared / (PREFIX + identity + ".json")).write_bytes(data)
        prepared.rename(outbox)
    return identity


def pending(folder):
    outbox = folder / OUTBOX
    require(not outbox.is_symlink(), "linked routine outbox")
    if not outbox.exists():
        return None
    paths = list(outbox.iterdir())
    require(len(paths) == 1 and valid_name(paths[0].name), "invalid pending routine")
    return paths[0], read_record(paths[0])
