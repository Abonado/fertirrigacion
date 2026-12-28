"""v284: sensores de humedad Ecowitt conectados. En Ajustes → Sensores y conexiones de riego: servidor, código de la finca,
datos para la pasarela, comprobar si llegan lecturas y nombre de cada canal. En Riego en suelo la humedad llega sola
(«Sensores conectados») con su gráfica y el veredicto."""
import asyncio, json, time
from playwright.async_api import async_playwright
MOCK = open('mock-firebase.js').read()
ADMIN = json.load(open('firebase-config.json'))['admin']
pedidas = []
async def servidor(route):
    rq = route.request; H = {'access-control-allow-origin': '*', 'content-type': 'application/json'}
    if rq.method == 'OPTIONS': return await route.fulfill(status=204, headers={'access-control-allow-origin': '*', 'access-control-allow-headers': 'content-type, authorization', 'access-control-allow-methods': 'POST, OPTIONS'})
    b = json.loads(rq.post_data or '{}'); pedidas.append((rq.url.split('/')[-1], b, rq.headers.get('authorization', '')))
    ahora = int(time.time() * 1000)
    serie1 = [[ahora - i * 300000, 27 - i * 0.02] for i in range(200, -1, -1)]
    serie2 = [[ahora - 120000 - i * 300000, 21.5 + i * 0.01] for i in range(200, -1, -1)]
    if rq.url.endswith('/lecturas'):
        return await route.fulfill(status=200, headers=H, body=json.dumps({'ok': True, 'ahora': ahora, 't': ahora - 120000, 'via': 'pasarela', 'modelo': 'GW1100A', 'nube': False,
            'canales': {'1': {'h': 27, 'bat': 1.5, 't': ahora - 120000, 'serie': serie1}, '2': {'h': 21.5, 'bat': 1.1, 't': ahora - 120000, 'serie': serie2}}}))
    if rq.url.endswith('/nube'):
        return await route.fulfill(status=400, headers=H, body=json.dumps({'error': 'claves'}))
    await route.fulfill(status=404, headers=H, body='{"error":"ruta"}')
def ok(c, m):
    print(('✓ ' if c else '✗ ') + m); assert c, m
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); ctx = await b.new_context(service_workers='block', viewport={'width': 430, 'height': 900}, locale='es-ES', timezone_id='Europe/Madrid')
        pg = await ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        await ctx.route('https://www.gstatic.com/**', lambda r: r.fulfill(content_type='application/javascript', body=MOCK if 'app-compat' in r.request.url else ''))
        await ctx.route('https://api.open-meteo.com/**', lambda r: r.abort())
        await ctx.route('https://sens.prueba.workers.dev/**', servidor)
        await pg.goto('http://localhost:8776/'); await pg.evaluate('localStorage.clear()')
        await pg.evaluate("a=>localStorage.setItem('mockfb',JSON.stringify({docs:{},users:{[a]:'admin123'},cur:null}))", ADMIN)
        await pg.reload(); await pg.wait_for_timeout(600)
        await pg.fill('#nb_em', ADMIN); await pg.fill('#nb_pw', 'admin123'); await pg.click('#nb_go'); await pg.wait_for_timeout(3500)
        await pg.evaluate("cerrarSplash();st.cfg.sens={url:'https://sens.prueba.workers.dev'};st.tab='ajustes';renderAll()"); await pg.wait_for_timeout(500)
        abre = "(()=>{const el=document.getElementById('sens_url');const g=el&&el.closest('.ajg');const h=g&&g.querySelector('.ajh');if(h&&h.getAttribute('aria-expanded')!=='true')h.click()})()"
        await pg.evaluate(abre); await pg.wait_for_timeout(300)
        ok(await pg.locator('#sens_url').count() == 1, 'tarjeta «Sensores de humedad (Ecowitt)» en Ajustes')
        await pg.click('[data-act="sens-cod"]'); await pg.wait_for_timeout(400); await pg.evaluate(abre); await pg.wait_for_timeout(300)
        cod = await pg.evaluate("st.cfg.sens.codigo"); ok(bool(cod) and len(cod) == 14 and cod.isalnum() and cod == cod.lower(), 'código de la finca creado: ' + cod)
        t = await pg.inner_text('#main'); ok('/e/' + cod in t and 'sens.prueba.workers.dev' in t and 'Customized' in t and 'Puerto: 80' in t, 'datos para la pasarela Ecowitt')
        await pg.click('[data-act="sens-prueba"]'); await pg.wait_for_timeout(1200); await pg.evaluate(abre); await pg.wait_for_timeout(300)
        t = await pg.inner_text('#main'); ok('Llegan lecturas' in t and '2 sensores' in t, 'comprobar: llegan lecturas de 2 sensores')
        ok(pedidas and pedidas[-1][1].get('codigo') == cod and pedidas[-1][2].startswith('Bearer '), 'pide con el código y la sesión')
        await pg.fill('#sens_c1', 'Sector 1 · Nave 1'); await pg.dispatch_event('#sens_c1', 'change'); await pg.fill('#sens_c2', 'Sector 2 · Nave 2'); await pg.dispatch_event('#sens_c2', 'change'); await pg.wait_for_timeout(300)
        ok(await pg.evaluate("st.cfg.sens.canales['2']") == 'Sector 2 · Nave 2', 'nombre de cada canal')
        # nube con claves malas → mensaje claro
        await pg.evaluate("document.querySelector('#sens_app').closest('details').open=true"); await pg.fill('#sens_app', 'x'); await pg.fill('#sens_key', 'y'); await pg.fill('#sens_mac', 'zz')
        await pg.click('[data-act="sens-nube"]'); await pg.wait_for_timeout(900); await pg.evaluate(abre)
        ok('Revisa las claves' in await pg.inner_text('#main'), 'nube: error de claves explicado')
        # Riego en suelo
        await pg.evaluate("st.su.tipo='pct';st.tab='suelo';renderAll()"); await pg.wait_for_timeout(1500)
        t = await pg.inner_text('#main'); print(t[:400].replace('\n', ' | '))
        ok('Sensores conectados' in t and 'Sector 1 · Nave 1' in t and 'Sector 2 · Nave 2' in t and '21,5 %' in t, 'Riego en suelo: llegan las dos humedades')
        ok(await pg.evaluate("SU_LIVE.length") == 2 and await pg.evaluate("SU_LIVE[1].lect.length") == 201, 'serie de 24 h')
        ok('baja (1,1 V)' in t, 'avisa de batería baja')
        ok(await pg.locator('#suvivo svg').count() == 2, 'gráfica de cada sensor')
        ok(not errs, 'sin errores: ' + str(errs[:2]))
        print('errs', errs)
        await b.close()
asyncio.run(main())
