"""Run the staged Linux bundle on its actual target CPU, without invoking arbitrary tools."""
import json
from time import monotonic
import os
from pathlib import Path
import platform
import struct
import subprocess
import sys
import tarfile
import tempfile

if __package__:
    from . import dot_cases
    from .tool_schemas import schema_json, schemas
else:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import dot_cases
    from tool_schemas import schema_json, schemas

TARGETS = {"amd64": ("x86_64", 62), "arm64": ("aarch64", 183)}
RUNTIMES = {"python": "python/bin/python3.12", "node": "node"}


def check_elf(stream, arch):
    header = stream.read(20)
    if (len(header) != 20 or header[:6] != b"\x7fELF\x02\x01"
            or struct.unpack_from("<H", header, 18)[0] != TARGETS[arch][1]):
        raise ValueError(f"Expected Linux {arch} executable")


def check_target(root, arch, manifest):
    if sys.platform != "linux" or platform.machine() != TARGETS[arch][0]:
        raise ValueError(f"Expected Linux {arch}, got {sys.platform} {platform.machine()}")
    if sorted(manifest["architectures"]) != sorted(TARGETS):
        raise ValueError("Both Linux architectures must be included")
    binaries = root / "bin"
    with (binaries / f"client-{arch}").open("rb") as stream:
        check_elf(stream, arch)
    adapter = manifest.get("adapter")
    if adapter:
        with tarfile.open(binaries / f"runtime-{arch}.tar.gz", "r:gz") as archive:
            member = archive.getmember(RUNTIMES[adapter])
            if not member.isfile():
                raise ValueError("Missing runtime executable")
            with archive.extractfile(member) as stream:
                check_elf(stream, arch)
    else:
        with (binaries / f"server-{arch}").open("rb") as stream:
            check_elf(stream, arch)


def session(proc, protocol, profile="generic", restart=False, expected=None, probe=None):
    if profile == "generated":
        if __package__:
            from . import generated
        else:
            import generated

    def send(message):
        print(json.dumps({"jsonrpc": "2.0", **message}), file=proc.stdin, flush=True)

    def request(seq, method, params, negative=False):
        send({"id": seq, "method": method, "params": params})
        exact_call = method == "tools/call" and (profile == "persistence" or
                                                 (profile == "generated" and probe is None))
        decode = schema_json if method == "tools/list" or exact_call else json.loads
        for line in proc.stdout:
            reply = decode(line)
            if reply.get("jsonrpc") != "2.0":
                raise ValueError("Invalid JSON-RPC version")
            if "method" in reply:
                if "id" not in reply:
                    continue
                if reply["method"] == "ping":
                    send({"id": json.loads(line)["id"], "result": {}})
                    continue
                raise ValueError("Unsupported server request")
            if negative and reply.get("id") == seq and "error" in reply:
                if reply["error"].get("code") not in (-32601, -32602):
                    raise ValueError("Unexpected unknown-tool error")
                return {"isError": True}
            if reply.get("id") != seq or "error" in reply:
                raise ValueError(f"Unexpected response to {method}")
            if method == "tools/list":
                page = reply.get("result")
                if not isinstance(page, dict) or not isinstance(page.get("tools"), list):
                    raise ValueError("Expected a tools array in every tools/list page")
                if "nextCursor" in page and not isinstance(page["nextCursor"], str):
                    raise ValueError("Invalid tools/list cursor")
                if page["tools"]:
                    definitions = schemas(page["tools"])
                    if actual.keys() & definitions.keys():
                        raise ValueError("Invalid or duplicate tool name")
                    if profile == "generated":
                        generated.check_schemas(page["tools"])
                    actual.update(definitions)
                if probe is not None and profile != "persistence":  # Generic callbacks use native JSON.
                    return json.loads(line)["result"]
            return reply["result"]
        raise RuntimeError(f"Server exited during {method}")

    hello = request(1, "initialize", {"protocolVersion": protocol, "capabilities": {},
                                     "clientInfo": {"name": "native-check", "version": "1"}})
    if hello["protocolVersion"] != protocol or "tools" not in hello["capabilities"]:
        raise ValueError("Protocol or tools capability mismatch")
    send({"method": "notifications/initialized"})
    found, actual, cursors, params = [], {}, set(), {}
    for i in range(1000):
        page = request(i + 2, "tools/list", params)
        found.extend(page["tools"])
        cursor = page.get("nextCursor")
        if not cursor:
            if not actual:
                raise ValueError("Expected a nonempty tool catalog")
            if expected is not None and actual != expected:
                raise ValueError("Live stdio tool names or schemas differ from catalog.json")
            seq = i + 2

            def call(name, **arguments):
                nonlocal seq
                if name not in actual:
                    raise ValueError(f"Missing tool {name}")
                seq += 1
                reply = request(seq, "tools/call", {"name": name, "arguments": arguments})
                if reply.get("isError", False) is not False:
                    raise ValueError(f"Tool error: {reply}")
                data = json.loads(reply["content"][0]["text"])
                print("tools/call", name, arguments, data, flush=True)
                return data

            def invoke(name, arguments):
                nonlocal seq
                if name not in actual:
                    raise ValueError("Tool missing after restart")
                seq += 1
                return request(seq, "tools/call", {"name": name, "arguments": arguments})

            if probe:
                def resources(uri=None):
                    nonlocal seq
                    if uri is not None:
                        seq += 1
                        result = request(seq, "resources/read", {"uri": uri})
                        return [item["text"] for item in result["contents"]
                                if item["uri"] == uri and isinstance(item.get("text"), str)]
                    params, uris = {}, set()
                    for _ in range(32):
                        seq += 1
                        result = request(seq, "resources/list", params)
                        uris.update(item["uri"] for item in result["resources"])
                        if not result.get("nextCursor"):
                            return uris
                        params = {"cursor": result["nextCursor"]}
                    raise ValueError("Too many resource pages")

                probe(invoke, found, resources if "resources" in hello["capabilities"] else None)
            elif profile == "generated":
                generated.exercise(found, invoke)
                missing = "mcp_pack_missing_tool"
                while missing in actual:
                    missing += "_"
                rejected = request(seq + 1, "tools/call", {"name": missing, "arguments": {}}, True)
                if rejected.get("isError") is not True:
                    raise ValueError("Server accepted an unknown tool")
                print("PASS unknown tool rejected", flush=True)
            elif profile in ("time", "legacy"):
                dot_cases.time_cases(call, profile == "legacy")
            elif profile == "node":
                dot_cases.history(call, restart)
            elif profile != "generic":
                raise ValueError("Unknown test profile")
            return actual
        if cursor in cursors:
            raise ValueError("Repeated tools/list cursor")
        cursors.add(cursor)
        params = {"cursor": cursor}
    raise ValueError("Too many catalog pages")


