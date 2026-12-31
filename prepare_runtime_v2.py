"""Prepare immutable v2 runtime archives from the pinned v1 members and guard patch."""
import hashlib
import json
from pathlib import Path
import shutil
import tempfile

import pack
from automation.runtime_guard import patch_archive, UPSTREAM_SHA256

ROOT = Path(__file__).resolve().parent
KIT = ROOT / "portable"
ARCHES = ("amd64", "arm64")
NOTICE = "licenses/python-profile-v2-NOTICE.md"
BASE = {"amd64": "30b9757231792505435d61f2ef33e5f70c1e0db3e72df083b5f6557d3220f2bb",
        "arm64": "16e814f1d3a113b44312861955d29d17a5c7442faaa3f98c74c8b352f10536a0"}


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def main():
    sums_path = KIT / "SHA256SUMS"
    original = sums_path.read_bytes()
    lines = original.decode("utf-8").splitlines()
    entries = dict(line.split("  ", 1)[::-1] for line in lines)
    if len(entries) != len(lines) or entries != pack.checksums(KIT):
        raise ValueError("portable input checksum mismatch")
    old_meta = json.loads((KIT / "sources.json").read_text(encoding="utf-8"))
    if old_meta.get("pythonProfile") != "no-berkeley-db-v1":
        raise ValueError("expected pinned v1 metadata")
    metadata = dict(old_meta, pythonProfile="no-berkeley-db-v2")
    archives, staged, patched = {}, {}, set()
    with tempfile.TemporaryDirectory(dir=KIT) as temp:
        temp = Path(temp)
        for arch in ARCHES:
            old = f"runtime-no-bdb-v1-{arch}.tar.gz"
            if entries.get(old) != BASE[arch]:
                raise ValueError("wrong pinned v1 archive: " + old)
            name = f"runtime-no-bdb-v2-{arch}.tar.gz"
            target = temp / name
            patched.add(patch_archive(KIT / old, target))
            staged[name] = target
            archives[arch] = {"filename": name, "sha256": sha(target),
                              "upstream": old_meta["pythonProfileArchives"][arch]["upstream"],
                              "baseArchive": {"filename": old, "sha256": BASE[arch]}}
        if len(patched) != 1:
            raise ValueError("guard differs by architecture")
        patched_sha = patched.pop()
        metadata.update(pythonProfileArchives=archives, guard={"target":"python/lib/python3.12/dbm/__init__.py",
                        "upstreamSha256":UPSTREAM_SHA256,"patchedSha256":patched_sha,"notice":NOTICE})
        meta = temp / "sources-v2.json"
        meta.write_bytes((json.dumps(metadata, ensure_ascii=False, indent=2, sort_keys=True)+"\n").encode())
        staged[meta.name] = meta
        notice = temp / "python-profile-v2-NOTICE.md"
        notice.write_bytes(("# MCP Pack Python runtime v2 modification notice\n\n"
            "CPython 3.12.13 is distributed under the Python Software Foundation terms retained with the runtime. "
            "MCP Pack modifies only lib/python3.12/dbm/__init__.py relative to the pinned no-BDB v1 runtime: "
            "reject an existing .db or .pag sibling before generic dbm.open selects an unavailable NDBM backend, "
            "and avoid reporting the marker as an absent database. The change does not migrate or inspect stored values. "
            "Direct dbm.dumb calls are outside the guard. The original PSF license and upstream notices are retained.\n\n"
            f"- Unmodified dispatcher SHA-256: {UPSTREAM_SHA256}\n- Modified dispatcher SHA-256: {patched_sha}\n"
            "- Reproduction: automation/runtime_guard.py and prepare_runtime_v2.py\n").encode())
        staged[NOTICE] = notice
        additions=[]
        for name, path in staged.items():
            digest=sha(path); dest=KIT/name
            if dest.exists() or dest.is_symlink():
                if dest.is_symlink() or not dest.is_file() or entries.get(name)!=digest:
                    raise ValueError("refusing to replace versioned artifact: " + name)
            else:
                additions.append((name,digest,path,dest))
        for name,digest,path,dest in additions:
            with path.open("rb") as src, dest.open("xb") as dst:
                shutil.copyfileobj(src,dst)
            print(digest, name)
        if additions:
            sums_path.write_bytes(original+(b"" if original.endswith(b"\n") else b"\n")+
                                  "".join(f"{digest}  {name}\n" for name,digest,_,_ in additions).encode())


if __name__ == "__main__":
    main()
