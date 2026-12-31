"""Build Linux stdio bundles from published packages or standalone projects."""
import base64
import hashlib
import importlib.metadata
import io
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tarfile
import urllib.request

ARCH = {"amd64": ("x86_64", "x64"), "arm64": ("aarch64", "arm64")}
PYTHON = "3.12.13"
PYTHON_PROFILE = "no-berkeley-db-v1"
PROFILE_V2 = "no-berkeley-db-v2"
V2_NOTICE = "licenses/python-profile-v2-NOTICE.md"
PYTHON_NOTICES = (Path(__file__).resolve().parent / "portable" / "licenses" /
                  "python-build-standalone-20260602")
NODE = "24.24.0"
PY_SHA = {
    "amd64": "191b5188b42886fb8a14968d714571e8f3d1cef92ac7ad4c7e24cc4d0929b194",
    "arm64": "437c8514d7ebf42db9e989d73971ce49778fd466e5187d753c18234bbd28ad66",
}
NODE_SHA = {
    "amd64": "xYN4A7XAcYxmqIBttSk7fqc+bJzsZoID7vOkRt0Q15P21Sjc9NdoOQWk94YYs8LQNaCUhN7P0Kz0quC7Q6+/TA==",
    "arm64": "pxQg6NSyNSbDkc/kp1M+AiVWL5piml+GwA7qVlho/cwdJ/7EHbxWGlyM4rnaDtsSN6opRIRQb3mt0tzoslDotQ==",
}


def runtime(kind, arch, cache):
    cpu, node_cpu = ARCH[arch]
    if kind == "python":
        url = ("https://github.com/astral-sh/python-build-standalone/releases/download/"
               f"20260602/cpython-{PYTHON}%2B20260602-{cpu}-unknown-linux-gnu-install_only_stripped.tar.gz")
        digest = bytes.fromhex(PY_SHA[arch])
        algo = hashlib.sha256
    else:
        pkg = "node-linux-" + node_cpu
        url = f"https://registry.npmjs.org/{pkg}/-/{pkg}-{NODE}.tgz"
        digest = base64.b64decode(NODE_SHA[arch])
        algo = hashlib.sha512
    cache.mkdir(parents=True, exist_ok=True)
    path = cache / (f"node-{NODE}-{arch}.tgz" if kind == "node" else f"{kind}-{arch}.tgz")
    if not path.exists():
        with urllib.request.urlopen(url, timeout=180) as response:
            data = response.read()
        if algo(data).digest() != digest:
            raise ValueError("Wrong runtime digest")
        path.write_bytes(data)
    if algo(path.read_bytes()).digest() != digest:
        raise ValueError(f"Wrong runtime digest in {path}")
    return path, url


def add_bytes(tar, name, data, executable=False):
    item = tarfile.TarInfo(name)
    item.size = len(data)
    item.mode = 0o755 if executable else 0o644
    tar.addfile(item, io.BytesIO(data))


def add_runtime(tar, kind, archive, licenses, arch=None, profile=PYTHON_PROFILE):
    if kind == "python" and arch is not None and arch not in ARCH:
        raise ValueError(f"Unknown Python runtime architecture: {arch}")
    if profile not in ("no-berkeley-db-v1", "no-berkeley-db-v2"):
        raise ValueError(f"Unknown Python runtime profile: {profile}")
    if kind == "python" and profile == "no-berkeley-db-v2" and arch is None:
        raise ValueError("v2 Python runtime requires an architecture")
    dbm_names = {f"python/lib/python3.12/lib-dynload/_dbm.cpython-312-{cpu}-linux-gnu.so"
                 for cpu in ("x86_64", "aarch64")}
    patched_count = 0
    with tarfile.open(archive, "r:gz") as source:
        for item in source:
            if not item.isfile():
                continue
            name = item.name
            if kind == "node":
                if name == "package/LICENSE":
                    (licenses / "Node-LICENSE").write_bytes(source.extractfile(item).read())
                if name != "package/bin/node":
                    continue
                name = "node"
            else:
                if name == "python/lib/python3.12/LICENSE.txt":
                    (licenses / "Python-LICENSE").write_bytes(source.extractfile(item).read())
                if not (name == "python/bin/python3.12" or name.startswith("python/lib/")):
                    continue
                if "/site-packages/" in name or "/__pycache__/" in name or name in dbm_names:
                    continue
                if profile == "no-berkeley-db-v2" and name == "python/lib/python3.12/dbm/__init__.py":
                    from automation.runtime_guard import patch_bytes
                    data = source.extractfile(item).read()
                    patched = patch_bytes(data)
                    patched_count += 1
                    item.uid = item.gid = item.mtime = 0
                    item.uname = item.gname = ""
                    item.size = len(patched)
                    tar.addfile(item, io.BytesIO(patched))
                    continue
            item.name = name
            item.uid = item.gid = item.mtime = 0
            item.uname = item.gname = ""
            tar.addfile(item, source.extractfile(item))
    if kind == "python" and profile == PROFILE_V2 and patched_count != 1:
        raise ValueError("v2 requires exactly one authenticated dbm dispatcher")


