# Sensores de humedad (Ecowitt WH51) → FIELD & DATA

La pasarela Ecowitt (GW1100, GW2000…) manda la humedad de sus sensores WH51 a `sensores-worker.js` y la app la enseña en **Riego → Riego en suelo (sensor) → Sensores conectados**.

## 1. Crear el servidor en Cloudflare (una vez)
1. Cloudflare → **Workers & Pages → Create → Worker**. Nombre: `fd-sensores`. **Deploy**.
2. **Edit code**: borra todo, pega `servidor/sensores-worker.js` y **Deploy**.
3. **Storage & Databases → KV → Create**: nombre `fd-sensores`.
4. En el worker: **Settings → Bindings → Add → KV namespace**. Nombre de la variable: `SENS` (en mayúsculas), espacio: `fd-sensores`. **Deploy**.
5. Solo para el plan B (leer la nube de Ecowitt): **Settings → Triggers → Cron Triggers → Add**: `*/5 * * * *`.
6. Abre `https://fd-sensores.<tu-cuenta>.workers.dev`: tiene que decir `"kv": true`.

## 2. En la app (administrador)
Ajustes → **Sensores y conexiones de riego → Sensores de humedad (Ecowitt)**:
1. Servidor de sensores: `https://fd-sensores.<tu-cuenta>.workers.dev`
2. **Crear el código de la finca** y **Guardar receta y ajustes**.
3. La tarjeta enseña lo que hay que poner en la pasarela.

## 3. En la app de Ecowitt (WS View Plus / Ecowitt)
Tu pasarela → **Others → DIY Upload Servers → Customized**:
- Protocolo: **Ecowitt**
- Servidor: `fd-sensores.<tu-cuenta>.workers.dev` (sin https://)
- Ruta: `/e/<código de la finca>`
- Puerto: **80** · Intervalo: **300** segundos

Las pasarelas Ecowitt solo mandan por **http**. Para comprobar si llega algo, abre en el navegador
`http://fd-sensores.<tu-cuenta>.workers.dev/e/<código>/estado` → `"recibiendo": true`.

Si no llega nada por http, dos salidas:
- Poner el worker en un subdominio propio (`sensores.fieldanddata.com`) con «Always Use HTTPS» desactivado para ese subdominio.
- **Plan B** en la app: «Leerlos de la nube de Ecowitt» con la Application Key, la API Key (ecowitt.net → perfil → API) y la MAC de la pasarela.

## Límites del plan gratuito
KV gratis: 1.000 escrituras al día. El servidor guarda como mucho una lectura cada 4 minutos por pasarela (~360/día).
Con más de 2 pasarelas, sube el intervalo a 600 s o pasa al plan de pago de Workers (5 $/mes).

## Pruebas
`node fuente/pruebas/sensores-worker.mjs` (pasarela simulada, límite de 4 min, estado, sesión, nube) · `fuente/pruebas/t203.py` (app).
