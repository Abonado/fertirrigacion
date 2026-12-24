"""v275: pantalla de carga con el paisaje y el logo de FIELD & DATA: dura al menos 3 s, se quita cuando sale la pantalla de entrar
o cuando la app está lista con los datos, se funde y desaparece; con ?diag no sale."""
import asyncio, time
from playwright.async_api import async_playwright
MOCK = open('mock-firebase.js').read()
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for vp, nom in (({'width': 412, 'height': 900}, 'movil'), ({'width': 1366, 'height': 768}, 'pc'), ({'width': 1920, 'height': 1080}, 'pc1080')):
            ctx = await b.new_context(service_workers='block', viewport=vp, locale='es-ES', timezone_id='Europe/Madrid')
            pg = await ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
            await ctx.route('https://www.gstatic.com/**', lambda r: r.fulfill(content_type='application/javascript', body=MOCK if 'app-compat' in r.request.url else ''))
            await ctx.route('https://api.open-meteo.com/**', lambda r: r.abort())
            await pg.goto('http://localhost:8776/'); await pg.evaluate('localStorage.clear()')
            await pg.evaluate("localStorage.setItem('abono.cargaPrueba','1');localStorage.setItem('mockfb',JSON.stringify({docs:{},users:{'juanjo.serrano3@gmail.com':'admin123'},cur:null}))")
            t0 = time.time(); await pg.reload(); await pg.wait_for_timeout(1500)
            assert await pg.locator('#carga').is_visible(), 'debe verse la carga'
            await pg.screenshot(path=f'/tmp/carga-{nom}.png')
            await pg.wait_for_timeout(1000); assert await pg.locator('#carga').count() == 1, 'antes de 3 s sigue'
            await pg.wait_for_function("!document.getElementById('carga')", timeout=8000); t = time.time() - t0; print(nom, 'sin sesión: se quita a los %.1f s' % t)
            assert 3 <= t <= 6.5, t
            await pg.fill('#nb_em', 'juanjo.serrano3@gmail.com'); await pg.fill('#nb_pw', 'admin123'); await pg.click('#nb_go'); await pg.wait_for_timeout(3500)
            # con sesión: espera a que la app esté lista y con los datos
            t0 = time.time(); await pg.reload(); await pg.wait_for_timeout(500); assert await pg.locator('#carga').is_visible()
            await pg.wait_for_function("!document.getElementById('carga')", timeout=16000); t = time.time() - t0
            ok = await pg.evaluate("st.ready&&st.hist!==null"); print(nom, 'con sesión: se quita a los %.1f s, app lista: %s' % (t, ok)); assert ok and 3 <= t <= 10, t
            await pg.goto('http://localhost:8776/?diag'); await pg.wait_for_timeout(500); assert await pg.locator('#carga').count() == 0
            assert not errs, errs; await ctx.close()
        await b.close(); print('OK t199')
asyncio.run(main())
