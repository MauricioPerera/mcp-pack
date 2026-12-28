"""Author standard-library tools or package trusted Go, Python, Node.js and ELF servers."""
import argparse
import platform
import hashlib
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import struct
import subprocess
import sys
import tempfile
import threading

ROOT = Path(__file__).resolve().parent
if __name__ == "__main__" and sys.flags.isolated:
    sys.path.insert(0, str(ROOT))

import adapters
import compat
from automation.tool_schemas import schema_json, schemas
from authoring import accept, contract, project

MACHINES = {"amd64": 62, "arm64": 183}


def run(*args, cwd=None, env=None):
    return subprocess.check_output(args, cwd=cwd, env=env, text=True,
                                   encoding="utf-8").strip()


def write(path, value, executable=False):
    path.write_text(value + "\n", encoding="utf-8", newline="\n")
    if executable:
        path.chmod(0o755)


def save(path, data):
    write(path, json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True))


def check_elf(path, arch):
    with path.open("rb") as f:
        header = f.read(64)
        if (len(header) != 64 or header[:6] != b"\x7fELF\x02\x01"
                or struct.unpack_from("<H", header, 18)[0] != MACHINES[arch]):
            raise ValueError(f"{path.name}: expected Linux ELF64 {arch}")
        offset, = struct.unpack_from("<Q", header, 32)
        size, count = struct.unpack_from("<HH", header, 54)
        for i in range(count):
            f.seek(offset + size * i)
            if f.read(4) == b"\x03\0\0\0":
                raise ValueError(f"{path.name}: dynamic loader detected")


def compile_go(root, package, arch, dest):
    env = dict(os.environ, GOOS="linux", GOARCH=arch, CGO_ENABLED="0", GOWORK="off")
    run("go", "build", "-trimpath", "-buildvcs=false", "-mod=readonly",
        "-ldflags=-s -w", "-o", dest, package, cwd=root, env=env)
    check_elf(dest, arch)
    dest.chmod(0o755)
    return env


def notices(root, target, name):
    found = False
    for f in root.iterdir():
        if f.is_file() and not f.is_symlink() and f.name.lower().startswith(
                ("license", "copyright", "notice", "copying")):
            folder = target / re.sub(r"[^A-Za-z0-9_-]", "_", name)
            folder.mkdir(exist_ok=True)
            shutil.copyfile(f, folder / f.name)
            found = True
    if not found:
        print("Review missing notices:", name, file=sys.stderr)


def discover_package(src):
    if (src / "main.go").is_file():
        return "."
    choices = sorted((src / "cmd").glob("*/main.go"))
    if len(choices) == 1:
        return "./" + choices[0].parent.relative_to(src).as_posix()
    raise ValueError("Ambiguous Go entry point. Set --package ./cmd/name")


_diagnostic_lock = threading.Lock()


def diagnostic(text):
    """A stalled stderr must not hide a probe result or block interpreter shutdown."""
    stream = sys.stderr
    if not text or stream is None or not _diagnostic_lock.acquire(blocking=False):
        return

    def deliver():
        try:
            try:
                fd = stream.fileno()
            except (AttributeError, OSError):
                # In-memory streams used by embedders and tests have no descriptor.
                stream.write(text)
                return
            # Bypass buffered I/O so a blocked writer holds no Python stream lock
            # during shutdown. Limit outstanding writes to one per process.
            data = memoryview(text.encode(stream.encoding or "utf-8", errors="replace"))
            with os.fdopen(os.dup(fd), "wb", buffering=0) as output:
                while data:
                    written = output.write(data)
                    if not written:
                        break
                    data = data[written:]
        except (OSError, ValueError):
            pass
        finally:
            _diagnostic_lock.release()

    writer = threading.Thread(target=deliver, daemon=True)
    try:
        writer.start()
    except RuntimeError:
        _diagnostic_lock.release()
        return
    writer.join(timeout=0.5)


def probe(bundle, *args):
    cmd = ["sh", "mcp", *args]
    if os.name == "nt":
        cmd = ["wsl.exe", "-d", os.getenv("MCP_PACK_WSL", "Ubuntu"), "--exec", *cmd]
    # Allow startup and runtime extraction in addition to the client's 60s session.
    try:
        process = subprocess.run(cmd, cwd=bundle, text=True, encoding="utf-8", errors="replace",
                                 capture_output=True, timeout=90)
    except subprocess.TimeoutExpired as exc:
        # TimeoutExpired can carry bytes even in text mode, including partial UTF-8.
        partial = exc.stderr
        if isinstance(partial, bytes):
            partial = partial.decode("utf-8", errors="replace")
        if partial:
            diagnostic(partial if partial.endswith("\n") else partial + "\n")
        raise ValueError(f"MCP probe timed out after {exc.timeout}s") from exc
    diagnostic(process.stderr)
    process.check_returncode()
    return process.stdout.strip()


