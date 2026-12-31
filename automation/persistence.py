"""Offline write/read/restart probes inferred from the MCP catalog."""
from copy import deepcopy
import json
from pathlib import PurePosixPath
import re
import secrets
import tarfile

if __package__:
    from . import generated
    from .tool_schemas import literal, schema_json
else:
    import generated
    from tool_schemas import literal, schema_json


def storage_variable(root, manifest, arch):
    """Look only in the bundled application, never evaluate its configuration."""
    kind = manifest.get("adapter")
    if kind not in ("node", "python"):
        return None
    names = set()
    with tarfile.open(root / "bin" / f"runtime-{arch}.tar.gz", "r:gz") as archive:
        script = manifest["script"]
        if kind == "node":
            prefix = str(PurePosixPath(script).parent) + "/"
        else:
            entry = archive.extractfile(script).read(8192)
            module = re.search(rb"(?:import_module|run_module)\(['\"](\w+)", entry)
            if not module:
                return None
            prefix = "python/lib/python3.12/site-packages/" + module[1].decode()
        remaining = 4_000_000
        for item in archive:
            if not item.isfile() or not item.name.endswith((".js", ".mjs", ".cjs", ".py")):
                continue
            if not item.name.startswith(prefix) or item.size > remaining:
                continue
            remaining -= item.size
            source = archive.extractfile(item).read().decode("utf8", "replace")
            names.update(re.findall(
                r"""(?:process\.env\.|(?:process\.env|os\.environ)\[['"]|(?:os\.getenv|os\.environ\.get)\(['"])([A-Z][A-Z0-9_]+)\b""",
                source))
    keys = [key for key in names if re.fullmatch(
        r"(?:[A-Z0-9]+_)*(?:DB|DATABASE|DATA|STATE|STORAGE|STORE|MEMORY|SQLITE)(?:_FILE_PATH|_FILE|_PATH|_DIR)", key)]
    return keys[0] if len(keys) == 1 else None


def environment(base, directory, variable):
    directory.mkdir(exist_ok=True)
    env = dict(base, HOME=str(directory), XDG_DATA_HOME=str(directory / "data"),
               XDG_STATE_HOME=str(directory / "state"))
    if variable:
        env[variable] = str(directory if variable.endswith("_DIR") else directory / "records")
    return env


def mark(value, token):
    if isinstance(value, dict):
        return {k: mark(v, token) for k, v in value.items()}
    if isinstance(value, list):
        return [mark(v, token) for v in value]
    return token if value == "sample" else value


def arguments_for(tool, args):
    """Return the bounded, JSON-native message only when it satisfies the schema."""
    native = generated.wire_arguments(args)
    if not isinstance(native, dict) or generated.sensitive_fields(native):
        return None
    check = generated.validator(tool["inputSchema"], exact=True)
    return native if check.is_valid(generated.schema_numbers(native)) else None


def checked_call(tool, args, invoke):
    """Recheck the actual message after binding markers, labels and stored IDs."""
    native = arguments_for(tool, args)
    if native is None:
        raise ValueError(f"Invalid persistence arguments for {tool['name']}")
    reply = invoke(tool["name"], native)
    # Local resource callbacks may expose just the URI. The stdio reader
    # checks the full ResourceLink before passing it to a persistence probe.
    generated.check_result(tool, reply, require_link_name=False)
    return generated.schema_numbers(reply)


def lookup_call(tool, key, value, invoke):
    """A generated fallback example cannot stand in for the observed identifier."""
    choices, _ = generated.cases(tool, identifiers={key: value})
    for args in choices:
        if key in args and literal(generated.schema_numbers(args[key])) == literal(value):
            return checked_call(tool, args, invoke)
    raise ValueError(f"Invalid persistence arguments for {tool['name']}")


def live_tool(live, tool):
    current = live.get(tool["name"])
    if current is None or literal(current.get("annotations")) != literal(tool.get("annotations")):
        raise ValueError("Persistence tool contract changed")
    return current


def decoded(text):
    try:
        return generated.schema_numbers(schema_json(text))
    except (ValueError, RecursionError):
        return text


def payload(reply):
    if "structuredContent" in reply:
        return reply["structuredContent"]
    return [decoded(b["text"]) if b["type"] == "text" else b for b in reply["content"]]


def has_marker(value, token):
    """An observation needs a complete JSON value, never a key or substring."""
    if isinstance(value, dict):
        return any(has_marker(child, token) for child in value.values())
    if isinstance(value, list):
        return any(has_marker(child, token) for child in value)
    return value == token


def mentions_marker(value, token):
    """Even a partial echo makes an absence check or acknowledgement suspect."""
    return token in json.dumps(value, default=str)


