"""Sin conexión: la app avisa arriba, guarda los cambios en el móvil («N cambios por subir») y los sube al volver la red («Todo lo guardado
sin conexión ya está en la nube»); sin red las lecturas salen al momento de lo guardado y con cobertura lenta a los 4 s (antes 10 s);
las fotos de trampas hechas sin cobertura (Plagas y Trampas QR) se guardan en el móvil y al volver la red se cuentan con un toque
(la de Trampas QR sin encender la cámara) y solo se borran al apuntar; y la app arranca sin red rápido y con los permisos de la persona
(un encargado sigue siendo encargado). Nube simulada con red simulada."""
import asyncio, time, base64
from playwright.async_api import async_playwright
MOCK = open('mock-firebase.js').read()
PNG = base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8/5+hHgAHggJ/PchI7wAAAABJRU5ErkJggg==')
ADMIN, ENC = 'juanjo.serrano3@gmail.com', 'pepe@finca.es'
async def red(ctx, pg, modo):
    await ctx.set_offline(modo == 'offline'); await pg.evaluate(f"window.__fbRed='{modo}';{'window.__fbOnline();' if modo == 'online' else ''}0")
async def barra(pg): return await pg.evaluate("(()=>{const b=document.querySelector('#redbar');return b&&!b.hidden?b.textContent:''})()")
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); ctx = await b.new_context(service_workers='block', viewport={'width': 430, 'height': 1000}, locale='es-ES', timezone_id='Europe/Madrid')
        pg = await ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        toasts = []; await pg.expose_function('pyToast', lambda t: toasts.append(t))
        await ctx.route('https://www.gstatic.com/**', lambda r: r.fulfill(content_type='application/javascript', body=MOCK if 'app-compat' in r.request.url else ''))
        await ctx.route('https://api.open-meteo.com/**', lambda r: r.abort())
        await pg.goto('http://localhost:8776/'); await pg.evaluate('localStorage.clear()')
        await pg.evaluate("localStorage.setItem('mockfb',JSON.stringify({docs:{},users:{'juanjo.serrano3@gmail.com':'admin123'},cur:null}))")
        await pg.reload(); await pg.wait_for_timeout(600)
        await pg.fill('#nb_em', ADMIN); await pg.fill('#nb_pw', 'admin123'); await pg.click('#nb_go'); await pg.wait_for_timeout(3500)
        await pg.evaluate("cerrarSplash();st.finca='pinta';st.cab='gas';st.tab='cuentas';renderAll();const _t=toast;window.toast=function(t){pyToast(String(t));return _t.apply(this,arguments)};0"); await pg.wait_for_timeout(800)
        assert await barra(pg) == '', 'con red no hay aviso'
        # ---- 1) sin red: aviso, cambio pendiente, lecturas al momento ----
        await red(ctx, pg, 'offline'); await pg.wait_for_timeout(300)
        t = await barra(pg); print('sin red:', t); assert 'Sin conexión' in t and 'lo guardado en el móvil' in t
        t0 = time.time(); await pg.evaluate("Store.mergeReg(st.fecha,{obs:{gas:'apunte sin red'}})"); dt = time.time() - t0
        print('guardar sin red: %.1f s' % dt); assert dt < 2.5, 'guardar no se queda esperando'
        await pg.wait_for_timeout(300); t = await barra(pg); print('pendiente:', t); assert '1 cambio por subir' in t
        t0 = time.time(); r = await pg.evaluate("Store.getReg(st.fecha)"); dt = time.time() - t0
        print('leer sin red: %.2f s' % dt, r.get('obs')); assert dt < 1.5 and r['obs']['gas'] == 'apunte sin red', 'sin red se lee al momento de lo guardado'
        assert await pg.evaluate("localStorage.getItem('abono.pendientes')") == '1'
        await pg.screenshot(path='pruebas/salida/t195-sin-red.png')
        # ---- 2) vuelve la red: se sube y se avisa ----
        await red(ctx, pg, 'online'); await pg.wait_for_timeout(1200)
        print('al volver:', repr(await barra(pg)), toasts[-2:])
        assert await barra(pg) == '' and any('ya está en la nube' in x for x in toasts)
        assert await pg.evaluate("localStorage.getItem('abono.pendientes')") is None
        # con red, guardar no saca avisos ni barra
        n = len(toasts); await pg.evaluate("Store.mergeReg(st.fecha,{obs:{gas:'con red'}})"); await pg.wait_for_timeout(500)
        assert await barra(pg) == '' and not any('nube' in x for x in toasts[n:])
        # ---- 3) cobertura lenta: lo guardado a los 4 s (antes 10 s) ----
        await pg.evaluate("window.__fbRed='lenta';0")
        t0 = time.time(); r = await pg.evaluate("Store.getReg(st.fecha)"); dt = time.time() - t0
        t = await barra(pg); print('lenta: %.1f s ·' % dt, t); assert 3.5 < dt < 6.5 and 'Cobertura lenta' in t and r['obs']['gas'] == 'con red'
        await pg.evaluate("window.__fbRed='online';0"); await pg.wait_for_timeout(7000)
        await pg.evaluate("Store.getReg(st.fecha)"); assert await barra(pg) == '', 'cuando el servidor contesta se quita el aviso'
        # ---- 4) Plagas: foto de trampa sin cobertura → se guarda → al volver la red se cuenta y se apunta ----
        await pg.evaluate("st.tab='plagas';renderAll();st.vv.listo=true;st.es.z='n3';window.__ia=0;iaFotoJson=async()=>{window.__ia++;return {trampa:'amarilla',mb:31,tri:2,tuta:0,estimado:false,confianza:84,calidad:'buena',notas:'ok'}};renderMain()"); await pg.wait_for_timeout(800)
        await red(ctx, pg, 'offline'); await pg.wait_for_timeout(300)
        await pg.set_input_files('[data-plfoto]', files=[{'name': 'placa.png', 'mimeType': 'image/png', 'buffer': PNG}]); await pg.wait_for_timeout(1200)
        t = await pg.text_content('#main'); assert await pg.evaluate("window.__ia") == 0 and 'queda guardada en el móvil' in t and 'Fotos de trampas por contar' in t, t[:300]
        assert '1 foto por contar' in await barra(pg)
        await pg.screenshot(path='pruebas/salida/t195-foto-guardada.png', full_page=True)
        await red(ctx, pg, 'online'); await pg.wait_for_timeout(800)
        print('al volver con foto:', toasts[-1]); assert any('1 foto de trampas por contar' in x for x in toasts)
        await pg.click('[data-pendc]'); await pg.wait_for_timeout(1800)
        assert await pg.evaluate("window.__ia") == 1 and await pg.locator('[data-plfv="mb"]').input_value() == '31'
        assert await pg.evaluate("st.pendFotos.length") == 1, 'sigue guardada hasta apuntar'
        await pg.click('[data-plfact="ok"]'); await pg.wait_for_timeout(800)
        assert await pg.evaluate("st.pendFotos.length") == 0 and 'Fotos de trampas por contar' not in await pg.text_content('#main')
        assert (await pg.evaluate("st.reg.trampa['gas:n3']"))['mb'] == 31
        # ---- 5) Trampas QR: sin cobertura al contar → se guarda y se cierra; luego se cuenta sin encender la cámara ----
        await pg.evaluate("""st.cfg.trampas=[{id:'T01',cab:'gas',z:'n3',tipo:'amarilla',nombre:'T01'}];window.__cam=0;navigator.mediaDevices.getUserMedia=async()=>{window.__cam++;throw new Error('no')};
          iaFotoJson=async()=>{window.__ia++;return {mb:12,tri:1,tuta:0,aux:0,aux_que:'',estimado:false,confianza:80,calidad:'buena',notas:'ok'}};0""")
        await pg.evaluate("trcAbrir('T01')"); await pg.wait_for_timeout(600)
        await pg.set_input_files('#trc_f', files=[{'name': 'placa.png', 'mimeType': 'image/png', 'buffer': PNG}]); await pg.wait_for_timeout(1200)
        cam0 = await pg.evaluate("window.__cam"); ia0 = await pg.evaluate("window.__ia")
        await red(ctx, pg, 'offline'); await pg.wait_for_timeout(300)
        await pg.click('[data-trc="contar"]'); await pg.wait_for_timeout(1200)
        assert await pg.locator('#trcam').count() == 0 and await pg.evaluate("window.__ia") == ia0, 'se guarda sin llamar a la IA'
        P = await pg.evaluate("st.pendFotos"); print('pendiente QR:', [(x['tipo'], x['trap']) for x in P]); assert len(P) == 1 and P[0]['tipo'] == 'trc' and P[0]['trap'] == 'T01'
        await red(ctx, pg, 'online'); await pg.wait_for_timeout(600)
        await pg.evaluate("st.tab='trampas';renderAll()"); await pg.wait_for_timeout(600)
        assert 'Fotos de trampas por contar' in await pg.text_content('#main') and 'Trampa T01' in await pg.text_content('#main')
        await pg.click('[data-pendc]'); await pg.wait_for_timeout(2500)
        print('contada desde la cola:', await pg.evaluate("({stage:st.trc&&st.trc.stage,mb:st.trc&&st.trc.res&&st.trc.res.mb,cam:window.__cam})"))
        assert await pg.evaluate("st.trc.stage") == 'res' and await pg.evaluate("st.trc.res.mb") == 12 and await pg.evaluate("window.__cam") == cam0, 'sin encender la cámara'
        await pg.click('[data-trc="apunta"]'); await pg.wait_for_timeout(1000)
        assert await pg.evaluate("st.pendFotos.length") == 0 and (await pg.evaluate("st.reg.trampa['gas:n3']"))['tr']['T01']['mb'] == 12
        # ---- 6) permisos: sin red no se pueden tocar (podría guardar una lista de usuarios incompleta) ----
        await ctx.set_offline(True)
        msg = await pg.evaluate("NUBE.baja('alguien@x.es').then(()=>'hecho',e=>e.msg)"); print('baja sin red:', msg); assert 'Necesitas conexión' in msg
        await ctx.set_offline(False)
        assert not errs, errs
        await ctx.close()
        # ---- 7) arranque sin red: rápido y con los permisos de la persona ----
        ctx = await b.new_context(service_workers='block', viewport={'width': 430, 'height': 1000}, locale='es-ES', timezone_id='Europe/Madrid')
        pg = await ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        await ctx.route('https://www.gstatic.com/**', lambda r: r.fulfill(content_type='application/javascript', body=MOCK if 'app-compat' in r.request.url else ''))
        await ctx.route('https://api.open-meteo.com/**', lambda r: r.abort())
        acc = {'emails': [ADMIN, ENC], 'info': {ENC: {'nombre': 'Pepe', 'encargado': True, 'fincas': ['pinta']}}}
        await pg.goto('http://localhost:8776/'); await pg.evaluate('localStorage.clear()')
        await pg.evaluate("d=>localStorage.setItem('mockfb',JSON.stringify(d))", {'docs': {'abonado_acceso/usuarios': acc}, 'users': {ADMIN: 'admin123', ENC: 'clave123'}, 'cur': None})
        await pg.reload(); await pg.wait_for_timeout(600)
        await pg.fill('#nb_em', ENC); await pg.fill('#nb_pw', 'clave123'); await pg.click('#nb_go'); await pg.wait_for_timeout(4000)
        assert await pg.evaluate("NUBE.user.encargado") is True and await pg.evaluate("localStorage.getItem('abono.perm.'+'%s')" % ENC)
        # sin red de verdad al abrir: navigator.onLine=false y la nube sin contestar
        await pg.add_init_script("Object.defineProperty(Navigator.prototype,'onLine',{get(){return false},configurable:true});window.__fbRed='offline';")
        t0 = time.time(); await pg.reload()
        for _ in range(60):
            await pg.wait_for_timeout(250)
            if await pg.evaluate("!!(window.NUBE&&NUBE.user)"): break
        dt = time.time() - t0; U = await pg.evaluate("({e:NUBE.user.email,enc:NUBE.user.encargado,f:NUBE.user.fincas,acc:!!NUBE.acc})"); print('arranque sin red (con caché): %.1f s' % dt, U)
        assert dt < 5 and U['enc'] is True and U['f'] == ['pinta'], 'rápido y con sus permisos'
        await pg.wait_for_timeout(1500); t = await barra(pg); print('barra al abrir sin red:', t); assert 'Sin conexión' in t
        # el móvil sin nada de la nube en caché: entra con la copia de sus permisos, y esa copia no pasa a ser la lista de usuarios
        await pg.add_init_script("window.__fbSinCache=true;")
        t0 = time.time(); await pg.reload()
        for _ in range(60):
            await pg.wait_for_timeout(250)
            if await pg.evaluate("!!(window.NUBE&&NUBE.user)"): break
        dt = time.time() - t0; U = await pg.evaluate("({enc:NUBE.user.encargado,f:NUBE.user.fincas,acc:NUBE.acc})"); print('arranque sin red (sin caché): %.1f s' % dt, U)
        assert dt < 5 and U['enc'] is True and U['f'] == ['pinta'] and U['acc'] is None
        assert not errs, errs
        print('OK'); await b.close()
asyncio.run(main())
