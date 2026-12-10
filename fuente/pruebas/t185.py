"""v250: Cuentas del día → «Ajustar el incremento». v252: la ven todos los que ven las cuentas (y la app de Paloma); los venturis los guarda el encargado.
Con las desviaciones de cada depósito sale el incremento nuevo (actual × deseada ÷ real), sin contar los depósitos vacíos ni el ácido
(lo manda el pH); si los depósitos salen distintos, reparte los venturis manteniendo la suma y ajusta el incremento. Casos reales de
Juanjo: a 1,8 salía potásico −14 %, calcio −19 %, Microstep −12 % → 2,10; a 2,1 salió +2 % / −3 % con el Microstep vacío → no tocar."""
import asyncio, sys
from playwright.async_api import async_playwright
MOCK = open('mock-firebase.js').read()
def ok(c, m=''):
    if not c: print('FALLA', m); sys.exit(1)
# cada depósito sale con la proporción que se le diga (por su producto principal); «vacio» deja el depósito a 0 cm
PON = """((R,vacios,inc)=>{window.__R=R;window.__V=vacios;dosisReal=(b,x,cab)=>x.dosis*(R[b.principal]??1);
  if(!window.__niv0)window.__niv0=nivel;nivel=b=>(window.__V||[]).includes(b.principal)?{rest:0,max:100}:{rest:50,max:100};
  st.reg.inc={...(st.reg.inc||{}),[st.cab]:inc};st.incAj={};renderMain()})"""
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
        await pg.evaluate("cerrarSplash();st.finca='pinta';st.cab='gas';st.tab='cuentas';renderAll()"); await pg.wait_for_timeout(800)
        deps = await pg.evaluate("bidonesDe('gas').map(b=>b.principal)"); print('depósitos:', deps); ok({'kno3', 'ca', 'fe', 'hno3'} <= set(deps), deps)
        # 1) ayer: todo bajo parecido → 1,8 → 2,10
        await pg.evaluate(PON + "({kno3:.86,ca:.81,fe:.88,hno3:1.41},[],1.8)"); await pg.wait_for_timeout(300)
        t = await pg.inner_text('#incaj'); print('--- 1,8\n' + t)
        ok('Atención: si el abono sigue sin salirte' in t and 'Limpia los filtros' in t and 'no te entre aire' in t and 'pérdidas de la goma' in t, 'aviso de filtros, aire y juntas')  # v253
        o = await pg.evaluate("(({incN,Rm,sp})=>({incN,Rm,sp}))(incCalc(cabById('gas')))"); print(o)
        ok(o['incN'] == 2.1 and 'Pon el incremento a 2,10' in t and 'lo manda el pH' in t, o)
        # 2) hoy: potásico +2 %, calcio −3 %, Microstep vacío, nítrico +41 % → no tocar
        await pg.evaluate(PON + "({kno3:1.02,ca:.97,fe:.57,hno3:1.41},['fe'],2.1)"); await pg.wait_for_timeout(300)
        t = await pg.inner_text('#incaj'); print('--- 2,1\n' + t)
        ok('no toques el incremento' in t and 'Se ha vaciado' in t, t)
        # 3) distintos: calcio −20 % y el resto bien → con los venturis 28+27 / 26 / 19, reparto con la misma suma
        await pg.evaluate(PON + "({kno3:1.02,ca:.80,fe:1,hno3:1},[],2.1)"); await pg.wait_for_timeout(300)
        t = await pg.inner_text('#incaj'); ok('distintos' in t and 'Apunta arriba los venturis' in t, t)
        ids = await pg.evaluate("bidonesDe('gas').filter(b=>['kno3','ca','fe'].includes(b.principal)).map(b=>[b.principal,b.id,Math.max(1,b.venturis||1)])")
        val = {'kno3': [28, 27], 'ca': [26], 'fe': [19]}
        for pr, bid, n in ids:
            for i in range(n): await pg.fill(f'#incv_{bid}_{i}', str(val[pr][i])); await pg.wait_for_timeout(80)
        t = await pg.inner_text('#incaj'); print('--- distintos\n' + t)
        rep = await pg.evaluate("(()=>{const o=incCalc(cabById('gas'));return{rep:o.rep.map(x=>[x.d.b.principal,x.V2]),incV:o.incV}})()"); print(rep)
        R = dict((k, v) for k, v in rep['rep'])
        ok(sum(sum(v) for v in R.values()) == 100 and R['ca'][0] > 26 and R['kno3'][0] < 28 and rep['incV'] == 2.2, rep)
        ok(await pg.evaluate("st.dirtyCfg&&st.cfg.venturi.gas"), 'los venturis se guardan con la configuración')
        # 4) escribir el incremento a mano manda sobre el de Drenaje
        await pg.evaluate(PON + "({kno3:.9,ca:.9,fe:.9,hno3:1},[],1.8)"); await pg.fill('#incaj_v', '2'); await pg.wait_for_timeout(300)
        t = await pg.inner_text('#incaj'); ok('Pon el incremento a 2,20' in t, t)
        # 5) v252: la ven todos. El encargado guarda los venturis; el regador solo los prueba en su pantalla (no toca la configuración)
        r = await pg.evaluate("NUBE.user.admin=false;NUBE.user.encargado=true;st.dirtyCfg=false;renderMain();!!document.querySelector('#incaj')"); ok(r, 'el encargado la ve')
        r = await pg.evaluate("NUBE.user.encargado=false;st.cfg.venturi={};st.dirtyCfg=false;st.incAj={};renderMain();[!!document.querySelector('#incaj'),rolDe()]"); print('regador:', r); ok(r[0] and r[1] == 'trabajador', r)
        await pg.evaluate(PON + "({kno3:1.02,ca:.80,fe:1,hno3:1},[],2.1)")
        for pr, bid, n in ids:
            for i in range(n): await pg.fill(f'#incv_{bid}_{i}', str(val[pr][i])); await pg.wait_for_timeout(80)
        t = await pg.inner_text('#incaj'); print('--- regador\n' + t)
        r = await pg.evaluate("[st.dirtyCfg,JSON.stringify(st.cfg.venturi),incCalc(cabById('gas')).incV]"); print(r)
        ok(r[0] is False and r[1] == '{}' and r[2] == 2.2 and 'Incremento: 2,20' in t and 'solo sirve para tu cálculo' in t, r)
        print('errs', errs); await b.close(); sys.exit(1 if errs else 0)
asyncio.run(main())
