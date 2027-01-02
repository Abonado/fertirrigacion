import pathlib, json, os
VAR = os.environ.get('VARIANTE', '')   # variante sencilla de un cliente: variantes/<VAR>.json (ver variantes/LEEME.md)
VARI = json.loads(pathlib.Path('variantes/' + VAR + '.json').read_text()) if VAR else None
from PIL import Image, ImageDraw
src = pathlib.Path('abonado-pinta-santos.html').read_text()
out = pathlib.Path(VARI['salida'] if VARI else 'netlify/abonado')
out.mkdir(parents=True, exist_ok=True)
def rep(s, a, b):
    assert s.count(a)==1, a[:60]
    return s.replace(a, b)
s = src
s = rep(s, """<div><h3>Datos</h3><div class="sub">Recetas y ajustes iniciales</div></div>""", """<div><h3>Datos</h3><div class="sub">Copia de seguridad, recetas y ajustes</div></div>
    <div class="row"><button class="btn pri" data-act="backup">Descargar copia de seguridad</button><label class="btn" for="restore">Restaurar copia</label><input type="file" id="restore" accept="application/json,.json" hidden></div>""")
s = rep(s, "else if(t.dataset.act==='save-reg')saveReg();", "else if(t.dataset.act==='backup')backup();\n  else if(t.dataset.act==='save-reg')saveReg();")
s = rep(s, "/* ---------- Arranque ---------- */", r"""/* ---------- Copia de seguridad ---------- */
async function backup(){toast('Preparando copia…');if(Store.mode==='fb'){try{const x=await NUBE.exportAll();await saveBlob(new Blob([JSON.stringify({app:'abonado-pinta-santos',v:2,exportado:new Date().toISOString(),ls:x.ls,adjuntos:x.adjuntos})],{type:'application/json'}),'abonado-copia-'+hoy()+'.json');toast('Copia descargada: '+x.dias+' días y '+Object.keys(x.adjuntos).length+' adjuntos')}catch(e){toast('Necesitas conexión para descargar la copia')}return}
  const ls={};try{for(let i=0;i<localStorage.length;i++){const k=localStorage.key(i);if(k&&k.startsWith('abono.'))ls[k]=localStorage.getItem(k)}}catch(e){}
  const data={app:'abonado-pinta-santos',v:2,exportado:new Date().toISOString(),ls,adjuntos:{}};
  const docs=[...(Store.lsGet('abono.msgs')||[]),...(Store.lsGet('abono.almacen')||[]),...(Store.lsGet('abono.diagnosticos')||[])];
  for(const m of docs)for(const a of m.adjuntos||[]){if(!a.local)continue;const bl=await Adj.idbGet(a.id).catch(()=>null);if(bl)data.adjuntos[a.id]=await new Promise(r=>{const fr=new FileReader();fr.onload=()=>r(fr.result);fr.readAsDataURL(bl)})}
  const regs=Object.keys(ls).filter(k=>k.startsWith('abono.reg.')).length;
  await saveBlob(new Blob([JSON.stringify(data)],{type:'application/json'}),'abonado-copia-'+hoy()+'.json');
  toast('Copia descargada: '+regs+' días y '+Object.keys(data.adjuntos).length+' adjuntos')}
document.addEventListener('change',e=>{if(e.target.id!=='restore'||!e.target.files[0])return;const fr=new FileReader();fr.onload=async()=>{try{const d=JSON.parse(fr.result);if(d.app!=='abonado-pinta-santos')throw 0;
  if(d.ls){for(const[k,v]of Object.entries(d.ls))if(k.startsWith('abono.'))localStorage.setItem(k,v)}
  else{if(d.config)Store.lsSet('abono.config',d.config);for(const r of d.registros||[])if(r&&r.fecha)await Store.setReg(r.fecha,r);if(Array.isArray(d.cambios))Store.lsSet('abono.cambios',d.cambios);if(Array.isArray(d.mensajes))Store.lsSet('abono.msgs',d.mensajes)}
  for(const[id,u]of Object.entries(d.adjuntos||{})){try{const bl=await (await fetch(u)).blob();await Adj.idbPut(id,bl)}catch(_){}}
  if(window.NUBE&&NUBE.user){toast('Subiendo la copia a la nube…');await NUBE.subirLocal(true)}
  toast('Copia restaurada');setTimeout(()=>location.reload(),900)}catch(err){toast('Ese archivo no es una copia de esta app')}};fr.readAsText(e.target.files[0]);e.target.value=''});

/* ---------- Arranque ---------- */""")
import os
fbcfg = pathlib.Path(os.environ.get('FBCFG','firebase-config.json'))
DEMO = bool(VARI and VARI.get('demo'))   # versión de demostración: sin nube (datos en el dispositivo) y con finca simulada
nube = fbcfg.exists() and not DEMO
if DEMO:
    # la finca de demostración sustituye a la configuración real (y a sus nombres)
    a = s.index('const T12='); b = s.index('\n\n/* ---------- Utilidades ---------- */')
    s = s[:a] + pathlib.Path(VARI.get('demoCfg', 'demo/demo-config.js')).read_text() + s[b:]   # cada demo trae su finca
    demo_js = pathlib.Path(VARI.get('demoRuntime', 'demo/demo-runtime.js')).read_text() + '\n' + pathlib.Path('demo/demo-comun.js').read_text()
    s = rep(s, '/* ---------- Arranque ---------- */', demo_js.replace('__DEMO_IA_URL__', VARI.get('iaUrl', '')) + '\n/* ---------- Arranque ---------- */')
    s = rep(s, "  st.ready=true;DIAG.paso('app lista · '+st.tab);", "  if(window.APP_DEMO&&await demoArranque())return;\n  st.ready=true;DIAG.paso('app lista · '+st.tab);")
    for x, y in VARI.get('textos', []): s = s.replace(x, y)
