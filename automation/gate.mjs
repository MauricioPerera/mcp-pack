// Run the offline HTML sender's actual script with WebCrypto and instrumented File objects.
import assert from "node:assert/strict";
import {webcrypto} from "node:crypto";
import {readFileSync} from "node:fs";
import {runInNewContext} from "node:vm";

const html = readFileSync(new URL("../integrations/lote-privado.html", import.meta.url), "utf8");
const script = html.split("<script>")[1].split("</script>")[0];
const {indexes, batch, receipt, snapshot, id} = JSON.parse(readFileSync(0, "utf8"));
const original = "Nombre,Valor\nPiñón,37\n";
const message = new TextEncoder().encode(original);
for (const test of ["ok", "preview", "wrong", "expired", "missing", "changed", "sealed"]) {
  let reads = 0, millis = 0;
  const elements = new Map();
  const document = {
    getElementById(name) {
      if (!elements.has(name)) elements.set(name, {
        files: [], value:"", focus(){}, replaceChildren(){}
      });
      return elements.get(name);
    },
    createElement: () => ({}), querySelectorAll: () => []
  };
  const crypto = {
    subtle: webcrypto.subtle,
    getRandomValues(bytes) {
      if (test === "sealed") return webcrypto.getRandomValues(bytes);
      assert.equal(bytes.length, 16);
      bytes.set(Buffer.from(batch.slice(4), "hex"));
      return bytes;
    }
  };
  const window = {crypto, addEventListener(){}};
  const scope = {window, crypto, document, performance:{now:() => millis}, TextEncoder, TextDecoder, btoa,
                 setTimeout(){}, clearTimeout(){}};
  runInNewContext(script, scope);
  const $ = name => document.getElementById(name);
  $("data").files = [{name:"local.csv", size:message.length, async arrayBuffer() {
    reads++;
    return message.slice().buffer;
  }}];
  const files = indexes.map(({name, text}) => ({
    name, size:Buffer.byteLength(text), async arrayBuffer(){return new TextEncoder().encode(text).buffer}
  }));
  if (test === "preview") {
    for (const {name, text} of indexes) {
      $("filename").value = name;
      $("indexText").value = text.trimEnd();
      await $("add").onclick();
    }
  } else {
    if (test === "missing") files.pop();
    if (test === "changed") files[0].name = "mcp-pack-memory-" + "a".repeat(64) + ".json";
    await $("indices").onchange({target:{files}});
  }
  if (test === "sealed") {
    assert.equal(reads, 0);
    await $("seal").onclick();
    assert.equal(reads, 1);
    assert.equal($("status").textContent, "Lote cifrado");
    assert.match($("message").value, /^Lote protegido LP2-[a-f0-9]{32}\.\d{10}\.csv\.[\w-]+$/);
    assert.ok(!$("message").value.includes(original));
    assert.equal($("reference").value, $("message").value.split(".")[0]);
    assert.equal($("rows").value, "");
    console.log($("message").value);
    continue;
  }
  await $("issue").onclick();
  assert.equal(reads, 0);
  assert.equal($("rows").value, "");
  if (test === "changed") {
    assert.equal($("issue").disabled, true);
    assert.equal($("batch").value, "");
    continue;
  }
  assert.equal($("batch").value, "Lote protegido " + batch);
  if (test === "expired") millis += 1800000;
  $("receipt").value = test === "wrong" ? receipt.replace(id, "e".repeat(32)) : receipt;
  await Promise.all([$("verify").onclick(), $("verify").onclick()]);
  $("receipt").value = receipt;
  await $("verify").onclick();
  if (test === "ok" || test === "preview") {
    assert.equal(reads, 1);
    assert.equal($("rows").value, original);
    assert.ok($("summary").textContent.includes(snapshot) && $("summary").textContent.includes(id));
  } else {
    assert.equal(reads, 0);
    assert.equal($("rows").value, "");
  }
}
