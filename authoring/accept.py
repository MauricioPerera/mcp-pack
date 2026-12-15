"""Exercise an implementation or a packed server as a real MCP client."""
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import threading

HERE = Path(__file__).resolve().parent
if __package__:
    from . import contract
else:
    sys.path.insert(0, str(HERE))
    import contract


def check_result(case, response, tool):
    error = case.get("expected_error", {})
    rpc_error = response.get("error", {})
    result = response.get("result", {})
    if error.get("code") == "invalid_input":
        contract.require(rpc_error.get("code") == -32602 and
                         rpc_error.get("data", {}).get("codeName") == "invalid_input",
                         "expected an input schema error")
        message = rpc_error.get("message")
    else:
        contract.require("error" not in response, f"MCP error: {rpc_error.get('message')}")
        content = result.get("content")
        contract.require(isinstance(content, list) and len(content) == 1 and
                         content[0].get("type") == "text", "missing text result")
        message = content[0].get("text")
        if error:
            contract.require(result.get("isError") is True, "expected a tool error")
        else:
            contract.require(result.get("isError") is False, f"unexpected tool error: {message}")
            actual = result.get("structuredContent")
            contract.validate_value(tool["outputSchema"], actual, "output")
            contract.require(contract.same(contract.loads(message), actual), "text and structured output differ")
            if "expected" in case and not contract.same(case["expected"], actual):
                raise ValueError(f"expected {case['expected']!r}, got {actual!r}"[:1000])
    if "message" in error:
        contract.require(message == error["message"], f"unexpected error message: {message!r}")


def session(process, doc, invocation=None):
    def request(method, params, index=None):
        message = {"jsonrpc": "2.0", "method": method, "params": params}
        if index is not None:
            message["id"] = index
        process.stdin.write(json.dumps(message) + "\n")
        process.stdin.flush()
        if index is None:
            return
        raw = process.stdout.readline(32 << 20)
        contract.require(raw.endswith("\n"), f"{method}: missing or oversized response")
        reply = contract.loads(raw)
        contract.require(isinstance(reply, dict) and reply.get("jsonrpc") == "2.0" and
                         type(reply.get("id")) is int and reply["id"] == index and
                         (("error" in reply) != ("result" in reply)), f"{method}: invalid RPC response")
        return reply

    hello = request("initialize", {"protocolVersion": contract.PROTOCOL, "capabilities": {},
                    "clientInfo": {"name": "mcp-pack-accept", "version": "1.0.0"}}, 1).get("result", {})
    contract.require(hello.get("protocolVersion") == contract.PROTOCOL and
                     "tools" in hello.get("capabilities", {}) and
                     hello.get("serverInfo") == {"name": doc["name"], "version": doc["version"]},
                     "initialize: server identity or capabilities differ")
    request("notifications/initialized", {})
    catalog = request("tools/list", {}, 2).get("result", {}).get("tools")
    contract.require(contract.same(catalog, doc["tools"]), "live tools/list differs from capabilities.json")
    tools = {tool["name"]: tool for tool in catalog}
    if invocation is not None:
        name, args = invocation
        contract.require(name in tools, "tool missing from the live catalog")
        contract.validate_value(tools[name]["inputSchema"], args, "input")
        reply = request("tools/call", {"name": name, "arguments": args}, 3)
        check_result({}, reply, tools[name])
        return reply["result"]
    cases = []
    for index, case in enumerate(doc["acceptance_tests"], start=3):
        reply = request("tools/call", {"name": case["tool"], "arguments": case["input"]}, index)
        try:
            check_result(case, reply, tools[case["tool"]])
        except (ValueError, TypeError, AttributeError) as exc:
            cases.append({"id": case["id"], "ok": False, "reason": str(exc)[:1000]})
        else:
            cases.append({"id": case["id"], "ok": True})
    return cases


class FailedCases(ValueError):
    def __init__(self, report):
        self.report = report
        super().__init__(f"{report['failed']} acceptance test(s) failed")


def run(folder, pin=None, *, bundle=False, timeout=60, checks=None, quiet=False, invocation=None):
    folder = Path(folder).resolve()
    project = folder / "bin" if bundle else folder
    doc, digest = contract.load(project, pin)
    if checks is not None:
        # The caller supplies fresh examples. Keep the real identity and live catalog.
        doc = dict(doc, acceptance_tests=checks)
    if bundle:
        cmd = ["sh", str(folder / "mcp"), "serve"]
    else:
        cmd = [sys.executable, "-I", "-B", "-S", str(HERE / "server.py"), str(folder), digest]
    with tempfile.TemporaryDirectory(prefix="accept-") as scratch:
        env = {k: os.environ[k] for k in ("PATH", "SYSTEMROOT") if k in os.environ}
        env.update(HOME=scratch, TMPDIR=scratch, LANG="C.UTF-8", TZ="UTC")
        with subprocess.Popen(cmd, cwd=scratch, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                              text=True, encoding="utf-8", env=env, start_new_session=True) as proc:
            expired = threading.Event()

            def stop():
                if os.name == "posix":
                    try:
                        os.killpg(proc.pid, signal.SIGKILL)
                    except ProcessLookupError:
                        pass
                else:
                    proc.kill()

            def expire():
                expired.set()
                stop()

            timer = threading.Timer(timeout, expire)
            timer.start()
            try:
                results = session(proc, doc, invocation)
                proc.stdin.close()
                contract.require(proc.stdout.read(1) == "", "unexpected data after last response")
                contract.require(proc.wait() == 0, "server exited unsuccessfully")
            finally:
                timer.cancel()
                timer.join()
                if proc.poll() is None:
                    stop()
                if expired.is_set():
                    raise TimeoutError("MCP acceptance session timed out")
    contract.load(project, digest)
    if invocation is not None:
        return results
    cases = results
    failed = sum(not case["ok"] for case in cases)
    report = {"ok": not failed, "contractSha256": digest, "protocol": contract.PROTOCOL,
              "passed": len(cases) - failed, "failed": failed, "cases": cases}
    if not quiet:
        print(json.dumps(report, ensure_ascii=False), flush=True)
    if failed:
        raise FailedCases(report)
    return report


if __name__ == "__main__":
    try:
        meta = contract.loads((HERE.parent / "manifest.json").read_text(encoding="utf-8"))
        run(HERE.parent, meta["contractSha256"], bundle=True)
    except (OSError, ValueError) as exc:
        sys.exit(f"accept: {exc}")
