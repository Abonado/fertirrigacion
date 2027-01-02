"""Construye la app y pasa todas las pruebas. Uso (desde la carpeta fuente):  python3 pruebas/todas.py
Devuelve código 0 solo si todo va bien; publicar.sh no sube nada si falla."""
import subprocess, sys, os, threading, http.server, functools, time, pathlib
os.chdir(pathlib.Path(__file__).resolve().parent.parent)
os.makedirs('pruebas/salida', exist_ok=True)
r = subprocess.run([sys.executable, 'build.py'], capture_output=True, text=True)
if r.returncode: print(r.stdout, r.stderr); print('FALLO al construir'); sys.exit(1)
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 8776), functools.partial(Q, directory='netlify/abonado'))
threading.Thread(target=srv.serve_forever, daemon=True).start(); time.sleep(0.5)
PRUEBAS = ['humo', 't61', 't66', 't68', 't69', 't70', 't71', 't73', 't74', 't75', 't76', 't77', 't78', 't79', 't80', 't81', 't82', 't83', 't84', 't85', 't86', 't87', 't88', 't91', 't92', 't93', 't94', 't95', 't96', 't97', 't98', 't99', 't100', 't101', 't102', 't103', 't104', 't105', 't106', 't107', 't108', 't109', 't110', 't111', 't112', 't113', 't114', 't115', 't116', 't117', 't118', 't119', 't120', 't121', 't122', 't123', 't124', 't125', 't126', 't127', 't128', 't129', 't130', 't131', 't132', 't133', 't134', 't135', 't136', 't137', 't138', 't139', 't140', 't141', 't142', 't143', 't144', 't145', 't146', 't147', 't148', 't149', 't150', 't151', 't152', 't153', 't154', 't155', 't156', 't157', 't158', 't159', 't160', 't160', 't161', 't162', 't163', 't164', 't165', 't166', 't167', 't168', 't169', 't170','t171','t172','t173','t174','t175','t176','t177','t178','t179', 't180', 't181', 't182', 't183', 't184', 't185', 't186', 't187', 't188', 't189', 't190', 't191', 't192', 't193', 't194', 't195','t196','t197','t198','t199','t200','t201','t202','t203', 't204', 't205', 't206', 't207', 't208', 't209', 'casos']
mal = []
for t in PRUEBAS:
    t0 = time.time()
    try: r = subprocess.run([sys.executable, f'pruebas/{t}.py'], capture_output=True, text=True, timeout=300)
    except subprocess.TimeoutExpired: mal.append(t); print(f'✗ {t}: tardó demasiado'); continue
    ult = (r.stdout.strip().splitlines() or [''])[-1]
    ok = r.returncode == 0 and ult.startswith('errs []')
    print(f"{'✓' if ok else '✗'} {t} ({time.time()-t0:.0f} s)")
    if not ok: mal.append(t); print(r.stdout[-1500:], r.stderr[-1500:])
    if not ok and os.environ.get('GITHUB_ACTIONS'):   # que el fallo se vea en «Annotations» de GitHub sin abrir el registro
        err = [l for l in r.stderr.strip().splitlines() if l.strip()]
        txt = ((err[-1] if err else 'sin error en stderr') + '\n' + r.stderr[-900:] + '\n' + r.stdout[-500:]).strip().replace('%', '%25').replace('\r', '').replace('\n', '%0A')
        print(f'::error title=Falla la prueba {t}::{txt}')
srv.shutdown()
print('TODO BIEN' if not mal else 'FALLAN: ' + ', '.join(mal))
sys.exit(1 if mal else 0)
