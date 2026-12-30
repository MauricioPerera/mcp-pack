"""Published-client compatibility and per-page schema checks at publication."""
import io
import json
from pathlib import Path
from types import SimpleNamespace
import unittest

from authoring import memory, project
from automation import verify_native
import pack
import test_memory

PUBLISHED = {
    "amd64": "6fd232e0dc59ef011884009bf62f958a9b31b982b640d6546329d10b046401a2",
    "arm64": "b2e01149ee84f130f0c565ea20f841e4e121a22a5fed72343c5ef9c649156222",
}


class PublishedClients(unittest.TestCase):
    def test_real_clients_resolve_by_architecture_and_hash(self):
        sums = memory.checksums(project.KIT)
        for arch, digest in PUBLISHED.items():
            with self.subTest(arch=arch):
                name = "bin/client-" + arch
                path = memory.shared_file(name, digest, sums)
                self.assertEqual(memory.file_sha(path), digest)
                for other in set(PUBLISHED) - {arch}:
                    with self.assertRaises(ValueError):
                        memory.shared_file(name, PUBLISHED[other], sums)

    def fixture(self):
        f = test_memory.Memory()
        self.addCleanup(f.doCleanups)
        f.setUp()
        # The stored object predates the move of the published clients.
        for arch in PUBLISHED:
            current = f.kit / ("mcp-pack-" + arch)
            current.rename(f.kit / ("mcp-pack-5e80bb2-" + arch))
            current.write_bytes(("new " + arch).encode())
            (f.kit / ("mcp-pack-legacy-" + arch)).write_bytes(("original " + arch).encode())
        f.rehash(f.kit)
        return f

    def test_previously_saved_object_restores_and_reexports_exactly(self):
        f = self.fixture()
        target = f.root / "restored"
        item = memory.restore(f.entry, f.obj, target, pack.verify_files)
        self.assertEqual(pack.checksums(target), pack.checksums(f.bundle))
        self.assertEqual(item["packageSha256"], f.info["packageSha256"])
        for package, store in [(item, f.other), (f.info, f.root / "again")]:
            saved = memory.save(store, [package])
            self.assertEqual(Path(saved["objects"][0]).read_bytes(), f.obj.read_bytes())
            self.assertEqual(Path(saved["index"]).read_bytes(), f.index.read_bytes())

    def test_damaged_or_unlisted_published_client_is_rejected(self):
        f = self.fixture()
        client = f.kit / "mcp-pack-5e80bb2-amd64"
        original = client.read_bytes()
        client.write_bytes((f.kit / "mcp-pack-5e80bb2-arm64").read_bytes())
        for state in ("changed", "unlisted"):
            if state == "unlisted":
                client.unlink()
                f.rehash(f.kit)
                client.write_bytes(original)
            with self.subTest(state=state):
                with self.assertRaisesRegex(ValueError, "kit mismatch"):
                    memory.save(f.other, [f.info])
                with self.assertRaisesRegex(ValueError, "incompatible kit"):
                    memory.restore(f.entry, f.obj, f.root / state, pack.verify_files)
                self.assertFalse(f.other.exists())


def server(*pages):
    hello = {"protocolVersion": "v", "capabilities": {"tools": {}}}
    replies = [dict(jsonrpc="2.0", id=n, result=page)
               for n, page in enumerate([hello, *pages], 1)]
    replies.append(dict(jsonrpc="2.0", id=len(replies) + 1, error={"code": -32602, "message": "Unknown tool"}))
    return SimpleNamespace(stdin=io.StringIO(), stdout=map(json.dumps, replies))


def sent(proc, method):
    return [msg["params"] for msg in map(json.loads, proc.stdin.getvalue().splitlines())
            if msg["method"] == method]


class PublicationSchemas(unittest.TestCase):
    def test_invalid_skipped_tool_stops_before_next_page(self):
        invalid = [
            {"inputSchema": {"properties": {"n": {"minimum": "wrong"}}}},
            {"outputSchema": {"minProperties": -1}},
            {"annotations": {"destructiveHint": True}, "inputSchema": {"minItems": -1}},
            {"annotations": {"readOnlyHint": True},
             "inputSchema": {"properties": {"password": {"maxLength": -1}}}},
            {"outputSchema": {"$schema": "http://json-schema.org/draft-04/schema#",
                              "exclusiveMinimum": 1}},
        ]
        for fields in invalid:
            with self.subTest(fields=fields):
                tool = {"name": "demo", "inputSchema": {}, **fields}
                proc = server({"tools": [tool], "nextCursor": "more"}, {"tools": []})
                with self.assertRaises(ValueError):
                    verify_native.session(proc, "v", profile="generated")
                self.assertEqual(sent(proc, "tools/list"), [{}])
                self.assertEqual(sent(proc, "tools/call"), [])

    def test_later_page_is_checked_before_call_limit(self):
        first = [{"name": str(i), "inputSchema": {}, "annotations": {"readOnlyHint": True}}
                 for i in range(32)]
        bad = {"name": "later", "inputSchema": {}, "outputSchema": {"multipleOf": 0}}
        proc = server({"tools": first, "nextCursor": "page2"},
                      {"tools": [bad], "nextCursor": "page3"}, {"tools": []})
        with self.assertRaisesRegex(ValueError, "outputSchema"):
            verify_native.session(proc, "v", profile="generated")
        self.assertEqual(sent(proc, "tools/list"), [{}, {"cursor": "page2"}])
        self.assertEqual(sent(proc, "tools/call"), [])

    def test_valid_draft4_tool_is_checked_but_not_invoked(self):
        tool = {"name": "demo", "inputSchema": {"$schema": "http://json-schema.org/draft-04/schema#",
                "properties": {"n": {"minimum": 1, "exclusiveMinimum": True}}},
                "outputSchema": {"type": "object"}}
        proc = server({"tools": [tool], "nextCursor": "more"}, {"tools": []})
        actual = verify_native.session(proc, "v", profile="generated")
        self.assertEqual(actual, verify_native.schemas([tool]))
        self.assertEqual(sent(proc, "tools/list"), [{}, {"cursor": "more"}])
        self.assertEqual(sent(proc, "tools/call"), [{"name": "mcp_pack_missing_tool", "arguments": {}}])
