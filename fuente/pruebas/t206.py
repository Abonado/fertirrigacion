"""v287: en Receta se elige qué abono manda en los kg por 1000 L (nitrato o sulfato potásico) sin que cambie la mezcla, y se añade,
se crea o se quita un abono del depósito."""
import asyncio, json
from playwright.async_api import async_playwright
MOCK = open('mock-firebase.js').read()
ADMIN = json.load(open('firebase-config.json'))['admin']
def ok(c, m):
    print(('✓ ' if c else '✗ ') + str(m)); assert c, m
B = "st.cfg.bidones.find(b=>b.id==='pot_gas')"
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); ctx = await b.new_context(service_workers='block', viewport={'width': 430, 'height': 900}, locale='es-ES', timezone_id='Europe/Madrid')
        pg = await ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        await ctx.route('https://www.gstatic.com/**', lambda r: r.fulfill(content_type='application/javascript', body=MOCK if 'app-compat' in r.request.url else ''))
        await ctx.route('https://api.open-meteo.com/**', lambda r: r.abort())
        await pg.goto('http://localhost:8776/'); await pg.evaluate('localStorage.clear()')
        await pg.evaluate("a=>localStorage.setItem('mockfb',JSON.stringify({docs:{},users:{[a]:'admin123'},cur:null}))", ADMIN)
        await pg.reload(); await pg.wait_for_timeout(600)
        await pg.fill('#nb_em', ADMIN); await pg.fill('#nb_pw', 'admin123'); await pg.click('#nb_go'); await pg.wait_for_timeout(3500)
        # la receta de la foto: nitrato 15, sulfato 30, 23,5 kg de nitrato por 1000 L
        await pg.evaluate("()=>{cerrarSplash();const b=" + B + ";const d={kno3:15,k2so4:30,kcl:10,mkp:9,nacl:10,zn:.4,mn:.4,h3po4:4};for(const x of b.productos)x.dosis=d[x.p]||0;b.kgPrincipal=23.5;st.reg.m3.gas=214;st.reg.cm.pot_gas=38.3;st.cab='gas';st.tab='receta';renderAll()}"); await pg.wait_for_timeout(300)
        V = "(()=>{const b=" + B + ";return [b.productos.map(x=>+conc(b,x).toFixed(3)),b.productos.map(x=>+dosisReal(b,x,'gas').toFixed(3)),+gastoTeorico(b)||0,parteHoja('gas').C37.v]})()"
        v0 = await pg.evaluate(V); ok(v0[0][1] == 47 and v0[3] == 235, 'sulfato: 47 kg por 1000 L y 235 por 5000, como en la foto')
        await pg.select_option('[data-recmanda="pot_gas"]', 'k2so4'); await pg.wait_for_timeout(200)
        ok(await pg.input_value('#kg_pot_gas') == '47', 'al mandar el sulfato la casilla pasa a 47 kg')
        ok(await pg.evaluate(V) == v0, 'la mezcla, las cuentas y el parte no cambian')
        ok(await pg.evaluate(B + ".principal") == 'kno3', 'el depósito sigue siendo el potásico')
        await pg.fill('#kg_pot_gas', '60'); await pg.wait_for_timeout(200)
        c = await pg.evaluate("(()=>{const b=" + B + ";return b.productos.map(x=>+conc(b,x).toFixed(2))})()")
        ok(c[1] == 60 and c[0] == 30, f'con 60 kg de sulfato el nitrato va a 30 kg: {c}')
        # con el que manda se guarda y se vuelve a leer; queda en el historial de cambios
        await pg.evaluate("saveCfg()"); await pg.wait_for_timeout(500)
        ok(await pg.evaluate("st.savedCfg.bidones.find(b=>b.id==='pot_gas').manda") == 'k2so4', 'se guarda')
        ok(await pg.evaluate("(st.cambios||[]).some(c=>(c.lineas||[]).some(l=>l.includes('manda Sulfato potásico')))"), 'sale en los cambios de receta')
        ok(await pg.evaluate("Math.abs(recetaVals(fotoDe(st.savedCfg),'gas').find(x=>x.k==='pot_gas|kno3').c1-30)<0.01"), 'la hoja de cambios de receta da los mismos kg')
        # a 0 no puede mandar, y si el que manda se queda a 0 se avisa
        await pg.evaluate("()=>{" + B + ".productos.find(x=>x.p==='kno3').dosis=0;renderAll()}"); await pg.select_option('[data-recmanda="pot_gas"]', 'kno3'); await pg.wait_for_timeout(200)
        ok(await pg.input_value('[data-recmanda="pot_gas"]') == 'k2so4', 'el nitrato a 0 no puede mandar')
        ok(await pg.evaluate("conc(" + B + "," + B + ".productos.find(x=>x.p==='mkp'))>0"), 'sin nitrato la receta sigue saliendo')
        ok(await pg.evaluate("!!dosisPrincipales('gas').pot_gas"), 'y las gráficas también')
        # añadir uno que no está en la lista, y quitarlo
        await pg.select_option('[data-recadd="pot_gas"]', '__nuevo'); await pg.fill('#rn_n', 'Ácido bórico'); await pg.fill('#rn_ce', '0,1'); await pg.click('[data-recnok]'); await pg.wait_for_timeout(200)
        n = await pg.evaluate("(()=>{const k=Object.keys(st.cfg.productos).find(k=>st.cfg.productos[k].n==='Ácido bórico');return [k,st.cfg.productos[k].ce," + B + ".productos.some(x=>x.p===k)]})()")
        ok(n[1] == 0.1 and n[2], 'abono nuevo creado y metido en el depósito')
        await pg.select_option('[data-recadd="cal_gas"]', '__nuevo'); await pg.fill('#rn_n', 'acido borico'); await pg.click('[data-recnok]'); await pg.wait_for_timeout(200)
        ok(await pg.evaluate("k=>st.cfg.bidones.find(b=>b.id==='cal_gas').productos.some(x=>x.p===k)", n[0]), 'el mismo nombre no crea otro repetido')
        await pg.click(f'[data-recdel="pot_gas"][data-p="{n[0]}"]'); await pg.wait_for_timeout(200)
        ok(not await pg.evaluate("k=>" + B + ".productos.some(x=>x.p===k)", n[0]), 'se quita con la ×')
        ok(await pg.locator('[data-recdel="pot_gas"][data-p="k2so4"]').count() == 0, 'los que llevan dosis no se pueden quitar')
        await b.close(); print('errs', errs); assert not errs
asyncio.run(main())