def add_tree(tar, root, prefix):
    for f in sorted(root.rglob("*")):
        rel = f.relative_to(root)
        if any(s in {".bin", "__pycache__", ".git"} for s in rel.parts):
            continue
        if f.is_symlink():
            raise ValueError(f"Unsupported dependency symlink: {rel}")
        if f.is_file():
            add_bytes(tar, prefix + "/" + rel.as_posix(), f.read_bytes(),
                      bool(f.stat().st_mode & 0o111))


def choose(entries, entry):
    if entry is None and len(entries) == 1:
        entry = next(iter(entries))
    if not entry or entry not in entries:
        raise ValueError(f"Specify --entry from {list(entries)}")
    return entry, entries[entry]


def python_modules(src):
    return {p.name: p for p in src.iterdir()
            if p.name.isidentifier() and not p.is_symlink()
            and (p / "__main__.py").is_file() and (p / "__init__.py").is_file()}


def python_server(opt, src, work, arch, tar, constraints):
    module_path = None
    if opt.source.startswith("pypi:"):
        spec = opt.source[5:]
        if not re.fullmatch(r"[\w][\w.-]*==[\w.+-]+", spec):
            raise ValueError("Expected pypi:name==version")
        name = spec.split("==")[0]
    elif not (src / "pyproject.toml").exists() and (src / "requirements.txt").is_file():
        entry, module_path = choose(python_modules(src), opt.entry)
        spec = str(src / "requirements.txt")
        name = None
    else:
        subprocess.run(["uv", "build", "--wheel", "--out-dir", work, src], check=True)
        wheel, = work.glob("*-none-any.whl")
        name = wheel.name.split("-")[0]
        spec = str(wheel)
    deps = work / "deps"
    flags = []
    if constraints:
        policy = work / "compatibility.txt"
        policy.write_text("".join(f"{k}{v}\n" for k, v in sorted(constraints.items())),
                          encoding="utf-8")
        flags = ["--constraint", policy]
    subprocess.run(["uv", "pip", "install", "--target", deps, "--python-version", PYTHON,
                    "--python-platform", ARCH[arch][0] + "-manylinux_2_28",
                    "--only-binary", ":all:", "--no-progress", *flags,
                    *(["-r", spec] if module_path else [spec]), *opt.require], check=True)
    packages = {}
    entries = {}
    for dist in importlib.metadata.distributions(path=[str(deps)]):
        key = dist.metadata["Name"]
        packages[key] = dist.version
        if name and re.sub("[-_.]+", "-", key.lower()) == re.sub("[-_.]+", "-", name.lower()):
            entries = {ep.name: ep.value for ep in dist.entry_points if ep.group == "console_scripts"}
    if module_path:
        if (deps / entry).exists():
            raise ValueError("Module conflicts with installed dependency")
        add_tree(tar, module_path, "python/lib/python3.12/site-packages/" + entry)
        script = f"import runpy\nrunpy.run_module({entry!r}, run_name='__main__', alter_sys=True)\n"
    else:
        entry, function = choose(entries, opt.entry)
        if not re.fullmatch(r"[\w.]+:[\w.]+", function):
            raise ValueError("Expected module:callable")
        module, attr = function.split(":")
        script = (f"import importlib, sys\nsys.argv[0]={entry!r}\n"
                  f"target=importlib.import_module({module!r})\n"
                  f"for key in {attr!r}.split('.'): target=getattr(target,key)\n"
                  "sys.exit(target())\n")
    shutil.rmtree(deps / "bin", ignore_errors=True)
    # Wheel installations can record a private builder path.
    for local_url in deps.glob("*.dist-info/direct_url.json"):
        local_url.unlink()
    add_tree(tar, deps, "python/lib/python3.12/site-packages")
    add_bytes(tar, "entry.py", script.encode())
    return entry, "entry.py", packages


def prepare_node_source(src, entry):
    """Build missing CLI output once, only in the disposable GitHub checkout."""
    config = json.loads((src / "package.json").read_text(encoding="utf-8"))
    entries = config.get("bin", {})
    if isinstance(entries, str):
        entries = {config["name"].split("/")[-1]: entries}
    _, target = choose(entries, entry)
    if (src / target).is_file():
        return
    if not config.get("scripts", {}).get("build"):
        raise ValueError("Missing Node entry point and no build script")
    npm = shutil.which("npm.cmd" if os.name == "nt" else "npm")
    if not npm:
        raise ValueError("npm required on builder")
    install = "ci" if (src / "package-lock.json").exists() else "install"
    args = [npm, "--prefix", str(src), "--workspaces=false", "--ignore-scripts"]
    subprocess.run([*args, install, "--include=dev", "--no-audit", "--no-fund"],
                   cwd=src, check=True)
    subprocess.run([*args, "run", "build"], cwd=src, check=True)
    if not (src / target).is_file():
        raise ValueError("npm build did not produce the declared CLI entry point")