def wrappers(bundle, tools):
    # Reject invalid catalogs before writing even the first shortcut.
    schemas(tools)
    used = set()
    for t in tools:
        name = t["name"]
        slug = re.sub(r"[^A-Za-z0-9_.-]", "_", name)[:100]
        if (not slug[0].isalnum() or slug.casefold() in used
                or re.fullmatch(r"(?i)(con|prn|aux|nul|com\d|lpt\d)(\..*)?", slug)
                or slug.endswith(".")):
            slug = "tool-" + hashlib.sha256(name.encode()).hexdigest()[:20]
        if slug.casefold() in used:
            raise ValueError("Duplicate tool")
        used.add(slug.casefold())
        write(bundle / "tools" / slug, '#!/bin/sh\nexec sh "$(dirname "$0")/../mcp" call '
              + shlex.quote(name) + ' "$@"', True)


def checksums(root):
    return {p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(root.rglob("*")) if p.is_file()
            and p != root / "SHA256SUMS" and ".git" not in p.relative_to(root).parts}


def build(opt, tmp, out):
    for folder in ("bin", "tools", "licenses"):
        (out / folder).mkdir()
    meta = dict(transport="stdio", args=opt.arg, architectures=opt.arch,
                generator="mcp-pack/0.4.0")
    src = Path(opt.source).resolve()
    if opt.source.startswith("https://"):
        if not re.fullmatch(r"https://github\.com/[\w.-]+/[\w.-]+", opt.source):
            raise ValueError("Expected a public GitHub repository URL")
        src = tmp / "source"
        run("git", "init", "-q", src)
        run("git", "fetch", "-q", "--depth=1", "--", opt.source, opt.ref, cwd=src)
        run("git", "checkout", "-q", "--detach", "FETCH_HEAD", cwd=src)
        meta.update(source=opt.source, revision=run("git", "rev-parse", "HEAD", cwd=src))
    else:
        meta["source"] = src.name
    if opt.subdir:
        sub = (src / opt.subdir).resolve()
        if not sub.is_relative_to(src) or not sub.is_dir():
            raise ValueError("Invalid project subdirectory")
        notices(src, out / "licenses", "repository")
        src = sub
        meta["subdir"] = opt.subdir
    if project.detect(src):
        doc = project.prepare(src, out, meta, opt)
        if (src / "LICENSE").is_file():
            notices(src, out / "licenses", "server")
        save(out / "manifest.json", meta)
        finish(opt, out, src, meta, doc["tools"])
        return
    if opt.contract_sha256 is not None:
        raise ValueError("--contract-sha256 requires an mcp-pack contract project")
    kind = opt.adapter
    if opt.source.startswith(("npm:", "pypi:")):
        kind = "python" if opt.source.startswith("pypi:") else "node"
        meta["source"] = opt.source
    elif not kind and src.is_dir() and not (src / "go.mod").exists():
        if (src / "pyproject.toml").exists():
            kind = "python"
        elif (src / "package.json").exists():
            kind = "node"
        elif (src / "requirements.txt").is_file() and adapters.python_modules(src):
            kind = "python"
    if kind:
        if src.is_dir():
            notices(src, out / "licenses", "server")
            if kind == "node" and opt.source.startswith("https://"):
                adapters.prepare_node_source(src, opt.entry)
    elif src.is_dir() and (src / "go.mod").exists():
        meta["package"] = opt.package or discover_package(src)
        if meta["package"] != "." and not re.fullmatch(r"\./[\w./-]+", meta["package"]):
            raise ValueError("Expected a local Go package")
        if not (src / meta["package"]).resolve().is_relative_to(src):
            raise ValueError("Package outside module")
    elif not src.is_file() or len(opt.arch) != 1:
        raise ValueError("Expected Go module or one static Linux binary with --arch")
    meta["compiler"] = run("go", "version").split()[2]
    notices(Path(run("go", "env", "GOROOT")), out / "licenses", "Go")
    modules = {}
    for arch in opt.arch:
        print("Building Linux", arch, flush=True)
        compile_go(ROOT, ".", arch, out / "bin" / ("client-" + arch))
        if kind:
            continue
        server = out / "bin" / ("server-" + arch)
        if src.is_file():
            check_elf(src, arch)
            shutil.copyfile(src, server)
            server.chmod(0o755)
            if opt.license:
                shutil.copyfile(opt.license, out / "licenses" / "SERVER-LICENSE")
            else:
                print("Supply server notices before redistribution", file=sys.stderr)
            continue
        env = compile_go(src, meta["package"], arch, server)
        fmt = "{{if .Module}}{{.Module.Path}}|{{.Module.Version}}|{{.Module.Dir}}{{end}}"
        deps = run("go", "list", "-mod=readonly", "-deps", "-f", fmt,
                   meta["package"], env=env, cwd=src)
        for line in set(deps.splitlines()):
            if not line:
                continue
            name, version, directory = line.split("|")
            if name not in modules:
                notices(Path(directory), out / "licenses", name)
                modules[name] = version
    meta["modules"] = modules
    launcher(out)

    def discover():
        save(out / "manifest.json", meta)
        print("Discovering tools over stdio", flush=True)
        return probe(out, "catalog")

    if kind:
        def build_packages(work, constraints):
            for arch in opt.arch:
                adapters.package(opt, src, work, out, meta, arch, kind, constraints)

        catalog_text = compat.resolve(opt, src, tmp, meta, kind, build_packages, discover)
        save(out / "manifest.json", meta)
    else:
        catalog_text = discover()
    finish(opt, out, src, meta, schema_json(catalog_text), catalog_text=catalog_text)


