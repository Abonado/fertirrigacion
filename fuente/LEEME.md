# Abonado-Fertirrigación · código fuente

Todo lo necesario para rehacer la app desde cero. La web publicada (carpeta de arriba) **se genera** desde aquí: no se toca a mano.

| Archivo / carpeta | Qué es |
|---|---|
| `abonado-pinta-santos.html` | La app entera (pantallas, cálculos, partes, cuaderno…) |
| `nube.src.js` + `firebase-config.json` | Conexión con Firebase (usuarios y datos compartidos) |
| `build.py` | Monta la web en `netlify/abonado` |
| `plantilla/`, `plantilla2/` | Hojas de la empresa: parte grande y parte pequeño |
| `taller/taller.js` | Taller de sensores (menú Taller → Taller de sensores, solo el administrador): «Diseña hablando» (la IA pregunta qué medir, dónde, distancia, corriente y cada cuánto, escribe la especificación del prototipo y crea los diseños con los nodos del Taller; la conversación se guarda en el móvil hasta crear), piezas, esquema, caja 3D y ficha. Se carga solo al abrirlo |
| Llave del Taller | El Taller y sus carpetas los ve todo el personal de riego, pero se abren con la contraseña que pone el administrador (en la configuración solo va su huella SHA-256 con sal, `tallerClave`). Abierto, sigue así en el móvil hasta cerrar la app o «Cerrar con llave». Es un cerrojo de la app, no un permiso de la base de datos |
| `lector-clima/` → `lector-clima.zip` | Extensión de Edge para el PC donde se ve el controlador de clima: cada rato lee la tabla «Estados» (compartimentos: temperatura, humedad y ventanas) y la manda al servidor puente (ruta `/clima`, clave PUENTE_TOKEN). Cada compartimento queda en las lecturas como `UC-<CABEZAL>-<n>` y en Clima y estrés se rellenan las naves con él (como con un sensor N4). El puente avisa si deja de llegar en horario de trabajo |
| `lector-clima/` → `lector-gasolinera-chrome.zip` | La misma extensión preparada para Chrome (cabezal «Gasolinera» por defecto y nombre propio), para leer el uCrop de la Gasolinera en Chrome sin pisar el de Franco en Edge. Se genera en `build.py`. |
| `taller/catalogo.js` | Catálogo de tecnología agrícola (menú Taller → Catálogo, solo el administrador): sensores, robots, drones, conectividad y control por carpetas, con buscador; cada ficha con su página de «Detalles» (qué es, cómo hacerlo, qué necesitas, dónde comprarlo con enlaces de búsqueda, ojo con, mantenimiento, en la app). Se carga solo al abrirlo |
| `taller/montaje.js` + `guias-*.js` | Guías de montaje del catálogo (se juntan en `montaje.js` al construir y se cargan al abrir una ficha): visor paso a paso con dibujo animado, materiales con enlace de compra y total, herramientas. `guias-taller.js` las genera del diseño del Taller (un paso por cable); `guias-casa.js` proyectos caseros y variantes; `guias-compra.js` instalación de lo comprado y «qué pedir» al instalador; `guias-img.js` imágenes realistas orientativas (IA) |
| Colecciones `abonado_tldisenos` y `abonado_aparatos` | Diseños del Taller (en la nube, con copia en el móvil; los que solo estaban en el móvil se suben al abrir el Taller) y «Mis aparatos» (Taller → Mis aparatos: lo instalado, su mantenimiento, calibración, último dato e historial). Las cubre la regla general de colecciones `abonado_*` |
| Colecciones `abonado_cajon` y `abonado_lecturas` | El cajón de piezas del Taller (Cajón y compra) y los datos de los sensores (un documento por placa y día, con todos sus puntos), que escribe el servidor puente |
| `firmware/genera.cjs` → `firmware/src/` | build.py genera el código de cada nodo con los pines de serie. GitHub lo compila (`.github/workflows/firmware.yml`) y deja los `.bin` y `estado.json` en la rama `firmware`; la app los instala por USB (Taller → Instalar y probar, con `libs/esptool.js` de Espressif, Apache-2.0) |
| AGRO, el experto con avatar | El botón redondo de la app es la cara de AGRO (dibujo 2D propio: técnico de campo con gorra verde, `avSVG()`). Al tocarlo se abre «Hablar con nuestro experto»: escucha con el reconocimiento de voz del móvil, piensa con la IA de la app y contesta con voz. La voz es **natural** si el servidor de IA tiene la clave `OPENAI_VOZ_KEY` (OpenAI `gpt-4o-mini-tts`, con límite diario por persona y caché de frases en el móvil); la boca sigue el sonido de verdad (WebAudio). Sin clave, sin saldo o sin cobertura habla con la voz del móvil y lo dice en pantalla. «Voz: no» solo escribe. Sigue apuntando datos y abriendo pantallas como el AGRO de antes |
| Pasar con un técnico | Botón del panel de AGRO. AGRO solo abre el formulario; la persona lo confirma. Se guarda en `abonado_consultas` (la ve su autor y los administradores; reglas en `firestore.rules`) y se avisa a los administradores (notificación y Telegram). El administrador la ve en Equipo → Consultas al técnico (y en Hoy), contesta por mensaje privado y la marca atendida |
| `servidor/puente-worker.js` | Servidor puente de los sensores (Cloudflare): recibe de la pasarela casera (/p) y de The Things Network (/ttn), guarda en `abonado_lecturas`, pone el último dato en el aparato y avisa si uno deja de mandar (por el servidor de avisos, ruta `/interno`). Secretos: FIREBASE_SA, PUENTE_TOKEN, TTN_TOKEN, AVISOS_URL, INTERNO_TOKEN, ADMIN_EMAIL; Cron `*/30 * * * *` |
| `libs/qrcode.js` | qrcode-generator (MIT): etiquetas QR de Mis aparatos |
| `libs/manifold.js` + `manifold.wasm` | [Manifold](https://github.com/elalish/manifold) 3.5.3 (licencia Apache-2.0, en `libs/LICENSE-manifold.txt`): genera las cajas STL del taller |
| Receta → Qué recibe la planta | Tarjeta al final de la Receta (cabezales sin suelo; de momento **solo la ve el administrador**, `esAdminU()`): lo que lleva cada m³ de riego con la receta (ppm y mmol/L por nutriente y de qué producto viene), las cuentas paso a paso de cada producto y «Subir o bajar un nutriente», que recomienda el producto (potasio sin nitrógeno → sulfato potásico; fósforo con pH de salida > 6 → ácido fosfórico), calcula la dosis, los kg del depósito, lo que cambia de paso y la CE, y lo pasa a la receta para revisar y guardar. Riquezas de los sólidos: las del saco (`PL_SOL`); las de los líquidos, las de «Solución nutritiva». No cuenta lo que trae el agua |
| Cuentas del día → Ajustar el incremento | Calculadora para **todos los que ven las cuentas** (desde v252; en las variantes con `lite.incaj`, activo en la de Paloma). Los venturis los guardan administrador y encargados; un regador solo los prueba en su pantalla. Con la desviación de cada depósito de abono saca el incremento nuevo (actual × deseada ÷ real, media de los depósitos que cuentan, redondeado a 0,05). No cuentan los depósitos vacíos (nivel a 0) ni los de ácido (los manda el pH). Si los depósitos salen distintos (más de 10 puntos entre ellos) reparte los venturis (`cfg.venturi[cabezal][depósito]`, en %) manteniendo la suma y ajusta el incremento. El incremento de partida es el «Incremento salida» de Drenaje (o el que se escriba) |
| Ajuste del riego → En directo · hoy | Con los riegos de hoy del uCrop (cuándo fue cada uno, sol que juntó, corte y drenaje) y el sol que queda (previsión por horas ajustada al sensor de la máquina), dice cómo acabará el día si no se toca nada y qué lo frena: el **reposo mínimo** o la **radiación mínima** (suelo del corte, Wh/m²). La máquina ya corrige sola el corte hacia el drenaje ideal (± tolerancia, Watios/drenaje); el nº máximo de riegos es una barrera de seguridad y no se cuenta. Valores de la máquina en «La máquina» (`tol`, `wd`, `rarr`, `rep`). Solo recomienda |
| Riego → Plagas (pestaña `riesgo`) | Riesgo de plagas y enfermedades **por sector** (fase de pruebas: **solo lo ve el administrador**, `esAdminU()`). Con el clima por hora del uCrop (media de los compartimentos de las naves del sector; si no, lo apuntado a mano en Clima y estrés), el drenaje y la CE de drenaje frente a sus objetivos (Ajuste del riego y Calculadora de riego), la relación N/K/Ca de la receta, los datos del sector (plantación, sustrato, reutilizado) y las trampas de «Plagas», da un semáforo por problema (botritis, mildiu, oídio, araña roja, mosca blanca, trips, Tuta, hongos de raíz, planta debilitada) con motivo, qué hacer, regla y datos. No recomienda fitosanitarios (GIP, RD 1311/2012). Umbrales editables (`cfg.riesgo.u`). Cada día se guarda en la colección `abonado_riesgo` (`cabezal_fecha`) con la regla, los datos y el clima por hora; «Visto en campo» usa las incidencias de plagas y enfermedades y el «¿se vio?» de cada aviso, y «Calibración» los compara. Aviso opcional a los administradores por Telegram al pasar a rojo (`programar` del servidor de avisos) |
| `firestore.rules` | Reglas de seguridad de Firebase (se pegan en la consola de Firebase) |
| `mock-firebase.js` | Firebase de mentira para las pruebas |
| `pruebas/` | Pruebas automáticas (`todas.py` las pasa todas) |
| `copias/` | Copia de seguridad diaria cifrada y cómo restaurarla |
| `publicar.sh` | Construye → prueba → publica. Si una prueba falla, no publica |

## Publicar un cambio
```
pip install playwright && python3 -m playwright install chromium   # solo la primera vez
./publicar.sh "Qué ha cambiado"
```

## Copias de seguridad
Cada noche GitHub hace una copia cifrada de toda la base de datos (`.github/workflows/copia.yml`) y la guarda 90 días en
*Actions → Copia de seguridad → (la ejecución) → Artifacts*. Para abrirla:
```
BACKUP_PASS='tu contraseña' node copias/restaurar.mjs copia-AAAA-MM-DD.bin            # la deja en .json
BACKUP_PASS='…' FIREBASE_SA="$(cat cuenta.json)" node copias/restaurar.mjs copia-….bin --subir   # la vuelve a subir
```
Nunca subas al repositorio la cuenta de servicio ni el archivo del servidor de avisos con la clave privada.
