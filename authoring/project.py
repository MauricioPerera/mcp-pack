"""Create projects and assemble dependency-free Python tools without a compiler."""
import hashlib
import json
import os
from pathlib import Path
import shutil

from . import contract

ROOT = Path(__file__).resolve().parent.parent
KIT = ROOT / "portable"


def init(folder, name=None):
    folder = Path(folder)
    name = name or folder.resolve().name
    schema = {"type": "object", "properties": {"text": {"type": "string"}},
              "required": ["text"], "additionalProperties": False}
    doc = {
        "format": contract.FORMAT, "name": name, "version": "0.1.0",
        "purpose": "Return the supplied text unchanged.",
        "tools": [{"name": "echo", "description": "Echo a string.",
                   "inputSchema": schema, "outputSchema": schema}],
        "acceptance_tests": [
            {"id": "unicode", "tool": "echo", "input": {"text": "¡Hola!"},
             "expected": {"text": "¡Hola!"}},
            {"id": "missing-text", "tool": "echo", "input": {},
             "expected_error": {"code": "invalid_input"}},
        ],
    }
    scaffold(folder, doc)
    print(folder.resolve())


def scaffold(folder, doc, *, frozen=False):
    contract.validate(doc)
    contract.require(not folder.is_symlink() and (not folder.exists() or
                     (folder.is_dir() and not any(folder.iterdir()))), "init requires a new or empty directory")
    folder.mkdir(parents=True, exist_ok=True)
    files = {
        "capabilities.json": json.dumps(doc, indent=2, ensure_ascii=False),
        "implementation.py": '''"""Replace this example with your own Python standard-library tools."""


def call(tool, args):
    if tool == "echo":
        return {"text": args["text"]}
    raise ValueError("Unknown tool")''',
        "AGENTS.md": """# Build this MCP

Replace the echo example in capabilities.json with a purpose, MCP tool schemas and
acceptance tests. Use synthetic inputs. Each tool needs a positive case. For errors,
use expected_error with code invalid_input (schema) or tool_error (exact message).
Run mcp-pack validate . --digest and keep its output outside this project.
Freeze the contract before replacing implementation.py. Implement call(tool, args)
with the Python 3.12 standard library. Return a JSON object or raise ValueError
for a declared domain error. Keep stdout for MCP. Do not read the test cases in code.
Run mcp-pack test . --contract-sha256 HASH. Fix only the implementation on failure.
Build into a new sibling directory with mcp-pack build . -o ../bundle --contract-sha256 HASH.
Run mcp-pack verify ../bundle --contract-sha256 HASH, then sh mcp accept in the bundle.
Use the mcp-pack script from the trusted checkout. No installation or registration.""",
    }
    if frozen:
        files["implementation.py"] = (
            'def call(tool, args):\n    raise ValueError("Implementation pending")')
        files["AGENTS.md"] = """# Frozen MCP task

Only edit implementation.py. Implement call(tool, args) using the Python standard
library. Return JSON objects and raise ValueError for expected domain errors.
Keep the original contract digest. Repeat mcp-pack auto with the same task,
store and --contract-sha256 until the checks pass. Never hardcode examples."""
    for path, data in files.items():
        with (folder / path).open("x", encoding="utf-8", newline="\n") as f:
            f.write(data + "\n")


def detect(folder):
    path = folder / "capabilities.json"
    if not path.is_file():
        return False
    try:
        doc = contract.loads(contract.read_file(path).decode("utf-8"))
    except ValueError:
        # An invalid project must not bypass validation through another adapter.
        if (folder / "implementation.py").exists():
            raise
        return False
    return isinstance(doc, dict) and (str(doc.get("format", "")).startswith("mcp-pack/") or
                                      ("acceptance_tests" in doc and (folder / "implementation.py").exists()))


