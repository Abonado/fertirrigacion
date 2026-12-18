"""Mantenimiento (Equipo → Mantenimiento): revisiones con frecuencia por nave y por cabezal (lista de partida editable), ✓ Bien la deja al día,
⚠ Hay avería abre la avería con el elemento puesto; averías con coste (solo encargados y administrador), arreglada; ficha del invernadero con aviso
de plástico viejo; proveedores con teléfono; resumen del año; un regador no ve los costes."""
import asyncio, sys
from playwright.async_api import async_playwright
MOCK = open('mock-firebase.js').read()
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); ctx = await b.new_context(service_workers='block', viewport={'width': 430, 'height': 900}, locale='es-ES', timezone_id='Europe/Madrid')
        pg = await ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        await ctx.route('https://www.gstatic.com/**', lambda r: r.fulfill(content_type='application/javascript', body=MOCK if 'app-compat' in r.request.url else ''))
        await ctx.route('https://api.open-meteo.com/**', lambda r: r.abort())
        await pg.goto('http://localhost:8776/'); await pg.evaluate('localStorage.clear()')
        await pg.evaluate("localStorage.setItem('mockfb',JSON.stringify({docs:{},users:{'juanjo.serrano3@gmail.com':'admin123'},cur:null}))")
        await pg.reload(); await pg.wait_for_timeout(600)
        await pg.fill('#nb_em', 'juanjo.serrano3@gmail.com'); await pg.fill('#nb_pw', 'admin123'); await pg.click('#nb_go'); await pg.wait_for_timeout(3500)
        await pg.evaluate("cerrarSplash();st.finca='pinta';st.cab='gas';st.tab='cuentas';renderAll()"); await pg.wait_for_timeout(800)
        assert await pg.evaluate("grupoDe('mant').id") == 'equipo'
        await pg.evaluate("st.tab='mant';renderAll()"); await pg.wait_for_timeout(1500)
        t = await pg.text_content('#main'); assert 'Sin apuntar todavía' in t and 'Mallas y puertas' in t and 'Filtros' in t and 'Lista de revisiones' in t, t[:300]
        n0 = await pg.evaluate("mtEstado().filter(r=>r.est==='nunca').length"); print('revisiones sin apuntar:', n0); assert n0 > 10
        # ✓ Bien en los filtros del primer cabezal
        k = await pg.evaluate("mtObjetos().find(o=>o.tipo==='cabezal').k")
        await pg.click(f'[data-mtok="c1|{k}"]'); await pg.wait_for_timeout(800)
        r = await pg.evaluate(f"mtEstado().find(r=>r.t.id==='c1'&&r.o.k==='{k}')"); print('filtros:', r['est'], r['prox']); assert r['est'] == 'pronto' and r['u'], 'semanal: toca en 7 días'
        # una revisión de hace 40 días (mensual) va tarde
        await pg.evaluate(f"st.mt.L.push({{tipo:'rev',tarea:'c2',cab:'{k[:-1]}',z:'',ok:true,fecha:plAdd(hoy(),-40),ts:plAdd(hoy(),-40)+'T08:00'}});renderMain()"); await pg.wait_for_timeout(300)
        r = await pg.evaluate(f"mtEstado().find(r=>r.t.id==='c2'&&r.o.k==='{k}')"); assert r['est'] == 'tarde' and r['dias'] == -10
        assert '10 días tarde' in await pg.text_content('#main')
        await pg.evaluate("renderGrupos()"); assert await pg.evaluate("insignias().mant") >= 1
        # ⚠ Hay avería → formulario con el elemento
        await pg.click(f'[data-mtmal="c4|{k}"]'); await pg.wait_for_timeout(800)
        assert await pg.locator('#mtavf').count() == 1 and await pg.input_value('[data-mtav="el"]') == 'Bombas'
        await pg.fill('[data-mtav="que"]', 'Pierde agua por el sello'); await pg.fill('[data-mtav="coste"]', '85,50'); await pg.fill('[data-mtav="por"]', 'Riegos Pepe')
        await pg.click('[data-mtact="av-ok"]'); await pg.wait_for_timeout(800)
        A = await pg.evaluate("st.mt.L.filter(x=>x.tipo==='averia')"); print('avería:', A); assert len(A) == 1 and A[0]['coste'] == 85.5 and A[0]['el'] == 'Bombas' and A[0]['tarea'] == 'c4' and not A[0]['hecha']
        t = await pg.text_content('#main'); assert 'Sin arreglar 1' in t.replace('\n', ' ') or 'Pierde agua' in t
        await pg.click('[data-mthecha]'); await pg.wait_for_timeout(600); assert await pg.evaluate("st.mt.L.find(x=>x.tipo==='averia').hecha")
        # ficha del invernadero: plástico de hace 4 años
        await pg.click('[data-mtv="fichas"]'); await pg.wait_for_timeout(400)
        nk = await pg.evaluate("mtObjetos().find(o=>o.tipo==='nave').k")
        await pg.fill(f'[data-mtfi="{nk}|plf"]', '2022-06-01'); await pg.press(f'[data-mtfi="{nk}|plf"]', 'Tab'); await pg.wait_for_timeout(200)
        await pg.evaluate("renderMain()"); await pg.wait_for_timeout(200)
        assert 'conviene mirar si toca cambiarlo' in await pg.text_content('#main') and await pg.evaluate("st.dirtyCfg")
        # proveedores
        await pg.click('[data-mtv="prov"]'); await pg.wait_for_timeout(300)
        await pg.fill('[data-mtnp="nombre"]', 'Riegos Pepe'); await pg.fill('[data-mtnp="tel"]', '600 11 22 33'); await pg.fill('[data-mtnp="que"]', 'Bombas y cabezales'); await pg.click('[data-mtact="prov"]'); await pg.wait_for_timeout(300)
        assert await pg.locator('a[href="tel:600112233"]').count() == 1
        # frecuencia y nueva revisión
        await pg.click('[data-mtv="rev"]'); await pg.wait_for_timeout(300)
        await pg.select_option('[data-mtfrec="m1"]', 'quin'); await pg.wait_for_timeout(300)
        assert await pg.evaluate("mtCfg().tareas.find(t=>t.id==='m1').frec") == 'quin'
        await pg.fill('[data-mtnt="el"]', 'Calefacción'); await pg.fill('[data-mtnt="que"]', 'Quemadores y salidas de humo'); await pg.select_option('[data-mtnt="frec"]', 'anual'); await pg.click('[data-mtact="tarea"]'); await pg.wait_for_timeout(300)
        assert await pg.evaluate("mtCfg().tareas.some(t=>t.el==='Calefacción'&&t.frec==='anual'&&t.donde==='nave')")
        # resumen
        await pg.click('[data-mtv="res"]'); await pg.wait_for_timeout(300); t = await pg.text_content('#main'); print(t[:200])
        assert '86 €' in t and 'Bombas' in t
        await pg.screenshot(path='pruebas/salida/t191-mantenimiento.png', full_page=True)
        # un regador no ve costes ni el resumen
        await pg.evaluate("NUBE.user.admin=false;NUBE.user.encargado=false;st.mt.v='av';renderMain()"); await pg.wait_for_timeout(300)
        if not await pg.evaluate("esGestor()"):
            t = await pg.text_content('#main'); assert '85,50 €' not in t and await pg.locator('[data-mtv="res"]').count() == 0
            await pg.click('[data-mtact="av-nueva"]'); await pg.wait_for_timeout(300); assert await pg.locator('[data-mtav="coste"]').count() == 0
        print('errs', errs); await b.close(); sys.exit(1 if errs else 0)
asyncio.run(main())
