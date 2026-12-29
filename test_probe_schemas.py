"""Persistence must exercise the same constraints as the generated session."""
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from automation import generated, records, verify_native
from automation.tool_schemas import schema_json, schemas
from test_persistence import tools


def catalog(items, number):
    return json.dumps(items).replace('"NUMBER"', number)


def required(tool, name, rule):
    schema = tool["inputSchema"]
    schema.setdefault("required", []).append(name)
    schema.setdefault("properties", {})[name] = rule


def native_plan(raw):
    """Use the real catalog loader, while stubbing the runtime and CLI checks."""
    _, end = json.JSONDecoder().raw_decode(raw, 1)
    replies = [b'{"ok":true,"tools":2,"protocol":"v"}', b'put\nlist\n',
               raw[1:end].encode(), raw[end + 1:-1].encode()]
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "manifest.json").write_text("{}", encoding="utf8")
        (root / "catalog.json").write_text(raw, encoding="utf8")
        with (patch.object(verify_native.os, "geteuid", return_value=1, create=True),
              patch.object(verify_native, "Path") as path, patch.object(Path, "symlink_to"),
              patch.object(verify_native, "check_target"),
              patch.object(verify_native, "subprocess") as runtime,
              patch.object(verify_native, "session", return_value=schemas(schema_json(raw))),
              patch.object(records, "Records", return_value=SimpleNamespace(plan=None)) as init,
              redirect_stdout(io.StringIO())):
            path.return_value.read_text.return_value = "a\nb\nlo: 0\n"
            runtime.check_output.side_effect = replies
            runtime.Popen.return_value.__enter__.return_value.wait.return_value = 0
            verify_native.verify(root, "amd64", root, "generic")
            loaded = init.call_args.args[0]
    return records.Records(loaded).plan


def simulate(raw, *, number="1", created="0", calls=None):
    items = schema_json(raw)
    generated.check_schemas(items)
    probe = records.Records(items)
    if not probe.plan:
        raise AssertionError("eligible pair omitted")
    stores = {"original": [], "empty": []}

    def replies(stream, db):
        yield '{"jsonrpc":"2.0","id":1,"result":{"protocolVersion":"v","capabilities":{"tools":{}}}}'
        yield '{"jsonrpc":"2.0","id":2,"result":{"tools":' + raw + '}}'
        for seq in range(3, 40):
            line = stream.getvalue().splitlines()[-1]
            msg = schema_json(line)
            assert msg["id"] == seq and msg["method"] == "tools/call"
            name, args = msg["params"]["name"], msg["params"]["arguments"]
            if calls is not None:
                calls.append((name, args))
            if name == "put":
                # Echo JSON-native data while retaining the exact wire values in calls.
                db.append(dict(json.loads(line)["params"]["arguments"], id="ID"))
            data = {"items": list(db), "n": "NUMBER", "id": "ID"}
            result = {"content": [], "structuredContent": data}
            yield catalog(dict(jsonrpc="2.0", id=seq, result=result), number).replace('"ID"', created)

    with redirect_stdout(io.StringIO()):
        for callback, folder in probe.sessions():
            stream = io.StringIO()
            proc = SimpleNamespace(stdin=stream, stdout=replies(stream, stores[folder]))

            def checked(invoke, found, resources):
                probe.check_live(found)
                callback(invoke, resources)

            verify_native.session(proc, "v", "persistence", expected=schemas(items), probe=checked)
    assert len(stores["original"]) == 3 and not stores["empty"]
    return probe


class ProbeSchemas(unittest.TestCase):
    def test_unrepresentable_writer_is_not_reintroduced_by_the_catalog_loader(self):
        writer, reader = tools()
        required(writer, "n", {"const": "NUMBER"})
        raw = catalog([writer, reader], "1.000000000000000000001")
        self.assertFalse(generated.cases(schema_json(raw)[0])[0])
        self.assertIsNone(native_plan(raw))

    def test_tiny_step_survives_the_catalog_loader(self):
        writer, reader = tools()
        required(reader, "n", {"type": "number", "multipleOf": "NUMBER"})
        self.assertIsNotNone(native_plan(catalog([writer, reader], "1e-500")))

    def test_exact_marked_calls_and_live_validation(self):
        writer, reader = tools()
        required(writer, "n", {"const": "NUMBER"})
        required(reader, "n", {"type": "number", "multipleOf": "NUMBER"})
        calls = []
        probe = simulate(catalog([writer, reader], "0.1"), calls=calls)
        self.assertEqual(len(probe.snapshots), 3)
        self.assertEqual({args["n"] for _, args in calls}, {schema_json("0.1")})

    def test_rounded_response_does_not_pass(self):
        for index in (0, 1):
            pair = tools()
            pair[index]["outputSchema"] = {"type": "object", "properties": {"n": {"const": 1}}}
            with self.subTest(index=index), self.assertRaisesRegex(ValueError, "outputSchema"):
                simulate(json.dumps(pair), number="1.000000000000000000001")

    def test_probe_can_check_extreme_output(self):
        pair = tools()
        pair[0]["outputSchema"] = {"type": "object", "properties": {"n": {"multipleOf": "NUMBER"}}}
        self.assertEqual(len(simulate(catalog(pair, "1e-4097")).snapshots), 3)

    def test_derived_lookup_uses_the_returned_integer(self):
        writer, reader = tools()
        lookup = dict(reader, name="get", inputSchema={"type": "object"})
        required(lookup, "id", {"type": "integer"})
        calls = []
        simulate(json.dumps([writer, reader, lookup]), created="9007199254740993.0", calls=calls)
        ids = [args["id"] for name, args in calls if name == "get"]
        self.assertEqual(ids, [9007199254740993] * 9)

    def test_inexact_id_is_never_forwarded(self):
        writer, reader = tools()
        lookup = dict(reader, name="get", inputSchema={"type": "object"})
        required(lookup, "id", {"type": "number"})
        calls = []
        with self.assertRaises(ValueError):
            simulate(json.dumps([writer, reader, lookup]), created="1.000000000000000000001", calls=calls)
        self.assertNotIn("get", [name for name, _ in calls])

    def test_nonuniform_or_restricted_arrays_do_not_force_grouping(self):
        text = {"type": "string"}
        for prop in ({"prefixItems": [text], "items": False},
                     {"prefixItems": [text], "items": text},
                     {"items": [text], "additionalItems": False},
                     {"items": True}, {"items": text, "maxItems": 1},
                     {"items": {"type": "string", "pattern": "^probe|^sample$"}}):
            with self.subTest(prop=prop):
                writer, reader = tools()
                if isinstance(prop["items"], list):
                    writer["inputSchema"]["$schema"] = "http://json-schema.org/draft-07/schema#"
                required(writer, "tags", {"type": "array", **prop})
                probe = simulate(json.dumps([writer, reader]))
                self.assertIsNone(probe.tag)
                self.assertEqual(len(probe.snapshots), 3)

    def test_boolean_subschemas_and_string_arrays(self):
        strings = {"type": "array", "items": {"type": "string"}}
        for prop, grouped in ((False, False), (True, False), ({"anyOf": [False, True]}, False),
                              (strings, True), ({"oneOf": [False, strings]}, True)):
            with self.subTest(prop=prop):
                writer, reader = tools()
                writer["inputSchema"]["properties"]["labels"] = prop
                probe = simulate(json.dumps([writer, reader]))
                self.assertEqual(probe.tag, "labels" if grouped else None)
                self.assertEqual(len(probe.snapshots), 3)
