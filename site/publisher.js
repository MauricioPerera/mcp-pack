(()=>{
 const status=$('#autoStatus'),login=$('#login'),form=$('#autoForm'),submit=$('#launch');
 const show=(el,text)=>{el.hidden=false;if(text!==undefined)el.textContent=text};
 async function api(path,data){
  const res=await fetch('/api/'+path,data?{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)}:{cache:'no-store'});
  if(res.status===204)return;
  const json=await res.json();
  if(!res.ok)throw Error(json.error||'No se pudo consultar GitHub.');
  return json;
 }
 const create=(parent,tag,text)=>{const el=document.createElement(tag);el.textContent=text;parent.append(el);return el};
 const link=(parent,url,text)=>{const a=create(parent,'a',text);a.href=url;a.target='_blank';a.rel='noopener'};
 const timers=new Set();
 async function list(admin=false){
  const root=$(admin?'#moderation':'#myPackages');
  const items=await api(admin?'review':'mine');
  root.replaceChildren();
  if(admin&&items.length)create(root,'h3','Moderación');
  for(const row of items){
   const box=create(root,'section',''),base='https://github.com/'+row.repo;
   link(box,base,row.repo);box.append(' · ');link(box,base+'/actions','Pruebas ↗');
   const label=create(box,'p',row.approved?'Versión aprobada · '+row.approved.slice(0,8):'Conversión solicitada. Consulta las pruebas en GitHub.');
   if(admin){
    link(box,row.source,'Código fuente ↗');
    const decide=(approved)=>{
     const button=create(box,'button',approved?'Aprobar revisión…':'Retirar del catálogo');
     button.onclick=async()=>{
      const commit=approved?window.prompt('SHA de publicación revisado (40 caracteres)'):null;
      if(approved&&!commit)return;
      if(!approved&&!confirm('¿Retirar '+row.repo+' del catálogo?'))return;
      button.disabled=true;
      try{await api('review',{repo:row.repo,commit});await list(true)}
      catch(e){label.textContent=e.message;button.disabled=false}
     };
    };
    decide(true);if(row.approved)decide(false);
   }else if(!row.approved){
    const refresh=async(attempt=0)=>{
     if(!box.isConnected)return;
     try{
      const res=await fetch('https://api.github.com/repos/'+row.repo+'/actions/workflows/bundle.yml/runs?head_sha='+row.workflow+'&per_page=1');
      if(!res.ok)return;
      const run=(await res.json()).workflow_runs[0];
      if(run?.status==='completed'){
       label.textContent=run.conclusion==='success'?'Paquete publicado. Pendiente de revisión para el catálogo.':'La conversión no terminó correctamente. Revisa las pruebas en GitHub.';
       return;
      }
      label.textContent='Preparando el paquete y las pruebas AMD64 y ARM64…';
      if(attempt<15&&items.length<5){
       const timer=setTimeout(()=>{timers.delete(timer);refresh(attempt+1)},30000);
       timers.add(timer);
      }
     }catch{ /* The Actions link remains available. */ }
    };
    refresh();
   }
  }
 }
 async function start(){
  const me=await api('me');
  if(!me.active){status.textContent='La publicación con GitHub aún no está activa.';return}
  if(!me.login){
   status.textContent='Conecta tu cuenta personal para publicar desde una URL.';
   show(login);show($('#permissions'));return;
  }
  show($('#signout'));
  status.textContent='Sesión iniciada como @'+me.login;
  if(me.admin)list(true).catch(()=>{});
  if(!me.installed){
   status.textContent+=' · Instala la app en tu cuenta personal para continuar.';
   login.href=me.install;show(login,'Instalar en GitHub ↗');show($('#permissions'));return;
  }
  show(form);
  $('#autoUrl').placeholder='https://github.com/'+me.login+'/mi-mcp';
  await list();
 }
 form.onsubmit=async e=>{
  e.preventDefault();submit.disabled=true;
  status.textContent='Preparando el repositorio y la conversión…';
  try{
   const row=await api('publish',{source:$('#autoUrl').value.trim()});
   status.textContent='Repositorio listo · '+row.repo;
   form.reset();timers.forEach(clearTimeout);timers.clear();await list();
  }catch(e){status.textContent=e.message}
  finally{submit.disabled=false}
 };
 $('#signout').onclick=async()=>{
  try{await api('logout',{});location.reload()}catch(e){status.textContent=e.message}
 };
 start().catch(()=>{status.textContent='No pudimos conectar con la aplicación. Puedes usar las otras opciones.'});
})();
