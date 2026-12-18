"""v249/v250: Riesgo de plagas y enfermedades por sector (fase de pruebas, solo el administrador). Desde v250 es un apartado propio «Plagas» en el menú de Riego.
Con el clima por hora del uCrop (noches con humedad > 90 %), el drenaje, la receta, las trampas de «Plagas» y los datos del sector salen
los semáforos de cada problema con su motivo, qué hacer (sin productos fitosanitarios), la regla y los datos. Se guarda el día (y los días
pasados que falten) con la regla y los datos, se marca lo visto en campo, se avisa por Telegram al pasar a rojo, y un encargado no lo ve."""
import asyncio, sys, re
from playwright.async_api import async_playwright
MOCK = open('mock-firebase.js').read()
def ok(c, m=''):
    if not c: print('FALLA', m); sys.exit(1)
# 3 días de lecturas del uCrop de Gasolinera (6 compartimentos, cada 30 min): noches de 18 a 10 h a 95 % y 17 °C, días a 60 % y 24 °C
SIM = """(async()=>{const d=n=>plAdd(hoy(),n),P=f=>{const o=[],ini=new Date(f+'T00:00:00').getTime();for(let m=0;m<24*60;m+=30){const h=m/60,noche=h>=18||h<10,t=ini+m*60e3;if(t>Date.now())break;o.push({t,v:{ta:noche?17:24,hr:noche?95:60,vent:[10]}})}return o};
  for(let n=1;n<=6;n++)for(const k of [-2,-1,0]){const f=d(k),p=P(f);await Store.setCol('lecturas','UC-GAS-'+n+'_'+f,{dev:'UC-GAS-'+n,nodo:'UC',cab:'gas',comp:n,fecha:f,ts:new Date(p[p.length-1].t).toISOString(),p})}
  const reg=(k,o)=>({fecha:d(k),min:{gas_s3:10},dren:{gas_b3_1:o.D*10*209/100},ceD:{gas_b3_1:o.ce},trampa:o.tr||{}});
  st.hist=[reg(-4,{D:40,ce:7.5}),reg(-3,{D:41,ce:7.4}),reg(-2,{D:42,ce:7.6}),reg(-1,{D:43,ce:7.7,tr:{'gas:n2':{mb:70,tuta:3},'gas:n3':{tri:5}}}),reg(-8,{D:24,ce:5,tr:{'gas:n2':{mb:10,tuta:0}}})];
  st.lec=undefined;st.rg.hist=null;st.rg.dia={};lecCargar(true);rgCargar()})()"""
