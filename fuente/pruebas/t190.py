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
        t = await pg.text_content('#trcard'); assert 'No hay trampas con QR' in t and 'Nueva trampa en Nave 3' in t
        # alta: T01 amarilla normal, T02 amarilla con LED
        await pg.click('[data-tract="nueva"]'); await pg.wait_for_timeout(200)
        await pg.check('[data-trn="led"]'); await pg.fill('[data-trn="nombre"]', 'Placa E · LED'); await pg.click('[data-tract="nueva"]'); await pg.wait_for_timeout(300)
        T = await pg.evaluate("st.cfg.trampas"); print('trampas:', T)
        assert [x['id'] for x in T] == ['T01', 'T02'] and T[0]['riesgo'] is True and T[1]['led'] is True and T[1]['riesgo'] is False and T[1]['z'] == 'n3' and await pg.evaluate("st.dirtyCfg")
        t = await pg.text_content('#trcard'); assert 'T02 · Placa E · LED' in t and 'no cuenta para el riesgo' in t
        # etiqueta QR
        await pg.evaluate("window.__W='';window.open=()=>({document:{write:h=>window.__W+=h,close(){}}})")
        await pg.click('[data-tract="qr"][data-id="T01"]'); await pg.wait_for_timeout(1200)
        w = await pg.evaluate("window.__W"); assert '<svg' in w and 'Trampa T01' in w and 'FIELD &amp; DATA' in w
        # cámara sin permiso → foto del móvil; la foto sintética lleva el QR de T01
        await pg.evaluate("navigator.mediaDevices.getUserMedia=async()=>{throw new Error('no')};window.__R={mb:58,tri:4,tuta:0,aux:3,aux_que:'2 Nesidiocoris y 1 Eretmocerus',estimado:false,confianza:80,calidad:'buena',notas:'ok'};iaFotoJson=async(pr,bs)=>{window.__P=pr;window.__B=bs[0].size;return window.__R};1")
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
        print('errs', errs); await b.close(); sys.exit(1 if errs else 0)
asyncio.run(main())
