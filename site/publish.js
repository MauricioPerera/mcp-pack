(()=>{
 const form=$('#publish'),mode=$('#mode'),status=$('#progress');
 let target,workflow,download;
 const repoPattern=/^https:\/\/github\.com\/([a-z0-9][a-z0-9-]{0,38})\/([\w][\w.-]*?)(?:\.git)?(?:\/tree\/([\w.-]+)(?:\/([\w./-]+))?)?\/?$/i;
 const sha=/^[a-f0-9]{40}$/;
 async function request(path){
  const r=await fetch('https://api.github.com/repos/'+path,{signal:AbortSignal.timeout(14000)});
  if(!r.ok)throw Error(r.status===403||r.status===429?'GitHub ha limitado las consultas. Vuelve a intentarlo más tarde.':'No encontramos el repositorio público o el paquete aún no está publicado.');
  return r.json();
 }
 function reset(){
  status.textContent='';form.hidden=false;$('#guide').hidden=true;$('#submitBox').hidden=true;
  $('#checkPackage').hidden=false;
  $('#accountBox').hidden=$('#account').disabled=mode.value==='ready';
  $('#sourceLabel').textContent=mode.value==='ready'?'URL del paquete portátil':'Repositorio original';
  if(download)URL.revokeObjectURL(download);
 }
 mode.onchange=reset;$('#back').onclick=reset;
 async function busy(fn){
  status.textContent='Consultando GitHub…';
  for(const b of document.querySelectorAll('.wizard button,.wizard input,.wizard select'))b.disabled=true;
  try{await fn()}catch(e){status.textContent=e.name==='Error'?e.message:'No pudimos consultar GitHub. Comprueba la conexión e inténtalo de nuevo.'}
  finally{
   for(const b of document.querySelectorAll('.wizard button,.wizard input,.wizard select'))b.disabled=false;
   $('#account').disabled=mode.value==='ready';
  }
 }
 async function check(){
  const repo=await request(target);
  if(repo.full_name.toLowerCase()!==target.toLowerCase()||repo.private||repo.archived||repo.fork||repo.owner.type!=='User')throw Error('Usa un repositorio público activo de tu cuenta personal, sin bifurcar.');
  const [commit]=await request(target+'/commits?path=manifest.json&per_page=1');
  if(!commit||!sha.test(commit.sha)||commit.author?.login!=='github-actions[bot]'||!commit.commit.message.startsWith('Publish verified stdio bundle for '))throw Error('Aún no hay una publicación de mcp-pack. Comprueba el resultado de Actions.');
  const url='https://github.com/'+target;
  const args=new URLSearchParams({title:'[Marketplace] '+target,body:[
   'Solicito publicar en el catálogo esta versión de mi paquete.',
   '',url,'',url+'/commit/'+commit.sha,'',url+'/actions',
   '','Confirmo que puedo redistribuir este paquete y sus dependencias.',
   '','Permisos, conexiones externas y tratamiento de datos (completar antes de enviar): '
  ].join('\n')});
  $('#submitPackage').href='https://github.com/MauricioPerera/mcp-pack/issues/new?'+args;
  $('#submitBox').hidden=false;$('#checkPackage').hidden=true;
  status.textContent='Publicación encontrada · '+commit.sha.slice(0,10);
 }
 $('#checkPackage').onclick=()=>busy(check);
 $('#copyWorkflow').onclick=async()=>{
  try{await navigator.clipboard.writeText(workflow);status.textContent='Flujo copiado. Pégalo en el editor de GitHub.'}
  catch{status.textContent='Descarga el archivo bundle.yml y copia su contenido.'}
 };
 form.onsubmit=e=>{
  e.preventDefault();
  busy(async()=>{
   const m=repoPattern.exec($('#source').value.trim());
   if(!m)throw Error('Usa una URL de GitHub con el formato https://github.com/autor/proyecto.');
   const [,owner,name,ref,dir='']=m;
   if((ref&&!/^\w/.test(ref))||(dir&&dir.split('/').some(p=>!/^\w/.test(p))))throw Error('La rama o ruta no es compatible.');
   const source=owner+'/'+name,ready=mode.value==='ready';
   if(ready){
    if(ref||!/-dot(?:-[0-9a-f]{8})?$/.test(name))throw Error('Indica la raíz del repositorio generado por mcp-pack, con sufijo -dot o -dot-xxxxxxxx.');
    target=source;await check();
   }else{
    const repo=await request(source);
    if(repo.private||repo.full_name.toLowerCase()!==source.toLowerCase())throw Error('Indica la URL actual de un repositorio público.');
    const [upstream,pack]=await Promise.all([request(source+'/commits/'+encodeURIComponent(ref||repo.default_branch)),request('MauricioPerera/mcp-pack/commits/main')]);
    if(!sha.test(upstream.sha)||!sha.test(pack.sha))throw Error('No pudimos identificar la versión del proyecto.');
    const r=await fetch('https://raw.githubusercontent.com/MauricioPerera/mcp-pack/'+pack.sha+'/automation/bundle.yml.in',{signal:AbortSignal.timeout(14000)});
    if(!r.ok)throw Error('No se pudo cargar la plantilla de conversión.');
    const template=await r.text();
    let branch='';
    if(ref&&!/^[0-9a-f]{7,40}$/i.test(ref)){
     const branches=await request(source+'/git/matching-refs/heads/'+ref);
     if(branches.some(v=>v.ref==='refs/heads/'+ref))branch=ref;
    }
    workflow=template.replaceAll('@SOURCE@','https://github.com/'+source).replaceAll('@REVISION@',upstream.sha)
      .replaceAll('@SUBDIR@',dir).replaceAll('@BRANCH@',branch).replaceAll('@PACK_SHA@',pack.sha);
    const slug=(dir||name).split('/').pop().slice(0,70).replace(/\.+$/,'')+'-dot';
    target=$('#account').value+'/'+slug;
    if(source.toLowerCase()===target.toLowerCase())throw Error('El destino debe ser distinto del origen.');
    $('#createRepo').href='https://github.com/new?name='+slug;
    $('#newFile').href='https://github.com/'+target+'/new/main?filename=.github%2Fworkflows%2Fbundle.yml';
    $('#runLink').href='https://github.com/'+target+'/actions';
    download=URL.createObjectURL(new Blob([workflow],{type:'text/plain'}));
    $('#download').href=download;
    status.textContent='Flujo preparado · '+upstream.sha.slice(0,10);
   }
   $('#instructions').hidden=ready;
   $('#destination').textContent=target;form.hidden=true;$('#guide').hidden=false;
  });
 };
 reset();
})();
