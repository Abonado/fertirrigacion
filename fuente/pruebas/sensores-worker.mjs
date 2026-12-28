import w from '../../servidor/sensores-worker.js';
const mem=new Map();let puts=0;
const SENS={async get(k,t){const v=mem.get(k);return v==null?null:t==='json'?JSON.parse(v):v},async put(k,v){puts++;mem.set(k,v)},async delete(k){mem.delete(k)}};
const env={SENS};const ok=(c,m)=>{if(!c){console.log('FALLO',m);process.exitCode=1}else console.log('ok',m)};
const cod='abc123def456gh';
const form='PASSKEY=XX&stationtype=GW1100A_V2.3.4&dateutc=2026-12-28+07:00:00&soilmoisture1=31&soilbatt1=1.5&soilmoisture2=22.4&soilbatt2=1.4&model=GW1100A';
let r=await w.fetch(new Request('http://x.workers.dev/e/'+cod,{method:'POST',headers:{'content-type':'application/x-www-form-urlencoded'},body:form}),env);
ok(await r.text()==='OK','responde OK');
let d=JSON.parse(mem.get('s:'+cod));ok(d.c[1].h===31&&d.c[2].h===22.4&&d.c[2].bat===1.4&&d.s[1].length===1&&d.o==='pasarela','guarda 2 canales');
r=await w.fetch(new Request('http://x.workers.dev/e/'+cod,{method:'POST',body:form.replace('=31','=29')}),env);
ok(JSON.parse(mem.get('s:'+cod)).c[1].h===31&&puts===1,'no escribe antes de 4 min');
// simula 5 min después
d=JSON.parse(mem.get('s:'+cod));d.t-=5*60e3;mem.set('s:'+cod,JSON.stringify(d));
await w.fetch(new Request('http://x.workers.dev/e/'+cod,{method:'POST',body:form.replace('=31','=29')}),env);
d=JSON.parse(mem.get('s:'+cod));ok(d.c[1].h===29&&d.s[1].length===2,'segunda lectura en la serie');
r=await w.fetch(new Request('http://x.workers.dev/e/'+cod+'/estado'),env);const e=await r.json();ok(e.recibiendo&&e.sensores===2,'estado '+JSON.stringify(e));
r=await w.fetch(new Request('http://x.workers.dev/e/corto'),env);ok(await r.text()==='OK'&&!mem.has('s:corto'),'código no válido se ignora');
r=await w.fetch(new Request('http://x.workers.dev/lecturas',{method:'POST',headers:{origin:'https://evil.com'},body:'{}'}),env);ok(r.status===403,'origen ajeno 403');
r=await w.fetch(new Request('http://x.workers.dev/lecturas',{method:'POST',headers:{origin:'https://fieldanddata.com','authorization':'Bearer x.y.z'},body:'{}'}),env);ok(r.status===401,'sin sesión 401');
// lectura nube (función interna vía scheduled con fetch simulado)
const real=globalThis.fetch;globalThis.fetch=async u=>new Response(JSON.stringify({code:0,msg:'success',data:{soil_ch1:{soilmoisture:{time:'1',unit:'%',value:'27'}},soil_ch3:{soilmoisture:{value:'40.5'}},battery:{soilmoisture_sensor_ch1:{value:'1.3'}}}}));
const c2='zzz111yyy222xx';mem.set('n:'+c2,JSON.stringify({app:'A',key:'K',mac:'AA:BB:CC:DD:EE:FF'}));mem.set('nube:lista',JSON.stringify([c2]));
await w.scheduled({},env,{});globalThis.fetch=real;
d=JSON.parse(mem.get('s:'+c2));ok(d.c[1].h===27&&d.c[1].bat===1.3&&d.c[3].h===40.5&&d.o==='nube','plan B nube');
