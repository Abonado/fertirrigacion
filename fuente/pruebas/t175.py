"""v237: panel del administrador en Ajustes con tres apartados: Riego (depósitos, avisos, cultivo, sensores), Campo (collas y gente,
parcelas y cultivos, labores de cada cultivo) y General (usuarios, IA, avisos con la app cerrada, empresa). Desde el área de campo
el administrador abre el mismo panel, en Campo. Un trabajador sigue viendo sus ajustes de siempre."""
import asyncio, sys
from playwright.async_api import async_playwright
MOCK = open('mock-firebase.js').read()
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); ctx = await b.new_context(service_workers='block', viewport={'width': 420, 'height': 900}, locale='es-ES', timezone_id='Europe/Madrid')
        pg = await ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        await ctx.route('https://www.gstatic.com/**', lambda r: r.fulfill(content_type='application/javascript', body=MOCK if 'app-compat' in r.request.url else ''))
        await ctx.route('https://api.open-meteo.com/**', lambda r: r.abort())
        await pg.goto('http://localhost:8776/'); await pg.evaluate('localStorage.clear()')
        await pg.evaluate("localStorage.setItem('mockfb',JSON.stringify({docs:{},users:{'juanjo.serrano3@gmail.com':'admin123'},cur:null}))")
        await pg.reload(); await pg.wait_for_timeout(600)
        await pg.fill('#nb_em', 'juanjo.serrano3@gmail.com'); await pg.fill('#nb_pw', 'admin123'); await pg.click('#nb_go'); await pg.wait_for_timeout(3500)
        await pg.evaluate("cerrarSplash();st.finca='pinta';st.cab='fra';st.tab='ajustes';st.ajSec=null;renderAll()"); await pg.wait_for_timeout(400)
        vis = lambda: pg.evaluate("[...document.querySelectorAll('#main .ajg')].filter(g=>!g.hidden).map(g=>g.querySelector('.ajh b').textContent)")
        # 1) arriba los tres apartados; por defecto Riego
        assert await pg.locator('.ajsec button').all_text_contents() == ['Riego', 'Campo', 'General']
        assert await pg.get_attribute('[data-ajsec="riego"]', 'aria-pressed') == 'true'
        v = await vis(); print(v)
        assert any('Depósitos y bandejas' in x for x in v) and 'Avisos y alertas' in v and 'Usuarios y acceso' not in v and 'Empresa, copias y versión' not in v, v
        # 2) General
        await pg.click('[data-ajsec="general"]'); await pg.wait_for_timeout(300)
        v = await vis(); assert 'Empresa, copias y versión' in v and 'Avisos y alertas' not in v and not any('Depósitos' in x for x in v), v
        # 3) Campo: collas, parcelas y labores
        await pg.click('[data-ajsec="campo"]'); await pg.wait_for_timeout(300)
        m = await pg.text_content('#main'); assert 'Collas y gente' in m and 'Parcelas y cultivos' in m and 'Labores de cada cultivo' in m and 'Depósitos de' not in m, m[:400]
        assert 'Todavía no hay ninguna parcela de frutales' in m
        await pg.evaluate("cabById('gas').cultivo='u';renderMain()"); await pg.wait_for_timeout(200)
        assert 'Frutales: Gasolinera (uva)' in await pg.text_content('#main')
        assert 'Anillado' in await pg.text_content('#main')
        await pg.click('#main section.card button[data-tab="cogente"]'); await pg.wait_for_timeout(400); assert await pg.evaluate("st.tab") == 'cogente'
        # 4) desde el área de campo, el mismo panel, abierto en Campo
        await pg.evaluate("st.ajSec='riego';st.ajSecCampo=0;st.tab='cajustes';renderAll()"); await pg.wait_for_timeout(400)
        assert await pg.get_attribute('[data-ajsec="campo"]', 'aria-pressed') == 'true'
        await pg.click('[data-ajsec="riego"]'); await pg.wait_for_timeout(300)
        v = await vis(); assert any('Depósitos y bandejas' in x for x in v), v
        # el cambio de un ajuste sigue funcionando dentro del apartado (rehidratar sin perder el apartado)
        await pg.evaluate("softUpdate()"); await pg.wait_for_timeout(200)
        assert await pg.get_attribute('[data-ajsec="riego"]', 'aria-pressed') == 'true'
        # 5) un trabajador ve sus ajustes de siempre, sin apartados
        await pg.evaluate("NUBE.user.admin=false;NUBE.user.encargado=false;NUBE.rol='trabajador';st.tab='ajustes';renderAll()"); await pg.wait_for_timeout(300)
        if not await pg.evaluate("esGestor()"):
            assert await pg.locator('.ajsec').count() == 0
        print('errs', errs); await b.close(); sys.exit(1 if errs else 0)
asyncio.run(main())
