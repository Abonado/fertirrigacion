# Variantes de la app (una por cliente o por tipo de personal)

La app base («la nuestra», `abonado-pinta-santos.html`) lo tiene todo. Cada cliente recibe una variante con solo lo que necesita:
mismo motor, mismas cuentas, mismos datos; cambia el menú de abajo y lo que se puede abrir.

Se publican solas con ./publicar.sh en su carpeta (`carpeta` en la ficha: paloma-riego → …/fertirrigacion/riego/).

Construir una variante (desde `fuente/`):

    VARIANTE=paloma-riego python3 build.py        # sale en netlify/paloma-riego/

`variantes/<nombre>.json`:
- `nombre`: cómo se llama la app en el móvil.
- `salida`: carpeta donde se construye (se sube a su propio proyecto de Cloudflare Pages).
- `lite.tabs`: pestañas que se pueden abrir (las de `TABS` en el HTML). Los grupos del menú están en `GRUPOS_LITE`.
- `lite.inicio`: pestaña de inicio.
- `lite.espe`: activa «Abonos especiales» (dosis por hectárea × hectáreas) en Cuentas del día.
- `lite.incaj`: activa «Ajustar el incremento» en Cuentas del día (en la app completa sale siempre).

Sin `VARIANTE`, `python3 build.py` construye la app completa como siempre.


## demo-calabacin
Versión de demostración para empresas: app completa sin nube, finca simulada «Finca Valdeluz» de calabacín. `VARIANTE=demo-calabacin python3 build.py` y copiar `netlify/demo-calabacin/` a `fd-web/demo/` (sin `_headers` ni `robots.txt`). Se publica en fieldanddata.com/demo/.
