"""Reproductions from the fourth review, using synthetic packages and local pipes."""
import io
import json
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest

from authoring import memory
from automation import verify_native
import pack
import test_memory


PROBE = """
import subprocess, sys
from unittest.mock import patch
import pack
mode = sys.argv[1]
error = subprocess.TimeoutExpired("mcp", 90, stderr=b"D" * (1 << 20))
result = subprocess.CompletedProcess(["mcp"], 17, "", "D" * (1 << 20))
with patch.object(subprocess, "run", return_value=result,
                  side_effect=error if mode == "timeout" else None):
    try:
        pack.probe(".", "catalog")
    except ValueError as exc:
        assert mode == "timeout" and "timed out" in str(exc) and exc.__cause__ is error
    except subprocess.CalledProcessError as exc:
        assert mode == "exit" and exc.returncode == 17
    else:
        raise AssertionError("lost probe failure")
print("preserved")
"""


class Diagnostics(unittest.TestCase):
    def run_probe(self, mode, reader):
        with subprocess.Popen([sys.executable, "-B", "-c", PROBE, mode], cwd=pack.ROOT,
                              stderr=subprocess.PIPE, stdout=subprocess.PIPE) as proc:
            try:
                if reader == "active":
                    out, data = proc.communicate(timeout=5)
                    self.assertEqual(data.count(b"D"), 1 << 20)
                else:
                    if reader == "closed":
                        proc.stderr.close()
                    proc.wait(timeout=3)
                    out = proc.stdout.read()
                self.assertEqual(proc.returncode, 0)
                self.assertEqual(out.strip(), b"preserved")
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
                self.fail("diagnostic delivery blocked the probe")

    def test_timeout(self):
        for reader in ("active", "closed", "stalled"):
            with self.subTest(reader=reader):
                self.run_probe("timeout", reader)

    def test_nonzero_exit(self):
        for reader in ("active", "closed", "stalled"):
            with self.subTest(reader=reader):
                self.run_probe("exit", reader)


@unittest.skipUnless(sys.platform == "linux" and platform.machine() in ("x86_64", "aarch64"),
                     "requires the shipped Linux client")
class Shutdown(unittest.TestCase):
    def test_signal_before_inherited_pipes_close(self):
        arch = {"x86_64": "amd64", "aarch64": "arm64"}[platform.machine()]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            binary = root / "bin"
            binary.mkdir()
            client = binary / ("client-" + arch)
            shutil.copyfile(pack.ROOT / "portable" / ("mcp-pack-" + arch), client)
            client.chmod(0o755)
            pack.write(binary / ("server-" + arch), """#!/bin/sh
read -r init
echo '{"jsonrpc":"2.0","id":1,"result":{"protocolVersion":"2025-11-25","capabilities":{"tools":{}}}}'
read -r notification
read -r list
echo '{"jsonrpc":"2.0","id":2,"result":{"tools":[]}}'
while read -r line; do :; done
if [ "$1" = hang ]; then exec sleep 20; fi
sleep 3 &
kill -"$1" "$$"
""", True)
            for mode, expected in (("TERM", "signal: terminated"), ("KILL", "signal: killed"),
                                   ("hang", "server did not stop after stdin closed")):
                with self.subTest(mode=mode):
                    pack.save(root / "manifest.json", {"args": [mode]})
                    result = subprocess.run([client, "test"], text=True, capture_output=True, timeout=5)
                    self.assertEqual(result.returncode, 1)
                    self.assertEqual(result.stdout, "")
                    self.assertIn(expected, result.stderr)


class Reexport(unittest.TestCase):
    def setUp(self):
        self.f = test_memory.Memory()
        self.addCleanup(self.f.doCleanups)
        self.f.setUp()

    def test_changed_missing_and_extra_files(self):
        f = self.f
        for action in ("edit", "delete", "add"):
            with self.subTest(action=action):
                folder = f.root / action
                restored = memory.restore(f.entry, f.obj, folder, pack.verify_files)
                if action == "edit":
                    (folder / "bin/implementation.py").write_bytes(b"changed")
                elif action == "delete":
                    (folder / "mcp").unlink()
                else:
                    (folder / "tools").mkdir(exist_ok=True)
                    (folder / "tools/extra").write_bytes(b"extra")
                dest = f.other / action
                with self.assertRaises(ValueError):
                    memory.save(dest, [restored])
                self.assertFalse(dest.exists())

    def test_unchanged_object_in_new_store(self):
        f = self.f
        restored = memory.restore(f.entry, f.obj, f.root / "restored", pack.verify_files)
        saved = memory.save(f.other, [restored])
        self.assertEqual(Path(saved["objects"][0]).read_bytes(), f.obj.read_bytes())
        self.assertEqual(Path(saved["index"]).read_bytes(), f.index.read_bytes())

    def test_changed_after_identification(self):
        f = self.f
        (f.bundle / "bin/server.py").write_bytes(b"changed")
        with self.assertRaises(ValueError):
            memory.save(f.other, [f.info])
        self.assertFalse(f.other.exists())


class Catalog(unittest.TestCase):
    def test_line_boundaries(self):
        tool = {"name": "demo", "inputSchema": {}}
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            (folder / "tools").mkdir()
            for sep in "\n\r\v\f\x1c\x1d\x1e\x85\u2028\u2029":
                for name in ("demo" + sep, "demo" + sep + "next"):
                    with self.subTest(name=name):
                        tools = [tool, dict(tool, name=name)]
                        with self.assertRaises(ValueError):
                            pack.wrappers(folder, tools)
                        self.assertFalse(list((folder / "tools").iterdir()))
            pack.wrappers(folder, [tool])
            self.assertTrue((folder / "tools/demo").exists())

    def test_page_shape_before_aggregation(self):
        tool = {"name": "demo", "inputSchema": {}}

        def session(first):
            pages = [{"protocolVersion": "v", "capabilities": {"tools": {}}},
                     first, {"tools": [tool]}]
            lines = (json.dumps({"jsonrpc": "2.0", "result": page, "id": i})
                     for i, page in enumerate(pages, 1))
            return verify_native.session(SimpleNamespace(stdin=io.StringIO(), stdout=lines), "v")

        for page in (None, [], {"nextCursor": "c"},
                     *({"tools": value, "nextCursor": "c"} for value in ({}, "", None, 0))):
            with self.subTest(page=page), self.assertRaises(ValueError):
                session(page)
        self.assertEqual(session({"tools": [], "nextCursor": "c"}), verify_native.schemas([tool]))
