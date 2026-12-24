"""Demo (variantes/demo-calabacin.json con iaUrl): la IA va al servidor de IA por la entrada «demo» (cabecera x-fd-demo, sin sesión).
Compilar antes: VARIANTE=demo-calabacin python3 build.py y servir netlify/demo-calabacin en el puerto 8790."""
import asyncio, re, json
from playwright.async_api import async_playwright
ped=[]
async def ia(route):
    rq=route.request
    if rq.method=='OPTIONS':return await route.fulfill(status=204,headers={'access-control-allow-origin':'*','access-control-allow-headers':'content-type, authorization, x-fd-demo','access-control-allow-methods':'POST, OPTIONS'})
    b=json.loads(rq.post_data);ped.append((rq.headers.get('x-fd-demo'),b))
    if 'chat' in b: txt='En el Cabezal 2 la CE del drenaje sube porque drena poco.\n[siguiente: ¿Cuánto subo el riego? | ¿Bajo la receta? | ¿Y la mosca blanca?]'
    else: txt=json.dumps({"tipo":"plaga","nombre":"Mosca blanca","confianza":80})
    await route.fulfill(status=200,headers={'access-control-allow-origin':'*','content-type':'application/json'},body=json.dumps({'text':txt,'modelo':'claude-sonnet-5-5','proveedor':'Claude','quien':'demo'}))
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch();ctx=await b.new_context(service_workers='block',viewport={'width':430,'height':900},locale='es-ES',timezone_id='Europe/Madrid')
        pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
        await ctx.route(re.compile(r'https://(?!ia\.prueba).*'),lambda r:r.abort())
        await ctx.route('https://ia.prueba.workers.dev/**',ia)
        await pg.goto('http://localhost:8790/');await pg.wait_for_function("typeof st!=='undefined'&&st.ready",timeout=40000);await pg.wait_for_timeout(1500)
        await pg.evaluate("document.getElementById('splash')&&document.getElementById('splash').remove()");print('modo IA',await pg.evaluate("iaModo()"))
        await pg.evaluate("st.tab='chatia';renderAll()");await pg.wait_for_timeout(800)
        print((await pg.inner_text('#main'))[:250].replace('\n',' | '))
        await pg.fill('#ch_txt','¿Por qué sube la CE en el Cabezal 2?');await pg.click('[data-act="ch-enviar"]');await pg.wait_for_timeout(3000)
        print('CHAT:',(await pg.inner_text('#ch_box'))[-300:].replace('\n',' | ')); print('botones siguiente',await pg.locator('[data-ch-sig]').count())
        if ped: print('pedido chat: demo=',ped[0][0],'| Valdeluz en contexto:', 'Valdeluz' in (ped[0][1].get('contexto') or ''),'| Paloma:', 'Paloma' in json.dumps(ped[0][1]))
        r=await pg.evaluate("(async()=>{const c=document.createElement('canvas');c.width=64;c.height=64;const b=await new Promise(r=>c.toBlob(r,'image/jpeg'));return await iaFotoJson('Di qué ves',[b])})()")
        print('FOTO:',r); print('imagen enviada',len(ped[-1][1]['images']),ped[-1][1]['images'][0]['type'])
        # tope del día alcanzado: mensaje claro, sin romper nada
        await ctx.unroute('https://ia.prueba.workers.dev/**')
        await ctx.route('https://ia.prueba.workers.dev/**',lambda r:r.fulfill(status=429,headers={'access-control-allow-origin':'*','content-type':'application/json'},body='{"error":"limite_demo"}'))
        await pg.fill('#ch_txt','otra');await pg.click('[data-act="ch-enviar"]');await pg.wait_for_timeout(2000)
        t=await pg.inner_text('body');assert 'consultas de IA de la demo' in t, 'falta el aviso del tope';print('TOPE: aviso mostrado')
        assert not errs, errs; assert ped[0][0]=='1'; await b.close(); print('OK demo-ia')
asyncio.run(main())