def launcher(out):
    shutil.copyfile(ROOT / "mcp", out / "mcp")
    (out / "mcp").chmod(0o755)
    write(out / ".gitattributes", "* -text\nbin/* binary")


def acceptance(root, meta, catalog, pin):
    digest = project.check_bundle(root, meta, catalog, pin)
    if os.name == "nt":
        print(probe(root, "accept"))
    else:
        accept.run(root, digest, bundle=True)


def finish(opt, out, src, meta, catalog, *, catalog_text=None):
    if "contractSha256" in meta:
        launcher(out)
        acceptance(out, meta, catalog, opt.contract_sha256)
    if catalog_text is None:
        save(out / "catalog.json", catalog)
    else:
        # Preserve the client's JSON number tokens without converting them to floats.
        write(out / "catalog.json", catalog_text)
    wrappers(out, catalog)
    instructions = ("Run sh mcp accept to replay the contract tests over stdio. "
                    "See bin/capabilities.json for the frozen cases."
                    if "contractSha256" in meta else "")
    write(out / "AGENTS.md", """# Run in Linux
Use the included executables. Do not install packages, compile, mount or register anything.
Run `sh mcp test` and `sh mcp list`. Inspect `sh mcp describe NAME` before calling a tool.
Run only the requested operations using `sh mcp call NAME 'JSON_OBJECT'`.
Report the actual output and errors. Do not run serve interactively.""" + ("\n" + instructions if instructions else ""))
    extra = ("Requires glibc 2.28+, an executable temporary directory and space for the unpacked runtime. "
             "Dependencies and their notices are inside the runtime archive. No global installation."
             if meta.get("adapter") else "")
    write(out / "README.md", f"""# {meta.get('entry', src.stem)} · Linux stdio

Built with [mcp-pack](https://github.com/MauricioPerera/mcp-pack) from {meta['source']}.
See manifest.json for provenance and licenses/ for notices.

Run `sh mcp test` then `sh mcp list`, `sh mcp search QUERY` or `sh mcp describe NAME`.
Call with `sh mcp call NAME '{{}}'` or pass JSON on stdin with `sh mcp call NAME -`.
Each CLI command starts the original server. Use `sh mcp serve` for a persistent stdio client.
The catalog snapshot and tools/ shortcuts reflect build time. The CLI discovers live tools.

Requires Linux ({', '.join(opt.arch)}), sh, dirname, uname and executable files.
If download lost file permissions, run `chmod +x bin/*`. Check integrity with `sha256sum -c SHA256SUMS`.
{extra}
External service requirements of the original server still apply.""" + ("\n" + instructions if instructions else ""))
    write(out / "SHA256SUMS", "\n".join(f"{v}  {k}" for k, v in checksums(out).items()))
    print(probe(out, "test"))


def verify_files(root):
    expected = {k:v for v,k in (line.split("  ",1) for line in
                (root / "SHA256SUMS").read_text().splitlines())}
    actual = checksums(root)
    # This file belongs to the destination repository, outside the artifact.
    actual.pop(".github/workflows/bundle.yml", None)
    if expected != actual:
        raise ValueError("Checksum mismatch")


def verify_bundle(root, pin):
    verify_files(root)
    original = (root / "catalog.json").read_text(encoding="utf-8")
    expected = schemas(schema_json(original))
    meta = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
    if (pin is not None or "contractSha256" in meta or
            (root / "bin" / "capabilities.json").exists()):
        acceptance(root, meta, contract.loads(original), pin)
    current = schema_json(probe(root, "catalog"))
    if expected != schemas(current):
        raise ValueError("Tool names or schemas differ from catalog")
    print(probe(root, "test"))


