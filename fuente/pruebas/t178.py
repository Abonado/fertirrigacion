"""Satélite: mapa a pantalla completa (Leaflet): moverse, tocar un recinto SIGPAC, dibujar una zona, analizar y guardar.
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
async def servidor(route):
    rq = route.request
    if rq.method == 'GET': return await route.fulfill(status=200, headers={'access-control-allow-origin': '*', 'content-type': 'application/json'}, body='{"ok": true, "configurado": true, "proveedor": "OpenAI"}')
    if rq.method == 'OPTIONS': return await route.fulfill(status=204, headers=CORS)
    ruta = rq.url.rstrip('/').split('/')[-1]; b = json.loads(rq.post_data or '{}'); llamadas.append(ruta)
    assert rq.headers.get('authorization', '').startswith('Bearer tok-'), 'falta el token'
    if ruta == 'recinto':
        o = {'ok': True, 'encontrado': True, 'ref': [30, 3, 0, 0, 19, 90, 2], 'uso': 'CI', 'sup': 4.27, 'alt': 40, 'pend': 2.1, 'geom': GEOM}
    elif ruta == 'serie':
        d = dt.date.fromisoformat(b['desde']); fin = dt.date.fromisoformat(b['hasta']); pts = []; i = 0
        while d <= fin:
            n = 0.62 + 0.05 * math.sin(i / 9)
            if (fin - d).days < 12: n -= 0.12          # bajada al final
            pts.append({'f': d.isoformat(), 'n': round(n, 3), 'p10': round(n - 0.1, 3), 'p50': round(n, 3), 'p90': round(n + 0.08, 3), 'w': round(0.2 + 0.04 * math.cos(i / 7), 3), 'c': 0.95})
            d += dt.timedelta(days=5); i += 1
        o = {'ok': True, 'puntos': pts, 'desde': b['desde'], 'hasta': b['hasta']}
    elif ruta == 'imagen':
        o = {'ok': True, 'png': png_ndvi(24, 18), 'w': 24, 'h': 18, 'bbox': [-178218.0, 4493400.0, -177940.0, 4493630.0], 'fecha': b['fecha'], 'tipo': b['tipo']}
        # bbox real de GEOM en Mercator
        R = 6378137; xs = [R * p[0] * math.pi / 180 for p in GEOM['coordinates'][0]]; ys = [R * math.log(math.tan(math.pi / 4 + p[1] * math.pi / 360)) for p in GEOM['coordinates'][0]]
        o['bbox'] = [min(xs), min(ys), max(xs), max(ys)]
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
        await ctx.route('https://nominatim.openstreetmap.org/**', lambda r: r.fulfill(headers={'access-control-allow-origin': '*', 'content-type': 'application/json'}, body=json.dumps([{'boundingbox': ['37.38', '37.41', '-1.61', '-1.58']}])))
        await ctx.route('https://sat.prueba.workers.dev/**', servidor)
        await pg.goto('http://localhost:8776/'); await pg.evaluate('localStorage.clear()')
        await pg.evaluate("localStorage.setItem('mockfb',JSON.stringify({docs:{},users:{'juanjo.serrano3@gmail.com':'admin123'},cur:null}))")
        await pg.reload(); await pg.wait_for_timeout(600)
        await pg.fill('#nb_em', 'juanjo.serrano3@gmail.com'); await pg.fill('#nb_pw', 'admin123'); await pg.click('#nb_go'); await pg.wait_for_timeout(3500)
        await pg.evaluate("(()=>{cerrarSplash();st.finca='pinta';st.cfg.satUrl='https://sat.prueba.workers.dev';st.savedCfg.satUrl=st.cfg.satUrl;st.tab='satelite';renderAll()})()"); await pg.wait_for_timeout(1200)
        assert await pg.locator('[data-sat-act="mapa"]').count() == 1
        # se abre el mapa a pantalla completa
        await pg.click('[data-sat-act="mapa"]'); await pg.wait_for_selector('#smap .leaflet-tile-loaded', timeout=8000); await pg.wait_for_timeout(500)
        box = await pg.locator('#smap').bounding_box(); print('mapa:', box)
        assert box['width'] >= 429 and box['height'] >= 899
        assert await pg.locator('#smap .leaflet-tile-loaded').count() > 0 and await pg.locator('#smap [data-sm="analizar"]').is_disabled()
        await pg.screenshot(path='pruebas/salida/t75-mapa-inicio.png')
        # moverse: arrastrar y acercar cambia el centro y el zoom
        c0 = await pg.evaluate("MG.mp.getCenter().lat+','+MG.mp.getCenter().lng+','+MG.mp.getZoom()")
        await pg.mouse.move(200, 400); await pg.mouse.down(); await pg.mouse.move(120, 330, steps=8); await pg.mouse.up(); await pg.wait_for_timeout(300)
        await pg.click('#smap .leaflet-control-zoom-in'); await pg.wait_for_timeout(500)
        c1 = await pg.evaluate("MG.mp.getCenter().lat+','+MG.mp.getCenter().lng+','+MG.mp.getZoom()"); print('centro', c0, '->', c1); assert c0 != c1
        # buscar un sitio
        await pg.fill('#sm_q', 'Lorca'); await pg.press('#sm_q', 'Enter'); await pg.wait_for_timeout(900)
        z = await pg.evaluate("MG.mp.getBounds().contains([37.395,-1.595])"); assert z, 'la búsqueda debe llevar al sitio'
        await pg.fill('#sm_q', '37.3960, -1.5995'); await pg.press('#sm_q', 'Enter'); await pg.wait_for_timeout(500)
        assert abs(await pg.evaluate("MG.mp.getCenter().lat") - 37.396) < 0.001
        # tocar un recinto SIGPAC
        await pg.mouse.click(215, 350); await pg.wait_for_timeout(900)
        assert 'SIGPAC 30-3-0-0-19-90-2' in await pg.inner_text('#smpanel') and not await pg.locator('#smap [data-sm="analizar"]').is_disabled()
        await pg.screenshot(path='pruebas/salida/t75-mapa-recinto.png')
        # cambiar a dibujar: se limpia la selección y tocar 3 esquinas
        await pg.click('[data-sm="modo"][data-v="dibujo"]'); assert await pg.locator('#smap [data-sm="analizar"]').is_disabled()
        for x, y in [(120, 300), (330, 310), (300, 470), (140, 460)]:
            await pg.mouse.click(x, y); await pg.wait_for_timeout(120)
        assert await pg.locator('#smap .smv').count() == 4
        t = await pg.inner_text('#smpanel'); print('panel:', t[:90].replace('\n', ' ')); assert 'Zona de' in t
        await pg.click('[data-sm="deshacer"]'); assert await pg.locator('#smap .smv').count() == 3
        # arrastrar una esquina
        m = pg.locator('#smap .smv').nth(0); bx = await m.bounding_box(); a0 = await pg.evaluate("JSON.stringify(MG.pts[0])")
        await pg.mouse.move(bx['x'] + 17, bx['y'] + 17); await pg.mouse.down(); await pg.mouse.move(bx['x'] + 40, bx['y'] + 60, steps=6); await pg.mouse.up(); await pg.wait_for_timeout(200)
        assert a0 != await pg.evaluate("JSON.stringify(MG.pts[0])"), 'la esquina debe moverse'
        # una zona que se cruza no se deja analizar
        await pg.evaluate("MG.pts=[[-1.60,37.39],[-1.59,37.40],[-1.59,37.39],[-1.60,37.40]];smPanel()"); assert await pg.locator('#smap [data-sm="analizar"]').is_disabled() and 'se cruza' in await pg.inner_text('#smpanel')
        # y una enorme tampoco
        await pg.evaluate("MG.pts=[[-1.9,37.0],[-1.0,37.0],[-1.0,37.9],[-1.9,37.9]];smPanel()"); assert 'demasiado grande' in await pg.inner_text('#smpanel')
        await pg.evaluate("MG.pts=[[-1.6010,37.3950],[-1.5985,37.3952],[-1.5983,37.3968],[-1.6006,37.3971]];smPanel()")
        await pg.screenshot(path='pruebas/salida/t75-mapa-dibujo.png')
        # analizar
        n0 = len(llamadas); await pg.click('[data-sm="analizar"]'); await pg.wait_for_selector('#smap .smov', timeout=8000); await pg.wait_for_timeout(300)
        print('llamadas:', llamadas[n0:]); assert 'serie' in llamadas[n0:] and 'imagen' in llamadas[n0:]
        t = await pg.inner_text('#smpanel'); assert 'Vigor' in t and await pg.locator('#smpanel .smspark').count() == 2 and 'Humedad de la hoja (NDMI)' in t and 'Fecha de la imagen' in t, t
        await pg.screenshot(path='pruebas/salida/t75-mapa-analisis.png')
        await pg.click('[data-sm="tipo"][data-v="rel"]'); await pg.wait_for_timeout(800); assert await pg.locator('#smap .smov').count() == 1
        # guardar como parcela dibujada
        await pg.click('[data-sm="guardar"]'); await pg.fill('#smf_n', 'Zona de prueba'); await pg.fill('#smf_c', 'Limonero')
        await pg.screenshot(path='pruebas/salida/t75-mapa-guardar.png')
        await pg.click('[data-sm="guardar-si"]'); await pg.wait_for_timeout(2500)
        assert await pg.locator('#smap').count() == 0, 'el mapa se cierra al guardar'
        p0 = await pg.evaluate("(()=>{const p=st.sat[0];return {n:p.nombre,ref:p.ref,sup:p.sup,serie:p.serie.length,sel:st.satSel===p.id}})()"); print('parcela:', p0)
        assert p0['n'] == 'Zona de prueba' and p0['ref'] is None and 0.3 < p0['sup'] < 6 and p0['serie'] > 50 and p0['sel']
        assert 'Zona dibujada en el mapa' in await pg.inner_text('#main')
        # ver la ficha en el mapa grande, con el contorno y la imagen
        await pg.click('[data-sat-act="mapa-p"]'); await pg.wait_for_selector('#smap .smov', timeout=8000)
        assert 'Abrir la ficha' in await pg.inner_text('#smpanel')
        await pg.screenshot(path='pruebas/salida/t75-mapa-ficha.png')
        # el atrás del móvil cierra el mapa
        await pg.go_back(); await pg.wait_for_timeout(500); assert await pg.locator('#smap').count() == 0
        # se abre otra vez y Escape lo cierra; con la lista sin parcelas la capa de mapa cambia
        await pg.click('[data-sat-act="volver"]'); await pg.click('[data-sat-act="mapa"]'); await pg.wait_for_selector('#smap .leaflet-tile-loaded')
        await pg.click('[data-sm="capa"]'); assert await pg.evaluate("MG.capa") == 'mapa'
        await pg.keyboard.press('Escape'); await pg.wait_for_timeout(200); assert await pg.locator('#smap').count() == 0
        assert await pg.evaluate("document.documentElement.style.overflow") == ''
        print('errs', errs); await b.close(); sys.exit(1 if errs else 0)
asyncio.run(main())
