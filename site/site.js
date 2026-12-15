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
function render(filter){
 $('#cards').innerHTML=entries.map(([name,slug,group,lang,desc,,icon],i)=>filter==='Todas'||group===filter?
 `<article class="c${i}"><div class="top"><svg viewBox="0 0 24 24" aria-hidden="true">${icon}</svg><span>${escapeText(lang)}</span><a aria-label="GitHub de ${escapeText(name)}" href="${root+slug}"><img alt="" width="19" src="github.svg"></a></div><h3>${escapeText(name)}</h3><p>${escapeText(desc)}</p><button data-open="${i}" aria-label="Ver prompt de ${escapeText(name)}">Ver prompt <span>→</span></button></article>`:'').join('');
}
render('Todas');
async function loadCatalog(){
 const remote='https://raw.githubusercontent.com/MauricioPerera/mcp-pack/refs/heads/main/site/catalog.json?lang=es';
 for(const url of [remote,'/catalog.json']){
  try{
   const response=await fetch(url,{signal:AbortSignal.timeout(5500)});
   if(!response.ok)continue;
   const rows=await response.json();
   if(!Array.isArray(rows)||!rows.length)continue;
   if(!rows.every(row=>row?.descriptionVersion?.startsWith('es-')))continue;
   const known=new Set(entries.map(row=>row[1]));
   const icon='<path d="m12 2 9 5v10l-9 5-9-5V7zM3 7l9 5 9-5m-9 5v10"/>';
   for(const row of rows){
    if(!row||![row.slug,row.name,row.description,row.language,row.task].every(v=>typeof v==='string'&&v.length))continue;
    if(!/^[A-Za-z0-9_][A-Za-z0-9_.-]*-dot(?:-[a-f0-9]{8})?$/.test(row.slug)||row.url!==root+row.slug||known.has(row.slug))continue;
    entries.push([row.name,row.slug,'Utilidades',row.language,row.description,row.task,icon]);
    known.add(row.slug);
   }
   render($('.filters [aria-pressed="true"]').textContent);
   return;
  }catch{ /* Try the snapshot bundled with Pages if GitHub is unavailable. */ }
 }
}
loadCatalog();
const dialog=$('#demo'), field=$('textarea');
document.addEventListener('click',e=>{
 const opener=e.target.closest('[data-open]');
 if(opener){
  const [name,slug,,,,task]=entries[opener.dataset.open];
  $('#title').textContent=name;
  $('#repo').href=root+slug;
  field.value=`En tu entorno Linux clona con git clone --depth 1 ${root+slug}.git en una carpeta nueva. Entra en ella y revisa AGENTS.md y el lanzador mcp. ${slug==='dot-mcp-demo'?'':'Verifica sha256sum --strict -c SHA256SUMS antes de ejecutar el paquete. '}No instales ni compiles nada ni cambies tu configuración MCP. Usa solo los ejecutables incluidos.\n\nEjecuta sh mcp test, sh mcp list y sh mcp describe para las herramientas necesarias. ${Number(opener.dataset.open)<featuredCount?'Haz llamadas reales a través del cliente incluido o por stdio.':'Respeta los límites de la prueba que sigue.'}\n\n${task}\n\nInforma del resultado real y cualquier error. Si no puedes ejecutarlo, indícalo sin simular respuestas.`;
  $('#status').textContent='';dialog.showModal();$('#close').focus();
 }
 if(e.target.closest('.filters button')){
  document.querySelectorAll('.filters button').forEach(b=>b.setAttribute('aria-pressed',b===e.target));
  render(e.target.textContent);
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

