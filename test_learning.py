"""Regression tests for learning across ephemeral homes. No network or host runtime installs."""
import argparse
from contextlib import chdir
import json
from pathlib import Path
import platform
import posixpath
import re
import shutil
import subprocess
import time
import unittest
from unittest.mock import Mock, patch
from zipfile import ZipFile

import pack
import test_memory
from authoring import attachment, autonomy, gate, learning, lookup, memory, project, sealed, table_probes


class DotPlugin(unittest.TestCase):
    def test_csv_entry_reaches_same_file_workflow_in_exported_plugin(self):
        # Test the installed layout. A relative reference can work in the repo yet
        # point to a file omitted from the allowlist used to build the archive.
        archive = Path(__file__).resolve().parent / "integrations" / "mcp-pack.zip"
        with ZipFile(archive) as z:
            def links(path):
                targets = re.findall(r"\]\(([^) ]+)\)", z.read(path).decode("utf-8"))
                return {posixpath.normpath(posixpath.join(posixpath.dirname(path), target))
                        for target in targets if target.endswith(".md")}

            base = "mcp-pack/skills/"
            route = base + "csv-adjunto-sin-texto/"
            batch = base + "varios-csv-sin-texto/"
            workflow = base + "procesar-archivo/"
            self.assertIn(workflow + "SKILL.md", links(route + "SKILL.md"))
            self.assertIn(workflow + "SKILL.md", links(batch + "SKILL.md"))
            self.assertIn(batch + "SKILL.md", links(route + "SKILL.md"))
            self.assertIn(workflow + "references/continuar.md", links(workflow + "SKILL.md"))
            instructions = z.read(workflow + "references/continuar.md").decode()
            # A standalone clone never needs a lookup payload. Keep the
            # network bootstrap separate from the local, private operation.
            prepare = "sh scripts/prepare.sh </dev/null"
            lookup = "sh mcp-pack/mcp-pack learn --lookup -"
            self.assertLess(instructions.index(prepare), instructions.index(lookup))
            self.assertNotIn("scripts/prepare.sh --lookup", instructions)
            self.assertIn(prepare, z.read(workflow + "SKILL.md").decode())
            for flag in ("message_file_id", "workspace_sha256", "size_bytes", "text_table",
                         "--attachment adjunto.json", "matched_transfer", "--reuse-only",
                         "mcp-pack-routine-", "missingRoutines", "--choose", "--remember",
                         "save_routine", "routine.status=applied"):
                self.assertIn(flag, instructions)
            self.assertIn(b"file_id", z.read(route + "SKILL.md"))
            joint = instructions.split("## Dos o más CSV o TSV en un mensaje")[1].split("## Archivo recibido")[0]
            for fragment in ('--file "$A" --file "$B"', "--attachment adjuntos.json", "file_name",
                             "message_file_id", "workspace_sha256", "lookup.inputs", "--reuse-only"):
                self.assertIn(fragment, joint)
            bootstrap = z.read(workflow + "scripts/prepare.sh")
            self.assertIn(b"credential.helper=", bootstrap)
            self.assertIn(b"http.extraHeader=", bootstrap)
            self.assertIn(b'test "$(git -C "$work/mcp-pack" rev-parse HEAD)" = "$rev"', bootstrap)
            self.assertIn(b"authoring/table_probes.py", bootstrap)
            self.assertIn(b"authoring/multi_table.py", bootstrap)
            self.assertIn(b"authoring/routines.py", bootstrap)
            self.assertIn(b"authoring/routine_selection.py", bootstrap)
            for entry in ("calculos-recurrentes", "procesar-datos"):
                self.assertEqual(z.read(base + entry + "/scripts/prepare.sh"), bootstrap)
            self.assertTrue(z.getinfo(workflow + "scripts/prepare.sh").external_attr >> 16 & 0o100)
            for entry in (route, batch, workflow):
                self.assertIn(b"allow_implicit_invocation: true", z.read(entry + "agents/openai.yaml"))


