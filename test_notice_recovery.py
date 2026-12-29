"""Exercise both missing-notice paths with the real notices and retry logic."""
from contextlib import redirect_stderr, redirect_stdout
import io
from pathlib import Path
import subprocess
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import pack
from test_retry_diagnostics import BrokenReader


class NoticeRecovery(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.out = self.root / "out"
        self.out.mkdir()
        self.goroot = self.root / "go"
        self.goroot.mkdir()
        (self.goroot / "LICENSE").write_text("go terms", encoding="utf-8")

    def build(self, source, stream, *, adapter=None, license_path=None):
        opt = SimpleNamespace(arch=["amd64"], retries=1, source=str(source), arg=[],
                              adapter=adapter, contract_sha256=None, subdir=None,
                              license=license_path)
        attempts = []

        def stage(opt, src, work, out, meta, arch, kind, constraints):
            attempts.append(dict(constraints))
            meta["dependencies"][arch] = {"node_modules/demo": "2.0.0"}

        catalog = '[{"name":"demo","inputSchema":{}}]'
        replies = [catalog]
        if adapter:
            error = "SyntaxError: The requested module 'demo' does not provide an export named z"
            replies.insert(0, subprocess.CalledProcessError(17, ["mcp"], stderr=error))
        with (patch.object(pack, "run", side_effect=["go version go1.26.4", str(self.goroot)]),
              patch.object(pack, "compile_go"), patch.object(pack, "check_elf"),
              patch.object(pack.adapters, "package", stage),
              patch.object(pack, "probe", side_effect=replies),
              patch.object(pack, "finish") as finish,
              redirect_stdout(io.StringIO()), redirect_stderr(stream)):
            pack.build(opt, self.root, self.out)
        finish.assert_called_once()
        self.assertEqual(finish.call_args.kwargs["catalog_text"], catalog)
        self.assertEqual((self.out / "licenses/Go/LICENSE").read_text(), "go terms")
        return attempts

    def node(self, stream):
        src = self.root / "node"
        src.mkdir()
        pack.save(src / "package-lock.json", {"packages": {"node_modules/demo": {"version": "1.0.0"}}})
        self.assertEqual(self.build(src, stream, adapter="node"), [{}, {"demo": "1.0.0"}])

    def test_node_without_a_license_can_still_recover(self):
        self.node(BrokenReader())

    def test_missing_server_notice_reaches_an_open_reader(self):
        stream = io.StringIO()
        self.node(stream)
        self.assertIn("Review missing notices: server", stream.getvalue())
        self.assertIn("Retry 1/1", stream.getvalue())

    def test_elf_notice_does_not_block_a_successful_build(self):
        binary = self.root / "server"
        binary.write_bytes(b"mock")
        self.build(binary, BrokenReader())
        self.assertEqual((self.out / "bin/server-amd64").read_bytes(), b"mock")

    def test_elf_notice_reaches_an_open_reader(self):
        binary = self.root / "server"
        binary.write_bytes(b"mock")
        stderr = io.StringIO()
        self.build(binary, stderr)
        self.assertIn("Supply server notices before redistribution", stderr.getvalue())

    def test_explicit_elf_license_is_copied_without_warning(self):
        binary = self.root / "server"
        binary.write_bytes(b"mock")
        license_path = self.root / "server-license.txt"
        license_path.write_text("server terms", encoding="utf-8")
        stream = io.StringIO()
        self.build(binary, stream, license_path=license_path)
        self.assertEqual((self.out / "licenses/SERVER-LICENSE").read_text(), "server terms")
        self.assertEqual(stream.getvalue(), "")
