"""v285: imprimir. Las tarjetas altas se parten (no dejan la primera hoja vacía), lo que es solo de pantalla no sale, los nombres que
son botones salen como texto, las gráficas van al ancho del A4 y vuelven a su tamaño, y si el móvil no imprime se avisa."""
import asyncio, json
from playwright.async_api import async_playwright
MOCK = open('mock-firebase.js').read()
ADMIN = json.load(open('firebase-config.json'))['admin']
def ok(c, m):
    print(('✓ ' if c else '✗ ') + m); assert c, m
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); ctx = await b.new_context(service_workers='block', viewport={'width': 430, 'height': 900}, locale='es-ES', timezone_id='Europe/Madrid')
        pg = await ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        await ctx.route('https://www.gstatic.com/**', lambda r: r.fulfill(content_type='application/javascript', body=MOCK if 'app-compat' in r.request.url else ''))
        await ctx.route('https://api.open-meteo.com/**', lambda r: r.abort())
        await pg.goto('http://localhost:8776/'); await pg.evaluate('localStorage.clear()')
        await pg.evaluate("a=>localStorage.setItem('mockfb',JSON.stringify({docs:{},users:{[a]:'admin123'},cur:null}))", ADMIN)
        await pg.reload(); await pg.wait_for_timeout(600)
        await pg.fill('#nb_em', ADMIN); await pg.fill('#nb_pw', 'admin123'); await pg.click('#nb_go'); await pg.wait_for_timeout(3500)
        await pg.evaluate("cerrarSplash();window.__n=0;window.print=()=>{window.__n++;dispatchEvent(new Event('beforeprint'))};st.tab='global';renderAll()"); await pg.wait_for_timeout(400)
        await pg.click('#imprimir'); ok(await pg.evaluate("__n") == 1, 'el botón lanza la impresión una vez')
        ok('Datos totales' in (await pg.text_content('#printhead')), 'cabecera con el apartado')
        await pg.emulate_media(media='print')
        r = await pg.evaluate("(()=>{const l=[...document.querySelectorAll('#main td:first-child>button.lnk')];return [l.length,l.every(x=>x.offsetWidth>0&&x.textContent.trim())]})()")
        ok(r[0] > 0 and r[1], f'los {r[0]} nombres de cabezal salen en el papel')
        await pg.emulate_media(media='null'); await pg.evaluate("dispatchEvent(new Event('afterprint'))")
        # tarjeta alta: se parte; una marcada «noprint» no sale aunque sea alta; una con solo botones tampoco
        await pg.evaluate("""()=>{document.querySelector('#main').insertAdjacentHTML('beforeend','<section class="card" id="ta"><div style="height:2000px">x</div></section><section class="card noprint" id="tn"><div style="height:2000px">x</div></section><section class="card" id="tb"><button>Solo botón</button></section>')}""")
        await pg.click('#imprimir'); await pg.emulate_media(media='print')
        r = await pg.evaluate("(()=>{const g=i=>getComputedStyle(document.getElementById(i));return [g('ta').breakInside,g('ta').display,g('tn').display,g('tb').display]})()")
        ok(r == ['auto', 'block', 'none', 'none'], f'tarjetas en papel: {r}')
        await pg.emulate_media(media='null'); await pg.evaluate("dispatchEvent(new Event('afterprint'))")
        ok(await pg.evaluate("document.querySelectorAll('.impparte,.impvacia').length") == 0, 'la pantalla vuelve a como estaba')
        # gráficas al ancho del A4
        await pg.evaluate("st.tab='graficas';renderAll();const f=['2026-12-01','2026-12-02','2026-12-03'];document.querySelector('#main').insertAdjacentHTML('beforeend','<div class=\"chart\" id=\"g_prueba\"></div>');G.g_prueba={fechas:f,bars:true,values:[1,2,3],aria:'x'};drawCharts()")
        an = "+document.querySelector('#g_prueba svg').getAttribute('width')"; w0 = await pg.evaluate(an)
        await pg.evaluate("dispatchEvent(new Event('beforeprint'))"); w1 = await pg.evaluate(an); await pg.evaluate("dispatchEvent(new Event('afterprint'))"); w2 = await pg.evaluate(an)
        ok(w0 == w2 and w0 < 430 and w1 == 680, f'gráfica {w0} → papel {w1} → {w2}')
        # móvil donde imprimir no hace nada: se avisa
        await pg.evaluate("window.print=()=>{};document.getElementById('toast').hidden=true"); await pg.click('#imprimir'); await pg.wait_for_timeout(4300)
        ok('Safari o Chrome' in await pg.inner_text('#toast'), 'avisa si no se abre la impresión')
        await b.close(); print('errs', errs); assert not errs
asyncio.run(main())
