"""A persistent adapter owns its stdout, stderr and process status."""
import io
import json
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


@unittest.skipUnless(sys.platform == "linux" and ARCH, "uses the Linux adapter clients")
class AdapterExit(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.bin = self.root / "bin"
        self.bin.mkdir()
        self.client = self.bin / ("client-" + ARCH)
        shutil.copyfile(Path(__file__).parent / "portable" / ("mcp-pack-" + ARCH), self.client)
        self.client.chmod(0o755)

    def run_adapter(self, adapter, command):
        manifest = {"adapter": adapter, "script": "server.py" if adapter == "python" else "server.js"}
        if command == "accept":
            manifest["contractSha256"] = "a" * 64
        (self.root / "manifest.json").write_text(json.dumps(manifest), encoding="utf8")
        program = (b"#!/bin/sh\nread -r mode\necho answer\necho diagnostic >&2\n"
                   b'if [ "$mode" = signal ]; then kill -TERM "$$"; fi\nexit "$mode"\n')
        with tarfile.open(self.bin / f"runtime-{ARCH}.tar.gz", "w:gz") as archive:
            entry = tarfile.TarInfo("python/bin/python3.12" if adapter == "python" else "node")
            entry.size = len(program)
            entry.mode = 0o755
            archive.addfile(entry, io.BytesIO(program))
        for mode, expected in (("0", 0), ("17", 17), ("signal", 255)):
            with self.subTest(adapter=adapter, command=command, mode=mode):
                result = subprocess.run([self.client, command], input=mode + "\n",
                                        text=True, capture_output=True, timeout=10,
                                        env=dict(os.environ, TMPDIR=str(self.root)))
                self.assertEqual(result.returncode, expected)
                self.assertEqual(result.stdout, "answer\n")
                self.assertEqual(result.stderr, "diagnostic\n")
                self.assertFalse(list(self.root.glob("mcp-pack-*")))

    def test_serve(self):
        for adapter in ("node", "python"):
            self.run_adapter(adapter, "serve")

    def test_accept(self):
        self.run_adapter("python", "accept")
