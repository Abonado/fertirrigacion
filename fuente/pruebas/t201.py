"""v282: cambiar de día es al momento aunque la cobertura sea mala: se enseña lo que ya hay en el dispositivo (lo guardado
en el móvil o el historial cargado) y el servidor se mira por detrás; si trae algo más nuevo, se repinta (si no estás escribiendo).
Antes cada cambio de día esperaba al servidor: con poca cobertura, hasta 4 s. Nube simulada con red simulada."""
import asyncio, time, json
from playwright.async_api import async_playwright
MOCK = open('mock-firebase.js').read()
ADMIN = json.load(open('firebase-config.json'))['admin']
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); ctx = await b.new_context(service_workers='block', viewport={'width': 430, 'height': 1000}, locale='es-ES', timezone_id='Europe/Madrid')
        pg = await ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        await ctx.route('https://www.gstatic.com/**', lambda r: r.fulfill(content_type='application/javascript', body=MOCK if 'app-compat' in r.request.url else ''))
        await ctx.route('https://api.open-meteo.com/**', lambda r: r.abort())
        await pg.goto('http://localhost:8776/'); await pg.evaluate('localStorage.clear()')
        await pg.evaluate("a=>localStorage.setItem('mockfb',JSON.stringify({docs:{},users:{[a]:'admin123'},cur:null}))", ADMIN)
        await pg.reload(); await pg.wait_for_timeout(600)
        await pg.fill('#nb_em', ADMIN); await pg.fill('#nb_pw', 'admin123'); await pg.click('#nb_go'); await pg.wait_for_timeout(3500)
        await pg.evaluate("cerrarSplash();st.finca='pinta';st.cab='gas';st.tab='cuentas';renderAll()")
        d1, d2, d3 = await pg.evaluate("[1,2,3].map(n=>{const d=new Date();d.setDate(d.getDate()-n);return isoD(d)})")
        for d, txt in ((d1, 'apunte de ayer'), (d2, 'apunte de anteayer')):
            await pg.evaluate("([d,t])=>Store.mergeReg(d,{fecha:d,obs:{gas:t},m3:{gas:42}})", [d, txt])
        await pg.evaluate("(async()=>{st.hist=null;await loadHist()})()"); await pg.wait_for_timeout(500)
        # ---- cobertura mala (el servidor tarda 10 s): el día sale al momento ----
        await pg.evaluate("window.__fbRed='lento'")
        for d, txt in ((d1, 'apunte de ayer'), (d2, 'apunte de anteayer'), (d1, 'apunte de ayer')):
            t0 = time.time(); await pg.evaluate("f=>{loadFecha(f)}", d); await pg.wait_for_function("f=>st.fecha===f", arg=d, timeout=3000); dt = time.time() - t0
            obs = await pg.evaluate("(st.reg.obs||{}).gas||''"); print('%s en %.2f s → %s' % (d, dt, obs))
            assert dt < 1.0 and obs == txt, 'cambiar de día no espera al servidor'
        # sin lo guardado en el móvil, del historial cargado
        await pg.evaluate("window.__fbSinCache=true")
        t0 = time.time(); await pg.evaluate("f=>{loadFecha(f)}", d2); await pg.wait_for_function("f=>st.fecha===f", arg=d2, timeout=3000); dt = time.time() - t0
        print('desde el historial: %.2f s' % dt); assert dt < 1.0 and await pg.evaluate("st.reg.obs.gas") == 'apunte de anteayer'
        # un día que no está en ningún sitio: espera al servidor (como antes, con el límite de 4 s de cobertura lenta)
        await pg.evaluate("window.__fbSinCache=false;window.__fbRed='online'")
        await pg.evaluate("f=>{loadFecha(f)}", d3); await pg.wait_for_function("f=>st.fecha===f", arg=d3, timeout=6000)
        assert await pg.evaluate("st.reg.ejemplo") in (True, False)
        # ---- lo que llega del servidor por detrás se enseña si no estás escribiendo ----
        await pg.evaluate("f=>{loadFecha(f)}", d1); await pg.wait_for_function("f=>st.fecha===f", arg=d1)
        await pg.evaluate("(()=>{const s=JSON.parse(localStorage.getItem('mockfb'));for(const k in s.docs)if(k.endsWith('registros/'+st.fecha)){s.docs[k].obs={gas:'lo apuntó otro'};s.docs[k].mod='2099-01-01T00:00:00Z'}localStorage.setItem('mockfb',JSON.stringify(s))})()")
        await pg.evaluate("window.__fbSinCache=true;st.hist=st.hist.map(x=>x)")   # el móvil tiene lo de antes en el historial
        await pg.evaluate("f=>{loadFecha(f)}", d2); await pg.wait_for_function("f=>st.fecha===f", arg=d2)
        await pg.evaluate("f=>{loadFecha(f)}", d1); await pg.wait_for_timeout(800)
        obs = await pg.evaluate("st.reg.obs.gas"); print('tras mirar el servidor:', obs); assert obs == 'lo apuntó otro'
        # y si estás escribiendo, no te lo cambia
        await pg.evaluate("window.__fbRed='lento';window.__fbSinCache=false")   # lo normal: Firestore guarda en el móvil lo leído
        await pg.evaluate("f=>{loadFecha(f)}", d2); await pg.wait_for_function("f=>st.fecha===f", arg=d2)
        await pg.evaluate("st.regMod.add('obs.gas');st.reg.obs.gas='escribiendo';st.dirtyReg=true")
        await pg.wait_for_timeout(500); assert await pg.evaluate("st.reg.obs.gas") == 'escribiendo'
        # con algo apuntado, se guarda y se cambia de día sin esperar los 4 s del servidor en la lectura
        t0 = time.time(); await pg.evaluate("f=>(async()=>{if(st.dirtyReg)await saveReg();await loadFecha(f)})()", d1); dt = time.time() - t0
        print('guardar y cambiar de día con mala cobertura: %.1f s' % dt); assert dt < 3.5 and await pg.evaluate("st.fecha") == d1
        await pg.evaluate("window.__fbRed='online';window.__fbSinCache=false"); await pg.wait_for_timeout(300)
        assert (await pg.evaluate("f=>Store.getReg(f)", d2))['obs']['gas'] == 'escribiendo', 'lo apuntado se ha guardado'
        assert not errs, errs; await b.close(); print('OK t201')
asyncio.run(main())