def plan(tools, token, *, markers=()):
    writer = None
    readers = []
    for tool in tools:
        hints = generated.hints_for(tool)
        examples, _ = generated.cases(tool)
        if not examples:
            continue
        args = examples[0]
        marked = arguments_for(tool, mark(args, token))
        if marked is None:
            continue
        if hints.get("readOnlyHint") is True:
            # An invented record identifier cannot establish absence before creation.
            if not generated.is_lookup(tool):
                readers.append((tool, marked))
        elif (writer is None and hints.get("readOnlyHint") is False and marked != args
              and hints.get("destructiveHint") is False and hints.get("openWorldHint") is False
              and all(arguments_for(tool, mark(args, other)) is not None
                      for other in markers if other != token)):
            writer = (tool, marked)
    if writer and readers:
        return writer, sorted(readers, key=lambda pair: len(pair[1]))[:6]
    return None


class Probe:
    def __init__(self, tools, *, token=None, markers=()):
        self.token = token or "probe" + secrets.token_hex(10)
        self.plan = deepcopy(plan(tools, self.token, markers=markers))
        self.reader = None
        self.uri = None

    def sessions(self):
        return ((self.write, "original"), (self.reopen, "original"),
                (self.control, "empty"), (self.recover, "original"))

    def recover(self, invoke, resources=None):
        if not self.present(invoke, resources):
            raise ValueError("Original marker missing after negative control")
        print("Persistence recovered from original storage after negative control",
              self.read_method(), self.token, flush=True)

    def check_live(self, tools):
        live = {tool["name"]: tool for tool in tools}
        writer, readers = self.plan
        for tool, args in [writer, *readers]:
            current = live_tool(live, tool)
            if arguments_for(current, args) is None:
                raise ValueError("Persistence tool contract changed")

    def contains(self, pair, invoke, *, absence_check=False, observe=None):
        tool, args = pair
        result = checked_call(tool, args, invoke)
        self.observed = payload(result)
        if observe:
            observe(self.view(pair), self.observed)
        if absence_check:
            return mentions_marker(self.observed, self.token)
        return has_marker(self.observed, self.token)

    def read_resource(self, resources, uri):
        self.observed = [decoded(text) for text in resources(uri)]
        return has_marker(self.observed, self.token)

    def read_method(self):
        return "resources/read" if self.uri else self.reader[0]["name"]

    def view(self, pair=None):
        """Only identical resources or identical tool requests share a view."""
        if pair is None and self.uri is not None:
            return self.uri
        tool, args = pair or self.reader
        return tool["name"], literal(args)

    def same_reader(self, other):
        return self.view() == other.view()

    def present(self, invoke, resources):
        if self.uri is None:
            return self.contains(self.reader, invoke)
        if resources is None:
            raise ValueError("Missing resource capability after restart")
        if self.uri not in resources():
            return False
        return self.read_resource(resources, self.uri)

    def write(self, invoke, resources=None, *, observe=None):
        writer, readers = self.plan
        # Establish absence first. An echo of a search argument is not storage.
        available = [pair for pair in readers
                     if not self.contains(pair, invoke, absence_check=True, observe=observe)]
        if not available:
            raise ValueError("No unambiguous baseline for persistence")
        before = resources() if resources else set()
        tool, args = writer
        reply = checked_call(tool, args, invoke)
        self.created = payload(reply)
        self.reader = next((pair for pair in available if self.contains(pair, invoke, observe=observe)), None)
        if not self.reader and resources:
            # Only follow links returned by this write and newly listed by the server.
            added = resources() - before
            links = [b.get("uri") for b in reply["content"] if b["type"] == "resource_link"]
            for uri in links[:8]:
                if uri in added and self.read_resource(resources, uri):
                    self.uri = uri
                    if observe:
                        observe(self.view(), self.observed)
                    break
        if not self.reader and not self.uri:
            raise ValueError("Write was not observable through a generated read")
        print("Persistence baseline absent -> present", writer[0]["name"], self.read_method(),
              self.token, flush=True)

    def reopen(self, invoke, resources=None):
        if not self.present(invoke, resources):
            raise ValueError("Persistent data missing after server restart")
        print("Persistence recovered after restart", self.token, flush=True)

    def control(self, invoke, resources=None):
        if self.uri and (resources is None or self.uri in resources()):
            raise ValueError("Expected resource absent in fresh storage")
        if not self.uri and self.contains(self.reader, invoke, absence_check=True):
            raise ValueError("Marker also visible in empty storage")
        print("Persistence negative control: absent in fresh storage", flush=True)
