import unittest
from automation.records import Records
from test_persistence import tools, server


class RecordTests(unittest.TestCase):
    def test_partial_loss(self):
        data = []
        probe = Records(tools())
        probe.write(server(data))
        self.assertEqual(len(set(data)), 3)
        probe.reopen(server(data))
        probe.control(server([]))
        data.pop(1)
        with self.assertRaises(ValueError):
            probe.recover(server(data))

    def test_changed_record_and_control_leak(self):
        data = []
        probe = Records(tools())
        probe.write(server(data))
        with self.assertRaises(ValueError):
            probe.control(server([data[-1]]))
        data[0] += " changed"
        with self.assertRaisesRegex(ValueError, "changed"):
            probe.reopen(server(data))

    def test_dangling_or_reversed_links(self):
        write, read = tools()
        edge = dict(write, name="connect", inputSchema={"type": "object",
                    "required": ["source", "target"],
                    "properties": {key: {"type": "string"} for key in ("source", "target")}})
        probe = Records([write, read, edge])
        nodes, links = [], []

        def invoke(name, args):
            if name == "put":
                nodes.append(dict(args))
            if name == "connect":
                links.append(dict(args))
            return {"content": [], "structuredContent": {"nodes": nodes, "edges": links}}

        probe.write(invoke)
        probe.reopen(invoke)
        self.assertEqual(len(links), 2)
        middle = nodes.pop(1)
        with self.assertRaisesRegex(ValueError, "distinct record"):
            probe.recover(invoke)
        nodes.insert(1, middle)
        link = links[0]
        link["target"], link["source"] = link["source"], link["target"]
        with self.assertRaisesRegex(ValueError, "reversed"):
            probe.recover(invoke)
