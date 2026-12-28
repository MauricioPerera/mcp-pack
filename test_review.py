"""Independent follow-up checks for shutdown, schema signatures and portable memory."""
from contextlib import redirect_stdout
from copy import deepcopy
import io
import json
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

from authoring import memory
from automation import verify_native
import pack
import test_memory


class Shutdown(unittest.TestCase):
    @unittest.skipUnless(sys.platform == "linux" and platform.machine() in ("x86_64", "aarch64"),
                         "requires a portable Linux client")
    def test_notification_after_stdin_eof(self):
        arch = {"x86_64": "amd64", "aarch64": "arm64"}[platform.machine()]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            binary = root / "bin"
            binary.mkdir()
            client = binary / ("client-" + arch)
            shutil.copyfile(pack.ROOT / "portable" / ("mcp-pack-" + arch), client)
            client.chmod(0o755)
            pack.write(binary / ("server-" + arch), """#!/usr/bin/env python3
import json, sys, time
for line in sys.stdin:
    msg = json.loads(line)
    if "id" not in msg:
        continue
    result = {"tools": []}
    if msg["method"] == "initialize":
        result = {"protocolVersion": "2025-11-25", "capabilities": {"tools": {}}}
    print(json.dumps(dict(jsonrpc="2.0", id=msg["id"], result=result)), flush=True)
time.sleep(0.02)
print(json.dumps(dict(jsonrpc="2.0", method="notifications/message",
                      params={"level":"info","data":"bye"})), flush=True)
sys.exit(int(sys.argv[1]))""", True)
            for code in (0, 17):
                with self.subTest(code=code):
                    pack.save(root / "manifest.json", {"args": [str(code)]})
                    proc = subprocess.run([client, "test"], capture_output=True, text=True, timeout=5)
                    self.assertEqual(proc.returncode, code, proc.stderr)
                    self.assertNotIn("BrokenPipe", proc.stderr)
                    if code:
                        self.assertEqual(proc.stdout, "")
                    else:
                        self.assertTrue(json.loads(proc.stdout)["ok"])


class SchemaChecks(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        (self.root / "tools").mkdir()
        pack.save(self.root / "manifest.json", {"transport": "stdio"})

    def verify(self, stored, live):
        pack.save(self.root / "catalog.json", stored)
        pack.write(self.root / "SHA256SUMS", "\n".join(
            f"{digest}  {name}" for name, digest in pack.checksums(self.root).items()))
        with patch.object(pack, "probe", side_effect=[json.dumps(live), '{"ok":true}']), \
                redirect_stdout(io.StringIO()):
            pack.verify_bundle(self.root, None)

    def compare(self, left, right, equal):
        for side in ("inputSchema", "outputSchema"):
            with self.subTest(side=side):
                a, b = ([{"name": "demo", "inputSchema": {}, side: schema}] for schema in (left, right))
                self.assertEqual(verify_native.schemas(a) == verify_native.schemas(b), equal)
                if equal:
                    self.verify(a, b)
                else:
                    with self.assertRaises(ValueError):
                        self.verify(a, b)

    def test_literal_json_types(self):
        for a, b in ((True, 1), (False, 0.0), ({"x": [True]}, {"x": [1]})):
            for key in ("const", "enum"):
                with self.subTest(value=a, key=key):
                    def schema(value):
                        return {"properties": {"mode": {key: [value] if key == "enum" else value}}}
                    self.compare(schema(a), schema(b), False)
        self.compare({"const": 1}, {"const": 1.0}, True)

    def test_descriptions_and_required_in_subschemas(self):
        for key in ("if", "then", "else", "contains", "propertyNames", "unevaluatedItems",
                    "unevaluatedProperties", "contentSchema", "dependentSchemas", "prefixItems"):
            with self.subTest(key=key):
                def wrap(value):
                    if key == "dependentSchemas":
                        return {key: {"description": value}}
                    if key == "prefixItems":
                        return {key: [value]}
                    return {key: value}
                source = {"description": "before", "required": ["x", "y"]}
                self.compare(wrap(source), wrap({"description": "after", "required": ["y", "x"]}), True)
                self.compare(wrap(source), wrap({"required": ["x"]}), False)

    def test_literal_keys_are_not_annotations(self):
        for key in ("description", "required", "then"):
            left = {"const": {key: ["a", "b"]}}
            right = deepcopy(left)
            right["const"][key].reverse()
            self.compare(left, right, False)
        self.compare({"properties": {"x": True}}, {"properties": {"x": False}}, False)

    def test_malformed_schema_never_produces_shortcuts(self):
        for schema in ({"properties": []}, {"properties": {"x": None}}, {"required": ["x", "x"]},
                       {"allOf": {}}, {"anyOf": []}, {"then": 1}, {"contains": [False]},
                       {"dependentRequired": {"x": ["y", "y"]}}, {"type": "invalid"}):
            tools = [{"name": "bad", "inputSchema": schema}]
            for check in (lambda: verify_native.schemas(tools), lambda: self.verify(tools, tools),
                          lambda: pack.wrappers(self.root, tools)):
                with self.subTest(schema=schema, check=check.__code__.co_firstlineno):
                    with self.assertRaises(ValueError):
                        check()
                    self.assertFalse(list((self.root / "tools").iterdir()))


class KitChecks(unittest.TestCase):
    def setUp(self):
        self.f = test_memory.Memory()
        self.addCleanup(self.f.doCleanups)
        self.f.setUp()
        self.sums = self.f.kit / "SHA256SUMS"
        self.f.rehash(self.f.kit)

    def test_manifest_is_required_and_unambiguous(self):
        original = self.sums.read_bytes()
        for data in (None, original + original, original.replace(b"mcp-pack-amd64", b"other")):
            with self.subTest(data=data is None):
                if data is None:
                    self.sums.unlink()
                else:
                    self.sums.write_bytes(data)
                with self.assertRaises(ValueError):
                    memory.save(self.f.other, [self.f.info])
                with tempfile.TemporaryDirectory() as tmp, self.assertRaises(ValueError):
                    memory.restore(self.f.entry, self.f.obj, Path(tmp) / "bad", pack.verify_files)

    def test_mislabeled_legacy_client_with_matching_package(self):
        f = self.f
        legacy = f.kit / "mcp-pack-legacy-amd64"
        legacy.write_bytes(b"known old amd64")
        f.rehash(f.kit)
        wrong = (f.kit / "mcp-pack-arm64").read_bytes()
        legacy.write_bytes(wrong)
        (f.bundle / "bin/client-amd64").write_bytes(wrong)
        f.rehash(f.bundle)
        info = memory.identify(f.bundle, pack.verify_files)
        # A valid object digest and package digest cannot authorize a changed kit.
        archive = f.root / "crossed.zip"
        with zipfile.ZipFile(archive, "w") as output:
            for name in pack.checksums(f.bundle).keys() | {"SHA256SUMS"}:
                if name not in memory.SHARED:
                    output.write(f.bundle / name, name)
        entry = dict(f.entry, packageSha256=info["packageSha256"], objectSha256=memory.file_sha(archive))
        with self.subTest(action="save"), self.assertRaises(ValueError):
            memory.save(f.other, [info])
        with self.subTest(action="restore"), self.assertRaises(ValueError):
            memory.restore(entry, archive, f.root / "crossed", pack.verify_files)
