const $=s=>document.querySelector(s);
const root='https://github.com/MauricioPerera/';
const entries=[
['Time','time-dot-b3573f3b','Utilidades','Python','Convierte horarios y coordina reuniones entre zonas horarias.','Usa convert_time para convertir las 12:00 UTC a Tokio y a Ciudad de México. Devuelve una tabla con las horas locales, fechas y diferencias respecto a UTC.','<circle cx="12" cy="12" r="9"/><path d="M12 6v6l4 2"/>'],
['Memory','memory-dot','Memoria','Node.js','Crea un grafo de conocimiento con entidades, observaciones y relaciones.','Crea un directorio temporal fuera del repositorio y exporta MEMORY_FILE_PATH con una ruta absoluta nueva dentro de él, terminada en graph.jsonl. Crea dos entidades ficticias, Luna y Proyecto Atlas, y la relación Luna dirige Proyecto Atlas. Cierra el servidor y consulta read_graph en otro proceso con la misma variable. Comprueba si sigue ahí la relación.','<path d="m10 6-5 10m9-10 5 10M8 18h8"/><circle cx="12" cy="5" r="3"/><circle cx="5" cy="18" r="3"/><circle cx="19" cy="18" r="3"/>'],
['Notas SQLite','mcp-knowledge-server-dot','Memoria','Python','Guarda notas con etiquetas y recupera su contenido por palabras clave.','En una carpeta temporal nueva fuera del repositorio, exporta NOTES_DB con la ruta absoluta de notas.db. Guarda una nota titulada Viaje cuyo contenido sea Visitar el museo de Tokio. Añade la etiqueta asia. Busca Tokio tras reiniciar el servidor con la misma base y confirma el contenido por ID.','<ellipse cx="12" cy="5" rx="8" ry="3"/><path d="M4 5v14c0 4 16 4 16 0V5M4 12c0 4 16 4 16 0"/>'],
['Sequential Thinking','sequentialthinking-dot-94b79d1a','Utilidades','Node.js','Organiza una secuencia de pasos y comprueba el progreso de la sesión.','En una sola sesión de sh mcp serve por JSON-RPC stdio, inicializa MCP y usa sequentialthinking para registrar tres textos ficticios: Boceto, Prototipo y Prueba. Devuelve el contador de historial de cada llamada. Cierra stdin al terminar.','<path d="M9 6h12M9 12h12M9 18h12M3 6h1m-1 6h1m-1 6h1"/>'],
['Unconventional Thinking','Unconventional-thinking-dot','Memoria','Node.js','Explora alternativas a una idea y guarda las conexiones entre ellas.','Usa un HOME temporal nuevo fuera del repositorio para todas las llamadas. Crea un registro sobre cómo reducir el ruido en una oficina con generate_unreasonable_thought. Usa su ID y branch_thought para generar una alternativa opposite. Lee ambos recursos por resources/read en una sesión MCP por stdio y muestra los textos y su relación.','<path d="M6 18V7m0 9c8 0 12-2 12-9"/><circle cx="6" cy="5" r="2.5"/><circle cx="18" cy="5" r="2.5"/><circle cx="6" cy="19" r="2.5"/>'],
['Análisis de texto','dot-mcp-demo','Utilidades','Go','Cuenta palabras y detecta los términos más frecuentes de un texto.','Usa text_stats y top_words con el texto «Luna, sol y luna». Devuelve el número de palabras y el término más frecuente con su conteo.','<path d="M4 8V5h16v3M12 5v14M8 19h8"/>']
];
const featuredCount=entries.length;
function escapeText(value){
 return value.replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
}
const info=new Map(), favoriteKey='mcp-pack-favorites';
let saved=new Set();
try{saved=new Set(JSON.parse(localStorage.getItem(favoriteKey)||'[]'))}catch{}
const urlFor=slug=>info.get(slug)?.url||root+slug;
const normalize=s=>s.normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase();
function render(){
 const filter=$('.filters [aria-pressed="true"]').textContent;
 const query=normalize($('#query').value.trim()).split(/\s+/);
 const origin=$('#origin').value,runtime=$('#runtime').value;
 let count=0;
 $('#cards').innerHTML=entries.map(([name,slug,group,lang,desc,,icon],i)=>{
  const row=info.get(slug),url=urlFor(slug),owner=row?.publisher||'MauricioPerera',source=row?.source||url;
  const tools=row?.tools||(slug==='dot-mcp-demo'?['text_stats','top_words']:[]);
  const terms=normalize([name,slug,group,lang,desc,source,owner,...tools].join(' '));
  if((filter!=='Todas'&&group!==filter)||(runtime&&runtime!==lang)||(origin==='Comunidad'&&!row?.community)||
     (origin==='Favoritos'&&!saved.has(url))||!query.every(word=>terms.includes(word)))return '';
  count++;
  const title=escapeText(name),fav=saved.has(url);
  const validation=row?.community?`<a href="${row.validation}">Comunidad · Pruebas ↗</a>`:'';
  return `<article class="c${i}"><div class="top"><svg viewBox="0 0 24 24" aria-hidden="true">${icon}</svg><span>${escapeText(lang)}</span>
   <a aria-label="GitHub de ${title}" href="${url}"><img alt="" width="19" src="github.svg"></a>
   <button class="save" data-save="${i}" aria-label="Favorito · ${title}" aria-pressed="${fav}"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 21 3.4 12.4C-2 6.9 5.5-1 12 6c6.5-7 14 1 8.6 6.4Z"/></svg></button></div>
   <h3>${title}</h3><div class="credits"><a href="${source}">@${source.split('/')[3]}</a> ${validation}</div>
   <p>${escapeText(desc)}</p>
   ${row?.community?`<small>Publicado por @${owner} · <a href="${url}/tree/${row.commit}">${row.commit.slice(0,8)} ↗</a> · ★ ${Number(row.stars)}</small>`:''}
   ${tools.length?`<details><summary>${tools.length} ${tools.length===1?'herramienta':'herramientas'}</summary><div class="tools">${tools.map(t=>'<code>'+escapeText(t)+'</code>').join('')}</div></details>`:''}
   <button data-open="${i}" aria-label="Ver prompt de ${title}">Ver prompt <span>→</span></button></article>`;
 }).join('');
 $('#results').textContent=count+' de '+entries.length+' paquetes';
 $('#empty').hidden=!!count;
 $('#empty p').textContent=origin==='Favoritos'&&!saved.size?'Guarda un MCP con el corazón para encontrarlo aquí.':origin==='Comunidad'&&!Array.from(info.values()).some(r=>r.community)?'Aún no hay paquetes de la comunidad. Puedes presentar el primero.':'No encontramos paquetes con estos filtros.';
}
for(const id of ['#query','#origin','#runtime'])$(id).oninput=render;
$('#reset').onclick=()=>{$('#query').value=$('#runtime').value=$('#origin').value='';$('.filters button').click()};
render();
async function loadCatalog(){
 const remote='https://raw.githubusercontent.com/MauricioPerera/mcp-pack/refs/heads/main/site/catalog.json?market=1';
 for(const url of [remote,'/catalog.json']){
  try{
   const response=await fetch(url,{signal:AbortSignal.timeout(5500)});
   if(!response.ok)continue;
   const rows=await response.json();
   if(!Array.isArray(rows)||!rows.length)continue;
   if(!rows.every(row=>row?.descriptionVersion?.startsWith('es-')))continue;
   const icon='<path d="m12 2 9 5v10l-9 5-9-5V7zM3 7l9 5 9-5m-9 5v10"/>';
   for(const row of rows){
    // Never restore withdrawn third-party releases from the static backup.
    if(url==='/catalog.json'&&row?.community)continue;
    if(!row||![row.slug,row.name,row.description,row.language,row.task].every(v=>typeof v==='string'&&v.length))continue;
    if(!/^[A-Za-z0-9_][A-Za-z0-9_.-]*-dot(?:-[a-f0-9]{8})?$/.test(row.slug))continue;
    if(!/^https:\/\/github\.com\/[a-z0-9-]+\/[\w.-]+$/i.test(row.source)||!/^[a-f0-9]{40}$/.test(row.commit))continue;
    if(row.community){
     if(!/^[a-z0-9-]+$/i.test(row.publisher)||row.url!=='https://github.com/'+row.publisher+'/'+row.slug||
       !row.validation?.startsWith(row.url+'/actions/runs/')||!/^https:\/\/github\.com\/[\w-]+\/[\w.-]+\/actions\/runs\/\d+$/.test(row.validation))continue;
    }else if(row.url!==root+row.slug)continue;
    const key=row.community?row.publisher+'/'+row.slug:row.slug;
    if(info.has(key))continue;
    info.set(key,row);
    if(entries.some(entry=>entry[1]===key))continue;
    const group=row.tools?.some(t=>/^(read_graph|create_entities|save_note|store_memory)$/.test(t))?'Memoria':'Utilidades';
    entries.push([row.name,key,group,row.language,row.description,row.task,icon]);
   }
   render();
   return;
  }catch{ /* Try the snapshot bundled with Pages if GitHub is unavailable. */ }
 }
}
// El catálogo y las fuentes pueden cambiar la posición durante el salto al formulario.
function followPublishLink(){
 const panel=$('#publicar');
 let following=false,previousTop;
 function align(){
  if(!following||location.hash!=='#publicar')return;
  const top=Math.round(panel.getBoundingClientRect().top+scrollY);
  const end=$('footer').getBoundingClientRect().bottom+scrollY;
  const space=Math.max(0,Math.ceil(top+innerHeight-end));
  document.body.style.paddingBottom=space?space+'px':'';
  if(previousTop!==undefined&&top!==previousTop){
   panel.scrollIntoView({block:'start',behavior:'instant'});
  }
  previousTop=top;
 }
 function start(){
  following=location.hash==='#publicar';
  previousTop=undefined;
  if(following)align();
  else document.body.style.paddingBottom='';
 }
 for(const type of ['pointerdown','wheel','touchstart','keydown']){
  window.addEventListener(type,()=>{following=false},{passive:true});
 }
 window.addEventListener('hashchange',start);
 document.querySelectorAll('a[href="#publicar"]').forEach(link=>link.addEventListener('click',()=>{
  if(location.hash==='#publicar')start();
 }));
 const observer=new ResizeObserver(align);
 for(const section of ['#dot','#catalogo','#guia','.hero','#preguntas'])observer.observe($(section));
 window.addEventListener('resize',align);
 start();
}
followPublishLink();
loadCatalog();
const dialog=$('#demo'), field=$('textarea');
document.addEventListener('click',e=>{
 const save=e.target.closest('[data-save]');
 if(save){
  const url=urlFor(entries[save.dataset.save][1]);
  if(saved.has(url))saved.delete(url);else saved.add(url);
  try{localStorage.setItem(favoriteKey,JSON.stringify([...saved]))}catch{}
  render();document.querySelector('[data-save="'+save.dataset.save+'"]')?.focus({preventScroll:true});
  return;
 }
 const opener=e.target.closest('[data-open]');
 if(opener){
  const [name,slug,,,,task]=entries[opener.dataset.open];
  $('#title').textContent=name;
  const row=info.get(slug),url=urlFor(slug);
  $('#repo').href=url;
  $('#history').href=url+'/commits';
  $('#checks').hidden=slug==='dot-mcp-demo';
  $('#checks').href=row?.validation||url+'/actions';
  $('#review').hidden=!row?.community||!row.issue;
  $('#review').href=root+'mcp-pack/issues/'+Number(row?.issue);
  $('#copyUrl').onclick=async()=>{
   try{await navigator.clipboard.writeText(url);$('#status').textContent='URL copiada.'}
   catch{$('#status').textContent=url}
  };
  $('#demo p').textContent=row?.community?'Paquete comunitario de @'+row.publisher+'. Las pruebas funcionales no son una auditoría de seguridad.':'Edita la tarea si quieres y pega el texto en tu agente.';
  field.value=row?.community?`En un entorno Linux aislado sin credenciales, descarga únicamente la revisión ${row.commit} de ${url}.git en una carpeta temporal nueva mediante git init, git fetch --depth 1 y git checkout --detach FETCH_HEAD. Verifica que git rev-parse HEAD coincide con esa revisión. Desactiva la red antes de ejecutar el paquete. Si no puedes aislarlo, detente. Revisa los archivos y ejecuta sha256sum --strict -c SHA256SUMS. No instales nada ni modifiques tu configuración. Ejecuta sh mcp test y sh mcp list. ${task} Informa del resultado real.`:`En tu entorno Linux clona con git clone --depth 1 ${root+slug}.git en una carpeta nueva. Entra en ella y revisa AGENTS.md y el lanzador mcp. ${slug==='dot-mcp-demo'?'':'Verifica sha256sum --strict -c SHA256SUMS antes de ejecutar el paquete. '}No instales ni compiles nada ni cambies tu configuración MCP. Usa solo los ejecutables incluidos.\n\nEjecuta sh mcp test, sh mcp list y sh mcp describe para las herramientas necesarias. ${Number(opener.dataset.open)<featuredCount?'Haz llamadas reales a través del cliente incluido o por stdio.':'Respeta los límites de la prueba que sigue.'}\n\n${task}\n\nInforma del resultado real y cualquier error. Si no puedes ejecutarlo, indícalo sin simular respuestas.`;
  $('#status').textContent='';dialog.showModal();$('#close').focus();
 }
 if(e.target.closest('.filters button')){
  document.querySelectorAll('.filters button').forEach(b=>b.setAttribute('aria-pressed',b===e.target));
  render();
 }
 if(e.target.closest('nav a, #menu')){
  const open=e.target.id==='menu'&&!$('#nav').classList.contains('open');
  $('#nav').classList.toggle('open',open);$('#menu').setAttribute('aria-expanded',open);
 }
});
$('#copy').onclick=async()=>{
 try{await navigator.clipboard.writeText(field.value);$('#status').textContent='Copiado. Pega el prompt en Dot.'}
 catch{field.focus();field.select();$('#status').textContent='Texto seleccionado. Usa la opción Copiar de tu dispositivo.'}
};
field.oninput=()=>$('#status').textContent='';
$('#close').onclick=()=>dialog.close();
dialog.onclick=e=>{if(e.target===dialog&&!e.target.closest('button')){const r=dialog.getBoundingClientRect();if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)dialog.close()}};

// El ejemplo usa la misma tabla que se ve en pantalla, sin incluir la solución.
const copyExample=$('#copyExample');
copyExample.hidden=false;
copyExample.onclick=async()=>{
 const example=$('#dotExample'),status=$('#exampleStatus');
 const rows=Array.from(example.querySelectorAll('tr'),row=>
  Array.from(row.cells,cell=>cell.textContent).join(','));
 const task=example.querySelector('p').textContent+'\n\n'+rows.join('\n');
 try{
  await navigator.clipboard.writeText(task);
  status.textContent='Ejemplo copiado. Pégalo en un chat con Dot.';
 }catch{
  const range=document.createRange();
  range.selectNodeContents(example);
  const selection=window.getSelection();
  selection.removeAllRanges();
  selection.addRange(range);
  status.textContent='Ejemplo seleccionado. Usa la opción Copiar de tu dispositivo.';
 }
};
