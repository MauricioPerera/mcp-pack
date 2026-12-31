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


def profile_archive(data, guard_sha=None):
    guarded = 0
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as runtime:
        for item in runtime:
            if not item.isfile():
                raise ValueError("unexpected runtime member")
            if item.name.startswith("python/lib/python3.12/lib-dynload/_dbm."):
                raise ValueError("Berkeley DB extension found in profile")
            content = runtime.extractfile(item).read()
            if content.startswith(b"\x7fELF") and b"Berkeley DB" in content:
                raise ValueError("known Berkeley DB marker found in profile")
            if guard_sha is not None and item.name == "python/lib/python3.12/dbm/__init__.py":
                if sha(content) != guard_sha:
                    raise ValueError("v2 dbm guard SHA-256 mismatch")
                guarded += 1
    if guard_sha is not None and guarded != 1:
        raise ValueError("v2 guard missing or duplicated")


def write_profile(source, output, commit, selected=PROFILE, bootstrap="legacy"):
    if selected not in (PROFILE, "no-berkeley-db-v2"):
        raise ValueError("unknown distribution profile")
    version = selected.rsplit("-", 1)[-1]
    if bootstrap not in ("legacy", "v2-r19") or (bootstrap == "v2-r19" and version != "v2"):
        raise ValueError("bootstrap v2-r19 requires the v2 profile")
    files = members(source)
    if RECEIPT in files:
        raise ValueError("reserved distribution receipt already present")
    sums = checksums(read(source, files, SUMS))
    portable = {name.removeprefix("portable/") for name in files if name.startswith("portable/") and name != SUMS}
    if portable != set(sums) or not LEGACY <= set(sums):
        raise ValueError("portable inventory differs from full kit manifest")
    v1 = {f"runtime-no-bdb-v1-{arch}.tar.gz" for arch in ARCHES}
    v2 = {f"runtime-no-bdb-v2-{arch}.tar.gz" for arch in ARCHES}
    runtime_names = {name for name in portable if name.startswith("runtime-") and name.endswith(".tar.gz")}
    if runtime_names not in (LEGACY | v1, LEGACY | v1 | v2) or (version == "v2" and not v2 <= runtime_names):
        raise ValueError("unexpected runtime archive in full kit")
    for name, digest in sums.items():
        if sha(read(source, files, "portable/" + name)) != digest:
            raise ValueError(f"checksum mismatch: {name}")
    source_name = SOURCES if version == "v1" else "portable/sources-v2.json"
    metadata = json.loads(read(source, files, source_name))
    if metadata.get("pythonProfile") != selected:
        raise ValueError("missing explicit no-BDB profile")
    guard_sha = None
    if version == "v2":
        guard = metadata.get("guard", {})
        guard_sha = guard.get("patchedSha256")
        if (not isinstance(guard_sha, str) or not re.fullmatch("[0-9a-f]{64}", guard_sha)
                or guard.get("target") != "python/lib/python3.12/dbm/__init__.py"
                or guard.get("notice") != "licenses/python-profile-v2-NOTICE.md"
                or guard.get("notice") not in sums):
            raise ValueError("invalid v2 modification provenance")
    for arch in ARCHES:
        name = f"runtime-no-bdb-{version}-{arch}.tar.gz"
        record = metadata["pythonProfileArchives"][arch]
        if record["filename"] != name or record["sha256"] != sums.get(name):
            raise ValueError("profile archive identity mismatch")
        bootstrap_name = "mcp-pack-bootstrap-v2-r19" if bootstrap == "v2-r19" else f"mcp-pack-bootstrap-{version}"
        for executable in (f"{bootstrap_name}-{arch}", f"mcp-pack-{arch}"):
            if executable not in sums or not files["portable/" + executable].mode & 0o111:
                raise ValueError("profile bootstrapper or package client missing/not executable")
        profile_archive(read(source, files, "portable/" + name), guard_sha)
    other = "v2" if version == "v1" else "v1"
    omit_portable = LEGACY | {f"runtime-no-bdb-{other}-{arch}.tar.gz" for arch in ARCHES} | {
        f"mcp-pack-bootstrap-{other}-{arch}" for arch in ARCHES}
    if bootstrap == "v2-r19":
        omit_portable |= {f"mcp-pack-bootstrap-{v}-{arch}" for v in ("v1", "v2") for arch in ARCHES}
        omit_portable |= {f"runtime-no-bdb-v1-{arch}.tar.gz" for arch in ARCHES}
    else:
        omit_portable |= {f"mcp-pack-bootstrap-v2-r19-{arch}" for arch in ARCHES}
    if version == "v1":
        omit_portable |= {"sources-v2.json", "licenses/python-profile-v2-NOTICE.md"}
    else:
        omit_portable.add("sources.json")
        launcher = "mcp-pack-v2-r19" if bootstrap == "v2-r19" else "mcp-pack-v2"
        if not files.get(launcher) or not files[launcher].mode & 0o111:
            raise ValueError("v2 launcher missing/not executable")
    excluded = {"portable/" + name for name in omit_portable if name in sums}
    if version == "v1":
        excluded.update(name for name in ("mcp-pack-v2", "mcp-pack-v2-r19") if name in files)
    elif bootstrap == "v2-r19":
        if "mcp-pack" not in files:
            raise ValueError("distribution entry point missing")
        if "mcp-pack-v2" in files:
            excluded.add("mcp-pack-v2")
    elif "mcp-pack-v2-r19" in files:
        excluded.add("mcp-pack-v2-r19")
    filtered = "".join(f"{digest}  {name}\n" for name, digest in sums.items() if name not in omit_portable).encode()
    receipt = {"sourceCommit": commit, "runtimeProfile": selected, "excluded": sorted(excluded),
               "portableManifestSha256": sha(filtered), "historicalRestoration": "requires original matching kit",
               "scope": "profile-only runtime artifact; no legal clearance or change to historical backups"}
    if version == "v2":
        receipt["launcherSource"] = "mcp-pack-v2-r19" if bootstrap == "v2-r19" else "mcp-pack-v2"
        if bootstrap == "v2-r19":
            receipt["bootstrapVariant"] = "v2-r19"
    def add(name, data, mode):
        item = tarfile.TarInfo(name)
        item.size, item.mode = len(data), mode
        item.uid = item.gid = item.mtime = 0
        output.addfile(item, io.BytesIO(data))
    for name in sorted(set(files) - excluded):
        if name == "mcp-pack" and version == "v2":
            launcher = "mcp-pack-v2-r19" if bootstrap == "v2-r19" else "mcp-pack-v2"
            add(name, read(source, files, launcher), files[launcher].mode)
        else:
            add(name, filtered if name == SUMS else read(source, files, name), files[name].mode)
    add(RECEIPT, (json.dumps(receipt, sort_keys=True, indent=2) + "\n").encode(), 0o644)
    return receipt


def build(commit, destination, repo=ROOT, selected=PROFILE, bootstrap="legacy"):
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
            receipt = write_profile(source, output, commit, selected, bootstrap)
        with candidate.open("rb") as src, destination.open("xb") as dst:
            while chunk := src.read(1 << 20):
                dst.write(chunk)
    return receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--commit", required=True)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--profile", choices=("v1", "v2"), default="v1")
    parser.add_argument("--bootstrap", choices=("legacy", "v2-r19"), default="legacy")
    args = parser.parse_args()
    receipt = build(args.commit, args.output, selected="no-berkeley-db-" + args.profile, bootstrap=args.bootstrap)
    with args.output.open("rb") as f:
        receipt["archiveSha256"] = hashlib.file_digest(f, "sha256").hexdigest()
    print(json.dumps(receipt, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
