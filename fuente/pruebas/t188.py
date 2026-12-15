"""v258: el asistente pregunta antes de responder. Las líneas «[opciones: …]» salen como botones en la última respuesta;
al pulsarlos se escribe la respuesta (1. … / 2. …), se envía y los botones de la respuesta anterior desaparecen."""
import asyncio, sys, json, base64, io
from playwright.async_api import async_playwright
from PIL import Image
MOCK = open('mock-firebase.js').read()
pedidos = []
async def servidor(route):
    rq = route.request
    if rq.method == 'GET': return await route.fulfill(status=200, headers={'access-control-allow-origin': '*', 'content-type': 'application/json'}, body='{"ok": true, "configurado": true, "proveedor": "OpenAI"}')
    if rq.method == 'OPTIONS': return await route.fulfill(status=204, headers={'access-control-allow-origin': '*', 'access-control-allow-headers': 'content-type, authorization', 'access-control-allow-methods': 'POST, OPTIONS'})
    b = json.loads(rq.post_data); pedidos.append(b)
    txt = ('Puede ser falta de calcio o salinidad. Para afinar:\n\n1. ¿Qué parte de la planta lo tiene?\n[opciones: Hojas de abajo | Hojas de arriba | Frutos]\n2. ¿Cuál es la CE del drenaje?\n[opciones: Menos de 4 mS/cm | 4–6 mS/cm | Más de 6 mS/cm]'
           if len(pedidos) == 1 else '**Lo más probable:** salinidad (seguridad media).\n**Qué hacer:**\n1. Sube el drenaje.\n2. Mira la CE mañana.')
    await route.fulfill(status=200, headers={'access-control-allow-origin': '*', 'content-type': 'application/json'}, body=json.dumps({'text': txt, 'modelo': 'claude-sonnet-5-5'}))
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); ctx = await b.new_context(service_workers='block', viewport={'width': 430, 'height': 900}, locale='es-ES', timezone_id='Europe/Madrid')
        pg = await ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        await ctx.route('https://www.gstatic.com/**', lambda r: r.fulfill(content_type='application/javascript', body=MOCK if 'app-compat' in r.request.url else ''))
        await ctx.route('https://api.open-meteo.com/**', lambda r: r.abort())
        await ctx.route('https://ia.prueba.workers.dev/**', servidor)
        await pg.goto('http://localhost:8776/'); await pg.evaluate('localStorage.clear()')
        await pg.evaluate("localStorage.setItem('mockfb',JSON.stringify({docs:{},users:{'juanjo.serrano3@gmail.com':'admin123'},cur:null}))")
        await pg.reload(); await pg.wait_for_timeout(600)
        await pg.fill('#nb_em', 'juanjo.serrano3@gmail.com'); await pg.fill('#nb_pw', 'admin123'); await pg.click('#nb_go'); await pg.wait_for_timeout(3500)
        await pg.evaluate("cerrarSplash();st.finca='pinta';st.cab='gas';st.cfg.iaUrl='https://ia.prueba.workers.dev';st.tab='chatia';renderAll()"); await pg.wait_for_timeout(800)
        await pg.click('[data-ch-sug="0"]'); await pg.wait_for_timeout(1500)
        assert 'falta de calcio' in pedidos[0]['chat'][-1]['text'] or pedidos[0]['chat'][-1]['text'].startswith('Tengo un problema')
        box = await pg.evaluate("document.querySelector('#ch_box').textContent"); print(box[:200])
        assert '[opciones' not in box and await pg.locator('.chops').count() == 2 and await pg.locator('[data-ch-op]').count() == 6
        assert await pg.locator('.chm.ia ol').count() == 2   # las preguntas conservan su número
        await pg.click('[data-ch-op="0"][data-v="Hojas de arriba"]'); await pg.click('[data-ch-op="1"][data-v="Más de 6 mS/cm"]')
        v = await pg.input_value('#ch_txt'); print('respuesta:', repr(v)); assert v == '1. Hojas de arriba\n2. Más de 6 mS/cm'
        assert await pg.get_attribute('[data-ch-op="1"][data-v="Más de 6 mS/cm"]', 'aria-pressed') == 'true'
        await pg.click('[data-act="ch-enviar"]'); await pg.wait_for_timeout(1500)
        assert pedidos[1]['chat'][-1]['text'] == '1. Hojas de arriba\n2. Más de 6 mS/cm' and await pg.locator('.chops').count() == 0
        assert 'salinidad' in await pg.evaluate("document.querySelector('#ch_box').textContent") and await pg.input_value('#ch_txt') == ''
        await pg.screenshot(path='pruebas/salida/t188-chat.png', full_page=True)
        print('errs', errs); await b.close(); sys.exit(1 if errs else 0)
asyncio.run(main())
