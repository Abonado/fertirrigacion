/* ---------- DEMO Grupo Durán: planos de las naves y finca simulada (tomate en sustrato + papaya en suelo) ---------- */
const DEMO_AVISO=false;   // sin pastilla de demo (se reinicia abriendo la dirección con ?reiniciar)
(function(){
  const mk=(t,n)=>{const W=1000,H=640,x0=90,y0=90,w=(W-2*x0)/n,naves=[];
    for(let i=0;i<n;i++){const x=x0+i*w;naves.push({n:i+1,sec:i+1,vert:true,p:[[x+6,y0],[x+w-6,y0],[x+w-6,H-60],[x+6,H-60]]})}
    return{titulo:t,finca:'Finca Las Moreras',vb:[0,0,W,H],naves,ang:0,nota:n+' naves · la 1 a la izquierda',
      fondo(){return `<g fill="none" stroke="#cbbf9f" stroke-width="1.5" stroke-dasharray="6 5"><rect x="30" y="30" width="940" height="580" rx="8"/></g><text x="500" y="62" text-anchor="middle" font-size="22" fill="#8a8f80">Camino de servicio · cabezal al norte</text>`}}};
  for(const k of Object.keys(MAPAS))delete MAPAS[k];
  Object.assign(MAPAS,{c1:mk('Tomate',4),c2:mk('Papaya',2)});
})();
const DEMO_K='abono.demo.duran.v1';
function demoRnd(seed){let s=seed>>>0;return()=>{s=(s*1664525+1013904223)>>>0;return s/4294967296}}
async function demoSembrar(){
  const R=demoRnd(20261226),N=(m,sd)=>m+sd*(R()+R()+R()-1.5)*0.82,red=(v,d)=>+v.toFixed(d);
  const DIAS=75,hoyD=new Date(),f=i=>{const d=new Date(hoyD);d.setDate(d.getDate()-i);return isoD(d)};
  const plantT=Date.parse(st.cfg.cultivo.c1.plantacion);
  /* tomate: coeficiente de cultivo por días desde el trasplante; papaya adulta: casi fijo */
  const kcT=fe=>{const dd=(Date.parse(fe)-plantT)/864e5;return dd<15?0.45:dd<40?0.45+(dd-15)*0.022:dd<70?1+(dd-40)*0.004:1.12};
  const kcP=0.95,areaT=24000,arb=st.cfg.cabezales.find(c=>c.id==='c2').arboles;
  let ceSube=0;
  for(let i=DIAS;i>=0;i--){
    const fe=f(i),esHoy=i===0,reg=ejemploReg(fe);delete reg.ejemplo;delete reg.sug;
    const et0=Math.max(0.8,N(1.7+0.4*Math.sin(i/9),0.3)),nub=R()<0.2;
    /* ---- Cabezal de tomate (sustrato, con bandejas) ---- */
    {const cab='c1',c=cabById(cab),K=kcT(fe);
      reg.ceB[cab]=red(N(1.05,0.03),2);reg.phB[cab]=red(N(7.7,0.08),1);
      const m3=red(areaT*et0*K*(nub?0.75:1)/1000/0.72,1);reg.m3[cab]=m3;
      /* en la nave 3 la CE del drenaje sube los últimos días (para que la app lo detecte) */
      if(i<=6)ceSube=Math.min(1.5,ceSube+0.24);
      for(const s of c.sectores){const min=Math.round(s.ejMin*(0.55+K*0.4)*(nub?0.8:1));reg.min[s.id]=min;
        const sube=s.id==='c1_s3'?ceSube:0,bajo=s.id==='c1_s4'&&i<=3;
        for(const bj of s.bandejas){const pct=Math.max(6,N(bajo?12:26,4));reg.dren[bj.id]=Math.round(pct/100*min*bj.caudal);
          reg.ceE[bj.id]=red(N(2.6,0.07),2);reg.phE[bj.id]=red(N(5.9,0.1),1);
          reg.ceD[bj.id]=red(N(3.5,0.2)+sube+(bajo?0.5:0),2);reg.phD[bj.id]=red(N(6.5,0.18),1)}}
      reg.inc[cab]=red(N(1.5,0.05),2);reg.phS[cab]=red(N(5.9,0.08),1);
      for(const b of bidonesDe(cab)){const pp=b.productos.find(x=>x.p===b.principal);if(!pp)continue;
        const fuera=(b.id==='pot_c1'&&i===2)?1.2:1;
        reg.cm[b.id]=red(pp.dosis*N(1,0.035)*fuera*10*m3/(b.kgPrincipal*b.lpcm),1)}
      for(const nv of MAPAS[cab].naves)reg.clima[cab+':n'+nv.n]={tmax:red(N(25,1.6),1),tmin:red(N(11,1.2),1)};
      if(new Date(fe+'T12:00:00').getDay()===1)for(const nv of MAPAS[cab].naves){const sem=(DIAS-i)/7;
        reg.trampa[cab+':n'+nv.n]={mb:Math.max(0,Math.round(N(3+sem*0.9,2))),tri:Math.max(0,Math.round(N(2+sem*0.4,1.5))),
          tuta:Math.max(0,Math.round(N(2+sem*(nv.n===2?1.6:0.4),1.5))),por:'Técnico demo'}}}
    /* ---- Cabezal de papaya (suelo, cuentas por árbol) ---- */
    {const cab='c2',c=cabById(cab);
      const m3=red(arb*N(9.5,0.6)*(et0/1.7)*kcP*(nub?0.75:1)/1000,1);reg.m3[cab]=m3;
      for(const s of c.sectores)reg.min[s.id]=Math.round(s.ejMin*(et0/1.7)*(nub?0.8:1));
      reg.ceB[cab]=reg.ceB.c1;reg.phB[cab]=reg.phB.c1;reg.inc[cab]=red(N(1.25,0.05),2);reg.phS[cab]=red(N(6.2,0.08),1);
      /* lo que se gasta cada día de cada depósito (cm), según el agua */
      const cmDia={npk_c2:6.2,cal_c2:4.4,mic_c2:2.2,aci_c2:3};
      for(const b of bidonesDe(cab))reg.cm[b.id]=red(cmDia[b.id]*N(1,0.05)*m3/32,1);
      for(const nv of MAPAS[cab].naves)reg.clima[cab+':n'+nv.n]={tmax:red(N(27,1.5),1),tmin:red(N(13,1.1),1)};
      if(new Date(fe+'T12:00:00').getDay()===1)for(const nv of MAPAS[cab].naves){const sem=(DIAS-i)/7;
        reg.trampa[cab+':n'+nv.n]={mb:Math.max(0,Math.round(N(5+sem*(nv.n===2?1.8:0.7),2))),tri:Math.max(0,Math.round(N(3+sem*0.5,1.5))),por:'Técnico demo'}}}
    if(i===1){reg.obs.c1='Racimos cuajando bien en las naves 1 y 2; la nave 3 con la punta algo débil';reg.obs.c2='Frutos engordando; hojas de abajo amarillentas en la nave 2';}
    if(i===9)reg.obs.c1='Limpieza del filtro de anillas del cabezal';
    if(i===15)reg.obs.c2='Revisión de goteros: 12 cambiados en la nave 1';
    conDia(fe,reg,()=>{reg.resumen={};for(const c of st.cfg.cabezales)reg.resumen[c.id]=resumen(c.id)});
    reg.receta=fotoReceta();reg.guardado=esHoy?new Date().toISOString():new Date(fe+'T17:15:00').toISOString();
    await Store.setReg(fe,reg);
  }
  /* llenados de los depósitos que no son diarios */
  for(const c of st.cfg.cabezales)for(const b of bidonesDe(c.id).filter(b=>b.modo!=='diario')){
    const max=b.capacidad/b.lpcm;let d=DIAS-2;const paso=c.id==='c2'?(b.lpcm>20?20:24):(b.principal==='hno3'?11:16);
    /* el nítrico del tomate lleva tiempo sin rellenar: la app avisa de que toca */
    if(b.id==='nit_c1'){await Store.addCol('llenados',{fecha:f(74),hora:'07:40',ts:new Date(f(74)+'T07:40:00').toISOString(),bidon:b.id,tipo:'llenado',cmFinal:red(max*0.72,1),cmAdd:red(max*0.6,1),por:'Regador demo',demo:true});continue}
    while(d>0){await Store.addCol('llenados',{fecha:f(d),hora:'07:40',ts:new Date(f(d)+'T07:40:00').toISOString(),bidon:b.id,tipo:'llenado',cmFinal:red(max,1),cmAdd:red(max*0.75,1),por:'Regador demo',demo:true});d-=paso}}
  /* almacén: entradas de abono */
  const ent=[['kno3',2400],['k2so4',800],['mgso4',500],['mgn',400],['mkp',500],['zn',40],['mn',40],['bor',25],['h3po4',400],['ca',3600],['trad',60],['hno3',1400],['fe',250]];
  for(const dd of [70,30])for(const[p,q]of ent)await Store.addCol('almacen',{ts:new Date(f(dd)+'T09:00:00').toISOString(),fecha:f(dd),tipo:'entrada',alm:'alm1',p,qty:q,por:'Encargado demo',demo:true});
  /* incidencias en el plano */
  const ctr=(cab,n)=>{const v=MAPAS[cab].naves.find(x=>x.n===n),xs=v.p.map(q=>q[0]),ys=v.p.map(q=>q[1]);return[(Math.min(...xs)+Math.max(...xs))/2,(Math.min(...ys)+Math.max(...ys))/2]};
  const inc=[['c1',2,'plaga','alta','Galerías de Tuta en hojas de la nave 2; revisar con el técnico',1,'abierta'],
             ['c1',4,'riego','alta','Drenaje bajo en la bandeja 4.1: revisar caudal de los goteros',0,'abierta'],
             ['c2',2,'plaga','media','Hojas con manchas en mosaico en la nave 2: que lo vea el técnico',2,'abierta'],
             ['c2',1,'riego','media','Fuga en la tubería terciaria del pasillo 3',3,'abierta'],
             ['c1',1,'otro','baja','Plástico roto en la banda lateral',9,'resuelta']];
  for(const[cab,n,tipo,prio,txt,hace,estado]of inc){const[x,y]=ctr(cab,n);
    await Store.addCol('incidencias',{ts:new Date(f(hace)+'T10:15:00').toISOString(),fecha:f(hace),cab,finca:'moreras',nave:n,pasillo:null,x,y:y+30*(n%2),tipo,prio,txt,fotos:[],estado,por:'Regador demo',porEmail:'',demo:true,...(estado==='resuelta'?{resPor:'Encargado demo',resTs:new Date(f(hace-1)+'T12:00:00').toISOString()}:{})})}
  /* tareas */
  const tar=[['Limpiar filtros del cabezal de tomate','c1',0,true,false],['Deshojar y bajar plantas en la nave 1','c1',1,false,false],['Revisar goteros de la nave 2 de papaya','c2',2,false,false],
             ['Aforo de goteros en el tomate','c1',-1,false,true],['Pedir ácido nítrico','',3,false,false],['Entutorar papayas de la nave 1','c2',-4,false,true]];
  for(const[titulo,cab,dd,urg,hecha]of tar){const fecha=dd>=0?isoD(new Date(Date.now()+dd*864e5)):f(-dd);
    await Store.addCol('tareas',{ts:new Date(f(5)+'T08:00:00').toISOString(),titulo,finca:'moreras',cab,nave:null,maq:'',of:'',np:1,para:'',paraNombre:'',fecha,urg,rep:'',det:'',adjuntos:[],hecha,creadaPor:'Encargado demo',creadaEmail:'',demo:true,...(hecha?{hechaPor:'Regador demo',hechaTs:new Date(fecha+'T13:00:00').toISOString()}:{})})}
  await Store.addCol('material',{ts:new Date(f(2)+'T09:30:00').toISOString(),art:'Goteros autocompensantes 4 L/h',cant:600,ud:'unidades',finca:'moreras',cab:'c2',urg:false,cuando:'',nota:'Para reponer en la nave 1 de papaya',adjuntos:[],estado:'pedido',pidePor:'Regador demo',pideEmail:'',hist:[{estado:'pedido',por:'Regador demo',ts:new Date(f(2)+'T09:30:00').toISOString()}],demo:true});
  try{localStorage.setItem(DEMO_K,new Date().toISOString());localStorage.setItem('abono.finca','moreras');localStorage.setItem('abono.autor','Carlos')}catch(e){}
}