if nube:
    cfg = json.loads(fbcfg.read_text())
    ns = pathlib.Path('nube.src.js').read_text().replace('__FIREBASE_CONFIG__', json.dumps(cfg['config'])).replace('__ADMIN__', json.dumps(cfg['admin'])).replace('__RECAPTCHA__', json.dumps(cfg.get('recaptcha','')))
    (out/'nube.js').write_text(ns)
    V='10.14.1'
    tags = ''.join(f'<script src="https://www.gstatic.com/firebasejs/{V}/firebase-{m}-compat.js"></script>\n' for m in ('app','auth','firestore')) + '<script src="nube.js"></script>\n'
    i = s.index('<script>')
    s = s[:i] + tags + s[i:]
else:
    (out/'nube.js').unlink(missing_ok=True)
_a, _b, _c = s.rpartition('</script>')   # solo en el script principal (el último), una vez
s = _a + """
window.APP_V='abonado-v292';
/* Actualizaciones: se busca versión nueva al abrir, al volver a la app, al recuperar la conexión y cada 20 minutos (ordenadores que no se cierran).
   Cuando la nueva está bajada entera, se recarga sola una vez. Con cambios sin guardar sale el aviso y entra en cuanto se guarden. */
if('serviceWorker' in navigator)window.addEventListener('load',()=>{const habia=!!navigator.serviceWorker.controller;let rec=false,esp=null;
  const num=k=>+((/^abonado-v([0-9]+)/.exec(k)||[])[1]||0),suf=k=>k.replace(/^abonado-v[0-9]+/,''),yo=window.APP_V;
  const libre=()=>{try{return!st.dirtyReg&&!st.dirtyCfg&&!/^(INPUT|TEXTAREA|SELECT)$/.test((document.activeElement||{}).tagName||'')}catch(e){return true}};
  const entra=()=>{if(rec)return;let sucio=false;try{sucio=st.dirtyReg||st.dirtyCfg}catch(e){}if(!sucio){rec=true;location.reload();return}
    try{actAviso(true)}catch(e){}if(!esp)esp=setInterval(()=>{if(libre()){rec=true;clearInterval(esp);location.reload()}},3000)};
  navigator.serviceWorker.addEventListener('controllerchange',async()=>{let nueva=habia;try{nueva=nueva||(await caches.keys()).some(k=>suf(k)===suf(yo)&&num(k)>num(yo))}catch(e){}if(nueva)entra()});
  navigator.serviceWorker.register('sw.js',{updateViaCache:'none'}).then(r=>{let ult=0,av=null;
    const mira=()=>{if(rec||document.hidden||Date.now()-ult<20000)return;ult=Date.now();r.update().catch(()=>{});
      clearTimeout(av);av=setTimeout(()=>{if(!rec&&typeof verServidor==='function')verServidor().then(v=>{if(v!==yo&&!rec)actAviso(true)}).catch(()=>{})},90000)};
    window.miraVersion=()=>{ult=0;mira()};mira();document.addEventListener('visibilitychange',mira);window.addEventListener('online',mira);setInterval(mira,20*60000)}).catch(()=>{})});
try{navigator.storage&&navigator.storage.persist&&navigator.storage.persist()}catch(e){}
</script>""" + _c
head = """<!doctype html>
<html lang="es"><head>
<meta name="robots" content="noindex,nofollow,noarchive,nosnippet,noimageindex">
<meta name="referrer" content="strict-origin">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="theme-color" content="#2f3739">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">
<meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-title" content="Abonado">
<meta name="application-name" content="Abonado-Fertirrigación">
<link rel="manifest" href="manifest.webmanifest">
<link rel="apple-touch-icon" href="apple-touch-icon.png">
<link rel="icon" type="image/png" href="icon-192.png">
<style>:root{padding-top:env(safe-area-inset-top,0px);padding-bottom:env(safe-area-inset-bottom,0px)}body{margin:0}img{max-width:100%}[hidden]{display:none!important}
/* iPhone con la app instalada: la app se dibuja también bajo la hora y la batería (pantalla de carga a pantalla completa); en el resto de la app esa franja va oscura para que se lea la hora */
body::before{content:"";position:fixed;left:0;right:0;top:0;height:env(safe-area-inset-top,0px);background:#2f3739;z-index:99980;pointer-events:none}</style>
</head><body>
"""
import base64
s = s.replace('__LOGO_FD_OSC__', 'data:image/svg+xml;base64,' + base64.b64encode(pathlib.Path('marca/logo-fd-oscuro.svg').read_bytes()).decode())
s = s.replace('__LOGO_FD__', 'data:image/svg+xml;base64,' + base64.b64encode(pathlib.Path('marca/logo-fd.svg').read_bytes()).decode())
# Pantalla de carga (v275): paisaje con invernaderos y el logo de FIELD & DATA en blanco mientras arranca la app.
# Dura al menos 3 s y se quita sola (fundido) cuando la app ha cargado los datos o enseña la pantalla de entrar; como mucho 15 s.
# En todas las versiones salvo las que lleven "sinCarga": true en su variante.
CARGA = not (VARI and VARI.get('sinCarga'))
if CARGA:
    _logo = pathlib.Path('marca/logo-fd-blanco-vertical.svg').read_text().replace('<svg ', '<svg aria-hidden="true" ', 1)
    head = head.replace('</head><body>\n', """<style>
#carga{position:fixed;inset:0;z-index:99990;background:#6f8598;overflow:hidden;transition:opacity .7s ease;cursor:progress}
#carga.fuera{opacity:0;pointer-events:none}
#carga .cg-i{position:absolute;inset:0;background:url(carga.jpg) center 60%/cover no-repeat;animation:cgZ 10s ease-out both}
#carga .cg-s{position:absolute;inset:0;background:linear-gradient(to bottom,rgba(16,26,36,.38),rgba(16,26,36,0) 52%,rgba(16,26,36,0) 80%,rgba(16,26,36,.30))}
#carga .cg-l{position:absolute;left:50%;top:calc(11% + env(safe-area-inset-top,0px));width:min(80vw,46vh,560px);transform:translateX(-50%);animation:cgL 1.1s .2s ease-out both;filter:drop-shadow(0 2px 12px rgba(0,0,0,.4))}
#carga .cg-l svg{display:block;width:100%;height:auto}
#carga .cg-b{position:absolute;left:50%;bottom:calc(8% + env(safe-area-inset-bottom,0px));width:min(46vw,220px);height:3px;transform:translateX(-50%);background:rgba(255,255,255,.28);border-radius:3px;overflow:hidden}
#carga .cg-b i{display:block;height:100%;width:40%;background:#a2db75;border-radius:3px;animation:cgB 1.4s ease-in-out infinite}
#carga .cg-f{display:none}
@media (min-aspect-ratio:3/4){#carga .cg-i{background-image:url(carga-pc.jpg);background-position:center 55%}#carga .cg-s{background:linear-gradient(to bottom,rgba(16,26,36,.62),rgba(16,26,36,.25) 45%,rgba(16,26,36,0) 65%,rgba(16,26,36,.28))}#carga .cg-l{top:7%;width:min(40vw,46vh,560px)}}
@keyframes cgZ{from{transform:scale(1.08)}to{transform:scale(1)}}
@keyframes cgL{from{opacity:0;transform:translate(-50%,16px)}to{opacity:1;transform:translate(-50%,0)}}
@keyframes cgB{from{transform:translateX(-100%)}to{transform:translateX(250%)}}
@media (prefers-reduced-motion:reduce){#carga .cg-i,#carga .cg-l{animation:none}#carga .cg-b i{animation-duration:3s}}
</style>
</head><body>
<div id="carga" role="status" aria-label="Cargando la app"><div class="cg-f"></div><div class="cg-i"></div><div class="cg-s"></div><div class="cg-l">""" + _logo + """</div><div class="cg-b"><i></i></div></div>
<script>(function(){var el=document.getElementById('carga'),t0=Date.now(),MIN=3000,MAX=15000,fin=false,iv;
function quita(){if(fin)return;fin=true;clearInterval(iv);el.classList.add('fuera');setTimeout(function(){if(el.parentNode)el.parentNode.removeChild(el)},800)}
window.cargaCierra=quita;
var prueba=false;try{prueba=!!localStorage.getItem('abono.cargaPrueba')}catch(e){}
if((navigator.webdriver&&!prueba)||/[?&]diag\\b/.test(location.search)){el.parentNode.removeChild(el);fin=true;return}
/* lista: se ve la pantalla de entrar, o la app está lista y ha bajado los datos del riego (o no los usa); si tarda, 6 s después de estar lista */
function lista(){try{var lg=document.getElementById('nb_em');if(lg&&lg.offsetParent!==null)return true;
  if(typeof st!=='undefined'&&st&&st.ready){if(!st.cargaT)st.cargaT=Date.now();return st.hist!==null||(typeof veRiego==='function'&&!veRiego())||Date.now()-st.cargaT>6000}}catch(e){}return false}
iv=setInterval(function(){var t=Date.now()-t0;if(t>=MAX||(t>=MIN&&lista()))quita()},200)})();</script>
""", 1)
lite_tag = (('<script>window.APP_LITE=' + json.dumps(VARI['lite'], ensure_ascii=False) + ';</script>\n') if VARI and VARI.get('lite') else '') + ('<script>window.APP_DEMO=true;</script>\n' if DEMO else '')
if VARI:
    head = head.replace('Abonado-Fertirrigación', VARI['nombre']).replace('content="Abonado"', 'content="' + VARI['nombre'] + '"')
    s = rep(s, "window.APP_V='abonado-v292';", "window.APP_V='abonado-v292-" + VAR + "';")
