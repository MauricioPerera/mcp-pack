import unittest
from automation.persistence import Probe


def tools():
    return [{"name": "put", "annotations": {"readOnlyHint": False, "destructiveHint": False,
                                             "openWorldHint": False},
             "inputSchema": {"type": "object", "required": ["data"],
                             "properties": {"data": {"type": "string"}}}},
            {"name": "list", "annotations": {"readOnlyHint": True},
             "inputSchema": {"type": "object"}}]


def server(storage):
    def invoke(name, args):
        if name == "put":
            storage.append(args["data"])
        return {"content": [], "structuredContent": {"items": list(storage)}}
    return invoke


class PersistenceTests(unittest.TestCase):
    def test_restart_and_fresh_control(self):
        storage = []
        probe = Probe(tools())
        stores = {"original": storage, "empty": []}
        steps = probe.sessions()
        self.assertEqual([folder for _, folder in steps], ["original", "original", "empty", "original"])
        for callback, folder in steps:
            callback(server(stores[folder]))
        self.assertEqual(storage, [probe.token])
        self.assertEqual(stores["empty"], [])

    def test_loss_after_negative_control(self):
        probe = Probe(tools())
        storage = []
        probe.write(server(storage))
        probe.reopen(server(storage))
        probe.control(server([]))
        storage.clear()
        with self.assertRaisesRegex(ValueError, "missing after negative control"):
            probe.recover(server(storage))
        self.assertEqual(storage, [])

    def test_linked_record(self):
        probe = Probe(tools())
        records = {}

        def invoke(name, args):
            if name == "put":
                records["item:1"] = args["data"]
                return {"content": [{"type": "resource_link", "uri": "item:1"}]}
            return {"content": [], "structuredContent": {"count": len(records)}}

        def resources(uri=None):
            return set(records) if uri is None else [records[uri]]

        probe.write(invoke, resources)
        probe.reopen(invoke, resources)
        probe.control(invoke, lambda: set())
        probe.recover(invoke, resources)
        records["item:1"] = "changed"
        with self.assertRaisesRegex(ValueError, "missing after negative control"):
            probe.recover(invoke, resources)

    def test_changed_contract(self):
        probe = Probe(tools())
        current = tools()
        probe.check_live(current)
        current[0]["annotations"]["destructiveHint"] = True
        with self.assertRaisesRegex(ValueError, "contract changed"):
            probe.check_live(current)

    def test_loss_and_leak(self):
        storage = []
        probe = Probe(tools())
        probe.write(server(storage))
        with self.assertRaisesRegex(ValueError, "missing after"):
            probe.reopen(server([]))
        with self.assertRaisesRegex(ValueError, "empty storage"):
            probe.control(server(storage))

    def test_no_write_or_only_echo(self):
        probe = Probe(tools())
        with self.assertRaisesRegex(ValueError, "not observable"):
            probe.write(lambda name, args: {"content": [], "structuredContent": args})
        with self.assertRaisesRegex(ValueError, "baseline"):
            probe.write(server([probe.token]))

    def test_skip_unsafe_and_ineligible(self):
        writer, reader = tools()
        for items in ([writer], [reader], []):
            self.assertIsNone(Probe(items).plan)
        for hint in ("destructiveHint", "openWorldHint"):
            unsafe = dict(writer, annotations={**writer["annotations"], hint: True})
            self.assertIsNone(Probe([unsafe, reader]).plan)
        writer["inputSchema"]["properties"]["data"] = {"const": "fixed"}
        self.assertIsNone(Probe([writer, reader]).plan)
