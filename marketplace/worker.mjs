// Cloudflare Pages advanced mode. Only production serves API requests.
import {processor} from "./processor.mjs";

const BASE = "https://mcp-pack.automators.work";
const ADMIN = 6507438;
const PACK = "MauricioPerera/mcp-pack";
const callback = BASE + "/api/callback";
const encoder = new TextEncoder();
const random = () => crypto.randomUUID().replaceAll("-", "");
const hash = /^[a-f0-9]{40}$/;
const binary = data => btoa(String.fromCharCode(...new Uint8Array(data)));
const bytes = text => Uint8Array.from(atob(text), c => c.charCodeAt(0));
const headers = {"Cache-Control":"no-store","Referrer-Policy":"no-referrer",
  "X-Content-Type-Options":"nosniff","X-Frame-Options":"DENY"};
const json = (data,status=200) => Response.json(data,{status,headers});
const error = (message,status=400) => {throw json({error:message},status)};
const sql = (env,query,...values) => env.MARKET.prepare(query).bind(...values);
const cookie = (name,value,seconds) => "__Host-"+name+"="+value+"; Path=/; Secure; HttpOnly; SameSite=Lax; Max-Age="+seconds;
function getCookie(req,name){
  return (req.headers.get("Cookie")||"").split(/; */).find(x=>x.startsWith("__Host-"+name+"="))?.split("=")[1];
}
function redirect(location,...cookies){
  const h=new Headers({...headers,location});
  for(const c of cookies) h.append("Set-Cookie",c);
  return new Response(null,{status:303,headers:h});
}
async function crypt(env,value,label,decode=false){
  const key=await crypto.subtle.importKey("raw",bytes(env.MARKET_KEY),"AES-GCM",false,["encrypt","decrypt"]);
  const iv=decode?bytes(value.split(".")[0]):crypto.getRandomValues(new Uint8Array(12));
  const options={name:"AES-GCM",iv,additionalData:encoder.encode(label)};
  if(decode)return new TextDecoder().decode(await crypto.subtle.decrypt(options,key,bytes(value.split(".")[1])));
  return binary(iv)+"."+binary(await crypto.subtle.encrypt(options,key,encoder.encode(value)));
}
async function github(path,token,method="GET",data){
  const h={Accept:"application/vnd.github+json","User-Agent":"mcp-pack-marketplace"};
  if(token)h.Authorization="Bearer "+token;
  if(data)h["Content-Type"]="application/json";
  const response=await fetch("https://api.github.com/"+path,{method,headers:h,
    body:data?JSON.stringify(data):undefined,redirect:"manual",signal:AbortSignal.timeout(18000)});
  if(!response.ok){
    const message=({401:"Vuelve a iniciar sesión.",403:"GitHub limitó la operación. Comprueba la instalación y sus permisos.",
      404:"No se encontró el repositorio, la rama o el permiso necesario.",422:"GitHub no pudo crear el recurso. Revisa el nombre y la configuración de tu cuenta."})[response.status];
    error(message||"No se pudo completar la operación en GitHub.",response.status);
  }
  return response.json();
}
function manifest(){
  return {name:"MCP Pack Automators",url:BASE,public:true,
    description:"Crea un repositorio portátil para tu MCP y ejecuta sus pruebas con GitHub Actions.",
    redirect_url:BASE+"/api/registered",callback_urls:[callback],setup_url:BASE+"/api/login",
    hook_attributes:{active:false,url:BASE+"/api/inactive"},default_events:[],
    default_permissions:{administration:"write",contents:"write",workflows:"write",actions:"read"}};
}
async function register(env,req,url,app){
  if(app) return redirect(BASE+"/#publicar");
  if(url.pathname==="/api/register"){
    const state=random();
    const form=JSON.stringify(manifest()).replaceAll("&","&amp;").replaceAll('"',"&quot;");
    return new Response(`<!doctype html><html lang="es"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Activar GitHub App · mcp-pack</title>
    <style>body{font:18px/1.6 system-ui;color:#15182b;background:#faf9f5;max-width:580px;margin:10vh auto;padding:24px}button{padding:15px 22px;border-radius:12px;background:#354eff;color:white;cursor:pointer;font:inherit}</style>
    <b>mcp-pack · Administración</b><h1>Activar publicación con GitHub</h1>
    <p>Solo para la cuenta MauricioPerera. Confirma el registro de la aplicación pública en GitHub. Los datos de acceso se configuran en el servidor.</p>
    <p>La aplicación solicita escritura de administración, contenido y workflows para crear los repositorios y lectura de Actions para consultar las pruebas. Al instalarla, selecciona solo los repositorios necesarios.</p>
    <form action="https://github.com/settings/apps/new?state=${state}" method="post"><input type="hidden" name="manifest" value="${form}"><button>Registrar en GitHub ↗</button></form></html>`,
      {headers:{...headers,"Content-Type":"text/html;charset=utf-8","Set-Cookie":cookie("register",state,900),
        "Content-Security-Policy":"default-src 'none'; style-src 'unsafe-inline'; form-action https://github.com; frame-ancestors 'none'"}});
  }
  const code=url.searchParams.get("code");
  if(!code||!url.searchParams.get("state")||url.searchParams.get("state")!==getCookie(req,"register"))error("Registro caducado.",403);
  const config=await github("app-manifests/"+encodeURIComponent(code)+"/conversions",null,"POST").catch(e=>{
    error(e.status===404||e.status===422?"GitHub no reconoce el registro o ya fue canjeado.":"No se pudo canjear el registro con GitHub.",e.status||502);
  });
  if(config.owner?.id!==ADMIN||!config.client_secret||!config.client_id||!config.slug)error("Registro reservado al propietario.",403);
  await sql(env,"INSERT INTO app VALUES(1,?,?,?)",config.client_id,config.slug,await crypt(env,config.client_secret,"app")).run();
  return redirect(BASE+"/#publicar",cookie("register","",0));
}
async function login(env,req,url,app){
  if(!app)error("La aplicación aún no se ha activado.",503);
  if(url.pathname==="/api/login"){
    const state=random(),verifier=random()+random();
    const challenge=binary(await crypto.subtle.digest("SHA-256",encoder.encode(verifier))).replaceAll("+","-").replaceAll("/","_").replaceAll("=","");
    const params=new URLSearchParams({client_id:app.client,redirect_uri:callback,state,code_challenge:challenge,code_challenge_method:"S256"});
    return redirect("https://github.com/login/oauth/authorize?"+params,cookie("flow",state+"."+verifier,600));
  }
  const [state,verifier]=(getCookie(req,"flow")||"").split(".");
  const code=url.searchParams.get("code");
  if(!code||!state||!verifier||state!==url.searchParams.get("state"))error("Autorización cancelada o caducada. Vuelve a iniciar sesión.",403);
  const res=await fetch("https://github.com/login/oauth/access_token",{method:"POST",redirect:"manual",
    headers:{Accept:"application/json","Content-Type":"application/json","User-Agent":"mcp-pack-marketplace"},
    body:JSON.stringify({client_id:app.client,client_secret:await crypt(env,app.secret,"app",true),
      code,code_verifier:verifier,redirect_uri:callback})});
  const data=await res.json();
  if(!res.ok||!data.access_token)error("GitHub no pudo autorizar la aplicación.",403);
  const token=data.access_token,user=await github("user",token);
  const installs=await github("user/installations?per_page=100",token);
  const installed=installs.installations.some(i=>i.account.id===user.id&&!i.suspended_at);
  const id=random()+random(),duration=1800;
  await sql(env,"DELETE FROM sessions WHERE expires<=? OR id=?",Date.now(),getCookie(req,"session")||"").run();
  const session={uid:user.id,login:user.login,installed,token};
  await sql(env,"INSERT INTO sessions VALUES(?,?,?)",id,Date.now()+duration*1000,await crypt(env,JSON.stringify(session),id)).run();
  return redirect(BASE+"/#publicar",cookie("session",id,duration),cookie("flow","",0));
}
async function handle(req,env,url){
  const path=url.pathname;
  if(url.origin!==BASE)error("Dominio no autorizado.",403);
  if(!["GET","POST"].includes(req.method))error("Método no permitido.",405);
  if(req.method==="POST"&&(req.headers.get("Origin")!==BASE||req.headers.get("Content-Type")!=="application/json"))error("Origen no autorizado.",403);
  const app=await sql(env,"SELECT * FROM app WHERE id=1").first();
  if(req.method==="GET"){
    if(["/api/register","/api/registered"].includes(path))return register(env,req,url,app);
    if(["/api/login","/api/callback"].includes(path))return login(env,req,url,app);
    if(path==="/api/approved"){
      return json((await sql(env,"SELECT login,repo,approved FROM publications WHERE approved IS NOT NULL ORDER BY login,repo").all()).results);
    }
  }
  const id=getCookie(req,"session")||"";
  if(req.method==="POST"&&path==="/api/logout"){
    await sql(env,"DELETE FROM sessions WHERE id=?",id).run();
    return new Response(null,{status:204,headers:{...headers,"Set-Cookie":cookie("session","",0)}});
  }
  const row=id&&await sql(env,"SELECT data FROM sessions WHERE id=? AND expires>?",id,Date.now()).first();
  const user=row?JSON.parse(await crypt(env,row.data,id,true)):null;
  if(req.method==="GET"&&path==="/api/me")return json({active:!!app,login:user?.login,admin:user?.uid===ADMIN,installed:user?.installed,
    install:app?"https://github.com/apps/"+app.slug+"/installations/new":undefined});
  if(!user)error("Inicia sesión para publicar.",401);
  return publication(req,env,path,user);
}
export default {async fetch(req,env){
  const url=new URL(req.url);
  if(url.pathname==="/mcp")return url.origin===BASE?processor(req):new Response(null,{status:404});
  if(!url.pathname.startsWith("/api/"))return env.ASSETS.fetch(req);
  try{return await handle(req,env,url)}catch(e){return e instanceof Response?e:json({error:"Servicio temporalmente no disponible. Vuelve a intentarlo."},503)}
}};

