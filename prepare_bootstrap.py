"""Build immutable, profile-specific bootstrap clients with the pinned Go toolchain."""
import hashlib
import os
import argparse
from pathlib import Path
import shutil
import tempfile

import pack

ROOT = Path(__file__).resolve().parent
KIT = ROOT / "portable"
GO_VERSION = "go1.26.4"
PROFILE = "no-berkeley-db-v1"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--profile", choices=("v1", "v2"), default="v1")
    parser.add_argument("--bootstrap", choices=("legacy", "v2-r19"), default="legacy")
    args = parser.parse_args()
    selected = args.profile
    if args.bootstrap == "v2-r19" and selected != "v2":
        parser.error("--bootstrap v2-r19 requires --profile v2")
    profile = "no-berkeley-db-" + selected
    bootstrap = "v2-r19" if args.bootstrap == "v2-r19" else selected
    base_env = dict(os.environ, GOTOOLCHAIN="local", GOFLAGS="", GOPROXY="off", GOWORK="off")
    version = pack.run("go", "version", env=base_env).split()[2]
    if version != GO_VERSION:
        raise SystemExit(f"requires {GO_VERSION}, found {version}")
    sums_path = KIT / "SHA256SUMS"
    original = sums_path.read_bytes()
    entries = {}
    for line in original.decode("utf-8").splitlines():
        digest, name = line.split("  ", 1)
        if name in entries:
            raise ValueError("duplicate checksum path")
        entries[name] = digest
    if entries != pack.checksums(KIT):
        raise ValueError("portable kit checksum mismatch before bootstrap build")
    added = []
    with tempfile.TemporaryDirectory(dir=KIT) as tmp:
        candidates = {}
        for arch in ("amd64", "arm64"):
            name = f"mcp-pack-bootstrap-{bootstrap}-{arch}"
            dest = KIT / name
            candidate = Path(tmp) / name
            env = dict(base_env, GOOS="linux", GOARCH=arch, CGO_ENABLED="0",
                       GOAMD64="v1", GOARM64="v8.0")
            pack.run("go", "build", "-trimpath", "-buildvcs=false", "-mod=readonly",
                     f"-ldflags=-s -w -X main.builderRuntimeProfile={profile}", "-o", candidate, ".", cwd=ROOT, env=env)
            pack.check_elf(candidate, arch)
            digest = hashlib.sha256(candidate.read_bytes()).hexdigest()
            if dest.exists() or dest.is_symlink():
                if dest.is_symlink() or not dest.is_file() or entries.get(name) != digest:
                    raise ValueError(f"versioned bootstrapper changed: {name}")
            else:
                candidates[name] = candidate
                added.append(f"{digest}  {name}\n")
        for name, candidate in candidates.items():
            dest = KIT / name
            with candidate.open("rb") as src, dest.open("xb") as out:
                shutil.copyfileobj(src, out)
            dest.chmod(0o755)
    if added:
        sums_path.write_bytes(original + (b"" if original.endswith(b"\n") else b"\n") + "".join(added).encode())
    for line in added:
        print(line.strip())


if __name__ == "__main__":
    main()
