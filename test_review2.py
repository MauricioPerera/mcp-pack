"""End-to-end regressions for the second independent review."""
from contextlib import redirect_stderr, redirect_stdout
from copy import deepcopy
import io
import json
from pathlib import Path
import platform
import shutil
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

from authoring import memory
from automation.tool_schemas import schemas
import pack
import test_memory


def catalog(schema):
    return [{"name": "demo", "inputSchema": schema}]


@unittest.skipUnless(sys.platform == "linux" and platform.machine() in ("x86_64", "aarch64"),
                     "requires the distributed Linux client")
class Probes(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        arch = {"x86_64": "amd64", "aarch64": "arm64"}[platform.machine()]
        pack.launcher(self.root)
        binary = self.root / "bin"
        binary.mkdir()
        client = binary / ("client-" + arch)
        shutil.copyfile(pack.ROOT / "portable" / ("mcp-pack-" + arch), client)
        client.chmod(0o755)
        pack.write(binary / ("server-" + arch), """#!/usr/bin/env python3
import json, sys, subprocess
for line in sys.stdin:
    msg = json.loads(line)
    if "id" not in msg:
        continue
    if msg["method"] == "initialize":
        result = {"protocolVersion": "2025-11-25", "capabilities": {"tools": {}}}
    else:
        schema = {"properties": {"n": {"const": 9007199254740993}}}
        result = {"tools": [{"name": "demo", "inputSchema": schema}]}
    print(json.dumps(dict(jsonrpc="2.0", id=msg["id"], result=result)), flush=True)
if "inherit" in sys.argv:
    print("server diagnostic", file=sys.stderr)
    subprocess.Popen(["sleep", "4"], stdout=subprocess.DEVNULL)
""", True)

    def test_inherited_stderr_does_not_hold_probe_open(self):
        pack.save(self.root / "manifest.json", {"args": ["inherit"]})
        errors = io.StringIO()
        start = time.monotonic()
        with redirect_stderr(errors):
            self.assertTrue(json.loads(pack.probe(self.root, "test"))["ok"])
        self.assertIn("server diagnostic", errors.getvalue())
        self.assertLess(time.monotonic() - start, 3)

    def test_large_integer_drift(self):
        pack.save(self.root / "manifest.json", {"args": []})
        for n in (9007199254740992, 9007199254740993):
            with self.subTest(n=n), redirect_stdout(io.StringIO()):
                pack.save(self.root / "catalog.json", catalog({"properties": {"n": {"const": n}}}))
                pack.write(self.root / "SHA256SUMS", "\n".join(
                    f"{digest}  {name}" for name, digest in pack.checksums(self.root).items()))
                if n == 9007199254740992:
                    with self.assertRaisesRegex(ValueError, "schemas differ"):
                        pack.verify_bundle(self.root, None)
                else:
                    pack.verify_bundle(self.root, None)


class RuntimeFiles(unittest.TestCase):
    def setUp(self):
        self.f = test_memory.Memory()
        self.addCleanup(self.f.doCleanups)
        self.f.setUp()

    def reject(self):
        f = self.f
        f.rehash(f.bundle)
        with self.subTest(action="identify"), self.assertRaises(ValueError):
            memory.identify(f.bundle, pack.verify_files)
        info = dict(f.info, packageSha256=memory.file_sha(f.bundle / "SHA256SUMS"))
        with self.subTest(action="save"), self.assertRaises(ValueError):
            memory.save(f.other, [info])
        self.assertFalse(f.other.exists())

    def test_missing_client(self):
        (self.f.bundle / "bin/client-arm64").unlink()
        self.reject()

    def test_single_architecture(self):
        f = self.f
        path = f.bundle / "manifest.json"
        pack.save(path, dict(json.loads(path.read_text()), architectures=["amd64"]))
        self.reject()  # extra ARM64 files
        for name in ("bin/client-arm64", "bin/runtime-arm64.tar.gz"):
            (f.bundle / name).unlink()
        f.rehash(f.bundle)
        info = memory.identify(f.bundle, pack.verify_files)
        saved = memory.save(f.other, [info])
        entry, = memory.index(f.other).values()
        restored = memory.restore(entry, Path(saved["objects"][0]), f.root / "new", pack.verify_files)
        self.assertEqual(restored["packageSha256"], info["packageSha256"])


class ToolInputs(unittest.TestCase):
    def test_tuple_dialect(self):
        point = {"type": "array", "items": [{"type": "number"}, {"type": "integer"}],
                 "additionalItems": False}
        schema = {"$schema": "http://json-schema.org/draft-07/schema#",
                  "type": "object", "properties": {"point": point}}
        expected = schemas(catalog(schema))
        other = deepcopy(schema)
        items = other["properties"]["point"]["items"]
        items[0]["description"] = "x"
        self.assertEqual(expected, schemas(catalog(other)))
        items.reverse()
        self.assertNotEqual(expected, schemas(catalog(other)))
        schema["$schema"] = "https://json-schema.org/draft/2020-12/schema"
        with self.assertRaises(ValueError):
            schemas(catalog(schema))

    def test_object_input(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "tools").mkdir()
            for kind in ("array", "null", ["number", "string"]):
                with self.subTest(kind=kind), self.assertRaises(ValueError):
                    pack.wrappers(root, catalog({"type": kind}))
            self.assertFalse(list((root / "tools").iterdir()))
        for schema in ({}, {"type": ["object", "null"]}, {"properties": {"x": {"type": "array"}}}):
            self.assertIn("demo", schemas(catalog(schema)))

    def test_probe_timeout(self):
        with patch.object(pack.subprocess, "run", side_effect=pack.subprocess.TimeoutExpired("mcp", 90)) as run:
            with self.assertRaisesRegex(ValueError, "timed out"):
                pack.probe(Path("."), "catalog")
            self.assertGreater(run.call_args.kwargs["timeout"], 0)
