"""The portable builder delegates the process streams and status to pack.py."""
import hashlib
import io
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tarfile
import tempfile
import unittest

ARCH = {"x86_64": "amd64", "aarch64": "arm64"}.get(platform.machine())


@unittest.skipUnless(sys.platform == "linux" and ARCH, "requires the Linux portable builder")
class BuilderExit(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        kit = self.root / "portable"
        kit.mkdir()
        self.builder = kit / ("mcp-pack-" + ARCH)
        shutil.copyfile(Path(__file__).parent / "portable" / self.builder.name, self.builder)
        self.builder.chmod(0o755)
        program = (b'#!/bin/sh\nread -r mode\necho "$5:$6"\necho reason >&2\n'
                   b'if [ "$mode" = signal ]; then kill -TERM "$$"; fi\nexit "$mode"\n')
        runtime = kit / f"runtime-{ARCH}.tar.gz"
        with tarfile.open(runtime, "w:gz") as archive:
            entry = tarfile.TarInfo("python/bin/python3.12")
            entry.size = len(program)
            entry.mode = 0o755
            archive.addfile(entry, io.BytesIO(program))
        digest = hashlib.sha256(runtime.read_bytes()).hexdigest()
        self.sums = kit / "SHA256SUMS"
        self.sums.write_text(f"{digest}  {runtime.name}\n", encoding="utf8")

    def call(self, mode):
        result = subprocess.run([self.builder, "validate", "demo"], input=mode + "\n",
                                text=True, capture_output=True, timeout=10,
                                env=dict(os.environ, TMPDIR=str(self.root)))
        self.assertFalse(list(self.root.glob("mcp-pack-*")))
        return result.returncode, result.stdout, result.stderr

    def test_exact_child_streams_and_status(self):
        for mode, expected in (("0", 0), ("1", 1), ("17", 17), ("signal", 255)):
            with self.subTest(mode=mode):
                self.assertEqual(self.call(mode), (expected, "validate:demo\n", "reason\n"))

    def test_bootstrap_failure_still_reports_the_problem(self):
        self.sums.write_bytes(b"")
        self.assertEqual(self.call("0"), (1, "", "portable runtime checksum mismatch\n"))
