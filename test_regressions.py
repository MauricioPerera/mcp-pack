"""Observable regressions shared by the source tree and the shipped Linux kit."""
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

from authoring import memory
from automation import verify_native
import pack
import test_memory


TOOL = {
    "name": "total",
    "inputSchema": {"type": "object", "required": ["amount", "description"],
                    "properties": {"amount": {"type": "integer"},
                                   "description": {"type": "string", "description": "note"}}},
    "outputSchema": {"type": "object", "properties": {"sum": {"type": "integer"}}},
}


class Catalog(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        pack.save(self.root / "manifest.json", {"transport": "stdio"})
        pack.save(self.root / "catalog.json", [TOOL])
        pack.write(self.root / "SHA256SUMS", "\n".join(
            f"{digest}  {name}" for name, digest in pack.checksums(self.root).items()))

    def verify(self, live):
        with patch.object(pack, "probe", side_effect=[json.dumps(live), '{"ok":true}']), \
                redirect_stdout(io.StringIO()):
            pack.verify_bundle(self.root, None)

    def test_changed_contract(self):
        for path, value in [
            (("name",), "renamed"),
            (("inputSchema", "required"), ["price", "units"]),
            (("inputSchema", "properties", "description", "type"), "integer"),
            (("outputSchema", "properties", "sum", "type"), "string"),
        ]:
            with self.subTest(path=path):
                other = deepcopy(TOOL)
                field = other
                for key in path[:-1]:
                    field = field[key]
                field[path[-1]] = value
                with self.assertRaises(ValueError):
                    self.verify([other])

    def test_editorial_changes_are_compatible(self):
        other = deepcopy(TOOL)
        other["inputSchema"]["required"].reverse()
        other["inputSchema"]["properties"]["description"]["description"] = "new note"
        self.verify([other])

    def test_invalid_catalogs(self):
        for bad in ([], [TOOL, TOOL], [None], [{}], [dict(TOOL, inputSchema=None)],
                    [dict(TOOL, outputSchema=[])], [dict(TOOL, name="")]):
            for check in (verify_native.schemas, self.verify):
                with self.subTest(catalog=bad, check=check.__name__), self.assertRaises(ValueError):
                    check(bad)

    def test_duplicate_names_rejected_before_first_write(self):
        tools = self.root / "tools"
        tools.mkdir()
        with self.assertRaises(ValueError):
            pack.wrappers(self.root, [TOOL, TOOL])
        self.assertEqual(list(tools.iterdir()), [])
        pack.wrappers(self.root, [dict(TOOL, name="a+b"), dict(TOOL, name="a b")])
        self.assertEqual(len(list(tools.iterdir())), 2)

    def test_isolated_verifier_import(self):
        script = Path(verify_native.__file__).resolve()
        subprocess.run([sys.executable, "-I", "-B", "-c",
                        "import runpy, sys; runpy.run_path(sys.argv[1])", str(script)],
                       cwd=self.root, check=True, timeout=10)


class Distribution(unittest.TestCase):
    def test_discovery_is_side_effect_free(self):
        subprocess.run([sys.executable, "-B", "-c", "import test_time"],
                       cwd=pack.ROOT, check=True, timeout=10)

    @unittest.skipUnless(sys.platform == "linux" and platform.machine() in ("x86_64", "aarch64"),
                         "the portable executables require Linux AMD64 or ARM64")
    def test_distributed_exit_status(self):
        arch = {"x86_64": "amd64", "aarch64": "arm64"}[platform.machine()]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            binary = root / "bin"
            binary.mkdir()
            client = binary / ("client-" + arch)
            shutil.copyfile(pack.ROOT / "portable" / ("mcp-pack-" + arch), client)
            client.chmod(0o755)
            pack.write(binary / ("server-" + arch), """#!/usr/bin/env python3
import json, sys
for line in sys.stdin:
    request = json.loads(line)
    if "id" not in request:
        continue
    if request["method"] == "initialize":
        result = {"protocolVersion":"2025-11-25", "capabilities":{"tools":{}}}
    else:
        result = {"tools":[]}
    print(json.dumps({"jsonrpc":"2.0", "id":request["id"], "result":result}), flush=True)
sys.exit(int(sys.argv[1]))""", True)
            for status in (0, 17):
                pack.save(root / "manifest.json", {"args": [str(status)]})
                proc = subprocess.run([client, "test"], capture_output=True, text=True, timeout=10)
                self.assertEqual(proc.returncode, status, proc)
                if status:
                    self.assertEqual(proc.stdout, "")
                else:
                    self.assertTrue(json.loads(proc.stdout)["ok"])

    def test_prior_memory_keeps_exact_package(self):
        fixture = test_memory.Memory()
        self.addCleanup(fixture.doCleanups)
        fixture.setUp()
        for arch in ("amd64", "arm64"):
            active = fixture.kit / ("mcp-pack-" + arch)
            active.rename(fixture.kit / ("mcp-pack-legacy-" + arch))
            active.write_bytes(("new client " + arch).encode())
        target = fixture.root / "restored"
        result = memory.restore(fixture.entry, fixture.obj, target, pack.verify_files)
        self.assertEqual(result["packageSha256"], fixture.info["packageSha256"])
        self.assertEqual(pack.checksums(target), pack.checksums(fixture.bundle))
        self.assertEqual(memory.save(fixture.store, [result]), fixture.saved)
        legacy = fixture.kit / "mcp-pack-legacy-amd64"
        for bad in (b"unknown", (fixture.kit / "mcp-pack-legacy-arm64").read_bytes()):
            legacy.write_bytes(bad)
            with self.assertRaises(ValueError):
                memory.save(fixture.store, [result])
            with tempfile.TemporaryDirectory() as tmp, self.assertRaises(ValueError):
                memory.restore(fixture.entry, fixture.obj, Path(tmp) / "bad", pack.verify_files)