def node_server(opt, src, work, arch, tar, constraints):
    npm = shutil.which("npm.cmd" if os.name == "nt" else "npm")
    if not npm:
        raise ValueError("npm required on builder")
    if opt.source.startswith("npm:"):
        spec = opt.source[4:]
        if not re.fullmatch(r"(?:@[\w.-]+/)?[\w-][\w.-]*@\d+\.\d+\.\d+[\w.+-]*", spec):
            raise ValueError("Expected npm:name@version")
        name = spec.rsplit("@", 1)[0]
    else:
        name = json.loads((src / "package.json").read_text(encoding="utf-8"))["name"]
        subprocess.run([npm, "pack", "--workspaces=false", "--ignore-scripts", "--silent", "--pack-destination", work],
                       cwd=src, check=True)
        package, = work.glob("*.tgz")
        spec = str(package)
    if not re.fullmatch(r"(?:@[\w.-]+/)?[\w-][\w.-]*", name):
        raise ValueError("Invalid npm package name")
    (work / "package.json").write_text('{"private":true}', encoding="utf-8")
    subprocess.run([npm, "install", "--prefix", work, "--os=linux",
                    "--cpu=" + ARCH[arch][1], "--libc=glibc", "--ignore-scripts",
                    "--omit=dev", "--no-audit", "--no-fund", "--save-exact", spec,
                    *(f"{name}@{pin}" for name, pin in sorted(constraints.items()))],
                   cwd=work, check=True)
    deps = work / "node_modules"
    server = deps / name
    config = json.loads((server / "package.json").read_text(encoding="utf-8"))
    entries = config.get("bin", {})
    if isinstance(entries, str):
        entries = {name.split("/")[-1]: entries}
    entry, target = choose(entries, opt.entry)
    start = (server / target).resolve()
    if not start.is_relative_to(server) or not start.is_file():
        raise ValueError("Missing JavaScript entry point. Build TypeScript before packing.")
    lock = json.loads((work / "package-lock.json").read_text(encoding="utf-8"))
    packages = {k: v.get("version") for k, v in lock["packages"].items() if k}
    (deps / ".package-lock.json").unlink(missing_ok=True)
    add_tree(tar, deps, "node_modules")
    return entry, start.relative_to(work).as_posix(), packages


def copy_python_notices(destination):
    """Copy the pinned upstream notices as separate, unmodified package files."""
    if PYTHON_NOTICES.is_symlink() or not PYTHON_NOTICES.is_dir():
        raise ValueError(f"Missing upstream Python notices: {PYTHON_NOTICES}")
    sources = sorted(PYTHON_NOTICES.iterdir())
    if (len(sources) != 21 or sum(p.name != "sources.json" for p in sources) != 20
            or not any(p.name == "sources.json" for p in sources)):
        raise ValueError("Expected 20 Python runtime notices and sources.json")
    destination.mkdir(parents=True, exist_ok=True)
    for source in sources:
        if source.is_symlink() or not source.is_file():
            raise ValueError(f"Unsupported upstream notice: {source}")
        target = destination / source.name
        if target.exists():
            if target.is_symlink() or not target.is_file() or target.read_bytes() != source.read_bytes():
                raise ValueError(f"Refusing to replace a different notice: {target}")
            continue
        shutil.copyfile(source, target)


def package(opt, src, tmp, out, meta, arch, kind, constraints, profile=PYTHON_PROFILE):
    work = tmp / ("deps-" + arch)
    work.mkdir()
    archive, url = runtime(kind, arch, opt.cache.resolve())
    with tarfile.open(out / "bin" / f"runtime-{arch}.tar.gz", "w:gz", compresslevel=5) as tar:
        add_runtime(tar, kind, archive, out / "licenses", arch, profile)
        builder = python_server if kind == "python" else node_server
        entry, script, deps = builder(opt, src, work, arch, tar, constraints)
    if meta.get("script", script) != script:
        raise ValueError("Architecture-specific entry point mismatch")
    meta.update(adapter=kind, entry=entry, script=script,
                runtimeVersion=PYTHON if kind == "python" else NODE)
    if kind == "python":
        meta["runtimeProfile"] = profile
        copy_python_notices(out / "licenses" / "python-build-standalone-20260602")
        if profile == PROFILE_V2:
            kit = Path(__file__).resolve().parent / "portable"
            sums = dict((k, v) for v, k in (line.split("  ", 1) for line in
                        (kit / "SHA256SUMS").read_text(encoding="utf-8").splitlines()))
            notice = kit / V2_NOTICE
            if notice.is_symlink() or not notice.is_file():
                raise ValueError("missing v2 modification notice")
            data = notice.read_bytes()
            if hashlib.sha256(data).hexdigest() != sums.get(V2_NOTICE):
                raise ValueError("v2 modification notice checksum mismatch")
            (out / V2_NOTICE).write_bytes(data)
    meta.setdefault("runtimeSources", {})[arch] = url
    meta.setdefault("dependencies", {})[arch] = deps
    if opt.license:
        shutil.copyfile(opt.license, out / "licenses" / "SERVER-LICENSE")
