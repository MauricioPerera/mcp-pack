"""Black-box matching and access boundaries for batches of private tables."""
import csv
import io
from itertools import permutations
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from authoring import attachment, autonomy, gate, lookup, memory, multi_table, table_probes
from authoring.multi_table import Table


def inputs(**fields):
    return {"type": "object", "properties": fields, "required": list(fields), "additionalProperties": False}


def tool(**fields):
    return dict(name="operation", description="Calculate a total",
                inputSchema=inputs(**fields), outputSchema=inputs(total={"type": "integer"}))


TEXT = {"type": "string"}
PAIR = tool(source=TEXT, result=TEXT)
ROWS = {"type": "array", "items": inputs(label=TEXT, quantity={"type": "integer"})}


def examples():
    return [dict(id="sample" + str(i), tool="operation",
                 input=dict(source=f"code,tag\nA,{i}\n", result=f"code,tag\nA,{i+1}\n"),
                 expected={"total": i + 1}) for i in range(3)]


class Matching(unittest.TestCase):
    def test_uniqueness_matches_exhaustive_three_way_reference(self):
        for mask in range(1 << 9):
            edges = {i: {j for j in range(3) if mask & (1 << (i * 3 + j))} for i in range(3)}
            answers = [p for p in permutations(range(3)) if all(j in edges[i] for i, j in enumerate(p))]
            picked = multi_table.match_slots(edges)
            if not answers:
                self.assertIsNone(picked)
                continue
            self.assertIn(tuple(picked[i] for i in range(3)), answers)
            unique = all(multi_table.match_slots(edges, edge) is None for edge in picked.items())
            self.assertEqual(unique, len(answers) == 1)

    def test_numeric_versions_do_not_use_transport_or_sorted_property_order(self):
        fields = ["source", "result"]
        for names, expected in [
            (["File_v10.csv", "file_v2.csv"], ({"source": 1, "result": 0}, "versions")),
            (["V1.12.csv", "v1.2.csv"], ({"source": 1, "result": 0}, "versions")),
            (["result.csv", "source.csv"], ({"source": 1, "result": 0}, "field_names")),
            (["file_v01.csv", "file_v1.csv"], (None, "ambiguous")),
            (["a_v1.csv", "b_v2.csv"], (None, "ambiguous")),
            (["a.csv", "b.csv"], (None, "ambiguous")),
        ]:
            tables = [Table(name, ["code", "number", "zone"], ",") for name in names]
            self.assertEqual(multi_table.assign(PAIR, fields, tables, examples()), expected)
        unordered = tool(source=TEXT, result=TEXT)
        unordered["inputSchema"]["required"] = []
        tables = [Table(name, ["code", "tag"], ",") for name in ["v2.csv", "v1.csv"]]
        self.assertEqual(multi_table.assign(unordered, fields, tables, examples()), (None, "ambiguous"))

    def test_different_headers_drive_three_inputs_including_structured_tsv(self):
        t = tool(alpha=TEXT, beta=ROWS, gamma=TEXT)
        cases = [dict(input={"alpha": f"name,status\nZ,{i}\n", "beta": [{"quantity": i, "label": "X, Y"}],
                             "gamma": f"tag\tweight\nQ\t{i}\n"}, expected={"total": i}) for i in range(3)]
        tables = [Table("X.tsv", ["tag", "weight"], "\t"), Table("Y.csv", ["status", "name"], ","),
                  Table("Z.tsv", ["quantity", "label"], "\t")]
        roles = multi_table.slots(t["inputSchema"], 3)
        binding, reason = multi_table.assign(t, roles, tables, cases)
        self.assertEqual((binding, reason), ({"alpha": 1, "beta": 2, "gamma": 0}, "headers"))
        probes = table_probes.joint_probes(t, cases, binding, tables)
        self.assertEqual(len(probes), 3)
        for probe, case in zip(probes, cases):
            self.assertEqual(probe["input"]["beta"], case["input"]["beta"])
            self.assertEqual(probe["expected"], case["expected"])
            self.assertIn('"status","name"', probe["input"]["alpha"])
            self.assertIn('"tag"\t"weight"', probe["input"]["gamma"])

    def test_only_compatible_arity_and_table_types(self):
        self.assertEqual(multi_table.slots(inputs(text=TEXT), 2), [])
        self.assertEqual(multi_table.slots(inputs(a=TEXT, b={"type": "number"}), 2), [])
        self.assertEqual(multi_table.slots(inputs(a=TEXT, b=TEXT, c=ROWS), 2), [])
        schema = inputs(a=ROWS, b=ROWS)
        schema["properties"]["optional"] = TEXT
        self.assertEqual(multi_table.slots(schema, 2), ["a", "b"])

    def test_positive_pairs_only_and_consistent_projection_of_columns(self):
        tables = [Table(name, ["new", "code", "more"], ",") for name in ("v1.csv", "v2.csv")]
        assignment = {"source": 0, "result": 1}
        cases = examples()
        checks = table_probes.joint_probes(PAIR, cases, assignment, tables)
        self.assertEqual(len(checks), 3)
        for i, check in enumerate(checks):
            for j, key in enumerate(("source", "result")):
                parsed = list(csv.reader(io.StringIO(check["input"][key])))
                self.assertEqual(parsed, [["new", "code", "more"], ["0", "A", str(i + j)]])
            self.assertEqual(check["expected"], cases[i]["expected"])
        moved = [t._replace(names=t.names[::-1]) for t in tables]
        for before, after in zip(checks, table_probes.joint_probes(PAIR, cases, assignment, moved), strict=True):
            for field in assignment:
                self.assertEqual(list(csv.DictReader(io.StringIO(before["input"][field]))),
                                 list(csv.DictReader(io.StringIO(after["input"][field]))))
        self.assertFalse(table_probes.joint_probes(PAIR, [cases[0], cases[0]], assignment, tables))
        del cases[1]["expected"]
        cases[2]["input"]["result"] = "unrelated,table\n1,2\n"
        self.assertFalse(table_probes.joint_probes(PAIR, cases, assignment, tables))


