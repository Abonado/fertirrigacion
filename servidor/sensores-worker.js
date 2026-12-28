// Sensores de humedad de suelo para FIELD & DATA (Cloudflare Worker, plan gratuito)
//
// Qué hace:
//   · Recibe las lecturas que manda la pasarela Ecowitt (GW1100, GW2000…) con sus sensores WH51:
//       en la app de Ecowitt → Others → DIY Upload Servers → Customized → protocolo «Ecowitt»,
//       servidor = la dirección de este worker, ruta = /e/<código de la finca>, puerto 80, intervalo 300 s.
//     Las pasarelas Ecowitt solo saben mandar por http (no https).
//   · Plan B si la pasarela no llega: cada 5 minutos lee la nube de Ecowitt (api.ecowitt.net) con las claves de la cuenta.
//   · /lecturas → la app pide las lecturas de las últimas 26 horas (solo personas que han entrado en la app y están dadas de alta).
//   · /nube     → la app guarda o quita las claves de la nube de Ecowitt de su código de finca.
//   · GET /e/<código>/estado → para comprobar desde el navegador si está llegando algo (no enseña lecturas).
//
// Necesita en Cloudflare:
//   · Un espacio KV enlazado con el nombre SENS (Settings → Bindings → KV namespace).
//   · Un disparador programado (Settings → Triggers → Cron Triggers): */5 * * * *   (solo hace falta para el plan B)
// El plan gratuito de KV permite 1.000 escrituras al día: se guarda como mucho una lectura cada 4 minutos por pasarela
// (~360 al día). Con 2 pasarelas sobra; con más, poner intervalo de 600 s en la pasarela o pasar al plan de pago.

const PROYECTO = 'fertirrigacion-cabezales';
const ORIGENES = ['https://abonado.github.io', 'https://agrofly-abonado.pages.dev', 'https://agro-fly.netlify.app'];
const okOrigen = o => ORIGENES.includes(o) || /^https:\/\/([a-z0-9-]+\.)?agrofly-abonado(-[a-z0-9]+)?\.pages\.dev$/.test(o || '')
  || /^https:\/\/([a-z0-9-]+\.)?fieldanddata\.com$/.test(o || '');
const JWK_URL = 'https://www.googleapis.com/service_accounts/v1/jwk/securetoken@system.gserviceaccount.com';
const COD = /^[a-z0-9]{12,32}$/;           // código de la finca (lo crea la app)
const VENTANA = 26 * 3600e3;               // horas que se guardan
const CADA = 4 * 60e3;                     // como mucho una lectura guardada cada 4 minutos
const CANALES = 8;

/* ---------- sesión de Firebase (igual que los otros servidores) ---------- */
const te = new TextEncoder(), td = new TextDecoder();
const deB64u = s => Uint8Array.from(atob(String(s).replace(/-/g, '+').replace(/_/g, '/') + '==='.slice((String(s).length + 3) % 4)), c => c.charCodeAt(0));
let jwkCache = null, jwkHasta = 0;
async function claves() {
  if (jwkCache && Date.now() < jwkHasta) return jwkCache;
  const r = await fetch(JWK_URL); const j = await r.json();
  const m = /max-age=(\d+)/.exec(r.headers.get('cache-control') || '');
  jwkCache = j.keys || []; jwkHasta = Date.now() + (m ? +m[1] * 1000 : 3600000); return jwkCache;
}
async function verificarToken(token) {
  const p = String(token || '').split('.'); if (p.length !== 3) throw new Error('token');
  const head = JSON.parse(td.decode(deB64u(p[0]))), pay = JSON.parse(td.decode(deB64u(p[1])));
  if (head.alg !== 'RS256') throw new Error('alg');
  const jwk = (await claves()).find(k => k.kid === head.kid); if (!jwk) throw new Error('kid');
  const key = await crypto.subtle.importKey('jwk', jwk, { name: 'RSASSA-PKCS1-v1_5', hash: 'SHA-256' }, false, ['verify']);
  if (!(await crypto.subtle.verify('RSASSA-PKCS1-v1_5', key, deB64u(p[2]), te.encode(p[0] + '.' + p[1])))) throw new Error('firma');
  const ahora = Math.floor(Date.now() / 1000);
  if (pay.aud !== PROYECTO || pay.iss !== 'https://securetoken.google.com/' + PROYECTO) throw new Error('proyecto');
  if (!(pay.exp > ahora) || !(pay.iat <= ahora + 300) || !pay.sub) throw new Error('caducado');
  return pay;
}
const autCache = new Map();
async function autorizado(token, email) {
  const c = autCache.get(email); if (c && c > Date.now()) return true;
  const u = `https://firestore.googleapis.com/v1/projects/${PROYECTO}/databases/(default)/documents/abonado_acceso/usuarios`;
  const r = await fetch(u, { headers: { authorization: 'Bearer ' + token } }); if (!r.ok) return false;
  const j = await r.json();
  const vals = (((j.fields || {}).emails || {}).arrayValue || {}).values || [];
  const ok = vals.some(v => String(v.stringValue || '').toLowerCase() === email);
  if (ok) autCache.set(email, Date.now() + 600000);
  return ok;
}

