"""v254: Ajuste del riego → «En directo · hoy» (Franco, con el uCrop). Con los riegos de hoy (cuándo fue cada uno, el sol que juntó, su
corte y lo que drenó) y el sol que queda, dice cómo acabará el día si no se toca nada y qué lo frena: el reposo mínimo o la radiación
mínima (suelo del corte, Wh/m²). El nº máximo de riegos no se cuenta (barrera de seguridad) ni se recomienda subirlo. Solo recomienda.
Máquina como la de Juanjo: ideal 12 ± 2, control 350, mínima 175, arranque 0, Watios/drenaje 60, 7 min, reposo mínimo 48 min."""
import asyncio, sys, json, datetime
from playwright.async_api import async_playwright
MOCK = open('mock-firebase.js').read()
HOY = datetime.date.today()
def meteo():
    t = [(HOY + datetime.timedelta(days=i)).isoformat() for i in range(-10, 3)]
    hs = [HOY.isoformat() + 'T%02d:00' % h for h in range(24)]
    return json.dumps({'hourly': {'time': hs, 'shortwave_radiation': [300 if 8 <= h <= 16 else 0 for h in range(24)]},
                       'daily': {'time': t, 'shortwave_radiation_sum': [12.0] * len(t), 'temperature_2m_max': [20] * len(t), 'temperature_2m_min': [10] * len(t),
                                 'wind_speed_10m_max': [8] * len(t), 'et0_fao_evapotranspiration': [2.0] * len(t)}})
async def ruta(r):
    if 'api.open-meteo.com' in r.request.url and 'shortwave_radiation_sum,temperature_2m_max' in r.request.url: await r.fulfill(content_type='application/json', body=meteo())
    else: await r.abort()
def ok(c, m=''):
    if not c: print('FALLA', m); sys.exit(1)
