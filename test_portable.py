"""Linux integration checks. Run in an offline network namespace if available."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile


def check_bundle(root, work):
    root = root.resolve()
    kind = json.loads((root / "manifest.json").read_text())["adapter"]
    env = {"PATH": str(work), "TMPDIR": str(work), "HOME": str(work),
           "LANG": "C.UTF-8", "TZ": "UTC", "DISABLE_THOUGHT_LOGGING": "true"}
    command = [str(root / "mcp")]

    def run(*args):
        return subprocess.check_output([*command, *args], env=env, text=True, timeout=60)

    status = json.loads(run("test"))
    assert status["ok"]
    print(status, flush=True)
    if kind == "python":
        name = "convert_time"
        args = {"source_timezone": "UTC", "time": "12:00", "target_timezone": "Asia/Tokyo"}
    else:
        assert kind == "node"
        name = "sequentialthinking"
        args = {"thought": "Registro A", "thoughtNumber": 1,
                "totalThoughts": 2, "nextThoughtNeeded": True}
    assert name in run("list").splitlines()
    assert json.loads(run("describe", name))["name"] == name
    result = json.loads(subprocess.check_output(
        [str(root / "tools" / name), json.dumps(args)], env=env, text=True, timeout=60))
    assert not result.get("isError"), result
    payload = json.loads(result["content"][0]["text"])
    print(payload, flush=True)
    if kind == "python":
        assert "T21:00" in payload["target"]["datetime"], payload
    else:
        assert payload["thoughtHistoryLength"] == 1

    with subprocess.Popen([*command, "serve"], env=env, text=True, stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE) as proc:
        def send(method, params, seq=None):
            message = {"jsonrpc": "2.0", "method": method, "params": params}
            if seq is not None:
                message["id"] = seq
            print(json.dumps(message), file=proc.stdin, flush=True)
            if seq is None:
                return
            for line in proc.stdout:
                reply = json.loads(line)
                if reply.get("id") == seq:
                    return reply["result"]
            raise RuntimeError("Unexpected EOF")

        send("initialize", {"protocolVersion": "2025-11-25", "capabilities": {},
                            "clientInfo": {"name": "pack-check", "version": "1"}}, 1)
        send("notifications/initialized", {})
        for i in (1, 2):
            if kind == "node" and i == 2:
                args.update(thought="Registro B", thoughtNumber=2, nextThoughtNeeded=False)
            response = send("tools/call", {"name": name, "arguments": args}, i + 1)
            assert not response.get("isError"), response
            if kind == "node":
                assert json.loads(response["content"][0]["text"])["thoughtHistoryLength"] == i
        proc.stdin.close()
        assert proc.wait(timeout=15) == 0
    assert not list(work.glob("mcp-pack-*")), "temporary extraction left behind"
    print("OK", kind, "CLI and persistent stdio session", flush=True)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as name:
        directory = Path(name)
        for binary in ["sh", "dirname", "uname"]:
            (directory / binary).symlink_to("/usr/bin/" + binary)
        for bundle in sys.argv[1:]:
            check_bundle(Path(bundle), directory)