/* ---------- lecturas ---------- */
const n1 = v => { const x = parseFloat(String(v ?? '').replace(',', '.')); return isFinite(x) ? Math.round(x * 10) / 10 : null; };
// Campos del protocolo Ecowitt: soilmoisture1..8 (%), soilbatt1..8 (V). Se aceptan también soilad (lectura cruda) si llega.
function leerEcowitt(campos) {
  const c = {};
  for (let i = 1; i <= CANALES; i++) {
    const h = n1(campos['soilmoisture' + i]); if (h == null || h < 0 || h > 100) continue;
    const bat = n1(campos['soilbatt' + i]);
    c[i] = { h, ...(bat != null ? { bat } : {}) };
  }
  return c;
}
// Respuesta de la nube de Ecowitt (API v3, real_time): data.soil_ch1.soilmoisture.value, data.battery.soilmoisture_sensor_ch1.value
function leerNube(j) {
  const d = (j && j.data) || {}, c = {};
  for (let i = 1; i <= CANALES; i++) {
    const s = d['soil_ch' + i]; const h = n1(s && s.soilmoisture && s.soilmoisture.value); if (h == null || h < 0 || h > 100) continue;
    const b = d.battery && d.battery['soilmoisture_sensor_ch' + i]; const bat = n1(b && b.value);
    c[i] = { h, ...(bat != null ? { bat } : {}) };
  }
  return c;
}
// Junta la lectura nueva con lo guardado. Devuelve null si no hace falta escribir (llegó hace menos de 4 min).
function juntar(prev, canales, ahora, origen, modelo) {
  const d = prev && typeof prev === 'object' ? prev : { c: {}, s: {} };
  if (!Object.keys(canales).length) return null;
  if (d.t && ahora - d.t < CADA) return null;
  d.t = ahora; d.o = origen; if (modelo) d.m = String(modelo).slice(0, 40);
  d.c = d.c || {}; d.s = d.s || {};
  for (const [k, v] of Object.entries(canales)) {
    d.c[k] = { ...v, t: ahora };
    const s = (d.s[k] || []).filter(p => ahora - p[0] < VENTANA); s.push([ahora, v.h]); d.s[k] = s;
  }
  for (const k of Object.keys(d.s)) { d.s[k] = d.s[k].filter(p => ahora - p[0] < VENTANA); if (!d.s[k].length) { delete d.s[k]; delete d.c[k]; } }
  return d;
}
async function guardar(env, cod, canales, origen, modelo) {
  const k = 's:' + cod, prev = await env.SENS.get(k, 'json'), d = juntar(prev, canales, Date.now(), origen, modelo);
  if (d) await env.SENS.put(k, JSON.stringify(d), { expirationTtl: 30 * 86400 });
  return !!d;
}
async function campos(request) {
  const u = new URL(request.url), o = Object.fromEntries(u.searchParams);
  if (request.method === 'POST') {
    const t = await request.text();
    try { if ((request.headers.get('content-type') || '').includes('json')) Object.assign(o, JSON.parse(t)); else Object.assign(o, Object.fromEntries(new URLSearchParams(t))); } catch { }
  }
  return o;
}

