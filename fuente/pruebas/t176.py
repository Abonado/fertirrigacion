"""v238: Soporte FIELD & DATA. Servidor (node: pruebas/datos/prueba-soporte-app.mjs: clave, CORS, alta en panel_soporte, aviso, «mias»,
responder, límite) y la tarjeta «Soporte FIELD & DATA» de Ajustes → General: el encargado pone la clave, cualquiera manda una incidencia,
ve las respuestas de FIELD & DATA y contesta. Un trabajador sin conexión ve que se lo pida al encargado."""
import asyncio, sys, subprocess, json
from playwright.async_api import async_playwright
r = subprocess.run(['node', 'pruebas/datos/prueba-soporte-app.mjs', '../servidor/puente-worker.js'], capture_output=True, text=True, timeout=90)
print(r.stdout[-300:], r.stderr); assert 'errs []' in r.stdout and 'FALLA' not in r.stdout
MOCK = open('mock-firebase.js').read()
CLAVE = 'fd_abcdefghijkmnpqrstuvwx'
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); ctx = await b.new_context(service_workers='block', viewport={'width': 400, 'height': 900}, locale='es-ES', timezone_id='Europe/Madrid')
        pg = await ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        await ctx.route('https://www.gstatic.com/**', lambda r: r.fulfill(content_type='application/javascript', body=MOCK if 'app-compat' in r.request.url else ''))
        await ctx.route('https://api.open-meteo.com/**', lambda r: r.abort())
        # servidor puente simulado (ruta /soporte)
        pedidos = []; casos = []
        async def puente(route):
            q = json.loads(route.request.post_data or '{}'); pedidos.append(q)
            H = {'access-control-allow-origin': '*'}
            if q.get('clave') != CLAVE: return await route.fulfill(status=401, headers=H, content_type='application/json', body='{"error":"clave"}')
            if q['accion'] == 'nueva':
                casos.insert(0, {'id': 'Caso01', 'asunto': q['asunto'], 'estado': 'abierto', 'urgente': q['urgente'], 'creado': '2026-12-01T09:00:00.000Z',
                                 'mensajes': [{'de': 'cliente', 'nombre': q['usuario'], 'cuando': '2026-12-01T09:00:00.000Z', 'texto': q['detalle'] or q['asunto']},
                                              {'de': 'equipo', 'nombre': 'FIELD & DATA', 'cuando': '2026-12-01T09:05:00.000Z', 'texto': 'Lo estamos mirando <b>ya</b>'}]})
                return await route.fulfill(headers=H, content_type='application/json', body=json.dumps({'ok': True, 'id': 'Caso01', 'aviso': True}))
            if q['accion'] == 'mias': return await route.fulfill(headers=H, content_type='application/json', body=json.dumps({'ok': True, 'casos': casos}))
            if q['accion'] == 'responder':
                c = casos[0]; c['mensajes'].append({'de': 'cliente', 'nombre': q['usuario'], 'cuando': '2026-12-01T09:10:00.000Z', 'texto': q['texto']})
                return await route.fulfill(headers=H, content_type='application/json', body=json.dumps({'ok': True, 'caso': c}))
        await ctx.route('https://puente.x/**', puente)
        await pg.goto('http://localhost:8776/'); await pg.evaluate('localStorage.clear()')
        await pg.evaluate("localStorage.setItem('mockfb',JSON.stringify({docs:{},users:{'juanjo.serrano3@gmail.com':'admin123'},cur:null}))")
        await pg.reload(); await pg.wait_for_timeout(600)
        await pg.fill('#nb_em', 'juanjo.serrano3@gmail.com'); await pg.fill('#nb_pw', 'admin123'); await pg.click('#nb_go'); await pg.wait_for_timeout(3500)
        await pg.evaluate("cerrarSplash();st.finca='pinta';st.tab='cuentas';renderAll();st.tab='ajustes';st.ajSec='general';st.ajAb=new Set(['soporte']);renderAll()"); await pg.wait_for_timeout(400)
        ok = lambda c, m: (_ for _ in ()).throw(AssertionError(m)) if not c else None
        toast = lambda: pg.text_content('#toast')
        # 1) en General hay un grupo «Soporte FIELD & DATA»; en Riego no se ve
        v = await pg.evaluate("[...document.querySelectorAll('#main .ajg')].filter(g=>!g.hidden).map(g=>g.querySelector('.ajh b').textContent)"); print(v)
        ok('Soporte FIELD & DATA' in v, v)
        ok(await pg.locator('h3:text-is("Soporte FIELD & DATA")').count() == 1 and await pg.locator('#fd_clave').count() == 1 and await pg.locator('#fd_asunto').count() == 0, 'sin conectar: pide la clave')
        # 2) una clave mal copiada no se guarda; la buena sí (cfg.fd)
        await pg.fill('#fd_url', 'https://puente.x/'); await pg.fill('#fd_clave', 'fd_corta'); await pg.click('[data-fdcon]'); await pg.wait_for_timeout(200)
        ok('cópiala entera' in await toast() and not await pg.evaluate('st.cfg.fd&&st.cfg.fd.clave'), 'clave mala')
        await pg.fill('#fd_clave', CLAVE); await pg.click('[data-fdcon]'); await pg.wait_for_timeout(1200)
        ok(await pg.evaluate('st.cfg.fd') == {'url': 'https://puente.x', 'clave': CLAVE}, await pg.evaluate('JSON.stringify(st.cfg.fd)'))
        ok(await pg.locator('#fd_asunto').count() == 1, 'ya conectada: formulario')
        # 3) sin asunto avisa; con asunto manda todo (urgente, usuario, versión, pantalla de la que venía) y enseña la respuesta del equipo
        await pg.click('[data-fdenv]'); await pg.wait_for_timeout(200); ok('Escribe qué pasa' in await toast(), 'sin asunto'); ok(not pedidos, 'no manda nada')
        await pg.fill('#fd_asunto', 'No se guarda el parte'); await pg.fill('#fd_det', 'Se queda pensando'); await pg.check('#fd_urg'); await pg.click('[data-fdenv]'); await pg.wait_for_timeout(1200)
        n = pedidos[0]; print(n)
        ok(n['accion'] == 'nueva' and n['clave'] == CLAVE and n['urgente'] is True and n['asunto'] == 'No se guarda el parte' and n['detalle'] == 'Se queda pensando', n)
        ok(n['version'] == 'abonado-v255' and n['usuario'] and n['pantalla'] == 'cuentas', n)
        ok(pedidos[1]['accion'] == 'mias', pedidos)
        ok(await pg.input_value('#fd_asunto') == '' and not await pg.is_checked('#fd_urg'), 'formulario limpio')
        L = await pg.text_content('[data-out="fd"]'); print(L[:300])
        ok('No se guarda el parte' in L and 'Recibida' in L and 'Respuesta nueva' in L and 'Lo estamos mirando <b>ya</b>' in L, 'lista con la respuesta (y escapada)')
        ok(await pg.locator('[data-out="fd"] details[open]').count() == 1, 'la recién enviada, abierta')
        # 4) contestar
        await pg.fill('[data-fdtxt="Caso01"]', 'Gracias, ya va'); await pg.click('[data-fdresp="Caso01"]'); await pg.wait_for_timeout(800)
        ok(pedidos[-1]['accion'] == 'responder' and pedidos[-1]['id'] == 'Caso01' and pedidos[-1]['texto'] == 'Gracias, ya va', pedidos[-1])
        ok('Gracias, ya va' in await pg.text_content('[data-out="fd"]') and 'Respuesta enviada' in await toast(), 'respuesta pintada')
        # 5) clave cambiada en el panel → mensaje claro
        await pg.evaluate("st.cfg.fd={url:'https://puente.x',clave:'fd_otraclaveotraclaveotra'};st.fdCasos=null;renderMain()"); await pg.wait_for_timeout(300)
        await pg.click('[data-fdver]'); await pg.wait_for_timeout(800)
        ok('Pide una nueva a FIELD & DATA' in await pg.text_content('[data-out="fd"]'), 'error de clave')
        # 6) un trabajador sin conexión: «pide al encargado»; con conexión puede mandar (no ve la conexión)
        h = await pg.evaluate("(()=>{const u=NUBE.user,ad=u.admin,en=u.encargado;u.admin=false;u.encargado=false;const g=esGestor();const c=st.cfg.fd;st.cfg.fd={};const a=fdHTML();st.cfg.fd=c;const b=fdHTML();u.admin=ad;u.encargado=en;return [a,b,g]})()")
        ok(h[2] is False, 'trabajador'); ok('Pide al encargado' in h[0] and 'fd_clave' not in h[0], h[0][:200]); ok('fd_asunto' in h[1] and 'fd_clave' not in h[1] and 'Desconectar' not in h[1], 'trabajador conectado')
        ok(not errs, str(errs)); print('T176 OK'); print('errs', errs)
        await b.close()
asyncio.run(main())