def verify(root, arch, work, profile):
    if os.geteuid() == 0:
        raise RuntimeError("Expected an unprivileged runner")
    devices = {line.split(":")[0].strip() for line in Path("/proc/net/dev").read_text().splitlines()[2:]}
    if devices != {"lo"}:
        raise RuntimeError(f"Expected isolated network: {devices}")
    print("Offline interfaces:", devices, flush=True)
    start = monotonic()
    manifest = json.loads((root / "manifest.json").read_text())
    check_target(root, arch, manifest)
    catalog = schema_json((root / "catalog.json").read_text())
    expected = schemas(catalog)
    for name in ("sh", "uname", "dirname"):
        (work / name).symlink_to("/usr/bin/" + name)
    env = {"PATH": str(work), "HOME": str(work), "TMPDIR": str(work),
           "LANG": "C.UTF-8", "TZ": "UTC", "DISABLE_THOUGHT_LOGGING": "true"}
    cmd = [str(root / "mcp")]
    status = json.loads(subprocess.check_output(cmd + ["test"], cwd=root, env=env, timeout=90))
    if status.get("ok") is not True or status["tools"] != len(expected):
        raise ValueError("CLI self-test or tool count mismatch")
    print("MCP test", status, "runtime", manifest.get("runtimeVersion"), flush=True)

    def cli(*args):
        return subprocess.check_output(cmd + list(args), cwd=root, env=env, timeout=90)

    if "contractSha256" in manifest:
        report = json.loads(cli("accept"))
        if (report.get("ok") is not True or report.get("failed") != 0 or not report.get("passed")
                or report["passed"] != manifest["acceptanceTests"]
                or report["contractSha256"] != manifest["contractSha256"]):
            raise ValueError("Declarative acceptance proof differs from manifest")
        print("MCP acceptance", report, flush=True)

    names = cli("list").decode().splitlines()
    if len(names) != len(expected) or set(names) != set(expected):
        raise ValueError("CLI list mismatch")
    for name in names:
        if schemas([schema_json(cli("describe", name))]) != {name: expected[name]}:
            raise ValueError(f"CLI schema mismatch for {name}")
    print("CLI list and describe", names, flush=True)
    sessions = [("generated", False)]
    if profile != "generic":
        sessions.append((profile, False))
    if profile == "node":
        sessions.append((profile, True))

    def run(suite, restart, environment, probe=None, cwd=root):
        with subprocess.Popen(cmd + ["serve"], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                              text=True, env=environment, cwd=cwd) as proc:
            try:
                actual = session(proc, status["protocol"], suite, restart, expected, probe)
                proc.stdin.close()
                if proc.wait(timeout=20) != 0:
                    raise RuntimeError("Non-zero exit after closing stdin")
                print("Clean exit 0, pid =", proc.pid, "restart =", restart, flush=True)
                return actual
            finally:
                if proc.poll() is None:
                    proc.kill()

    for suite, restart in sessions:
        actual = run(suite, restart, env)

    if __package__:
        from . import persistence, records
    else:
        import persistence, records
    probe = records.Records(catalog)
    if probe.plan:
        variable = persistence.storage_variable(root, manifest, arch)
        print("Persistence storage:", variable or "isolated HOME and working directory", flush=True)
        for index, (callback, folder) in enumerate(probe.sessions(), 1):
            print("Persistence session", index, callback.__name__, folder, flush=True)
            directory = work / folder
            isolated = persistence.environment(env, directory, variable)
            with tempfile.TemporaryDirectory(dir=work) as scratch:
                isolated["TMPDIR"] = scratch
                def checked(invoke, found, resources):
                    probe.check_live(found)
                    callback(invoke, resources)

                run("persistence", callback != probe.write, isolated, checked, directory)
        print("PASS persistence", arch, "four clean processes", flush=True)
    else:
        print("SKIP persistence: no eligible writer with marker and reader", flush=True)
    print(f"Elapsed {monotonic() - start:.2f}s")
    if list(work.glob("mcp-pack-*")):
        raise RuntimeError("Runtime directories left behind")
    print(f"PASS Linux {arch} ({platform.machine()}) MCP {status['protocol']} "
          f"tools={len(actual)} CLI + stdio + clean shutdown", flush=True)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as directory:
        verify(Path(sys.argv[1]).resolve(), sys.argv[2], Path(directory), sys.argv[3])
