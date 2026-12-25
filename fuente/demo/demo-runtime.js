/* ---------- DEMO: planos de las naves, finca simulada y aviso de demostración ---------- */
(function(){
  /* Planos sencillos: naves en fila, una por sector */
  const mk=(t,n)=>{const W=1000,H=640,x0=90,y0=90,w=(W-2*x0)/n,naves=[];
    for(let i=0;i<n;i++){const x=x0+i*w;naves.push({n:i+1,sec:i+1,vert:true,p:[[x+6,y0],[x+w-6,y0],[x+w-6,H-60],[x+6,H-60]]})}
    return{titulo:t,finca:'Finca Valdeluz',vb:[0,0,W,H],naves,ang:0,nota:n+' naves · la 1 a la izquierda',
      fondo(){return `<g fill="none" stroke="#cbbf9f" stroke-width="1.5" stroke-dasharray="6 5"><rect x="30" y="30" width="940" height="580" rx="8"/></g><text x="500" y="62" text-anchor="middle" font-size="22" fill="#8a8f80">Camino de servicio · cabezal al norte</text>`}}};
  for(const k of Object.keys(MAPAS))delete MAPAS[k];
  Object.assign(MAPAS,{c1:mk('Cabezal 1',4),c2:mk('Cabezal 2',4),c3:mk('Multitúnel',3)});
})();
const DEMO_K='abono.demo.v1';
/* Pseudoaleatorio con semilla: la misma finca cada vez que se reinicia */
function demoRnd(seed){let s=seed>>>0;return()=>{s=(s*1664525+1013904223)>>>0;return s/4294967296}}
async function demoSembrar(){
  const R=demoRnd(20261224),g=(a,b)=>a+(b-a)*R(),N=(m,sd)=>m+sd*(R()+R()+R()-1.5)*0.82,red=(v,d)=>+v.toFixed(d);
  const DIAS=75,hoyD=new Date(),f=i=>{const d=new Date(hoyD);d.setDate(d.getDate()-i);return isoD(d)};
  const area={c1:12000,c2:12000,c3:7500};
  const plant=Date.parse(st.cfg.cultivo.c1.plantacion);
  const kc=fe=>{const dd=(Date.parse(fe)-plant)/864e5;return dd<15?0.45:dd<35?0.45+(dd-15)*0.022:dd<60?0.9+(dd-35)*0.006:1.05};
  let ceSube={c1:0,c2:0,c3:0};
  for(let i=DIAS;i>=0;i--){
    const fe=f(i),esHoy=i===0,reg=ejemploReg(fe);delete reg.ejemplo;delete reg.sug;
    const et0=Math.max(0.9,N(1.9+0.5*Math.sin(i/9),0.35)),nub=R()<0.18;
    for(const c of st.cfg.cabezales){const cab=c.id,K=kc(fe);
      reg.ceB[cab]=red(N(0.92,0.03),2);reg.phB[cab]=red(N(7.6,0.08),1);
      const m3=red(area[cab]*et0*K*(nub?0.75:1)/1000/0.74,1);reg.m3[cab]=m3;
      /* en el cabezal 2 la CE del drenaje sube los últimos días (para que la app lo detecte) */
      if(cab==='c2'&&i<=6)ceSube.c2=Math.min(1.4,ceSube.c2+0.22);
      for(const s of c.sectores){const min=Math.round(s.ejMin*(0.55+K*0.45)*(nub?0.8:1));reg.min[s.id]=min;
        const bajo=cab==='c3'&&s.id==='c3_s2'&&i<=3;
        for(const bj of s.bandejas){const pct=Math.max(6,N(bajo?11:24,4));reg.dren[bj.id]=Math.round(pct/100*min*bj.caudal);
          reg.ceE[bj.id]=red(N(2.35,0.07),2);reg.phE[bj.id]=red(N(5.9,0.1),1);
          reg.ceD[bj.id]=red(N(3.1,0.18)+ceSube[cab]+(bajo?0.5:0),2);reg.phD[bj.id]=red(N(6.6,0.18),1)}}
      reg.inc[cab]=red(N(1.32,0.05),2);reg.phS[cab]=red(N(5.9,0.08),1);
      for(const b of bidonesDe(cab)){const pp=b.productos.find(x=>x.p===b.principal);if(!pp)continue;
        const fuera=(cab==='c1'&&b.id==='pot_c1'&&i===2)?1.19:1;
        reg.cm[b.id]=red(pp.dosis*N(1,0.035)*fuera*10*m3/(b.kgPrincipal*b.lpcm),1)}
      /* temperaturas de las naves para la previsión de plagas */
      for(const nv of MAPAS[cab].naves)reg.clima[cab+':n'+nv.n]={tmax:red(N(26,1.6),1),tmin:red(N(11.5,1.2),1)};
      /* trampas: conteo semanal (lunes) */
      if(new Date(fe+'T12:00:00').getDay()===1)for(const nv of MAPAS[cab].naves){const sem=(DIAS-i)/7;
        const mb=Math.max(0,Math.round(N(4+sem*1.2,2)*(cab==='c2'&&nv.n===3?2.6:1))),tri=Math.max(0,Math.round(N(3+sem*0.6,2)));
        reg.trampa[cab+':n'+nv.n]={mb,tri,por:'Técnico demo'}}
    }
    if(i===1){reg.obs.c1='Calabacín con buen calibre; recolección cada 2 días';reg.obs.c2='Hojas de abajo algo secas en la nave 3';}
    if(i===8)reg.obs.c3='Revisado el filtro de anillas: estaba sucio';
    {conDia(fe,reg,()=>{reg.resumen={};for(const c of st.cfg.cabezales)reg.resumen[c.id]=resumen(c.id)});
      reg.receta=fotoReceta();reg.guardado=esHoy?new Date().toISOString():new Date(fe+'T17:45:00').toISOString()}
    await Store.setReg(fe,reg);
  }
  /* llenados de los depósitos de hierro y nítrico (los demás se rellenan cada día) */
  for(const c of st.cfg.cabezales)for(const b of bidonesDe(c.id).filter(b=>b.modo!=='diario')){
    const max=b.capacidad/b.lpcm;let d=DIAS-2;const paso=b.principal==='hno3'?11:16;
    /* el nítrico del cabezal 1 lleva tiempo sin rellenar: la app avisa de que toca */
    if(b.id==='nit_c1'){await Store.addCol('llenados',{fecha:f(74),hora:'07:40',ts:new Date(f(74)+'T07:40:00').toISOString(),bidon:b.id,tipo:'llenado',cmFinal:red(max*0.72,1),cmAdd:red(max*0.6,1),por:'Regador demo',demo:true});continue}
    while(d>0){await Store.addCol('llenados',{fecha:f(d),hora:'07:40',ts:new Date(f(d)+'T07:40:00').toISOString(),bidon:b.id,tipo:'llenado',cmFinal:red(max,1),cmAdd:red(max*0.7,1),por:'Regador demo',demo:true});d-=paso+(c.id==='c3'?2:0)}}
  /* almacén: entradas de abono */
  const ent=[['kno3',1600],['k2so4',800],['mkp',300],['zn',25],['mn',25],['h3po4',400],['ca',2400],['trad',60],['hno3',900],['fe',150]];
  for(const dd of [70,30])for(const[p,q]of ent)await Store.addCol('almacen',{ts:new Date(f(dd)+'T09:00:00').toISOString(),fecha:f(dd),tipo:'entrada',alm:'alm1',p,qty:q,por:'Encargado demo',demo:true});
  /* incidencias en el plano */
  const ctr=(cab,n)=>{const v=MAPAS[cab].naves.find(x=>x.n===n),xs=v.p.map(q=>q[0]),ys=v.p.map(q=>q[1]);return[(Math.min(...xs)+Math.max(...xs))/2,(Math.min(...ys)+Math.max(...ys))/2]};
  const inc=[['c2',3,'plaga','alta','Focos de mosca blanca en el centro de la nave; revisar con el técnico',1,'abierta'],
             ['c1',2,'riego','media','Gotero roto en la línea 14, pasillo 3',2,'abierta'],
             ['c3',2,'riego','alta','Drenaje bajo en la bandeja 2.1: revisar caudal de los goteros',0,'abierta'],
             ['c1',4,'otro','baja','Plástico roto en la banda lateral',9,'resuelta']];
  for(const[cab,n,tipo,prio,txt,hace,estado]of inc){const[x,y]=ctr(cab,n);
    await Store.addCol('incidencias',{ts:new Date(f(hace)+'T10:15:00').toISOString(),fecha:f(hace),cab,finca:'valdeluz',nave:n,pasillo:null,x,y:y+30*(n%2),tipo,prio,txt,fotos:[],estado,por:'Regador demo',porEmail:'',demo:true,...(estado==='resuelta'?{resPor:'Encargado demo',resTs:new Date(f(hace-1)+'T12:00:00').toISOString()}:{})})}
  /* tareas */
  const tar=[['Limpiar filtros del cabezal 1','c1',0,true,false],['Revisar goteros nave 2 · Cabezal 1','c1',1,false,false],['Colocar placas nuevas en el Multitúnel','c3',2,false,false],
             ['Aforo de goteros en el Cabezal 2','c2',-1,false,true],['Pedir ácido nítrico','',3,false,false],['Lavar bandejas de drenaje','c3',-4,false,true]];
  for(const[titulo,cab,dd,urg,hecha]of tar){const fecha=dd>=0?isoD(new Date(Date.now()+dd*864e5)):f(-dd);
    await Store.addCol('tareas',{ts:new Date(f(5)+'T08:00:00').toISOString(),titulo,finca:'valdeluz',cab,nave:null,maq:'',of:'',np:1,para:'',paraNombre:'',fecha,urg,rep:'',det:'',adjuntos:[],hecha,creadaPor:'Encargado demo',creadaEmail:'',demo:true,...(hecha?{hechaPor:'Regador demo',hechaTs:new Date(fecha+'T13:00:00').toISOString()}:{})})}
  /* material pedido */
  await Store.addCol('material',{ts:new Date(f(2)+'T09:30:00').toISOString(),art:'Goteros autocompensantes 3 L/h',cant:500,ud:'unidades',finca:'valdeluz',cab:'c1',urg:false,cuando:'',nota:'Para reponer en las naves 1 y 2',adjuntos:[],estado:'pedido',pidePor:'Regador demo',pideEmail:'',hist:[{estado:'pedido',por:'Regador demo',ts:new Date(f(2)+'T09:30:00').toISOString()}],demo:true});
  try{localStorage.setItem(DEMO_K,new Date().toISOString());localStorage.setItem('abono.finca','valdeluz');localStorage.setItem('abono.autor','Carlos')}catch(e){}
}
/* Aviso fijo de demostración con botón para reiniciar */
function demoAviso(){if(document.getElementById('demobar'))return;
  const css=document.createElement('style');css.textContent='#demobar{position:fixed;left:max(10px,env(safe-area-inset-left));bottom:calc(74px + env(safe-area-inset-bottom,0px));z-index:9000;display:flex;align-items:center;gap:8px;max-width:calc(100vw - 110px);padding:6px 6px 6px 8px;border-radius:999px;background:rgba(47,55,57,.94);color:#fff;font:600 12px/1.2 system-ui,sans-serif;box-shadow:0 4px 14px rgba(0,0,0,.25)}#demobar b{background:#a2db75;color:#1f2a10;border-radius:999px;padding:3px 8px;font-size:11px;letter-spacing:.06em}#demobar span{opacity:.9;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}#demobar button{border:0;border-radius:999px;background:rgba(255,255,255,.16);color:#fff;font:600 12px system-ui,sans-serif;padding:5px 10px;cursor:pointer}@media(min-width:900px){#demobar{bottom:18px}}';
  document.head.appendChild(css);const d=document.createElement('div');d.id='demobar';
  d.innerHTML='<b>DEMO</b><span>Finca simulada</span><button type="button" data-demo-reset>Reiniciar</button>';
  document.body.appendChild(d)}
document.addEventListener('click',e=>{if(!e.target.closest||!e.target.closest('[data-demo-reset]'))return;
  if(!st.demoConf){st.demoConf=true;toast('Pulsa otra vez «Reiniciar» para volver a la finca de demostración desde cero');setTimeout(()=>st.demoConf=false,5000);return}
  try{for(const k of Object.keys(localStorage))if(k.startsWith('abono.'))localStorage.removeItem(k)}catch(_){}
  try{indexedDB.databases&&indexedDB.databases().then(L=>L.forEach(x=>x.name&&indexedDB.deleteDatabase(x.name)))}catch(_){}
  setTimeout(()=>location.reload(),300)});
async function demoArranque(){demoAviso();let hecho=null;try{hecho=localStorage.getItem(DEMO_K)}catch(e){}
  if(hecho)return false;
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
