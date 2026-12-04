"""v246: Receta → «Qué recibe la planta»: lo que lleva cada m³ de riego con la receta (ppm y mmol/L, de dónde viene), las cuentas
paso a paso de cada producto y el simulador «Subir o bajar un nutriente», que recomienda el producto (potasio sin nitrógeno →
sulfato potásico; fósforo con pH alto → ácido fosfórico), calcula la dosis nueva, los kg del depósito y lo que cambia de paso,
y lo pasa a la receta sin guardar. No se puede bajar por debajo de 0.
v247: de momento solo lo ve el administrador."""
import asyncio, sys
from playwright.async_api import async_playwright
MOCK = open('mock-firebase.js').read()
def ok(c, m=''):
    if not c: print('FALLA', m); sys.exit(1)
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); ctx = await b.new_context(service_workers='block', viewport={'width': 1366, 'height': 900}, locale='es-ES')
        pg = await ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        await ctx.route('https://www.gstatic.com/**', lambda r: r.fulfill(content_type='application/javascript', body=MOCK if 'app-compat' in r.request.url else ''))
        await ctx.route('https://api.open-meteo.com/**', lambda r: r.abort()); await ctx.route('https://archive-api.open-meteo.com/**', lambda r: r.abort())
        await pg.goto('http://localhost:8776/'); await pg.evaluate('localStorage.clear()')
        await pg.evaluate("localStorage.setItem('mockfb',JSON.stringify({docs:{},users:{'juanjo.serrano3@gmail.com':'admin123'},cur:null}))")
        await pg.reload(); await pg.wait_for_timeout(700)
        await pg.fill('#nb_em', 'juanjo.serrano3@gmail.com'); await pg.fill('#nb_pw', 'admin123'); await pg.click('#nb_go'); await pg.wait_for_timeout(3500)
        await pg.evaluate("cerrarSplash&&cerrarSplash();st.finca='pinta';st.cab='fra';st.tab='receta';renderAll()"); await pg.wait_for_timeout(500)
        # 1) la tarjeta y los totales (receta de serie de Franco: nitrato potásico 35, sulfato 25, monopotásico 5 g/hL)
        ok(await pg.locator('#pl_card h3:text-is("Qué recibe la planta")').count() == 1, 'tarjeta')
        K = await pg.evaluate("plTotal('fra').T.K"); ok(abs(K - (35*3.82 + 25*4.23 + 5*2.82)) < 0.01, f'K {K}')
        N = await pg.evaluate("plTotal('fra').T.N"); ok(N > 47.25, f'N con nitrato, solución cálcica y nítrico {N}')
        tx = await pg.text_content('#pl_card'); ok('Magnesio' in tx and 'tiene que venir del agua' in tx, 'avisa del magnesio')
        await pg.click('#pl_card details summary'); await pg.wait_for_timeout(200)
        cu = await pg.text_content('[data-out="pl_cuentas"]'); ok('35 g/hL × 10 = 350 g' in cu and '38,2 %' in cu and 'por cada 1000 L' in cu, cu[:300])
        # 2) simulador: +0,5 mmol/L de potasio → sulfato potásico (sin nitrógeno), 25 → 29,6 g/hL
        res = await pg.text_content('[data-out="pl_res"]')
        ok('Sulfato potásico: 25 → 29,6 g/hL' in res, res[:300]); ok('sin meter nitrógeno' in res, 'explica por qué')
        ok('19,6 ppm' in res and '4,23 ppm' in res and '4,60 g/hL más' in res, 'cuenta paso a paso')
        ok(await pg.locator('[data-plp="kcl"]').count() == 0, 'no propone cloruro potásico sin usarse'); ok('CE del riego' in res, 'CE')
        # escribir otra cantidad recalcula sin perder el campo
        await pg.fill('#pl_v', '1'); await pg.wait_for_timeout(200)
        ok(await pg.evaluate("document.activeElement&&document.activeElement.id") == 'pl_v', 'el campo sigue activo')
        ok('25 → 34,2 g/hL' in await pg.text_content('[data-out="pl_res"]'), 'recalcula con 1 mmol')
        # elegir nitrato potásico: sube también el nitrógeno
        await pg.click('[data-plp="kno3"]'); await pg.wait_for_timeout(200)
        res = await pg.text_content('[data-out="pl_res"]'); ok('Nitrato potásico: 35 →' in res and 'nitrógeno +' in res, res[:300])
        ok('el recomendado es Sulfato potásico' in res, 'dice cuál era el recomendado')
        # nitrato potásico manda en el depósito: sus kg por 1000 L no cambian
        ok('es el que manda' in res, 'explica el producto principal')
        # 3) pasar a la receta: cambia la dosis y queda sin guardar
        await pg.click('[data-plp="k2so4"]'); await pg.fill('#pl_v', '0,5'); await pg.wait_for_timeout(200)
        await pg.click('[data-act="pl-aplicar"]'); await pg.wait_for_timeout(400)
        d = await pg.evaluate("bidonesDe('fra').find(b=>b.principal==='kno3').productos.find(x=>x.p==='k2so4').dosis")
        ok(abs(d - 29.6) < 1e-9, f'dosis {d}'); ok(await pg.evaluate('st.dirtyCfg'), 'sin guardar'); ok(await pg.locator('#savebar').is_visible(), 'barra de guardar')
        # 4) fósforo con pH de salida alto → ácido fosfórico
        await pg.evaluate("st.reg.phS=st.reg.phS||{};st.reg.phS.fra=6.8"); await pg.click('[data-pln="P"]'); await pg.wait_for_timeout(200)
        res = await pg.text_content('[data-out="pl_res"]'); ok('Ácido fosfórico:' in res and '6,8' in res, res[:300])
        await pg.evaluate("st.reg.phS.fra=5.8"); await pg.click('[data-pln="P"]'); await pg.wait_for_timeout(200)
        ok('fosfato monopotásico aporta fósforo sin acidificar' in (await pg.text_content('[data-out="pl_res"]')).lower(), 'pH bien → monopotásico')
        # 5) hierro en ppm y no baja de 0
        await pg.click('[data-pln="Fe"]'); await pg.fill('#pl_v', '-100'); await pg.wait_for_timeout(200)
        res = await pg.text_content('[data-out="pl_res"]'); ok('→ 0 g/hL' in res and 'hasta 0' in res, res[:300])
        ok(await pg.locator('[data-plu="mmol"]').count() == 0, 'micros solo en ppm')
        # 6) un trabajador ve las cuentas pero no puede pasarlas a la receta
        # 6) v247: solo lo ve el administrador (ni el encargado ni el trabajador)
        await pg.evaluate("NUBE.user.admin=false;NUBE.user.encargado=true;st.tab='receta';renderMain()"); await pg.wait_for_timeout(300)
        ok(await pg.evaluate("esGestor()") is True and await pg.locator('#pl_card').count() == 0, 'el encargado no lo ve')
        await pg.evaluate("NUBE.user.encargado=false;st.tab='receta';renderMain()"); await pg.wait_for_timeout(300)
        ok(await pg.locator('#pl_card').count() == 0, 'el trabajador no lo ve')
        print('errs', errs)
asyncio.run(main())