if DEMO:
    import re as _re
    for _a, _b in (('Agrícola Paloma','Finca Valdeluz'),('Pinta Santos','Finca Valdeluz'),('Las Palacias','Finca Valdeluz'),('Gasolinera','Cabezal 1'),('Paloma','Valdeluz'),('la calculadora de Juanjo','la calculadora de riego'),('foto de Juanjo','foto de un regador')):
        s = s.replace(_a, _b)
    s = _re.sub(r"[\w.+-]+@gmail\.com", 'info@fieldanddata.com', s)   # ningún correo personal en la demo
    s = _re.sub(r"(?<![\w])(?<!n:')Franco(?![-\w])", 'Cabezal 2', s)
    s = s.replace('viene de Planos;', 'viene del cabezal;').replace('Control de riegos Planos', 'Control de riegos Cabezal 3').replace('/ Planos /', '/ Cabezal 3 /')
    s = _re.sub(r"(?<=[ '\"(])Planos(?= y|'|\"| ·|,|\))", 'Cabezal 3', s)
(out/'index.html').write_text(head + lite_tag + s + "\n</body></html>\n")
(out/'manifest.webmanifest').write_text(json.dumps({
 "name":(VARI["nombre"] if VARI else "Abonado-Fertirrigación"),"short_name":(VARI.get("corto",VARI["nombre"][:12]) if VARI else "Abonado"),"lang":"es","start_url":"./","scope":"./","display":"standalone",
 "background_color":"#2f3739","theme_color":"#2f3739",
 "icons":[{"src":"icon-192.png","sizes":"192x192","type":"image/png","purpose":"any maskable"},
          {"src":"icon-512.png","sizes":"512x512","type":"image/png","purpose":"any maskable"}]},ensure_ascii=False,indent=1))
