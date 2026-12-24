"""v274: «Pregunta a FIELD & DATA»: el chat manda los datos reales de la finca (receta, días de riego y drenaje, plagas,
incidencias, tiempo), de un cabezal o de toda la finca, enseña lo consultado, propone preguntas de la finca y las de seguimiento."""
import asyncio, sys, json
from playwright.async_api import async_playwright
MOCK = open('mock-firebase.js').read()
pedidos = []
async def servidor(route):
    rq = route.request
    if rq.method == 'GET': return await route.fulfill(status=200, headers={'access-control-allow-origin': '*', 'content-type': 'application/json'}, body='{"ok": true, "configurado": true, "proveedor": "Claude"}')
    if rq.method == 'OPTIONS': return await route.fulfill(status=204, headers={'access-control-allow-origin': '*', 'access-control-allow-headers': 'content-type, authorization', 'access-control-allow-methods': 'POST, OPTIONS'})
    b = json.loads(rq.post_data); pedidos.append(b)
    txt = '**Lo más probable:** la CE del drenaje sube porque drena poco (seguridad media).\n**Qué hacer:**\n1. Sube el drenaje al 25 %.\n[siguiente: ¿Cuánto subo el riego mañana? | ¿Bajo la receta? | ¿Cómo va la mosca blanca?]'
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
        # 14 días de datos en Gasolinera: CE de drenaje subiendo hasta pasar el límite, poco drenaje, mosca blanca subiendo, una incidencia
        await pg.evaluate("""()=>{st.finca='pinta';st.cab='gas';const c=cabById('gas');st.hist=[];
          for(let i=14;i>=1;i--){const d=new Date();d.setDate(d.getDate()-i);const f=isoD(d),r={fecha:f,m3:{gas:60+i},resumen:{gas:{drenaje:i<=3?6:20}},ceD:{},phD:{},ceE:{},phE:{},trampa:{},obs:{}};
            for(const s of c.sectores)for(const bj of s.bandejas){r.ceD[bj.id]=i<=3?4.2+(3-i)*0.3:3.2;r.phD[bj.id]=6.4;r.ceE[bj.id]=2.4;r.phE[bj.id]=5.9}
            r.trampa['gas:Nave 1']={mb:40-i*2,tri:3};if(i===2)r.obs.gas='Hojas de abajo con bordes secos';st.hist.push(r)}
          st.inc=[{id:'i1',cab:'gas',finca:'pinta',fecha:hoy(),nave:2,tipo:'Fuga',prio:'alta',txt:'Gotero roto en el pasillo 4',estado:'abierta'}];
          st.cfg.iaUrl='https://ia.prueba.workers.dev';cerrarSplash();st.tab='chatia';renderAll()}""")
        await pg.wait_for_timeout(600)
        t = await pg.inner_text('#main'); print(t[:500])
        assert 'Pregunta a FIELD & DATA' in t and 'Sobre tu finca' in t
        sf = await pg.evaluate("st.chSF"); print('sugerencias', sf)
        assert any('CE del drenaje' in x for x in sf) and any('drena un 6' in x for x in sf) and any('mosca blanca' in x for x in sf), sf
        # contexto de un cabezal
        X = await pg.evaluate("chContexto('cab')"); ctxt = X['txt']; print(len(ctxt)); print(ctxt[:1500])
        assert len(ctxt) <= 6000
        for frag in ['Cabezal', 'Receta', 'Últimos 10 días', 'Media de los últimos 7 días', 'mosca blanca', 'Incidencias abiertas: ', 'Gotero roto', 'Hojas de abajo', '[siguiente:']:
            assert frag in ctxt, frag
        assert 'Receta' in X['usados'] and any('días de riego' in u for u in X['usados']), X['usados']
        # toda la finca: varios cabezales y sigue cabiendo
        F = await pg.evaluate("chContexto('finca')"); nc = await pg.evaluate("cabsFinca().length"); print('finca', len(F['txt']), nc)
        assert len(F['txt']) <= 6000 and F['txt'].count('== Cabezal') >= min(nc, 2)
        # pregunta desde una sugerencia de la finca
        await pg.click('[data-ch-sf="0"]'); await pg.wait_for_timeout(1500)
        assert 'Gotero roto' in pedidos[0]['contexto'] and pedidos[0]['chat'][-1]['text'] == sf[0]
        box = await pg.inner_text('#ch_box'); print(box[:600])
        assert '[siguiente' not in box and 'Datos de tu finca consultados' in box and await pg.locator('[data-ch-sig]').count() == 3
        await pg.click('summary'); assert await pg.locator('.chdat pre').is_visible()
        await pg.click('[data-ch-sig="¿Bajo la receta?"]'); await pg.wait_for_timeout(1500)
        assert pedidos[1]['chat'][-1]['text'] == '¿Bajo la receta?' and await pg.locator('[data-ch-sig]').count() == 3
        # sin datos: no manda contexto
        await pg.select_option('#ch_alc', 'no'); await pg.wait_for_timeout(300)
        await pg.fill('#ch_txt', 'Pregunta general'); await pg.click('[data-act="ch-enviar"]'); await pg.wait_for_timeout(1500)
        assert not pedidos[2].get('contexto') and await pg.evaluate("localStorage.getItem('abono.chat.alc')") == 'no'
        w = await pg.evaluate("document.documentElement.scrollWidth"); assert w <= 430, w
        await pg.screenshot(path='/tmp/t198.png', full_page=True)
        print('errs', errs); await b.close(); assert not errs; print('OK t198')
asyncio.run(main())