# hoy: riegos a las 9:00, 9:55, 10:50 y 11:45 (justo al acabar 7 min + 48 de reposo) con 275 Wh/m² entre riegos y el corte en 200:
# el sol ya estaba juntado antes de acabar el reposo → el reposo frena. 1,2 L por riego en la bandeja, drena el 10 % del día.
SIM = """(async()=>{const T=h=>new Date(hoy()+'T'+h+':00').getTime(),P=[];
  const pts=[['08:59',0,0],['09:01',1,0],['09:56',2,0],['10:51',3,0],['11:46',4,1425-275*0]];
  const racc={'08:59':500,'09:01':500,'09:56':775,'10:51':1050,'11:46':1425};
  for(const[h,act]of pts){const dren=[1,2,3,4].map(n=>({n,act,dU:act?8:null,dH:act?10:null,rU:1.2,rH:act*1.2,drU:0.1,drH:act*0.12,corte:act?200:350,ant:act?200:350,corr:0}));
    P.push({t:T(h),v:{dren,ext:{racc:racc[h]}}})}
  await Store.setCol('lecturas','UCR-FRA_'+hoy(),{dev:'UCR-FRA',nodo:'UCR',cab:'fra',fecha:hoy(),ts:new Date().toISOString(),p:P});
  st.cfg.ajr={...(st.cfg.ajr||{}),fra:{dren:12,pulso:7,ra:350,rb:175,rep:60}};
  st.lec=undefined;lecCargar(true)})()"""
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); errs = []
        ctx = await b.new_context(service_workers='block', viewport={'width': 390, 'height': 844}, locale='es-ES', timezone_id='Europe/Madrid')
        pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)))
        await ctx.route('https://www.gstatic.com/**', lambda r: r.fulfill(content_type='application/javascript', body=MOCK if 'app-compat' in r.request.url else ''))
        await ctx.route('https://api.open-meteo.com/**', ruta)
        await pg.goto('http://localhost:8776/'); await pg.evaluate('localStorage.clear()')
        await pg.evaluate("localStorage.setItem('mockfb',JSON.stringify({docs:{},users:{'juanjo.serrano3@gmail.com':'admin123'},cur:null}))")
        await pg.reload(); await pg.wait_for_timeout(600)
        await pg.fill('#nb_em', 'juanjo.serrano3@gmail.com'); await pg.fill('#nb_pw', 'admin123'); await pg.click('#nb_go'); await pg.wait_for_timeout(3500)
        await pg.evaluate("cerrarSplash();st.finca='pinta';st.cab='fra';st.hist=[];st.tab='ajriego';renderAll()"); await pg.wait_for_timeout(1500)
        await pg.evaluate(SIM); await pg.wait_for_timeout(1500); await pg.evaluate("renderMain()"); await pg.wait_for_timeout(300)
        X = await pg.evaluate("(()=>{const c=cabById('fra'),x=ajdCalc('fra',c.sectores[0]);return {estado:x.estado,frena:x.frena,frenos:x.frenos,porRep:x.porRep,porMin:x.porMin,nec:x.necesita,Dfin:x.Dfin,rep2:x.rep2,R1:x.sol&&x.sol.R1,k:x.sol&&x.sol.k,R:x.R.length}})()")
        print('reposo 60:', X)
        # sol hasta las 11:46 en la previsión = 4,77 h × 300 = 1430 → la máquina mide ≈ 1 vez la previsión; quedan ≈ 4,23 h × 300 ≈ 1270
        ok(X['R'] == 4 and X['frenos'] == 2 and abs(X['k'] - 1) < 0.01 and 1200 < X['R1'] < 1300, X)
        ok(X['estado'] == 'corto' and X['frena'] == 'reposo' and X['porRep'] == 3 and X['porMin'] == 7, X)
        ok(3 < X['nec'] < 4.2 and 0 <= X['Dfin'] < 8 and 45 <= X['rep2'] <= 60, X)
        t = await pg.inner_text('.ajd'); print(t)
        ok('Si no tocas nada' in t and 'reposo mínimo (60 min)' in t and f"Baja el reposo mínimo a {X['rep2']} min" in t, t)
        ok('esperado al reposo con el sol ya juntado' in t, 'cuenta los riegos frenados por el reposo')
        ok('Mañana empieza con la radiación de control' not in t, 'si frena el reposo, no manda cambiar la de control de mañana')
        ok('máximo de riegos' not in t.replace('el máximo de riegos no se cuenta', ''), 'no habla del máximo de riegos (barrera de seguridad)')
        # con 30 min de reposo cabe todo lo que hace falta: la máquina llega sola, no hay que tocar nada
        await pg.evaluate("st.cfg.ajr.fra.rep=30;renderMain()"); await pg.wait_for_timeout(200)
        Y = await pg.evaluate("(()=>{const x=ajdCalc('fra',cabById('fra').sectores[0]);return {estado:x.estado,cabe:x.cabe,corte:x.corteHace}})()"); print('reposo 30:', Y)
        ok(Y['estado'] == 'llega' and Y['cabe'] >= 4 and Y['corte'] >= 175, Y)
        t = await pg.inner_text('.ajd'); ok('Nada: a la máquina le quedan' in t, t)
        # mínima alta (400): con el sol que queda solo junta para 3 riegos → frena la mínima y dice bajarla
        await pg.evaluate("st.cfg.ajr.fra.rb=400;renderMain()"); await pg.wait_for_timeout(200)
        Z = await pg.evaluate("(()=>{const x=ajdCalc('fra',cabById('fra').sectores[0]);return {estado:x.estado,frena:x.frena,rb2:x.rb2,porMin:x.porMin}})()"); print('mínima 400:', Z)
        ok(Z['estado'] == 'corto' and Z['frena'] == 'minima' and Z['porMin'] == 3 and Z['rb2'] is not None and Z['rb2'] < 400, Z)
        t = await pg.inner_text('.ajd'); ok(f"Baja la radiación mínima a {Z['rb2']} Wh/m²" in t, t)
        # los valores de la máquina se pueden poner en «La máquina · todos los sectores»; el máximo de riegos no está
        f = await pg.evaluate("['tol','wd','rarr','rep'].every(k=>document.querySelector('[data-ajr=\"'+k+'\"]:not([data-sec])'))&&!document.querySelector('[data-ajr=\"nmax\"]')"); ok(f, 'campos de la máquina')
        # v255: «Probar el uCrop» ya no está dentro de Ajuste del riego; es un apartado propio del menú de Riego
        r = await pg.evaluate("[document.body.innerText.includes('Probar el uCrop'),!!document.querySelector('#tabs [data-tab=\"ucprueba\"]'),(document.querySelector('#tabs [data-tab=\"ucprueba\"]')||{}).textContent]"); print('probar uCrop:', r)
        ok(r[0] is False and r[1] and 'Probar uCrop' in r[2], r)
        await pg.click('#tabs [data-tab="ucprueba"]'); await pg.wait_for_timeout(300); ok('Probar el uCrop' in await pg.inner_text('#main'), 'el apartado enseña la tarjeta')
        await pg.evaluate("st.tab='ajriego';renderAll()"); await pg.wait_for_timeout(200)
        # un cabezal sin uCrop no enseña el bloque
        await pg.evaluate("st.cab='gas';renderAll()"); await pg.wait_for_timeout(300); ok(not await pg.evaluate("!!document.querySelector('.ajd')"), 'sin uCrop no sale')
        print('errs', errs); await b.close(); sys.exit(1 if errs else 0)
asyncio.run(main())
