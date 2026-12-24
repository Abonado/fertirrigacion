"""Arranque sin conexión con la nube: si la comprobación de acceso no contesta en 8 s, la app entra con lo guardado en el dispositivo
y avisa «Sin conexión con la nube», en vez de quedarse cargando para siempre. Con conexión normal, no avisa."""
import asyncio, sys, time
from playwright.async_api import async_playwright
MOCK = open('mock-firebase.js').read()
GET = "async get(o){await sleep(5);"
assert MOCK.count(GET) >= 1
MOCK_COLGADO = MOCK.replace(GET, "async get(o){if(window.__colgar&&path.endsWith('acceso/usuarios'))return new Promise(()=>{});await sleep(5);", 1)
def ok(c, m=''):
    if not c: print('FALLA', m); sys.exit(1)
async def entrar(b, mock, colgar):
    ctx = await b.new_context(service_workers='block', viewport={'width': 1366, 'height': 768}, locale='es-ES')
    pg = await ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    await ctx.route('https://www.gstatic.com/**', lambda r: r.fulfill(content_type='application/javascript', body=mock if 'app-compat' in r.request.url else ''))
    await ctx.route('https://api.open-meteo.com/**', lambda r: r.abort()); await ctx.route('https://archive-api.open-meteo.com/**', lambda r: r.abort())
    await pg.goto('http://localhost:8776/'); await pg.evaluate('localStorage.clear()')
    await pg.evaluate("localStorage.setItem('mockfb',JSON.stringify({docs:{},users:{'juanjo.serrano3@gmail.com':'admin123'},cur:null}))")
    await pg.reload(); await pg.wait_for_timeout(700)
    await pg.fill('#nb_em', 'juanjo.serrano3@gmail.com'); await pg.fill('#nb_pw', 'admin123')
    if colgar: await pg.evaluate('window.__colgar=true')
    t0 = time.time(); await pg.click('#nb_go')
    return ctx, pg, errs, t0
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        # 1) la nube no contesta: a los ~8 s entra y avisa
        ctx, pg, errs, t0 = await entrar(b, MOCK_COLGADO, True)
        await pg.wait_for_timeout(4000)
        ok(await pg.locator('#nb').count() == 1 and 'Comprobando acceso' in await pg.text_content('#nb'), 'a los 4 s aún espera')
        await pg.wait_for_selector('#nb', state='detached', timeout=9000); seg = time.time() - t0
        ok(5.5 < seg < 12, f'entra a los {seg:.1f} s')   # v271: espera 6 s a la nube
        await pg.wait_for_timeout(1200)
        tx = await pg.evaluate("document.body.innerText")
        ok('Sin conexión con la nube' in tx, 'avisa')
        ok(await pg.evaluate("document.querySelector('#main').innerText.trim().length") > 10, 'la app pinta')
        ok(not errs, str(errs)); await ctx.close()
        # 2) con nube normal: entra enseguida y no avisa
        ctx, pg, errs, t0 = await entrar(b, MOCK, False)
        await pg.wait_for_selector('#nb', state='detached', timeout=6000); seg = time.time() - t0
        await pg.wait_for_timeout(1200)
        ok(seg < 5, f'con nube tarda {seg:.1f} s')
        ok('Sin conexión con la nube' not in await pg.evaluate("document.body.innerText"), 'no avisa con nube')
        ok(not errs, str(errs)); await ctx.close()
        print('T180 OK'); print('errs', errs); await b.close()
asyncio.run(main())
