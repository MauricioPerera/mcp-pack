"""Private decisions are portable, not a log of the user's data."""
import copy
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

from authoring import attachment, autonomy, memory, routines, table_probes
from authoring.multi_table import Table
import test_learning


class Records(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.table = Table("unrelated.csv", ["Category", "Count"], ",")
        self.key = routines.shape([self.table])
        self.selected = dict.fromkeys(routines.PINS, "1" * 64)
        self.selected.update(tool="count", probesSha256="2" * 64,
                             binding=dict(method="single", fields={"x": routines.table_key(self.table)}, versions=[]))

    def write(self, parents, selection, key=None):
        d = self.root / str(len(list(self.root.iterdir())))
        d.mkdir()
        identity = routines.stage(d, key or self.key, parents, selection)
        path, _ = routines.pending(d)
        self.assertNotIn("unrelated", path.read_text())
        self.assertNotIn("Category", path.read_text())
        path.rename(self.root / path.name)
        return identity

    def test_shape_ignores_transport_and_rows_not_ordered_columns_format_or_arity(self):
        other = Table("file.tsv", ["1", "2"], "\t")
        self.assertEqual(self.key, routines.shape([Table("other.csv", ["category ", "COUNT"], ",")]))
        self.assertEqual(routines.shape([other, self.table]), routines.shape([self.table, other]))
        for tables in ([self.table, self.table], [other], [self.table._replace(delimiter="\t")],
                       [self.table._replace(names=["Count", "Category"])]):
            self.assertNotEqual(routines.shape(tables), self.key)
        with self.assertRaises(ValueError):
            routines.shape([self.table._replace(names=["same", " Same"])])

    def test_parallel_writes_require_confirmation_and_revocation_is_order_independent(self):
        first = self.write([], self.selected)
        fork = self.write([], dict(self.selected, tool="other"))
        paths = routines.files(self.root)
        active = routines.heads(paths)
        self.assertEqual(set(active[self.key]), {first, fork})
        self.assertEqual(list(routines.inventory(active))[0]["status"], "conflict")
        winner = self.write(active[self.key], self.selected)
        current = routines.heads(routines.files(self.root))
        self.assertEqual(list(current[self.key]), [winner])
        revocation = self.write([winner], None)
        records = dict(reversed(list(routines.files(self.root).items())))
        self.assertEqual(routines.heads(records), {self.key: {revocation: None}})
        self.assertFalse(list(routines.inventory(routines.heads(records))))
        del records[next(k for k in records if first in k)]
        with self.assertRaisesRegex(ValueError, "predecessor"):
            routines.heads(records)

    def test_record_requires_canonical_bytes_pins_and_exact_binding(self):
        self.write([], self.selected)
        path, = routines.files(self.root).values()
        original = path.read_bytes()
        path.write_bytes(original + b" ")
        with self.assertRaisesRegex(ValueError, "fingerprint"):
            routines.read_record(path)
        for prop, bad in [("tool", "../unverified"), ("contractSha256", "bad"), ("payload", "untrusted"),
                          ("binding", dict(method="single", fields={"x": "f"*64}, versions=[]))]:
            with self.subTest(prop=prop), self.assertRaises(ValueError):
                self.write([], dict(self.selected, **{prop: bad}))
        with self.assertRaises(ValueError):
            self.write([], None)

    def test_rejects_record_from_another_layout_as_predecessor(self):
        first = self.write([], self.selected)
        self.write([first], None, key="c"*64)
        with self.assertRaisesRegex(ValueError, "predecessor"):
            routines.heads(routines.files(self.root))


class PrivateChoice(unittest.TestCase):
    # Existing fixture verifies package metadata but deliberately cannot execute.
    fixture = test_learning.Learning.fixture
    rehash = test_learning.Learning.rehash
    learn = test_learning.Learning.learn
    page = test_learning.Learning.page
    lookup = test_learning.Learning.lookup
    native = test_learning.Learning.native

    def setUp(self):
        test_learning.Learning.setUp(self)
        self.path = self.root / "data.csv"
        self.path.write_bytes(b"key,value\nprivate,55\n")
        self.flags = self.native(self.path)
        self.lookup(self.index)
        for file in (self.index, self.obj):
            shutil.copy(file, self.inbox)
        cases = [dict(tool="echo", input={"text": f"key,value\nx,{n}\n"}, expected={"text": str(n)})
                 for n in range(3)]
        self.doc = self.enterContext(patch.object(table_probes, "document", return_value={"acceptance_tests": cases}))
        preview = self.learn(*self.flags, "--choices")
        self.selection = preview["choices"][0]["id"]
        self.key = preview["routine"]["shapeSha256"]
        self.args = (*self.flags, "--remember", self.selection, "--reuse-only")

    def save(self):
        def accept(*args, **kw):
            if "invocation" in kw:
                return {"structuredContent": {"text": "private result"}}
            return {"passed": 3}
        with patch.object(autonomy.accept, "run", side_effect=accept):
            result = self.learn(*self.args)
        self.assertEqual(result["status"], "used")
        src = Path(result["persistence"]["files"][0]["path"])
        record = self.inbox / src.name
        record.write_bytes(src.read_bytes())
        self.assertEqual(self.learn()["routine"]["status"], "remembered")
        self.assertNotIn("private", record.read_text())
        self.assertEqual(self.learn(*self.flags)["status"], "needs_lookup")
        self.lookup(self.index, record)
        return record

    def test_id_and_consent_are_distinct_from_silent_inspection(self):
        self.assertEqual(self.learn(*self.flags)["routine"]["status"], "unselected")
        for args in [("--remember", self.selection), ("--remember", "", "--reuse-only"),
                     ("--choose", "0000", "--reuse-only"), ("--roles", "x"),
                     ("--choices", "--reuse-only")]:
            with self.subTest(args=args), self.assertRaises(ValueError):
                self.learn(*self.flags, *args)
        self.assertIsNone(routines.pending(self.inbox))

    def test_independent_searches_validate_both_cursor_chains_before_loading_anything(self):
        name = Path(routines.PREFIX + "7" * 64 + ".json")
        queries = {"indexes": self.page(self.index),
                   "routines": [self.page(next_cursor="next"), self.page(name, cursor="next")]}
        result = self.lookup(pages=queries)
        self.assertEqual(result["lookup"]["pages"], 3)
        self.assertEqual(result["missingRoutines"], [name.name])
        queries["routines"].pop()
        with self.assertRaisesRegex(ValueError, "more search pages"):
            self.lookup(pages=queries)
        self.assertEqual(self.learn(*self.flags)["status"], "needs_lookup")
        with self.assertRaisesRegex(ValueError, "private search failed"):
            self.lookup(pages={"indexes": self.page(self.index), "routines": self.page(isError=True)})
        with self.assertRaisesRegex(ValueError, "routine name"):
            self.lookup(self.index, Path("mcp-pack-routine-wrong.json"))

    def test_missing_bad_or_extra_decision_blocks_before_header_access(self):
        record = self.save()
        with patch.object(attachment, "header", side_effect=AssertionError("header opened")):
            raw = record.read_bytes()
            record.unlink()
            self.assertEqual(self.learn(*self.flags)["missingRoutines"], [record.name])
            record.write_bytes(raw + b" ")
            with self.assertRaisesRegex(ValueError, "fingerprint"):
                self.learn(*self.flags)
            record.write_bytes(raw)
            with self.assertRaisesRegex(ValueError, "unexpected routine"):
                self.lookup(self.index)

    def test_failed_check_or_bad_live_digest_cannot_create_preferences(self):
        with patch.object(autonomy, "match", return_value=([], [])), patch.object(attachment, "consume") as consume:
            self.assertEqual(self.learn(*self.args)["status"], "no_match")
            consume.assert_not_called()
        self.assertIsNone(routines.pending(self.inbox))
        self.lookup(self.index)
        with patch.object(autonomy.accept, "run", return_value={"passed": 3}):
            with self.assertRaisesRegex(ValueError, "SHA-256"):
                self.learn(*self.native(self.path, workspace_sha256="0"*64), "--remember",
                           self.selection, "--reuse-only")
        self.assertIsNone(routines.pending(self.inbox))
        self.assertEqual(self.learn(*self.flags)["status"], "needs_lookup")

    def test_different_witness_or_package_pin_cannot_fall_back(self):
        record = self.save()
        value = json.loads(record.read_bytes())
        with patch.object(attachment, "consume", side_effect=AssertionError("live rows")):
            for name in ("contractSha256", "packageSha256", "implementationSha256", "objectSha256", "probesSha256"):
                changed = copy.deepcopy(value)
                changed["selection"][name] = "c"*64
                record.unlink()
                raw = routines.encode(changed)
                record = self.inbox / (routines.PREFIX + memory.sha(raw) + ".json")
                record.write_bytes(raw)
                self.lookup(self.index, record)
                blocked = self.learn(*self.flags, "--reuse-only")
                self.assertEqual(blocked["status"], "needs_confirmation")
                self.assertEqual(blocked["lookup"]["status"], "ready")

    def test_changed_routine_during_verification_prevents_invocation(self):
        record = self.save()
        def remove_record(*args, **kwargs):
            if "checks" in kwargs:
                record.unlink()
            self.assertNotIn("invocation", kwargs)
            return {"passed": 3}
        with patch.object(autonomy.accept, "run", side_effect=remove_record):
            with self.assertRaisesRegex(ValueError, "routines changed"):
                self.learn(*self.flags, "--reuse-only")

    def test_conflict_stops_before_invocation_and_can_be_resolved(self):
        record = self.save()
        value = json.loads(record.read_bytes())
        value["selection"]["tool"] = "other"
        raw = routines.encode(value)
        other = self.inbox / (routines.PREFIX + memory.sha(raw) + ".json")
        other.write_bytes(raw)
        self.lookup(self.index, other, record)
        blocked = self.learn(*self.flags, "--reuse-only")
        self.assertEqual(blocked["routine"]["status"], "conflict")
        self.assertEqual(blocked["status"], "ambiguous")
        self.assertNotIn("result", blocked)
        self.assertEqual(self.learn(*self.flags, "--choices")["choices"][0]["id"], self.selection)
        revoke = self.learn("--forget-routine", self.key)
        self.assertEqual(revoke["persistence"]["status"], "save_routine")
        self.assertEqual(len(routines.pending(self.inbox)[1]["parents"]), 2)
