"""v239: variante sencilla (VARIANTE=paloma-riego): menú de 5 apartados (Cuentas del día, Rellenar depósitos, Drenajes, Receta, Partes), nada más se puede abrir,
y en Cuentas del día el apartado «Abonos especiales» (dosis por hectárea × hectáreas; al echarlo se apunta en las observaciones del parte).
Además comprueba que la app completa no cambia (no sale el apartado)."""
import asyncio, os, subprocess, time, shutil
from playwright.async_api import async_playwright
env = {**os.environ, 'VARIANTE': 'paloma-riego'}
subprocess.run(['python3', 'build.py'], env=env, check=True, capture_output=True)
subprocess.run(['python3', 'build.py'], check=True, capture_output=True)      # la completa queda como estaba
srv = subprocess.Popen(['python3', '-m', 'http.server', '8777'], cwd='netlify/paloma-riego', stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(1)
MOCK = open('mock-firebase.js').read()
async def entra(ctx, url):
    pg = await ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    await pg.goto(url); await pg.evaluate('localStorage.clear()')
    await pg.evaluate("localStorage.setItem('mockfb',JSON.stringify({docs:{},users:{'juanjo.serrano3@gmail.com':'admin123'},cur:null}))")
    await pg.reload(); await pg.wait_for_timeout(600)
    await pg.fill('#nb_em', 'juanjo.serrano3@gmail.com'); await pg.fill('#nb_pw', 'admin123'); await pg.click('#nb_go'); await pg.wait_for_timeout(3500)
    return pg, errs
def ok(c, m):
    if not c: raise AssertionError(m)
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); ctx = await b.new_context(service_workers='block', viewport={'width': 400, 'height': 900}, locale='es-ES', timezone_id='Europe/Madrid')
        await ctx.route('https://www.gstatic.com/**', lambda r: r.fulfill(content_type='application/javascript', body=MOCK if 'app-compat' in r.request.url else ''))
        await ctx.route('https://api.open-meteo.com/**', lambda r: r.abort())
        pg, errs = await entra(ctx, 'http://localhost:8777/')
        ok(await pg.evaluate('!!window.APP_LITE&&APP_V.endsWith("paloma-riego")'), 'variante cargada')
        await pg.evaluate("cerrarSplash();st.finca='pinta';st.cab='fra';st.tab='cuentas';renderAll()"); await pg.wait_for_timeout(500)
        # 1) menú: 5 apartados + Ajustes (administrador); sin Hoy, Equipo, Almacén, Datos…
        g = await pg.locator('#grupos .grp span').all_inner_texts(); print('menú:', g)
        ok(g == ['Cuentas', 'Rellenar', 'Drenajes', 'Receta', 'Partes', 'Ajustes'], g)
        # 2) lo demás no se abre: ni por el menú ni por un botón con data-tab ni por el atrás
        for t in ['hoy', 'almacen', 'tareas', 'historial', 'mas', 'chatia']: ok(not await pg.evaluate(f"tabPermitida('{t}')"), 'permitida ' + t)
        await pg.evaluate("document.body.insertAdjacentHTML('beforeend','<button id=\"x1\" data-tab=\"almacen\">x</button>')"); await pg.click('#x1'); ok(await pg.evaluate('st.tab') == 'cuentas', 'data-tab ajeno ignorado')
        ok(not await pg.locator('#agbtn').is_visible(), 'sin asistente de voz')
        await pg.click('[data-grupo="partes"]'); await pg.wait_for_timeout(300)
        tb = await pg.locator('#tabs .tab').all_inner_texts(); print('partes:', tb); ok(tb[0] == 'Parte diario' and 'Partes recibidos' in tb, tb)
        for gr, tab in [('drenaje', 'drenaje'), ('receta', 'receta'), ('rellenar', 'rellenar'), ('cuentas', 'cuentas')]:
            await pg.click(f'[data-grupo="{gr}"]'); await pg.wait_for_timeout(250); ok(await pg.evaluate('st.tab') == tab, gr)
        # 2b) Rellenar depósitos, como en la completa: nivel de cada depósito, cm a llenar y «Registrar llenado» (se abre el panel y se cancela)
        await pg.click('[data-grupo="rellenar"]'); await pg.wait_for_timeout(400)
        ok(await pg.locator('h3:text-is("Nivel de los depósitos")').count() == 1 and await pg.locator('[data-out="fill"]').count() == 1, 'rellenar: nivel y cm a llenar')
        await pg.click('[data-act="lf-open"][data-t="llenado"]'); await pg.wait_for_timeout(300); ok(await pg.locator('[data-act="lf-save"]').count() == 1, 'rellenar: panel de llenado')
        await pg.click('[data-act="lf-cancel"]'); await pg.wait_for_timeout(200); ok(await pg.locator('[data-act="lf-save"]').count() == 0, 'rellenar: cancelar')
        await pg.click('[data-grupo="cuentas"]'); await pg.wait_for_timeout(250)
        # 3) Abonos especiales: 1 kg/ha × 6,4 ha = 6,4 kg
        ok(await pg.locator('h3:text-is("Abonos especiales")').count() == 1, 'hay apartado')
        await pg.fill('#espe_p', 'Sulfato de zinc'); await pg.fill('#espe_d', '1'); await pg.fill('#espe_h', '6,4'); await pg.wait_for_timeout(150)
        r = await pg.text_content('[data-out="espe_res"]'); print(r); ok('6,4 kg' in r and '1 kg/ha × 6,4 ha' in r, r)
        await pg.fill('#espe_d', '0,5'); r = await pg.text_content('[data-out="espe_res"]'); ok('3,2 kg' in r, r)
        await pg.select_option('select[data-espef="u"]', 'L'); r = await pg.text_content('[data-out="espe_res"]'); ok('3,2 L' in r, r)
        await pg.select_option('select[data-espef="u"]', 'kg'); await pg.fill('#espe_d', '1')
        await pg.click('[data-act="espe-add"]'); await pg.wait_for_timeout(200)
        ok('Sulfato de zinc' in await pg.text_content('.espe-l') and '6,4 kg' in await pg.text_content('.espe-l'), 'en la lista')
        await pg.fill('#espe_p', ''); await pg.click('[data-act="espe-add"]'); await pg.wait_for_timeout(100); ok('Escribe qué producto' in await pg.text_content('#toast'), 'sin producto')
        # 4) «Ya echado» → pill y línea en las observaciones del parte; sale en Drenajes
        await pg.click('[data-act="espe-hecho"]'); await pg.wait_for_timeout(250)
        LIN = 'Echado: Sulfato de zinc · 6,4 kg (1 kg/ha × 6,4 ha)'
        ok(await pg.evaluate('st.reg.obs.fra') == LIN, await pg.evaluate('JSON.stringify(st.reg.obs)')); ok(await pg.locator('.espe-i .pill.ok').count() == 1, 'pill Echado')
        await pg.click('[data-grupo="drenaje"]'); await pg.wait_for_timeout(300); ok(await pg.input_value('#obs_fra') == LIN, 'observaciones en Drenajes')
        # 5) se guarda con el día y vuelve al recargar; el parte lo lleva
        await pg.evaluate('saveReg()'); await pg.wait_for_timeout(1500); await pg.reload(); await pg.wait_for_timeout(3500)
        await pg.evaluate("cerrarSplash();st.finca='pinta';st.cab='fra';st.tab='cuentas';renderAll()"); await pg.wait_for_timeout(600)
        ok(await pg.evaluate("(st.reg.espe.fra||[]).length") == 1 and await pg.evaluate('st.reg.espe.fra[0].hecho') is True and await pg.evaluate('st.reg.obs.fra') == LIN, 'guardado: ' + await pg.evaluate('JSON.stringify([st.reg.espe,st.reg.obs])'))
        ok(await pg.locator('.espe-i .pill.ok').count() == 1, 'tras recargar sigue echado')
        # 6) deshacer quita la línea de las observaciones sin tocar lo que escribió otra persona
        await pg.evaluate("st.reg.obs.fra='Ojo con la bandeja 2\\n'+st.reg.obs.fra;renderMain()"); await pg.click('[data-act="espe-deshacer"]'); await pg.wait_for_timeout(200)
        ok(await pg.evaluate('st.reg.obs.fra') == 'Ojo con la bandeja 2', await pg.evaluate('JSON.stringify(st.reg.obs.fra)')); ok(await pg.locator('[data-act="espe-hecho"]').count() == 1, 'otra vez pendiente')
        await pg.click('[data-act="espe-quitar"]'); await pg.wait_for_timeout(200); ok(await pg.locator('.espe-i').count() == 0, 'quitar')
        # 7) un trabajador (sin ser gestor) no ve Ajustes
        h = await pg.evaluate("(()=>{const u=NUBE.user,a=u.admin,e=u.encargado;u.admin=false;u.encargado=false;const r=[esGestor(),gruposAct().map(g=>g.id)];u.admin=a;u.encargado=e;return r})()")
        print(h); ok(h[0] is False and 'ajustes' not in h[1] and h[1].length == 5 if False else (h[0] is False and 'ajustes' not in h[1] and len(h[1]) == 5), h)
        ok(not errs, str(errs)); await pg.close()
        # 8) la app completa no cambia: sin apartado, con su menú de siempre
        pg2, errs2 = await entra(ctx, 'http://localhost:8776/')
        await pg2.evaluate("cerrarSplash();st.finca='pinta';st.cab='fra';st.tab='cuentas';renderAll()"); await pg2.wait_for_timeout(500)
        ok(await pg2.evaluate('!window.APP_LITE') and await pg2.locator('h3:text-is("Abonos especiales")').count() == 0, 'completa: sin apartado')
        ok('Hoy' in await pg2.locator('#grupos .grp span').all_inner_texts(), 'completa: con Hoy'); ok(not errs2, str(errs2))
        print('T177 OK'); await b.close(); print('errs []')
try: asyncio.run(main())
finally: srv.kill()
