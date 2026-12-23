# v273: Riego en suelo con sensor (veredicto, cuánto regar, calibración, kPa, sensor profundo)
import asyncio
from playwright.async_api import async_playwright
MOCK=open('mock-firebase.js').read()
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch();ctx=await b.new_context(service_workers='block',viewport={'width':420,'height':900},locale='es-ES');pg=await ctx.new_page();errs=[]
    pg.on('pageerror',lambda e:errs.append(str(e)))
    await ctx.route('https://www.gstatic.com/**',lambda r:r.fulfill(content_type='application/javascript',body=MOCK if 'app-compat' in r.request.url else ''))
    await ctx.route('https://api.open-meteo.com/**',lambda r:r.abort())
    await pg.goto('http://localhost:8776/');await pg.evaluate('localStorage.clear()')
    await pg.evaluate("localStorage.setItem('mockfb',JSON.stringify({docs:{},users:{'juanjo.serrano3@gmail.com':'admin123'},cur:null}))")
    await pg.reload();await pg.wait_for_timeout(600)
    await pg.fill('#nb_em','juanjo.serrano3@gmail.com');await pg.fill('#nb_pw','admin123');await pg.click('#nb_go');await pg.wait_for_timeout(4000)
    await pg.evaluate("cerrarSplash();st.tab='suelo';renderAll()")
    assert await pg.evaluate("GRUPOS_RIEGO.find(g=>g.id==='riego').tabs.includes('suelo')")
    # cálculo puro: franco, tomate, cuaje (gasta 25 %): CC 28, PMP 13 → punto de riego 24,25 %
    calc=lambda o: pg.evaluate("o=>suCalc(Object.assign({},st.su,o))",o)
    r=await calc({'tipo':'pct','suelo':'franco','cultivo':'tomate','fase':'cuaje','cc':None,'sup':26,'pro':None});assert r['nivel']=='no',r
    assert abs(r['um']-24.25)<0.01,r['um']
    r=await calc({'tipo':'pct','suelo':'franco','cultivo':'tomate','fase':'cuaje','cc':None,'sup':25,'pro':None});assert r['nivel']=='pronto',r
    r=await calc({'tipo':'pct','suelo':'franco','cultivo':'tomate','fase':'cuaje','cc':None,'sup':23,'pro':None});assert r['nivel']=='si',r
    # cuánto: (28-23)/100 × 300 mm × 0,5 = 7,5 L/m²; 1,6×2,5 = 4 L/h·m² → 112,5 min
    assert abs(r['mm']-7.5)<0.01 and abs(r['min']-112.5)<0.1,(r['mm'],r['min'])
    r=await calc({'tipo':'pct','suelo':'franco','cultivo':'tomate','fase':'cuaje','cc':None,'sup':15,'pro':None});assert r['nivel']=='urg',r
    r=await calc({'tipo':'pct','suelo':'franco','cultivo':'tomate','fase':'cuaje','cc':None,'sup':30,'pro':None});assert r['nivel']=='no' and 'drenando' in r['d'],r
    # maduración apura más (35 %): 23 % ya no es «regar ahora» sino pronto
    r=await calc({'tipo':'pct','suelo':'franco','cultivo':'tomate','fase':'madura','cc':None,'sup':23,'pro':None});assert r['nivel']=='pronto',r
    # calibrada: CC 32 → PMP 32×13/28
    r=await calc({'tipo':'pct','suelo':'franco','cultivo':'tomate','fase':'cuaje','cc':32,'sup':27,'pro':None});pmp=32*13/28;assert abs(r['um']-(32-0.25*(32-pmp)))<0.01 and r['nivel']=='si',r
    # sensor profundo a CC: aviso de riegos largos
    r=await calc({'tipo':'pct','suelo':'franco','cultivo':'tomate','fase':'cuaje','cc':None,'sup':23,'pro':28});assert 'más cortos' in r['pro'],r
    # kPa: franco cuaje → 20 kPa
    r=await calc({'tipo':'kpa','suelo':'franco','cultivo':'tomate','fase':'cuaje','sup':12,'pro':None});assert r['nivel']=='no' and r['um']==20,r
    r=await calc({'tipo':'kpa','suelo':'franco','cultivo':'tomate','fase':'cuaje','sup':17,'pro':None});assert r['nivel']=='pronto',r
    r=await calc({'tipo':'kpa','suelo':'franco','cultivo':'tomate','fase':'cuaje','sup':22,'pro':None});assert r['nivel']=='si',r
    r=await calc({'tipo':'kpa','suelo':'franco','cultivo':'tomate','fase':'cuaje','sup':40,'pro':None});assert r['nivel']=='urg',r
    r=await calc({'tipo':'kpa','suelo':'arena','cultivo':'tomate','fase':'arraigo','sup':9,'pro':None});assert r['um']==8 and r['nivel']=='si',r
    r=await calc({'tipo':'kpa','suelo':'franco','cultivo':'frutal','fase':'todo','sup':35,'pro':None});assert r['um']==40 and r['nivel']=='pronto',r
    # pantalla: escribir lectura, ver veredicto, apuntar, calibrar, persistir
    await pg.fill('#su_sup','23');await pg.wait_for_timeout(600)
    t=await pg.inner_text('#main');assert 'Regar ahora' in t and '7,5 L/m²' in t and '113 min' in t,t[:800]
    assert await pg.evaluate("document.activeElement.id")=='su_sup'
    await pg.click('[data-suact="apunta"]');await pg.wait_for_timeout(300)
    assert 'Últimas lecturas' in await pg.inner_text('#main')
    await pg.select_option('#su_tipo','kpa');await pg.wait_for_timeout(300)
    t=await pg.inner_text('#main');assert 'kPa' in t and 'Escribe lo que marca' in t
    await pg.fill('#su_sup','25');await pg.wait_for_timeout(600);assert 'Regar ahora' in await pg.inner_text('#main')
    await pg.select_option('#su_tipo','pct');await pg.fill('#su_sup','27');await pg.wait_for_timeout(600)
    await pg.click('[data-suact="cc"]');await pg.wait_for_timeout(300)
    assert await pg.evaluate("JSON.parse(localStorage.getItem('abono.suelo')).cc")==27
    await pg.select_option('#su_cult','frutal');await pg.wait_for_timeout(300);assert await pg.locator('#su_fase').count()==0
    w=await pg.evaluate("document.documentElement.scrollWidth");assert w<=420,w
    await pg.screenshot(path='/tmp/suelo.png',full_page=True)
    assert not errs,errs;await b.close();print('OK t197')
asyncio.run(main())