(out/'sw.js').write_text("""const C='abonado-v292';
const FILES=['./','./index.html','./manifest.webmanifest','./icon-192.png','./icon-512.png','./apple-touch-icon.png','./badge-96.png','./pdf-lib.min.js','./parte-tpl.js','./parte-tpl-p.js'"""+(",'./nube.js'" if nube else '')+(",'./carga.jpg','./carga-pc.jpg'" if CARGA else '')+"""];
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
  e.waitUntil(self.registration.showNotification(d.t||'Abonado-Fertirrigación',{body:d.b||'',icon:'icon-192.png',badge:'badge-96.png',tag:d.tag||undefined,renotify:!!d.tag,vibrate:[120,60,120],data:{tab:d.tab||''}}))});
self.addEventListener('notificationclick',e=>{e.notification.close();const tab=(e.notification.data||{}).tab||'';
  e.waitUntil(self.clients.matchAll({type:'window',includeUncontrolled:true}).then(cs=>{for(const c of cs){if(c.url.startsWith(self.registration.scope)&&'focus' in c){c.postMessage({abrir:tab});return c.focus()}}
    return self.clients.openWindow('./'+(tab?'#ir='+tab:''))}))});
""")
if VARI:
    _sw = out/'sw.js'; _sw.write_text(_sw.read_text().replace("const C='abonado-v292'", "const C='abonado-v292-" + VAR + "'").replace('Abonado-Fertirrigación', VARI['nombre']))
