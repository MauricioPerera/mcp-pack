import {test} from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {DatabaseSync} from "node:sqlite";
import worker,{parseSource} from "./worker.mjs";

const base="https://mcp-pack.automators.work";
const workflow=readFileSync(new URL("../automation/bundle.yml.in",import.meta.url),"utf8");
const schema=readFileSync(new URL("schema.sql",import.meta.url),"utf8");
const src="https://github.com/alice/example";
const data=value=>Response.json(value);
function fixture(t,{collision=false,installed=true,privateRepo=false}={}){
 const db=new DatabaseSync(":memory:");
 db.exec(schema);
 const MARKET={prepare(q){
  const stmt=db.prepare(q);
  return {bind(...args){
   return {first:()=>stmt.get(...args),run:()=>({meta:stmt.run(...args)}),all:()=>({results:stmt.all(...args)})};
  }};
 }};
 const env={MARKET,MARKET_KEY:btoa("z".repeat(32))};
 const owner={login:"alice",id:72};
 const calls=[];
 let dest;
 t.mock.method(globalThis,"fetch",async (url,options)=>{
  if(options.redirect!=="manual")throw Error("Pages requires manual redirects");
  const path=new URL(url).pathname;
  const body=options.body&&JSON.parse(options.body);
  calls.push({path,body});
  if(path==="/app-manifests/ok/conversions")return data({owner:{id:6507438},client_secret:"fixture-secret",client_id:"example",slug:"sample"});
  if(path==="/login/oauth/access_token"){
   assert.equal(body.client_secret,"fixture-secret");
   assert.equal(body.code_verifier.length,64);
   return data({access_token:"fake-token"});
  }
  if(path==="/user")return data(owner);
  if(path==="/user/installations")return data({installations:installed?[{account:owner}]:[]});
  if(path==="/repos/alice/example")return data({owner,private:privateRepo,visibility:"public",default_branch:"main"});
  if(path.endsWith("/commits/main"))return data({sha:"a".repeat(40)});
  if(path.endsWith("/contents/automation/bundle.yml.in"))return data({content:Buffer.from(workflow).toString("base64")});
  if(path==="/user/repos"){
   if(collision&&body.name==="example-dot")return Response.json({}, {status:422});
   dest={id:4321,name:body.name,owner,private:false};return data(dest);
  }
  if(dest&&path==="/repos/alice/"+dest.name)return data(dest);
  if(dest&&path==="/repos/alice/"+dest.name+"/contents/.github/workflows/bundle.yml")return data({commit:{sha:"b".repeat(40)}});
  if(path.includes("/commits"))return data([{sha:"c".repeat(40),author:{login:"github-actions[bot]"},commit:{message:"Publish verified stdio bundle for "+src}}]);
  throw Error("Unexpected request");
 });
 function request(path,cookie="",body){
  const options={headers:{cookie,origin:base,"Content-Type":"application/json"}};
  if(body){options.method="POST";options.body=JSON.stringify(body)}
  return worker.fetch(new Request(base+"/api/"+path,options),env);
 }
 async function authorize(first=true){
  if(first){
  const register=await request("register");
  const proof=register.headers.get("Set-Cookie").split(";")[0];
  const res=await request("registered?code=ok&state="+proof.split("=")[1],proof);
  assert.equal(res.status,303);
  }
  const login=await request("login");
  const flow=login.headers.get("Set-Cookie").split(";")[0];
  const state=new URL(login.headers.get("location")).searchParams.get("state");
  const cb=await request("callback?code=ok&state="+state,flow);
  assert.equal(cb.status,303);
  return cb.headers.getSetCookie()[0].split(";")[0];
 }
 t.after(()=>db.close());
 return {request,authorize,calls,owner};
}
test("accept a personal repository or a monorepo subdirectory",()=>{
 assert.equal(parseSource(src+".git","alice").source,src);
 assert.equal(parseSource(src+"/tree/main/src/time","alice").dir,"src/time");
 for(const url of ["https://github.com/other/example",src+"/issues",src+"/tree/main/../../a",src+"?arg=x"]){
  assert.throws(()=>parseSource(url,"alice"));
 }
});
test("registration, sign-in, one workflow, repeat publication, moderation and logout",async t=>{
 const {request,authorize,calls,owner}=fixture(t);
 assert.equal((await request("publish","",{source:src})).status,401);
 const cookie=await authorize();
 const post=()=>request("publish",cookie,{source:src});
 const first=await post();
 assert.equal(first.status,201);
 const row=await first.json();
 assert.equal(row.repo,"alice/example-dot");
 assert.deepEqual(await (await post()).json(),row);
 const writes=calls.filter(c=>c.path.endsWith("bundle.yml"));
 assert.equal(writes.length,1);
 const file=atob(writes[0].body.content);
 assert.equal(file,Buffer.from(workflow).toString("latin1").replaceAll("@PACK_SHA@","a".repeat(40))
   .replaceAll("@SOURCE@",src).replaceAll("@REVISION@","a".repeat(40)).replaceAll("@BRANCH@","").replaceAll("@SUBDIR@",""));
 assert.equal((await request("review",cookie,{repo:row.repo,commit:"c".repeat(40)})).status,404);
 owner.id=6507438;
 const admin=await authorize(false);
 owner.id=72;
 assert.equal((await request("review",admin,{repo:row.repo,commit:"c".repeat(40)})).status,200);
 assert.equal((await (await request("approved")).json()).length,1);
 assert.equal((await request("logout",cookie,{})).status,204);
 assert.equal((await post()).status,401);
});
test("an occupied name gets a separate destination",async t=>{
 const {request,authorize}=fixture(t,{collision:true});
 const row=await (await request("publish",await authorize(),{source:src})).json();
 assert.match(row.repo,/^alice\/example-dot-[a-f0-9]{8}$/);
});
for(const options of [{installed:false},{privateRepo:true}]){
 test("no writes for "+JSON.stringify(options),async t=>{
  const {request,authorize,calls}=fixture(t,options);
  const result=await request("publish",await authorize(),{source:src});
  assert.ok(result.status>=400);
  assert.equal(calls.some(c=>c.path==="/user/repos"),false);
 });
}
