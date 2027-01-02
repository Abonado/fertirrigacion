"""v292: variante de Paloma. Botón «Actualizar app» en todas las pantallas (también para quien no es encargado), versión nueva que entra sola sin
perder lo que no está guardado, sin conexión no se borra nada, y en Receta un trabajador puede elegir qué abono manda y añadir uno de la lista."""
import asyncio, functools, http.server, json, os, re, shutil, socketserver, subprocess, sys, threading
from playwright.async_api import async_playwright
MOCK = open('mock-firebase.js').read(); ADMIN = json.load(open('firebase-config.json'))['admin']; DIR = '/tmp/t209-web'; PUERTO = 8781; CAIDO = [False]
subprocess.run(['python3', 'build.py'], env={**os.environ, 'VARIANTE': 'paloma-riego'}, check=True, capture_output=True)
shutil.rmtree(DIR, ignore_errors=True); shutil.copytree('netlify/paloma-riego', DIR)
V0 = int(re.search(r"const C='abonado-v(\d+)", open(DIR + '/sw.js').read()).group(1))
def publica(n):   # simula publicar otra versión
    for f in os.listdir(DIR):
        r = DIR + '/' + f
        if f.endswith(('.html', '.js')):
            t = open(r, encoding='utf-8').read(); t2 = re.sub(r'abonado-v\d+', f'abonado-v{n}', t)
            if t2 != t: open(r, 'w', encoding='utf-8').write(t2)
class H(http.server.SimpleHTTPRequestHandler):
    def do_GET(self):
        if CAIDO[0]: self.connection.close(); return
        return super().do_GET()
    def end_headers(self): self.send_header('Cache-Control', 'no-cache'); super().end_headers()
    def log_message(self, *a): pass
