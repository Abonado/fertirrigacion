"""v280: tope de IA al mes por persona. El administrador elige «IA al mes» de cada persona en Usuarios y acceso
(General, Sin límite, Sin IA o un número; se guarda en info[email].ia); el chat dice cuántas consultas quedan
y, al acabarse, un mensaje claro."""
import asyncio, json
from playwright.async_api import async_playwright
MOCK = open('mock-firebase.js').read()
ADMIN = json.load(open('firebase-config.json'))['admin']
estado = {'quedan': 2}
async def servidor(route):
    rq = route.request
    if rq.method == 'GET': return await route.fulfill(status=200, headers={'access-control-allow-origin': '*', 'content-type': 'application/json'}, body='{"ok": true, "configurado": true, "proveedor": "Claude"}')
    if rq.method == 'OPTIONS': return await route.fulfill(status=204, headers={'access-control-allow-origin': '*', 'access-control-allow-headers': 'content-type, authorization', 'access-control-allow-methods': 'POST, OPTIONS'})
    if estado['quedan'] < 0: return await route.fulfill(status=429, headers={'access-control-allow-origin': '*', 'content-type': 'application/json'}, body=json.dumps({'error': 'limite_mes', 'limite': 3}))
    q = estado['quedan']; estado['quedan'] -= 1
    await route.fulfill(status=200, headers={'access-control-allow-origin': '*', 'content-type': 'application/json'}, body=json.dumps({'text': 'Respuesta.', 'modelo': 'claude-opus-5-5', 'quedan': q, 'limite': 3}))
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); ctx = await b.new_context(service_workers='block', viewport={'width': 430, 'height': 900}, locale='es-ES', timezone_id='Europe/Madrid')
        pg = await ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        await ctx.route('https://www.gstatic.com/**', lambda r: r.fulfill(content_type='application/javascript', body=MOCK if 'app-compat' in r.request.url else ''))
        await ctx.route('https://api.open-meteo.com/**', lambda r: r.abort())
        await ctx.route('https://ia.prueba.workers.dev/**', servidor)
        await pg.goto('http://localhost:8776/'); await pg.evaluate('localStorage.clear()')
        await pg.evaluate("a=>localStorage.setItem('mockfb',JSON.stringify({docs:{},users:{[a]:'admin123'},cur:null}))", ADMIN)
        await pg.reload(); await pg.wait_for_timeout(600)
        await pg.fill('#nb_em', ADMIN); await pg.fill('#nb_pw', 'admin123'); await pg.click('#nb_go'); await pg.wait_for_timeout(3500)
        await pg.evaluate("cerrarSplash();st.cfg.iaUrl='https://ia.prueba.workers.dev'")
        # alta de una clienta y su tope
        await pg.evaluate("(async()=>{await NUBE.alta('Lucía','lucia@cliente.es','secreto1')})()"); await pg.wait_for_timeout(800)
        await pg.evaluate("st.tab='ajustes';st.ajSec='general';renderAll()"); await pg.wait_for_timeout(600)
        ab = "(()=>{const g=document.querySelector('select.nu-ia').closest('.ajg');const h=g&&g.querySelector('.ajh');if(h&&h.getAttribute('aria-expanded')!=='true')h.click()})()"
        await pg.evaluate(ab); await pg.wait_for_timeout(400)
        sel = pg.locator('select.nu-ia[data-em="lucia@cliente.es"]'); assert await sel.count() == 1, 'falta «IA al mes»'
        assert await sel.input_value() == '', 'por defecto: General'
        await sel.select_option('300'); await pg.wait_for_timeout(1200)
        inf = await pg.evaluate("NUBE.acc.info['lucia@cliente.es']"); print('guardado', inf); assert inf.get('ia') == 300 and inf.get('nombre') == 'Lucía'
        await pg.evaluate(ab); await pg.wait_for_timeout(300); await pg.locator('select.nu-ia[data-em="lucia@cliente.es"]').select_option('-1'); await pg.wait_for_timeout(1000)
        assert await pg.evaluate("NUBE.acc.info['lucia@cliente.es'].ia") == -1
        await pg.evaluate(ab); await pg.wait_for_timeout(300); await pg.locator('select.nu-ia[data-em="lucia@cliente.es"]').select_option(''); await pg.wait_for_timeout(1000)
        assert 'ia' not in await pg.evaluate("NUBE.acc.info['lucia@cliente.es']"), 'General quita el tope propio'
        # chat: cuántas quedan y mensaje al acabarse
        await pg.evaluate("st.tab='chatia';renderAll()"); await pg.wait_for_timeout(500)
        for i in range(3):
            await pg.fill('#ch_txt', 'hola ' + str(i)); await pg.click('[data-act="ch-enviar"]'); await pg.wait_for_timeout(1200)
        t = await pg.inner_text('#main'); assert 'te quedan 0 consultas este mes' in t, t[:300]; print('quedan: ok')
        assert 'con Claude Opus 5.5' in t, 'debe decir con qué modelo analiza'; print('modelo: ok')
        await pg.fill('#ch_txt', 'otra'); await pg.click('[data-act="ch-enviar"]'); await pg.wait_for_timeout(600)
        t = await pg.inner_text('body'); assert 'Has gastado tus consultas de IA de este mes (3)' in t, 'falta el aviso'; print('aviso: ok')
        assert not errs, errs; await b.close(); print('OK t200')
asyncio.run(main())
