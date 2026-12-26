"""v283: del vuelo del dron a la app. Fotos con GPS → la IA revisa cada una → el vuelo sale en el mapa (ortofoto) con cada
foto en su sitio, se compara punto a punto con la inspección anterior del mismo cabezal (Nuevo / Sigue / Ha mejorado) y
los hallazgos marcados pasan a Incidencias con su foto y su ubicación; luego se pueden colocar en el plano de naves.
Nube e IA simuladas."""
import asyncio, json, re
from playwright.async_api import async_playwright
MOCK = open('mock-firebase.js').read()
ADMIN = json.load(open('firebase-config.json'))['admin']
def resp(t): return {'status': 200, 'headers': {'access-control-allow-origin': '*', 'content-type': 'application/json'}, 'body': json.dumps({'text': t, 'modelo': 'claude-opus-5-5'})}
async def ia(route):
    rq = route.request
    if rq.method == 'OPTIONS': return await route.fulfill(status=204, headers={'access-control-allow-origin': '*', 'access-control-allow-headers': 'content-type, authorization', 'access-control-allow-methods': 'POST, OPTIONS'})
    if rq.method == 'GET': return await route.fulfill(status=200, headers={'access-control-allow-origin': '*', 'content-type': 'application/json'}, body='{"ok":true,"configurado":true,"proveedor":"Claude","modelo":"claude-opus-5-5"}')
    b = json.loads(rq.post_data); p = b.get('prompt', '')
    if 'Haz el informe de la zona' in p:
        return await route.fulfill(**resp(json.dumps({'estado': 'problema', 'resumen': 'Un plástico rajado en la nave del norte.', 'prioridades': [{'que': 'Plástico rajado', 'fotos': '1', 'urgencia': 'alta', 'accion': 'Cambiar el plástico'}], 'siguiente': ''})))
    ia.n = getattr(ia, 'n', 0) + 1
    if ia.n == 1: r = {'vista': 'cubierta de invernadero', 'calidad': 'buena', 'estado': 'problema', 'resumen': 'Plástico rajado en la cubierta.', 'hallazgos': [{'tipo': 'plástico roto', 'donde': 'arriba izquierda', 'gravedad': 'alta', 'detalle': 'Raja larga en el plástico', 'comprobar': 'Subir a mirar la raja'}, {'tipo': 'malas hierbas', 'donde': 'abajo', 'gravedad': 'baja', 'detalle': 'Hierba junto al camino', 'comprobar': 'Ver si hay que desbrozar'}]}
    else: r = {'vista': 'cubierta de invernadero', 'calidad': 'buena', 'estado': 'bien', 'resumen': 'Cubierta en buen estado.', 'hallazgos': []}
    await route.fulfill(**resp(json.dumps(r)))
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); ctx = await b.new_context(service_workers='block', viewport={'width': 430, 'height': 1000}, locale='es-ES', timezone_id='Europe/Madrid')
        pg = await ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        await ctx.route('https://www.gstatic.com/**', lambda r: r.fulfill(content_type='application/javascript', body=MOCK if 'app-compat' in r.request.url else ''))
        await ctx.route(re.compile(r'https://(api\.open-meteo|www\.ign\.es|tile\.openstreetmap|api\.rainviewer).*'), lambda r: r.abort())
        await ctx.route('https://ia.prueba.workers.dev/**', ia)
        await pg.goto('http://localhost:8776/'); await pg.evaluate('localStorage.clear()')
        await pg.evaluate("a=>localStorage.setItem('mockfb',JSON.stringify({docs:{},users:{[a]:'admin123'},cur:null}))", ADMIN)
        await pg.reload(); await pg.wait_for_timeout(600)
        await pg.fill('#nb_em', ADMIN); await pg.fill('#nb_pw', 'admin123'); await pg.click('#nb_go'); await pg.wait_for_timeout(3500)
        cab = await pg.evaluate("cerrarSplash();st.cfg.iaUrl='https://ia.prueba.workers.dev';Object.keys(MAPAS)[0]")
        # inspección de hace un mes del mismo cabezal: el punto de la foto 1 estaba bien
        await pg.evaluate("""cab=>Store.addCol('inspecciones',{ts:'2026-11-20T10:00:00Z',fecha:'2026-11-20',cab,zona:'Naves norte',cub:'inv',fotos:[{n:1,nombre:'a.jpg',gps:{lat:37.406301,lon:-1.582901},res:{estado:'bien',resumen:'Cubierta bien.',hallazgos:[]},adj:null}],informe:{estado:'bien',resumen:'Todo bien',prioridades:[]}})""", cab)
        await pg.evaluate("cab=>{st.cab=cab;st.dr=null;st.tab='dron';drSt().cab=cab;drSt().cub='inv';renderAll()}", cab); await pg.wait_for_timeout(1200)
        await pg.set_input_files('#dr_foto', ['pruebas/datos/dron-gps-1.jpg', 'pruebas/datos/dron-gps-2.jpg']); await pg.wait_for_timeout(1500)
        gps = await pg.evaluate("drSt().fotos.map(p=>p.gps)"); print('GPS leído:', gps); assert gps[0] and abs(gps[0]['lat'] - 37.4063) < 1e-4
        await pg.click('[data-dract="run"]'); await pg.wait_for_function("drSt().resId&&!drSt().busy", timeout=40000); await pg.wait_for_timeout(1500)
        # el vuelo: mapa con las 2 fotos
        assert await pg.locator('#drvuelo').count() == 1
        await pg.wait_for_function("document.querySelectorAll('#drmap path.leaflet-interactive').length===2", timeout=15000); print('mapa: 2 fotos en su sitio')
        t = await pg.inner_text('#drvuelo'); assert 'Nuevo: 1' in t, t[:600]; print('cambios: Nuevo 1 (antes bien, ahora problema)')
        # hallazgos → incidencias (los de gravedad media/alta vienen marcados)
        n = await pg.locator('#drvuelo [data-drinc]:checked').count(); assert n == 1, n
        await pg.click('#drvuelo [data-dract="inc"]'); await pg.wait_for_function("(st.inc||[]).some(i=>i.origen==='dron')", timeout=10000); await pg.wait_for_timeout(800)
        inc = await pg.evaluate("st.inc.find(i=>i.origen==='dron')"); print('incidencia:', inc['tipo'], inc['prio'], inc['gps'], inc['txt'][:60])
        assert inc['tipo'] == 'estructura' and inc['prio'] == 'alta' and inc['gps'] and inc['nave'] is None and inc['fotos']
        assert 'Incidencia creada' in await pg.inner_text('#drvuelo')
        guard = await pg.evaluate("id=>Store.listCol('inspecciones',50).then(L=>L.find(x=>x.id===id).fotos[0].res.hallazgos[0].inc)", await pg.evaluate("drSt().resId")); assert guard, 'queda marcada en la inspección'
        # en Mapa de la finca: «Desde el dron» y se coloca en el plano
        await pg.evaluate("id=>{st.tab='mapa';st.mSel=id;renderAll()}", inc['id']); await pg.wait_for_timeout(800)
        assert 'Desde el dron' in await pg.inner_text('#main')
        await pg.click('[data-act="mi-coloca"]'); await pg.wait_for_timeout(300)
        await pg.evaluate("document.getElementById('mapsvg').scrollIntoView({block:'center'})"); await pg.wait_for_timeout(300)
        print('colocando:', await pg.evaluate("st.mColoca"))
        xy = await pg.evaluate("""cab=>{const nv=MAPAS[cab].naves[0],c=nv.c||centro(nv.p),svg=document.getElementById('mapsvg'),pt=svg.createSVGPoint();pt.x=c[0];pt.y=c[1];const q=pt.matrixTransform(svg.getScreenCTM());return[q.x,q.y,nv.n]}""", cab)
        await pg.evaluate("xy=>document.getElementById('mapsvg').dispatchEvent(new MouseEvent('click',{clientX:xy[0],clientY:xy[1],bubbles:true}))", xy); await pg.wait_for_timeout(800)
        i2 = await pg.evaluate("id=>st.inc.find(i=>i.id===id)", inc['id']); print('colocada en la nave', i2['nave']); assert i2['nave'] == xy[2] and i2['x'] is not None
        assert not errs, errs; await b.close(); print('OK t202')
asyncio.run(main())
