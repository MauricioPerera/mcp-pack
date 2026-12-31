"""Portable private indexes and per-package objects. Never execute code on import."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import tempfile
import zipfile

from . import contract, project
from .contract import require

FORMAT = "mcp-pack/memory-v1"
DIGEST = re.compile("[a-f0-9]{64}")
INDEX = "mcp-pack-memory-"
OBJECT = "mcp-pack-object-"
MAX_INDEX = 16 << 20
MAX_OBJECT = 32 << 20
SHARED = {f"bin/{name}": source for arch in ("amd64", "arm64")
          for name, source in [(f"client-{arch}", f"mcp-pack-{arch}"),
                               (f"runtime-{arch}.tar.gz", f"runtime-{arch}.tar.gz")]}
STATIC = {"SHA256SUMS", "manifest.json", "catalog.json", ".gitattributes", "mcp", "AGENTS.md",
          "README.md", "bin/accept.py", "bin/capabilities.json", "bin/contract.py",
          "bin/implementation.py", "bin/server.py", "bin/sources.json"}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def file_sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def read(path, limit):
    require(not path.is_symlink() and path.is_file() and path.stat().st_size <= limit,
            f"missing, oversized or linked memory file: {path}")
    return path.read_bytes()


def allowed(name):
    return (name in STATIC or bool(re.fullmatch(r"tools/[A-Za-z0-9][A-Za-z0-9_.-]*", name))
            or (name.startswith("licenses/") and "\\" not in name and
                all(part not in ("", ".", "..") for part in name.split("/"))))


def runtime_files(meta):
    """The same set must be omitted on save and reconstructed on restore."""
    arches = meta.get("architectures") if isinstance(meta, dict) else None
    require(isinstance(arches, list) and arches
            and all(arch in ("amd64", "arm64") for arch in arches)
            and len(set(arches)) == len(arches), "invalid runtime targets")
    return {name for arch in arches
            for name in (f"bin/client-{arch}", f"bin/runtime-{arch}.tar.gz")}


def identify(root, verify_files, expected=None):
    """Read a complete package, never a draft. Validate the original bytes first."""
    require(root.is_dir() and not root.is_symlink(), f"invalid bundle directory: {root}")
    require(not any(p.is_symlink() for p in root.rglob("*")), f"unexpected bundle symlink: {root}")
    digest = sha(contract.read_file(root / "SHA256SUMS"))
    require(expected is None or digest == expected, f"stored package fingerprint changed: {root}")
    verify_files(root)
    meta = contract.loads(contract.read_file(root / "manifest.json"))
    tools = contract.loads(contract.read_file(root / "catalog.json"))
    require(isinstance(meta, dict) and meta.get("contractFormat") == contract.FORMAT and
            meta.get("adapter") == "python" and meta.get("script") == "server.py",
            f"expected an mcp-pack contract package: {root}")
    require(runtime_files(meta) == {name for name in SHARED if (root / name).is_file()},
            "shared files differ from runtime targets")
    pin = project.check_bundle(root, meta, tools, None)
    doc, _ = contract.load(root / "bin", pin)
    return {"package": str(root.resolve()), "packageSha256": digest, "contractSha256": pin,
            "implementationSha256": meta["implementationSha256"], "tools": tools, "purpose": doc["purpose"]}


def object_name(entry):
    return OBJECT + entry["objectSha256"] + ".zip"


def index_data(entries):
    data = {"format": FORMAT, "packages": [entries[k] for k in sorted(entries)]}
    return (json.dumps(data, sort_keys=True, ensure_ascii=False, separators=(",", ":")) + "\n").encode()


def merge(entries, entry):
    key = entry["packageSha256"]
    require(key not in entries or contract.same(entries[key], entry), f"conflicting memory for {key}")
    entries[key] = entry


def parse_index(path, entries):
    raw = read(path, MAX_INDEX)
    require(path.name == INDEX + sha(raw) + ".json", f"index fingerprint mismatch: {path.name}")
    value = contract.loads(raw)
    contract.fields(value, {"format", "packages"}, set(), "index")
    require(value["format"] == FORMAT and isinstance(value["packages"], list), "invalid memory index")
    for entry in value["packages"]:
        hashes = {"packageSha256", "contractSha256", "implementationSha256", "objectSha256"}
        contract.fields(entry, hashes | {"tools", "purpose"}, set(), "memory entry")
        for field in hashes:
            require(isinstance(entry[field], str) and DIGEST.fullmatch(entry[field]), f"invalid {field}")
        contract.text(entry["purpose"], "purpose")
        for key, tool in contract.named(entry["tools"], "name", "tools").items():
            contract.fields(tool, {"name", "description", "inputSchema", "outputSchema"}, set(), key)
            contract.text(tool["description"], key)
            for schema in ("inputSchema", "outputSchema"):
                contract.check_schema(tool[schema], key + "." + schema)
        merge(entries, entry)
    return raw


def index(store):
    directory = store / "memory"
    require(not directory.is_symlink(), "unexpected memory symlink")
    entries = {}
    for path in sorted(directory.glob(INDEX + "*.json")):
        parse_index(path, entries)
    return entries


def inventory(store, local):
    present = {item["packageSha256"] for item in local}
    for key, entry in index(store).items():
        if key not in present:
            name = object_name(entry)
            yield dict(entry, object=name, available=(store / "memory" / name).is_file())


def write_index(folder, entries):
    data = index_data(entries)
    require(len(data) <= MAX_INDEX, "memory index too large")
    path = folder / (INDEX + sha(data) + ".json")
    if not path.exists():
        with tempfile.NamedTemporaryFile(dir=folder, delete=False) as f:
            f.write(data)
        os.replace(f.name, path)
    require(read(path, MAX_INDEX) == data, "invalid saved index")
    return path


def commit(store, entries, objects):
    directory = store / "memory"
    require(not directory.is_symlink(), "unexpected memory symlink")
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    return commit_directory(directory, entries, objects)


def commit_directory(directory, entries, objects):
    """Write immutable objects first, then the cumulative snapshot."""
    require(directory.is_dir() and not directory.is_symlink(), "missing or linked memory directory")
    saved = []
    for name, source in sorted(objects.items()):
        dest = directory / name
        require(not dest.is_symlink(), "unexpected object symlink")
        if not dest.exists():
            with tempfile.NamedTemporaryFile(dir=directory, delete=False) as f, source.open("rb") as src:
                shutil.copyfileobj(src, f)
            os.replace(f.name, dest)
        require(OBJECT + file_sha(dest) + ".zip" == name, "saved object fingerprint mismatch")
        saved.append(str(dest))
    path = write_index(directory, entries)
    return {"index": str(path), "indexSha256": file_sha(path), "objects": saved, "entries": len(entries)}


def checksums(root, expected=None):
    """Read a single unambiguous digest per path, without following links."""
    data = read(root / "SHA256SUMS", contract.LIMIT)
    require(expected is None or sha(data) == expected, "package fingerprint mismatch")
    sums = {}
    for line in data.decode("utf-8").splitlines():
        digest, _, name = line.partition("  ")
        require(DIGEST.fullmatch(digest) and name and name not in sums, "invalid checksum manifest")
        sums[name] = digest
    return sums


def shared_file(name, digest, kit_sums):
    """Only resolve fixed kit paths, never filenames supplied by the archive."""
    source = SHARED[name]
    candidates = [source]
    if name.startswith("bin/runtime-"):
        arch = name.removeprefix("bin/runtime-").removesuffix(".tar.gz")
        require(arch in ("amd64", "arm64"), "invalid runtime architecture")
        candidates.extend(f"runtime-no-bdb-{version}-{arch}.tar.gz" for version in ("v1", "v2"))
    if name.startswith("bin/client-"):
        arch = name.removeprefix("bin/client-")
        revisions = ("143a5fb", "fbec3c8", "f26a4e1", "5e80bb2", "legacy")
        candidates.extend(f"mcp-pack-{revision}-{arch}" for revision in revisions)
    for filename in candidates:
        path = project.KIT / filename
        if (digest and kit_sums.get(filename) == digest and not path.is_symlink()
                and path.is_file() and file_sha(path) == digest):
            return path
    raise ValueError(f"kit mismatch for {name}: use the original kit revision")


def save(store, packages):
    """Keep application bytes, including all original checksums. Reuse pinned kit binaries."""
    entries = index(store)
    objects = {}
    kit_sums = checksums(project.KIT)
    with tempfile.TemporaryDirectory() as scratch:
        for item in packages:
            root = Path(item["package"])
            sums = checksums(root, item["packageSha256"])
            manifest = contract.read_file(root / "manifest.json")
            require(sha(manifest) == sums.get("manifest.json"), "package manifest changed")
            required = runtime_files(contract.loads(manifest))
            require(required == SHARED.keys() & sums.keys(), "invalid runtime checksums")
            require("SHA256SUMS" not in sums, "unexpected checksum for SHA256SUMS")
            sums["SHA256SUMS"] = item["packageSha256"]
            found = set()
            # A restored package also carries a transient origin, outside the index format.
            entry = {k: v for k, v in item.items() if k not in ("package", "origin")}
            archive = Path(scratch) / (item["packageSha256"] + ".zip")
            with zipfile.ZipFile(archive, "w") as output:
                for p in sorted(root.rglob("*")):
                    name = p.relative_to(root).as_posix()
                    if not p.is_file() or ".git" in p.relative_to(root).parts or name == ".github/workflows/bundle.yml":
                        continue
                    found.add(name)
                    if name in SHARED:
                        require(not p.is_symlink() and file_sha(p) == sums.get(name),
                                f"package checksum mismatch for {name}")
                        shared_file(name, sums[name], kit_sums)
                        continue
                    require(allowed(name) and not p.is_symlink(), f"unexpected package file: {name}")
                    require(output.fp.tell() + p.stat().st_size <= MAX_OBJECT, "memory object too large")
                    # Verify the bytes actually archived, even after a prior identify or restore.
                    data = p.read_bytes()
                    require(sha(data) == sums.get(name), f"package checksum mismatch for {name}")
                    # Fixed dates, permissions and uncompressed bytes give stable IDs on both CPUs.
                    output.writestr(zipfile.ZipInfo(name), data)
            require(found == sums.keys(), "package files differ from checksum manifest")
            require(archive.stat().st_size <= MAX_OBJECT, "memory object too large")
            entry["objectSha256"] = file_sha(archive)
            if "objectSha256" in item:
                require(entry["objectSha256"] == item["objectSha256"], "restored object fingerprint changed")
            merge(entries, entry)
            objects[object_name(entry)] = archive
        require(entries, "no verified packages found")
        return commit(store, entries, objects)


def unpack(archive, target):
    """Only small, checked regular package files may be written into the private temporary tree."""
    try:
        with zipfile.ZipFile(archive) as source:
            total = 0
            for item in source.infolist():
                total += item.file_size
                require(allowed(item.filename) and item.compress_type == zipfile.ZIP_STORED
                        and total <= MAX_OBJECT and not item.flag_bits & 1, "invalid object member")
                dest = target / item.filename
                dest.parent.mkdir(exist_ok=True, parents=True)
                with dest.open("xb") as output:
                    output.write(source.read(item))
                if item.filename == "mcp" or item.filename.startswith("tools/"):
                    dest.chmod(0o755)
    except zipfile.BadZipFile as exc:
        raise ValueError("invalid memory object") from exc


def restore(entry, archive, target, verify_files):
    require(not archive.is_symlink() and archive.is_file() and archive.stat().st_size <= MAX_OBJECT
            and file_sha(archive) == entry["objectSha256"], "object fingerprint mismatch")
    target.mkdir(mode=0o700)
    unpack(archive, target)
    sums = checksums(target, entry["packageSha256"])
    meta = contract.loads(contract.read_file(target / "manifest.json"))
    required = runtime_files(meta)
    try:
        kit_sums = checksums(project.KIT)
        require(required == SHARED.keys() & sums.keys(), "invalid runtime checksums")
        for name in sorted(required):
            shutil.copyfile(shared_file(name, sums[name], kit_sums), target / name)
            if name.startswith("bin/client-"):
                (target / name).chmod(0o755)
        item = identify(target, verify_files, entry["packageSha256"])
    except ValueError as exc:
        raise ValueError(f"corrupt package or incompatible kit: {exc}") from exc
    for field in ("contractSha256", "implementationSha256", "purpose", "tools"):
        require(contract.same(item[field], entry[field]), f"index differs from package: {field}")
    return dict(item, origin="memory", objectSha256=entry["objectSha256"])


def import_files(store, paths):
    """Accept trusted snapshots and only objects referenced by their exact digest."""
    entries = index(store)
    objects = {}
    for path in paths:
        if path.name.startswith(INDEX):
            parse_index(path, entries)
        else:
            require(path.name.startswith(OBJECT), "expected a memory index or object with its original name")
            objects[path.name] = path
    known = {object_name(entry) for entry in entries.values()}
    for name, path in objects.items():
        require(name in known, f"import the matching index before {name}")
        require(OBJECT + sha(read(path, MAX_OBJECT)) + ".zip" == name, f"object fingerprint mismatch: {name}")
    require(entries, "empty memory")
    return commit(store, entries, objects)
