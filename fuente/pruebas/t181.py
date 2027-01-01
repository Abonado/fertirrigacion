"""v245: variante de Paloma — la carpeta de los partes en el PC está en la pestaña «Parte» (allí no hay Ajustes para el personal), una carpeta
por cabezal (cada cabezal solo escribe en la suya, dentro por mes) y, al guardar el día, el parte de cada cabezal con datos se escribe solo en su
carpeta, sin descargar nada. Un cabezal sin carpeta elegida no escribe en ninguna otra.
Sin carpeta elegida: no hace nada. La app completa no cambia (sin esa sección en Parte, sin guardado automático)."""
import asyncio, os, subprocess, time
from playwright.async_api import async_playwright
env = {**os.environ, 'VARIANTE': 'paloma-riego'}
subprocess.run(['python3', 'build.py'], env=env, check=True, capture_output=True)
subprocess.run(['python3', 'build.py'], check=True, capture_output=True)
srv = subprocess.Popen(['python3', '-m', 'http.server', '8777'], cwd='netlify/paloma-riego', stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(1)
MOCK = open('mock-firebase.js').read()
FAKE = """(()=>{const fs={};window.__fs=fs;window.__perm='granted';window.__dl=0;
  const dir=(ruta)=>({kind:'directory',name:ruta.split('/').pop(),queryPermission:async()=>window.__perm,requestPermission:async()=>window.__perm,
    getDirectoryHandle:async(n)=>dir(ruta+'/'+n),
    getFileHandle:async(n)=>({createWritable:async()=>{let b=null;return{write:async x=>{b=x},close:async()=>{fs[ruta+'/'+n]=b.size}}}})});
  const mem={'grande|fra':dir('Franco'),'grande|pla':dir('Planos')};window.idbTodo=async()=>({...mem});window.idbGet=async x=>mem[x]||null;window.idbSet=async(x,v)=>{if(v==null)delete mem[x];else mem[x]=v;return true};
  window.saveBlob=async()=>{window.__dl++}})()"""
def ok(c, m):
    if not c: raise AssertionError(m)
async def entra(ctx, url):
    pg = await ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    await pg.goto(url); await pg.evaluate('localStorage.clear()')
    await pg.evaluate("localStorage.setItem('mockfb',JSON.stringify({docs:{},users:{'juanjo.serrano3@gmail.com':'admin123'},cur:null}))")
    await pg.reload(); await pg.wait_for_timeout(600)
    await pg.fill('#nb_em', 'juanjo.serrano3@gmail.com'); await pg.fill('#nb_pw', 'admin123'); await pg.click('#nb_go'); await pg.wait_for_timeout(3500)
    return pg, errs
DATO = "(()=>{for(const cab of ['fra','pla','gas']){const b=bidonesDe(cab).find(x=>x.cabezales.length===1)||bidonesDe(cab)[0];st.reg.cm[b.id]=12;st.regMod.add('cm.'+b.id)}st.dirtyReg=true})()"
async def main():
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch(); ctx = await b.new_context(service_workers='block', viewport={'width': 1280, 'height': 800}, locale='es-ES', timezone_id='Europe/Madrid')
            await ctx.clock.set_system_time(__import__('datetime').datetime.now().replace(day=15, hour=10, minute=0))
            await ctx.route('https://www.gstatic.com/**', lambda r: r.fulfill(content_type='application/javascript', body=MOCK if 'app-compat' in r.request.url else ''))
            await ctx.route('https://api.open-meteo.com/**', lambda r: r.abort())
            pg, errs = await entra(ctx, 'http://localhost:8777/')
            await pg.evaluate(FAKE)
            await pg.evaluate("st.carp=null;carpCargar()"); await pg.wait_for_timeout(300)
            await pg.evaluate("cerrarSplash();st.finca='pinta';st.cab='fra';st.tab='parte';renderAll()"); await pg.wait_for_timeout(600)
            # 1) la sección de carpetas está en «Parte», una por cabezal
            ok(await pg.locator('h3:text-is("Carpeta de los partes de cada cabezal")').count() == 1, 'sección de carpetas en Parte')
            ok(await pg.locator('[data-act="carp-elegir"]').count() >= 10, 'una carpeta por cabezal y tipo: ' + str(await pg.locator('[data-act="carp-elegir"]').count()))
            ok('Franco' in await pg.text_content('#main') and 'Planos' in await pg.text_content('#main'), 'muestra las carpetas elegidas')
            # 2) al guardar el día cada parte va solo a la carpeta de su cabezal (sin subcarpeta de cabezal), y no se descarga nada
            await pg.evaluate(DATO); await pg.evaluate('saveReg()'); await pg.wait_for_timeout(7000)
            fs = await pg.evaluate('window.__fs'); print('archivos:', fs, 'descargas:', await pg.evaluate('window.__dl'))
            ok(len(fs) == 2 and all(v > 1000 for v in fs.values()), 'dos partes: ' + str(list(fs)))
            rutas = sorted(fs)
            ok(__import__('re').match(r'Franco/20\d\d-',rutas[0]) and 'Control de riegos Franco' in rutas[0], rutas[0])
            ok(__import__('re').match(r'Planos/20\d\d-',rutas[1]) and 'Control de riegos Planos' in rutas[1], rutas[1])
            ok(all(r.count('/') == 2 for r in rutas), 'solo carpeta/mes/archivo: ' + str(rutas))
            ok(not any('Gasolinera' in r for r in rutas), 'Gasolinera no tiene carpeta: no escribe en ninguna otra')
            ok(await pg.evaluate('window.__dl') == 0, 'no descarga nada')
            tx = (await pg.evaluate("document.body.innerText")).lower(); ok('guardado' in tx, 'avisa')
            # 3) sin permiso: avisa y no descarga
            await pg.evaluate("window.__fs={};window.__perm='prompt';window.__dl=0"); await pg.evaluate(DATO); await pg.evaluate('saveReg()'); await pg.wait_for_timeout(5000)
            ok(await pg.evaluate('Object.keys(window.__fs).length') == 0 and await pg.evaluate('window.__dl') == 0, 'sin permiso: nada escrito ni descargado')
            # 4) sin carpeta elegida: no hace nada
            await pg.evaluate("window.__perm='granted';for(const k of Object.keys(st.carp))st.carp[k]=null;window.__dl=0"); await pg.evaluate(DATO); await pg.evaluate('saveReg()'); await pg.wait_for_timeout(4000)
            ok(await pg.evaluate('window.__dl') == 0 and await pg.evaluate('Object.keys(window.__fs).length') == 0, 'sin carpeta: no hace nada')
            ok(not errs, str(errs)); await pg.close()
            # 5) la app completa no cambia
            pg2, errs2 = await entra(ctx, 'http://localhost:8776/')
            await pg2.evaluate(FAKE); await pg2.evaluate("st.carp=null;carpCargar()"); await pg2.wait_for_timeout(300)
            await pg2.evaluate("cerrarSplash();st.finca='pinta';st.cab='fra';st.tab='parte';renderAll()"); await pg2.wait_for_timeout(500)
            ok(await pg2.locator('h3:text-is("Carpetas de los partes en este ordenador")').count() == 0, 'la completa no lleva la sección en Parte')
            await pg2.evaluate(DATO); await pg2.evaluate('saveReg()'); await pg2.wait_for_timeout(4000)
            ok(await pg2.evaluate('Object.keys(window.__fs).length') == 0, 'la completa no escribe sola')
            ok(not errs2, str(errs2))
            print('T181 OK'); print('errs', errs2); await b.close()
    finally:
        srv.terminate()
asyncio.run(main())
