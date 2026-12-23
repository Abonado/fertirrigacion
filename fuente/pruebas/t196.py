# v272: registro de arranque (DIAG) y pantalla ?diag
import asyncio
from playwright.async_api import async_playwright
MOCK=open('mock-firebase.js').read()
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch();ctx=await b.new_context(service_workers='block',viewport={'width':1200,'height':900});pg=await ctx.new_page();errs=[]
    pg.on('pageerror',lambda e:errs.append(str(e)))
    await ctx.route('https://www.gstatic.com/**',lambda r:r.fulfill(content_type='application/javascript',body=MOCK if 'app-compat' in r.request.url else ''))
    await ctx.route('https://api.open-meteo.com/**',lambda r:r.abort())
    await pg.goto('http://localhost:8776/');await pg.evaluate('localStorage.clear()')
    await pg.evaluate("localStorage.setItem('mockfb',JSON.stringify({docs:{},users:{'juanjo.serrano3@gmail.com':'admin123'},cur:null}))")
    await pg.reload();await pg.wait_for_timeout(600)
    await pg.fill('#nb_em','juanjo.serrano3@gmail.com');await pg.fill('#nb_pw','admin123');await pg.click('#nb_go');await pg.wait_for_timeout(4500)
    d=await pg.evaluate("JSON.parse(localStorage.getItem('abono.diag'))")
    ps=[x['p'] for x in d[-1]['pasos']];print('pasos',len(ps),ps[:12])
    assert any(x.startswith('app lista') for x in ps) and any(x.startswith('✓ listado registros') for x in ps), ps
    assert d[-1]['cerrada'] is False
    # simula que se cerró sola: no hay pagehide; abre ?diag en otra página sin cerrar esta
    pg2=await ctx.new_page();pg2.on('pageerror',lambda e:errs.append(str(e)))
    await pg2.goto('http://localhost:8776/?diag');await pg2.wait_for_timeout(1500)
    t=await pg2.inner_text('#diagp');print(t[:400])
    assert 'NO se cerró normal' in t and 'listado registros' in t
    n=await pg2.evaluate("JSON.parse(localStorage.getItem('abono.diag')).length");assert n==len(d),(n,len(d))  # ?diag no añade sesión
    assert await pg2.evaluate("st.ready")==False
    await pg.close();await pg2.reload();await pg2.wait_for_timeout(1200);t=await pg2.inner_text('#diagp');assert 'Se cerró normal' in t,t[:300]
    print('errores',errs);assert not [e for e in errs if 'diag' in e.lower() or 'DIAG' in e]
    await b.close();print('OK t196')
asyncio.run(main())
