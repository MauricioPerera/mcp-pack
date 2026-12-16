import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {test} from "node:test";
import {runInNewContext} from "node:vm";
import {setImmediate as settled} from "node:timers/promises";
import worker from "./worker.mjs";
import {picker} from "./picker.mjs";

const url = "https://mcp-pack.automators.work/mcp";
const ticket = "PA1-" + (Math.floor(Date.now()/1000)+600) + "-" + "b".repeat(32);
test("the cloud entry point and the Dot mention expose Procesar archivo without requiring a desktop", ()=>{
  const read = path => readFileSync(new URL("../" + path, import.meta.url),"utf8");
  const config = JSON.parse(read("integrations/plugin.json")).extensions["com.openai"];
  assert.equal(config.requires_local_executor,false);
  assert.equal(config.interface.shortDescription,"Procesar archivo");
  assert.ok(config.interface.defaultPrompt.includes("Procesar archivo"));
  assert.match(read(".agents/skills/procesar-archivo/agents/openai.yaml"),/display_name: "Procesar archivo"/);
  const servers = JSON.parse(read("integrations/mcp.json")).mcpServers;
  assert.deepEqual(servers["mcp-pack-files"],{type:"streamable-http",url});
});
const post = (obj, headers={}) => worker.fetch(new Request(url, {method:"POST",
  headers:{"Content-Type":"application/json", ...headers}, body:JSON.stringify(obj)}), {});
async function rpc(method,params={},headers={}) {
  const r = await post({jsonrpc:"2.0",id:7,method,params},headers);
  assert.equal(r.status,200);
  assert.equal(r.headers.get("cache-control"),"no-store");
  const response = await r.json();
  assert.equal(response.id,7);
  return response;
}
async function invoke(args) {
  return rpc("tools/call",{name:"procesar_archivo",arguments:args});
}