# Página de rescate: borra el service worker y lo guardado de la página (no los datos de la app) y vuelve a abrir la app limpia.
if not DEMO:
    (out/'arreglar').mkdir(exist_ok=True)
    (out/'arreglar'/'index.html').write_text('''<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex"><title>Reparar la app</title>
<style>body{margin:0;font:17px/1.5 system-ui,sans-serif;background:#2f3739;color:#fff;display:flex;min-height:100vh;align-items:center;justify-content:center;text-align:center;padding:24px;box-sizing:border-box}a{color:#a2db75;font-weight:700}</style></head>
<body><div><p id="m">Reparando la app…</p><p><a href="../">Abrir la app</a> · <a href="../riego/">Abrir la app de riego</a></p></div>
<script>(async()=>{try{if('serviceWorker' in navigator){for(const r of await navigator.serviceWorker.getRegistrations())await r.unregister()}if(self.caches){for(const k of await caches.keys())await caches.delete(k)}document.getElementById('m').textContent='Listo. Tus datos no se han tocado. Abre la app:'}catch(e){document.getElementById('m').textContent='No se ha podido reparar: '+e}})()</script></body></html>''')
if VARI and not DEMO:
    _p=out/'arreglar'/'index.html'; _p.write_text(_p.read_text().replace(' · <a href="../riego/">Abrir la app de riego</a>',''))
if not VARI:
    _r=(out/'arreglar'/'index.html').read_text().replace('href="../"','href="./"').replace('href="../riego/"','href="./riego/"')
    (out/'reparar.html').write_text(_r)
