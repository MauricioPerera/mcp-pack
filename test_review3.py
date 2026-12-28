"""Regression checks for exact catalog numbers and unavailable diagnostic readers."""
from contextlib import redirect_stderr, redirect_stdout
from decimal import Decimal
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
from unittest.mock import patch

from automation import verify_native
import pack


def catalog(number):
    return '[{"name":"demo","inputSchema":{"properties":{"x":{"const":' + number + '}}}}]'


class CatalogNumbers(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.out = self.root / "bundle"
        self.out.mkdir()

    def test_discovery_saves_exact_numbers(self):
        source = self.root / "server"
        source.write_bytes(b"synthetic")
        opt = SimpleNamespace(source=str(source), arch=["amd64"], arg=[], adapter=None,
                              subdir=None, contract_sha256=None, license=None)
        raw = catalog("9.007199254740993e15")
        with patch.object(pack, "run", return_value="go version go1.26.4"), \
                patch.object(pack, "notices"), patch.object(pack, "check_elf"), \
                patch.object(pack, "compile_go"), patch.object(pack, "probe", side_effect=[raw, "{}"]), \
                redirect_stderr(io.StringIO()), redirect_stdout(io.StringIO()):
            pack.build(opt, self.root, self.out)
        stored = (self.out / "catalog.json").read_text(encoding="utf8")
        self.assertEqual(json.loads(stored, parse_float=Decimal), json.loads(catalog("9007199254740993")))
        pack.verify_files(self.out)

    def test_local_comparison(self):
        pack.save(self.out / "manifest.json", {})
        for original, live, same in (
                ("9007199254740992", "9.007199254740993e15", False),
                ("9007199254740993.0", "9007199254740992", False),
                ("9007199254740993", "9.007199254740993e15", True),
                ("0.12345678901234567891", "0.12345678901234567892", False),
                ("1e-400", "0", False), ("0.10", "1e-1", True)):
            with self.subTest(original=original, live=live), redirect_stdout(io.StringIO()):
                pack.write(self.out / "catalog.json", catalog(original))
                pack.write(self.out / "SHA256SUMS", "\n".join(
                    f"{digest}  {name}" for name, digest in pack.checksums(self.out).items()))
                with patch.object(pack, "probe", side_effect=[catalog(live), "{}"]):
                    if same:
                        pack.verify_bundle(self.out, None)
                    else:
                        with self.assertRaisesRegex(ValueError, "schemas differ"):
                            pack.verify_bundle(self.out, None)

    def test_native_comparison(self):
        lines = ['{"jsonrpc":"2.0","id":1,"result":{"protocolVersion":"v","capabilities":{"tools":{}}}}',
                 '{"jsonrpc":"2.0","id":2,"result":{"tools":' + catalog("9007199254740993.0") + '}}']
        for n in ("9007199254740992", "9007199254740993"):
            proc = SimpleNamespace(stdin=io.StringIO(), stdout=iter(lines))
            expected = verify_native.schemas(json.loads(catalog(n)))
            with self.subTest(n=n):
                if n.endswith("2"):
                    with self.assertRaisesRegex(ValueError, "schemas differ"):
                        verify_native.session(proc, "v", expected=expected)
                else:
                    self.assertEqual(verify_native.session(proc, "v", expected=expected), expected)

    def test_timeout_diagnostics(self):
        for data, expected in ((b"problem starting runtime\xe2", "problem starting runtime\ufffd"),
                               ("earlier warning\n", "earlier warning\n"), (None, "")):
            error = subprocess.TimeoutExpired("mcp", 90, stderr=data)
            buf = io.StringIO()
            with self.subTest(data=data), patch.object(pack.subprocess, "run", side_effect=error), \
                    redirect_stderr(buf):
                with self.assertRaisesRegex(ValueError, "timed out"):
                    pack.probe(self.out, "catalog")
                self.assertEqual(buf.getvalue().rstrip("\n"), expected.rstrip("\n"))


@unittest.skipUnless(sys.platform == "linux" and platform.machine() in ("x86_64", "aarch64"),
                     "requires the distributed Linux client")
class DiagnosticPipes(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        arch = {"x86_64": "amd64", "aarch64": "arm64"}[platform.machine()]
        binary = self.root / "bin"
        binary.mkdir()
        self.client = binary / ("client-" + arch)
        shutil.copyfile(pack.ROOT / "portable" / ("mcp-pack-" + arch), self.client)
        self.client.chmod(0o755)
        pack.write(binary / ("server-" + arch), """#!/usr/bin/env python3
import json, sys
for line in sys.stdin:
    msg = json.loads(line)
    if "id" not in msg:
        continue
    result = {"tools": []}
    if msg["method"] == "initialize":
        result = {"protocolVersion": "2025-11-25", "capabilities": {"tools": {}}}
    print(json.dumps(dict(jsonrpc="2.0", id=msg["id"], result=result)), flush=True)
sys.stderr.write("D" * int(sys.argv[2]))
sys.exit(int(sys.argv[1]))""", True)

    def launch(self, code, size):
        pack.save(self.root / "manifest.json", {"args": [str(code), str(size)]})
        return subprocess.Popen([self.client, "test"], stdout=subprocess.PIPE, stderr=subprocess.PIPE)

    def check_pipe(self, code, size, close):
        with self.launch(code, size) as proc:
            if close:
                proc.stderr.close()
            try:
                status = proc.wait(timeout=4)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
                self.fail("client stalled on stderr")
            self.assertEqual(status, code)
            result = proc.stdout.read()
            if code:
                self.assertEqual(result, b"")
            else:
                self.assertTrue(json.loads(result)["ok"])

    def test_reader_stalled(self):
        for code in (0, 17):
            with self.subTest(code=code):
                self.check_pipe(code, 1 << 20, False)

    def test_reader_closed(self):
        for code, size in ((17, 0), (0, 1024), (17, 1024)):
            with self.subTest(code=code, size=size):
                self.check_pipe(code, size, True)

    def test_reader_draining(self):
        with self.launch(17, 1 << 20) as proc:
            out, err = proc.communicate(timeout=6)
            self.assertEqual(proc.returncode, 17)
            self.assertEqual(out, b"")
            self.assertEqual(err.count(b"D"), 1 << 20)
            self.assertIn(b"exit status 17", err)
