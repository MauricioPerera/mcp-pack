"""Small MCP stdio server for a single standard-library implementation module."""
from contextlib import redirect_stdout
import hashlib
import json
from pathlib import Path
import sys
import traceback
from types import ModuleType

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import contract


def load_handler(folder, pin):
    path = folder / "implementation.py"
    source = contract.read_file(path)
    if pin is not None:
        contract.require(hashlib.sha256(source).hexdigest() == pin, "implementation SHA-256 mismatch")
    module = ModuleType("implementation")
    module.__file__ = str(path)
    sys.modules[module.__name__] = module
    exec(compile(source, str(path), "exec"), module.__dict__)
    handler = getattr(module, "call", None)
    contract.require(callable(handler), "implementation.py must define call(tool, args)")
    return handler


def error(code, message, **data):
    return {"error": {"code": code, "message": message, **({"data": data} if data else {})}}


def invoke(tool, args, handler):
    try:
        contract.validate_value(tool["inputSchema"], args, "input")
    except ValueError as exc:
        return error(-32602, str(exc), codeName="invalid_input")
    try:
        value = handler(tool["name"], args)
    except ValueError as exc:
        return {"result": {"isError": True, "content": [{"type": "text", "text": str(exc)}]}}
    try:
        contract.validate_value(tool["outputSchema"], value, "output")
        encoded = json.dumps(value, allow_nan=False, ensure_ascii=False, separators=(",", ":"))
    except (ValueError, TypeError) as exc:
        return error(-32603, f"invalid tool output: {exc}")
    return {"result": {"isError": False, "structuredContent": value,
                       "content": [{"type": "text", "text": encoded}]}}


def serve(doc, handler, stdout):
    tools = {t["name"]: t for t in doc["tools"]}
    state = "new"

    def dispatch(request):
        nonlocal state
        method = request.get("method")
        params = request.get("params", {})
        if request.get("jsonrpc") != "2.0" or not isinstance(method, str):
            return error(-32600, "Invalid request")
        if not isinstance(params, dict):
            return error(-32602, "Expected object parameters")
        if method == "ping":
            return {"result": {}}
        if method == "initialize" and state == "new" and "id" in request:
            state = "starting"
            return {"result": {"protocolVersion": contract.PROTOCOL, "capabilities": {"tools": {}},
                               "serverInfo": {"name": doc["name"], "version": doc["version"]},
                               "instructions": doc["purpose"]}}
        if method == "notifications/initialized" and state == "starting" and "id" not in request:
            state = "ready"
            return
        if "id" not in request:
            return
        if state != "ready":
            return error(-32002, "Server not initialized")
        if method == "tools/list":
            return {"result": {"tools": doc["tools"]}}
        if method == "tools/call":
            name = params.get("name")
            if not isinstance(name, str) or name not in tools:
                return error(-32602, "Unknown tool")
            return invoke(tools[name], params.get("arguments", {}), handler)
        return error(-32601, "Method not found")

    for line in sys.stdin:
        try:
            request = contract.loads(line)
        except (ValueError, RecursionError):
            response = error(-32700, "Parse error")
            request = {}
        else:
            if not isinstance(request, dict):
                response = error(-32600, "Invalid request")
                request = {}
            else:
                try:
                    response = dispatch(request)
                except Exception as exc:
                    traceback.print_exc()
                    response = error(-32603, f"implementation failed: {type(exc).__name__}")
                if "id" not in request and isinstance(request.get("method"), str):
                    continue
        print(json.dumps({"jsonrpc": "2.0", "id": request.get("id"), **response}, allow_nan=False),
              file=stdout, flush=True)


if __name__ == "__main__":
    if len(sys.argv) == 3:  # Source tests pin the file inspected by the parent.
        project, digest, implementation = Path(sys.argv[1]), sys.argv[2], None
    else:
        manifest = contract.loads((HERE.parent / "manifest.json").read_text(encoding="utf-8"))
        project, digest, implementation = HERE, manifest["contractSha256"], manifest["implementationSha256"]
    document, _ = contract.load(project, digest)
    with redirect_stdout(sys.stderr):
        serve(document, load_handler(project, implementation), sys.__stdout__)