PROHIBIDO = re.compile(r'fungicida|insecticida|acaricida|trata con|aplica |pulveriza|materia activa|azufre|cobre|abamectina|spinosad', re.I)
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); ctx = await b.new_context(service_workers='block', viewport={'width': 430, 'height': 1000}, locale='es-ES', timezone_id='Europe/Madrid')
        pg = await ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        await ctx.route('https://www.gstatic.com/**', lambda r: r.fulfill(content_type='application/javascript', body=MOCK if 'app-compat' in r.request.url else ''))
        await ctx.route('https://api.open-meteo.com/**', lambda r: r.abort())
        await pg.goto('http://localhost:8776/'); await pg.evaluate('localStorage.clear()')
        await pg.evaluate("localStorage.setItem('mockfb',JSON.stringify({docs:{},users:{'juanjo.serrano3@gmail.com':'admin123'},cur:null}))")
        await pg.reload(); await pg.wait_for_timeout(600)
        await pg.fill('#nb_em', 'juanjo.serrano3@gmail.com'); await pg.fill('#nb_pw', 'admin123'); await pg.click('#nb_go'); await pg.wait_for_timeout(3500)
        # Telegram: se captura lo que se mandaría al servidor de avisos
        await pg.evaluate("window.__tg=[];st.cfg.avisosUrl='https://avisos.test';pushApi=async(r,b)=>{if(b&&String(b.id||'').startsWith('rg-'))window.__tg.push([r,b]);return{ok:true}}")
        await pg.evaluate("cerrarSplash();st.finca='pinta';st.cab='gas';st.tab='riesgo';renderAll()"); await pg.wait_for_timeout(1500)
        ok(await pg.evaluate("tabPermitida('riesgo')"), 'el administrador lo ve')
        m = await pg.evaluate("(()=>{const b=document.querySelector('#tabs [data-tab=\"riesgo\"]');return [b&&b.textContent.trim(),b&&b.getAttribute('aria-selected'),!!document.querySelector('.mfsel'),!!document.querySelector('.mfsel [data-tab=\"riesgo\"]')]})()")
        print('menú:', m); ok(m[0] == 'Riesgo' and m[1] == 'true' and not m[2] and not m[3] and await pg.evaluate("grupoDe('riesgo').id") == 'plagas', 'pestaña «Riesgo» dentro del apartado Plagas del menú de abajo')
        await pg.evaluate(SIM); await pg.wait_for_timeout(2500)
        R = await pg.evaluate("Object.fromEntries(cabById('gas').sectores.map(s=>[s.id,rgEval('gas',s,hoy())]))")
        for sid, L in R.items():
            print(sid, ' | '.join(f"{r['id']}={r['n']}" for r in L))
        s3 = {r['id']: r for r in R['gas_s3']}
        ok(s3['bot']['n'] == 2 and 'h seguidas con humedad > 90 %' in s3['bot']['m'], s3['bot'])
        ok(s3['mil']['n'] == 2, s3['mil'])
        ok(s3['bot']['d']['h'] >= 9 and 'Ventila al amanecer' in s3['bot']['q'] and 'técnico' in s3['bot']['q'], s3['bot'])
        ok(s3['ara']['n'] == 0 and s3['oid']['n'] == 0, (s3['ara'], s3['oid']))
        ok(s3["raiz"]["n"] == 1 and s3['raiz']['d']['dias'] == 4, s3['raiz'])
        ok(s3['deb']['n'] == 2 and 'CE de drenaje' in s3['deb']['m'], s3['deb'])
        ok(s3['mb']['n'] == 2 and s3['mb']['d']['trampa'] == 70, s3['mb'])
        ok(s3['tuta']['d']['gd'] and s3['tuta']['d']['gd'] > 0 and s3['tuta']['n'] == (2 if s3['tuta']['d']['diasGen'] is not None and s3['tuta']['d']['diasGen'] <= 7 else 1), s3['tuta'])
        ok(s3['tri']['n'] == 0, s3['tri'])
        # sin productos fitosanitarios en ningún texto
        txt = ' '.join((r['q'] or '') + ' ' + r['m'] + ' ' + r['r'] for L in R.values() for r in L)
        ok(not PROHIBIDO.search(txt), 'recomienda productos: ' + str(PROHIBIDO.search(txt)))
        # coco reutilizado: hongos de raíz sube a alto
        await pg.evaluate("st.cfg.riesgo={sec:{gas_s3:{sus:'coco',reu:true}}};st.rg.dia={}")
        n = await pg.evaluate("rgEval('gas',cabById('gas').sectores.find(s=>s.id==='gas_s3'),hoy()).find(r=>r.id==='raiz').n"); ok(n == 2, 'coco reutilizado sube a alto')
        # umbral editable: con 20 h seguidas como «alto», botritis se queda en medio (sin exceso de N, ni DPV, ni dos noches)
        await pg.evaluate("st.cfg.riesgo.u={botHRojo:20};st.rg.dia={}")
        b2 = await pg.evaluate("rgEval('gas',cabById('gas').sectores[0],hoy()).find(r=>r.id==='bot')"); print('bot con umbral 20 h:', b2['n'], b2['m']); ok(b2['n'] == 2 and 'dos noches seguidas' in b2['m'], b2)
        await pg.evaluate("st.cfg.riesgo.u={};st.rg.dia={};st.rg.firma={};st.rg.rel={};renderMain()"); await pg.wait_for_timeout(2500)
        # pantalla
        sc = await pg.evaluate("[document.querySelectorAll('.rgsum tr.rgrow').length,document.querySelectorAll('.plr li').length,!!document.querySelector('svg.ucvg'),document.body.innerText.includes('Real Decreto 1311/2012')]")
        print('pantalla:', sc); ok(sc[0] == 2 and sc[1] == 9 and sc[2] and sc[3], sc)
        await pg.click('.rgsum tr[data-rgs="gas_s4"]'); await pg.wait_for_timeout(300)
        ok(await pg.evaluate("st.rg.sid==='gas_s4'"), 'cambia de sector')
        # se guarda hoy y se rellenan los días pasados, con regla y datos
        docs = await pg.evaluate("(async()=>{const l=await Store.listCol('riesgo',100);return l.map(d=>({id:d.id,f:d.fecha,p:d.parcial,av:d.sec.gas_s3.av.find(a=>a.id==='bot'),cl:!!(d.sec.gas_s3.cl&&d.sec.gas_s3.cl.T)}))})()")
        print('guardados:', [(d['id'], d['av']['n']) for d in docs])
        hoyd = await pg.evaluate("hoy()"); ayer = await pg.evaluate("plAdd(hoy(),-1)")
        dh = next((d for d in docs if d['f'] == hoyd), None); da = next((d for d in docs if d['f'] == ayer), None)
        ok(dh and dh['p'] and dh['av']['n'] == 2 and dh['av']['r'] and dh['av']['d']['h'] >= 9 and dh['cl'], dh)
        ok(da and not da['p'] and da['av']['n'] == 2, da)
        # visto en campo: «Sí» en el aviso de ayer de botritis (sector 4)
        sel = f'[data-rgrev="1"][data-f="{ayer}"][data-p="bot"]'
        ok(await pg.evaluate(f"!!document.querySelector('{sel}')"), 'pregunta si se vio')
        await pg.click(sel); await pg.wait_for_timeout(600)
        rev = await pg.evaluate(f"(async()=>(await Store.listCol('riesgo',100)).find(d=>d.fecha==='{ayer}').rev)()"); print('rev:', rev); ok(rev.get('gas_s4:bot') == 1, rev)
        cal = await pg.evaluate("rgCalib('gas').bot"); print('calibración botritis:', cal); ok(cal['si'] == 1 and cal['a'] >= 2, cal)
        # Telegram al pasar a rojo, a los administradores, una vez por día y combinación
        tg0 = await pg.evaluate("window.__tg.length"); ok(tg0 == 0, 'sin activar no avisa')
        await pg.evaluate("st.cfg.riesgo={...st.cfg.riesgo,tg:true};renderMain()"); await pg.wait_for_timeout(500)
        tg = await pg.evaluate("window.__tg"); print('telegram:', [(x[0], x[1]['titulo'], x[1]['para']) for x in tg])
        ok(len(tg) == 2 and all(x[0] == 'programar' and 'Riesgo ALTO' in x[1]['titulo'] and 'juanjo.serrano3@gmail.com' in x[1]['para'] for x in tg), tg)
        await pg.evaluate("renderMain()"); await pg.wait_for_timeout(300); ok(await pg.evaluate("window.__tg.length") == 2, 'no repite')
        # umbrales: solo se guardan con «Guardar receta y ajustes»
        await pg.click('[data-rgact="aj"]'); await pg.wait_for_timeout(200)
        await pg.fill('#rgu_botH', '7'); await pg.wait_for_timeout(200)
        ok(await pg.evaluate("rgU().botH===7&&st.dirtyCfg"), 'umbral editable')
        # un encargado no lo ve
        r = await pg.evaluate("NUBE.user.admin=false;NUBE.user.encargado=true;st.tab='riesgo';renderAll();[tabPermitida('riesgo'),st.tab,!!document.querySelector('#tabs [data-tab=\"riesgo\"]'),vRiesgo()]")
        print('encargado:', r[:3]); ok(r[0] is False and r[1] != 'riesgo' and not r[2] and r[3] == '', r[:3])
        print('errs', errs); await b.close(); sys.exit(1 if errs else 0)
asyncio.run(main())
