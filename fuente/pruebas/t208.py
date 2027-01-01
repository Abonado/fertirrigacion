"""v289: en Almacén se ven (y se corrigen) los meses anteriores en «Gasto por cabezal» y «Gasto por día»."""
import asyncio, json
from playwright.async_api import async_playwright
MOCK = open('mock-firebase.js').read()
ADMIN = json.load(open('firebase-config.json'))['admin']
def ok(c, m):
    print(('✓ ' if c else '✗ ') + str(m)); assert c, m
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); ctx = await b.new_context(service_workers='block', viewport={'width': 390, 'height': 850}, locale='es-ES', timezone_id='Europe/Madrid')
        pg = await ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e))); E = pg.evaluate; W = pg.wait_for_timeout
        await ctx.route('https://www.gstatic.com/**', lambda r: r.fulfill(content_type='application/javascript', body=MOCK if 'app-compat' in r.request.url else ''))
        await ctx.route('https://api.open-meteo.com/**', lambda r: r.abort())
        await pg.goto('http://localhost:8776/'); await E('localStorage.clear()')
        await E("a=>localStorage.setItem('mockfb',JSON.stringify({docs:{},users:{[a]:'admin123'},cur:null}))", ADMIN)
        await pg.reload(); await W(600)
        await pg.fill('#nb_em', ADMIN); await pg.fill('#nb_pw', 'admin123'); await pg.click('#nb_go'); await W(3500)
        # dos meses atrás 5 kg, el anterior 100 y 50, este 7; el día 1 de este mes se apunta lo regado el último del anterior
        M = await E("[0,-1,-2].map(n=>mesMas(hoy().slice(0,7),n))")
        await E("""async([m0,m1,m2])=>{cerrarSplash();const a=almDeCab('gas'),mv=(f,q)=>Store.addCol('almacen',{ts:f+'T08:00:00.000Z',fecha:f,tipo:'salida',alm:a,p:'kno3',cab:'gas',qty:-q,origen:'pot_gas'});
          await mv(m2+'-15',5);await mv(m1+'-03',100);await mv(finMes(m1),50);await mv(m0+'-01',7);
          const rg=(f,k)=>Store.setReg(f,{fecha:f,m3:{gas:100},cm:{},resumen:{gas:{kg:{kno3:k}}}});await rg(m1+'-04',90);await rg(m0+'-01',60);
          st.llen=null;st.alm=null;st.hist=null;st.cab='gas';st.tab='almacen';await loadOps();await loadHist_();st.almSel=a;st.gdCab='gas';renderAll()}""", M); await W(500)
        tot = "document.querySelector('.gdt tfoot td.t').innerText"; gc = "(document.querySelector('.gct [data-gp=\"kno3\"] td:nth-child(2) b')||{}).innerText"
        n1, n2 = await E("([,a,b])=>[mesTxt(a),mesTxt(b)]", M)
        ok(await E(tot) == '7,0' and await pg.input_value('#gd_mes') == M[0], 'empieza en el mes de ahora')
        ok(await pg.is_disabled('.gdia [aria-label="Mes siguiente"]'), 'no se puede ir al futuro')
        s0 = await E("stockDe('kno3',almAct())"); st0 = await pg.inner_text('.stock')
        await pg.click('.gdia [aria-label="Mes anterior"]'); await W(250)
        ok(await E(tot) == '150,0' and n1 in await pg.inner_text('.gdia .sub'), 'gasto por día del mes anterior: 100 + 50')
        ok(await pg.locator('.gdt tbody tr').count() == await E("m=>+finMes(m).slice(8)", M[1]), 'salen todos sus días')
        ok((await E(gc)).startswith('150') and n1 in await pg.inner_text('.gcab .sub'), 'gasto por cabezal: 90 + 60, con lo regado el último día')
        ok(await pg.inner_text('.stock') == st0, 'el stock sigue siendo el de ahora')
        ok(n1 in await pg.evaluate("document.querySelector('.gdp').textContent"), 'la hoja para imprimir sale del mes elegido')
        await pg.select_option('#gc_mes', M[2]); await W(250)
        ok(await E(tot) == '5,0' and await pg.input_value('#gd_mes') == M[2] and n2 in await pg.inner_text('.gcab'), 'con la lista se va a cualquier mes')
        ok(await pg.is_disabled('.gdia [aria-label="Mes anterior"]'), 'para en el primer mes con datos')
        # corregir un día y el total de un mes pasado
        await pg.select_option('#gd_mes', M[1]); await W(250)
        await pg.click(f'tr[data-gd="{M[1]}-03"] [data-act="gd-edit"]'); await pg.fill(f'tr[data-gd="{M[1]}-03"] [data-gde="kno3"]', '120'); await pg.click('[data-act="gd-save"]'); await W(500)
        ok(await E(tot) == '170,0' and abs(await E("stockDe('kno3',almAct())") - s0 + 20) < .01, 'un día de un mes pasado se corrige y el stock cambia')
        await pg.click('.gcab [data-act="gc-edit"]'); await pg.fill('[data-gce="gas|kno3"]', '160'); await pg.click('[data-act="gc-save"]'); await W(500)
        m = await E("(()=>{const m=st.alm.find(x=>x.tipo==='correccion');return [m.mes,m.fecha,m.qty]})()")
        ok(m == [M[1], await E("m=>finMes(m)", M[1]), -10] and (await E(gc)).startswith('160'), f'la corrección queda en su mes: {m}')
        ok(await E("m=>informeData(m).cabs.find(x=>x.c.id==='gas').kg.kno3", M[1]) == 160, 'y en el informe de ese mes')
        await pg.click('[data-aper="mes"]'); await W(250)
        ok(await E(tot) == '7,0' and not (await E(gc) or '').startswith('160'), '«Este mes» vuelve al de ahora')
        ok(await E("document.documentElement.scrollWidth") <= 390, 'cabe en el móvil')
        await pg.select_option('#gd_mes', M[1]); await W(250); await E("document.querySelector('.gdia').scrollIntoView()"); await W(200); await pg.screenshot(path='/tmp/aud/gd.png')
        await E("document.querySelector('.gcab').scrollIntoView({block:'center'})"); await W(200); await pg.screenshot(path='/tmp/aud/gc.png')
        await pg.set_viewport_size({'width': 1280, 'height': 800}); await W(300); await E("document.querySelector('.gcab').scrollIntoView({block:'center'})"); await W(200); await pg.screenshot(path='/tmp/aud/pc.png')
        await b.close(); print('errs', errs); assert not errs
asyncio.run(main())
