"""Create or enable automatic updates for a public destination. Never execute the source on this machine."""
import argparse
import base64
import json
import os
from pathlib import Path
import re
import secrets
import subprocess
import sys
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent
PACK = "MauricioPerera/mcp-pack"
SLUG = re.compile(r"[a-zA-Z0-9_][a-zA-Z0-9_.-]*")


def parse_url(url):
    u = urlsplit(url.strip())
    parts = u.path.strip("/").split("/")
    if u.scheme != "https" or u.netloc != "github.com" or len(parts) < 2:
        raise ValueError("Expected https://github.com/OWNER/REPO")
    parts[1] = parts[1].removesuffix(".git")
    if not all(SLUG.fullmatch(part) for part in parts):
        raise ValueError("Invalid repository or path")
    if len(parts) > 2 and (len(parts) < 4 or parts[2] != "tree"):
        raise ValueError("Use a repository URL or /tree/REF/DIRECTORY")
    return "/".join(parts[:2]), parts[3] if len(parts) > 2 else None, "/".join(parts[4:])


def api(path, payload=None):
    args = ["gh", "api", "--hostname", "github.com", path]
    data = None
    if payload is not None:
        args.extend(["--method", "POST" if path == "user/repos" else "PUT", "--input", "-"])
        data = json.dumps(payload).encode()
    return json.loads(subprocess.check_output(args, input=data))


def render(repo, revision, subdir, pack_sha, branch=""):
    template = (ROOT / "automation" / "bundle.yml.in").read_text(encoding="utf-8")
    return (template.replace("@SOURCE@", "https://github.com/" + repo)
            .replace("@REVISION@", revision).replace("@SUBDIR@", subdir)
            .replace("@PACK_SHA@", pack_sha).replace("@BRANCH@", branch))


def launch(url):
    source, ref, subdir = parse_url(url)
    info = api("repos/" + source)
    if info["visibility"] != "public":
        raise ValueError("Only public source repositories are supported")
    revision = api(f"repos/{source}/commits/{ref or info['default_branch']}")["sha"]
    pack_sha = os.environ.get("MCP_PACK_REVISION") or api(f"repos/{PACK}/commits/main")["sha"]
    if not all(re.fullmatch("[0-9a-f]{40}", s) for s in (revision, pack_sha)):
        raise ValueError("Invalid revision")
    branch = ""
    if ref and not re.fullmatch("[0-9a-fA-F]{7,40}", ref):
        if any(
                row["ref"] == "refs/heads/" + ref for row in
                api(f"repos/{source}/git/matching-refs/heads/{ref}")):
            branch = ref
    workflow = render(source, revision, subdir, pack_sha, branch)
    name = (subdir or source).split("/")[-1][:70].rstrip(".") + "-dot"
    spec = {"name": name, "private": False,
            "description": f"Portable MCP for Dot from {source}"}
    try:
        dest = api("user/repos", spec)
    except subprocess.CalledProcessError as exc:
        # Only retry name collisions. A network failure may have created the repo.
        if b"already exists" not in (exc.output or b"").lower():
            raise
        name += "-" + secrets.token_hex(4)
        dest = api("user/repos", {**spec, "name": name})
    target = dest["html_url"]
    print("New repository:", target, flush=True)
    api("repos/" + dest["full_name"] + "/contents/.github/workflows/bundle.yml", {
        "message": f"Build {source} at {revision[:12]} using mcp-pack",
        "content": base64.b64encode(workflow.encode()).decode(),
    })
    if dest["full_name"].split("/")[0] == PACK.split("/")[0]:
        # A token without Actions write permission still benefits from the scheduled scan.
        try:
            subprocess.run(["gh", "workflow", "run", "catalog.yml", "--repo", PACK,
                            "--ref", "main", "-f", "package=" + name], check=True, timeout=20)
        except (subprocess.SubprocessError, OSError):
            print("Catalog will refresh on the next scheduled scan.", file=sys.stderr)
    print("Actions:", target + "/actions")
    print("After the green check, give Dot this URL:", target)
    if "GITHUB_STEP_SUMMARY" in os.environ:
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as summary:
            summary.write(f"### [{name}]({target})\n\n[Follow conversion]({target}/actions). "
                          f"Use {target} in Dot after publication succeeds.\n")


def enable_updates(target):
    if len(target.split("/")) != 2 or not all(SLUG.fullmatch(x) for x in target.split("/")):
        raise ValueError("Expected OWNER/REPO")
    base = f"repos/{target}/contents/"
    path = base + ".github/workflows/bundle.yml"
    current = api(path)
    old = base64.b64decode(current["content"]).decode()
    info = json.loads(base64.b64decode(api(base + "manifest.json")["content"]))
    source, _, _ = parse_url(info["source"])
    subdir = info.get("subdir", "")
    if subdir and not all(SLUG.fullmatch(x) for x in subdir.split("/")):
        raise ValueError("Invalid directory")
    if (f"uses: {PACK}/.github/workflows/native.yml@" not in old or
            f"SOURCE: 'https://github.com/{source}'" not in old or
            f"SUBDIR: '{subdir}'" not in old or info["transport"] != "stdio"):
        raise ValueError("Expected an existing mcp-pack native workflow and matching package")
    pack_sha = api(f"repos/{PACK}/commits/main")["sha"]
    if not all(re.fullmatch("[0-9a-f]{40}", x) for x in (info["revision"], pack_sha)):
        raise ValueError("Invalid revision")
    branch = re.search(r"^ +BRANCH: '([a-zA-Z0-9_.-]*)'$", old, re.M)
    initial = re.search(r"^ +INITIAL: '([0-9a-f]{40})'$", old, re.M)
    workflow = render(source, initial[1] if initial else info["revision"], subdir,
                      pack_sha, branch[1] if branch else "")
    if old != workflow:
        api(path, {"message": "Enable verified in-place MCP updates with " + pack_sha[:12],
                   "content": base64.b64encode(workflow.encode()).decode(), "sha": current["sha"]})
    print(f"https://github.com/{target}/actions")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--enable-updates", metavar="OWNER/REPO")
    parser.add_argument("url", nargs="?", help="Public GitHub URL or /tree/REF/DIRECTORY")
    try:
        args = parser.parse_args()
        if args.enable_updates:
            if args.url:
                parser.error("Choose either a source URL or --enable-updates")
            enable_updates(args.enable_updates)
        else:
            launch(args.url or input("URL del servidor MCP en GitHub: "))
    except (ValueError, subprocess.CalledProcessError, FileNotFoundError) as exc:
        sys.exit(str(exc))
