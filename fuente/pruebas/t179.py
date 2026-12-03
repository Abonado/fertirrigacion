"""Satélite: comparador de zonas A y B en el mapa grande: curvas, diferencia y cambio antes/después de la fecha del tratamiento.
El servidor de satélite, Open-Meteo, las teselas y Nominatim se simulan."""
import asyncio, sys, json, math, base64, io, datetime as dt
from zoneinfo import ZoneInfo
from playwright.async_api import async_playwright
from PIL import Image
MOCK = open('mock-firebase.js').read()
TZ = ZoneInfo('Europe/Madrid')
ahora = dt.datetime.now(TZ)
hoy = ahora.date()

def png_ndvi(w, h):
    im = Image.new('RGBA', (w, h))
    for x in range(w):
        for y in range(h):
            v = 0.5 + 0.5 * math.sin(x / 3) * math.cos(y / 4)
            im.putpixel((x, y), (int(200 - 150 * v), int(120 + 100 * v), 60, 255))
    b = io.BytesIO(); im.save(b, 'PNG'); return base64.b64encode(b.getvalue()).decode()
def jpg_orto():
    im = Image.new('RGB', (64, 64), (150, 140, 110))
    for x in range(0, 64, 8):
        for y in range(64): im.putpixel((x, y), (90, 120, 70))
    b = io.BytesIO(); im.save(b, 'JPEG'); return b.getvalue()
ORTO = jpg_orto()

def radiacion():
    t, v = [], []
    d0 = hoy - dt.timedelta(days=35)
    for i in range(36 * 24):
        x = dt.datetime.combine(d0, dt.time(0), TZ) + dt.timedelta(hours=i)
        if x.date() > hoy: break
        t.append(x.strftime('%Y-%m-%dT%H:%M'))
        k = 0.6 if x.date().day % 7 == 0 else 1.0     # algún día nublado
        r = max(0, 700 * k * math.sin(math.pi * (x.hour - 7) / 12)) if 7 <= x.hour <= 19 else 0
        v.append(None if x > ahora else round(r, 1))
    return {'hourly': {'time': t, 'shortwave_radiation': v}, 'hourly_units': {'shortwave_radiation': 'W/m²'}}
RAD = radiacion()

