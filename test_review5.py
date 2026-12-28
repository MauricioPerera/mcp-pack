"""Exercise the shipped client against the same pages as native verification."""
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

from automation import verify_native
import pack

HELLO = {"protocolVersion": "2025-11-25", "capabilities": {"tools": {}}}
TOOL = {"name": "demo", "inputSchema": {"properties": {"x": {"const": 9007199254740993}}}}
LAST = {"tools": [TOOL]}

SERVER = r"""#!/usr/bin/env python3
import json, os, signal, sys
from pathlib import Path

pages = iter(json.loads(Path(__file__).with_name("pages.json").read_text()))
for line in sys.stdin:
    msg = json.loads(line)
    if "id" not in msg:
        continue
    if msg["method"] == "initialize":
        result = {"protocolVersion": "2025-11-25", "capabilities": {"tools": {}}}
    else:
        result = next(pages, {"tools": []})
    print(json.dumps(dict(jsonrpc="2.0", id=msg["id"], result=result)), flush=True)

if "flood" in sys.argv:
    signal.signal(signal.SIGPIPE, signal.SIG_DFL)
    signal.alarm(5)
    note = b'{"jsonrpc":"2.0","method":"notifications/message","params":{"level":"info","data":"bye"}}\n'
    while True:
        os.write(1, note * 128)
"""


@unittest.skipUnless(sys.platform == "linux" and platform.machine() in ("x86_64", "aarch64"),
                     "requires the shipped Linux client")
class ClientReview(unittest.TestCase):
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
        pack.write(binary / ("server-" + arch), SERVER, True)

    def invoke(self, pages, *args):
        pack.save(self.root / "manifest.json", {"args": args})
        pack.save(self.root / "bin/pages.json", pages)
        return subprocess.run([self.client, "catalog"], capture_output=True, text=True, timeout=6)

    def native(self, pages):
        lines = (json.dumps(dict(jsonrpc="2.0", id=i, result=result))
                 for i, result in enumerate([HELLO, *pages], 1))
        proc = SimpleNamespace(stdin=io.StringIO(), stdout=lines)
        return verify_native.session(proc, HELLO["protocolVersion"])

    def test_reject_malformed_pages(self):
        for pages in ([{"Tools": [], "nextCursor": "c"}, LAST],
                      [{"tools": [], "nextCursor": "c"}, {"TOOLS": [TOOL]}],
                      [{"tools": None}], [{"tools": {}}], [{"tools": [None]}],
                      *([dict(LAST, nextCursor=value)] for value in (None, False, 0, [], {}))):
            with self.subTest(pages=pages):
                with self.assertRaises(ValueError):
                    self.native(pages)
                result = self.invoke(pages)
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(result.stdout, "")

    def test_valid_pages_and_exact_field_names(self):
        for pages in ([{"tools": [], "nextCursor": "c"}, LAST],
                      [dict(LAST, nextCursor="")], [dict(LAST, Tools=[], NextCursor="unused")]):
            with self.subTest(pages=pages):
                expected = self.native(pages)
                result = self.invoke(pages)
                self.assertEqual(result.returncode, 0, result.stderr)
                tools = json.loads(result.stdout)
                self.assertEqual(tools, [TOOL])
                self.assertEqual(verify_native.schemas(tools), expected)

    def test_continuous_notifications_at_shutdown(self):
        # Exercise both sides of the former race between SIGKILL and closing stdout.
        for attempt in range(6):
            with self.subTest(attempt=attempt):
                result = self.invoke([LAST], "flood")
                self.assertEqual(result.returncode, 1)
                self.assertEqual(result.stdout, "")
                self.assertIn("server did not stop after stdin closed", result.stderr)
                self.assertNotIn("broken pipe", result.stderr)
