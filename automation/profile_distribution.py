"""Create a deterministic, profile-only kit from a trusted exact Git commit (no publication)."""
import argparse
import gzip
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import re
import subprocess
import tarfile
import tempfile

ROOT = Path(__file__).resolve().parents[1]
PROFILE = "no-berkeley-db-v1"
ARCHES = ("amd64", "arm64")
LEGACY = {f"runtime-{arch}.tar.gz" for arch in ARCHES}
SOURCES = "portable/sources.json"
SUMS = "portable/SHA256SUMS"
RECEIPT = "PROFILE-DISTRIBUTION.json"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def members(source):
    result = {}
    seen = set()
    for m in source.getmembers():
        name = m.name
        if (not name or name.startswith("/") or "\\" in name or ".." in PurePosixPath(name).parts
                or name in seen or not (m.isdir() or m.isfile())):
            raise ValueError(f"unsupported archive member: {name}")
        seen.add(name)
        if m.isfile():
            result[name] = m
    return result


def read(source, files, name):
    if name not in files:
        raise ValueError(f"missing tracked file: {name}")
    return source.extractfile(files[name]).read()


def checksums(raw):
    result = {}
    for line in raw.decode("utf-8").splitlines():
        digest, name = line.split("  ", 1)
        if (not re.fullmatch("[0-9a-f]{64}", digest) or name in result or not name
                or name.startswith("/") or "\\" in name or ".." in PurePosixPath(name).parts):
            raise ValueError("invalid portable checksum entry")
        result[name] = digest
    return result


def profile_archive(data):
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as runtime:
        for item in runtime:
            if not item.isfile():
                raise ValueError("unexpected runtime member")
            if item.name.startswith("python/lib/python3.12/lib-dynload/_dbm."):
                raise ValueError("Berkeley DB extension found in profile")
            content = runtime.extractfile(item).read()
            if content.startswith(b"\x7fELF") and b"Berkeley DB" in content:
                raise ValueError("known Berkeley DB marker found in profile")


def write_profile(source, output, commit):
    files = members(source)
    if RECEIPT in files:
        raise ValueError("reserved distribution receipt already present")
    sums = checksums(read(source, files, SUMS))
    portable = {name.removeprefix("portable/") for name in files if name.startswith("portable/") and name != SUMS}
    if portable != set(sums) or not LEGACY <= set(sums):
        raise ValueError("portable inventory differs from full kit manifest")
    runtime_names = {name for name in portable if name.startswith("runtime-") and name.endswith(".tar.gz")}
    if runtime_names != LEGACY | {f"runtime-no-bdb-v1-{arch}.tar.gz" for arch in ARCHES}:
        raise ValueError("unexpected runtime archive in full kit")
    for name, digest in sums.items():
        if sha(read(source, files, "portable/" + name)) != digest:
            raise ValueError(f"checksum mismatch: {name}")
    metadata = json.loads(read(source, files, SOURCES))
    if metadata.get("pythonProfile") != PROFILE:
        raise ValueError("missing explicit no-BDB profile")
    for arch in ARCHES:
        name = f"runtime-no-bdb-v1-{arch}.tar.gz"
        profile = metadata["pythonProfileArchives"][arch]
        if profile["filename"] != name or profile["sha256"] != sums.get(name):
            raise ValueError("profile archive identity mismatch")
        for executable in (f"mcp-pack-bootstrap-v1-{arch}", f"mcp-pack-{arch}"):
            if executable not in sums or not files["portable/" + executable].mode & 0o111:
                raise ValueError("profile bootstrapper or package client missing/not executable")
        profile_archive(read(source, files, "portable/" + name))
    excluded = {"portable/" + name for name in LEGACY}
    filtered = "".join(f"{digest}  {name}\n" for name, digest in sums.items() if name not in LEGACY).encode()
    receipt = {"sourceCommit": commit, "runtimeProfile": PROFILE, "excluded": sorted(excluded),
               "portableManifestSha256": sha(filtered), "historicalRestoration": "requires original matching kit",
               "scope": "profile-only runtime artifact; no legal clearance or change to historical backups"}
    def add(name, data, mode):
        item = tarfile.TarInfo(name)
        item.size, item.mode = len(data), mode
        item.uid = item.gid = item.mtime = 0
        output.addfile(item, io.BytesIO(data))
    for name in sorted(set(files) - excluded):
        add(name, filtered if name == SUMS else read(source, files, name), files[name].mode)
    add(RECEIPT, (json.dumps(receipt, sort_keys=True, indent=2) + "\n").encode(), 0o644)
    return receipt


def build(commit, destination, repo=ROOT):
    if not re.fullmatch("[0-9a-f]{40}", commit):
        raise ValueError("expected exact full Git commit")
    if destination.exists() or destination.is_symlink():
        raise ValueError("destination already exists")
    with tempfile.TemporaryDirectory() as d:
        original = Path(d) / "source.tar"
        with original.open("wb") as out:
            subprocess.run(["git", "-C", str(repo), "archive", "--format=tar", commit], stdout=out, check=True)
        candidate = Path(d) / "profile.tar.gz"
        with tarfile.open(original, "r:") as source, candidate.open("wb") as raw, gzip.GzipFile(
            fileobj=raw, filename="", mode="wb", mtime=0, compresslevel=6) as gz, tarfile.open(fileobj=gz, mode="w|") as output:
            receipt = write_profile(source, output, commit)
        with candidate.open("rb") as src, destination.open("xb") as dst:
            while chunk := src.read(1 << 20):
                dst.write(chunk)
    return receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--commit", required=True)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    receipt = build(args.commit, args.output)
    with args.output.open("rb") as f:
        receipt["archiveSha256"] = hashlib.file_digest(f, "sha256").hexdigest()
    print(json.dumps(receipt, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
