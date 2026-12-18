"""Plagas → contar la trampa con una foto: la IA (simulada) cuenta la placa; se ve el resultado, se puede corregir el número
y al pulsar «Apuntar» pasa a la nave (st.reg.trampa) para Plagas y Riesgo. Una placa azul apunta trips; una foto mala avisa.
Y la IA de fotos de incidencias ya no da materias activas."""
import asyncio, sys, base64
from playwright.async_api import async_playwright
MOCK = open('mock-firebase.js').read()
PNG = base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8/5+hHgAHggJ/PchI7wAAAABJRU5ErkJggg==')
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); ctx = await b.new_context(service_workers='block', viewport={'width': 430, 'height': 1000}, locale='es-ES', timezone_id='Europe/Madrid')
        pg = await ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        await ctx.route('https://www.gstatic.com/**', lambda r: r.fulfill(content_type='application/javascript', body=MOCK if 'app-compat' in r.request.url else ''))
        await ctx.route('https://api.open-meteo.com/**', lambda r: r.abort())
        await pg.goto('http://localhost:8776/'); await pg.evaluate('localStorage.clear()')
        await pg.evaluate("localStorage.setItem('mockfb',JSON.stringify({docs:{},users:{'juanjo.serrano3@gmail.com':'admin123'},cur:null}))")
        await pg.reload(); await pg.wait_for_timeout(600)
        await pg.fill('#nb_em', 'juanjo.serrano3@gmail.com'); await pg.fill('#nb_pw', 'admin123'); await pg.click('#nb_go'); await pg.wait_for_timeout(3500)
        await pg.evaluate("cerrarSplash();st.finca='pinta';st.cab='gas';st.tab='plagas';renderAll()"); await pg.wait_for_timeout(2500)
        await pg.evaluate("st.vv.listo=true;st.es.z='n3';window.__R={trampa:'amarilla',mb:47,tri:3,tuta:0,estimado:false,confianza:82,calidad:'buena',notas:'47 moscas blancas y 3 trips'};window.__P=null;iaFotoJson=async(pr,bs)=>{window.__P=pr;window.__N=bs.length;return window.__R};renderMain()")
        await pg.wait_for_timeout(400)
        t = await pg.text_content('#main'); assert 'Contar la trampa con una foto' in t
        await pg.set_input_files('[data-plfoto]', files=[{'name': 'placa.png', 'mimeType': 'image/png', 'buffer': PNG}]); await pg.wait_for_timeout(1200)
        assert await pg.evaluate("window.__N") == 1 and 'mosca blanca' in await pg.evaluate("window.__P")
        t = await pg.text_content('#main'); print(t[t.find('Trampa amarilla'):][:200])
        assert 'Trampa amarilla' in t and 'Fiable' in t and 'Apuntar en' in t
        assert await pg.locator('[data-plfv="mb"]').input_value() == '47' and await pg.locator('[data-plfv="tri"]').input_value() == '3'
        await pg.screenshot(path='pruebas/salida/t189-foto-trampa.png', full_page=True)
        await pg.fill('[data-plfv="mb"]', '45'); await pg.click('[data-plfact="ok"]'); await pg.wait_for_timeout(500)
        d = await pg.evaluate("st.reg.trampa['gas:n3']"); print('apuntado:', d)
        assert d['mb'] == 45 and d['tri'] == 3 and 'tuta' not in d and d['foto']['trampa'] == 'amarilla'
        assert await pg.locator('#pl_mb').input_value() == '45', 'el campo de la nave se rellena'
        assert 'Apuntar en' not in await pg.text_content('#main')
        # placa azul: solo trips
        await pg.evaluate("window.__R={trampa:'azul',mb:2,tri:31,tuta:0,confianza:70,calidad:'regular',notas:''}")
        await pg.set_input_files('[data-plfoto]', files=[{'name': 'azul.png', 'mimeType': 'image/png', 'buffer': PNG}]); await pg.wait_for_timeout(1000)
        assert await pg.locator('[data-plfv]').count() == 1 and await pg.locator('[data-plfv="tri"]').count() == 1 and 'Probable' in await pg.text_content('#main')
        await pg.click('[data-plfact="ok"]'); await pg.wait_for_timeout(400)
        d = await pg.evaluate("st.reg.trampa['gas:n3']"); assert d['tri'] == 31 and d['mb'] == 45
        # foto mala: aviso y sin campos
        await pg.evaluate("window.__R={trampa:'no_es_trampa',mb:0,tri:0,tuta:0,confianza:10,calidad:'mala',notas:'no se ve trampa'}")
        await pg.set_input_files('[data-plfoto]', files=[{'name': 'x.png', 'mimeType': 'image/png', 'buffer': PNG}]); await pg.wait_for_timeout(1000)
        t = await pg.text_content('#main'); assert 'No parece una trampa' in t and 'no se ve bien para contar' in t and await pg.locator('[data-plfv]').count() == 0
        await pg.click('[data-plfact="no"]'); await pg.wait_for_timeout(300); assert 'No parece una trampa' not in await pg.text_content('#main')
        # error de la IA
        await pg.evaluate("iaFotoJson=async()=>{throw {code:'sin_ia'}};1")
        await pg.set_input_files('[data-plfoto]', files=[{'name': 'x.png', 'mimeType': 'image/png', 'buffer': PNG}]); await pg.wait_for_timeout(800)
        assert 'La IA no está activada' in await pg.text_content('#main')
        # la IA de fotos de incidencias ya no pide ni enseña materias activas
        assert await pg.evaluate("!/materia activa autorizada/.test(PLG_PROMPT) && /nunca nombres productos/.test(PLG_PROMPT)")
        h = await pg.evaluate("plgHTML({tipo:'plaga',nombre:'Mosca blanca',confianza:80,gravedad:'media',senales:'x',que:'y',ma:'algo'})")
        assert 'Materia activa' not in h and 'algo' not in h and 'tu técnico' in h
        print('errs', errs); await b.close(); sys.exit(1 if errs else 0)
asyncio.run(main())