// Authors can publish only their own public code from personal accounts.
export function parseSource(input,login){
  if(typeof input!=="string"||input.length>500)error("URL inválida.");
  const match=/^https:\/\/github\.com\/([a-z0-9-]+)\/([\w][\w.-]*?)(?:\.git)?(?:\/tree\/([\w][\w.-]*)(?:\/([\w][\w.-]*(?:\/[\w][\w.-]*)*))?)?\/?$/i.exec(input.trim());
  if(!match||match[1].toLowerCase()!==login.toLowerCase())error("Indica un repositorio público de tu cuenta personal de GitHub.");
  const [, ,name,ref="",dir=""]=match;
  return {name,ref,dir,source:"https://github.com/"+login+"/"+name+(ref?"/tree/"+ref+(dir?"/"+dir:""):"")};
}
export async function plan(input,user){
  const parsed=parseSource(input,user.login);
  const {name,ref,dir,source}=parsed;
  const base="repos/"+user.login+"/"+name;
  const repo=await github(base,user.token);
  if(repo.private||repo.owner.id!==user.uid||repo.archived||repo.visibility!=="public")error("El código debe ser público, estar activo y pertenecer a tu cuenta.");
  const [upstream,pack]=await Promise.all([
    github(base+"/commits/"+encodeURIComponent(ref||repo.default_branch),user.token),
    github("repos/"+PACK+"/commits/main",user.token)
  ]);
  if(!hash.test(upstream.sha)||!hash.test(pack.sha))error("Revisión no válida.");
  let branch="";
  if(ref&&!/^[0-9a-f]{7,40}$/i.test(ref)){
    const refs=await github(base+"/git/matching-refs/heads/"+ref,user.token);
    if(refs.some(row=>row.ref==="refs/heads/"+ref))branch=ref;
  }
  if(dir){
    const folder=await github(base+"/contents/"+dir+"?ref="+upstream.sha,user.token);
    if(!Array.isArray(folder))error("La ruta debe señalar una carpeta.");
  }
  const template=await github("repos/"+PACK+"/contents/automation/bundle.yml.in?ref="+pack.sha,user.token);
  const workflow=atob(template.content).replaceAll("@SOURCE@","https://github.com/"+user.login+"/"+name)
    .replaceAll("@REVISION@",upstream.sha).replaceAll("@SUBDIR@",dir)
    .replaceAll("@BRANCH@",branch).replaceAll("@PACK_SHA@",pack.sha);
  const slug=(dir||name).split("/").pop().slice(0,70).replace(/\.+$/,"")+"-dot";
  return {source,slug,content:btoa(workflow),revision:upstream.sha};
}
function view(row){
  return {source:row.source,repo:row.login+"/"+row.repo,workflow:row.workflow,approved:row.approved};
}
async function publish(env,user,input){
  if(!user.installed)error("Instala la aplicación en tu cuenta personal.",403);
  const {source,slug,content,revision}=await plan(input,user);
  const find=()=>sql(env,"SELECT * FROM publications WHERE uid=? AND source=?",user.uid,source).first();
  let record=await find();
  if(record?.workflow)return json(view(record));
  if(!record){
    for(const name of [slug,slug+"-"+random().slice(0,8)]){
      const reserve=await sql(env,"INSERT OR IGNORE INTO publications(uid,login,source,repo,created) VALUES(?,?,?,?,?)",user.uid,user.login,source,name,Date.now()).run();
      if(!reserve.meta.changes){
        if(await find())error("Ya se está preparando este paquete. Vuelve a consultar en unos segundos.",409);
        continue;
      }
      let created;
      try{
        created=await github("user/repos",user.token,"POST",{name,private:false,auto_init:true,
          description:"MCP community package from "+source.slice(0,260)});
      }catch(e){
        await sql(env,"DELETE FROM publications WHERE uid=? AND source=? AND repo_id IS NULL",user.uid,source).run();
        if(e.status===422&&name===slug)continue;
        throw e;
      }
      if(created.owner.id!==user.uid||created.name!==name||created.private)error("Destino inesperado.",409);
      await sql(env,"UPDATE publications SET repo_id=? WHERE uid=? AND source=?",created.id,user.uid,source).run();
      record=await find();
      break;
    }
  }
  if(!record?.repo_id||record.login!==user.login)error("Creación en curso o nombre no disponible. Inténtalo de nuevo.",409);
  const target="repos/"+user.login+"/"+record.repo;
  // GitHub may take a moment to add the new repository to a selected installation.
  let dest;
  for(let i=0;i<4;i++){
    try{dest=await github(target,user.token);break}
    catch(e){if(![403,404].includes(e.status)||i===3)throw e;await new Promise(resolve=>setTimeout(resolve,700*(i+1)))}
  }
  if(dest.id!==record.repo_id||dest.owner.id!==user.uid||dest.private||dest.fork||dest.archived)
    error("El repositorio de destino cambió. No se modificó.",409);
  const file=target+"/contents/.github/workflows/bundle.yml";
  let commit;
  try{
    // No SHA: the Contents API cannot overwrite an existing workflow.
    const result=await github(file,user.token,"PUT",{message:"Package public MCP at "+revision,content});
    commit=result.commit.sha;
  }catch(e){
    if(![409,422].includes(e.status))throw e;
    const existing=await github(file,user.token);
    if(existing.content.replace(/\s/g,"")!==content)error("Ya existe un flujo distinto en este destino.",409);
    commit=(await github(target+"/commits?path=.github/workflows/bundle.yml&per_page=1",user.token))[0]?.sha;
  }
  if(!hash.test(commit))error("No se pudo confirmar el flujo.");
  await sql(env,"UPDATE publications SET workflow=? WHERE uid=? AND source=?",commit,user.uid,source).run();
  return json(view(await find()),201);
}
async function publication(req,env,path,user){
  if(req.method==="GET"&&path==="/api/mine"){
    const rows=await sql(env,"SELECT * FROM publications WHERE uid=? AND workflow IS NOT NULL ORDER BY created DESC LIMIT 50",user.uid).all();
    return json(rows.results.map(view));
  }
  if(req.method==="GET"&&path==="/api/review"&&user.uid===ADMIN){
    const rows=await sql(env,"SELECT * FROM publications WHERE workflow IS NOT NULL ORDER BY created DESC").all();
    return json(rows.results.map(view));
  }
  if(req.method!=="POST")error("Ruta no disponible.",404);
  if(Number(req.headers.get("content-length"))>4096)error("Solicitud demasiado grande.",413);
  const body=await req.json().catch(()=>null);
  if(!body)error("Solicitud inválida.");
  if(path==="/api/publish")return publish(env,user,body.source);
  if(path==="/api/review"&&user.uid===ADMIN){
    const row=await sql(env,"SELECT * FROM publications WHERE login||'/'||repo=? AND workflow IS NOT NULL",body.repo).first();
    if(!row)error("Paquete desconocido.",404);
    if(body.commit!==null){
      if(!hash.test(body.commit))error("Revisión no válida.");
      const base="repos/"+row.login+"/"+row.repo;
      const repo=await github(base,user.token);
      const [latest]=await github(base+"/commits?path=manifest.json&per_page=1",user.token);
      if(repo.private||repo.id!==row.repo_id||repo.owner.id!==row.uid||latest?.sha!==body.commit||
        latest.author?.login!=="github-actions[bot]"||!latest.commit.message.startsWith("Publish verified stdio bundle for "))
        error("Revisa la última publicación de GitHub Actions.",409);
    }
    await sql(env,"UPDATE publications SET approved=? WHERE uid=? AND source=?",body.commit,row.uid,row.source).run();
    return json({ok:true});
  }
  error("Ruta no disponible.",404);
}
