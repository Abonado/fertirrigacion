"""La app abre con lo guardado aunque el servidor no conteste (bloqueos de Cloudflare en los partidos, cobertura mala):
el service worker sirve la página y sus archivos desde la caché al momento; Firebase y los datos siguen funcionando.
Servidor propio que, con el archivo /tmp/t192-bloqueo, deja colgadas todas las peticiones (como un bloqueo que no responde)."""
import asyncio, sys, os, threading, time, http.server, socketserver, functools
from playwright.async_api import async_playwright
MOCK = open('mock-firebase.js').read()
RAIZ = os.path.abspath('netlify/abonado'); BLOQ = '/tmp/t192-bloqueo'; PUERTO = 8779
class H(http.server.SimpleHTTPRequestHandler):
    def do_GET(self):
        if os.path.exists(BLOQ): time.sleep(40); return
        if self.path.split('?')[0].endswith('/index.html'):   # como Cloudflare Pages
            self.send_response(308); self.send_header('Location', self.path.split('?')[0][:-10] or '/'); self.end_headers(); return
        return super().do_GET()
    def log_message(self, *a): pass
class S(socketserver.ThreadingMixIn, http.server.HTTPServer): daemon_threads = True; allow_reuse_address = True
async def main():
    if os.path.exists(BLOQ): os.remove(BLOQ)
    srv = S(('127.0.0.1', PUERTO), functools.partial(H, directory=RAIZ)); threading.Thread(target=srv.serve_forever, daemon=True).start()
    async with async_playwright() as p:
        b = await p.chromium.launch(); ctx = await b.new_context(service_workers='allow', viewport={'width': 390, 'height': 844}, locale='es-ES', timezone_id='Europe/Madrid')
        pg = await ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        await ctx.route('https://www.gstatic.com/**', lambda r: r.fulfill(content_type='application/javascript', body=MOCK if 'app-compat' in r.request.url else ''))
        await ctx.route('https://api.open-meteo.com/**', lambda r: r.abort())
        url = f'http://127.0.0.1:{PUERTO}/'
        await pg.goto(url); await pg.evaluate('localStorage.clear()')
        await pg.evaluate("localStorage.setItem('mockfb',JSON.stringify({docs:{},users:{'juanjo.serrano3@gmail.com':'admin123'},cur:null}))")
        await pg.reload(); await pg.wait_for_timeout(800)
        await pg.fill('#nb_em', 'juanjo.serrano3@gmail.com'); await pg.fill('#nb_pw', 'admin123'); await pg.click('#nb_go'); await pg.wait_for_timeout(3000)
        # esperar a que el service worker controle la página y tenga la versión guardada
        for _ in range(40):
            ok = await pg.evaluate("(async()=>!!navigator.serviceWorker.controller&&!!(await caches.match('./index.html'))&&!!(await caches.match('./nube.js')))()")
            if ok: break
            await pg.wait_for_timeout(250)
        assert ok, 'el service worker no guardó la app'
        await pg.reload(); await pg.wait_for_timeout(1500)   # segunda carga ya controlada por el service worker
        # bloqueo: el servidor deja de contestar
        open(BLOQ, 'w').close()
        t0 = time.time()
        await pg.reload(wait_until='domcontentloaded', timeout=15000)
        await pg.wait_for_function("document.body&&document.body.innerText.includes('Juanjo')", timeout=8000)
        dt = time.time() - t0; print(f'con el servidor bloqueado la app abre en {dt:.1f} s')
        assert dt < 6, dt
        # se puede trabajar: abrir Cuentas del día y Mantenimiento
        await pg.evaluate("cerrarSplash();st.finca='pinta';st.cab='gas';st.tab='cuentas';renderAll()"); await pg.wait_for_timeout(600)
        assert await pg.locator('#main').count() == 1 and len(await pg.text_content('#main')) > 50
        await pg.evaluate("st.tab='mant';renderAll()"); await pg.wait_for_timeout(600)
        assert 'Revisiones' in await pg.text_content('#main')
        # una librería que se carga al usarla (qrcode.js) ya guardada no depende del servidor
        print('errs', errs); await b.close()
    os.remove(BLOQ); srv.shutdown()
    sys.exit(1 if errs else 0)
asyncio.run(main())
