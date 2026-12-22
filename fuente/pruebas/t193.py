"""Inspección con dron (Plagas → Inspección con dron): se suben varias fotos; la grande se trocea (foto entera + 2 mitades = 3 imágenes por
consulta), la pequeña va sola; se lee el GPS de la foto (EXIF); la IA analiza foto a foto y luego hace el informe de la zona; un fallo de red en una
foto no para las demás; se guarda en el historial con copia de las fotos con algo que vigilar; aviso de invernadero; acceso desde Diagnóstico.
IA simulada."""
import asyncio, sys
from playwright.async_api import async_playwright
MOCK = open('mock-firebase.js').read()
IA = r"""window._ia=[];window._resp=[
 {vista:'cultivo',calidad:'buena',estado:'problema',resumen:'Mancha amarilla a la derecha.',hallazgos:[{tipo:'amarilleo',donde:'centro derecha',gravedad:'media',detalle:'Corro de plantas más claras',comprobar:'Mirar goteros y hojas a pie'}]},
 'error',
 {vista:'cultivo',calidad:'regular',estado:'bien',resumen:'Todo normal.',hallazgos:[]},
 {estado:'vigilar',resumen:'Un corro amarillo en la foto 1; el resto bien.',prioridades:[{que:'Amarilleo',fotos:'1',urgencia:'media',accion:'Revisar riego en ese corro'}],siguiente:'Repetir en una semana'}];
window.drIa=async(pr,b,sig)=>{window._ia.push({pr,n:b.length,tipos:b.map(x=>x.type),tam:b.map(x=>x.size)});const r=window._resp.shift();if(r==='error')throw {code:'red'};return JSON.parse(JSON.stringify(r))};0"""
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
        await pg.evaluate("cerrarSplash();st.finca='pinta';st.cab='gas';st.tab='cuentas';renderAll()"); await pg.wait_for_timeout(600)
        assert await pg.evaluate("grupoDe('dron').id") == 'plagas'
        # acceso desde Diagnóstico por foto
        await pg.evaluate("localStorage.setItem('abono.ia',JSON.stringify({url:'https://ia.example',pin:'1'}));st.tab='diagnostico';renderAll()"); await pg.wait_for_timeout(800)
        print('modo IA:', await pg.evaluate("iaModo()"))
        await pg.click('#main [data-drir]'); await pg.wait_for_timeout(800)
        assert await pg.evaluate("st.tab") == 'dron'
        t = await pg.text_content('#main'); assert 'Inspección con dron' in t and 'Inspecciones anteriores' in t, t[:300]
        assert await pg.locator('[data-dract="run"][disabled]').count() == 1
        # invernadero: aviso de que solo se ve la cubierta
        await pg.click('[data-drcub="inv"]'); await pg.wait_for_timeout(200); assert 'solo se ve la cubierta' in await pg.text_content('#main')
        await pg.click('[data-drcub="aire"]'); await pg.wait_for_timeout(200)
        await pg.fill('#dr_zona', 'Parcela 3'); await pg.fill('#dr_cultivo', 'melón'); await pg.fill('#dr_alt', '25')
        # fotos
        await pg.set_input_files('#dr_foto', ['pruebas/datos/dron/grande-gps.jpg', 'pruebas/datos/dron/pequena.jpg', 'pruebas/datos/dron/vertical.jpg']); await pg.wait_for_timeout(2500)
        F = await pg.evaluate("st.dr.fotos.map(p=>({n:p.nombre,gps:p.gps}))"); print('fotos:', F)
        assert len(F) == 3 and F[0]['gps'] and abs(F[0]['gps']['lat'] - 37.4063) < 1e-3 and abs(F[0]['gps']['lon'] + 1.5829) < 1e-3 and not F[1]['gps']
        t = await pg.text_content('#main'); assert '3 fotos' in t and '1 con ubicación GPS' in t, t
        await pg.evaluate(IA)
        await pg.click('[data-dract="run"]')
        for _ in range(60):
            await pg.wait_for_timeout(300)
            if not await pg.evaluate("st.dr.busy"): break
        L = await pg.evaluate("window._ia.map(x=>({n:x.n,t:x.tipos,tam:x.tam,mit:x.pr.includes('dos mitades'),izq:x.pr.includes('izquierda y derecha'),arr:x.pr.includes('de arriba y de abajo'),zona:x.pr.includes('Parcela 3'),alt:x.pr.includes('25 m'),inf:x.pr.includes('informe de la zona')}))")
        print('consultas:', L)
        assert len(L) == 4, L
        assert L[0]['n'] == 3 and L[0]['mit'] and L[0]['izq'] and L[0]['zona'] and L[0]['alt'] and all(x == 'image/jpeg' for x in L[0]['t']), 'grande: entera + 2 mitades'
        assert L[1]['n'] == 1 and not L[1]['mit'], 'pequeña: sola'
        assert L[2]['n'] == 3 and L[2]['arr'], 'vertical: mitades de arriba y de abajo'
        assert L[3]['n'] == 0 and L[3]['inf'], 'informe solo con texto'
        pr_inf = await pg.evaluate("window._ia[3].pr"); assert 'Foto 1 (37.4' in pr_inf and 'Foto 2: sin analizar' in pr_inf and 'amarilleo' in pr_inf, pr_inf
        R = await pg.evaluate("st.dr.fotos.map(p=>({e:p.res&&p.res.estado,err:p.err}))"); print('resultado:', R)
        assert R[0]['e'] == 'problema' and R[1]['e'] is None and R[1]['err'] and R[2]['e'] == 'bien'
        t = await pg.text_content('#main')
        assert 'Informe de la zona' in t and 'Un corro amarillo' in t and 'Revisar riego' in t and 'Foto a foto' in t and 'Repetir en una semana' in t, t[:600]
        assert '📍 37.40' in t and 'Sin conexión con el servidor de IA' in t
        await pg.screenshot(path='pruebas/salida/t193-informe.png', full_page=True)
        # guardado en el historial
        I = await pg.evaluate("Store.listCol('inspecciones',10)"); print('guardada:', {k: I[0][k] for k in ('zona', 'cultivo', 'alt', 'cub')}, len(I[0]['fotos']))
        assert len(I) == 1 and I[0]['zona'] == 'Parcela 3' and I[0]['informe']['estado'] == 'vigilar' and len(I[0]['fotos']) == 3
        assert I[0]['fotos'][0]['gps']['lat'] > 37 and I[0]['fotos'][0]['res']['estado'] == 'problema' and I[0]['fotos'][1]['err']
        print('copia de la foto con problema:', bool(I[0]['fotos'][0]['adj']), '· la buena sin copia:', I[0]['fotos'][2]['adj'])
        assert I[0]['fotos'][2]['adj'] is None
        assert 'Inspecciones anteriores' in t and '1 guardada' in t
        # solo las que tienen algo
        await pg.click('[data-dr="solo"]'); await pg.wait_for_timeout(300); assert await pg.locator('.drgrid').first.locator('.drf').count() == 1
        # seguir: la que falló se puede volver a analizar
        assert 'Seguir analizando' in await pg.text_content('#main')
        await pg.evaluate("window._resp=[{vista:'cultivo',calidad:'buena',estado:'vigilar',resumen:'Charco junto al camino.',hallazgos:[{tipo:'charco o fuga',donde:'abajo izquierda',gravedad:'alta',detalle:'Agua estancada',comprobar:'Buscar fuga en la tubería'}]},{estado:'problema',resumen:'Amarilleo y una posible fuga.',prioridades:[],siguiente:''}];window._ia=[]")
        await pg.click('[data-dract="run"]')
        for _ in range(40):
            await pg.wait_for_timeout(300)
            if not await pg.evaluate("st.dr.busy"): break
        assert await pg.evaluate("window._ia.length") == 2 and await pg.evaluate("window._ia[0].n") == 1, 'solo la que faltaba + informe'
        assert await pg.evaluate("st.dr.fotos[1].res.estado") == 'vigilar' and 'posible fuga' in await pg.text_content('#main')
        assert len(await pg.evaluate("Store.listCol('inspecciones',10)")) == 2
        # un error de sesión para todo
        await pg.evaluate("st.dr.fotos.forEach(p=>p.res=null);window._ia=[];window.drIa=async()=>{window._ia.push(1);throw {code:'ia_sesion'}};0")
        await pg.click('[data-dract="run"]'); await pg.wait_for_timeout(1500)
        assert await pg.evaluate("window._ia.length") == 1 and 'sesión ha caducado' in await pg.text_content('#main')
        # empezar otra
        await pg.click('[data-dract="vaciar"]'); await pg.wait_for_timeout(300); assert await pg.evaluate("st.dr.fotos.length") == 0
        # borrar del historial
        await pg.locator('[data-dract="del"]').first.click(); await pg.wait_for_timeout(200); await pg.click('[data-dract="del-yes"]'); await pg.wait_for_timeout(600)
        assert len(await pg.evaluate("Store.listCol('inspecciones',10)")) == 1
        await pg.screenshot(path='pruebas/salida/t193.png', full_page=True)
        assert not errs, errs
        print('OK'); await b.close()
asyncio.run(main())