(out/'_headers').write_text("/sw.js\n  Cache-Control: no-cache\n/index.html\n  Cache-Control: no-cache\n")
import shutil
shutil.copy('libs/pdf-lib.min.js', out/'pdf-lib.min.js')
if CARGA: shutil.copy('marca/carga.jpg', out/'carga.jpg'); shutil.copy('marca/carga-pc.jpg', out/'carga-pc.jpg')
else: (out/'carga.jpg').unlink(missing_ok=True); (out/'carga-pc.jpg').unlink(missing_ok=True)
shutil.copy('libs/qrcode.js', out/'qrcode.js')   # qrcode-generator (MIT): etiquetas QR de Mis aparatos y de las trampas
shutil.copy('libs/jsqr.js', out/'jsqr.js')       # jsQR 1.4.0 (Apache-2.0, ver libs/jsqr.LICENSE): leer el QR de las trampas en iPhone
if not VARI:
    shutil.copy('libs/leaflet.js', out/'leaflet.js'); shutil.copy('libs/leaflet.css', out/'leaflet.css')   # Leaflet 1.9.4 (BSD-2, ver libs/leaflet.LICENSE): mapa de satélite a pantalla completa
    shutil.copy('libs/esptool.js', out/'esptool.js')   # esptool-js 0.7.0 de Espressif (Apache-2.0, ver libs/esptool.LICENSE): instalar el firmware por USB
    import subprocess
    subprocess.run(['node', 'firmware/genera.cjs'], check=True)   # firmware/src: el código de cada nodo para compilar en GitHub
