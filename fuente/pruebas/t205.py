"""v287: nitrato de magnesio (CE ×1), sulfato de magnesio (×0,6) y cloruro potásico (×0,6) en la cuenta del incremento.
Se añaden a un depósito desde Receta; con dosis 0 no cuentan; salen en «Qué recibe la planta», en las mezclas y en los dos partes."""
import asyncio, json
from playwright.async_api import async_playwright
MOCK = open('mock-firebase.js').read()
ADMIN = json.load(open('firebase-config.json'))['admin']
def ok(c, m):
    print(('✓ ' if c else '✗ ') + str(m)); assert c, m
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); ctx = await b.new_context(service_workers='block', viewport={'width': 430, 'height': 900}, locale='es-ES', timezone_id='Europe/Madrid', accept_downloads=True)
        pg = await ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        await ctx.route('https://www.gstatic.com/**', lambda r: r.fulfill(content_type='application/javascript', body=MOCK if 'app-compat' in r.request.url else ''))
        await ctx.route('https://api.open-meteo.com/**', lambda r: r.abort())
        await pg.goto('http://localhost:8776/'); await pg.evaluate('localStorage.clear()')
        await pg.evaluate("a=>localStorage.setItem('mockfb',JSON.stringify({docs:{},users:{[a]:'admin123'},cur:null}))", ADMIN)
        await pg.reload(); await pg.wait_for_timeout(600)
        await pg.fill('#nb_em', ADMIN); await pg.fill('#nb_pw', 'admin123'); await pg.click('#nb_go'); await pg.wait_for_timeout(3500)
        await pg.evaluate("cerrarSplash();st.cab='gas';st.tab='receta';renderAll()"); await pg.wait_for_timeout(300)
        f = await pg.evaluate("['kno3','cas','nam','mkp','k2so4','mgn','ca','cacl','nacl','kcl'].map(k=>st.cfg.productos[k].ce)"); ok(f == [1.27, 1, 1.45, .65, 1.41, 1, .78, 2.1, 2, 1.8], f'factores {f}')
        # v291: los de la hoja ya están puestos a 0 y el sulfato de magnesio no está
        F = await pg.evaluate("st.cfg.cabezales.filter(c=>!esSuelo(c)).map(c=>['pot_','cal_'].map(k=>(bid(k+c.id)||{productos:[]}).productos.map(x=>x.p).join()))")
        ok(all(x[0] == 'kno3,k2so4,kcl,mkp,nacl,zn,mn,h3po4,mgn,nam' and x[1] == 'ca,trad,cas,cacl' for x in F), f'ya están en todos los cabezales: {F[0]}')
        tx = await pg.inner_text('#main'); ok(all(n in tx for n in ('Nitrato amónico', 'Nitrato cálcico', 'Cloruro cálcico', 'Nitrato de magnesio', 'Cloruro sódico')) and 'Sulfato de magnesio' not in await pg.evaluate("document.querySelector('#main').textContent.split('Tabla de mezclas')[0]"), 'se ven en Receta y el sulfato de magnesio no')
        m = await pg.evaluate("""()=>{const C=()=>{const c=clone(DEFAULT_CONFIG);delete c.mig;c.productos.mgso4={...PROD_BAJA.mgso4};for(const b of c.bidones)b.productos=b.productos.filter(x=>!['mgn','nam','cas','cacl'].includes(x.p));const b=c.bidones.find(b=>b.id==='pot_gas');b.productos.push({p:'mgso4',dosis:0});return [c,b]};
          const [a,ab]=C();abonosDeSerie(a);const [d,db]=C();db.productos.at(-1).dosis=4;abonosDeSerie(d);const [e,eb]=C();abonosDeSerie(e);eb.productos=eb.productos.filter(x=>x.p!=='nam');abonosDeSerie(e);const [g,gb]=C();g.cabezales.find(x=>x.id==='gas').suelo=true;abonosDeSerie(g);
          return [!a.productos.mgso4&&!ab.productos.some(x=>x.p==='mgso4')&&ab.productos.some(x=>x.p==='nam'),!!d.productos.mgso4&&db.productos.find(x=>x.p==='mgso4').dosis===4,!eb.productos.some(x=>x.p==='nam'),!gb.productos.some(x=>x.p==='nam'),prod('mgso4').n]}""")
        ok(m == [True, True, True, True, 'Sulfato de magnesio'], f'una finca ya guardada se pone al día; si se usa no se toca; lo quitado no vuelve; en suelo no: {m}')
        await pg.evaluate("for(const c of [st.cfg,st.savedCfg])c.productos.mgso4={...PROD_BAJA.mgso4};renderMain()")   # finca que todavía lo use
        ce0 = await pg.evaluate("ceEstimada('gas')")
        ok(abs(ce0 - (35*1.27 + 25*1.41 + 5*0.65 + 90*0.78) / 0.9 * 10) < 0.01, f'incremento de partida {ce0:.0f} µS/cm')
        for k in ('mgso4',):
            await pg.select_option('[data-recadd="pot_gas"]', k); await pg.wait_for_timeout(200)
        ok(abs(await pg.evaluate("ceEstimada('gas')") - ce0) < 0.001, 'recién añadidos (dosis 0) no cuentan')
        ix = await pg.evaluate("Object.fromEntries(st.cfg.bidones.find(b=>b.id==='pot_gas').productos.map((x,i)=>[x.p,i]))")
        for k, v in (('mgn', '10'), ('mgso4', '20'), ('kcl', '5')): await pg.fill(f'#ds_pot_gas_{ix[k]}', v)
        await pg.wait_for_timeout(300)
        ce1 = await pg.evaluate("ceEstimada('gas')")
        ok(abs(ce1 - ce0 - (10*1 + 20*0.6 + 5*1.8) / 0.9 * 10) < 0.01, f'suma 10×1 + 20×0,6 + 5×1,8: {ce0:.0f} → {ce1:.0f} µS/cm')
        ok(f'{ce1:,.0f}'.replace(',', '') in (await pg.inner_text('[data-out="rsum"]')).replace('.', ''), 'sale en la pantalla')
        ok(await pg.evaluate("!st.cfg.bidones.find(b=>b.id==='cal_gas').productos.some(x=>x.p==='mgn')"), 'solo en ese depósito')
        t = await pg.evaluate("plTotal('gas')"); ok(abs(t['T']['Mg'] - (10*.95 + 20*.986)) < 0.01 and not t['sin'], f"magnesio {t['T']['Mg']:.1f} ppm")
        ok(await pg.evaluate("mezTipo('mgn')+mezTipo('mgso4')") == 'nmgsmg', 'tipos en la tabla de mezclas')
        ok('no lleva magnesio' not in await pg.inner_text('#main'), 'ya no dice que no lleva magnesio')
        # partes: con cuentas apuntadas salen todos los abonos, en los nutrientes y en el depósito
        await pg.evaluate("st.reg.m3.gas=214;for(const b of bidonesDe('gas'))st.reg.cm[b.id]=b.ejCm")
        G, P = await pg.evaluate("[parteHoja('gas'),parteHojaP('gas')]")
        ok('O38' in G and G['L39']['v'] == 'Sulfato de magnesio' and 'O39' in G and 'O29' in G, 'parte grande: nutrientes')
        ok('H20' in P and 'H21' in P and 'H16' in P, 'parte pequeño: nutrientes')
        tg = ' | '.join(str(G.get('A%d' % i, {}).get('v', '')) for i in range(36, 42)); tp = ' | '.join(str(P.get('A%d' % i, {}).get('v', '')) for i in range(31, 37))
        for n in ('N. MAGNESIO', 'S. MAGNESIO', 'CL. POTASICO'): ok(n in tg and n in tp, f'{n} en el depósito 1')
        ok(all('C%d' % i in G for i in range(36, 42)) and all('D%d' % i in P for i in range(31, 37)), f'todas las filas con sus kg: {tg}')
        # sin los de magnesio la hoja queda como siempre
        await pg.evaluate("for(const x of st.cfg.bidones.find(b=>b.id==='pot_gas').productos)if(['mgn','mgso4','kcl'].includes(x.p))x.dosis=0")
        G2 = await pg.evaluate("parteHoja('gas')"); ok(not any(('A%d' % i) in G2 for i in range(36, 42)) and 'L39' not in G2, 'sin ellos, la hoja de siempre')
        # uno creado a mano con la CE a 0 recibe la suya; si ya tenía otra, se respeta
        r = await pg.evaluate("(()=>{const c=completaProd({productos:{x1:{n:'Nitrato Magnésico',ce:0},x2:{n:'sulfato de magnesio',ce:0},x3:{n:'Nitrato de magnesio X',ce:0.8},x4:{n:'Otro',ce:0},x5:{n:'Nitrato cálcico granel',ce:0},x6:{n:'nitrato amonico',ce:0},x7:{n:'Cloruro Cálcico',ce:0},x8:{n:'Solución de nitrato cálcico',ce:0,liq:true}}}).productos;return Object.values(c).map(x=>x.ce)})()")
        ok(r == [1, 0.6, 0.8, 0, 1, 1.45, 2.1, 0], f'productos propios {r}')
        # v290: la hoja de Juanjo del 2 ene 2027, producto a producto, con 10 de dosis cada uno
        HOJA = {'kno3': 1.27, 'cas': 1, 'nam': 1.45, 'mkp': .65, 'k2so4': 1.41, 'mgn': 1, 'ca': .78, 'cacl': 2.1, 'nacl': 2, 'kcl': 1.8}
        v = await pg.evaluate("ks=>{const b=bid('pot_gas'),o=clone(st.cfg),r={};for(const k of ks){st.cfg.bidones=st.cfg.bidones.filter(x=>x.id==='pot_gas');const q=bid('pot_gas');q.productos=[{p:k,dosis:10}];r[k]=ceEstimada('gas')}st.cfg=o;return r}", list(HOJA))
        ok(all(abs(v[k] - 10 * f / .9 * 10) < .01 for k, f in HOJA.items()), 'los diez factores de la hoja: ' + ', '.join(f'{k} {round(x)}' for k, x in v.items()))
        r = await pg.evaluate("""()=>{const q=bid('pot_gas');for(const k of ['cas','nam','cacl'])q.productos.push({p:k,dosis:5});const G=parteHoja('gas'),P=parteHojaP('gas'),T=plTotal('gas');
          return [[G,P].map(H=>Object.values(H).map(x=>String(x&&x.v)).join('|')),mezBidon(q).filter(x=>x.a==='cas'||x.b==='cas'||x.a==='cacl'||x.b==='cacl').some(x=>x.r==='I'),T.sin||[],nuReal('gas',nuDef()).sin]}""")
        for h in r[0]:
            for n in ('N. CALCICO', 'N. AMONICO', 'CL. CALCICO'): ok(n in h, f'{n} sale en el parte')
        ok(r[1], 'avisa de que el calcio no se mezcla con sulfatos'); ok(not any('mónico' in x or 'nitrato cálcico' in x.lower() for x in r[2] + r[3]), f'cuentan en los nutrientes: {r[2]} {r[3]}')
        ok(await pg.evaluate("estado(5.6,7).c==='warn'&&estado(24,30).c==='warn'&&estado(5.5,7).c==='bad'"), 'un 20 % justo siempre sale en amarillo')
        await b.close(); print('errs', errs); assert not errs
asyncio.run(main())
