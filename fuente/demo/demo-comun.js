/* Aviso fijo de demostración con botón para reiniciar */
function demoAviso(){if(window.top!==window.self)return;   // dentro de la web (recorrido): sin pastilla ni avisos
  if(typeof DEMO_AVISO!=='undefined'&&DEMO_AVISO===false){demoPantalla();return}if(document.getElementById('demobar'))return;
  const css=document.createElement('style');css.textContent='#demobar{position:fixed;left:max(10px,env(safe-area-inset-left));bottom:calc(74px + env(safe-area-inset-bottom,0px));z-index:9000;display:flex;align-items:center;gap:8px;max-width:calc(100vw - 110px);padding:6px 6px 6px 8px;border-radius:999px;background:rgba(47,55,57,.94);color:#fff;font:600 12px/1.2 system-ui,sans-serif;box-shadow:0 4px 14px rgba(0,0,0,.25)}#demobar b{background:#a2db75;color:#1f2a10;border-radius:999px;padding:3px 8px;font-size:11px;letter-spacing:.06em}#demobar span{opacity:.9;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}#demobar button{border:0;border-radius:999px;background:rgba(255,255,255,.16);color:#fff;font:600 12px system-ui,sans-serif;padding:5px 10px;cursor:pointer}@media(min-width:900px){#demobar{bottom:18px}}';
  document.head.appendChild(css);const d=document.createElement('div');d.id='demobar';
  d.innerHTML='<b>DEMO</b><span>'+(typeof DEMO_AVISO==='string'?DEMO_AVISO:'Finca simulada')+'</span><button type="button" data-demo-reset>Reiniciar</button>';
  document.body.appendChild(d)}
document.addEventListener('click',e=>{if(!e.target.closest||!e.target.closest('[data-demo-reset]'))return;
  if(!st.demoConf){st.demoConf=true;toast('Pulsa otra vez «Reiniciar» para volver a la finca de demostración desde cero');setTimeout(()=>st.demoConf=false,5000);return}
  demoLimpia();setTimeout(()=>location.reload(),300)});
/* Todas las demos viven en fieldanddata.com (mismo almacenamiento del navegador): si había otra demo, se borra y se empieza de cero */
function demoLimpia(){try{for(const k of Object.keys(localStorage))if(k.startsWith('abono.'))localStorage.removeItem(k)}catch(_){}
  try{indexedDB.databases&&indexedDB.databases().then(L=>L.forEach(x=>x.name&&indexedDB.deleteDatabase(x.name)))}catch(_){}}
async function demoArranque(){demoAviso();let hecho=null,otra=false;try{hecho=localStorage.getItem(DEMO_K);otra=Object.keys(localStorage).some(k=>k.startsWith('abono.demo.')&&k!==DEMO_K)}catch(e){}
  if(hecho)return false;
  if(otra){demoLimpia();setTimeout(()=>location.reload(),300);return true}
  try{await demoSembrar()}catch(e){console.error('demo',e)}
  location.reload();return true}
/* IA de la demo: el servidor de IA de FIELD & DATA por su entrada «demo» (sin sesión, con límites por día) */
const DEMO_IA_URL='__DEMO_IA_URL__';
const DEMO_ERR={creditos:'ia_creditos',limite:'ia_cuota',limite_demo:'ia_demo',ocupada:'ia_ocupada',clave:'ia_clave',sin_clave:'ia_clave',origen:'ia_origen',demo_off:'ia_origen'};
const demoB64=b=>new Promise((res,rej)=>{const fr=new FileReader();fr.onload=()=>res(String(fr.result).split(',')[1]);fr.onerror=rej;fr.readAsDataURL(b)});
async function demoPost(body,ms){const c=new AbortController(),t=setTimeout(()=>c.abort(),ms);let r;
  try{r=await fetch(DEMO_IA_URL,{method:'POST',headers:{'content-type':'application/json','x-fd-demo':'1'},body:JSON.stringify(body),signal:c.signal})}
  catch(e){throw{code:e&&e.name==='AbortError'?'ia_tiempo':'red'}}finally{clearTimeout(t)}
  const j=await r.json().catch(()=>null);if(!r.ok||!j||!j.text){console.warn('IA demo',r.status,j);throw{code:(j&&DEMO_ERR[j.error])||'ia_error',detail:j&&(j.detail||j.error)}}return j.text}
