"""Resolve public Git references without running source code or checking out blobs."""
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile


def commit(value):
    if not re.fullmatch("[0-9a-f]{40}", value):
        raise ValueError("Expected a full Git commit ID")
    return value


def git(directory, *args):
    return subprocess.check_output(["git", "-C", directory, *args], text=True).strip()


def head(source, branch):
    ref = "refs/heads/" + branch if branch else "HEAD"
    line = git(".", "ls-remote", "--exit-code", "--refs" if branch else "--symref",
               "--", source, ref)
    for row in line.splitlines():
        sha, name = row.split("\t", 1)
        if name == ref and not sha.startswith("ref:"):
            return commit(sha)
    raise ValueError("Upstream branch missing")


def relevant(source, old, new, subdir):
    if old == new:
        return False
    if not subdir:
        return True
    # Compare trees, not just the last commit. This also handles multiple pushes.
    with tempfile.TemporaryDirectory() as directory:
        git(directory, "init", "--bare", "-q")
        git(directory, "fetch", "--quiet", "--no-tags", "--depth=1", "--filter=blob:none",
            "--", source, commit(old), commit(new))
        paths = [subdir]
        for base in Path(subdir).parents:
            for shared in ("tsconfig.json", "package.json", "package-lock.json",
                           "pyproject.toml", "uv.lock", "go.work", "LICENSE*", "NOTICE*"):
                paths.append(str(base / shared))
        return bool(git(directory, "diff", "--no-renames", "--name-only", old, new, "--", *paths))


def resolve(path, source, initial, branch, subdir):
    if not path.exists():
        return "", commit(initial), True
    manifest = json.loads(path.read_text())
    if manifest["source"] != source or manifest.get("subdir", "") != subdir:
        raise ValueError("Destination belongs to a different source")
    old = commit(manifest["revision"])
    new = head(source, branch)
    return old, new, relevant(source, old, new, subdir)


if __name__ == "__main__":
    old, new, changed = resolve(Path("published/manifest.json"), os.environ["SOURCE"],
                                os.environ["INITIAL"], os.environ["BRANCH"], os.environ["SUBDIR"])
    summary = f"Published {old or '(empty)'} · upstream {new} · " + (
        "build required" if changed else "no relevant changes")
    print(summary)
    with open(os.environ["GITHUB_OUTPUT"], "a") as output:
        print(f"previous={old}\nrevision={new}\nchanged={str(changed).lower()}", file=output)
    with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as output:
        print(summary, file=output)
