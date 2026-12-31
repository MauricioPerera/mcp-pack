"""Maintainers only. Rebuild the offline kit from pinned CPython archives and Go."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import shutil
import tarfile
import tempfile

import adapters
import pack


def build_profile(kit, notices, archive, arch):
    """A versioned profile is immutable once published; never rewrite a prior digest."""
    dest = kit / f"runtime-no-bdb-v1-{arch}.tar.gz"
    with tempfile.TemporaryDirectory(dir=kit) as scratch:
        candidate = Path(scratch) / dest.name
        with candidate.open("wb") as raw, gzip.GzipFile(
                filename="", fileobj=raw, mode="wb", mtime=0, compresslevel=6) as gz:
            with tarfile.open(fileobj=gz, mode="w|") as tar:
                adapters.add_runtime(tar, "python", archive, notices, arch)
        expected = hashlib.sha256(candidate.read_bytes()).hexdigest()
        if dest.exists() or dest.is_symlink():
            if (dest.is_symlink() or not dest.is_file()
                    or hashlib.sha256(dest.read_bytes()).hexdigest() != expected):
                raise ValueError(f"Profile {dest.name} changed; create a new version instead")
        else:
            with candidate.open("rb") as src, dest.open("xb") as dst:
                shutil.copyfileobj(src, dst)
    return {"filename": dest.name, "sha256": expected}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--cache", type=Path, default=Path.home() / ".cache" / "mcp-pack")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--clients-only", action="store_true")
    mode.add_argument("--lotes-only", action="store_true", help="Keep the original clients for older private tools")
    opt = parser.parse_args()
    kit = pack.ROOT / "portable"
    notices = kit / "licenses"
    notices.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(Path(pack.run("go", "env", "GOROOT")) / "LICENSE", notices / "Go-LICENSE")
    previous_sources = (json.loads((kit / "sources.json").read_text(encoding="utf-8"))
                        if opt.clients_only else None)
    sources = {}
    profile_archives = {}
    for arch in pack.MACHINES:
        if not opt.clients_only:
            pack.compile_go(pack.ROOT, "./cmd/lote", arch, kit / ("lote-" + arch))
        if opt.lotes_only:
            continue
        pack.compile_go(pack.ROOT, ".", arch, kit / ("mcp-pack-" + arch))
        if opt.clients_only:
            continue
        archive, url = adapters.runtime("python", arch, opt.cache)
        sources[arch] = {"url": url, "sha256": adapters.PY_SHA[arch]}
        profile_archives[arch] = dict(build_profile(kit, notices, archive, arch),
                                     upstream=sources[arch])
    if opt.clients_only:
        result = dict(previous_sources)
        result["go"] = pack.run("go", "version").split()[2]
    elif not opt.lotes_only:
        result = {"go": pack.run("go", "version").split()[2],
                  "python": adapters.PYTHON, "archives": sources}
        if profile_archives:
            result["pythonProfile"] = adapters.PYTHON_PROFILE
            result["pythonProfileArchives"] = profile_archives
    if not opt.lotes_only:
        pack.save(kit / "sources.json", result)
    pack.write(kit / "SHA256SUMS", "\n".join(f"{v}  {k}" for k, v in pack.checksums(kit).items()))


if __name__ == "__main__":
    main()
