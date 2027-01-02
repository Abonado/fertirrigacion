const C='abonado-v292-paloma-riego';
const FILES=['./','./index.html','./manifest.webmanifest','./icon-192.png','./icon-512.png','./apple-touch-icon.png','./badge-96.png','./pdf-lib.min.js','./parte-tpl.js','./parte-tpl-p.js','./nube.js','./carga.jpg','./carga-pc.jpg'];
/* Cloudflare Pages redirige /index.html a /: una respuesta que viene de una redirección NO se puede servir a una navegación
   (Safari: «Response served by service worker has redirections»), así que se guarda y se sirve siempre una copia limpia. */
const limpia=r=>r&&r.redirected?r.blob().then(b=>new Response(b,{status:r.status,statusText:r.statusText,headers:r.headers})):Promise.resolve(r);
self.addEventListener('install',e=>{e.waitUntil(caches.open(C).then(c=>Promise.all(FILES.map(f=>fetch(new Request(f,{cache:'reload'})).then(r=>{if(!r.ok)throw new Error(f+' '+r.status);return limpia(r)}).then(r=>c.put(f,r))))));self.skipWaiting()});   // siempre de la red, nunca de la caché del navegador
self.addEventListener('activate',e=>{e.waitUntil(caches.keys().then(ks=>Promise.all(ks.filter(k=>k!==C&&k.replace(/^abonado-v[0-9]+/,'')===C.replace(/^abonado-v[0-9]+/,'')).map(k=>caches.delete(k)))));self.clients.claim()});
/* La app abre al instante con lo guardado en el móvil (aunque no haya cobertura o la red bloquee el servidor, p. ej. los bloqueos de Cloudflare
   en los partidos). La versión nueva se baja ENTERA por detrás al instalarse el service worker nuevo (install) y la app se recarga sola cuando
   toma el control: nunca se mezclan archivos de dos versiones.
   - Página de la app (la carpeta de este service worker) y sus archivos: primero lo guardado; si no está, la red, y se guarda.
   - Librerías de Firebase (dirección con versión fija) y fuentes: primero lo guardado.
   - Lo demás de la misma web (otras carpetas como riego/, fincas/, planos): la red, y si en 5 s no contesta o falla, lo guardado. */
const BASE=new URL('./',self.location).pathname;
const guarda=(req,r)=>{if(r&&r.ok&&(r.type==='basic'||r.type==='cors')){const cp=r.clone();limpia(cp).then(x=>caches.open(C).then(c=>c.put(req,x))).catch(()=>{})}return limpia(r)};
const red=(req,opt)=>fetch(req,opt).then(r=>guarda(req,r));
const pagina=()=>caches.match('./').then(r=>r||caches.match('./index.html')).then(limpia);
const conPlazo=(p,ms)=>new Promise((ok,ko)=>{const t=setTimeout(()=>ko(new Error('plazo')),ms);p.then(r=>{clearTimeout(t);ok(r)},e=>{clearTimeout(t);ko(e)})});
self.addEventListener('fetch',e=>{if(e.request.method!=='GET')return;const u=new URL(e.request.url);if(u.origin!==location.origin&&!u.hostname.startsWith('fonts.g')&&!u.pathname.startsWith('/firebasejs/'))return;
  if(u.searchParams.has('ver'))return;   // preguntar la versión: siempre al servidor, sin guardarlo
  const same=u.origin===location.origin,nav=e.request.mode==='navigate';
  const propia=same&&u.pathname.startsWith(BASE)&&!u.pathname.slice(BASE.length).includes('/');   // archivos de esta app, no de subcarpetas (otra app o mapas)
  if(nav&&propia&&(u.pathname===BASE||u.pathname===BASE+'index.html')){   // abrir la app: lo guardado al momento
    e.respondWith(pagina().then(r=>r||red(e.request.url,{cache:'no-cache',credentials:'same-origin'})));return}
  if(!nav&&(propia||!same)){   // archivos de la app, Firebase y fuentes: lo guardado al momento
    e.respondWith(caches.match(e.request).then(limpia).then(r=>r||red(e.request,same?{cache:'no-cache'}:undefined)));return}
  // resto: la red con plazo; si no contesta, lo guardado; si no hay nada guardado, se sigue esperando a la red
  const pr=nav?red(e.request.url,{cache:'no-cache',credentials:'same-origin'}):red(e.request,{cache:'no-cache'});
  e.respondWith(conPlazo(pr,5000).catch(()=>caches.match(e.request).then(limpia).then(r=>r||(nav?pagina():null)).then(r=>r||pr)))});
/* Avisos con la app cerrada */
self.addEventListener('push',e=>{let d={};try{d=e.data?e.data.json():{}}catch(_){d={b:e.data?e.data.text():''}}
  e.waitUntil(self.registration.showNotification(d.t||'Abonado · Riego',{body:d.b||'',icon:'icon-192.png',badge:'badge-96.png',tag:d.tag||undefined,renotify:!!d.tag,vibrate:[120,60,120],data:{tab:d.tab||''}}))});
self.addEventListener('notificationclick',e=>{e.notification.close();const tab=(e.notification.data||{}).tab||'';
  e.waitUntil(self.clients.matchAll({type:'window',includeUncontrolled:true}).then(cs=>{for(const c of cs){if(c.url.startsWith(self.registration.scope)&&'focus' in c){c.postMessage({abrir:tab});return c.focus()}}
    return self.clients.openWindow('./'+(tab?'#ir='+tab:''))}))});
