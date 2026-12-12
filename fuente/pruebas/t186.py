"""v252: la app de Agrícola Paloma (variante paloma-riego, lite.incaj) también tiene «Ajustar el incremento» en Cuentas del día,
para el administrador, los encargados y los regadores, y calcula igual que la app completa (a 1,8 con el abono un 15 % bajo → 2,10–2,15)."""
import asyncio, os, subprocess, sys, time
from playwright.async_api import async_playwright
env = {**os.environ, 'VARIANTE': 'paloma-riego'}
subprocess.run(['python3', 'build.py'], env=env, check=True, capture_output=True)
subprocess.run(['python3', 'build.py'], check=True, capture_output=True)
srv = subprocess.Popen(['python3', '-m', 'http.server', '8777'], cwd='netlify/paloma-riego', stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(1)
MOCK = open('mock-firebase.js').read()
PON = """((R,inc)=>{dosisReal=(b,x,cab)=>x.dosis*(R[b.principal]??1);nivel=b=>({rest:50,max:100});st.reg.inc={...(st.reg.inc||{}),[st.cab]:inc};st.incAj={};renderMain()})"""
def ok(c, m=''):
    if not c: raise AssertionError(m)
async def main():
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch(); ctx = await b.new_context(service_workers='block', viewport={'width': 430, 'height': 900}, locale='es-ES', timezone_id='Europe/Madrid')
            await ctx.route('https://www.gstatic.com/**', lambda r: r.fulfill(content_type='application/javascript', body=MOCK if 'app-compat' in r.request.url else ''))
            await ctx.route('https://api.open-meteo.com/**', lambda r: r.abort())
            pg = await ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
            await pg.goto('http://localhost:8777/'); await pg.evaluate('localStorage.clear()')
            await pg.evaluate("localStorage.setItem('mockfb',JSON.stringify({docs:{},users:{'juanjo.serrano3@gmail.com':'admin123'},cur:null}))")
            await pg.reload(); await pg.wait_for_timeout(600)
            await pg.fill('#nb_em', 'juanjo.serrano3@gmail.com'); await pg.fill('#nb_pw', 'admin123'); await pg.click('#nb_go'); await pg.wait_for_timeout(3500)
            ok(await pg.evaluate("!!(window.APP_LITE&&APP_LITE.incaj)"), 'es la variante de Paloma con incaj')
            await pg.evaluate("cerrarSplash();st.finca='pinta';st.cab='gas';st.tab='cuentas';renderAll()"); await pg.wait_for_timeout(600)
            await pg.evaluate(PON + "({kno3:.86,ca:.81,fe:.88,hno3:1.41},1.8)"); await pg.wait_for_timeout(300)
            t = await pg.inner_text('#incaj'); print(t.split('\n')[0:3]); ok('Pon el incremento a 2,10' in t or 'Pon el incremento a 2,15' in t, t)
            for rol in ["NUBE.user.admin=false;NUBE.user.encargado=true", "NUBE.user.admin=false;NUBE.user.encargado=false"]:
                r = await pg.evaluate(rol + ";renderMain();[rolDe(),!!document.querySelector('#incaj')]"); print(r); ok(r[1], r)
            print('errs', errs); await b.close(); return not errs
    finally:
        srv.terminate()
sys.exit(0 if asyncio.run(main()) else 1)