CORS = {'access-control-allow-origin': '*', 'access-control-allow-headers': 'content-type, authorization', 'access-control-allow-methods': 'POST, OPTIONS'}
GEOM = {'type': 'Polygon', 'coordinates': [[[-1.6010, 37.3950], [-1.5985, 37.3952], [-1.5983, 37.3968], [-1.6006, 37.3971], [-1.6010, 37.3950]]]}
llamadas = []
GEOM2 = {'type': 'Polygon', 'coordinates': [[[-1.5900, 37.3950], [-1.5880, 37.3952], [-1.5878, 37.3968], [-1.5896, 37.3971], [-1.5900, 37.3950]]]}
FT = hoy - dt.timedelta(days=30)
nrec = [0]
async def servidor(route):
    rq = route.request
    if rq.method == 'GET': return await route.fulfill(status=200, headers={'access-control-allow-origin': '*', 'content-type': 'application/json'}, body='{"ok": true, "configurado": true, "proveedor": "OpenAI"}')
    if rq.method == 'OPTIONS': return await route.fulfill(status=204, headers=CORS)
    ruta = rq.url.rstrip('/').split('/')[-1]; b = json.loads(rq.post_data or '{}'); llamadas.append(ruta)
    if ruta == 'recinto':
        nrec[0] += 1; g = GEOM if nrec[0] == 1 else GEOM2
        o = {'ok': True, 'encontrado': True, 'ref': [30, 3, 0, 0, 19, 90, nrec[0]], 'uso': 'CI', 'sup': 4.27, 'alt': 40, 'pend': 2.1, 'geom': g}
    elif ruta == 'serie':
        esB = b['geom']['coordinates'][0][0][0] > -1.600
        d = dt.date.fromisoformat(b['desde']); fin = dt.date.fromisoformat(b['hasta']); pts = []; i = 0
        while d <= fin:
            n = 0.62 + 0.05 * math.sin(i / 9); w = 0.2 + 0.04 * math.cos(i / 7)
            if esB: n -= (0.05 if d < FT else 0.15); w -= 0.02       # B: por debajo de A; tras el tratamiento, la diferencia crece 0,10
            pts.append({'f': d.isoformat(), 'n': round(n, 3), 'p10': round(n - 0.1, 3), 'p50': round(n, 3), 'p90': round(n + 0.08, 3), 'w': round(w, 3), 'c': 0.95})
            d += dt.timedelta(days=5); i += 1
        o = {'ok': True, 'puntos': pts, 'desde': b['desde'], 'hasta': b['hasta']}
    elif ruta == 'imagen':
        R = 6378137; xs = [R * p[0] * math.pi / 180 for p in GEOM['coordinates'][0]]; ys = [R * math.log(math.tan(math.pi / 4 + p[1] * math.pi / 360)) for p in GEOM['coordinates'][0]]
        o = {'ok': True, 'png': png_ndvi(24, 18), 'w': 24, 'h': 18, 'bbox': [min(xs), min(ys), max(xs), max(ys)], 'fecha': b['fecha'], 'tipo': b['tipo']}
    else: o = {'error': 'ruta'}
    await route.fulfill(status=200, headers={**CORS, 'content-type': 'application/json'}, body=json.dumps(o))

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); ctx = await b.new_context(service_workers='block', viewport={'width': 430, 'height': 900}, locale='es-ES', timezone_id='Europe/Madrid')
        pg = await ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        await ctx.route('https://www.gstatic.com/**', lambda r: r.fulfill(content_type='application/javascript', body=MOCK if 'app-compat' in r.request.url else ''))
        await ctx.route('https://api.open-meteo.com/**', lambda r: r.abort())
        await ctx.route('https://satellite-api.open-meteo.com/**', lambda r: r.fulfill(headers={'access-control-allow-origin': '*', 'content-type': 'application/json'}, body=json.dumps(RAD)))
        await ctx.route('https://www.ign.es/**', lambda r: r.fulfill(content_type='image/jpeg', body=ORTO))
        await ctx.route('https://tile.openstreetmap.org/**', lambda r: r.fulfill(content_type='image/jpeg', body=ORTO))
        await ctx.route('https://sat.prueba.workers.dev/**', servidor)
        await pg.goto('http://localhost:8776/'); await pg.evaluate('localStorage.clear()')
        await pg.evaluate("localStorage.setItem('mockfb',JSON.stringify({docs:{},users:{'juanjo.serrano3@gmail.com':'admin123'},cur:null}))")
        await pg.reload(); await pg.wait_for_timeout(600)
        await pg.fill('#nb_em', 'juanjo.serrano3@gmail.com'); await pg.fill('#nb_pw', 'admin123'); await pg.click('#nb_go'); await pg.wait_for_timeout(3500)
        await pg.evaluate("(()=>{cerrarSplash();st.finca='pinta';st.cfg.satUrl='https://sat.prueba.workers.dev';st.savedCfg.satUrl=st.cfg.satUrl;st.tab='satelite';renderAll()})()"); await pg.wait_for_timeout(1200)
        await pg.click('[data-sat-act="mapa"]'); await pg.wait_for_selector('#smap .leaflet-tile-loaded', timeout=8000)
        await pg.fill('#sm_q', '37.3960, -1.5995'); await pg.press('#sm_q', 'Enter'); await pg.wait_for_timeout(500)
        # zona A: se toca un recinto y se analiza
        await pg.mouse.click(215, 350); await pg.wait_for_timeout(900)
        assert 'SIGPAC 30-3-0-0-19-90-1' in await pg.inner_text('#smpanel')
        assert await pg.locator('[data-sm="comparar"]').count() == 0, 'sin analizar no hay botón de comparar'
        await pg.click('[data-sm="analizar"]'); await pg.wait_for_selector('#smap .smov', timeout=8000); await pg.wait_for_timeout(300)
        assert await pg.locator('[data-sm="comparar"]').count() == 1
        # empezar a comparar: se quita la imagen, A queda fija y se pide la zona B
        await pg.click('[data-sm="comparar"]'); await pg.wait_for_timeout(300)
        t = await pg.inner_text('#smpanel'); assert 'Comparando con la zona A' in t and 'Comparar con la zona A' in t, t
        assert await pg.locator('#smap .smov').count() == 0 and await pg.evaluate("!!MG.capaA && !MG.sel && MG.cmp.B===null")
        assert await pg.locator('#smap [data-sm="analizar"]').is_disabled()
        await pg.screenshot(path='pruebas/salida/t179-elegir-b.png')
        # zona B: otro recinto (sale en naranja)
        await pg.mouse.click(215, 350); await pg.wait_for_timeout(900)
        assert 'SIGPAC 30-3-0-0-19-90-2' in await pg.inner_text('#smpanel')
        assert await pg.evaluate("MG.capaSel.getLayers()[0].options.color") == '#E8833A'
        n0 = len(llamadas); await pg.click('[data-sm="analizar"]'); await pg.wait_for_selector('#smpanel .smcmpg', timeout=8000)
        assert llamadas[n0:] == ['serie'], llamadas[n0:]
        t = await pg.inner_text('#smpanel'); print('cmp:', t[:300].replace('\n', ' | '))
        assert 'Zona A' in t and 'Zona B' in t and 'por encima' in t and 'Fecha del tratamiento en A' in t and 'indicio, no una prueba' in t, t
        assert 'Antes del tratamiento' not in t, 'sin fecha no hay antes/después'
        assert await pg.evaluate("MG.fase") == 'cmp' and await pg.locator('#smpanel .smcmpg polyline').count() == 2
        await pg.screenshot(path='pruebas/salida/t179-comparacion.png')
        # con la fecha del tratamiento: antes +0,05, después +0,15, cambio +0,10
        await pg.fill('#sm_ft', FT.isoformat()); await pg.wait_for_timeout(300)
        t = await pg.inner_text('#smpanel'); assert '+0,05' in t and '+0,15' in t and '+0,10' in t and 'A ha mejorado respecto a B' in t, t
        assert await pg.locator('#smpanel .smcmpg line').count() == 1, 'línea del tratamiento'
        assert await pg.locator('#smpanel .pill.ok').count() == 1
        await pg.screenshot(path='pruebas/salida/t179-tratamiento.png')
        # humedad de la hoja: la diferencia es constante, el cambio es ruido
        await pg.click('[data-sm="cmpk"][data-v="w"]'); await pg.wait_for_timeout(200)
        t = await pg.inner_text('#smpanel'); assert 'dentro del ruido' in t and 'Humedad de la hoja del' in t, t
        # una fecha sin imágenes suficientes después avisa
        await pg.fill('#sm_ft', (hoy - dt.timedelta(days=2)).isoformat()); await pg.wait_for_timeout(200)
        assert 'al menos 2 imágenes comunes' in await pg.inner_text('#smpanel')
        # cambiar la zona B y volver a la A: se recupera su selección y su imagen
        await pg.click('[data-sm="cmp-b"]'); await pg.wait_for_timeout(200)
        assert await pg.evaluate("MG.fase") == 'sel' and 'Elige la zona B' in await pg.inner_text('#smpanel')
        await pg.click('[data-sm="cmp-a"]'); await pg.wait_for_selector('#smap .smov', timeout=8000)
        assert await pg.evaluate("MG.fase==='res' && !MG.cmp && !MG.capaA && !!MG.sel && !!MG.sel.ref && !!MG.capaSel")
        assert 'Comparar con otra zona' in await pg.inner_text('#smpanel')
        # B dibujada a mano: las esquinas salen en naranja
        await pg.click('[data-sm="comparar"]'); await pg.click('[data-sm="modo"][data-v="dibujo"]')
        for x, y in [(120, 300), (330, 310), (300, 470), (140, 460)]:
            await pg.mouse.click(x, y); await pg.wait_for_timeout(120)
        assert await pg.locator('#smap .smv.smvb').count() == 4
        await pg.evaluate("MG.pts=[[-1.5900,37.3950],[-1.5880,37.3952],[-1.5878,37.3968],[-1.5896,37.3971]];smPoli();smPanel()")
        assert await pg.evaluate("MG.poli.options.color") == '#E8833A'
        await pg.click('[data-sm="analizar"]'); await pg.wait_for_selector('#smpanel .smcmpg', timeout=8000)
        await pg.click('[data-sm="cmp-a"]'); await pg.wait_for_selector('#smap .smov', timeout=8000)
        assert await pg.evaluate("MG.fase==='res' && MG.modo==='sigpac' && !!MG.sel.ref && MG.vert.length===0 && !MG.poli")
        # guardar la zona A sigue funcionando con su recinto
        await pg.click('[data-sm="guardar"]'); await pg.fill('#smf_n', 'Zona A'); await pg.click('[data-sm="guardar-si"]'); await pg.wait_for_timeout(2500)
        assert await pg.evaluate("st.sat[0].nombre==='Zona A' && !!st.sat[0].ref")
        print('errs', errs); await b.close(); sys.exit(1 if errs else 0)
asyncio.run(main())