def prepare(folder, out, meta, opt):
    contract.require(not (opt.adapter or opt.package or opt.require or opt.arg or opt.entry),
                     "contract projects use the included Python runtime and implementation.py only")
    doc, digest = contract.load(folder, opt.contract_sha256)
    implementation = contract.read_file(folder / "implementation.py")
    binary = out / "bin"
    (binary / "implementation.py").write_bytes(implementation)
    shutil.copyfile(folder / "capabilities.json", binary / "capabilities.json")
    contract.load(binary, digest)
    for name in ("server.py", "contract.py", "accept.py"):
        shutil.copyfile(ROOT / "authoring" / name, binary / name)
    sums = {k: v for v, k in (line.split("  ", 1) for line in
            (KIT / "SHA256SUMS").read_text(encoding="utf-8").splitlines())}

    def copy(name, destination):
        shutil.copyfile(KIT / name, destination)
        contract.require(hashlib.sha256(destination.read_bytes()).hexdigest() == sums[name],
                         f"portable/{name}: checksum mismatch")

    selected_profile = os.environ.get("MCP_PACK_RUNTIME_PROFILE", "no-berkeley-db-v1")
    contract.require(selected_profile in ("no-berkeley-db-v1", "no-berkeley-db-v2"),
                     "unsupported MCP_PACK_RUNTIME_PROFILE")
    source_name = "sources-v2.json" if selected_profile == "no-berkeley-db-v2" else "sources.json"
    source_copy = binary / "sources.json"
    copy(source_name, source_copy)
    source_meta = json.loads(source_copy.read_text(encoding="utf8"))
    contract.require(isinstance(source_meta, dict), "invalid portable source metadata")
    declared_profile = "pythonProfile" in source_meta
    runtime_profile = source_meta.get("pythonProfile")
    if selected_profile == "no-berkeley-db-v2":
        contract.require(declared_profile, "v2 runtime profile missing; no fallback")
    if declared_profile:
        contract.require(runtime_profile == selected_profile, "unsupported Python runtime profile")
        profile_archives = source_meta.get("pythonProfileArchives")
        contract.require(isinstance(profile_archives, dict), "invalid pythonProfileArchives")
    else:
        profile_archives = {}
    for arch in opt.arch:
        client = binary / ("client-" + arch)
        copy("mcp-pack-" + arch, client)
        client.chmod(0o755)
        if declared_profile:
            profile = profile_archives.get(arch)
            contract.require(isinstance(profile, dict) and
                             profile.get("filename") == f"runtime-no-bdb-{selected_profile.rsplit('-', 1)[-1]}-{arch}.tar.gz" and
                             isinstance(profile.get("sha256"), str) and
                             sums.get(profile["filename"]) == profile["sha256"],
                             f"invalid declared Python runtime profile for {arch}")
            profiled = KIT / profile["filename"]
            contract.require(profiled.is_file() and not profiled.is_symlink(),
                             f"declared Python runtime profile unavailable for {arch}")
            copy(profile["filename"], binary / f"runtime-{arch}.tar.gz")
        else:
            archive = f"runtime-{arch}.tar.gz"
            copy(archive, binary / archive)
    for name in ("Go-LICENSE", "Python-LICENSE"):
        copy("licenses/" + name, out / "licenses" / name)
    upstream_prefix = "licenses/python-build-standalone-20260602/"
    upstream_names = sorted(name for name in sums if name.startswith(upstream_prefix))
    if upstream_names:
        upstream_out = out / "licenses" / "python-build-standalone-20260602"
        upstream_out.mkdir(parents=True, exist_ok=True)
        for name in upstream_names:
            copy(name, upstream_out / Path(name).name)
    if selected_profile == "no-berkeley-db-v2":
        copy("licenses/python-profile-v2-NOTICE.md", out / "licenses/python-profile-v2-NOTICE.md")
    if opt.license:
        shutil.copyfile(opt.license, out / "licenses" / "SERVER-LICENSE")
    source = source_meta
    meta.update(compiler=source["go"], adapter="python", script="server.py", entry=doc["name"],
                runtimeVersion=source["python"], contractFormat=contract.FORMAT, contractSha256=digest,
                implementationSha256=hashlib.sha256(implementation).hexdigest(),
                acceptanceTests=len(doc["acceptance_tests"]))
    if runtime_profile is not None:
        meta["runtimeProfile"] = runtime_profile
    return doc


def check_bundle(folder, meta, catalog, pin):
    doc, digest = contract.load(folder / "bin", pin)
    contract.require(meta.get("contractFormat") == contract.FORMAT and meta.get("contractSha256") == digest
                     and meta.get("acceptanceTests") == len(doc["acceptance_tests"]),
                     "manifest differs from capabilities.json")
    contract.require(contract.same(doc["tools"], catalog), "catalog differs from capabilities.json")
    impl = contract.read_file(folder / "bin" / "implementation.py")
    contract.require(hashlib.sha256(impl).hexdigest() == meta.get("implementationSha256"),
                     "implementation SHA-256 mismatch")
    return digest
