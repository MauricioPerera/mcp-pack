"""Create a fresh public destination. Never execute the source on this machine."""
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


def render(repo, revision, subdir, pack_sha):
    template = (ROOT / "automation" / "bundle.yml.in").read_text(encoding="utf-8")
    return (template.replace("@SOURCE@", "https://github.com/" + repo)
            .replace("@REVISION@", revision).replace("@SUBDIR@", subdir)
            .replace("@PACK_SHA@", pack_sha))


def launch(url):
    source, ref, subdir = parse_url(url)
    info = api("repos/" + source)
    if info["visibility"] != "public":
        raise ValueError("Only public source repositories are supported")
    revision = api(f"repos/{source}/commits/{ref or info['default_branch']}")["sha"]
    pack_sha = os.environ.get("MCP_PACK_REVISION") or api(f"repos/{PACK}/commits/main")["sha"]
    if not all(re.fullmatch("[0-9a-f]{40}", s) for s in (revision, pack_sha)):
        raise ValueError("Invalid revision")
    workflow = render(source, revision, subdir, pack_sha)
    name = (subdir or source).split("/")[-1][:70].rstrip(".") + "-dot"
    spec = {"name": name, "private": False,
            "description": f"Portable MCP for Dot from {source} ({revision[:10]})"}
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
    print("Actions:", target + "/actions")
    print("After the green check, give Dot this URL:", target)
    if "GITHUB_STEP_SUMMARY" in os.environ:
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as summary:
            summary.write(f"### [{name}]({target})\n\n[Follow conversion]({target}/actions). "
                          f"Use {target} in Dot after publication succeeds.\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url", nargs="?", help="Public GitHub URL or /tree/REF/DIRECTORY")
    try:
        launch(parser.parse_args().url or input("URL del servidor MCP en GitHub: "))
    except (ValueError, subprocess.CalledProcessError, FileNotFoundError) as exc:
        sys.exit(str(exc))