class S(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True; allow_reuse_address = True
    def handle_error(self, *a): pass
def ok(c, m):
    if not c: raise AssertionError(m)
async def entrar(pg, em, pw):
    await pg.fill('#nb_em', em); await pg.fill('#nb_pw', pw); await pg.click('#nb_go'); await pg.wait_for_timeout(3000)
async def controlada(pg):
    for _ in range(60):
        if await pg.evaluate("(async()=>!!navigator.serviceWorker.controller&&!!(await caches.match('./index.html')))()"): return
        await pg.wait_for_timeout(250)
    raise AssertionError('el service worker no controla la página')
ver = lambda pg: pg.evaluate("+/v(\\d+)/.exec(window.APP_V)[1]")
async def espera_ver(pg, n, seg=40):
    for _ in range(seg * 2):
        try:
            if await ver(pg) == n: return True
        except Exception: pass
        await pg.wait_for_timeout(500)
    return False
async def main():
    srv = S(('127.0.0.1', PUERTO), functools.partial(H, directory=DIR)); threading.Thread(target=srv.serve_forever, daemon=True).start()
    async with async_playwright() as p:
        b = await p.chromium.launch(); ctx = await b.new_context(service_workers='allow', viewport={'width': 390, 'height': 844}, locale='es-ES', timezone_id='Europe/Madrid')
        pg = await ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        await ctx.route('https://www.gstatic.com/**', lambda r: r.fulfill(content_type='application/javascript', body=MOCK if 'app-compat' in r.request.url else ''))
        await ctx.route('https://api.open-meteo.com/**', lambda r: r.abort())
        await pg.goto(f'http://127.0.0.1:{PUERTO}/'); await pg.evaluate('localStorage.clear()')
        await pg.evaluate("a=>localStorage.setItem('mockfb',JSON.stringify({docs:{},users:{[a]:'admin123'},cur:null}))", ADMIN)
        await pg.reload(); await pg.wait_for_timeout(800); await entrar(pg, ADMIN, 'admin123')
        # configuración guardada en la nube SIN los abonos nuevos en la lista de productos (como si fuera de una versión vieja)
        await pg.evaluate("(async()=>{const c=clone(st.savedCfg);for(const k of ['cas','nam','cacl'])delete c.productos[k];delete c.mig;for(const b of c.bidones)b.productos=b.productos.filter(x=>!['cas','nam','cacl','kcl','nacl'].includes(x.p)||x.dosis>0);await Store.setConfig(c);await NUBE.alta('Peón','peon@demo.es','peon1234');await NUBE.auth.signOut()})()")
        await pg.wait_for_timeout(1200); await pg.reload(); await pg.wait_for_timeout(1200); await entrar(pg, 'peon@demo.es', 'peon1234')
        await controlada(pg)
        ok(await pg.evaluate('rolDe()') == 'trabajador' and await ver(pg) == V0, 'entra el trabajador')
        # 1) el botón está en todas las pantallas
        for t in ['cuentas', 'rellenar', 'drenaje', 'receta', 'parte', 'partes']:
            await pg.evaluate("t=>{cerrarSplash();st.finca='pinta';st.cab='fra';st.tab=t;renderAll()}", t); await pg.wait_for_timeout(350)
            ok(await pg.locator('#pieact [data-act="app-act"]').is_visible(), 'botón en ' + t); ok(str(V0) in await pg.text_content('#pieact'), 'se ve la versión')
        # 2) receta: manda, añadir, guardar; factores nuevos del incremento
        ok(await pg.evaluate("PRODUCTOS.kno3.ce+'|'+PRODUCTOS.k2so4.ce+'|'+PRODUCTOS.cacl.ce") == '1.27|1.41|2.1', 'factores nuevos')
        bid = await pg.evaluate("(()=>{const b=bidonesDe('fra').find(b=>b.productos.some(x=>x.p==='kno3')&&!['k2so4'].includes(baseDe(b)));return b.id})()")
        await pg.evaluate("st.cab='fra';st.tab='receta';renderAll()"); await pg.wait_for_timeout(400)
        if not await pg.evaluate("b=>bid(b).productos.some(x=>x.p==='k2so4')", bid): await pg.select_option(f'[data-recadd="{bid}"]', 'k2so4'); await pg.wait_for_timeout(300)
        ok(await pg.locator('option[value="__nuevo"]').count() == 0, 'crear abonos nuevos sigue siendo del encargado')
        i = await pg.evaluate("b=>bid(b).productos.findIndex(x=>x.p==='k2so4')", bid)
        await pg.fill(f'#ds_{bid}_{i}', '0,2'); await pg.press(f'#ds_{bid}_{i}', 'Tab'); await pg.wait_for_timeout(300); await pg.evaluate('renderAll()')
        await pg.select_option(f'#kgm_{bid}', 'k2so4'); await pg.wait_for_timeout(300)
        ok(await pg.evaluate("b=>baseDe(bid(b))", bid) == 'k2so4', 'manda el sulfato')
        otro = await pg.evaluate("b=>[...document.querySelector('[data-recadd=\"'+b+'\"]').options].map(o=>o.value).filter(Boolean)[0]", bid)
        await pg.select_option(f'[data-recadd="{bid}"]', otro); await pg.wait_for_timeout(300)
        # mandar la configuración entera (como antes) lo rechazan las reglas en cuanto la app trae un abono nuevo de serie
        ok(await pg.evaluate("Store.setConfig(clone(st.savedCfg)).then(()=>'pasa',e=>'rechazado')") == 'rechazado', 'antes se rechazaba')
        await pg.evaluate('saveCfg()'); await pg.wait_for_timeout(1500)
        g = await pg.evaluate("async b=>{const c=await Store.getConfig(),x=c.bidones.find(y=>y.id===b);return[x.manda,x.productos.map(y=>y.p),st.dirtyCfg,Object.keys(c.productos)]}", bid)
        ok(g[0] == 'k2so4' and otro in g[1] and g[2] is False, 'se guarda en la nube: ' + str(g)); ok('cas' not in g[3], 'un trabajador solo escribe los depósitos')
        # 3) misma versión: lo dice y no recarga
        await pg.evaluate("window.__marca=1"); await pg.click('#pieact [data-act="app-act"]'); await pg.wait_for_timeout(1500)
        ok('Ya tienes la última' in await pg.text_content('body') and await pg.evaluate('window.__marca') == 1, 'misma versión')
        # 4) sin servidor: avisa, no borra nada y la app sigue abriendo
        CAIDO[0] = True; await pg.click('#pieact [data-act="app-act"]'); await pg.wait_for_timeout(1500)
        ok('Sin conexión con el servidor' in await pg.text_content('body'), 'aviso sin conexión'); ok(len(await pg.evaluate('caches.keys()')) >= 1, 'no borra lo guardado')
        await pg.reload(); await pg.wait_for_timeout(2500); ok(await ver(pg) == V0, 'sigue abriendo sin servidor'); CAIDO[0] = False
        # 5) versión nueva: el botón la pone
        await pg.reload(); await pg.wait_for_timeout(2500); await pg.evaluate("cerrarSplash();st.finca='pinta';st.cab='fra';st.tab='cuentas';renderAll()"); await pg.wait_for_timeout(400)
        publica(V0 + 1); await pg.click('#pieact [data-act="app-act"]')
        ok(await espera_ver(pg, V0 + 1), 'el botón actualiza'); print('botón: pasa a', V0 + 1)
        # 6) versión nueva con cambios sin guardar: sale el aviso, no se recarga; al guardar entra sola
        await pg.wait_for_timeout(3000); await controlada(pg); await pg.evaluate("cerrarSplash();st.finca='pinta';st.cab='fra';st.tab='cuentas';renderAll();st.dirtyReg=true;window.__marca=2")
        publica(V0 + 2); await pg.evaluate('miraVersion()')
        for _ in range(40):
            if await pg.locator('#nuevaver').count(): break
            await pg.wait_for_timeout(500)
        ok(await pg.locator('#nuevaver').count() == 1 and await pg.evaluate('window.__marca') == 2, 'aviso sin recargar')
        await pg.wait_for_timeout(4000); ok(await pg.evaluate('window.__marca') == 2, 'no recarga con cambios sin guardar')
        await pg.evaluate("st.dirtyReg=false"); ok(await espera_ver(pg, V0 + 2), 'entra sola al guardar'); print('sola: pasa a', V0 + 2)
        # 7) sin nada pendiente entra sola sin tocar nada; no toca lo guardado de la otra app
        await pg.wait_for_timeout(3000); await controlada(pg); await pg.evaluate("caches.open('abonado-v1')"); publica(V0 + 3); await pg.evaluate('miraVersion()')
        ok(await espera_ver(pg, V0 + 3), 'entra sola'); await pg.wait_for_timeout(1500); ks = await pg.evaluate('caches.keys()'); print(ks)
        ok('abonado-v1' in ks and len(ks) == 2, 'solo borra lo suyo: ' + str(ks))
        ok(await pg.evaluate("NUBE.user&&NUBE.user.email") == 'peon@demo.es', 'sigue con la sesión abierta')
        # 8) página de rescate
        ok(os.path.exists(DIR + '/arreglar/index.html') and '../riego/' not in open(DIR + '/arreglar/index.html').read(), 'página de rescate')
        print('errs', errs); await b.close()
    srv.shutdown(); sys.exit(1 if errs else 0)
asyncio.run(main())
