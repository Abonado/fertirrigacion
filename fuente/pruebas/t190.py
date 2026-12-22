"""Trampas FIELD & DATA con QR: alta de trampas en Plagas (una normal y otra con LED, que no cuenta para el riesgo), etiqueta QR para imprimir,
cámara de trampas: una foto (sintética) con la placa amarilla y su QR → la app lee el QR, recorta la placa, comprueba la foto,
la IA (simulada) cuenta plagas y auxiliares, se corrige un número y se apunta en la trampa y en la nave; la trampa con LED no toca los campos de la nave;
historial por trampa y comparación de las dos trampas de la nave (regla de auxiliares)."""
import asyncio, sys
from playwright.async_api import async_playwright
MOCK = open('mock-firebase.js').read()
FOTO = """async(id)=>{await new Promise(r=>{if(window.qrcode)r();else cargaJs('qrcode.js',r)});
  const c=document.createElement('canvas');c.width=2400;c.height=1800;const x=c.getContext('2d');x.fillStyle='#5a6a5e';x.fillRect(0,0,c.width,c.height);
  x.fillStyle='#ffe500';x.fillRect(300,250,1800,1440);x.strokeStyle='rgba(0,0,0,.25)';for(let i=300;i<=2100;i+=180){x.beginPath();x.moveTo(i,250);x.lineTo(i,1690);x.stroke()}
  x.fillStyle='#222';for(let i=0;i<60;i++){x.beginPath();x.ellipse(420+((i*137)%1500),400+((i*251)%1100),7,4,0,0,7);x.fill()}
  const q=qrcode(0,'M');q.addData('FDT:'+id);q.make();const n=q.getModuleCount(),cs=12,ox=1750,oy=300;x.fillStyle='#fff';x.fillRect(ox-30,oy-30,n*cs+60,n*cs+60);x.fillStyle='#000';
  for(let r=0;r<n;r++)for(let k=0;k<n;k++)if(q.isDark(r,k))x.fillRect(ox+k*cs,oy+r*cs,cs,cs);
  const b=await new Promise(r=>c.toBlob(r,'image/jpeg',.92));return new File([b],'placa.jpg',{type:'image/jpeg'})}"""
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); ctx = await b.new_context(service_workers='block', viewport={'width': 430, 'height': 900}, locale='es-ES', timezone_id='Europe/Madrid')
        pg = await ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        await ctx.route('https://www.gstatic.com/**', lambda r: r.fulfill(content_type='application/javascript', body=MOCK if 'app-compat' in r.request.url else ''))
        await ctx.route('https://api.open-meteo.com/**', lambda r: r.abort())
        await pg.goto('http://localhost:8776/'); await pg.evaluate('localStorage.clear()')
        await pg.evaluate("localStorage.setItem('mockfb',JSON.stringify({docs:{},users:{'juanjo.serrano3@gmail.com':'admin123'},cur:null}))")
        await pg.reload(); await pg.wait_for_timeout(600)
        await pg.fill('#nb_em', 'juanjo.serrano3@gmail.com'); await pg.fill('#nb_pw', 'admin123'); await pg.click('#nb_go'); await pg.wait_for_timeout(3500)
        await pg.evaluate("cerrarSplash();st.finca='pinta';st.cab='gas';st.tab='plagas';renderAll()"); await pg.wait_for_timeout(2500)
        await pg.evaluate("st.vv.listo=true;st.es.z='n3';renderMain()"); await pg.wait_for_timeout(300)
        t = await pg.text_content('#trcard'); assert 'No hay trampas con QR' in t and 'Nueva trampa en Nave 3' in t and 'Todavía no hay trampas dadas de alta' in t and 'Crear muchas de golpe' in t
        assert await pg.locator('[data-trir]').count() == 1
        # alta: T01 amarilla normal, T02 amarilla con LED
        await pg.click('[data-tract="nueva"]'); await pg.wait_for_timeout(200)
        await pg.check('[data-trn="led"]'); await pg.fill('[data-trn="nombre"]', 'Placa E · LED'); await pg.click('[data-tract="nueva"]'); await pg.wait_for_timeout(300)
        T = await pg.evaluate("st.cfg.trampas"); print('trampas:', T)
        assert [x['id'] for x in T] == ['T01', 'T02'] and T[0]['riesgo'] is True and T[1]['led'] is True and T[1]['riesgo'] is False and T[1]['z'] == 'n3'
        await pg.wait_for_timeout(500); assert await pg.evaluate("st.savedCfg.trampas.length===2&&JSON.parse(localStorage.getItem('mockfb')).docs!==undefined"), 'se guardan al momento'
        t = await pg.text_content('#trcard'); assert 'T02 · Placa E · LED' in t and 'no cuenta para el riesgo' in t
        # etiqueta QR
        # pegatinas QR para descargar: PDF en los 3 formatos y PNG; el QR se lee
        import pypdf, cv2, subprocess, os
        def leeqr(png):
            im = cv2.imread(png); v, _, _ = cv2.QRCodeDetector().detectAndDecode(im)
            if not v: v = cv2.QRCodeDetector().detectAndDecode(cv2.resize(im, None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA))[0]
            if not v: v = (cv2.QRCodeDetector().detectAndDecodeMulti(im)[1] or [''])[0]
            return v
        assert await pg.locator('[data-trpeg]').count() == 1 and 'Todas las de la finca (2)' in await pg.text_content('#trcard')
        for fmt, pags, tam in (('a4-24', 1, (595, 842)), ('a4-rec', 1, (595, 842)), ('rollo', 2, (142, 85))):
            await pg.select_option('[data-trpeg]', fmt); await pg.wait_for_timeout(300)
            async with pg.expect_download() as dl: await pg.click('[data-tract="peg-nave"]')
            d = await dl.value; ruta = f'pruebas/salida/t190-peg-{fmt}.pdf'; await d.save_as(ruta)
            r = pypdf.PdfReader(ruta); txt = ''.join(pg_.extract_text() for pg_ in r.pages); mb = r.pages[0].mediabox
            print(fmt, d.suggested_filename, len(r.pages), round(float(mb.width)), round(float(mb.height)))
            assert len(r.pages) == pags and (round(float(mb.width)), round(float(mb.height))) == tam and 'Trampa T01' in txt and 'Trampa T02' in txt and 'FIELD & DATA' in txt
            subprocess.run(['pdftoppm', '-r', '300' if fmt != 'rollo' else '600', '-png', '-f', '1', '-l', '1', ruta, ruta[:-4]], check=True)
            png = [f for f in os.listdir('pruebas/salida') if f.startswith(f't190-peg-{fmt}-') and f.endswith('.png')][0]
            v = leeqr('pruebas/salida/' + png); print(' QR:', v); assert v.startswith('http://localhost:8776/') and v.endswith(('#tr=T01', '#tr=T02')), v
        async with pg.expect_download() as dl: await pg.click('[data-tract="qr"][data-id="T01"]')
        d = await dl.value; assert d.suggested_filename == 'pegatinas-qr-trampa-t01.pdf', d.suggested_filename
        async with pg.expect_download() as dl: await pg.click('[data-tract="png"][data-id="T02"]')
        d = await dl.value; await d.save_as('pruebas/salida/t190-peg.png'); v = leeqr('pruebas/salida/t190-peg.png'); print('PNG QR:', v); assert v == 'http://localhost:8776/#tr=T02'
        await pg.select_option('[data-trpeg]', 'a4-24')
        # cámara sin permiso → foto del móvil; la foto sintética lleva el QR de T01
        await pg.evaluate("navigator.mediaDevices.getUserMedia=async()=>{throw new Error('no')};window.__R={mb:58,tri:4,tuta:0,aux:3,aux_que:'2 Nesidiocoris y 1 Eretmocerus',estimado:false,confianza:80,calidad:'buena',notas:'ok'};iaFotoJson=async(pr,bs)=>{window.__P=pr;window.__B=bs[0].size;const m=/TROZO (\\d+) de/.exec(pr);if(m&&+m[1]>1)return {mb:0,tri:0,tuta:0,aux:0,aux_que:'',estimado:false,confianza:window.__R.confianza,calidad:window.__R.calidad,notas:''};return window.__R};1")
        await pg.click('#trcard .tank-h [data-tract="foto"]'); await pg.wait_for_timeout(1500)
        assert await pg.locator('#trcam').count() == 1 and 'no puede abrir la cámara' in await pg.text_content('#trc_p')
        await pg.evaluate(f"(async()=>{{const f=await ({FOTO})('T01');await trcDeArchivo(f)}})()"); await pg.wait_for_timeout(2500)
        T = await pg.evaluate("({trap:st.trc.trap,qr:st.trc.qr,warn:st.trc.warn,w:st.trc.cv.width,h:st.trc.cv.height,stage:st.trc.stage})"); print('revisión:', T)
        assert T['trap'] == 'T01' and T['qr'] and T['stage'] == 'review' and not [w for w in T['warn'] if w[0] in ('placa', 'luz')], 'lee el QR y ve la placa'
        assert 1.1 < T['w'] / T['h'] < 1.4, 'recorta la placa (5:4)'
        assert 'Trampa T01' in await pg.text_content('#trc_p') and 'QR leído' in await pg.text_content('#trc_p')
        await pg.screenshot(path='pruebas/salida/t190-revision.png')
        await pg.click('[data-trc="contar"]'); await pg.wait_for_timeout(800)
        assert 'Nesidiocoris' in await pg.evaluate("window.__P") and await pg.evaluate("window.__B") > 10000
        assert await pg.locator('[data-trcv="mb"]').input_value() == '58' and await pg.locator('[data-trcv="aux"]').input_value() == '3'
        await pg.screenshot(path='pruebas/salida/t190-resultado.png')
        await pg.fill('[data-trcv="mb"]', '55'); await pg.click('[data-trc="apunta"]'); await pg.wait_for_timeout(1200)
        d = await pg.evaluate("st.reg.trampa['gas:n3']"); print('nave 3:', d)
        assert d['tr']['T01']['mb'] == 55 and d['tr']['T01']['aux'] == 3 and d['mb'] == 55 and d['tri'] == 4 and d['foto']['trap'] == 'T01'
        assert await pg.locator('#trcam').count() == 0
        # la trampa con LED: no toca los campos de la nave
        await pg.evaluate("window.__R={mb:120,tri:6,tuta:0,aux:2,confianza:75,calidad:'buena'};1")
        await pg.evaluate("trcAbrir('T02')"); await pg.wait_for_timeout(800)
        await pg.evaluate(f"(async()=>{{const f=await ({FOTO})('T02');await trcDeArchivo(f)}})()"); await pg.wait_for_timeout(2500)
        assert await pg.evaluate("st.trc.trap") == 'T02'
        await pg.click('[data-trc="contar"]'); await pg.wait_for_timeout(600); await pg.click('[data-trc="apunta"]'); await pg.wait_for_timeout(1200)
        d = await pg.evaluate("st.reg.trampa['gas:n3']"); assert d['tr']['T02']['mb'] == 120 and d['mb'] == 55, 'la de LED no cuenta para el riesgo'
        # historial y comparación (dos semanas antes)
        await pg.evaluate("st.hist=[{fecha:plAdd(st.fecha,-7),trampa:{'gas:n3':{tr:{T01:{mb:40,tri:2,tuta:0,aux:4,nueva:true,ts:'x'},T02:{mb:90,tri:3,tuta:0,aux:1,nueva:true,ts:'x'}}}}}];renderMain()")
        await pg.wait_for_timeout(400)
        t = await pg.text_content('#trcard'); print(t[t.find('Comparación'):][:300])
        assert 'Comparación · últimas 4 semanas' in t and 'referencia' in t and '+117 %' in t, 'T02: 219 plagas frente a 101 de T01'
        assert await pg.locator('.trcomp .pill.bad').count() == 0 and await pg.locator('.trcomp .pill.ok').count() == 1
        # quitar una trampa
        await pg.click('[data-tract="del"][data-id="T02"]'); await pg.click('[data-tract="del-si"]'); await pg.wait_for_timeout(300)
        assert [x['id'] for x in await pg.evaluate("st.cfg.trampas")] == ['T01']
        # análisis: una foto oscura y lisa avisa
        a = await pg.evaluate("(()=>{const c=document.createElement('canvas');c.width=800;c.height=600;const x=c.getContext('2d');x.fillStyle='#202020';x.fillRect(0,0,800,600);return trcAnaliza(c).av.map(v=>v[0])})()")
        assert 'placa' in a and 'luz' in a and 'movida' in a, a
        # pestaña Trampas QR y enlace de la pegatina
        assert await pg.evaluate("grupoDe('trampas').id") == 'plagas'
        await pg.click('[data-trir]'); await pg.wait_for_timeout(500)
        assert await pg.evaluate("st.tab") == 'trampas' and await pg.locator('#trcard').count() == 1 and await pg.locator('[data-trz]').count() >= 1
        assert await pg.evaluate("trcIdQR('https://x.y/riego/#tr=T02')") == 'T02' and await pg.evaluate("trcIdQR('FDT:T01')") == 'T01'
        await pg.evaluate("st.tab='hoy';st.es.z='n1';renderAll();location.hash='#tr=T01'"); await pg.wait_for_timeout(1500)
        E = await pg.evaluate("({tab:st.tab,z:st.es.z,cam:!!document.getElementById('trcam'),trap:st.trc&&st.trc.trap,h:location.hash})"); print('enlace:', E)
        assert E['tab'] == 'trampas' and E['z'] == 'n3' and E['cam'] and E['h'] == ''
        await pg.evaluate("trcCerrar();renderMain()"); await pg.wait_for_timeout(300)
        # alta de golpe: amarilla y azul en cada nave del cabezal, sin repetir la amarilla normal de la nave 3
        nz = await pg.evaluate("esZonas('gas').zs.length"); antes = await pg.evaluate("trTodas().length")
        await pg.select_option('[data-trg="tipos"]', 'amarilla,azul'); await pg.select_option('[data-trg="alc"]', 'cab'); await pg.click('[data-tract="golpe"]'); await pg.wait_for_timeout(600)
        T = await pg.evaluate("trTodas()"); nuevas = len(T) - antes; print('naves', nz, 'nuevas', nuevas)
        assert nuevas == nz * 2 - 1, 'la nave 3 ya tenía amarilla normal'
        k = [(t['cab'], t['z'], t['tipo']) for t in T if not t['led']]; assert len(k) == len(set(k))
        assert await pg.evaluate("st.savedCfg.trampas.length") == len(T)
        await pg.click('[data-tract="golpe"]'); await pg.wait_for_timeout(300); assert await pg.evaluate("trTodas().length") == len(T), 'no repite'
        # en frío: abrir la app con el enlace de la pegatina
        await pg.goto('http://localhost:8776/#tr=T01'); await pg.wait_for_timeout(6000)
        E = await pg.evaluate("({tab:st.tab,z:st.es.z,cam:!!document.getElementById('trcam'),fz:$('#fincas').hidden,h:location.hash})"); print('en frío:', E)
        assert E['tab'] == 'trampas' and E['z'] == 'n3' and E['cam'] and E['fz'] and E['h'] == ''
        print('errs', errs); await b.close(); sys.exit(1 if errs else 0)
asyncio.run(main())