def build_verified(src, out, pin):
    # Reuse the standard offline build and verification paths, including live MCP checks.
    opt = argparse.Namespace(source=str(src), arch=list(MACHINES), arg=[], require=[],
                             entry=None, adapter=None, package=None, subdir=None,
                             license=None, contract_sha256=pin)
    out.mkdir()
    build(opt, out.parent, out)
    verify_bundle(out, pin)


def main():
    parser = argparse.ArgumentParser(prog="mcp-pack")
    subs = parser.add_subparsers(dest="action", required=True)
    init = subs.add_parser("init", help="Create a standard-library MCP project")
    init.add_argument("directory", type=Path)
    init.add_argument("--name", help="Server name (default: directory name)")
    init.add_argument("--language", choices=["python"], default="python")
    validate = subs.add_parser("validate", help="Check capabilities.json without running any implementation")
    validate.add_argument("--digest", action="store_true", help="Print only the contract SHA-256")
    test = subs.add_parser("test", help="Run source acceptance cases via MCP stdio")
    for sub in (test, validate):
        sub.add_argument("directory", type=Path, nargs="?", default=Path("."))
    publish = subs.add_parser("publish", help="Launch a new public GitHub Actions conversion")
    publish.add_argument("url", help="Public GitHub source URL")
    p = subs.add_parser("build")
    p.add_argument("source", help="GitHub URL, project directory, static ELF, npm:name@version or pypi:name==version")
    p.add_argument("--ref", default="HEAD")
    p.add_argument("--package")
    p.add_argument("--subdir", help="Project directory inside the repository")
    p.add_argument("--adapter", choices=["python", "node"])
    p.add_argument("--entry", help="Python console script or npm bin name")
    p.add_argument("--retries", type=int, choices=range(3), default=2,
                   help="Maximum automatic dependency recovery attempts (default 2)")
    p.add_argument("--require", action="append", default=[], help="Additional Python requirement")
    p.add_argument("--cache", type=Path, default=Path.home() / ".cache" / "mcp-pack")
    p.add_argument("--arch", action="append", choices=MACHINES)
    p.add_argument("--arg", action="append", default=[], help="server argument, repeatable")
    p.add_argument("--license", type=Path)
    p.add_argument("-o", "--output", type=Path, required=True)
    verify = subs.add_parser("verify", help="Verify bundle integrity, stdio and any declared tests")
    verify.add_argument("bundle", type=Path)
    for sub in (validate, test, p, verify):
        sub.add_argument("--contract-sha256", help="Require the exact SHA-256 from validate --digest")
    from authoring import autonomy
    autonomy.add_commands(subs)
    opt = parser.parse_args()
    if opt.action in ("auto", "inventory", "memory", "learn", "gate"):
        try:
            if opt.action == "gate":
                from authoring import gate
                result = gate.run(opt)
            elif opt.action == "learn":
                from authoring import learning
                result = learning.run(opt, verify_files, build_verified)
            else:
                result = autonomy.run(opt, verify_files, build_verified)
        except (ValueError, OSError, subprocess.SubprocessError) as exc:
            result = {"ok": False, "status": "failed", "error": str(exc)}
        print(json.dumps(result, ensure_ascii=False))
        if result.get("ok") is False:
            sys.exit(1)
        return
    if opt.action == "init":
        project.init(opt.directory, opt.name)
        return
    if opt.action == "validate":
        doc, digest = contract.load(opt.directory, opt.contract_sha256)
        print(digest if opt.digest else json.dumps({"ok": True, "contractSha256": digest,
              "tools": len(doc["tools"]), "cases": len(doc["acceptance_tests"])}))
        return
    if opt.action == "test":
        accept.run(opt.directory, opt.contract_sha256)
        return
    if opt.action == "publish":
        from publish import launch
        launch(opt.url)
        return
    if opt.action == "verify":
        root = opt.bundle.resolve()
        verify_bundle(root, opt.contract_sha256)
        return
    host = {"x86_64": "amd64", "aarch64": "arm64"}.get(platform.machine().lower(),
                                                      platform.machine().lower())
    opt.arch = sorted(dict.fromkeys(opt.arch or ["amd64", "arm64"]), key=lambda a: a != host)
    if host not in opt.arch and os.name != "nt":
        parser.error("include the local architecture to run the package before publishing it")
    out = opt.output.resolve()
    if opt.output.is_symlink() or out.exists():
        parser.error("output already exists")
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as name:
        tmp = Path(name)
        bundle = tmp / "bundle"
        bundle.mkdir()
        build(opt, tmp, bundle)
        if os.name == "nt":
            # WSL may briefly hold a handle on its working directory.
            shutil.copytree(bundle, out)
        else:
            bundle.rename(out)
    print(out)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, subprocess.CalledProcessError) as exc:
        diagnostic(f"mcp-pack: {exc}\n")
        sys.exit(1)
