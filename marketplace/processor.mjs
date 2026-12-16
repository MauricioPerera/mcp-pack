// A stateless MCP App. The picker sends the file only to its own ChatGPT thread.
import {picker} from "./picker.mjs";

const uri = "ui://mcp-pack/archivo-v1.html";
const mimeType = "text/html;profile=mcp-app";
const title = "Procesar archivo";
const resource = {name: "archivo", title, uri, mimeType};
const legacy = ["2025-11-25", "2025-06-18", "2025-03-26"];
const modern = "2026-07-28";
const supported = [modern, ...legacy];
const entrypoints = [{type: "thread"}];
const serverInfo = {name: "mcp-pack-files", title: "MCP Pack", version: "1.1.0"};
const capabilities = {tools: {}, resources: {}};
const ticketPattern = "^PA1-[0-9]{10}-[0-9a-f]{32}$";
const tool = {
  name: "procesar_archivo", title,
  description: "Abre el selector de uno o varios CSV o TSV en este hilo. Para habilitarlo, sigue la guía Procesar archivo " +
    "del plugin y usa solo lookup.fileTicket de una consulta privada completa y vigente. Sin ticket " +
    "muestra el botón de inicio. Si ya hay un adjunto, procésalo en el entorno privado, sin abrir otro " +
    "selector. Nunca envíes archivos, enlaces, índices ni datos a esta herramienta.",
  inputSchema: {type: "object", properties: {
    ticket: {type: "string", pattern: ticketPattern, description: "Valor opaco de lookup.fileTicket."}
  }, additionalProperties: false},
  annotations: {readOnlyHint: true, destructiveHint: false, openWorldHint: false, idempotentHint: true},
  _meta: {
    ui: {resourceUri: uri, entrypoints},
    "openai/ui": {entrypoints},
    "openai/outputTemplate": uri,
    "openai/toolInvocation/invoking": "Abriendo selector",
    "openai/toolInvocation/invoked": "Selector de archivo"
  }
};

function execute(args) {
  if (!args || typeof args !== "object" || Array.isArray(args) ||
      Object.keys(args).some(k => k !== "ticket")) return null;
  const {ticket} = args;
  if (ticket !== undefined) {
    if (typeof ticket !== "string" || ticket.length !== 47 || !new RegExp(ticketPattern).test(ticket))
      return null;
    const remaining = Number(ticket.split("-")[1]) - Math.floor(Date.now() / 1000);
    if (remaining <= 0 || remaining > 1860) return null;
  }
  // This string only correlates the UI with a local session. Only the kit
  // has the original lookup and can check the binding and consume it once.
  return {
    content: [{type: "text", text: ticket ?
      "Selector listo. Espera los archivos en este hilo y conserva la misma consulta." :
      "Pulsa Procesar archivo para consultar la Biblioteca antes de elegir tus tablas."}],
    structuredContent: {ready: !!ticket},
    _meta: ticket ? {ticket} : {}
  };
}

const headers = {"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff",
  "Referrer-Policy": "no-referrer"};
const status = code => new Response(null, {status: code, headers});
const json = (body, code = 200) => Response.json(body, {status: code, headers});

async function readRequest(req) {
  if (!req.body) return null;
  const reader = req.body.getReader();
  const decoder = new TextDecoder("utf-8", {fatal: true});
  let body = "", size = 0;
  for (;;) {
    const {done, value} = await reader.read();
    if (done) break;
    size += value.length;
    if (size > 65536) {
      await reader.cancel();
      return null;
    }
    body += decoder.decode(value, {stream: true});
  }
  return JSON.parse(body + decoder.decode());
}

export async function processor(req) {
  const origin = req.headers.get("Origin");
  if (origin !== null && !["https://chatgpt.com", "https://mcp-pack.automators.work"].includes(origin))
    return status(403);
  if (req.method !== "POST")
    return new Response(null, {status: 405, headers: {...headers, Allow: "POST"}});
  if (!/^application\/json(?:\s*;|$)/i.test(req.headers.get("Content-Type") || "")) return status(415);
  if (Number(req.headers.get("Content-Length")) > 65536) return status(413);

  let message;
  try { message = await readRequest(req); }
  catch { return json({jsonrpc: "2.0", id: null, error: {code: -32700, message: "Parse error"}}, 400); }
  if (!message || message.jsonrpc !== "2.0" || typeof message.method !== "string" ||
      !["undefined", "string", "number"].includes(typeof message.id))
    return json({jsonrpc: "2.0", id: null, error: {code: -32600, message: "Invalid request"}}, 400);

  const {id, method, params = {}} = message;
  if (id === undefined) return status(202);
  const fail = (code = -32602, message = "Invalid parameters", data) =>
    json({jsonrpc: "2.0", id, error: {code, message, data}});
  if (!params || typeof params !== "object" || Array.isArray(params)) return fail();
  const version = req.headers.get("MCP-Protocol-Version") || params._meta?.["io.modelcontextprotocol/protocolVersion"];
  if (version && method !== "initialize" && !supported.includes(version))
    return fail(-32022, "Unsupported protocol version", {supported, requested: version});
  const current = version === modern || method === "server/discover";
  const ok = result => json({jsonrpc: "2.0", id, result: current ? {resultType: "complete", ...result} : result});

  switch (method) {
    case "server/discover":
      return ok({supportedVersions: supported, capabilities, ttlMs: 60000, cacheScope: "public",
        _meta: {"io.modelcontextprotocol/serverInfo": serverInfo}});
    case "initialize":
      return ok({protocolVersion: legacy.includes(params.protocolVersion) ? params.protocolVersion : legacy[0],
        capabilities, serverInfo});
    case "ping": return ok({});
    case "tools/list": return ok({tools: [tool]});
    case "resources/list": return ok({resources: [resource]});
    case "resources/templates/list": return ok({resourceTemplates: []});
    case "resources/read":
      if (params.uri !== uri) return fail(-32002, "Unknown resource");
      return ok({contents: [{uri, mimeType, text: picker, _meta: {
        ui: {prefersBorder: true, csp: {connectDomains: [], resourceDomains: []}},
        "openai/widgetDescription": "Entrega uno o varios CSV o TSV juntos al hilo activo de Dot.",
        "openai/widgetCSP": {connect_domains: [], resource_domains: []}
      }}]});
    case "tools/call": {
      if (params.name !== tool.name) return fail(-32602, "Unknown tool");
      const result = execute(params.arguments === undefined ? {} : params.arguments);
      return result ? ok(result) : fail(-32602, "Se requiere una referencia de consulta vigente.");
    }
    default: return fail(-32601, "Method not found");
  }
}
