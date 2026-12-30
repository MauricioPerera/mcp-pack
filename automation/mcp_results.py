"""MCP message and content checks shared by the offline verification profiles."""
from base64 import b64decode
from decimal import Decimal
import json


def message(reply):
    """Check IDs before dispatch, including server pings and negative controls."""
    if not isinstance(reply, dict) or reply.get("jsonrpc") != "2.0":
        raise ValueError("Invalid JSON-RPC version")
    if "method" in reply:
        if not isinstance(reply["method"], str) or "result" in reply or "error" in reply:
            raise ValueError("Invalid JSON-RPC request or notification")
    if "id" in reply:
        value = reply["id"]
        # schema_json decodes JSON numbers as int or Decimal, never float.
        if not (type(value) in (str, int) or isinstance(value, Decimal) and value.is_finite()):
            raise ValueError("Invalid JSON-RPC identifier")
    return reply


def pong(identifier):
    """Echo an already validated numeric ID without a float round trip."""
    token = str(identifier) if isinstance(identifier, Decimal) else json.dumps(identifier)
    return '{"jsonrpc":"2.0","id":' + token + ',"result":{}}'


def response(reply, seq, method, negative):
    """Only the outstanding request may supply its result or expected error."""
    if reply.get("id") != seq:
        raise ValueError(f"Unexpected response to {method}")
    if negative and "error" in reply and "result" not in reply:
        error = reply["error"]
        if (not isinstance(error, dict) or error.get("code") not in (-32601, -32602)
                or not isinstance(error.get("message"), str)):
            raise ValueError("Unexpected unknown-tool error")
        return {"isError": True}
    if "error" in reply or not isinstance(reply.get("result"), dict):
        raise ValueError(f"Unexpected response to {method}")
    if negative:
        check_content(reply["result"], expected_error=True)
    return reply["result"]


def reference_text(reply, *, implicit_text=False, validate=None):
    """Validate the entire reference result before decoding its leading text."""
    if reply.get("isError", False) is not False:
        raise ValueError(f"Tool error: {reply}")
    blocks = reply.get("content")
    # Direct, uncatalogued sessions also support the original text-only format.
    if (implicit_text and isinstance(blocks, list) and len(blocks) == 1
            and isinstance(blocks[0], dict) and blocks[0].keys() == {"text"}):
        reply = dict(reply, content=[dict(blocks[0], type="text")])
    (validate or check_content)(reply)
    if not reply["content"] or reply["content"][0]["type"] != "text":
        raise ValueError("Expected leading MCP text")
    return reply["content"][0]["text"]


def _strings(obj, *keys):
    if not all(isinstance(obj.get(key), str) for key in keys):
        raise ValueError(f"Expected MCP string fields {keys}")


def _binary(data):
    try:
        b64decode(data, validate=True)
    except ValueError as exc:
        raise ValueError("Invalid base64 content") from exc


def _resource(resource):
    if not isinstance(resource, dict):
        raise ValueError("Expected embedded MCP resource")
    _strings(resource, "uri")
    if "mimeType" in resource:
        _strings(resource, "mimeType")
    if ("text" in resource) == ("blob" in resource):
        raise ValueError("Expected a text or blob resource")
    if "text" in resource:
        _strings(resource, "text")
    else:
        _strings(resource, "blob")
        _binary(resource["blob"])


def check_content(reply, *, require_link_name=True, expected_error=False):
    """Check the protocol envelope independently of the tool's output schema."""
    if not isinstance(reply, dict):
        raise ValueError("Expected an MCP result object")
    if reply.get("isError", False) is not expected_error:
        if expected_error:
            raise ValueError("Server accepted an unknown tool")
        raise ValueError("tools/call returned isError")
    if "structuredContent" in reply and not isinstance(reply["structuredContent"], dict):
        raise ValueError("Expected an object in structuredContent")
    blocks = reply.get("content")
    if not isinstance(blocks, list):
        raise ValueError("expected MCP content array")
    if not blocks and "structuredContent" not in reply:
        raise ValueError("empty response")
    for block in blocks:
        if not isinstance(block, dict):
            raise ValueError("invalid content block")
        kind = block.get("type")
        if kind == "text":
            _strings(block, "text")
        elif kind in ("image", "audio"):
            _strings(block, "data", "mimeType")
            _binary(block["data"])
        elif kind == "resource":
            _resource(block.get("resource"))
        elif kind == "resource_link":
            _strings(block, "uri")
            if require_link_name or "name" in block:
                _strings(block, "name")
            if "mimeType" in block:
                _strings(block, "mimeType")
        else:
            raise ValueError("unknown MCP content block")
