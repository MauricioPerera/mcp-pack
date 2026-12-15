"""Stage only a validated bundle in a fresh destination. Never import artifact code."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import sys

FILES = {"manifest.json", "README.md", "AGENTS.md", "catalog.json",
         ".gitattributes", "SHA256SUMS", "mcp"}


def stage(src, dest, source, revision):
    if set(p.name for p in dest.iterdir()) - {".git", ".github"}:
        raise ValueError("Refusing to replace existing content")
    if set(p.name for p in src.iterdir()) != FILES | {"bin", "tools", "licenses"}:
        raise ValueError("Unexpected bundle layout")
    sums = []
    files = []
    for path in sorted(src.rglob("*")):
        rel = path.relative_to(src)
        if path.is_symlink() or any(s.startswith(".") and s != ".gitattributes"
                                    for s in rel.parts):
            raise ValueError("Invalid artifact path")
        if path.is_dir():
            continue
        if not path.is_file() or path.stat().st_size >= 100 * 1024 * 1024:
            raise ValueError("Unsupported file or GitHub file limit exceeded")
        if not re.fullmatch(r"[\w./ +@()-]+", rel.as_posix()):
            raise ValueError("Invalid artifact name")
        if rel.name != "SHA256SUMS" or len(rel.parts) != 1:
            sums.append(f"{hashlib.sha256(path.read_bytes()).hexdigest()}  {rel.as_posix()}")
        files.append(rel)
    if (src / "SHA256SUMS").read_text() != "\n".join(sums) + "\n":
        raise ValueError("Bundle integrity check failed")
    if (src / ".gitattributes").read_text() != "* -text\nbin/* binary\n":
        raise ValueError("Unexpected attributes")
    info = json.loads((src / "manifest.json").read_text())
    if info["source"] != source or info["revision"] != revision or info["transport"] != "stdio":
        raise ValueError("Unexpected provenance")
    if not json.loads((src / "catalog.json").read_text()):
        raise ValueError("No tools discovered")
    for rel in files:
        target = dest / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src / rel, target)
        executable = (rel.as_posix() == "mcp" or rel.parts[0] == "tools" or
                      (rel.parts[0] == "bin" and rel.name.startswith(("client-", "server-"))))
        target.chmod(0o755 if executable else 0o644)


if __name__ == "__main__":
    stage(Path(sys.argv[1]), Path(sys.argv[2]), os.environ["SOURCE"], os.environ["REVISION"])
