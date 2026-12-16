// No network requests, external assets, persistent state or host file-library permissions.
export const picker = String.raw`<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'none'; form-action 'none'; base-uri 'none'">
<title>Procesar archivo</title>
<style>
:root{color-scheme:light dark;--text:#181e33;--muted:#505975;--mark:#364def;--tint:#eef1ff;--on:#fff;--edge:#d9dff6}
@media(prefers-color-scheme:dark){:root{--text:#f1f3ff;--muted:#bdc5e0;--mark:#9dafff;--tint:#232d4f;--on:#111730;--edge:#3e4965}}
*{box-sizing:border-box}
body{margin:0;color:var(--text);font:15px/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif}
main{max-width:500px;margin:auto;padding:clamp(16px,5vw,28px)}
header{display:flex;align-items:center;gap:9px;color:var(--mark);font-size:13px;font-weight:700}
svg{flex:none}h1{font-size:23px;line-height:1.18;letter-spacing:-.65px;margin:20px 0 8px}
p{margin:0;color:var(--muted)}
button{display:flex;align-items:center;justify-content:center;gap:9px;border:1px solid transparent;background:var(--mark);color:var(--on);font:inherit;font-weight:650;cursor:pointer;min-height:46px;padding:11px 16px;width:100%;border-radius:12px;margin:22px 0 12px}
button:hover{filter:brightness(.92)}button:focus-visible{outline:3px solid var(--mark);outline-offset:3px}
button:disabled{opacity:.65;cursor:default}
button[hidden]{display:none}small{display:block;font-size:13px;color:var(--muted)}
#zone{border-radius:14px}#zone.over{outline:2px dashed var(--mark);outline-offset:6px;background:var(--tint)}
#note{border-top:1px solid var(--edge);padding-top:14px;margin-top:20px}
</style>
</head>
<body>
<main>
<header><svg aria-hidden="true" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"><path d="M2 6.8 12 1.7l10 5.1V17l-10 5-10-5zM2 6.8l10 5.1 10-5.1M12 12v10M7 4.3l10 5.1v4.1"/></svg>MCP Pack</header>
<section id="zone">
<h1 id="title">Procesar archivo</h1>
<p role="status" id="status">Conectando con este hilo…</p>
<input type="file" multiple accept=".csv,.tsv,text/csv,text/tab-separated-values" hidden id="input">
<button type="button" id="action" disabled><span>Procesar archivo</span><svg aria-hidden="true" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M3 12h17m-6-6 6 6-6 6"/></svg></button>
<small id="hint">CSV o TSV en UTF-8 · 2 MiB por archivo · 8 MiB en total</small>
</section>
<small id="note">Los archivos se envían juntos a este hilo de Dot. El sitio de MCP Pack no recibe las filas.</small>
</main>
<script>
"use strict";
const el = id => document.getElementById(id);
const action = el("action"), input = el("input"), zone = el("zone");
let phase = "loading", ticket, expiry, endpoint, timer, next = 0, initialized = false;
const pending = new Map();
const emit = msg => window.parent.postMessage({jsonrpc:"2.0", ...msg}, endpoint && endpoint !== "null" ? endpoint : "*");
function rpc(method, params) {
  const id = ++next;
  return new Promise((resolve, reject) => {
    const limit = setTimeout(() => { pending.delete(id); reject(); }, 15000);
    pending.set(id, {resolve, reject, limit});
    emit({id, method, params});
  });
}
function show(state, title, status, label) {
  phase = state;
  el("title").textContent = title;
  el("status").textContent = status;
  action.hidden = !label;
  action.disabled = !["start", "ready"].includes(state);
  action.querySelector("span").textContent = label || "";
  el("hint").hidden = !label;
  emit({method:"ui/notifications/size-changed",params:{height:document.querySelector("main").offsetHeight}});
}
function unavailable() {
  show("blocked", "El selector no está disponible", "Usa la opción de adjuntar de este hilo. Si ya intentaste enviar un archivo, comprueba el chat antes de repetir.");
}
function initView(value) {
  if (!initialized || phase !== "loading" || !value) return;
  const key = value._meta?.ticket;
  if (value.isError) return unavailable();
  if (!key && !value.structuredContent?.ready) {
    show("start", "Usa tus herramientas guardadas", "Dot consultará tu Biblioteca privada. Después podrás elegir uno o varios archivos en este hilo.", "Procesar archivo");
    return;
  }
  if (typeof key !== "string" || !/^PA1-[0-9]{10}-[a-f0-9]{32}$/.test(key)) return unavailable();
  ticket = key;
  expiry = Number(key.split("-")[1]) * 1000;
  const left = expiry - Date.now();
  if (left <= 0 || left > 1860000) return expired();
  timer = setTimeout(expired, left);
  show("ready", "Adjunta tus tablas", "Elige uno o varios archivos o arrástralos aquí. Dot recibirá el lote completo y buscará una operación compatible.", "Elegir archivos");
}
function expired() {
  if (phase === "sent" || phase === "sending") return;
  ticket = null;
  show("start", "La consulta venció", "Vuelve a consultar la Biblioteca para empezar. El archivo sigue en tu dispositivo.", "Procesar archivo");
}
function send(content) {
  return rpc("ui/message", {role:"user", content, _meta:{"openai/message":{target:"active", send:true}}})
    .then(result => { if (result?.isError) throw new Error("rejected"); });
}
async function choose(files) {
  if (phase !== "ready" || !files?.length) return;
  if (!ticket || Date.now() >= expiry) return expired();
  const batch = Array.from(files);
  if (batch.some(f => !/\.(csv|tsv)$/i.test(f.name) || !f.size || f.size > 2097152) ||
      batch.reduce((sum, f) => sum + f.size, 0) > 8388608) {
    el("status").textContent = "Elige tablas CSV o TSV con datos de hasta 2 MiB cada una y 8 MiB en total.";
    return;
  }
  const names = batch.map(f => f.name.replace(/[^\p{L}\p{N} ._()-]/gu,"_").slice(-120));
  if (new Set(names.map(name => name.normalize().toLowerCase())).size !== names.length) {
    el("status").textContent = "Hay nombres repetidos. Elige archivos con nombres distintos.";
    return;
  }
  show("reading", "Preparando las tablas", "Comprobando el formato en tu dispositivo…");
  const content = [];
  try {
    for (const [i, file] of batch.entries()) {
      if (phase !== "reading" || !ticket) return;
      const raw = await file.arrayBuffer();
      const text = new TextDecoder("utf-8", {fatal:true, ignoreBOM:true}).decode(raw);
      if (raw.byteLength !== file.size || !text || text.includes("\0")) throw new Error("invalid");
      const name = names[i];
      const mimeType = /\.tsv$/i.test(name) ? "text/tab-separated-values" : "text/csv";
      const uri = "mcp-pack-file://adjunto/" + ticket + "/" + encodeURIComponent(name);
      content.push({type:"resource", resource:{uri, mimeType, text},
        _meta:{"openai/title":name, "openai/description":"Procesar archivo · " + ticket}});
    }
  } catch {
    if (phase === "reading") show("ready", "No se pudo leer el lote", "Elige tablas en UTF-8. No se envió ningún archivo.", "Elegir archivos");
    return;
  }
  if (phase !== "reading") return;
  if (!ticket || Date.now() >= expiry) return expired();
  clearTimeout(timer);
  show("sending", "Enviando a Dot", "Entregando el lote a este hilo…");
  try {
    await send(content);
    show("sent", content.length === 1 ? "Archivo enviado" : "Archivos enviados", "Comprueba el resultado y las pruebas en este hilo.");
  } catch { unavailable(); }
  ticket = null;
}
action.addEventListener("click", async () => {
  if (phase === "ready") return Date.now() < expiry ? input.click() : expired();
  if (phase !== "start") return;
  show("waiting", "Consultando la Biblioteca", "Cuando termine la consulta, el selector aparecerá en la respuesta de Dot.");
  try { await send([{type:"text", text:"Procesar archivo"}]); } catch { unavailable(); }
});
input.addEventListener("change", () => { const chosen = Array.from(input.files); input.value = ""; choose(chosen); });
for (const event of ["dragover","drop","dragleave"]) {
  window.addEventListener(event, e => {
    e.preventDefault();
    zone.classList.toggle("over", phase === "ready" && event === "dragover");
    if (phase === "ready" && event === "drop") choose(e.dataTransfer.files);
  });
}
window.addEventListener("message", event => {
  const msg = event.data;
  if (event.source !== window.parent || msg?.jsonrpc !== "2.0" || (endpoint && event.origin !== endpoint)) return;
  if (msg.method === "ui/notifications/tool-result") return initView(msg.params);
  if (msg.method === "ui/resource-teardown") {
    ticket = null;
    clearTimeout(timer);
    phase = "closed";
    emit({id:msg.id,result:{}});
    return;
  }
  const callback = pending.get(msg.id);
  if (!callback || msg.method) return;
  if (!endpoint) endpoint = event.origin;
  clearTimeout(callback.limit);
  pending.delete(msg.id);
  if (msg.error) callback.reject(); else callback.resolve(msg.result);
});
rpc("ui/initialize", {appInfo:{name:"mcp-pack-files", version:"1.1.0"}, appCapabilities:{}, protocolVersion:"2026-01-26"})
  .then(result => {
    const caps = result?.hostCapabilities;
    if (!caps?.experimental?.["openai/message"] && !caps?.message?.resource) return unavailable();
    initialized = true;
    emit({method:"ui/notifications/initialized", params:{}});
    setTimeout(() => { if (phase === "loading") unavailable(); }, 15000);
  }).catch(unavailable);
</script>
</body>
</html>`;
