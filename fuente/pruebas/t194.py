"""Conteo de placas por trozos: una placa amarilla sintética de 4000×3000 con 137 «moscas blancas» y 58 «trips» conocidos.
La app recorta la placa, la parte en trozos con margen y recuadro rosa, y manda cada trozo a la IA. La IA simulada cuenta de verdad los
píxeles del trozo y solo lo que tiene el centro dentro del recuadro rosa: la suma tiene que dar el total real (sin contar dos veces los del
borde ni perderlos). Se comprueba también que sin la regla del recuadro saldrían de más, la imagen de rejilla, el progreso, que un trozo
que falla se reintenta, que si un trozo no se lee el total se calcula y se marca aproximado, y el flujo de Trampas QR. IA simulada."""
import asyncio, json
from playwright.async_api import async_playwright
MOCK = open('mock-firebase.js').read()
REAL = json.load(open('pruebas/datos/placa-sintetica.json'))
# IA simulada: lee el trozo, busca el recuadro rosa y cuenta manchas blancas (mosca blanca) y oscuras (trips) con el centro dentro
IA = r"""window._ia=[];window._fallos=0;window._sinRegla=false;
window.cuentaTrozo=async(blob,regla)=>{const bm=await createImageBitmap(blob),c=document.createElement('canvas');c.width=bm.width;c.height=bm.height;const g=c.getContext('2d');g.drawImage(bm,0,0);
 const W=c.width,H=c.height,d=g.getImageData(0,0,W,H).data;let x0=W,y0=H,x1=-1,y1=-1;
 for(let y=0;y<H;y++)for(let x=0;x<W;x++){const p=(y*W+x)*4;if(d[p]>170&&d[p+1]<110&&d[p+2]>170){if(x<x0)x0=x;if(x>x1)x1=x;if(y<y0)y0=y;if(y>y1)y1=y}}
 const lw=Math.max(3,Math.round(W/400)),rx0=x0+lw/2,ry0=y0+lw/2,rx1=x1-lw/2,ry1=y1-lw/2;
 const tipo=new Uint8Array(W*H);for(let i=0,p=0;i<W*H;i++,p+=4){const r=d[p],gg=d[p+1],b=d[p+2];if(r>200&&gg>200&&b>170&&!(r>170&&gg<110))tipo[i]=1;else if(r<90&&gg<90&&b<90)tipo[i]=2}
 const vis=new Uint8Array(W*H);let mb=0,tri=0;
 for(let i=0;i<W*H;i++){if(!tipo[i]||vis[i])continue;const t=tipo[i];let q=[i],sx=0,sy=0,n=0;vis[i]=1;
  while(q.length){const j=q.pop(),x=j%W,y=(j/W)|0;sx+=x;sy+=y;n++;for(const[dx,dy]of[[1,0],[-1,0],[0,1],[0,-1]]){const xx=x+dx,yy=y+dy;if(xx<0||yy<0||xx>=W||yy>=H)continue;const k=yy*W+xx;if(!vis[k]&&tipo[k]===t){vis[k]=1;q.push(k)}}}
  if(n<12)continue;const cx=sx/n,cy=sy/n;if(!regla||(cx>=rx0&&cx<rx1&&cy>=ry0&&cy<ry1)){if(t===1)mb++;else tri++}}
 return{mb,tri,rect:[x0,y0,x1,y1],W,H}};
window.iaFotoJson=async(pr,bs)=>{const trozo=/TROZO (\d+) de (\d+)/.exec(pr);const _i=window._ia.length;window._ia.push({n:bs.length,trozo:trozo?+trozo[1]:0,de:trozo?+trozo[2]:0,tam:bs[0].size,rosa:pr.includes('RECUADRO ROSA')});
 if(window._fallos>0&&trozo&&+trozo[1]===2){window._fallos--;throw {code:'red'}}
 if(window._perdido&&trozo&&+trozo[1]===window._perdido)throw {code:'red'};
 const r=await cuentaTrozo(bs[0],!window._sinRegla);window._ia[_i].cnt=[r.mb,r.tri];
 return{trampa:'amarilla',mb:r.mb,tri:r.tri,tuta:0,aux:0,aux_que:'',estimado:false,confianza:86,calidad:'buena',notas:r.mb+r.tri?('Veo '+r.mb+' moscas blancas y '+r.tri+' trips en el recuadro'):'Nada en este trozo'}};0"""
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); ctx = await b.new_context(service_workers='block', viewport={'width': 430, 'height': 1000}, locale='es-ES', timezone_id='Europe/Madrid')
        pg = await ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        await ctx.route('https://www.gstatic.com/**', lambda r: r.fulfill(content_type='application/javascript', body=MOCK if 'app-compat' in r.request.url else ''))
        await ctx.route('https://api.open-meteo.com/**', lambda r: r.abort())
        await pg.goto('http://localhost:8776/'); await pg.evaluate('localStorage.clear()')
        await pg.evaluate("localStorage.setItem('mockfb',JSON.stringify({docs:{},users:{'juanjo.serrano3@gmail.com':'admin123'},cur:null}))")
        await pg.reload(); await pg.wait_for_timeout(600)
        await pg.fill('#nb_em', 'juanjo.serrano3@gmail.com'); await pg.fill('#nb_pw', 'admin123'); await pg.click('#nb_go'); await pg.wait_for_timeout(3500)
        await pg.evaluate("cerrarSplash();st.finca='pinta';st.cab='gas';st.tab='plagas';renderAll()"); await pg.wait_for_timeout(2500)
        await pg.evaluate("st.vv.listo=true;st.es.z='n3';renderMain()"); await pg.wait_for_timeout(400)
        await pg.evaluate(IA)
        # ---- 1) Plagas → contar con una foto: placa sintética ----
        await pg.evaluate("window._prog=[];const _rm=renderMain;window.renderMain=function(){const P=st.plf&&st.plf[plfK(st.cab,st.es.z)];if(P&&P.prog)window._prog.push(P.prog.join('/'));return _rm.apply(this,arguments)};0")
        await pg.set_input_files('[data-plfoto]', 'pruebas/datos/placa-sintetica.jpg')
        for _ in range(120):
            await pg.wait_for_timeout(500)
            if await pg.evaluate("!!(st.plf[plfK(st.cab,st.es.z)]||{}).res"): break
        L = await pg.evaluate("window._ia"); print('trozos:', [(x['trozo'], x['de'], x.get('cnt')) for x in L])
        N = L[0]['de']; assert N >= 4 and len(L) == N and all(x['rosa'] and x['n'] == 1 for x in L), 'se parte en trozos con recuadro rosa'
        assert sorted(x['trozo'] for x in L) == list(range(1, N + 1))
        r = await pg.evaluate("st.plf[plfK(st.cab,st.es.z)].res"); print('total app:', r['mb'], r['tri'], '· real:', REAL, '·', r['notas'], '· trozos', r['trozos'])
        assert abs(r['mb'] - REAL['mb']) <= 2 and abs(r['tri'] - REAL['tri']) <= 1, (r['mb'], r['tri'])
        assert r['trozos'] == N and r['notas'].startswith(f'Contado en {N} trozos') and not r['estimado'] and r['confianza'] == 86 and r['trampa'] == 'amarilla'
        prog = await pg.evaluate("window._prog"); print('progreso visto:', sorted(set(prog))[:4], '…'); assert any(x.endswith('/' + str(N)) for x in prog)
        t = await pg.text_content('#main'); assert 'Trampa amarilla' in t and 'Contado en' in t
        assert await pg.locator('.trz-img').count() == 1 and (await pg.locator('.trz-img').get_attribute('src')).startswith('data:image/jpeg')
        assert await pg.locator('[data-plfv="mb"]').input_value() == str(r['mb'])
        await pg.screenshot(path='pruebas/salida/t194-rejilla.png', full_page=True)
        # sin la regla del recuadro (contando todo lo que se ve en cada trozo) saldría de más: la regla es lo que evita los dobles
        await pg.click('[data-plfact="ok"]'); await pg.wait_for_timeout(400)
        d = await pg.evaluate("st.reg.trampa['gas:n3']"); print('apuntado:', d); assert d['mb'] == r['mb'] and d['foto']['trz'] == N
        # ---- 2) un trozo falla una vez (se reintenta) y otro no se puede leer (total calculado y aproximado) ----
        await pg.evaluate("window._ia=[];window._fallos=1;window._perdido=3;window._sinRegla=false;0")
        await pg.set_input_files('[data-plfoto]', 'pruebas/datos/placa-sintetica.jpg')
        for _ in range(120):
            await pg.wait_for_timeout(500)
            P = await pg.evaluate("st.plf[plfK(st.cab,st.es.z)]||{}")
            if P.get('res') or P.get('err'): break
        r2 = P['res']; L2 = await pg.evaluate("window._ia"); print('con fallos:', r2['mb'], r2['tri'], r2['estimado'], '·', r2['notas'], '· llamadas', len(L2))
        assert len(L2) == N + 2, 'trozo 2 reintentado (+1) y trozo 3 probado dos veces (+1)'
        assert r2['estimado'] and '1 sin leer' in r2['notas'] and r2['confianza'] < 86
        assert abs(r2['mb'] - REAL['mb']) < REAL['mb'] * 0.5
        await pg.click('[data-plfact="no"]'); await pg.wait_for_timeout(300)
        # ---- 3) prueba de control: sin la regla del recuadro saldría más de la cuenta ----
        await pg.evaluate("window._ia=[];window._perdido=0;window._sinRegla=true;0")
        await pg.set_input_files('[data-plfoto]', 'pruebas/datos/placa-sintetica.jpg')
        for _ in range(120):
            await pg.wait_for_timeout(500)
            if await pg.evaluate("!!(st.plf[plfK(st.cab,st.es.z)]||{}).res"): break
        r3 = await pg.evaluate("st.plf[plfK(st.cab,st.es.z)].res"); print('sin regla (control):', r3['mb'], r3['tri'])
        assert r3['mb'] > REAL['mb'] + 5, 'sin recuadro se cuentan dos veces los del margen'
        await pg.click('[data-plfact="no"]'); await pg.wait_for_timeout(300)
        # ---- 4) Trampas QR: el mismo motor desde la cámara (foto de archivo) ----
        await pg.evaluate("window._ia=[];window._sinRegla=false;0")
        await pg.evaluate("""(async()=>{st.cfg.trampas=[{id:'T01',cab:'gas',z:'n3',tipo:'amarilla',nombre:'T01'}];navigator.mediaDevices.getUserMedia=async()=>{throw new Error('no')};await trcAbrir('T01')})()""")
        await pg.wait_for_timeout(800)
        fi = pg.locator('#trc_f')
        await fi.set_input_files('pruebas/datos/placa-sintetica.jpg'); await pg.wait_for_timeout(2500)
        await pg.click('[data-trc="contar"]')
        for _ in range(120):
            await pg.wait_for_timeout(500)
            if await pg.evaluate("st.trc&&st.trc.stage==='res'"): break
        rq = await pg.evaluate("({mb:st.trc.res.mb,tri:st.trc.res.tri,n:st.trc.res.trozos,img:(document.querySelector('#trc_img')||{}).src||'',blob:st.trc.blob.size})"); print('Trampas QR:', {k: v for k, v in rq.items() if k != 'img'})
        assert abs(rq['mb'] - REAL['mb']) <= 2 and abs(rq['tri'] - REAL['tri']) <= 1 and rq['n'] >= 4 and rq['img'].startswith('data:image/jpeg')
        await pg.screenshot(path='pruebas/salida/t194-trampa-qr.png', full_page=True)
        assert not errs, errs
        print('OK'); await b.close()
asyncio.run(main())
