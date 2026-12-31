"""v288: los 11 fallos de la revisión completa. Puntos de miles, la receta del día no cambia al cambiar la receta, receta sin guardar,
depósito compartido, almacén con la receta del día, días que quedan, regla corregida, sol del día del riego, meses y correcciones."""
import asyncio, json
from playwright.async_api import async_playwright
MOCK = open('mock-firebase.js').read()
ADMIN = json.load(open('firebase-config.json'))['admin']
def ok(c, m):
    print(('✓ ' if c else '✗ ') + str(m)); assert c, m
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); ctx = await b.new_context(service_workers='block', viewport={'width': 430, 'height': 900}, locale='es-ES', timezone_id='Europe/Madrid')
        pg = await ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e))); E = pg.evaluate; W = pg.wait_for_timeout
        await ctx.route('https://www.gstatic.com/**', lambda r: r.fulfill(content_type='application/javascript', body=MOCK if 'app-compat' in r.request.url else ''))
        await ctx.route('https://api.open-meteo.com/**', lambda r: r.abort())
        await pg.goto('http://localhost:8776/'); await E('localStorage.clear()')
        await E("a=>localStorage.setItem('mockfb',JSON.stringify({docs:{},users:{[a]:'admin123'},cur:null}))", ADMIN)
        await pg.reload(); await W(600)
        await pg.fill('#nb_em', ADMIN); await pg.fill('#nb_pw', 'admin123'); await pg.click('#nb_go'); await W(3500)
        await E("()=>{cerrarSplash();st.cab='gas';st.tab='cuentas';renderAll()}"); await W(300)
        # 1. números
        n = await E("[num('1.234,5'),num('1.234.567'),num('0,125'),num('1.250'),num('37.406'),numG('1.250'),numG('12.345'),numG('0.125'),numG('12.5'),numG('1 250'),numG('1.250,5'),num(1.125),numG(1.125),num(''),num('abc'),numG('-1.200')]")
        ok(n == [1234.5, 1234567, .125, 1.25, 37.406, 1250, 12345, .125, 12.5, 1250, 1250.5, 1.125, 1.125, None, None, -1200], f'números: {n}')
        await pg.fill('#m3_gas', '1.250'); ok(await E('st.reg.m3.gas') == 1250, 'm³ escritos 1.250 son 1250')
        await pg.fill('#m3_gas', '-5'); ok(await E('st.reg.m3.gas') is None, 'un negativo no entra')
        # 2. la receta cambia después de guardar las cuentas
        await pg.fill('#m3_gas', '200'); await pg.fill('[data-k="reg.cm.pot_gas"]', '20'); await E('saveReg()'); await W(1800)
        KG = "+(st.hist||[]).find(x=>x.fecha===hoy()).resumen.gas.kg.kno3.toFixed(2)"
        k0 = await E(KG); ok(abs(k0 - 33.48) < .01, f'kg de nitrato: {k0}')
        ok(await pg.locator('#recaviso').count() == 0, 'sin aviso si no ha cambiado')
        await E("()=>{const b=bid('pot_gas');b.kgPrincipal=81;b.productos[0].dosis=52.5;st.dirtyCfg=true}"); await E('saveCfg()'); await W(1200)
        await E('renderAll()'); ok(await pg.locator('#recaviso').count() == 1, 'avisa de que la receta ha cambiado')
        ok('\t35\t16,740' in await pg.inner_text('[data-out="t_pot_gas"]'), 'las cuentas siguen con la receta que se echó')
        await E("()=>{const s=cabById('gas').sectores[0];st.reg.min[s.id]=130;marcaReg('min.'+s.id)}"); await E('saveReg()'); await W(1800)
        ok(await E(KG) == k0, 'apuntar el drenaje no cambia los kg')
        ok(await E("parteData('gas').receta.find(x=>x.nombre===bid('pot_gas').nombre).kg") == 54, 'el parte lleva la receta de ese día')
        await E('renderAll()'); await pg.click('[data-act="rec-hoy"]'); await W(2000)
        ok(abs(await E(KG) - 50.22) < .01 and await pg.locator('#recaviso').count() == 0, 'a petición se rehacen con la nueva')
        # 3. receta tecleada sin guardar
        await E("()=>{bid('cal_gas').productos[0].dosis=199;st.dirtyCfg=true;st.reg.cm.cal_gas=10;marcaReg('cm.cal_gas')}"); await E('saveReg()'); await W(1800)
        ok(await E("(st.hist||[]).find(x=>x.fecha===hoy()).receta.cal_gas.prods[0].dosis") == 90, 'el día se guarda con la receta guardada')
        await E("()=>{st.cfg=clone(st.savedCfg);st.dirtyCfg=false}")
        # 4. compartido
        c = await E("""()=>{const o=st.reg,b=bid('fe_pito'),f=(a,c,cm)=>{st.reg=normReg({m3:{gas:a,pla:c},cm:{fe_pito:cm}},'2026-01-01');return ['gas','pla'].map(k=>{const L=litros(b,k),d=dosisReal(b,b.productos[0],k);return [L==null?null:+L.toFixed(2),d==null?null:+d.toFixed(3)]})};const r=[f(200,0,30),f(200,100,30),f(0,0,30),f(200,null,30)];st.reg=o;return r}""")
        ok(c[0][1] == [0, None] and c[0][0][0] == 240, f'el que no riega se queda en 0: {c[0]}')
        ok(c[1][0] == [160, c[1][1][1]] and c[1][1][0] == 80, f'a cada uno por sus m³ y la misma dosis: {c[1]}')
        ok(c[2] == [[None, None]] * 2 and c[3] == [[None, None]] * 2, 'sin m³ no se reparte')
        # 5. almacén automático con la receta de aquel día
        q = await E("""async()=>{const b=bid('pot_gas'),f=sumaDias(hoy(),-5),pf=st.fecha,pr=st.reg,m=b.modo;b.modo='diario';const rec=fotoReceta();rec.pot_gas.kg=rec.pot_gas.kg/2;st.fecha=f;st.reg=normReg({m3:{gas:200},cm:{pot_gas:10}},f);st.reg.receta=rec;
          const kg=conReceta(st.reg,()=>kgDia('gas').kno3);await autoAlmacen(b,f);const v=-st.alm.find(x=>x.auto&&x.autoDe===f&&x.p==='kno3').qty;st.fecha=pf;st.reg=pr;b.modo=m;return [kg,v]}""")
        ok(abs(q[0] - q[1]) < .01, f'almacén = cuentas: {q}')
        # 6. días que quedan
        d = await E("""()=>{const A=st.alm,a=almDeCab('gas'),f=(n,q)=>{st.alm=[];for(let i=0;i<n;i++)st.alm.push({p:'kno3',tipo:'salida',alm:a,qty:-q,fecha:sumaDias(hoy(),-i)});return +consumoDia('kno3',a).toFixed(2)};const r=[f(10,50),f(30,50),f(60,50),f(1,70)];st.alm=A;return r}""")
        ok(d == [50, 50, 50, 10], f'gasto medio al día: {d}')
        # 7. regla corregida en un día pasado
        await E("""async()=>{const d=n=>sumaDias(hoy(),n);await Store.setReg(d(-3),{fecha:d(-3),vac:{pot_pla:10}});await Store.setReg(d(-2),{fecha:d(-2),m3:{pla:100},vac:{pot_pla:30},cm:{pot_pla:20}});await Store.setReg(d(-1),{fecha:d(-1),m3:{pla:100},vac:{pot_pla:50},cm:{pot_pla:20}});await loadHist_();await loadFecha(d(-2))}"""); await W(500)
        await E("()=>{st.reg.vac.pot_pla=40;marcaReg('vac.pot_pla');cmbRecalc('pot_pla')}"); await E('saveReg()'); await W(3000)
        v = await E("[-2,-1].map(n=>st.hist.find(x=>x.fecha===sumaDias(hoy(),n))).map(r=>[r.cm.pot_pla,+(r.resumen.pla.kg.kno3).toFixed(1)])")
        ok([x[0] for x in v] == [30, 10] and abs(v[0][1] - 3 * v[1][1]) < .2, f'el día siguiente se rehace: {v}')
        # 10. receta con fecha atrasada: los días regados desde entonces
        f10 = await E("""async()=>{const d=n=>sumaDias(hoy(),n);await loadFecha(hoy());const b=bid('pot_pla');b.kgPrincipal=b.kgPrincipal*2;st.dirtyCfg=true;st.recFecha=d(-2);const a=st.hist.map(r=>[r.fecha,r.resumen&&r.resumen.pla&&r.resumen.pla.kg.kno3]);await saveCfg();await new Promise(r=>setTimeout(r,1500));
          const k=n=>[a.find(x=>x[0]===d(n))[1],st.hist.find(x=>x.fecha===d(n)).resumen.pla.kg.kno3];return [k(-2),k(-1)]}""")
        ok(abs(f10[0][0] - f10[0][1]) < .01 and abs(f10[1][1] - 2 * f10[1][0]) < .01, f'el regado antes no cambia y el de después sí: {f10}')
        # 8, 9 y 11
        r = await E("""()=>{const H=st.hist,A=st.alm,o=st.reg,pf=st.fecha,out={};
          st.fecha='2026-12-20';st.reg=normReg({m3:{gas:100}},st.fecha);st.radC[radKey('gas',st.fecha)]={'2026-12-19':9,'2026-12-20':3};out.rad=parteHoja('gas').O22.v;
          st.hist=[['2026-12-01',100],['2026-12-02',200],['2027-01-01',400]].map(([fecha,m])=>({fecha,m3:{gas:m},resumen:{gas:{kg:{kno3:m}}}}));st.reg=normReg({},'2027-02-05');st.fecha='2027-02-05';
          const f=st.cfg.fincas.find(f=>f.cabezales.includes('gas')),D=m3MesDatos(f,'2026-12');out.hoja=Object.values(D.v.gas).reduce((a,b)=>a+b,0);out.inf=informeData('2026-12').cabs.find(x=>x.c.id==='gas').m3;
          const a=almDeCab('gas');st.alm=[{id:'1',fecha:'2026-12-10',tipo:'salida',alm:a,p:'kno3',cab:'gas',qty:-600},{id:'2',fecha:'2026-12-31',tipo:'correccion',alm:a,p:'kno3',cab:'gas',mes:'2026-12',qty:-30}];
          const i=informeData('2026-12'),x=i.alms.find(x=>x.a.id===a).b.find(x=>x.p==='kno3');out.cor=[i.tot.kno3,x.g,x.s,x.a,x.s1];
          const fi=st.finca;st.finca='pinta';st.rad={dias:[]};st.hist=[];for(let i=20;i>0;i--){const f=sumaDias(hoy(),-i),j=i%2?2000:500;st.rad.dias.push({f,j,n:24});st.hist.push({fecha:sumaDias(f,1),m3:{gas:j/10}})}out.sol=[...new Set(radRiego().filas.map(x=>Math.round(x.r)))];
          st.finca=fi;st.hist=H;st.alm=A;st.reg=o;st.fecha=pf;return out}""")
        ok(r['rad'] == 900, 'el parte lleva la radiación del día que se regó'); ok(r['sol'] == [100], 'riego frente al sol del mismo día')
        ok(r['hoja'] == r['inf'] == 600, 'el informe y «M³ del mes» dan lo mismo'); ok(r['cor'] == [630, 630, 630, 0, -630], f'lo corregido entra en el informe y cuadra: {r["cor"]}')
        await b.close(); print('errs', errs); assert not errs
asyncio.run(main())
