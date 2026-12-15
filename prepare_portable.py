"""Maintainers only. Rebuild the offline kit from pinned CPython archives and Go."""
import argparse
import gzip
import json
from pathlib import Path
import shutil
import tarfile

import adapters
import pack


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--cache", type=Path, default=Path.home() / ".cache" / "mcp-pack")
    parser.add_argument("--clients-only", action="store_true")
    opt = parser.parse_args()
    kit = pack.ROOT / "portable"
    notices = kit / "licenses"
    notices.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(Path(pack.run("go", "env", "GOROOT")) / "LICENSE", notices / "Go-LICENSE")
    sources = {}
    for arch in pack.MACHINES:
        pack.compile_go(pack.ROOT, ".", arch, kit / ("mcp-pack-" + arch))
        if opt.clients_only:
            continue
        archive, url = adapters.runtime("python", arch, opt.cache)
        sources[arch] = {"url": url, "sha256": adapters.PY_SHA[arch]}
        dest = kit / f"runtime-{arch}.tar.gz"
        with dest.open("wb") as raw, gzip.GzipFile(
                filename="", fileobj=raw, mode="wb", mtime=0, compresslevel=6) as gz:
            with tarfile.open(fileobj=gz, mode="w|") as tar:
                adapters.add_runtime(tar, "python", archive, notices)
    if opt.clients_only:
        sources = json.loads((kit / "sources.json").read_text(encoding="utf-8"))["archives"]
    pack.save(kit / "sources.json", {"go": pack.run("go", "version").split()[2],
                                     "python": adapters.PYTHON, "archives": sources})
    pack.write(kit / "SHA256SUMS", "\n".join(f"{v}  {k}" for k, v in pack.checksums(kit).items()))


if __name__ == "__main__":
    main()