/* ---------- plan B: nube de Ecowitt ---------- */
async function leerDeNube(env, cod, cfg) {
  const u = 'https://api.ecowitt.net/api/v3/device/real_time?' + new URLSearchParams({ application_key: cfg.app, api_key: cfg.key, mac: cfg.mac, call_back: 'all', temp_unitid: '1' });
  const r = await fetch(u); if (!r.ok) throw new Error('nube_' + r.status);
  const j = await r.json(); if (j.code !== 0 && j.code !== '0') throw new Error('nube_' + (j.msg || j.code));
  return guardar(env, cod, leerNube(j), 'nube', cfg.mac);
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url), ruta = url.pathname.replace(/\/+$/, '');
    // 1) La pasarela Ecowitt manda aquí (http o https, POST con formulario). Contesta siempre «OK» para que no reintente sin fin.
    const me = /^\/e\/([a-z0-9]+)(\/estado)?$/.exec(ruta);
    if (me) {
      const cod = me[1]; if (!COD.test(cod) || !env.SENS) return new Response('OK');
      if (me[2]) {   // ¿llega algo? (sin lecturas: solo hace cuánto)
        const d = await env.SENS.get('s:' + cod, 'json');
        const min = d && d.t ? Math.round((Date.now() - d.t) / 60000) : null;
        return new Response(JSON.stringify({ recibiendo: min != null && min < 30, ultima_hace_min: min, sensores: d ? Object.keys(d.c || {}).length : 0, via: d && d.o || null }), { headers: { 'content-type': 'application/json' } });
      }
      if (request.method === 'POST' || url.searchParams.has('soilmoisture1')) {
        const f = await campos(request);
        try { await guardar(env, cod, leerEcowitt(f), 'pasarela', f.model || f.stationtype); } catch (e) { }
      }
      return new Response('OK');
    }
    // 2) La app
    const origin = request.headers.get('origin') || '';
    const cors = { 'Access-Control-Allow-Origin': okOrigen(origin) ? origin : ORIGENES[0], 'Access-Control-Allow-Methods': 'POST, OPTIONS', 'Access-Control-Allow-Headers': 'content-type, authorization', 'Access-Control-Max-Age': '86400', 'Vary': 'Origin' };
    const json = (o, s) => new Response(JSON.stringify(o), { status: s || 200, headers: { ...cors, 'content-type': 'application/json' } });
    if (request.method === 'OPTIONS') return new Response(null, { headers: cors });
    if (request.method === 'GET') return json({ ok: true, servicio: 'Sensores FIELD & DATA', kv: !!env.SENS });
    if (request.method !== 'POST') return json({ error: 'metodo' }, 405);
    if (!okOrigen(origin)) return json({ error: 'origen' }, 403);
    if (!env.SENS) return json({ error: 'sin_kv' }, 503);
    const tk = (request.headers.get('authorization') || '').replace(/^Bearer\s+/i, '');
    let user; try { user = await verificarToken(tk); } catch (e) { return json({ error: 'sesion' }, 401); }
    const yo = String(user.email || '').toLowerCase();
    if (!yo || !(await autorizado(tk, yo))) return json({ error: 'sin_acceso' }, 403);
    let b; try { b = await request.json(); } catch { return json({ error: 'peticion' }, 400); }
    const cod = String(b.codigo || ''); if (!COD.test(cod)) return json({ error: 'codigo' }, 400);
    const fin = ruta.split('/').pop();
    if (fin === 'lecturas') {
      const d = await env.SENS.get('s:' + cod, 'json'), n = await env.SENS.get('n:' + cod, 'json');
      return json({ ok: true, ahora: Date.now(), t: d ? d.t : null, via: d ? d.o : null, modelo: d ? d.m : null, nube: !!n, canales: d ? Object.fromEntries(Object.entries(d.c || {}).map(([k, v]) => [k, { ...v, serie: (d.s || {})[k] || [] }])) : {} });
    }
    if (fin === 'nube') {
      const lista = new Set((await env.SENS.get('nube:lista', 'json')) || []);
      if (b.quitar) { await env.SENS.delete('n:' + cod); lista.delete(cod); await env.SENS.put('nube:lista', JSON.stringify([...lista])); return json({ ok: true }); }
      const cfg = { app: String(b.app || '').trim(), key: String(b.key || '').trim(), mac: String(b.mac || '').trim().toUpperCase() };
      if (!cfg.app || !cfg.key || !/^([0-9A-F]{2}:){5}[0-9A-F]{2}$/.test(cfg.mac)) return json({ error: 'claves' }, 400);
      try { await leerDeNube(env, cod, cfg); } catch (e) { return json({ error: String(e.message || e) }, 502); }
      await env.SENS.put('n:' + cod, JSON.stringify(cfg)); lista.add(cod); await env.SENS.put('nube:lista', JSON.stringify([...lista]));
      return json({ ok: true });
    }
    return json({ error: 'ruta' }, 404);
  },
  // Plan B: cada 5 minutos lee la nube de Ecowitt de los códigos que la tienen puesta
  async scheduled(ev, env, ctx) {
    if (!env.SENS) return;
    const lista = (await env.SENS.get('nube:lista', 'json')) || [];
    for (const cod of lista.slice(0, 20)) {
      const cfg = await env.SENS.get('n:' + cod, 'json'); if (!cfg) continue;
      try { await leerDeNube(env, cod, cfg); } catch (e) { }
    }
  }
};
