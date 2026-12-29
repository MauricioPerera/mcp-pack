"""A failed diagnostic must not prevent a controlled Node dependency retry."""
from contextlib import redirect_stderr, redirect_stdout
import io
from pathlib import Path
import subprocess
import tempfile
import threading
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import pack


class BrokenReader:
    def write(self, message):
        raise BrokenPipeError("reader closed")

    def flush(self):
        pass


class SlowReader(io.StringIO):
    def __init__(self):
        super().__init__()
        self.waiting = threading.Event()
        self.release = threading.Event()
        self.done = threading.Event()
        self.expired = False

    def write(self, message):
        if "Retry " in message:
            self.waiting.set()
            self.expired = not self.release.wait(4)
            self.done.set()
        return super().write(message)


class RetryDiagnostics(unittest.TestCase):
    def build(self, stream):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            out = root / "out"
            out.mkdir()
            pack.save(root / "package-lock.json", {"packages": {"node_modules/demo": {"version": "1.0.0"}}})
            opt = SimpleNamespace(arch=["amd64"], retries=1, source=tmp, arg=[],
                                  adapter="node", contract_sha256=None, subdir=None)
            attempts = []

            def stage(opt, src, work, out, meta, arch, kind, constraints):
                attempts.append(dict(constraints))
                meta["dependencies"][arch] = {"node_modules/demo": "2.0.0"}

            error = "SyntaxError: The requested module 'demo' does not provide an export named z\n"
            catalog = '[{"name":"demo","inputSchema":{}}]'
            replies = [subprocess.CompletedProcess(["mcp"], 17, "", error),
                       subprocess.CompletedProcess(["mcp"], 0, catalog, ""),
                       subprocess.CompletedProcess(["mcp"], 0, '{"ok":true}', "")]
            with (patch.object(subprocess, "run", side_effect=replies) as launch,
                  patch.object(pack, "run", side_effect=["go version go1.26.4", tmp]),
                  patch.object(pack, "notices"), patch.object(pack, "compile_go"),
                  patch.object(pack.adapters, "package", stage),
                  redirect_stdout(io.StringIO()), redirect_stderr(stream)):
                pack.build(opt, root, out)
            self.assertEqual((out / "catalog.json").read_text().strip(), catalog)
            self.assertEqual(attempts, [{}, {"demo": "1.0.0"}])
            self.assertEqual(launch.call_count, 3)

    def test_retry_with_closed_reader(self):
        self.build(BrokenReader())

    def test_retry_with_normal_reader(self):
        stream = io.StringIO()
        self.build(stream)
        self.assertIn("Retry 1/1: demo 2.0.0 -> 1.0.0", stream.getvalue())

    def test_retry_with_stalled_reader(self):
        stream = SlowReader()
        try:
            self.build(stream)
            self.assertTrue(stream.waiting.is_set())
            self.assertFalse(stream.expired, "build waited for a stalled stderr reader")
        finally:
            stream.release.set()
            if stream.waiting.is_set():
                self.assertTrue(stream.done.wait(3))
