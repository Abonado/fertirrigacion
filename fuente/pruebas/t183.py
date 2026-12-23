"""v248 (v271): un encargado que entra con la nube lenta (más de 8 s para leer los permisos) ya no se queda de trabajador: la app vuelve a
leer sus permisos a los pocos segundos, sin recargar, y le salen los botones de editar del almacén."""
import asyncio, sys
from playwright.async_api import async_playwright
MOCK = open('mock-firebase.js').read()
MOCK = MOCK.replace("async get(o){await sleep(5);await redLee(o);if(!allowed(path,false))", "async get(o){await sleep(path.endsWith('acceso/usuarios')&&localStorage.getItem('slowAcc')?9500:5);await redLee(o);if(!allowed(path,false))", 1)
assert 'slowAcc' in MOCK, 'el mock cambió: ajusta la prueba'
def ok(c, m=''):
    if not c: print('FALLA', m); sys.exit(1)
async def entrar(pg, em, pw):
    await pg.fill('#nb_em', em); await pg.fill('#nb_pw', pw); await pg.click('#nb_go')
async def botones(pg):
    await pg.evaluate("cerrarSplash();st.finca='pinta';st.cab='gas';st.tab='almacen';renderAll()"); await pg.wait_for_timeout(500)
    return await pg.evaluate("[rolDe(),document.querySelectorAll('[data-act=\"aj-save\"]').length,document.querySelectorAll('[data-act=\"gc-edit\"]').length]")
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(service_workers='block', viewport={'width': 1280, 'height': 900}, locale='es-ES')
        pg = await ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        await ctx.route('https://www.gstatic.com/**', lambda r: r.fulfill(content_type='application/javascript', body=MOCK if 'app-compat' in r.request.url else ''))
        await ctx.route('https://api.open-meteo.com/**', lambda r: r.abort())
        await pg.goto('http://localhost:8776/'); await pg.evaluate('localStorage.clear()')
        await pg.evaluate("localStorage.setItem('mockfb',JSON.stringify({docs:{},users:{'juanjo.serrano3@gmail.com':'admin123','enc@demo.es':'enc12345'},cur:null}))")
        await pg.reload(); await pg.wait_for_timeout(600)
        await entrar(pg, 'juanjo.serrano3@gmail.com', 'admin123'); await pg.wait_for_timeout(3500)
        await pg.evaluate("(async()=>{await NUBE.alta('Encargado Demo','enc@demo.es','enc12345');await NUBE.setEncargado('enc@demo.es',true)})()"); await pg.wait_for_timeout(800)
        # 1) con la nube normal, el encargado ve los botones
        await pg.evaluate("NUBE.auth.signOut()"); await pg.wait_for_timeout(1500); await pg.reload(); await pg.wait_for_timeout(1200)
        await entrar(pg, 'enc@demo.es', 'enc12345'); await pg.wait_for_timeout(3500)
        r = await botones(pg); print('nube normal:', r); ok(r[0] == 'encargado' and r[1] == 1 and r[2] >= 1, r)
        # 2) con la nube lenta entra sin permisos (la app avisa de que va sin conexión) y a los pocos segundos los recupera solo
        await pg.evaluate("NUBE.auth.signOut();localStorage.setItem('slowAcc','1')"); await pg.wait_for_timeout(1500); await pg.reload(); await pg.wait_for_timeout(1200)
        await entrar(pg, 'enc@demo.es', 'enc12345'); await pg.wait_for_timeout(9500)
        r = await botones(pg); print('nube lenta, al entrar:', r); ok(r[0] == 'encargado' and r[1] == 1, 'v271: entra ya como encargado con la copia de sus permisos guardada en el móvil')
        await pg.evaluate("localStorage.removeItem('slowAcc')"); await pg.wait_for_timeout(7000)
        r = await botones(pg); print('unos segundos después, sin recargar:', r); ok(r[0] == 'encargado' and r[1] == 1 and r[2] >= 1, 'recupera el rol de encargado solo')
        print('errs', errs); await b.close(); sys.exit(1 if errs else 0)
asyncio.run(main())