class Batch(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.folder, self.store = self.root / "inbox", self.root / "private"
        self.folder.mkdir()
        self.store.mkdir()
        self.paths = [self.root / f"data_v{n}.csv" for n in (1, 2)]
        self.metadata = self.root / "message.json"
        self.receipts = []
        for n, path in enumerate(self.paths):
            path.write_bytes(f"code,weight\nhidden-{n},9\n".encode())
            self.receipts.append(dict(file_name=path.name, message_file_id=f"file_current{n}",
                                      file_id=f"file_current{n}", size_bytes=path.stat().st_size,
                                      workspace_sha256=memory.file_sha(path)))
        page = self.root / "search.json"
        page.write_text(json.dumps(dict(api_tool_source="files/search", external_connectors_accessed=False,
                                        results=[dict(surface="library", name=memory.INDEX + "2"*64 + ".json")],
                                        next_cursor=None, warnings=[])))
        lookup.refresh(self.folder, self.store, page)
        self.state = lookup.current(self.folder, self.store)
        self.proof = dict(source="files/search", status="consumed")

    def bind(self, receipts, paths=None):
        self.metadata.write_text(json.dumps(receipts))
        return attachment.bind(paths or self.paths, self.folder, self.store, self.state, None, self.metadata)

    def test_atomic_identity_for_all_files_and_receipts(self):
        a, b = self.receipts
        with patch.object(gate, "read_bytes", side_effect=AssertionError("read before verification")):
            for bad in [[a], [a, b, b], [a, a], [a, dict(b, file_id=a["file_id"])],
                        [a, dict(b, file_name="../unsafe.csv")], [a, dict(b, file_name="wrong.tsv")],
                        [dict(a, workspace_sha256="bad"), b], [a, dict(b, size_bytes=True)]]:
                with self.subTest(bad=bad), self.assertRaises(ValueError):
                    self.bind(bad)
            with self.assertRaisesRegex(ValueError, "duplicate attachment file"):
                self.bind(self.receipts, [self.paths[0]] * 2)
            self.bind(self.receipts)
            with self.assertRaisesRegex(ValueError, "changed since"):
                self.bind(self.receipts[::-1], self.paths[::-1])
            with self.assertRaisesRegex(ValueError, "changed since"):
                self.bind([a, dict(b, file_name="data_v3.csv")])
            self.assertEqual((self.folder / ".attachment-v1").stat().st_size, 64)

    def test_mismatched_second_digest_yields_no_arguments_and_no_partial_proof(self):
        a, b = self.receipts
        binding = self.bind([a, dict(b, workspace_sha256=a["workspace_sha256"])])
        with self.assertRaisesRegex(ValueError, "SHA-256 differs"):
            multi_table.consume(self.paths, self.folder, self.store, self.proof, PAIR["inputSchema"],
                                binding, {"source": 0, "result": 1})
        self.assertNotIn("inputs", self.proof)

    def test_competing_tools_must_pass_independently_before_any_live_access(self):
        binding = self.bind(self.receipts)
        entries = {k: dict(tools=[PAIR], contractSha256=k) for k in ["a", "b"]}
        local = [dict(entry, packageSha256=key) for key, entry in entries.items()]
        opt = SimpleNamespace(store=self.store, file=self.paths)
        doc = dict(acceptance_tests=examples())
        original = gate.read_bytes
        with patch.object(table_probes, "document", return_value=doc), \
                patch.object(gate, "read_bytes", wraps=original) as reads:
            table, plans = multi_table.suggest(self.paths, self.folder, self.store, entries, binding)
            self.assertEqual(table["status"], "verify_candidates")
            self.assertTrue(all(c.kwargs["header_only"] for c in reads.call_args_list))
            self.assertNotIn("hidden", json.dumps(plans))
            self.assertNotIn("data_v1", json.dumps(table))
        for count, expected in [(0, "no_match"), (2, "ambiguous")]:
            with patch.object(autonomy, "match", return_value=([None] * (count // 2), [])), \
                    patch.object(gate, "read_bytes", side_effect=AssertionError("must not open live rows")):
                outcome = multi_table.reuse(opt, self.folder, self.proof, binding, plans, entries, local, None)
                self.assertEqual(outcome["status"], expected)
                self.assertNotIn("result", outcome)
        with patch.object(autonomy, "match", side_effect=[([], []), ([(local[1], PAIR, {})], [])]), \
                patch.object(autonomy, "finish_reuse", return_value={"status": "used"}) as finish:
            multi_table.reuse(opt, self.folder, self.proof, binding, plans, entries, local, None)
            self.assertEqual(finish.call_args.args[0][0][0]["packageSha256"], "b")
            data = opt.open_input(PAIR["inputSchema"])
            self.assertEqual(data, {"source": self.paths[0].read_text(), "result": self.paths[1].read_text()})
            self.assertEqual([x["inputSha256"] for x in self.proof["inputs"]], list(map(memory.file_sha, self.paths)))

    def test_one_missing_object_blocks_all_matching_and_skips_incompatible_tools(self):
        binding = self.bind(self.receipts)
        entries = {"a": dict(tools=[PAIR]), "b": dict(tools=[PAIR], objectSha256="1" * 64),
                   "skip": dict(tools=[tool(x=TEXT)])}
        with patch.object(table_probes, "document", side_effect=[dict(acceptance_tests=examples()), None]) as read:
            table, plans = multi_table.suggest(self.paths, self.folder, self.store, entries, binding)
        self.assertEqual(read.call_count, 2)
        self.assertEqual(table["status"], "needs_objects")
        self.assertEqual(table["objects"], [memory.object_name(entries["b"])])
        self.assertIsNone(plans)