class Learning(unittest.TestCase):
    # Reuse the package fixture. Its implementation raises if accidentally executed.
    fixture = test_memory.Memory.fixture
    rehash = test_memory.Memory.rehash

    def setUp(self):
        test_memory.Memory.setUp(self)
        self.enterContext(chdir(self.root))
        self.vault = self.root / "remote"
        self.vault.mkdir()
        self.inbox = self.root / "mcp-pack-inbox"
        self.build = Mock(side_effect=AssertionError("must not build"))

    def learn(self, *args):
        parser = argparse.ArgumentParser()
        autonomy.add_commands(parser.add_subparsers(dest="action", required=True))
        opt = parser.parse_args(["learn", "--store", str(self.other), *map(str, args)])
        return learning.run(opt, pack.verify_files, self.build)

    def write_task(self, kind="local", usage="recurring"):
        path = self.root / "task.json"
        path.write_text(json.dumps({"goal": "Return the given text", "kind": kind, "usage": usage,
                                    "checks": [{"id": value, "input": {"text": value},
                                                "expected": {"text": value}} for value in ("first", "second")]}))
        return path

    def page(self, *files, **extra):
        page = dict(api_tool_source="files/search", external_connectors_accessed=False,
                    results=[dict(name=p.name, surface="library", library_file_id="private-id") for p in files],
                    warnings=[], next_cursor=None)
        return dict(page, **extra)

    def lookup(self, *files, pages=None):
        path = self.root / "search.json"
        path.write_text(json.dumps(self.page(*files) if pages is None else pages))
        return self.learn("--lookup", path)

    def start_protected(self, batch, *files):
        path = self.root / "pages.json"
        path.write_text(json.dumps(self.page(*files)))
        return self.learn("--lookup", path, "--batch", batch)

    def native(self, path, **extra):
        receipt = self.root / "receipt.json"
        info = dict(message_file_id="file_messageA", file_id="file_messageA",
                    size_bytes=path.stat().st_size, workspace_sha256=memory.file_sha(path))
        receipt.write_text(json.dumps(dict(info, **extra)))
        return "--file", path, "--attachment", receipt

    def test_protected_input_is_not_read_until_a_different_workspace_proves_the_indexes(self):
        shutil.copy(self.index, self.vault)
        data = self.root / "do-not-send.csv"
        data.write_bytes(b"Never show this in the challenge\n")
        with patch.object(gate, "read_payload", wraps=gate.read_payload) as read:
            sender = gate.Sender(self.vault, data)
            self.assertNotIn(data.name, json.dumps(sender.challenge()))
            self.assertNotIn("Never show", json.dumps(sender.challenge()))
            started = self.start_protected(sender.batch, self.index)
            self.assertEqual(started["status"], "needs_library")
            self.assertNotIn("receipt", started["lookup"])
            read.assert_not_called()
            shutil.copy(self.index, self.inbox)
            proof = self.learn()["lookup"]
            self.assertEqual((proof["status"], proof["batch"]), ("ready", sender.batch))
            read.assert_not_called()
            result = sender.release(proof["receipt"])
            self.assertEqual(result["data"], data.read_text())
            self.assertEqual(result["lookupId"], proof["id"])
            self.assertEqual(result["snapshotSha256"], proof["snapshotSha256"])
            with self.assertRaisesRegex(ValueError, "closed"):
                sender.release(proof["receipt"])
            read.assert_called_once()

    def test_closed_on_guess_replay_incomplete_or_changed_memory(self):
        extra = Path(memory.save(self.store, [memory.identify(self.fixture("extra"), pack.verify_files)])["index"])
        for p in (extra, self.index):
            shutil.copy(p, self.vault)
        data = self.root / "private.csv"
        data.write_bytes(b"sensitive")
        with patch.object(gate, "read_payload", side_effect=AssertionError("opened the data")):
            first = gate.Sender(self.vault, data)
            self.start_protected(first.batch, self.index)
            shutil.copy(self.index, self.inbox)
            with self.assertRaisesRegex(ValueError, "receipt"):
                first.release(self.learn()["lookup"]["receipt"])
            valid = gate.Sender(self.vault, data)
            self.start_protected(valid.batch, extra, self.index)
            shutil.copy(extra, self.inbox)
            proof = self.learn()["lookup"]
            for response in ("", "ready", "RC1-" + proof["id"] + "-" + proof["snapshotSha256"],
                             proof["receipt"], proof["receipt"] + " extra"):
                with self.assertRaises(ValueError):
                    gate.Sender(self.vault, data).release(response)
            (self.vault / extra.name).unlink()
            with self.assertRaisesRegex(ValueError, "changed"):
                valid.release(proof["receipt"])

    def test_empty_forged_and_expired_batches_cannot_release(self):
        data = self.root / "private.csv"
        data.write_bytes(b"sensitive")
        with self.assertRaisesRegex(ValueError, "index"):
            gate.Sender(self.vault, data)
        shutil.copy(self.index, self.vault)
        with patch.object(time, "monotonic", return_value=0):
            sender = gate.Sender(self.vault, data)
        for invalid in ("LP1-", "LP1-" + "g" * 32, sender.batch + "/x", "X" + sender.batch):
            with self.assertRaisesRegex(ValueError, "batch"):
                self.start_protected(invalid, self.index)
        with self.assertRaisesRegex(ValueError, "lookup"):
            self.learn("--batch", sender.batch)
        with self.assertRaisesRegex(ValueError, "index"):
            self.start_protected(sender.batch)
        self.start_protected(sender.batch, self.index)
        shutil.copy(self.index, self.inbox)
        receipt = self.learn()["lookup"]["receipt"]
        with patch.object(time, "monotonic", return_value=lookup.TTL), patch.object(gate, "read_payload") as read:
            with self.assertRaisesRegex(ValueError, "expired"):
                sender.release(receipt)
            read.assert_not_called()

    def test_proof_does_not_accept_public_hashes_or_another_lookup_id(self):
        shutil.copy(self.index, self.vault)
        data = self.root / "private.csv"
        data.write_bytes(b"private records")
        with patch.object(gate, "read_payload", side_effect=AssertionError("premature data access")):
            for kind in ("names", "index", "id", "file"):
                host = gate.Sender(self.vault, data)
                self.start_protected(host.batch, self.index)
                shutil.copy(self.index, self.inbox)
                verified = self.learn()["lookup"]
                identifier = verified["id"]
                if kind in ("names", "index"):
                    digest = verified["snapshotSha256"] if kind == "names" else memory.file_sha(self.index)
                    fake = gate.tag(bytes.fromhex(digest), host.batch, identifier)
                    response = f"RC1-{identifier}-{fake}"
                elif kind == "id":
                    response = verified["receipt"].replace(identifier, "f" * 32)
                else:
                    response = verified["receipt"]
                    data.write_bytes(b"different inputs")
                with self.assertRaises(ValueError):
                    host.release(response)

    def test_sender_rejects_input_aliases_and_closed_batches_before_payload_access(self):
        shutil.copy(self.index, self.vault)
        with self.assertRaisesRegex(ValueError, "outside"):
            gate.Sender(self.vault, self.vault / self.index.name)
        data = self.root / "local.txt"
        data.write_bytes(b"")
        with self.assertRaisesRegex(ValueError, "nonempty"):
            gate.Sender(self.vault, data)
        data.write_bytes(b"abc")
        sender = gate.Sender(self.vault, data)
        self.start_protected(sender.batch, self.index)
        shutil.copy(self.index, self.inbox)
        proof = self.learn()["lookup"]
        with patch.object(gate, "read_payload", side_effect=AssertionError("unexpected release")):
            with self.assertRaisesRegex(ValueError, "invalid receipt"):
                sender.release("")
            with self.assertRaisesRegex(ValueError, "closed"):
                sender.release(proof["receipt"])

    def test_receipt_is_not_issued_from_stale_or_consumed_state(self):
        batch = "LP1-" + "1" * 32
        self.start_protected(batch, self.index)
        shutil.copy(self.index, self.inbox)
        state = lookup.current(self.inbox, self.other)
        with patch.object(time, "time", return_value=state["issued"] + lookup.TTL):
            self.assertNotIn("lookup", self.learn())
        lookup.claim(self.inbox, self.other, state)
        self.assertNotIn("lookup", self.learn())

    @unittest.skipUnless(shutil.which("node"), "Node required for WebCrypto cross-check only")
    def test_offline_html_and_cli_share_receipts_and_never_open_rejected_files(self):
        extra = Path(memory.save(self.store, [memory.identify(self.fixture("second"), pack.verify_files)])["index"])
        files = sorted([extra, self.index], reverse=True)
        batch = "LP1-0123456789abcdef0123456789abcdef"
        self.start_protected(batch, *files)
        for p in files:
            shutil.copy(p, self.inbox)
        proof = self.learn()["lookup"]
        case = dict(indexes=[dict(name=p.name, text=p.read_bytes().decode()) for p in files],
                    batch=batch, receipt=proof["receipt"], snapshot=proof["snapshotSha256"], id=proof["id"])
        script = Path(__file__).resolve().parent / "automation" / "gate.mjs"
        output = subprocess.check_output(["node", script], input=json.dumps(case).encode(), timeout=20)
        token = output.decode().strip().removeprefix(sealed.LABEL)
        self.assertRegex(token, sealed.TOKEN)
        if platform.system() == "Linux" and platform.machine() in ("x86_64", "aarch64"):
            source = self.root / "sealed.txt"
            source.write_bytes(output)
            schema = {"type": "object", "properties": {"text": {"type": "string"}},
                      "required": ["text"], "additionalProperties": False}
            proof.update(status="consumed", batch=token.split(".")[0])
            with patch.object(project, "KIT", script.parent.parent / "portable"):
                self.assertEqual(sealed.consume(source, self.inbox, self.other, proof, schema),
                                 {"text": "Nombre,Valor\nPiñón,37\n"})
                with self.assertRaisesRegex(ValueError, "already used"):
                    sealed.consume(source, self.inbox, self.other, proof, schema)
                modified = token[:-16] + ("C" if token[-16] != "C" else "X") + token[-15:]
                source.write_bytes(modified.encode())
                with self.assertRaisesRegex(ValueError, "authentication"):
                    sealed.consume(source, self.inbox, self.store, proof, schema)

    def test_sealed_rejects_other_lookup_types_and_plaintext_before_task_selection(self):
        args = ("missing.json", "--reuse-only", "--sealed", "hidden.txt")
        with patch.object(sealed, "crypt", side_effect=AssertionError("decrypted early")):
            self.assertEqual(self.learn(*args)["status"], "needs_lookup")
            self.lookup(self.index)
            with self.assertRaisesRegex(ValueError, "LP2"):
                self.learn(*args)
            self.start_protected("LP1-" + "9" * 32, self.index)
            with self.assertRaisesRegex(ValueError, "LP2"):
                self.learn(*args)
            self.start_protected("LP2-" + "3" * 32, self.index)
            self.assertEqual(self.learn(*args)["status"], "needs_library")
            shutil.copy(self.index, self.inbox)
            self.assertNotIn("receipt", self.learn()["lookup"])
            for wrong in [("missing.json", "--input", "plain.json"), ("missing.json", "--tool", "schema"),
                          ("missing.json", "--sealed", "hidden.txt"), (*args, "--input", "plain.json"),
                          (*args, "--empty"), (*args, "--library", self.vault)]:
                with self.assertRaisesRegex(ValueError, "LP2"):
                    self.learn(*wrong)
            task = self.write_task()
            self.assertEqual(self.learn(task, *args[1:])["status"], "needs_objects")
            shutil.copy(self.obj, self.inbox)
            with patch.object(autonomy, "match", return_value=([], [])):
                self.assertEqual(self.learn(task, *args[1:])["status"], "no_match")

    def test_protected_inputs_bind_time_batch_and_current_snapshot_before_decryption(self):
        batch = "LP2-" + "b" * 32
        self.start_protected(batch, self.index)
        shutil.copy(self.index, self.inbox)
        proof = self.learn()["lookup"]
        token = self.root / "message"
        prefix = f"{batch}.{int(time.time())}.csv."
        payload = sealed.encode(b"fake" * 9)
        with patch.object(sealed, "crypt", side_effect=AssertionError("decrypted early")):
            with self.assertRaisesRegex(ValueError, "consumed"):
                sealed.consume(token, self.inbox, self.other, proof, {})
            proof["status"] = "consumed"
            for data in (prefix + payload + "*", prefix + payload + " extra",
                         prefix.replace(batch, "LP2-" + "c" * 32) + payload,
                         f"{batch}.{int(time.time()) - lookup.TTL}.csv.{payload}",
                         f"{batch}.{int(time.time()) + 300}.csv.{payload}"):
                token.write_text(data)
                with self.assertRaises(ValueError):
                    sealed.consume(token, self.inbox, self.other, proof, {})
            token.write_text(prefix + payload)
            proof["snapshotSha256"] = "0" * 64
            with self.assertRaisesRegex(ValueError, "indexes changed"):
                sealed.consume(token, self.inbox, self.other, proof, {})
            self.assertFalse((self.other / ".received").exists())

    def test_encrypted_table_uses_schema_types_and_rejects_ambiguous_columns(self):
        row = {"type": "object", "properties": {"sede": {"type": "string"},
                "dias": {"type": "integer"}, "cupo": {"type": "number"}}}
        schema = {"properties": {"turnos": {"type": "array", "items": row}}}
        content = 'Días,SEDE,Por cupo\r\n03,"A, B",2.5\n'.encode()
        expected = {"turnos": [{"dias": 3, "sede": "A, B", "cupo": 2.5}]}
        self.assertEqual(sealed.arguments(content, "csv", schema), expected)
        self.assertEqual(sealed.arguments('Sede\tDías\tCupo\nA, B\t3\t2.5'.encode(), "tsv", schema), expected)
        self.assertEqual(sealed.arguments(json.dumps(expected).encode(), "json", schema), expected)
        for bad in (b"", b"dias,dias\n1,2", b"nothing\na", b"sede,dias\nA",
                    b"dias\n-4.2", b"sede,dias,por dias\na,1,2"):
            with self.assertRaises(ValueError):
                sealed.arguments(bad, "csv", schema)
        row["properties"]["d\u00edas"] = {"type": "integer"}
        with self.assertRaisesRegex(ValueError, "ambiguous"):
            sealed.arguments(content, "csv", schema)

    def test_no_task_with_only_a_warm_cache_a_list_of_names_or_an_empty_claim(self):
        self.inbox.mkdir()
        plan = self.inbox / "expected-indexes.txt"
        plan.write_text(self.index.name + "\n")
        shutil.copy(self.index, self.inbox)
        self.learn()
        for args in [(), ("--empty",), ("--reuse-only",), ("--tool", "missing")]:
            result = self.learn("unread-task", "--input", "unread-input", *args)
            self.assertEqual((result["decision"], result["status"]), ("defer", "needs_lookup"))
            self.assertNotIn("result", result)
        self.build.assert_not_called()

    def test_lookup_pins_all_pages_and_never_persists_the_response(self):
        extra = Path(memory.save(self.store, [memory.identify(self.fixture("extra"), pack.verify_files)])["index"])
        pages = [{"isError": False, "structuredContent": self.page(self.index, next_cursor="private-cursor")},
                 {"cursor": "private-cursor", "isError": False, "structuredContent": self.page(extra, self.index)}]
        result = self.lookup(pages=pages)
        self.assertEqual(result["lookup"]["pages"], 2)
        self.assertEqual(result["missingIndexes"], sorted([self.index.name, extra.name]))
        shutil.copy(self.index, self.inbox)
        self.assertEqual(self.learn("unread-task", "--empty")["missingIndexes"], [extra.name])
        shutil.copy(extra, self.inbox)
        ready = self.learn()
        self.assertEqual(ready["lookup"]["status"], "ready")
        for root in (self.other, self.inbox):
            for p in root.rglob("*"):
                if p.is_file():
                    self.assertNotIn(b"private-id", p.read_bytes())
                    self.assertNotIn(b"private-cursor", p.read_bytes())

    def test_failed_search_invalidates_any_earlier_lookup(self):
        for bad in [[], {}, {"isError": True, "structuredContent": self.page()},
                    self.page(warnings=["partial"]), self.page(next_cursor="more"),
                    [self.page(next_cursor="more"), self.page(cursor="wrong")],
                    [self.page(), self.page()], self.page(external_connectors_accessed=True),
                    self.page(api_tool_source="other"), self.page(results=[{"surface": "other", "name": "x"}]),
                    self.page(Path("mcp-pack-memory-bad.json")),
                    self.page(results=[{"surface": "library", "name": "../" + self.index.name}])]:
            with self.subTest(bad=bad):
                self.lookup()
                with self.assertRaises(ValueError):
                    self.lookup(pages=bad)
                self.assertEqual(self.learn("missing", "--empty")["status"], "needs_lookup")
        with patch.object(time, "time", return_value=1000):
            self.lookup()
        self.assertEqual(self.learn("missing", "--empty")["status"], "needs_lookup")

    def test_file_selection_requires_all_private_indexes_and_a_live_lookup(self):
        with patch.object(gate, "read_bytes", side_effect=AssertionError("opened before lookup")):
            path = self.root / "input.csv"
            self.assertEqual(self.learn("--file", path)["status"], "needs_lookup")
            pending = self.lookup(self.index)
            self.assertNotIn("fileTicket", pending["lookup"])
            self.assertEqual(self.learn("--file", path)["status"], "needs_library")
            shutil.copy(self.index, self.inbox)
            ready = self.learn()
            token = ready["lookup"]["fileTicket"]
            self.assertRegex(token, r"^PA1-[0-9]{10}-[0-9a-f]{32}$")
            self.assertNotIn(ready["lookup"]["id"], token)
            with self.assertRaisesRegex(ValueError, "expired file lookup"):
                self.learn("--file", path, "--ticket", "xxxxx")
            changed = self.lookup(self.index)
            self.assertNotEqual(token, changed["lookup"]["fileTicket"])
            with self.assertRaisesRegex(ValueError, "expired file lookup"):
                self.learn("--file", path, "--ticket", token)
            with patch.object(time, "time", return_value=time.time() + lookup.TTL + 1):
                self.assertEqual(self.learn("--file", path)["status"], "needs_lookup")
            for prefix in ("LP1-", "LP2-"):
                reserved = self.start_protected(prefix + "0" * 32, self.index)
                self.assertNotIn("fileTicket", reserved["lookup"])
                with self.assertRaisesRegex(ValueError, "fresh private file lookup"):
                    self.learn("--file", path)

    def test_no_live_file_access_for_failed_or_ambiguous_checks(self):
        self.lookup(self.index)
        shutil.copy(self.index, self.inbox)
        task = self.write_task()
        path = self.root / "secret.csv"
        path.write_bytes(b"field\nsensitive\n")
        flags = (task, "--reuse-only", *self.native(path))
        with patch.object(gate, "read_bytes", side_effect=AssertionError("opened before verification")):
            self.assertEqual(self.learn(*flags)["status"], "needs_objects")
            shutil.copy(self.obj, self.inbox)
            for n, status in [(0, "no_match"), (2, "ambiguous")]:
                with patch.object(autonomy, "match", return_value=([None] * n, [])):
                    self.assertEqual(self.learn(*flags)["status"], status)
                    self.assertEqual(self.learn()["lookup"]["status"], "ready")
            for extra in [("--input", "something"), ("--library", self.vault), ("--empty",),
                          ("--sealed", "x"), ("--tool", "tool.json")]:
                with self.assertRaises(ValueError):
                    self.learn(*flags, *extra)
            with self.assertRaises(ValueError):
                self.learn(task, "--file", "secret.csv")

    def test_raw_attachment_keeps_original_bytes_and_consumes_the_lookup_once(self):
        self.lookup(self.index)
        shutil.copy(self.index, self.inbox)
        shutil.copy(self.obj, self.inbox)
        task = self.write_task()
        path = self.root / "input.csv"
        raw = b"\xef\xbb\xbflabel,count\r\nBoston,5\r\n"
        path.write_bytes(raw)
        ready = self.learn()["lookup"]
        flags = (task, "--reuse-only", "--file", path, "--ticket", ready["fileTicket"])

        def run(*a, **kw):
            self.assertIsNone(lookup.current(self.inbox, self.other))
            self.assertEqual(kw["invocation"][1], {"text": raw.decode("utf-8-sig")})
            return {"isError": False}

        with patch.object(autonomy, "match", side_effect=lambda _, items, pin:
                          ([(items[0], items[0]["tools"][0], {})], [])), \
                patch.object(autonomy.accept, "run", side_effect=run) as invoked:
            used = self.learn(*flags)
            self.assertEqual(used["status"], "used")
            self.assertEqual(used["lookup"]["status"], "consumed")
            self.assertEqual(used["lookup"]["id"], ready["id"])
            self.assertEqual(used["lookup"]["inputSha256"], memory.sha(raw))
            self.assertEqual(used["lookup"]["inputBytes"], len(raw))
            self.assertEqual(used["persistence"], {"status": "unchanged"})
            self.assertEqual(self.learn(*flags)["status"], "needs_lookup")
            invoked.assert_called_once()
        self.assertFalse(any(b"Boston" in p.read_bytes() for p in self.other.rglob("*") if p.is_file()))

    def test_header_suggestion_is_generic_and_does_not_peek_at_rows(self):
        f = self.root / "example.csv"
        f.write_bytes("Código,Precio por pieza\r\n".encode() + b"\xffnever-decode-data\n")
        row = {"type": "object", "required": ["codigo", "pieza"],
               "properties": {"codigo": {"type": "string"}, "pieza": {"type": "number"}}}
        schema = {"type": "object", "properties": {"entries": {"type": "array", "items": row}}}
        entry = {"tools": [{"name": "sum", "inputSchema": schema}]}
        entries = {"a": entry}

        def suggest():
            table, synthetic = attachment.suggest(f, self.inbox, self.other, entries)
            self.assertIsNone(synthetic)
            return table

        self.assertEqual(suggest(), {"status": "candidate", "candidates": [{"packageSha256": "a", "tool": "sum"}],
                                     "columns": 2})
        entries["b"] = entry
        self.assertEqual(suggest()["status"], "ambiguous")
        for header in ["codigo", "codigo,codigo", "codigo,secret", "codigo,pieza,nope"]:
            f.write_text(header + "\nredacted\n")
            self.assertEqual(suggest()["status"], "no_match")
        f.write_bytes(b'"missing closing quote\nredacted\n')
        with self.assertRaisesRegex(ValueError, "invalid UTF-8 table header"):
            suggest()

    def test_attachment_rejects_aliases_and_bad_data_without_including_input(self):
        self.inbox.mkdir()
        f = self.inbox / "x.csv"
        f.write_bytes(b"col\nsecret\n")
        with self.assertRaisesRegex(ValueError, "outside private memory"):
            attachment.payload(f, self.inbox, self.other)
        f = self.root / "data.json"
        f.write_bytes(b'{"text": "hidden secret"')
        with self.assertRaisesRegex(ValueError, "^attachment is incompatible with the verified schema$"):
            attachment.consume(f, self.inbox, self.other,
                               {"source": "files/search", "status": "consumed"}, {})
        with self.assertRaisesRegex(ValueError, "not consumed"):
            attachment.consume(f, self.inbox, self.other, {"source": "files/search", "status": "ready"}, {})

    def test_same_name_never_authorizes_a_different_transfer(self):
        self.lookup(self.index)
        shutil.copy(self.index, self.inbox)
        current = self.root / "data.csv"
        stale = self.vault / current.name
        current.write_bytes(b"label,count\nnew,9\n")
        stale.write_bytes(b"label,count\nold,1\n")
        with patch.object(gate, "read_bytes", side_effect=AssertionError("premature read")):
            with self.assertRaisesRegex(ValueError, "current-message"):
                self.learn("--file", stale)
            with self.assertRaisesRegex(ValueError, "separate the transfer"):
                self.learn("--file", current, "--attachment", current)
            for change in ({"file_id": "file_messageB"}, {"size_bytes": 1}, {"size_bytes": True},
                           {"workspace_sha256": "a"}, {"message_file_id": None}, {"extra": True}):
                with self.subTest(change=change), self.assertRaises(ValueError):
                    self.learn(*self.native(current, **change))
        flags = self.native(current)
        result = self.learn(*flags)
        self.assertEqual(result["status"], "needs_objects")
        self.assertNotIn("file_message", json.dumps(result))
        self.assertNotIn("file_message", (self.inbox / ".attachment-v1").read_text())
        with self.assertRaisesRegex(ValueError, "changed since"):
            self.learn("--file", stale, *flags[-2:])
        with self.assertRaisesRegex(ValueError, "changed since"):
            self.learn(*self.native(current, file_id="file_messageB", message_file_id="file_messageB"))
        with self.assertRaisesRegex(ValueError, "changed since"):
            self.learn("--file", current, "--ticket", result["lookup"]["fileTicket"])
        self.lookup(self.index)
        self.assertEqual(self.learn(*self.native(stale))["status"], "needs_objects")

    def test_wrong_digest_or_changed_bytes_cannot_reach_real_invocation(self):
        self.lookup(self.index)
        shutil.copy(self.index, self.inbox)
        shutil.copy(self.obj, self.inbox)
        path = self.root / "input.csv"
        path.write_bytes(b"label,count\nX,5\n")
        task = self.write_task()
        with patch.object(autonomy, "match", side_effect=lambda _, items, pin:
                          ([(items[0], items[0]["tools"][0], {})], [])), \
                patch.object(autonomy.accept, "run", side_effect=AssertionError("received mismatched upload")):
            flags = self.native(path, workspace_sha256=memory.sha(b"label,count\nX,4\n"))
            with self.assertRaisesRegex(ValueError, "SHA-256 differs"):
                self.learn(task, "--reuse-only", *flags)
            self.assertEqual(self.learn(*flags)["status"], "needs_lookup")
            self.lookup(self.index)
            flags = self.native(path)
            self.assertEqual(self.learn(*flags)["table"]["status"], "no_match")
            path.write_bytes(b"label,count\nX,32\n")
            with self.assertRaisesRegex(ValueError, "size differs"):
                self.learn(task, "--reuse-only", *flags)

    def test_text_examples_require_positive_distinct_tables_and_preserve_results(self):
        tool = self.entry["tools"][0]
        def case(value, positive=True):
            row = dict(tool=tool["name"], input={"text": value})
            return dict(row, expected={"text": "out"}) if positive else dict(row, expected_error={})

        a, b = "Name,Amount\nA,4\n", 'Name,Amount\n"B, C",9\n'
        def probes(*cases, names=("Name", "Amount"), delim=","):
            return table_probes.probes({"acceptance_tests": list(cases)}, tool, "text", names, delim)

        for bad in (case(b, False), case(a), case("Name,Amount\n"), case("Name,Amount\nx\n"),
                    case('"Name",Amount\r\nA,4\r\n'), case(b.replace("Amount", "Other")),
                    case("Name,Amount\n\"unfinished,1\n"), case("anything")):
            self.assertFalse(probes(case(a), bad))
        moved = probes(case(a), case(b), names=("Amount", "Name"))
        self.assertEqual([table_probes.text_fixture(p["input"]["text"], ",") for p in moved], [
            (("amount", "name"), (("4", "A"),)), (("amount", "name"), (("9", "B, C"),))])
        self.assertFalse(probes(case(a), case("Amount,Name\n4,A\n")))  # same row twice
        self.assertFalse(probes(case(a), case(b), names=("Amount", "Amount")))
        self.assertFalse(probes(case(a), case(b), names=("Amount", "Name", "extra")))
        self.assertFalse(probes(case(a), case(b), delim="\t"))
        self.assertFalse(probes(case("X,X\n1,2\n"), case("X,X\n3,4\n"), names=("X", "X")))
        self.assertFalse(probes(case("X\n1\n"), case("X\n3\n"), names=("X",)))
        fresh = probes(case(a), case(b))
        self.assertEqual(len(fresh), 2)
        self.assertTrue(all(p["input"]["text"] not in (a, b) and p["expected"] == {"text": "out"}
                            for p in fresh))
        self.assertIn('"B, C"', fresh[1]["input"]["text"])
        self.assertEqual(len(probes(case("X\tY\n1\t2\n"), case("X\tY\n3\t4\n"),
                                    names=("X", "Y"), delim="\t")), 2)

    def test_text_and_structured_matches_compete_without_exposing_rows(self):
        f = self.root / "db.csv"
        f.write_bytes(b"name,count\n\xffnot valid rows\n")
        entry = self.entry
        package = entry["packageSha256"]
        row = {"type": "object", "properties": {"name": {"type": "string"}, "count": {"type": "integer"}}}
        schema = {"properties": {"records": {"type": "array", "items": row}}}
        entries = {package: entry, "other": {"tools": [{"name": "total", "inputSchema": schema}]}}
        facts, task = attachment.suggest(f, self.inbox, self.other, entries)
        self.assertEqual(facts["status"], "needs_objects")
        self.assertIsNone(task)
        examples = [{"tool": "echo", "input": {"text": "name,count\nX," + i + "\n"},
                     "expected": {"text": i}} for i in ("1", "2")]
        with patch.object(table_probes, "document", return_value={"acceptance_tests": examples}):
            facts, task = attachment.suggest(f, self.inbox, self.other, entries)
            self.assertEqual(facts["status"], "ambiguous")
            self.assertIsNone(task)
            del entries["other"]
            facts, task = attachment.suggest(f, self.inbox, self.other, entries)
            self.assertEqual(facts["status"], "candidate")
            self.assertEqual(facts["candidates"][0]["evidence"], "text_table")
            self.assertNotIn("name,count", json.dumps(facts))
            self.assertIsNone(autonomy.assess(task))

    def test_candidate_object_and_contract_are_pinned_before_header_matching(self):
        memory.import_files(self.other, [self.index, self.obj])
        self.assertEqual(table_probes.document(self.entry, self.other)["tools"], self.entry["tools"])
        with self.assertRaisesRegex(ValueError, "contract fingerprint"):
            table_probes.document(dict(self.entry, contractSha256="0" * 64), self.other)
        (self.other / "memory" / self.obj.name).write_bytes(b"bad")
        with self.assertRaisesRegex(ValueError, "object fingerprint"):
            table_probes.document(self.entry, self.other)

    def test_false_positive_text_header_fails_behavior_before_data_access(self):
        self.lookup(self.index)
        shutil.copy(self.index, self.inbox)
        shutil.copy(self.obj, self.inbox)
        path = self.root / "small.csv"
        path.write_bytes(b"key,value\n\xffnever-read-this\n")
        cases = [{"tool": "echo", "input": {"text": "key,value\nx," + n + "\n"},
                  "expected": {"text": n}} for n in ("3", "5")]
        calls = []

        def header_only(source, identity, *, header_only=False):
            self.assertTrue(header_only)
            return b"key,value\n"

        def reject(*args, **kwargs):
            self.assertNotIn("invocation", kwargs)
            checks = kwargs.get("checks", [])
            calls.append(len(checks))
            if checks:
                raise autonomy.accept.FailedCases({"failed": len(checks)})
            return {"ok": True}

        with patch.object(table_probes, "document", return_value={"acceptance_tests": cases}), \
                patch.object(gate, "read_bytes", side_effect=header_only), \
                patch.object(autonomy.accept, "run", side_effect=reject):
            result = self.learn("--reuse-only", *self.native(path))
        self.assertEqual(calls, [0, 2])
        self.assertEqual(result["status"], "no_match")
        self.assertEqual(result["candidates"][0]["status"], "different_behavior")
        self.assertEqual(result["lookup"]["status"], "ready")
        self.assertNotIn("inputSha256", result["lookup"])
        self.assertNotIn("result", result)
        self.assertFalse((self.other / "packages").exists())

    def test_consumption_is_single_use_even_on_invalid_input(self):
        self.lookup(self.index)
        shutil.copy(self.index, self.inbox)
        shutil.copy(self.obj, self.inbox)
        task = self.write_task()
        with patch.object(autonomy, "match", side_effect=lambda _, items, pin:
                          ([(items[0], items[0]["tools"][0], {})], [])):
            verified = self.learn(task, "--reuse-only")
            self.assertEqual(verified["lookup"]["status"], "ready")
            with self.assertRaises((ValueError, OSError)):
                self.learn(task, "--input", "missing")
            self.assertEqual(self.learn(task, "--input", "missing")["status"], "needs_lookup")

    def test_receipt_cannot_cross_workspaces_or_survive_replacement(self):
        self.lookup(self.index)
        initial = lookup.current(self.inbox, self.other)
        self.assertIsNone(lookup.current(self.inbox, self.store))
        shutil.copytree(self.inbox, self.root / "copy")
        self.assertIsNone(lookup.current(self.root / "copy", self.other))
        self.lookup(self.index)
        with self.assertRaisesRegex(ValueError, "changed"):
            lookup.claim(self.inbox, self.other, initial)
        active = lookup.current(self.inbox, self.other)
        lookup.claim(self.inbox, self.other, active)
        with self.assertRaisesRegex(ValueError, "already used"):
            lookup.claim(self.inbox, self.other, active)

    def test_index_change_during_selection_blocks_the_first_read_of_live_input(self):
        for mounted in (False, True):
            with self.subTest(mounted=mounted):
                flags = ("--library", self.vault) if mounted else ()
                if not mounted:
                    self.lookup(self.index)
                directory = self.vault if mounted else self.inbox
                index = Path(shutil.copy(self.index, directory))
                shutil.copy(self.obj, directory)
                task = self.write_task()

                def replace(_, items, pin):
                    index.unlink()
                    return [(items[0], items[0]["tools"][0], {})], []

                with patch.object(autonomy, "match", side_effect=replace):
                    with patch.object(autonomy, "read", wraps=autonomy.read) as read:
                        with self.assertRaisesRegex(ValueError, "indexes changed"):
                            self.learn(task, *flags, "--input", "unread.json")
                        # The first run can request the object, the next selects it.
                        self.assertTrue(read.call_args_list)
                        self.assertTrue(all(c.args == (task,) for c in read.call_args_list))

    def test_empty_lookup_is_not_a_license_to_ignore_stale_files(self):
        self.lookup(self.index)
        shutil.copy(self.index, self.inbox)
        self.assertEqual(self.lookup()["status"], "needs_lookup")
        self.assertEqual(self.learn("missing", "--empty")["status"], "needs_lookup")

    def test_empty_is_a_positive_assertion_and_missing_mount_is_not_created(self):
        task = self.write_task()
        self.assertEqual(self.learn(task, "--empty")["status"], "needs_lookup")
        self.lookup()
        self.assertEqual(self.learn(task, "--input", "missing")["status"], "needs_library")
        self.assertEqual(self.learn(task, "--empty")["status"], "needs_tool")
        with self.assertRaisesRegex(ValueError, "missing or linked directory"):
            self.learn("--library", "not-mounted", "--empty")
        self.assertFalse((self.root / "not-mounted").exists())
        self.assertFalse(self.other.exists())
        shutil.copy(self.obj, self.inbox)
        self.assertEqual(self.learn(task, "--empty")["status"], "needs_library")

    def test_same_simple_operation_routes_by_usage_in_an_empty_library(self):
        self.lookup()
        task = self.root / "totals.json"
        checks = [{"id": f"sample{i}", "input": {"start": a, "end": b},
                   "expected": {"elapsed": diff}}
                  for i, (a, b, diff) in enumerate([(0, 1, 1), (4, 4, 0), (8, 14, 6)])]
        for usage, expected in [("once", ("direct", "decided")),
                                ("recurring", ("create", "needs_tool"))]:
            with self.subTest(usage=usage):
                task.write_text(json.dumps({"goal": "Elapsed minutes between readings",
                                            "kind": "local", "usage": usage, "checks": checks}))
                result = self.learn(task, "--empty")
                self.assertEqual((result["decision"], result["status"]), expected)
                self.assertEqual(result["persistence"]["status"], "unchanged")
        self.build.assert_not_called()

    def test_no_save_for_native_external_and_one_time_tasks(self):
        self.lookup()
        for kind, usage, route in [("native", "recurring", "direct"), ("judgment", "once", "direct"),
                                    ("external", "shared", "defer"), ("local", "once", "direct")]:
            with self.subTest(kind=kind):
                result = self.learn("--empty", self.write_task(kind, usage), "--input", "missing")
                self.assertEqual(result["decision"], route)
                self.assertEqual(result["persistence"]["status"], "unchanged")
                self.assertFalse(self.other.exists())

    def test_reuse_probe_requires_memory_and_never_creates_or_reads_real_input(self):
        task = self.write_task()
        # A fresh session has no evidence about the account until its index arrives.
        probe = (task, "--reuse-only", "--input", "must-not-be-read.json")
        self.assertEqual(self.learn(*probe)["status"], "needs_lookup")
        self.lookup()
        self.assertEqual(self.learn(*probe)["status"], "needs_library")
        empty = self.learn(*probe, "--empty")
        self.assertEqual((empty["decision"], empty["status"]), ("defer", "no_match"))
        self.assertFalse(self.other.exists())

        self.lookup(self.index)
        shutil.copy(self.index, self.inbox)
        self.assertEqual(self.learn()["status"], "ready")
        need = self.learn(*probe)
        self.assertEqual((need["status"], need["objects"]), ("needs_objects", [self.obj.name]))
        self.assertNotIn("result", need)
        for name in ("packages", "drafts", "pending"):
            self.assertFalse((self.other / name).exists())
        self.build.assert_not_called()

    def test_search_results_pin_all_indexes_before_import_or_use(self):
        self.inbox.mkdir()
        latest = Path(memory.save(self.store, [memory.identify(self.fixture("another"), pack.verify_files)])["index"])
        plan = self.inbox / "expected-indexes.txt"
        plan.write_text(f"{latest.name}\n{self.index.name}\n{latest.name}\n")
        shutil.copy(self.index, self.inbox)
        pending = self.learn("unread-task", "--empty", "--input", "unread-input")
        self.assertEqual(pending["status"], "needs_library")
        self.assertEqual(pending["expectedIndexes"], 2)
        self.assertEqual(pending["missingIndexes"], [latest.name])
        self.assertFalse(self.other.exists())
        retrieved = Path(shutil.copy(latest, self.inbox))
        ready = self.learn()
        self.assertEqual(ready["status"], "ready")
        self.assertEqual(ready["missingIndexes"], [])
        self.assertEqual(ready["entries"], 2)
        # The same condition applies on subsequent calls, even with a warm cache.
        retrieved.unlink()
        self.assertEqual(self.learn("unread-task", "--reuse-only")["missingIndexes"], [latest.name])
        self.build.assert_not_called()

    def test_search_results_accept_only_exact_index_filenames(self):
        self.inbox.mkdir()
        plan = self.inbox / "expected-indexes.txt"
        for line in ("", "../" + self.index.name, self.obj.name, self.index.name.upper(),
                     self.index.name + "\n--empty", "mcp-pack-memory-not-a-sha256.json"):
            with self.subTest(line=line):
                plan.write_text(line)
                with self.assertRaisesRegex(ValueError, "expected index"):
                    self.learn("--empty")
        self.assertFalse(self.other.exists())

    def test_missing_or_damaged_match_must_not_fall_back_to_creation(self):
        self.lookup(self.index)
        shutil.copy(self.index, self.inbox)
        task = self.write_task()
        request = self.learn(task, "--input", "missing", "--tool", "also-missing")
        self.assertEqual(request["objects"], [self.obj.name])
        self.assertEqual(request["status"], "needs_objects")
        (self.inbox / self.obj.name).write_bytes(b"truncated")
        with self.assertRaisesRegex(ValueError, "object fingerprint"):
            self.learn(task, "--input", "missing")
        self.assertFalse((self.other / "packages").exists())
        self.assertFalse((self.other / "drafts").exists())
        self.assertFalse((self.other / "pending").exists())

    def test_remote_has_priority_over_a_previously_frozen_draft(self):
        self.lookup()
        task = self.write_task()
        schema = self.root / "schema.json"
        schema.write_text(json.dumps(dict(self.info["tools"][0], name="another")))
        draft = self.learn(task, "--empty", "--tool", schema)
        self.assertEqual(draft["status"], "implement")
        self.assertNotEqual(draft["contractSha256"], self.info["contractSha256"])
        shutil.copy(self.index, self.inbox)
        self.assertEqual(self.learn(task, "--empty")["status"], "needs_lookup")
        self.lookup(self.index)
        result = self.learn(task, "--contract-sha256", draft["contractSha256"], "--input", "missing")
        self.assertEqual(result["status"], "needs_objects")
        self.assertEqual(result["objects"], [self.obj.name])
        self.assertFalse((self.other / "packages").exists())

    def test_disappearing_index_cannot_discard_older_packages(self):
        self.learn()
        previous = Path(shutil.copy(self.index, self.inbox))
        self.assertEqual(self.learn()["entries"], 1)
        previous.unlink()
        self.assertEqual(self.learn(self.write_task(), "--empty")["status"], "needs_library")
        shutil.copy(self.index, self.inbox)
        changed = self.learn("--migrate", self.fixture("additional"))
        request, = changed["persistence"]["files"]
        shutil.copy(request["path"], self.inbox)
        previous.unlink()
        with self.assertRaisesRegex(ValueError, "incomplete private library"):
            self.learn()
        shutil.copy(self.index, self.inbox)
        restored = self.learn()["persistence"]
        self.assertEqual(restored["status"], "save_index")
        self.assertEqual(len(json.loads(Path(restored["files"][0]["path"]).read_bytes())["packages"]), 2)

    def test_resumable_readback_orders_objects_before_index(self):
        first = self.learn("--migrate", self.bundle)
        self.assertEqual(first["status"], "needs_save")
        transfer = first["persistence"]
        self.assertEqual(transfer["status"], "save_objects")
        self.assertEqual(transfer["files"][0]["name"], self.obj.name)
        self.assertEqual(self.learn("missing-task")["persistence"], transfer)
        shutil.copy(self.obj, self.inbox)
        second = self.learn()["persistence"]
        self.assertEqual(second["status"], "save_index")
        self.assertEqual(second["files"][0]["name"], self.index.name)
        index = self.inbox / self.index.name
        index.write_bytes(self.index.read_bytes() + b" ")
        with self.assertRaisesRegex(ValueError, "index fingerprint"):
            self.learn()
        shutil.copyfile(self.index, index)
        final = self.learn()
        self.assertEqual(final["status"], "saved")
        self.assertEqual(final["persistence"]["status"], "verified")
        self.assertEqual(self.learn()["status"], "ready")
        self.assertFalse(any((self.other / "pending").iterdir()))

    def test_readback_rejects_local_alias_and_invalid_private_copy(self):
        self.learn("--migrate", self.bundle)
        received = self.inbox / self.obj.name
        received.hardlink_to(self.other / "memory" / self.obj.name)
        with self.assertRaisesRegex(ValueError, "separate copy"):
            self.learn()
        received.unlink()
        received.write_bytes(b"interrupted")
        with self.assertRaisesRegex(ValueError, "read-back mismatch"):
            self.learn()
        self.assertTrue(any((self.other / "pending").iterdir()))

    def test_directory_round_trip_and_retry_after_write_failure(self):
        args = ("--library", self.vault)
        actual = memory.commit_directory

        def fail_once(folder, *rest):
            if folder == self.vault:
                raise OSError("volume not writable")
            return actual(folder, *rest)

        with patch.object(memory, "commit_directory", side_effect=fail_once):
            with self.assertRaisesRegex(OSError, "not writable"):
                self.learn(*args, "--migrate", self.bundle)
        self.assertFalse(any(self.vault.iterdir()))
        result = self.learn(*args)
        self.assertEqual(result["persistence"]["status"], "verified")
        self.assertEqual((self.vault / self.index.name).read_bytes(), self.index.read_bytes())
        self.assertEqual((self.vault / self.obj.name).read_bytes(), self.obj.read_bytes())
        self.assertEqual(self.learn(*args)["entries"], 1)
        with self.assertRaisesRegex(ValueError, "separate"):
            self.learn("--library", self.other / "memory")

    def test_real_result_survives_storage_failures_without_repeating_the_call(self):
        task = self.write_task()
        for where in ("local", "mounted"):
            with self.subTest(where=where):
                self.other = self.root / ("store-" + where)
                folder = self.root / ("remote-" + where)
                folder.mkdir()
                args = ("--library", folder)
                outcome = dict(self.info, ok=True, status="used", decision="create",
                               result={"structuredContent": {"value": "private-result"}})
                original = memory.commit_directory

                def write(directory, *rest):
                    if (directory == folder) == (where == "mounted"):
                        raise OSError("no free space")
                    return original(directory, *rest)

                with patch.object(autonomy, "run", return_value=outcome) as invoke:
                    with patch.object(memory, "commit_directory", side_effect=write):
                        result = self.learn(task, "--empty", *args)
                    self.assertFalse(result["ok"])
                    self.assertEqual(result["persistence"]["status"], "failed")
                    self.assertEqual(result["result"], outcome["result"])
                    recovered = self.learn(*args, *result["persistence"]["retry"])
                    self.assertEqual(recovered["persistence"]["status"], "verified")
                    invoke.assert_called_once()
                    for entry in folder.iterdir():
                        self.assertNotIn(b"private-result", entry.read_bytes())

    def test_concurrent_private_indexes_are_merged_without_copying_existing_objects(self):
        self.learn("--migrate", self.bundle)
        shutil.copy(self.obj, self.inbox)
        previous = self.learn()["persistence"]["files"][0]
        more = memory.identify(self.fixture("extra"), pack.verify_files)
        other_index = memory.save(self.root / "other-cloud", [more])
        shutil.copy(other_index["index"], self.inbox)
        merged = self.learn()["persistence"]["files"][0]
        self.assertNotEqual(previous["sha256"], merged["sha256"])
        data = json.loads(Path(merged["path"]).read_bytes())
        self.assertEqual(len(data["packages"]), 2)
        self.assertEqual(list(self.inbox.glob("*.zip")), [self.inbox / self.obj.name])
        shutil.copy(merged["path"], self.inbox)
        self.assertEqual(self.learn()["persistence"]["entries"], 2)


if __name__ == "__main__":
    unittest.main()