(out/'robots.txt').write_text('User-agent: *\nDisallow: /\n')
_pg = '-gen' if (VARI and VARI.get('parteGen')) else ''   # demos y clientes externos: hoja del parte con el formato FIELD & DATA, sin datos ni logo de ninguna empresa
shutil.copy(f'plantilla{_pg}/parte-tpl.js', out/'parte-tpl.js')
shutil.copy(f'plantilla2{_pg}/parte-tpl-p.js', out/'parte-tpl-p.js')
import zipfile
if not VARI:
    with zipfile.ZipFile(out/'lector-clima.zip','w',zipfile.ZIP_DEFLATED) as z:   # Lector del clima (extensión de Edge para el PC del controlador)
        for f in sorted(pathlib.Path('lector-clima').iterdir()): z.write(f, 'lector-clima/'+f.name)
    # Lector de la Gasolinera para Chrome: la misma extensión con «Gasolinera» por defecto y su propio nombre, para que no se mezcle con la de Edge (que lee Franco)
    LEEME_CHROME = """AGRO FLY · LECTOR DE LA GASOLINERA PARA CHROME
    Es la misma extensión que usas en Edge para Franco, pero preparada para leer la Gasolinera en Chrome: al añadir la página del uCrop ya sale «Gasolinera».
    Chrome y Edge no comparten nada, así que el uCrop de la Gasolinera en Chrome no se pisa con el de Franco en Edge.

    INSTALAR (una vez, en el ordenador donde se ve el uCrop de la Gasolinera, con Google Chrome)
     1. Descomprime esta carpeta en un sitio fijo, por ejemplo Documentos\\lector-gasolinera-chrome (no la borres luego).
     2. En Chrome, escribe en la barra:  chrome://extensions
     3. Activa «Modo de desarrollador» (arriba a la derecha).
     4. Pulsa «Cargar descomprimida» y elige la carpeta lector-gasolinera-chrome.
     5. Pulsa el icono del puzle (arriba a la derecha) y la chincheta junto a «Agro FLY · Lector Gasolinera» para tenerlo a mano.

    CONFIGURAR
     1. En Chrome, entra en app.ucrop.net con tu usuario y abre la página de riego de la GASOLINERA (Fincas › la finca › riego).
        Despliega «Estado del cabezal» («Ver más») para que se vean los cuadros de Drenaje 1 y Drenaje 2.
     2. Pulsa el icono del lector → «Añadir la pestaña de delante». Debe salir lo leído (2 drenajes) y el cabezal ya marcado como Gasolinera.
     3. Rellena la dirección del puente y la clave: son LAS MISMAS que en el lector de Edge (abre el de Edge y cópialas). Pon «cada 15 min» como allí → «Guardar».
     4. Pulsa «Leer y mandar ya». Debe decir «Enviado: 2 drenajes». En la app, Riego › Ajuste del riego › Gasolinera debe salir «Última lectura del uCrop a las…».
        El Drenaje 1 del uCrop es el primer sector de la Gasolinera (plano 3) y el Drenaje 2 el segundo (plano 4).

    PARA QUE NO PARE
     · El ordenador encendido y sin suspender (Configuración → Sistema → Energía → Suspender: Nunca).
     · Chrome abierto (puede estar minimizado) con la pestaña del uCrop fijada. Para usar el uCrop tú, ábrelo en otra pestaña.
     · Chrome «duerme» las pestañas que no usas y entonces el lector no lee: ve a chrome://settings/performance, desactiva «Ahorro de memoria»
       o, en «Mantener estos sitios siempre activos», añade app.ucrop.net.
     · Al abrir Chrome puede avisar de «Desactivar las extensiones del modo de desarrollador»: ciérralo sin desactivarla.
     · No dejes abierto el uCrop de la Gasolinera en la misma sesión de Chrome en la que mires otras fincas del uCrop.

    Lo que sigue es el LEEME de la extensión (instrucciones generales; donde habla de Edge, aquí es Chrome).
    """
    with zipfile.ZipFile(out/'lector-gasolinera-chrome.zip','w',zipfile.ZIP_DEFLATED) as z:
        for f in sorted(pathlib.Path('lector-clima').iterdir()):
            d = f.read_bytes()
            if f.name == 'popup.js':
                n = d.replace(b"r.tipo === 'riego' ? 'fra' : 'gas'", b"'gas'"); assert n != d; d = n
            if f.name == 'manifest.json':
                n = d.replace('"Agro FLY · Lector del clima y del riego"'.encode(), '"Agro FLY · Lector Gasolinera (Chrome)"'.encode()); assert n != d; d = n
            if f.name == 'LEEME.txt': d = LEEME_CHROME.encode() + b'\n\n' + d
            z.writestr('lector-gasolinera-chrome/'+f.name, d)
    shutil.copy('taller/taller.js', out/'taller.js')          # Taller de sensores (solo el administrador; se carga al abrirlo)
    shutil.copy('taller/catalogo.js', out/'catalogo.js')    # Catálogo de tecnología agrícola (solo el administrador; se carga al abrirlo)
    # Guías de montaje del catálogo (solo el administrador; se carga al abrir una ficha): el visor y las guías van en un solo archivo
    (out/'montaje.js').write_text(''.join(pathlib.Path('taller/'+f).read_text() for f in ('montaje.js','guias-taller.js','guias-casa.js','guias-compra.js','guias-img.js') if pathlib.Path('taller/'+f).exists()))
    shutil.copy('libs/manifold.js', out/'manifold.js')        # Manifold (Apache-2.0): genera las cajas 3D
    shutil.copy('libs/manifold.wasm', out/'manifold.wasm')
    shutil.copytree('planos-riego', out/'planos-riego', dirs_exist_ok=True)   # planos de riego de Pinta Santos (Mapa de la finca › Planos de riego)
    shutil.copy('robolab/robolab.html', out/'robolab.html')            # RoboLab XXI (Taller): laboratorio de electrónica en 3D
    shutil.copytree('libs/three', out/'three', dirs_exist_ok=True)     # three.js 0.160 (MIT, ver three/LICENSE-three.txt) para RoboLab
if not DEMO: shutil.copytree('fincas', out/'fincas', dirs_exist_ok=True)
else: shutil.rmtree(out/'fincas', ignore_errors=True)
print('ok')
for f in ('icon-192.png', 'icon-512.png', 'apple-touch-icon.png', 'badge-96.png'):
    if pathlib.Path('iconos-app/' + f).exists(): shutil.copy('iconos-app/' + f, out / f)