test("MCP discovery, thread entrypoint and resource, independent of the marketplace database", async()=>{
  const start = await rpc("initialize",{protocolVersion:"2025-11-25"});
  assert.equal(start.result.protocolVersion,"2025-11-25");
  assert.equal((await post({jsonrpc:"2.0",method:"notifications/initialized"})).status,202);
  const discovery = (await rpc("server/discover")).result;
  assert.ok(discovery.supportedVersions.includes("2026-07-28"));
  assert.equal(discovery.resultType,"complete");
  assert.equal((await rpc("ping",{},{"MCP-Protocol-Version":"unknown"})).error.code,-32022);
  const {tools:[tool]} = (await rpc("tools/list")).result;
  assert.equal(tool.title,"Procesar archivo");
  assert.deepEqual(tool._meta["openai/ui"].entrypoints,[{type:"thread"}]);
  assert.deepEqual(Object.keys(tool.inputSchema.properties),["ticket"]);
  const uri = tool._meta.ui.resourceUri;
  assert.equal((await rpc("resources/list")).result.resources[0].uri,uri);
  assert.equal((await rpc("resources/read",{uri:"file:///not-available"})).error.code,-32002);
  const {contents:[view]} = (await rpc("resources/read",{uri})).result;
  assert.equal(view.mimeType,"text/html;profile=mcp-app");
  assert.equal(view.text,picker);
  assert.deepEqual(view._meta.ui.csp,{connectDomains:[],resourceDomains:[]});
  assert.doesNotMatch(picker, /fetch\(|XMLHttpRequest|sendBeacon|WebSocket|localStorage|indexedDB|https?:\/\//);
});

test("the MCP has no file parameter, rejects unexpected origins and never echoes uploaded data", async()=>{
  assert.equal((await worker.fetch(new Request(url),{})).status,405);
  assert.equal((await worker.fetch(new Request("https://preview.example/mcp"),{})).status,404);
  assert.equal((await post({}, {Origin:"https://bad.invalid"})).status,403);
  assert.equal((await post({}, {"Content-Type":"text/csv"})).status,415);
  assert.equal((await invoke({})).result.structuredContent.ready,false);
  const ready = (await invoke({ticket})).result;
  assert.equal(ready._meta.ticket,ticket);
  assert.ok(!JSON.stringify(ready.content).includes(ticket));
  for (const args of [{file:"secret"}, {ticket, row:"secret"}, {ticket:"secret"},
    {ticket:"PA1-1011111111-"+"d".repeat(32)}, {ticket:"PA1-9999999999-"+"f".repeat(32)}]) {
    const out = await invoke(args);
    assert.equal(out.error.code,-32602);
    assert.ok(!JSON.stringify(out).includes("secret"));
  }
});

// Test both sides of the widget handshake. The fake parent can only receive postMessage.
async function frame(args, supported = true) {
  const messages = [], listeners = {}, controls = {}, timeouts = new Set();
  const element = id => controls[id] ||= {id, disabled:id === "action", classList:{toggle(){}}, clicks:0,
    click(){ this.clicks++; },querySelector:()=>element("label"),
    addEventListener(name,fn){listeners[id+":"+name] = fn;}};
  const parent = {postMessage(msg,target) { messages.push({msg,target}); }};
  function deliver(data, source=parent, origin="https://host.test") {
    listeners.message({source,origin,data:{jsonrpc:"2.0",...data}});
  }
  runInNewContext(picker.match(/<script>([\s\S]*?)<\/script>/)[1],{
    window:{parent,addEventListener(name,fn){ listeners[name]=fn; }},
    document:{getElementById:element,querySelector:()=>({offsetHeight:250})},TextDecoder,
    setTimeout:(fn,ms)=>{const timer = {fn,ms};timeouts.add(timer);return timer;},
    clearTimeout:id=>timeouts.delete(id)
  });
  const init = messages.shift().msg;
  assert.equal(init.method,"ui/initialize");
  deliver({id:init.id,result:{hostCapabilities:supported ? {experimental:{"openai/message":{}}} : {}}});
  await settled();
  const result = (await invoke(args)).result;
  deliver({method:"ui/notifications/tool-result",params:result},{});
  deliver({method:"ui/notifications/tool-result",params:result},parent,"https://another.invalid");
  assert.equal(element("action").disabled,true);
  deliver({method:"ui/notifications/tool-result",params:result});
  return {element,deliver,messages,timeouts,async press(){listeners["action:click"]();await settled();},
    async drop(...files){listeners.drop({preventDefault(){},dataTransfer:{files}});await settled();},
    sent:()=>messages.filter(o=>o.msg.method==="ui/message")};
}

test("no file access while locked, unsupported or expired, no silent fallback",async()=>{
  const file = {name:"read.csv",size:30,arrayBuffer:()=>assert.fail("file read before ready")};
  const locked = await frame({});
  await locked.drop(file);
  await locked.press();
  assert.equal(locked.element("input").clicks,0);
  assert.equal(locked.sent().length,1);
  assert.equal(locked.sent()[0].msg.params.content[0].text,"Procesar archivo");
  const blocked = await frame({ticket},false);
  await blocked.drop(file);
  assert.equal(blocked.sent().length,0);
  const expired = await frame({ticket});
  [...expired.timeouts].find(t=>t.ms>15000).fn();
  await expired.drop(file);
  assert.equal(expired.sent().length,0);
});

test("select one raw CSV, preserve every byte, send a single attachment only to the active thread",async()=>{
  const f = await frame({ticket});
  const raw = "\ufeffAño,Unidades\r\n2020,20\r\n";
  const file = new File([raw],"prueba.csv",{type:"text/csv"});
  await f.press();
  assert.equal(f.element("input").clicks,1);
  await f.drop(file,file);
  await f.drop(new File(["irrelevant"],"a.txt"));
  await f.drop(new File([new Uint8Array([255])],"bad.csv"));
  assert.equal(f.sent().length,0);
  await f.drop(file);
  await f.drop(file);
  assert.equal(f.sent().length,1);
  const [{msg,target}] = f.sent();
  assert.equal(target,"https://host.test");
  assert.equal(msg.params._meta["openai/message"].target,"active");
  assert.equal(msg.params.content.length,1);
  const [{type,resource}] = msg.params.content;
  assert.equal(type,"resource");
  assert.equal(resource.mimeType,"text/csv");
  assert.equal(resource.text,raw);
  assert.equal(resource.uri,"mcp-pack-file://adjunto/"+ticket+"/prueba.csv");
  f.deliver({id:msg.id,result:{}});
  await settled();
  assert.equal(f.element("title").textContent,"Archivo enviado");
});

test("deliver one message with all files in order, one ticket, exact bytes and no instructions",async()=>{
  const f = await frame({ticket});
  assert.match(picker, /<input type="file" multiple/);
  const rows = ["\ufeffcode,tag\r\nA,1\r\n", "code\ttag\nB\t2\n", "code,tag\nC,3\n"];
  const names = ["a_v10.csv", "a_v2.tsv", "a_v3.csv"];
  const files = rows.map((row,i) => new File([row], names[i]));
  await f.drop(...files);
  await f.drop(...files);
  assert.equal(f.sent().length,1);
  const [{msg,target}] = f.sent();
  assert.equal(target,"https://host.test");
  assert.equal(msg.params._meta["openai/message"].target,"active");
  assert.equal(msg.params.content.length,3);
  for (const [i,item] of msg.params.content.entries()) {
    assert.equal(item.type, "resource");
    assert.equal(item.resource.uri,"mcp-pack-file://adjunto/"+ticket+"/"+names[i]);
    assert.equal(item.resource.text,rows[i]);
    assert.equal(item.resource.mimeType, i===1?"text/tab-separated-values":"text/csv");
  }
  f.deliver({id:msg.id,result:{}});
  await settled();
  assert.equal(f.element("title").textContent,"Archivos enviados");
});

test("never send a partial batch, even if a subsequent file fails or the view closes",async()=>{
  const f = await frame({ticket});
  const one = new File(["a,b\n1,2\n"],"first.csv");
  await f.drop(one,new File([new Uint8Array([255])],"invalid.csv"));
  await f.drop(one,new File(["a,b\n3,4\n"],"FIRST.csv"));
  await f.drop(one,new File(["a"],"bad.txt"));
  await f.drop(...Array.from({length:5},(_,i)=>({
    name:i+".csv", size:2097152, arrayBuffer:()=>assert.fail("read oversized batch")})));
  assert.equal(f.sent().length,0);
  await f.drop(one,{name:"end.csv",size:1,async arrayBuffer(){
    f.deliver({method:"ui/resource-teardown",params:{}});
    return Uint8Array.of(65).buffer;
  }});
  assert.equal(f.sent().length,0);
});
