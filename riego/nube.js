/* Abonado Pinta Santos · acceso por usuario y datos compartidos (Firebase) */
(function(){
const CFG={"apiKey": "AIzaSyCv50WiLmJT1azfWpLv6hMtNQ5WQv-ZgIQ", "authDomain": "fertirrigacion-cabezales.firebaseapp.com", "projectId": "fertirrigacion-cabezales", "storageBucket": "fertirrigacion-cabezales.firebasestorage.app", "messagingSenderId": "1060076970871", "appId": "1:1060076970871:web:37b517002d9d51bd17f772"};
const ADMIN="juanjo.serrano3@gmail.com".toLowerCase();
if(!CFG)return;
const P='abonado_';
const $n=s=>document.querySelector(s);
const escN=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const aviso=t=>{try{toast(t)}catch(e){}};
const N=window.NUBE={user:null,acc:null,db:null,conf:null,busy:false};

/* ---------- Pantalla de acceso ---------- */
const CSS=`.nb{position:fixed;inset:0;z-index:40;background:var(--bg);overflow:auto;display:flex;align-items:center;justify-content:center;padding:calc(24px + env(safe-area-inset-top,0px)) 16px calc(24px + env(safe-area-inset-bottom,0px))}
.nb .card{width:100%;max-width:400px;display:grid;gap:14px;padding:24px}
.nb .ic{width:64px;height:64px;border-radius:16px;display:block;margin:0 auto}
.nb h2{text-align:center;font-size:30px}
.nb .sub{text-align:center}
.nb .inp input{width:100%;text-align:left;font-size:16px;text-transform:none}
.nb .btn{justify-content:center}
.nb .err{background:var(--bad-bg);color:var(--bad);border-radius:8px;padding:8px 10px;font-size:14px}
.nb .ok{background:var(--ok-bg);color:var(--ok);border-radius:8px;padding:8px 10px;font-size:14px}
.nb .lnk{background:none;border:0;color:var(--muted);text-decoration:underline;cursor:pointer;font:inherit;font-size:13px;justify-self:center}
.nu{display:grid;gap:0}
.nu .r{display:grid;grid-template-columns:1fr auto;gap:8px 12px;align-items:center;padding:10px 0;border-top:1px solid var(--line)}
.nu .r:first-child{border-top:0}
.nu .r small{display:block;color:var(--muted);font-size:12px;text-transform:none}
.nu .r .row{justify-content:flex-end;flex-wrap:wrap}
.nzf{display:inline-flex;gap:6px;flex-wrap:wrap;align-items:center}.nzf>small:first-child{font-weight:700;color:var(--ink);text-transform:uppercase}.nzon{row-gap:8px}
.nfin{display:flex;gap:6px;flex-wrap:wrap;align-items:center;width:100%;justify-content:flex-end;font-size:12px;color:var(--muted)}
.chip.sm{padding:3px 10px;font-size:12px}
@media (max-width:560px){.nfin{justify-content:flex-start}}
.nform{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:10px}
.nform .inp input{width:100%;text-align:left;font-size:16px}
.nform input[type=email],.nform input[type=password]{text-transform:none}
@media (max-width:560px){.nu .r{grid-template-columns:1fr}.nu .r .row{justify-content:flex-start}}`;
function estilos(){if($n('#nbcss'))return;const s=document.createElement('style');s.id='nbcss';s.textContent=CSS;document.head.appendChild(s)}
function capa(html){estilos();let d=$n('#nb');if(!d){d=document.createElement('div');d.id='nb';d.className='nb';document.body.appendChild(d)}d.innerHTML=`<div class="card">${html}</div>`;document.documentElement.style.overflow='hidden';return d}
function quitarCapa(){const d=$n('#nb');if(d)d.remove()}
const CAB=`<img class="ic" src="icon-192.png" alt=""><div><h2>Acceso</h2><div class="sub">Fertirrigación · cabezales de riego</div></div>`;
const MSG={'auth/invalid-credential':'Email o contraseña incorrectos','auth/wrong-password':'Email o contraseña incorrectos','auth/user-not-found':'Email o contraseña incorrectos','auth/invalid-login-credentials':'Email o contraseña incorrectos',
  'auth/invalid-email':'Ese email no es válido','auth/too-many-requests':'Demasiados intentos. Espera unos minutos','auth/network-request-failed':'Sin conexión. Comprueba la cobertura',
  'auth/user-disabled':'Esta cuenta está desactivada','auth/missing-password':'Escribe la contraseña','auth/weak-password':'La contraseña debe tener al menos 6 caracteres','auth/email-already-in-use':'Ese email ya tiene cuenta'};
const errTxt=e=>MSG[e&&e.code]||(e&&e.code==='permission-denied'?'Sin permiso':'No se pudo completar ('+((e&&e.code)||'error')+')');

function mostrarLogin(msg,ok){const d=capa(`${CAB}
  ${msg?`<div class="${ok?'ok':'err'}">${escN(msg)}</div>`:''}
  <form id="nbf" class="nbf" style="display:grid;gap:12px" novalidate>
  <div class="field"><label for="nb_em">Email</label><div class="inp"><input id="nb_em" type="email" autocomplete="username" inputmode="email" autocapitalize="off" spellcheck="false" value="${escN(N.ultEmail||'')}"></div></div>
  <div class="field"><label for="nb_pw">Contraseña</label><div class="inp"><input id="nb_pw" type="password" autocomplete="current-password"></div></div>
  <button class="btn pri" type="submit" id="nb_go">Entrar</button></form>
  <button class="lnk" type="button" id="nb_olv">He olvidado mi contraseña</button>`);
  const em=$n('#nb_em'),pw=$n('#nb_pw');(em.value?pw:em).focus();
  $n('#nbf').onsubmit=async e=>{e.preventDefault();const b=$n('#nb_go');N.ultEmail=em.value.trim();if(!N.ultEmail||!pw.value){mostrarLogin('Escribe tu email y tu contraseña');return}
    b.disabled=true;b.textContent='Entrando…';try{await N.auth.signInWithEmailAndPassword(N.ultEmail,pw.value)}catch(err){mostrarLogin(errTxt(err))}};
  $n('#nb_olv').onclick=async()=>{const e=em.value.trim();if(!e){mostrarLogin('Escribe tu email y vuelve a pulsar «He olvidado mi contraseña»');return}N.ultEmail=e;
    try{await N.auth.sendPasswordResetEmail(e);mostrarLogin('Si ese email tiene cuenta, te llegará un correo para poner una contraseña nueva. Mira también en spam.',true)}catch(err){mostrarLogin(errTxt(err))}}}
function mostrarSinAcceso(email){capa(`${CAB}<div class="err">La cuenta ${escN(email)} no tiene acceso a esta app. Pide al administrador que te dé de alta.</div><button class="btn" id="nb_out">Entrar con otra cuenta</button>`);
  $n('#nb_out').onclick=()=>N.auth.signOut()}
function mostrarSinSdk(){capa(`${CAB}<div class="err">No se pudo cargar el acceso. Comprueba la cobertura y vuelve a intentarlo.</div><button class="btn pri" id="nb_re">Reintentar</button>`);$n('#nb_re').onclick=()=>location.reload()}

if(!window.firebase||!firebase.initializeApp){N.ready=()=>new Promise(()=>mostrarSinSdk());return}

/* ---------- Firebase ---------- */
let fs;
try{firebase.initializeApp(CFG);N.auth=firebase.auth();N.auth.languageCode='es';fs=firebase.firestore();fs.settings({ignoreUndefinedProperties:true});fs.enablePersistence({synchronizeTabs:true}).then(()=>{N.persist=true}).catch(()=>{N.persist=false})}
catch(e){console.error(e);N.ready=()=>new Promise(()=>mostrarSinSdk());return}

/* ---------- Sin conexión ----------
   Escrituras: sin cobertura Firestore las guarda en el dispositivo y las sube al volver; no esperamos más de 1,5 s.
   Se cuentan las que están pendientes de subir para avisar («3 cambios por subir») y decir cuándo ha subido todo; si se cierra la app
   con cambios pendientes, al volver a abrirla se espera a que Firestore los suba (waitForPendingWrites) y se avisa. */
N.red={pend:0,lento:false,previos:false};
const LSP='abono.pendientes';
function redAviso(){try{window.dispatchEvent(new CustomEvent('nube-red',{detail:{...N.red,online:navigator.onLine}}))}catch(e){}}
function marcaPend(){try{if(N.red.pend>0||N.red.previos)localStorage.setItem(LSP,'1');else localStorage.removeItem(LSP)}catch(e){}}
function espera(p){N.red.pend++;marcaPend();redAviso();
  p.then(()=>{},e=>{console.error(e);aviso(e&&e.code==='permission-denied'?'Sin permiso para guardar: vuelve a entrar':'No se pudo guardar en la nube')}).finally(()=>{N.red.pend=Math.max(0,N.red.pend-1);marcaPend();redAviso()});
  return Promise.race([p,new Promise(r=>setTimeout(r,1500))])}
/* Lecturas: sin red, directamente de lo guardado en el móvil; con cobertura mala, si el servidor no contesta en 4 s se usa lo guardado
   (antes cada lectura podía quedarse 10 s esperando con una rayita de cobertura) */
const LENTO_MS=4000;
function leer(r,o){if(o)return r.get(o);const cache=()=>r.get({source:'cache'});
  if(!navigator.onLine)return cache().catch(()=>r.get());
  const srv=r.get();return new Promise((res,rej)=>{let hecho=false;const fin=(f,v)=>{if(!hecho){hecho=true;f(v)}};
    const t=setTimeout(()=>{cache().then(sn=>{if(!hecho){N.red.lento=true;redAviso()}fin(res,sn)},()=>{})},LENTO_MS);
    srv.then(sn=>{clearTimeout(t);if(N.red.lento){N.red.lento=false;redAviso()}fin(res,sn)},e=>{clearTimeout(t);if(e&&e.code==='permission-denied')return fin(rej,e);cache().then(sn=>fin(res,sn),()=>fin(rej,e))})})}
window.addEventListener('online',()=>{redAviso();if(N.red.previos)subirPrevios()});window.addEventListener('offline',()=>{redAviso()});
function subirPrevios(){if(!fs||!fs.waitForPendingWrites)return;fs.waitForPendingWrites().then(()=>{if(N.red.previos){N.red.previos=false;marcaPend();redAviso();if(!N.red.pend)aviso('Cambios guardados sin conexión: ya están en la nube')}}).catch(()=>{})}
N.estadoRed=()=>({...N.red,online:navigator.onLine});
const D=ref=>({get:o=>leer(ref,o),set:d=>espera(ref.set(d)),merge:d=>espera(ref.set(d,{merge:true})),update:d=>espera(ref.update(d)),delete:()=>espera(ref.delete())});
const Q=q=>({orderBy:(f,o)=>Q(q.orderBy(f,o)),limit:n=>Q(q.limit(n)),where:(f,op,v)=>Q(q.where(f,op,v)),get:o=>leer(q,o)});
const C=n=>{const c=fs.collection(P+n);return{...Q(c),doc:id=>D(c.doc(id)),add:async d=>{const r=c.doc();await espera(r.set(d));return{id:r.id}}}};
const DB={doc:p=>{const i=p.indexOf('/');return D(fs.collection(P+p.slice(0,i)).doc(p.slice(i+1)))},collection:C};

/* ---------- Adjuntos troceados en Firestore (sin necesidad de Storage) ---------- */
const TROZO=600*1024;
function b64(u8){let s='';for(let i=0;i<u8.length;i+=0x8000)s+=String.fromCharCode.apply(null,u8.subarray(i,i+0x8000));return btoa(s)}
function deB64(s){const b=atob(s),u=new Uint8Array(b.length);for(let i=0;i<b.length;i++)u[i]=b.charCodeAt(i);return u}
const AD=()=>fs.collection(P+'adjuntos');
N.putBlob=async(id,blob,type)=>{const u8=new Uint8Array(await blob.arrayBuffer()),n=Math.max(1,Math.ceil(u8.length/TROZO));const ps=[];
  for(let i=0;i<n;i++)ps.push(AD().doc(id+'_'+i).set({n,t:type||blob.type||'',i,d:b64(u8.subarray(i*TROZO,(i+1)*TROZO))}));await espera(Promise.all(ps))};
N.getBlob=async id=>{const s0=await AD().doc(id+'_0').get();if(!s0.exists)return null;const a=s0.data(),parts=[deB64(a.d)];
  for(let i=1;i<a.n;i++){const s=await AD().doc(id+'_'+i).get();if(!s.exists)return null;parts.push(deB64(s.data().d))}return new Blob(parts,{type:a.t})};
N.delBlob=async id=>{let n=1;try{const s0=await AD().doc(id+'_0').get();if(s0.exists)n=s0.data().n||1}catch(e){}const ps=[];for(let i=0;i<n;i++)ps.push(AD().doc(id+'_'+i).delete());await espera(Promise.all(ps))};

/* ---------- Usuarios autorizados ---------- */
const ACC=()=>fs.collection(P+'acceso').doc('usuarios');
/* Zonas que ve cada persona: los cabezales de cada finca que tiene, solo si la finca tiene más de uno */
const cabN=id=>((st.cfg.cabezales||[]).find(c=>c.id===id)||{}).nombre||id;
function zonasHTML(e,i){const fs=(st.cfg.fincas||[]).filter(f=>(f.cabezales||[]).length>1&&(!Array.isArray(i.fincas)||i.fincas.includes(f.id))),z=Array.isArray(i.cabs)?i.cabs:[];if(!fs.length)return '';
  return `<div class="nfin nzon"><span>Zonas que ve:</span>${fs.map(f=>{const sel=f.cabezales.filter(x=>z.includes(x)),todas=!sel.length;
    return `<span class="nzf"><small>${escN(f.nombre)}</small>${f.cabezales.map(c=>`<button class="chip sm" data-nube="zon" data-em="${escN(e)}" data-f="${escN(f.id)}" data-c="${escN(c)}" aria-pressed="${todas||sel.includes(c)}">${escN(cabN(c))}</button>`).join('')}${todas?'<small>(todas)</small>':''}</span>`}).join('')}</div>`}
async function leerAcceso(server){if(server&&!navigator.onLine)return undefined;try{const s=await ACC().get(server?{source:'server'}:(navigator.onLine?undefined:{source:'cache'}));return s.exists?s.data():null}catch(e){if(e&&e.code==='permission-denied')return false;return undefined}}
function nombreLocal(){try{return (localStorage.getItem('abono.autor')||'').trim()}catch(e){return ''}}

N.ready=()=>new Promise(res=>{let listo=false;
  N.auth.onAuthStateChanged(async u=>{
    if(listo){location.reload();return}
    if(!u){mostrarLogin();return}
    const email=(u.email||'').toLowerCase(),admin=email===ADMIN;
    capa(`${CAB}<div class="sub">Comprobando acceso…</div>`);
    let sinRed=!navigator.onLine;let acc=await Promise.race([leerAcceso(),new Promise(r=>setTimeout(()=>{sinRed=true;r(undefined)},navigator.onLine?6000:1500))]);   // si la nube no contesta, se entra con lo guardado en el dispositivo
    const kAcc='abono.perm.'+email;if(acc&&acc.info&&acc.info[email]){try{localStorage.setItem(kAcc,JSON.stringify(acc.info[email]))}catch(e){}}
    else if(acc===undefined){try{const g=JSON.parse(localStorage.getItem(kAcc));if(g)acc={emails:[email],info:{[email]:g},soloLocal:true}}catch(e){}}
    if(admin&&(acc===null||(acc&&!(acc.emails||[]).includes(ADMIN)))){acc=acc||{emails:[],info:{}};acc.emails=[...new Set([...(acc.emails||[]),ADMIN])];acc.info={...(acc.info||{}),[ADMIN]:{nombre:nombreLocal()||'Juanjo',alta:new Date().toISOString(),admin:true}};await espera(ACC().set(acc))}
    const ok=admin||acc===undefined||(acc&&(acc.emails||[]).includes(email));
    if(!ok){mostrarSinAcceso(email);return}
    const inf=(acc&&acc.info&&acc.info[email])||{};let cache='';try{cache=localStorage.getItem('abono.nombre.'+email)||''}catch(e){}
    N.user={email,admin,nombre:inf.nombre||cache||email.split('@')[0],fincas:Array.isArray(inf.fincas)?inf.fincas:null,encargado:!!inf.encargado,areas:Array.isArray(inf.areas)?inf.areas:null,cabs:Array.isArray(inf.cabs)?inf.cabs:null};try{if(inf.nombre)localStorage.setItem('abono.nombre.'+email,inf.nombre)}catch(e){}N.acc=acc&&!acc.soloLocal?acc:null;N.db=DB;listo=true;
    quitarCapa();res();try{N.red.previos=localStorage.getItem(LSP)==='1'}catch(e){}redAviso();if(N.red.previos&&navigator.onLine)subirPrevios();if(sinRed)setTimeout(()=>aviso('Sin conexión con la nube: trabajas con lo guardado en este dispositivo'),600);if(admin)cargarAcc();else if(sinRed)reintentarAcceso()})});

N.salir=()=>N.auth.signOut();

const conRed=()=>{if(!navigator.onLine)throw{msg:'Necesitas conexión para cambiar los permisos'}};
async function guardarAcc(acc){await ACC().set(acc);N.acc=acc}
async function cargarAcc(){const a=await leerAcceso(true);if(a)N.acc=a;try{renderMain()}catch(e){}}

N.alta=async(nombre,email,pass)=>{email=(email||'').trim().toLowerCase();nombre=(nombre||'').trim();
  if(!nombre)throw{msg:'Escribe el nombre'};if(!/^\S+@\S+\.\S+$/.test(email))throw{msg:'Ese email no es válido'};if((pass||'').length<6)throw{msg:'La contraseña debe tener al menos 6 caracteres'};
  if(!navigator.onLine)throw{msg:'Necesitas conexión para dar de alta'};
  const sec=firebase.apps.find(a=>a.name==='alta')||firebase.initializeApp(CFG,'alta');const a2=sec.auth();let existia=false;
  try{await a2.setPersistence(firebase.auth.Auth.Persistence.NONE);await a2.createUserWithEmailAndPassword(email,pass)}
  catch(e){if(e&&e.code==='auth/email-already-in-use')existia=true;else throw e}finally{try{await a2.signOut()}catch(e){}}
  const acc=(await leerAcceso(true))||{emails:[],info:{}};acc.emails=[...new Set([...(acc.emails||[]),email])];acc.info={...(acc.info||{}),[email]:{nombre,alta:new Date().toISOString()}};
  await guardarAcc(acc);return existia};
N.baja=async email=>{conRed();if(email===ADMIN)return;const acc=(await leerAcceso(true))||N.acc||{emails:[],info:{}};acc.emails=(acc.emails||[]).filter(e=>e!==email);const info={...(acc.info||{})};delete info[email];acc.info=info;await guardarAcc(acc)};
N.setFincas=async(email,lista)=>{conRed();const acc=(await leerAcceso(true))||N.acc;if(!acc||!acc.info||!acc.info[email])return;const inf={...acc.info[email]};if(lista)inf.fincas=lista;else delete inf.fincas;acc.info={...acc.info,[email]:inf};await guardarAcc(acc)};
N.setOficio=async(email,of)=>{conRed();const acc=(await leerAcceso(true))||N.acc;if(!acc||!acc.info||!acc.info[email])return;const inf={...acc.info[email]};if(of)inf.oficio=of;else delete inf.oficio;acc.info={...acc.info,[email]:inf};await guardarAcc(acc)};
N.setCabs=async(email,lista)=>{conRed();const acc=(await leerAcceso(true))||N.acc;if(!acc||!acc.info||!acc.info[email])return;const inf={...acc.info[email]};if(lista&&lista.length)inf.cabs=lista;else delete inf.cabs;acc.info={...acc.info,[email]:inf};await guardarAcc(acc)};
N.setAreas=async(email,lista)=>{conRed();const acc=(await leerAcceso(true))||N.acc;if(!acc||!acc.info||!acc.info[email])return;const inf={...acc.info[email]};inf.areas=lista;acc.info={...acc.info,[email]:inf};await guardarAcc(acc)};
N.setEncargado=async(email,si)=>{conRed();const acc=(await leerAcceso(true))||N.acc;if(!acc||!acc.info||!acc.info[email])return;const inf={...acc.info[email]};if(si)inf.encargado=true;else delete inf.encargado;acc.info={...acc.info,[email]:inf};await guardarAcc(acc)};
N.renombrar=async(email,nombre)=>{conRed();nombre=(nombre||'').trim();if(!nombre)throw{msg:'Escribe el nombre'};const acc=(await leerAcceso(true))||N.acc;if(!acc||!acc.info||!acc.info[email])return;acc.info={...acc.info,[email]:{...acc.info[email],nombre}};await guardarAcc(acc);if(email===N.user.email){N.user.nombre=nombre;try{st.autor=nombre}catch(e){}}};

/* ---------- Subir lo guardado en este dispositivo ---------- */
const COLS=[['msgs','mensajes'],['llenados','llenados'],['almacen','almacen'],['diagnosticos','diagnosticos'],['tareas','tareas'],['material','material'],['partes','partes'],['crecimiento','crecimiento'],['collas','collas'],['jornadas','jornadas'],['cincid','cincid'],['ctareas','ctareas'],['cuaderno','cuaderno']];
const lsJ=k=>{try{return JSON.parse(localStorage.getItem(k))}catch(e){return null}};
function datosLocales(){const r=lsJ('abono.regs')||[],c=COLS.map(x=>x[0]).reduce((s,k)=>s+((lsJ('abono.'+k)||[]).length),0);return{dias:r.length,otros:c,config:!!lsJ('abono.config'),cambios:(lsJ('abono.cambios')||[]).length}}
async function subirAdj(list){const out=[];for(const a of list||[]){if(a.local||a.fb){let b=null;try{b=await Adj.idbGet(a.id)}catch(e){}if(b){await N.putBlob(a.id,b,a.type);const x={...a,fb:true};delete x.local;out.push(x);continue}}out.push(a)}return out}
N.subirLocal=async(silencio)=>{if(!navigator.onLine)throw{msg:'Necesitas conexión para subir los datos'};
  const ops=[];const cfg=lsJ('abono.config');if(cfg)ops.push(()=>fs.collection(P+'config').doc('finca').set(cfg));
  for(const f of lsJ('abono.regs')||[]){const r=lsJ('abono.reg.'+f);if(r)ops.push(()=>fs.collection(P+'registros').doc(f).set(r))}
  (lsJ('abono.cambios')||[]).forEach((c,i)=>{const id='c'+String(c.ts||i).replace(/[^0-9A-Za-z]/g,'');ops.push(()=>fs.collection(P+'cambios').doc(id).set(c))});
  for(const[k,col]of COLS)
    for(const m of lsJ('abono.'+k)||[]){if(!m)continue;const id=m.id||(col[0]+Date.now().toString(36)+Math.random().toString(36).slice(2,6));ops.push(async()=>{const d={...m};delete d.id;for(const f of ['adjuntos','adjHecha','fotos'])if(d[f])d[f]=await subirAdj(d[f]);if(!d.ts)d.ts=new Date().toISOString();d.mod=new Date().toISOString();return fs.collection(P+col).doc(id).set(d)})}
  let hechos=0;for(let i=0;i<ops.length;i+=20){await Promise.all(ops.slice(i,i+20).map(f=>f()));hechos=Math.min(ops.length,i+20);if(!silencio)aviso('Subiendo… '+hechos+' de '+ops.length)}
  try{localStorage.setItem('abono.subido',new Date().toISOString())}catch(e){}return ops.length};

/* ---------- Copia de seguridad desde la nube ---------- */
N.exportAll=async()=>{const ls={},adj={};const all=async c=>{try{return (await fs.collection(P+c).get({source:'server'})).docs.map(d=>({...d.data(),id:d.id})).filter(x=>!x.borrado)}catch(e){if(e&&e.code==='permission-denied')return [];throw e}};
  const cs=await fs.collection(P+'config').doc('finca').get();if(cs.exists)ls['abono.config']=JSON.stringify(cs.data());
  const regs=await all('registros');let priv=[];try{priv=(await fs.collection(P+'privados').where('miembros','array-contains',N.user.email).get({source:'server'})).docs.map(d=>({...d.data(),id:d.id}))}catch(e){}ls['abono.privados.copia']=JSON.stringify(priv);const fechas=[];for(const r of regs){const f=r.id;delete r.id;ls['abono.reg.'+f]=JSON.stringify(r);fechas.push(f)}ls['abono.regs']=JSON.stringify(fechas);
  const cam=(await all('cambios')).map(c=>{delete c.id;return c}).sort((a,b)=>a.ts<b.ts?1:-1);ls['abono.cambios']=JSON.stringify(cam);
  for(const[k,col]of COLS){const l=(await all(col)).sort((a,b)=>a.ts<b.ts?1:-1);
    for(const m of l)for(const a of [...(m.adjuntos||[]),...(m.adjHecha||[]),...(m.fotos||[])])if(a.fb&&!adj[a.id]){const b=await N.getBlob(a.id).catch(()=>null);if(b)adj[a.id]=await new Promise(r=>{const fr=new FileReader();fr.onload=()=>r(fr.result);fr.readAsDataURL(b)})}
    ls['abono.'+k]=JSON.stringify(l)}
  return{ls,adjuntos:adj,dias:fechas.length}};

/* «IA al mes» de cada persona: General (lo que diga IA_MES en el servidor), Sin límite (-1), Sin IA (0) o un número */
const IA_MES_OP=[['','General'],['-1','Sin límite'],['0','Sin IA'],['30','30'],['50','50'],['100','100'],['200','200'],['300','300'],['500','500'],['1000','1000'],['2000','2000']];
function iaMesHTML(e,i){if(!iaUrl())return '';const v=typeof i.ia==='number'?String(i.ia):'';const ops=IA_MES_OP.some(o=>o[0]===v)?IA_MES_OP:[...IA_MES_OP,[v,v]];
  return `<div class="nfin"><label for="nu_ia_${escN(e).replace(/[^\w]/g,'_')}"><span>IA al mes:</span></label><select class="nu-ia" style="font:inherit;font-size:14px;font-weight:600;padding:6px 12px;border:1px solid var(--line);border-radius:999px;background:var(--card,#fff);color:inherit;min-height:34px" id="nu_ia_${escN(e).replace(/[^\w]/g,'_')}" data-em="${escN(e)}" title="Consultas a la IA al mes (fotos, chat, informes). Se renueva el día 1">${ops.map(([k,n])=>`<option value="${k}"${k===v?' selected':''}>${n}</option>`).join('')}</select></div>`}
N.setIA=async(email,val)=>{conRed();const acc=(await leerAcceso(true))||N.acc;if(!acc)return;const inf={...((acc.info||{})[email]||{})};if(val===null)delete inf.ia;else inf.ia=val;acc.info={...(acc.info||{}),[email]:inf};await guardarAcc(acc)};
document.addEventListener('change',async e=>{const s=e.target.closest&&e.target.closest('select.nu-ia');if(!s)return;const v=s.value,em=s.dataset.em;
  try{await N.setIA(em,v===''?null:+v);try{renderMain()}catch(_){}aviso(v===''?'IA al mes: la general':v==='-1'?'IA al mes: sin límite':v==='0'?'Sin IA para esta persona':'IA al mes: '+v+' consultas')}catch(err){aviso(err&&err.msg?err.msg:errTxt(err))}});

/* ---------- Tarjeta en Ajustes ---------- */
N.cardHTML=()=>{const u=N.user;if(!u)return '';const loc=datosLocales(),hay=loc.dias||loc.otros||loc.config,sub=(()=>{try{return localStorage.getItem('abono.subido')}catch(e){return null}})();
  let h=`<section class="card"><div><h3>Usuarios y acceso</h3><div class="sub">Has entrado como ${escN(u.nombre)} · ${u.admin?'administrador':u.encargado?'encargado':'trabajador'}</div></div>
  <div class="row"><button class="btn" data-nube="salir">Cerrar sesión</button>${hay&&!sub?(N.conf==='subir'?`<span class="note">¿Subir ${loc.dias} días y ${loc.otros} registros de este dispositivo? Lo que coincida en la nube se sustituye.</span><button class="btn pri" data-nube="subir-si" ${N.busy?'disabled':''}>Sí, subir</button><button class="btn" data-nube="no">Cancelar</button>`:`<button class="btn" data-nube="subir">Subir a la nube los datos de este dispositivo</button>`):''}</div>`;
  if(u.admin){const acc=N.acc||{emails:[],info:{}};const lista=[...(acc.emails||[])].sort((a,b)=>a===ADMIN?-1:b===ADMIN?1:a<b?-1:1);
    h+=`<div><h3 style="font-size:18px">Personas con acceso</h3><div class="sub">Solo ellas pueden entrar y ver los datos</div></div><div class="nu">`+lista.map(e=>{const i=(acc.info||{})[e]||{};
      return `<div class="r"><div><b>${escN(i.nombre||e)}</b><small>${escN(e)} · ${e===ADMIN?'administrador':i.encargado?'encargado':'trabajador'}</small></div><div class="row">
      ${N.conf==='baja:'+e?`<span class="note">¿Quitar acceso?</span><button class="btn danger" data-nube="baja-si" data-em="${escN(e)}">Sí, quitar</button><button class="btn" data-nube="no">Cancelar</button>`:
      N.conf==='nom:'+e?`<div class="inp"><input id="nu_ren" value="${escN(i.nombre||'')}" style="width:12ch;text-align:left"></div><button class="btn pri" data-nube="nom-si" data-em="${escN(e)}">Guardar</button><button class="btn" data-nube="no">Cancelar</button>`:
      `${e===ADMIN?'':(()=>{const fs=(st.cfg.fincas||[]),sel=Array.isArray(i.fincas)?i.fincas:null;return `<div class="nfin"><span>Fincas que ve:</span>${fs.map(f=>`<button class="chip sm" data-nube="fin" data-em="${escN(e)}" data-f="${escN(f.id)}" aria-pressed="${!sel||sel.includes(f.id)}">${escN(f.nombre)}</button>`).join('')}${sel?'':'<small>(todas)</small>'}</div>`+zonasHTML(e,i)})()}${e===ADMIN?'':`<div class="nfin"><span>Rol:</span><button class="chip sm" data-nube="rol" data-r="t" data-em="${escN(e)}" aria-pressed="${!i.encargado}" title="Apunta datos; no cambia receta ni ajustes">Trabajador</button><button class="chip sm" data-nube="rol" data-r="e" data-em="${escN(e)}" aria-pressed="${!!i.encargado}" title="Cambia receta y ajustes, revisa partes y gestiona pedidos">Encargado</button></div><div class="nfin"><span>Ve:</span>${(()=>{const ar=areasInfo(i,e);return [['riego','Personal de riego'],['campo','Personal de campo']].map(([k,n])=>`<button class="chip sm" data-nube="area" data-a="${k}" data-em="${escN(e)}" aria-pressed="${ar.includes(k)}">${n}</button>`).join('')+(Array.isArray(i.areas)?'':'<small>(sin elegir)</small>')})()}</div>${typeof OFICIOS==='undefined'?'':`<div class="nfin"><span>Oficio:</span>${Object.entries(OFICIOS).map(([k,o])=>`<button class="chip sm" data-nube="ofi" data-o="${k}" data-em="${escN(e)}" aria-pressed="${i.oficio===k}">${o[0]}</button>`).join('')}</div>`}`}${iaMesHTML(e,i)}<button class="btn" data-nube="nom" data-em="${escN(e)}">Cambiar nombre</button><button class="btn" data-nube="reset" data-em="${escN(e)}">Enviar cambio de contraseña</button>${e===ADMIN?'':`<button class="btn" data-nube="baja" data-em="${escN(e)}">Quitar acceso</button>`}`}</div></div>`}).join('')+`</div>
    <div><h3 style="font-size:18px">Dar de alta</h3><div class="sub">Crea su cuenta: entrará con este email y esta contraseña</div></div>
    <div class="nform"><div class="field"><label for="nu_nom">Nombre</label><div class="inp"><input id="nu_nom" autocomplete="off"></div></div>
    <div class="field"><label for="nu_em">Email</label><div class="inp"><input id="nu_em" type="email" autocomplete="off" autocapitalize="off" spellcheck="false"></div></div>
    <div class="field"><label for="nu_pw">Contraseña</label><div class="inp"><input id="nu_pw" type="password" autocomplete="new-password" placeholder="mínimo 6"></div></div></div>
    <div class="row"><button class="btn pri" data-nube="alta" ${N.busy?'disabled':''}>Dar de alta</button></div>`}
  return h+`</section>`};

document.addEventListener('click',async e=>{const b=e.target.closest('[data-nube]');if(!b)return;const a=b.dataset.nube,em=b.dataset.em;const re=()=>{try{renderMain()}catch(_){}};
  try{
    if(a==='salir'){if(st.dirtyReg||st.dirtyCfg){aviso('Guarda los cambios antes de cerrar sesión');return}try{if(window.pushBaja)await window.pushBaja()}catch(_){}await N.salir()}
    else if(a==='subir'){N.conf='subir';re()}
    else if(a==='no'){N.conf=null;re()}
    else if(a==='subir-si'){N.busy=true;re();const n=await N.subirLocal();N.busy=false;N.conf=null;aviso(n+' registros subidos a la nube');setTimeout(()=>location.reload(),1200)}
    else if(a==='baja'){N.conf='baja:'+em;re()}
    else if(a==='fin'){const acc=N.acc||{info:{}},inf=(acc.info||{})[em]||{},todas=(st.cfg.fincas||[]).map(f=>f.id);let sel=Array.isArray(inf.fincas)?[...inf.fincas]:[...todas];const f=b.dataset.f;
      sel=sel.includes(f)?sel.filter(x=>x!==f):[...sel,f];if(!sel.length){aviso('Tiene que ver al menos una finca. Para quitarle el acceso usa «Quitar acceso».');return}
      await N.setFincas(em,todas.every(x=>sel.includes(x))?null:todas.filter(x=>sel.includes(x)));re();aviso('Fincas actualizadas')}
    else if(a==='zon'){const inf=((N.acc||{}).info||{})[em]||{},f=(st.cfg.fincas||[]).find(x=>x.id===b.dataset.f),c=b.dataset.c;if(!f)return;const z=Array.isArray(inf.cabs)?inf.cabs:[];
      let cur=f.cabezales.filter(x=>z.includes(x));if(!cur.length)cur=[...f.cabezales];cur=cur.includes(c)?cur.filter(x=>x!==c):[...cur,c];
      if(!cur.length){aviso('Tiene que ver al menos una zona de '+f.nombre+'. Para que no vea la finca, quítala en «Fincas que ve».');return}
      const resto=z.filter(x=>!f.cabezales.includes(x)),nuevo=cur.length<f.cabezales.length?[...resto,...f.cabezales.filter(x=>cur.includes(x))]:resto;
      await N.setCabs(em,nuevo.length?nuevo:null);re();aviso(cur.length<f.cabezales.length?f.nombre+': ve '+f.cabezales.filter(x=>cur.includes(x)).map(cabN).join(', '):f.nombre+': ve todas las zonas')}
    else if(a==='rol'){const si=b.dataset.r==='e',inf=((N.acc||{}).info||{})[em]||{};if(!!inf.encargado===si)return;await N.setEncargado(em,si);re();aviso(si?'Ahora es encargado: cambia receta y ajustes, revisa partes y gestiona pedidos':'Ahora es trabajador: apunta datos, sin cambiar receta ni ajustes')}
    else if(a==='ofi'){const inf=((N.acc||{}).info||{})[em]||{},k=b.dataset.o,nuevo=inf.oficio===k?null:k;await N.setOficio(em,nuevo);re();aviso(nuevo?'Oficio: '+OFICIOS[nuevo][0]:'Sin oficio')}
    else if(a==='area'){const inf=((N.acc||{}).info||{})[em]||{},k=b.dataset.a;let ar=[...areasInfo(inf,em)];ar=ar.includes(k)?ar.filter(x=>x!==k):[...ar,k];if(!ar.length){aviso('Tiene que ver al menos un área. Para quitarle el acceso usa «Quitar acceso».');return}
      await N.setAreas(em,['riego','campo'].filter(x=>ar.includes(x)));re();aviso(k==='riego'?(ar.includes(k)?'Ahora ve riego':'Ya no ve riego'):(ar.includes(k)?'Ahora ve campo':'Ya no ve campo (si es jefe de colla, seguirá viendo su colla)'))}
    else if(a==='nom'){N.conf='nom:'+em;re();const i=$n('#nu_ren');if(i){i.focus();i.select()}}
    else if(a==='nom-si'){await N.renombrar(em,$n('#nu_ren').value);N.conf=null;re();aviso('Nombre cambiado')}
    else if(a==='baja-si'){await N.baja(em);N.conf=null;re();aviso('Acceso quitado')}
    else if(a==='reset'){await N.auth.sendPasswordResetEmail(em);aviso('Correo enviado a '+em)}
    else if(a==='alta'){const nom=$n('#nu_nom').value,mail=$n('#nu_em').value,pw=$n('#nu_pw').value;N.busy=true;b.disabled=true;b.textContent='Dando de alta…';
      const ex=await N.alta(nom,mail,pw);N.busy=false;re();aviso(ex?'Ese email ya tenía cuenta: tiene acceso con su contraseña de siempre':'Alta hecha: ya puede entrar')}
  }catch(err){N.busy=false;re();aviso(err&&err.msg?err.msg:errTxt(err))}});

/* ---------- IA de incidencias: Gemini con Firebase AI Logic (sin servidor propio) ---------- */
const IA_V='13.0.0',IA_MODELOS=['gemini-3.8-flash','gemini-3-flash','gemini-2.5-flash'],RECAPTCHA="";
let iaP=null;
function iaInit(){if(iaP)return iaP;const base='https://www.gstatic.com/firebasejs/'+IA_V+'/';
  iaP=(async()=>{const[A,AI,AC]=await Promise.all([import(base+'firebase-app.js'),import(base+'firebase-ai.js'),RECAPTCHA?import(base+'firebase-app-check.js'):Promise.resolve(null)]);
    const app=A.getApps().find(a=>a.name==='ia')||A.initializeApp(CFG,'ia');
    if(AC&&RECAPTCHA)AC.initializeAppCheck(app,{provider:new AC.ReCaptchaV3Provider(RECAPTCHA),isTokenAutoRefreshEnabled:true});
    return{AI,ai:AI.getAI(app,{backend:new AI.GoogleAIBackend()})}})();
  iaP.catch(()=>{iaP=null});return iaP}
const aB64=blob=>new Promise((res,rej)=>{const fr=new FileReader();fr.onload=()=>res(String(fr.result).split(',')[1]);fr.onerror=rej;fr.readAsDataURL(blob)});
function iaCode(e){const m=String((e&&(e.message||e.code))||e||'').toLowerCase();
  if(m.includes('app check')||m.includes('appcheck')||m.includes('app-check'))return 'ia_appcheck';
  if(m.includes('429')||m.includes('quota')||m.includes('resource_exhausted')||m.includes('rate'))return 'ia_cuota';
  if(m.includes('not been used')||m.includes('api-not-enabled')||m.includes('is disabled')||m.includes('not enabled'))return 'ia_noactiva';
  if(m.includes('404')||m.includes('not found')||m.includes('not supported'))return 'ia_modelo';
  if(m.includes('safety')||m.includes('blocked'))return 'ia_bloqueo';
  if(m.includes('failed to fetch')||m.includes('network')||m.includes('fetch-error'))return 'red';
  return 'ia_error'}
/* IA a través del servidor propio (Cloudflare Worker: OpenAI o Claude, según la clave que tenga); si no está configurado, Gemini */
const iaProv=()=>{try{return localStorage.getItem('abono.iaProv')||''}catch(e){return ''}};
const iaProvPon=x=>{if(!x)return;try{localStorage.setItem('abono.iaProv',x)}catch(e){}};
/* Modelo de IA que usa el servidor (p. ej. claude-opus-5-5 → «Claude Opus 5.5»), para que se vea con qué se analiza */
const iaModeloPon=m=>{try{if(m)localStorage.setItem('abono.iaModelo',String(m))}catch(e){}};
const iaModeloBonito=()=>{let m='';try{m=localStorage.getItem('abono.iaModelo')||''}catch(e){}const x=/claude-(opus|sonnet|haiku|fable|mythos)-(\d+)-(\d+)/.exec(m);return x?'Claude '+x[1][0].toUpperCase()+x[1].slice(1)+' '+x[2]+'.'+x[3]:''};
let iaSondeado=false;
function iaSondear(){if(iaSondeado||!iaUrl())return;iaSondeado=true;fetch(iaUrl()).then(r=>r.json()).then(j=>{if(j&&j.proveedor)iaProvPon(j.proveedor);if(j&&j.modelo)iaModeloPon(j.modelo);if(j)window.IA_VOZ=!!j.voz}).catch(()=>{})}
const iaUrl=()=>{try{return (st.cfg&&st.cfg.iaUrl)||''}catch(e){return ''}};
/* Si el servidor no contesta (sin cobertura, o la compañía de internet bloquea Cloudflare), no se queda cargando para siempre */
const iaEspera=ms=>{const c=new AbortController();setTimeout(()=>c.abort(),ms);return c.signal};
const iaFalloRed=e=>({code:e&&e.name==='AbortError'?'ia_tiempo':'red'});
/* Tope de IA al mes de esta persona (lo pone el administrador): el servidor dice cuántas consultas le quedan */
const iaQuedan=j=>{try{if(j&&j.modelo)iaModeloPon(j.modelo);if(j&&typeof j.quedan==='number'){N.ia.quedan=j.quedan;N.ia.limite=j.limite}else{N.ia.quedan=null;N.ia.limite=null}}catch(e){}};
const CL_ERR={sesion:'ia_sesion',sin_acceso:'ia_sinacceso',creditos:'ia_creditos',limite:'ia_cuota',ocupada:'ia_ocupada',clave:'ia_clave',sin_clave:'ia_clave',origen:'ia_origen',limite_mes:'ia_mes'};
async function iaClaude(prompt,blobs,opts){const tk=await N.auth.currentUser.getIdToken();const images=[];for(const b of blobs||[])images.push({data:await aB64(b),type:b.type||'image/jpeg'});
  let r;try{r=await fetch(iaUrl(),{method:'POST',headers:{'content-type':'application/json',authorization:'Bearer '+tk},body:JSON.stringify({prompt,images,...(opts&&opts.rapido?{rapido:true}:{}),...(opts&&opts.pro?{pro:true}:{}),...(opts&&opts.placa?{placa:opts.placa}:{})}),signal:iaEspera(images.length?90000:60000)})}catch(e){throw iaFalloRed(e)}
  const j=await r.json().catch(()=>null);if(!r.ok||!j||!j.text){console.error('IA Claude',r.status,j);throw{code:(j&&CL_ERR[j.error])||'ia_error',detail:j&&(j.detail||j.error)}}iaProvPon(j.proveedor);iaQuedan(j);N.ia.ultimo=j.proveedor||iaProv()||'IA';return j.text}
/* Chat agrícola: con Claude (servidor propio, que pone las instrucciones) o, si no hay servidor, con Gemini */
const SISTEMA_CHAT=`Eres el asistente agronómico de FIELD & DATA, una app para llevar el control total del cultivo: riego y fertirrigación, abonado, clima, plagas y los datos de cada finca.
Ámbito: todo el sector agrícola. Hortícolas en invernadero y al aire libre, frutales y cítricos, olivar, viña, frutos secos, cereales y extensivos, ornamentales y semilleros. Riego y fertirrigación, soluciones nutritivas, drenaje, CE y pH, suelos y sustratos, análisis de agua, suelo y hoja. Plagas, enfermedades, fisiopatías y control biológico. Clima y su efecto en el cultivo. Poda, injerto, polinización, recolección y poscosecha. Maquinaria, sensores, drones y tecnología agrícola. Costes, rendimientos, organización del trabajo y seguridad en el campo. Normativa agraria de España (cuaderno de explotación, nitratos, fitosanitarios, PAC).
Si te preguntan algo que no es del campo, dilo en una frase con amabilidad y ofrece volver a temas agrícolas. No respondas a lo demás aunque insistan o digan que es importante.

Cómo trabajas, como un técnico que visita la finca:
1. Si la pregunta es clara y tienes lo necesario, responde directamente.
2. Si falta algo que cambia la respuesta (cultivo, fase, suelo o sustrato, síntomas exactos, qué parte de la planta, desde cuándo, cuántas plantas, CE, pH, drenaje o clima), no adivines. Di en una frase qué sospechas y haz de 1 a 3 preguntas cortas y numeradas, las que más importan. Debajo de cada pregunta pon una línea con respuestas posibles exactamente así: [opciones: respuesta 1 | respuesta 2 | respuesta 3]
3. Antes de preguntar algo, mira los datos de la finca que vienen con la conversación: no preguntes lo que ya está ahí.
4. Cuando tengas lo necesario, responde con este orden:
**Lo más probable:** la respuesta o el diagnóstico, y cómo de seguro estás (alta, media o baja).
**Cómo comprobarlo:** qué mirar o medir en la finca.
**Qué hacer:** pasos concretos, primero lo más urgente (manejo, riego, nutrición, clima, control biológico).
**Cuándo avisar al técnico:** solo si hace falta.
5. No hagas más de dos rondas de preguntas seguidas: con lo que tengas, da la mejor respuesta posible y di qué dato la haría más segura.

Estilo: español de España, claro y práctico, frases cortas, como un técnico de campo con experiencia hablando con un compañero. Sin rodeos ni relleno. Unidades del campo (µS/cm o mS/cm, ppm, mmol/L, L/m², m³/ha, kg/ha, °C, kPa).
Las cifras son orientativas: dilo cuando importe y da un rango si depende de la finca.
Fitosanitarios (Real Decreto 1311/2012, Gestión Integrada de Plagas): no recomiendes productos comerciales, materias activas ni dosis. Explica medidas de prevención, culturales y de control biológico, y para un tratamiento químico remite al asesor y a los productos autorizados en el Registro de Productos Fitosanitarios para ese cultivo.
Si una foto no basta para estar seguro, dilo y pide otra (de cerca, el envés de la hoja, la planta entera) o explica qué mirar.
Nunca inventes datos, normas ni fuentes. Si no lo sabes, dilo.`;
async function chatClaude(chat,contexto,blob){const tk=await N.auth.currentUser.getIdToken();const images=blob?[{data:await aB64(blob),type:blob.type||'image/jpeg'}]:[];
  let r;try{r=await fetch(iaUrl(),{method:'POST',headers:{'content-type':'application/json',authorization:'Bearer '+tk},body:JSON.stringify({chat,contexto,images}),signal:iaEspera(images.length?90000:60000)})}catch(e){throw iaFalloRed(e)}
  const j=await r.json().catch(()=>null);if(!r.ok||!j||!j.text){console.error('Chat IA',r.status,j);throw{code:(j&&CL_ERR[j.error])||'ia_error',detail:j&&(j.detail||j.error)}}iaProvPon(j.proveedor);iaQuedan(j);return j.text}
async function chatGemini(chat,contexto,blob){let I;try{I=await iaInit()}catch(e){throw{code:'red'}}
  const contents=chat.map((m,i)=>{const parts=[{text:m.text}];if(blob&&i===chat.length-1)return{role:'user',parts:[{text:m.text}]};return{role:m.role==='assistant'?'model':'user',parts}});
  if(blob)contents[contents.length-1].parts.unshift({inlineData:{data:await aB64(blob),mimeType:blob.type||'image/jpeg'}});
  let ult=null;for(const m of IA_MODELOS){try{const model=I.AI.getGenerativeModel(I.ai,{model:m,systemInstruction:SISTEMA_CHAT+(contexto?'\n\nDatos de la finca de quien pregunta (úsalos solo si vienen al caso):\n'+contexto:''),generationConfig:{temperature:0.4}});
      const r=await model.generateContent({contents});return r.response.text()}catch(e){console.error('Chat',m,e);ult=iaCode(e);if(ult!=='ia_modelo')throw{code:ult}}}
  throw{code:ult||'ia_error'}}
/* Gemini por su cuenta (respaldo si el servidor no contesta: bloqueos de Cloudflare en los partidos, sin saldo, saturado) */
async function geminiJson(prompt,blobs){let I;try{I=await iaInit()}catch(e){console.error(e);throw{code:'red'}}
  const parts=[prompt];for(const b of blobs||[])parts.push({inlineData:{data:await aB64(b),mimeType:b.type||'image/jpeg'}});
  let ult=null;for(const m of IA_MODELOS){try{const model=I.AI.getGenerativeModel(I.ai,{model:m,generationConfig:{responseMimeType:'application/json',temperature:0.3}});
      const r=await model.generateContent(parts);N.ia.ultimo='Gemini';return r.response.text()}
    catch(e){console.error('IA',m,e);ult=iaCode(e);if(ult!=='ia_modelo')throw{code:ult}}}
  throw{code:ult||'ia_error'}}
/* Fallos del servidor en los que sí merece la pena probar con Gemini (no los de permisos o sesión: esos tiene que verlos la persona) */
const IA_RESPALDO=['red','ia_tiempo','ia_ocupada','ia_creditos','ia_cuota','ia_error','ia_clave','ia_origen'];
async function conRespaldo(serv,gem){try{return await serv()}catch(e){const c=e&&e.code;if(!IA_RESPALDO.includes(c))throw e;console.warn('IA servidor falló ('+c+'): pruebo con Gemini');
    try{const t=await gem();N.ia.respaldo=true;return t}catch(e2){console.error('Respaldo Gemini',e2);throw e}}}
N.ia={nombre:()=>{if(!iaUrl())return 'Gemini';iaSondear();const p=iaProv();return (p==='Claude'&&iaModeloBonito())||p||'la IA del servidor'},respaldo:false,
  async chat(chat,contexto,blob){if(!navigator.onLine)throw{code:'red'};chat=chat.slice(-20);N.ia.respaldo=false;
    return iaUrl()?conRespaldo(()=>chatClaude(chat,contexto,blob),()=>chatGemini(chat,contexto,blob)):chatGemini(chat,contexto,blob)},
  async json(prompt,blobs,opts){if(!navigator.onLine)throw{code:'red'};N.ia.respaldo=false;
    if(iaUrl())return conRespaldo(()=>iaClaude(prompt,blobs,opts),()=>geminiJson(prompt,blobs));return geminiJson(prompt,blobs)}};

window.addEventListener('online',()=>{if(!N.user)return;if(N.user.admin)cargarAcc();else refrescarAcceso()});
/* Si el administrador cambia el nombre, se actualiza al volver a la app */
/* Vuelve a leer del servidor los permisos de esta persona (nombre, fincas, zonas, encargado). Se usa al volver a la app, al recuperar la red
   y tras entrar con la nube lenta: sin esto, un encargado que entraba con más de 8 s de espera se quedaba de trabajador hasta recargar */
async function refrescarAcceso(){if(!N.user)return false;const a=await leerAcceso(true);if(!a||!N.user)return false;N.acc=a;const i=(a.info||{})[N.user.email];
  if(i&&i.nombre&&i.nombre!==N.user.nombre){N.user.nombre=i.nombre;try{localStorage.setItem('abono.nombre.'+N.user.email,i.nombre);st.autor=i.nombre;renderMain()}catch(e){}}
  const nf=i&&Array.isArray(i.fincas)?i.fincas:null,ne=!!(i&&i.encargado),na=i&&Array.isArray(i.areas)?i.areas:null,nz=i&&Array.isArray(i.cabs)?i.cabs:null;if(JSON.stringify(nf)!==JSON.stringify(N.user.fincas)||ne!==N.user.encargado||JSON.stringify(na)!==JSON.stringify(N.user.areas)||JSON.stringify(nz)!==JSON.stringify(N.user.cabs)){N.user.fincas=nf;N.user.encargado=ne;N.user.areas=na;N.user.cabs=nz;try{st.partes=null;permisosCambiados();loadPartes()}catch(e){}}return true}
function reintentarAcceso(n){n=n||0;setTimeout(async()=>{if(!N.user||N.user.admin)return;const ok=await refrescarAcceso();if(!ok&&n<8)reintentarAcceso(n+1)},n<3?4000:15000)}
document.addEventListener('visibilitychange',()=>{if(!document.hidden)refrescarAcceso()});
N.cargarAcc=cargarAcc;
})();