window.DEMO_IA={on:/^https:\/\//.test(DEMO_IA_URL),nombre:()=>'Claude Opus 5.5',respaldo:false,ultimo:'Claude',
  async chat(chat,contexto,blob){if(!navigator.onLine)throw{code:'red'};const images=blob?[{data:await demoB64(blob),type:blob.type||'image/jpeg'}]:[];
    return demoPost({chat:chat.slice(-20),contexto,images},images.length?90000:60000)},
  async json(prompt,blobs,opts){if(!navigator.onLine)throw{code:'red'};const images=[];for(const b of blobs||[])images.push({data:await demoB64(b),type:b.type||'image/jpeg'});
    return demoPost({prompt,images,...(opts&&opts.rapido?{rapido:true}:{}),...(opts&&opts.pro?{pro:true}:{}),...(opts&&opts.placa?{placa:opts.placa}:{})},images.length?90000:60000)}};

/* Reiniciar sin la pastilla de demo: abrir la dirección con ?reiniciar */
if(/[?&]reiniciar\b/.test(location.search)){demoLimpia();history.replaceState(null,'',location.pathname);setTimeout(()=>location.reload(),300)}
/* Pantalla completa: en Android y ordenador se pide al primer toque; en iPhone solo se puede desde la pantalla de inicio, así que se explica una vez */
function demoPantalla(){if(instalada())return;
  const fs=()=>{const d=document.documentElement,r=d.requestFullscreen||d.webkitRequestFullscreen;if(r&&!document.fullscreenElement&&!document.webkitFullscreenElement)try{const x=r.call(d,{navigationUI:'hide'});x&&x.catch&&x.catch(()=>{})}catch(_){}};
  if(!esIOS()){document.addEventListener('pointerup',fs,{once:true});return}
  let visto=false;try{visto=!!localStorage.getItem('fd.pantalla.visto')}catch(_){}if(visto)return;
  const css=document.createElement('style');css.textContent='#fdpc{position:fixed;left:max(12px,env(safe-area-inset-left));right:max(12px,env(safe-area-inset-right));bottom:calc(84px + env(safe-area-inset-bottom,0px));z-index:9000;display:flex;gap:12px;align-items:flex-start;padding:14px 14px 14px 16px;border-radius:16px;background:#1f2d2b;color:#fff;font:500 14px/1.35 system-ui,sans-serif;box-shadow:0 8px 24px rgba(0,0,0,.3)}#fdpc b{display:block;font-size:15px;margin-bottom:3px}#fdpc button{flex:none;border:0;border-radius:999px;background:#a2db75;color:#16220c;font:700 13px system-ui,sans-serif;padding:8px 14px}';
  document.head.appendChild(css);const d=document.createElement('div');d.id='fdpc';
  d.innerHTML='<div><b>Verla a pantalla completa</b>Ábrela en Safari, toca Compartir y elige «Añadir a pantalla de inicio». Se abrirá como una app, sin barras.</div><button type="button">Vale</button>';
  d.querySelector('button').onclick=()=>{try{localStorage.setItem('fd.pantalla.visto','1')}catch(_){}d.remove()};
  setTimeout(()=>document.body.appendChild(d),2500)}

/* Para la web: la página que lleva la demo dentro de un móvil la mueve con esto (st y renderAll no son propiedades de window) */
window.FD_DEMO={listo:()=>{try{return !!st.ready}catch(_){return false}},
  ir:(tab,cab)=>{try{if(cab&&cabById(cab))st.cab=cab;st.tab=tab;renderAll();scrollTo(0,0)}catch(e){console.warn('FD_DEMO',e)}},
  sinPortada:()=>{try{cerrarSplash()}catch(_){const sp=document.getElementById('splash');if(sp)sp.hidden=true}}};
